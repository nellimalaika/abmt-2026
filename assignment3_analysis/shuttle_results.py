"""Step 4: results of the shuttle runs, each compared with the reference run (same settings, no shuttle).

Questions:
1. Mode shift: how many trips of the study area change their main mode?
2. Use: shuttle trips per day and per hour, shuttle only and shuttle + train (feeder).
3. Service: waiting and ride times of the shuttle legs; rejected requests.
4. Fleet: vehicle-km, empty share, passengers on board; vehicle-hours in service.
5. Costs per day and per shuttle trip, for a human-driven and an automated fleet.

Definitions:
- Trip groups. "area": at least one trip end inside the study area (the polygon of stop_coverage.py, also
  used by shuttle_inputs.py). "reach": at least one end within the shuttle's walking limit (WALK_LIMIT_M) of a
  shuttle stop; only these trips can use the shuttle. "outside": no end in the study area; the shuttle hardly
  touches these trips, so their change against the reference shows how much two runs differ by chance alone
  (a noise gauge for the area's mode shift). "all": every trip in the file.
- Main mode: main_mode of output_trips.csv. "shuttle" is shuttle only, "shuttle_feeder" is shuttle + train.
  Other trips carry MATSim's usual main mode in every run (see ShuttleMainModeIdentifier.java).
- Mode shift is the net change per mode between the two runs. Which mode a shuttle user came from would
  need the same person in both runs, and the person column is never read, so it is not reported.
- Scale: every run is multiplied by 1 / eqasim sampleSize from its output_config.xml (10 for the 10%
  sample, 1 for the cloned population). Shuttle results (questions 2 to 5) are meaningful only for cloned
  runs: the fleet is not scaled, so in a 10% run it would serve a tenth of the demand.
- Shuttle legs: legs with mode "shuttle" in output_legs.csv, from shuttle-only and feeder trips together.
  Ride time = travel time - waiting time.
- Rejections and fleet figures come from the DRT module's own statistics (drt_customer_stats_shuttle.csv,
  drt_vehicle_stats_shuttle.csv, last iteration), which collect_outputs.sh copies; if they are
  missing, the script leaves these columns out.
- Requests = rides + rejections. A rejected traveller is aborted by MATSim (stuckAndAbort) and makes no further
  trips that day, so trips vanish from output_trips.csv; summary.csv reports the change in the total number of
  trips per day against the reference for the area and outside groups.
- Delay share: ShuttlePredictor expects DELAY_SHARE of the slack (maximum travel time minus direct ride time,
  i.e. 0.5 x direct + 600 s) as extra time. Observed extra time = mean wait + (mean ride - direct ride);
  the direct ride time is estimated as mean ride x mean direct distance / mean driven distance (DRT customer
  statistics, last iteration; means only, so an approximation).
- Per iteration (iteration_stats.csv, convergence.png): modestats.csv of every run and the DRT statistics of
  every shuttle run, to see whether demand has settled by the last iteration.
- Stop use: boardings and alightings per stop from output_drt_boardings/alightments_shuttle.csv (per link and
  hour, last iteration), matched to the stops by link.
- Vehicle-hours in service: fleet size x service hours (SERVICE_HOURS), whether a vehicle is busy or idle.
- Costs: COST_CASES x vehicle-hours and vehicle-km, per day and per ride served (last iteration). Human-driven
  CHF 60 and volunteer-driven CHF 35 per vehicle-hour, all-in (set 11 December 2026); the automated rate is
  still to be taken from Bösch et al. (2018), and a case without rates is skipped.

Inputs: one folder per run, as gathered by jobs/piora/collect_outputs.sh, e.g. ../../scenario_inputs/runs/f4.

Usage, from this folder:

  python shuttle_results.py --runs ../../scenario_inputs/runs --reference reference --policies f2 f4 f6 f8 \
      --scenario ../../scenario_inputs --stops results/shuttle_inputs/shuttle_stops.csv \
      --out results/shuttle_results

Outputs in --out: mode_shares.csv, mode_shift.csv, shuttle_by_hour.csv, shuttle_legs.csv, iteration_stats.csv,
summary.csv, and if the DRT files are there drt_stats.csv, rejections_by_time.csv, stop_use.csv; costs.csv (if
the rates are set); figures shuttle_by_hour.png, fleet_tradeoff.png, convergence.png, mode_shift.png.

Only the columns in TRIP_COLUMNS and LEG_COLUMNS are read; the person and trip id columns are never read.
"""

import argparse
import os
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely

import shuttle_inputs as si
import stop_coverage as sc
import trip_gaps as tg

SHUTTLE_MODES = ("shuttle", "shuttle_feeder")
DRT_MODE = "shuttle"
TRIP_COLUMNS = ["dep_time", "main_mode", "start_x", "start_y", "end_x", "end_y"]
LEG_COLUMNS = ["dep_time", "trav_time", "wait_time", "distance", "mode"]
WALK_LIMIT_M = si.WALK_LIMIT_M
SERVICE_HOURS = (si.SERVICE_END - si.SERVICE_START) / 3600.0
MAX_WAIT_MIN = 15.0
DELAY_SHARE = 0.5                # ShuttlePredictor's assumed share of the slack
SLACK_ALPHA, SLACK_BETA = 1.5, 600.0   # maximum travel time = alpha x direct ride time + beta (seconds)
GROUPS = ("area", "reach", "outside", "all")
# Operating cost rates (CHF), all-in per vehicle-hour in service (vehicle, staff, administration, IT), so no
# separate rate per km. Set 11 December 2026 from docs/shuttle_reference_services.md, section 5:
#   human-driven      60  PostAuto/RBS estimates for planned Bern services with professional drivers (52-68)
#   volunteer-driven  35  mybuxi, measured (citizen-bus model, volunteer drivers)
#   automated         still to be taken from Bosch et al. (2018); a case with a rate of None is skipped
COST_CASES = {
    "human-driven": dict(per_vehicle_hour=60.0, per_vehicle_km=0.0),
    "volunteer-driven": dict(per_vehicle_hour=35.0, per_vehicle_km=0.0),
    "automated": dict(per_vehicle_hour=None, per_vehicle_km=None),
}
RUN_COLOURS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]  # Okabe-Ito, fixed order


def sample_size(run_dir):
    """eqasim sampleSize of the run (from output_config.xml)."""
    root = ET.parse(os.path.join(run_dir, "output_config.xml")).getroot()
    for module in root.iter("module"):
        if module.get("name") == "eqasim":
            for param in module.iter("param"):
                if param.get("name") == "sampleSize":
                    return float(param.get("value"))
    raise SystemExit(f"no eqasim sampleSize in {run_dir}/output_config.xml")


def read_trips(run_dir, area, stops):
    trips = pd.read_csv(os.path.join(run_dir, "output_trips.csv.gz"), sep=";", usecols=TRIP_COLUMNS)
    trips["hour"] = (trips.dep_time.map(tg.to_seconds) // 3600).astype(int)
    trips["area"] = (shapely.contains_xy(area, trips.start_x.values, trips.start_y.values)
                     | shapely.contains_xy(area, trips.end_x.values, trips.end_y.values))
    near_start = si.sp.min_distance(trips.start_x.values, trips.start_y.values, stops.x.values, stops.y.values)
    near_end = si.sp.min_distance(trips.end_x.values, trips.end_y.values, stops.x.values, stops.y.values)
    trips["reach"] = (near_start < WALK_LIMIT_M) | (near_end < WALK_LIMIT_M)
    trips["outside"] = ~trips["area"]
    trips["all"] = True
    return trips.drop(columns=["dep_time", "start_x", "start_y", "end_x", "end_y"])


def mode_shares(trips, scale, run):
    rows = []
    for group in GROUPS:
        counts = trips[trips[group]].main_mode.value_counts() * scale
        for mode, n in counts.items():
            rows.append(dict(run=run, group=group, main_mode=mode, trips=n, share=n / counts.sum()))
    return pd.DataFrame(rows)


def mode_shift(shares, reference):
    """Per run, group and mode: trips and share against the reference run."""
    ref = shares[shares.run == reference].set_index(["group", "main_mode"])[["trips", "share"]]
    rows = []
    for run, s in shares[shares.run != reference].groupby("run"):
        s = s.set_index(["group", "main_mode"])[["trips", "share"]]
        t = ref.merge(s, left_index=True, right_index=True, how="outer",
                      suffixes=("_reference", "_run")).fillna(0.0)
        t["trips_change"] = t.trips_run - t.trips_reference
        t["share_change_pp"] = 100.0 * (t.share_run - t.share_reference)
        t.insert(0, "run", run)
        rows.append(t.reset_index())
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def shuttle_legs(run_dir, scale, run):
    legs = pd.read_csv(os.path.join(run_dir, "output_legs.csv.gz"), sep=";", usecols=LEG_COLUMNS)
    legs = legs[legs["mode"] == DRT_MODE]
    if legs.empty:
        return None
    wait = legs.wait_time.map(tg.to_seconds) / 60.0
    ride = legs.trav_time.map(tg.to_seconds) / 60.0 - wait
    return dict(run=run, legs=len(legs) * scale, wait_mean_min=wait.mean(), wait_median_min=wait.median(),
                wait_p95_min=wait.quantile(0.95), wait_over_max_share=(wait > MAX_WAIT_MIN).mean(),
                ride_mean_min=ride.mean(), ride_km_mean=legs.distance.mean() / 1000.0,
                passenger_km=legs.distance.sum() / 1000.0 * scale)


def drt_file(run_dir, name):
    """One of the DRT module's statistics files of the run, or None if it was not copied."""
    path = os.path.join(run_dir, name.format(mode=DRT_MODE))
    return pd.read_csv(path, sep=";") if os.path.exists(path) else None


def delay_share(customer):
    """Observed extra time (wait + ride beyond the direct ride) as a share of the slack; see the docstring."""
    direct = customer["inVehicleTravelTime_mean"] * customer["directDistance_m_mean"] / customer["distance_m_mean"]
    slack = (SLACK_ALPHA - 1.0) * direct + SLACK_BETA
    extra_ride = customer["inVehicleTravelTime_mean"] - direct
    return dict(direct_ride_s=direct, slack_s=slack, expected_wait_s=DELAY_SHARE * slack,
                observed_wait_s=customer["wait_average"], observed_extra_ride_s=extra_ride,
                delay_share=(customer["wait_average"] + extra_ride) / slack)


def drt_stats(run_dir, run):
    """Last iteration of the DRT module's customer, vehicle and sharing statistics, if those files were copied."""
    customer = drt_file(run_dir, "drt_customer_stats_{mode}.csv")
    vehicle = drt_file(run_dir, "drt_vehicle_stats_{mode}.csv")
    if customer is None or vehicle is None:
        return None
    customer, vehicle = customer.iloc[-1], vehicle.iloc[-1]
    row = dict(run=run, requests=customer["rides"] + customer["rejections"], rides=customer["rides"],
               rejections=customer["rejections"],
               rejection_rate=customer["rejectionRate"], drt_wait_mean_min=customer["wait_average"] / 60.0,
               drt_wait_p95_min=customer["wait_p95"] / 60.0,
               wait_below_15_min_share=customer["percentage_WT_below_15"] / 100.0,
               vehicles=vehicle["vehicles"], vehicle_km=vehicle["totalDistance"] / 1000.0,
               empty_share=vehicle["emptyRatio"], passengers_on_board=vehicle["d_p/d_t"],
               passenger_km_per_vehicle_km=vehicle["totalPassengerDistanceTraveled"] / vehicle["totalDistance"])
    sharing = drt_file(run_dir, "drt_sharing_metrics_{mode}.csv")
    if sharing is not None:
        row["pooled_share"] = sharing.iloc[-1]["poolingRate"]
    row.update(delay_share(customer))
    return row


def iteration_stats(run_dir, run):
    """Per iteration: mode shares (modestats.csv) and, for shuttle runs, the DRT statistics."""
    stats = pd.read_csv(os.path.join(run_dir, "modestats.csv"), sep=";")
    stats = stats.rename(columns={m: f"share_{m}" for m in stats.columns if m != "iteration"})
    customer = drt_file(run_dir, "drt_customer_stats_{mode}.csv")
    vehicle = drt_file(run_dir, "drt_vehicle_stats_{mode}.csv")
    if customer is not None:
        stats = stats.merge(customer[["iteration", "rides", "rejections", "rejectionRate", "wait_average",
                                      "wait_p95", "inVehicleTravelTime_mean"]], on="iteration", how="left")
    if vehicle is not None:
        stats = stats.merge(vehicle[["iteration", "totalDistance", "emptyRatio"]], on="iteration", how="left")
    stats.insert(0, "run", run)
    return stats


def rejections_by_time(run_dir, run):
    table = drt_file(run_dir, "output_drt_rejections_perTimeBin_{mode}.csv")
    if table is None:
        return None
    table["hour"] = (table.timebin.map(tg.to_seconds) // 3600).astype(int)
    return table.groupby("hour").rejections.sum().reset_index().assign(run=run)


def stop_use(run_dir, run, stops):
    """Boardings and alightings per stop (whole day, last iteration), matched to the stops by link."""
    counts = {}
    for kind in ("boardings", "alightments"):
        table = drt_file(run_dir, f"output_drt_{kind}_{{mode}}.csv")
        if table is None:
            return None
        hours = [c for c in table.columns if ":" in c]
        counts[kind] = table.assign(n=table[hours].sum(axis=1)).groupby("Link").n.sum()
    use = stops[["id", "name", "village", "hub", "link"]].copy()
    use["boardings"] = use.link.map(counts["boardings"]).fillna(0.0)
    use["alightings"] = use.link.map(counts["alightments"]).fillna(0.0)
    unmatched = sum(counts[k].sum() for k in counts) - use[["boardings", "alightings"]].sum().sum()
    if unmatched > 0:
        print(f"warning: {run}: {unmatched:.0f} boardings/alightings on links without a stop")
    return use.drop(columns="link").assign(run=run)


def costs(drt):
    """Cost per day and per ride served (last iteration) for every cost case whose rates are set."""
    cases = {case: rate for case, rate in COST_CASES.items() if None not in rate.values()}
    if not cases:
        return None
    rows = []
    for _, r in drt.iterrows():
        hours = r.vehicles * SERVICE_HOURS
        for case, rate in cases.items():
            total = hours * rate["per_vehicle_hour"] + r.vehicle_km * rate["per_vehicle_km"]
            rows.append(dict(run=r.run, case=case, vehicle_hours=hours, vehicle_km=r.vehicle_km, rides=r.rides,
                             cost_per_day_chf=total,
                             cost_per_ride_chf=total / r.rides if r.rides > 0 else np.nan))
    return pd.DataFrame(rows)


def tidy(ax):
    ax.grid(axis="y", color="#dddddd", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)


def hourly_figure(by_hour, rejected, colours, out):
    """Shuttle trips per hour and, below, rejected requests per hour; one line per run."""
    panels = [(by_hour, "trips", "shuttle trips per hour")]
    if rejected is not None and not rejected.empty:
        panels.append((rejected, "rejections", "rejected requests per hour"))
    fig, axes = plt.subplots(len(panels), 1, figsize=(8, 3.2 * len(panels)), sharex=True)
    for ax, (table, column, label) in zip(np.atleast_1d(axes), panels):
        for run, colour in colours.items():
            h = table[table.run == run].groupby("hour")[column].sum().reindex(range(5, 25), fill_value=0)
            ax.plot(h.index, h.values, color=colour, linewidth=2, label=run)
        ax.set_ylabel(label)
        tidy(ax)
    ax.set_xticks(range(5, 25, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(5, 25, 2)])
    ax.set_xlabel("hour of departure (request time for rejections)")
    np.atleast_1d(axes)[0].legend(frameon=False, title="run", ncol=len(colours))
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fleet_figure(summary, out):
    """Small multiples against fleet size, one measure per panel (no second axis)."""
    panels = [(c, label) for c, label in [("shuttle_trips", "shuttle-only trips per day"),
                                         ("wait_mean_min", "mean wait (min)"),
                                         ("rejection_rate", "rejected requests (share)"),
                                         ("vehicle_km", "vehicle-km per day")] if c in summary]
    fig, axes = plt.subplots(1, len(panels), figsize=(3.4 * len(panels), 3.2))
    for ax, (column, label) in zip(np.atleast_1d(axes), panels):
        ax.plot(summary.fleet, summary[column], color=RUN_COLOURS[0], linewidth=2, marker="o", markersize=6)
        ax.set_xlabel("vehicles")
        ax.set_title(label, fontsize=10)
        ax.set_xticks(summary.fleet)
        ax.set_ylim(bottom=0)
        tidy(ax)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def convergence_figure(iterations, colours, out):
    """Per iteration, one line per shuttle run: share of trips choosing the shuttle (mode choice, both kinds),
    rides served, rejected share, mean wait."""
    iterations = iterations.copy()
    if all(f"share_{m}" in iterations for m in SHUTTLE_MODES):
        iterations["chosen_pct"] = 100.0 * iterations[[f"share_{m}" for m in SHUTTLE_MODES]].sum(axis=1)
    panels = [(c, label) for c, label in [("chosen_pct", "trips choosing the shuttle (% of all)"),
                                         ("rides", "shuttle rides served per day"),
                                         ("rejectionRate", "rejected requests (share)"),
                                         ("wait_average", "mean wait (min)")] if c in iterations]
    if not panels:
        return
    fig, axes = plt.subplots(1, len(panels), figsize=(3.6 * len(panels), 3.4))
    for ax, (column, label) in zip(np.atleast_1d(axes), panels):
        for run, colour in colours.items():
            it = iterations[(iterations.run == run) & (iterations.iteration > 0)]
            values = it[column] / 60.0 if column == "wait_average" else it[column]
            ax.plot(it.iteration, values, color=colour, linewidth=2, label=run)
        ax.set_xlabel("iteration")
        ax.set_title(label, fontsize=10)
        ax.set_ylim(bottom=0)
        tidy(ax)
    np.atleast_1d(axes)[0].legend(frameon=False, title="run")
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def shift_figure(shift, colours, out, min_change=20.0):
    """Change in trips per day by main mode, study area, one bar per run (modes that move by >= min_change)."""
    area = shift[shift.group == "area"].pivot(index="main_mode", columns="run", values="trips_change").fillna(0.0)
    area = area[area.abs().max(axis=1) >= min_change]
    if area.empty:
        return
    area = area.loc[area.mean(axis=1).sort_values().index]
    runs = [r for r in colours if r in area.columns]
    height = 0.8 / len(runs)
    fig, ax = plt.subplots(figsize=(7, 0.5 + 0.45 * len(area) * max(1, len(runs) / 2)))
    for i, run in enumerate(runs):
        y = np.arange(len(area)) + (i - (len(runs) - 1) / 2) * height
        ax.barh(y, area[run], height=height * 0.9, color=colours[run], label=run)
    ax.axvline(0, color="#555555", linewidth=0.8)
    ax.set_yticks(np.arange(len(area)))
    ax.set_yticklabels(area.index)
    ax.set_xlabel("change in trips per day against the reference (study area)")
    ax.grid(axis="x", color="#dddddd", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, title="run")
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", required=True, help="folder with one subfolder per run")
    ap.add_argument("--reference", required=True)
    ap.add_argument("--policies", nargs="+", required=True)
    ap.add_argument("--scenario", required=True, help="scenario copy, for the study area")
    ap.add_argument("--stops", required=True, help="shuttle_stops.csv from shuttle_inputs.py")
    ap.add_argument("--settlements", nargs="+", default=sc.DEFAULT_AREA)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    area = sc.load_study_area(args.scenario, args.settlements)["area"]
    stops = pd.read_csv(args.stops)
    colours = {run: RUN_COLOURS[i % len(RUN_COLOURS)] for i, run in enumerate(args.policies)}
    shares, by_hour, legs, drt, iterations, rejected, use = [], [], [], [], [], [], []
    for run in [args.reference] + args.policies:
        run_dir = os.path.join(args.runs, run)
        scale = 1.0 / sample_size(run_dir)
        trips = read_trips(run_dir, area, stops)
        shares.append(mode_shares(trips, scale, run))
        iterations.append(iteration_stats(run_dir, run))
        if run == args.reference:
            continue
        if scale > 1.0:
            print(f"warning: {run} is a sampled run (x{scale:.0f}); its shuttle results do not scale")
        s = trips[trips.main_mode.isin(SHUTTLE_MODES)]
        by_hour.append(s.groupby(["main_mode", "hour"]).size().mul(scale).rename("trips").reset_index()
                       .assign(run=run))
        legs.append(shuttle_legs(run_dir, scale, run))
        drt.append(drt_stats(run_dir, run))
        rejected.append(rejections_by_time(run_dir, run))
        use.append(stop_use(run_dir, run, stops))

    shares = pd.concat(shares, ignore_index=True)
    shift = mode_shift(shares, args.reference)
    by_hour = pd.concat(by_hour, ignore_index=True)
    legs = pd.DataFrame([x for x in legs if x])
    drt = pd.DataFrame([x for x in drt if x])
    iterations = pd.concat(iterations, ignore_index=True)
    rejected = [x for x in rejected if x is not None]
    rejected = pd.concat(rejected, ignore_index=True) if rejected else None
    use = [x for x in use if x is not None]
    use = pd.concat(use, ignore_index=True) if use else None
    trips_per_day = by_hour.groupby("run").trips.sum()

    shares.to_csv(os.path.join(args.out, "mode_shares.csv"), index=False)
    shift.to_csv(os.path.join(args.out, "mode_shift.csv"), index=False)
    by_hour.to_csv(os.path.join(args.out, "shuttle_by_hour.csv"), index=False)
    legs.to_csv(os.path.join(args.out, "shuttle_legs.csv"), index=False)
    iterations.to_csv(os.path.join(args.out, "iteration_stats.csv"), index=False)
    if rejected is not None:
        rejected.to_csv(os.path.join(args.out, "rejections_by_time.csv"), index=False)
    if use is not None:
        use.to_csv(os.path.join(args.out, "stop_use.csv"), index=False)
    summary = pd.DataFrame({"run": args.policies})
    summary["shuttle_trips"] = summary.run.map(trips_per_day).fillna(0.0)
    for mode in SHUTTLE_MODES:
        summary[f"{mode}_trips"] = summary.run.map(
            by_hour[by_hour.main_mode == mode].groupby("run").trips.sum()).fillna(0.0)
    # Trips per day that vanish against the reference (an agent whose shuttle request is rejected is aborted
    # by MATSim and makes no further trips that day), by trip group.
    totals = shares.groupby(["group", "run"]).trips.sum().unstack()
    for group in ("area", "outside"):
        summary[f"{group}_trips_change"] = summary.run.map(totals.loc[group] - totals.loc[group, args.reference])
    if not legs.empty:
        summary = summary.merge(legs, on="run", how="left")
    if not drt.empty:
        drt.to_csv(os.path.join(args.out, "drt_stats.csv"), index=False)
        summary = summary.merge(drt, on="run", how="left")
        cost = costs(drt)
        if cost is not None:
            cost.to_csv(os.path.join(args.out, "costs.csv"), index=False)
    else:
        cost = None
    summary.to_csv(os.path.join(args.out, "summary.csv"), index=False)

    if not by_hour.empty:
        hourly_figure(by_hour, rejected, colours, os.path.join(args.out, "shuttle_by_hour.png"))
    if "vehicles" in summary and summary.vehicles.nunique() > 1:  # not for variants of one fleet
        fleet_figure(summary.assign(fleet=summary.vehicles).sort_values("fleet"),
                     os.path.join(args.out, "fleet_tradeoff.png"))
    convergence_figure(iterations, colours, os.path.join(args.out, "convergence.png"))
    shift_figure(shift, colours, os.path.join(args.out, "mode_shift.png"))

    pd.set_option("display.width", 220)
    print("== shuttle runs")
    print(summary.round(3).T.to_string(header=False))
    if cost is not None:
        print("== costs (CHF, last iteration; per ride served)")
        print(cost.pivot(index="run", columns="case", values=["cost_per_day_chf", "cost_per_ride_chf"])
              .reindex(args.policies).round(1).to_string())
    for group in ("area", "outside"):
        print(f"== mode shift, group '{group}' (trips per day, change against the reference)")
        g = shift[(shift.group == group) & (shift.trips_change.abs() > 0)]
        if g.empty:
            print("no change")
            continue
        print(g.pivot(index="main_mode", columns="run", values="trips_change").round(0).to_string())
        print("share change (percentage points):")
        print(g.pivot(index="main_mode", columns="run", values="share_change_pp").round(3).to_string())


if __name__ == "__main__":
    main()
