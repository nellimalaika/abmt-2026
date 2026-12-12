"""Decision 11: one common set of measures for both shuttles, per run and service.

Usage, from this folder in WSL (python = ~/projects/AgentBased/.venv/bin/python):

  # combined runs (services edl and lelocle in one run)
  python measures.py --reference ../../../scenario_inputs/runs/<combined reference> \
      --runs ../../../scenario_inputs/runs/<combined run> [...] --out results/measures

  # old runs of 10-11 December (mode names of the time), one service each
  python measures.py --preset old --services edl --reference ../../../scenario_inputs/runs/reference \
      --runs ../../../scenario_inputs/runs/c-2.4_f2 --out results/old_edl
  python measures.py --preset old --services lelocle --reference ../../../scenario_inputs/runs/lelocle_b0regel \
      --runs ../../../scenario_inputs/runs/lelocle_f8 --out results/old_lelocle

Definitions (all per day; a shuttle's figures are the same per day and per service window):

Shuttle statistics, from the DRT module's per-iteration files (drt_customer_stats_<mode>.csv,
drt_vehicle_stats_<mode>.csv, drt_sharing_metrics_<mode>.csv), as the mean over iterations 41-60 with
the standard deviation over those iterations, and the value of the last iteration (60):
- requests = rides + rejections; rejected share = rejections / requests.
- rejections by outcome (runs with shuttle_substitutes.csv, decisions 1b/1c of 12 December): since then a
  rejected request no longer aborts the agent; the rest of the trip is routed again from the pickup stop with
  the PT router (walking where nothing is better). Outcome pt or walk = substitute trip; aborted = no route
  found, the agent is aborted as before. Iterations without a row count 0. A note is printed if the last
  iteration's outcomes do not add up to the DRT module's rejections. In the runs before 12 December every
  rejection aborted its agent.
- waits: mean, median, 95th percentile and maximum, from request to pick-up; share above the promised
  maximum = 1 - percentage_WT_below_<10|15> / 100 (only for maximum waits of 10 or 15 min, which the DRT
  module counts); waits above the maximum = rides x that share.
- ride: mean in-vehicle time and distance per ride.
- vehicle-km (all driving), empty share (empty km / vehicle-km), passenger-km per vehicle-km, pooled share
  (rides that share the vehicle with another passenger). In the combined runs of 12 December the DRT module
  wrote the pooling of both shuttles into each mode's drt_sharing_metrics file (identical files, nTotal = the
  rides of both); the script detects this and then gives the pooled share of all shuttles together only.
- vehicle-hours in service = the fleet's totalServiceDuration (every vehicle for its full service hours,
  busy or idle); service hours per vehicle = vehicle-hours / vehicles.
- rides per vehicle-hour = rides / vehicle-hours; rides per vehicle-day = rides / vehicles, with the service
  hours per vehicle next to it (a vehicle-day is 6.25 h in Le Locle, 19.5 h in Entre-deux-Lacs).
- requests a day per 1,000 residents = requests / residents x 1,000. Residents (residents.csv; decision 8
  of 12 December, one rule for both areas) are model residents (baseline 10% sample x 10, first activity
  of the day at home inside the canton) whose home is within the service's walking distance of a stop
  (straight line): 550 m in Entre-deux-Lacs (8,650), 500 m in Le Locle (6,460). The Entre-deux-Lacs study
  area of the calibration (stop_coverage.py, 8,390, docs/shuttle_calibration.md) is no longer the basis;
  residents.csv and measures.md give it once as a note.

Trip measures, from output_trips.csv.gz of the last iteration (iteration 60), matched to the reference by
person and trip number (person ids stay internal):
- shuttle-only and shuttle + train trips (main mode = DRT mode / feeder mode), without substitute trips.
- substitute trips after a rejection, by PT or on foot (runs from 12 December): trips with a DRT-mode leg
  of distance 0 (common.substitute_trips). They keep the shuttle as main mode, so they are taken out of the
  two counts above; by PT if a pt leg follows the rejected leg, else on foot.
- completed trips by residents: residents (as above) are the persons whose first trip starts at one of the
  residents' homes. Change = completed trips in the run - in the reference; split into trips missing
  (persons cut short in the run) and trips gained (persons cut short in the reference). Activity chains are
  fixed, so any change comes from aborted agents (stuckAndAbort).
- noise band (95%): the change the same number of persons shows by chance, from the control group of
  unaffected persons (no trip end within 5 km of any shuttle stop of the map, no trip on the removed line,
  no freight or outside trip): their per-person changes, drawn 4,000 times for a group of the residents'
  size.
- area trips (old definition of shuttle_fleet_runs.md, for comparison only): trips with an end in the
  study area (Entre-deux-Lacs polygon; Le Locle: within the access radius of a stop), all persons.
- agents aborted near the shuttle: persons cut short whose first missing trip (looked up in the run where
  it was completed) has an end within the access radius and departs in the service window; shown for the
  run and for the reference (persons the run lets finish their day). Given next to it (completed_trips.csv):
  the DRT module's rejections of iteration 60 and the rejections that still aborted their agent (no
  substitute route, shuttle_substitutes.csv). In the runs before 12 December every rejection aborted its
  agent; since then only those without a substitute route do, so agents aborted near the shuttle are mostly
  aborted for other reasons (stuck).
- aborted agents by leg mode, from event_summary.csv of each run when present (stuckAndAbort events by
  leg mode and hour, written by the job scripts); the shuttle's own aborts are those with its DRT mode.

Le Locle, line 342 (services with removed_line):
- lost their bus (decision 6 of 12 December): the reference trips with a leg on one of the removed runs,
  i.e. the 72 departures whose first departure lies between 09:00 and 15:00 (common.removed_departures, the
  runs of costs.py / removed_bus_runs.csv). A leg's run is its transit vehicle (vehicle_id of the legs file;
  every departure has its own vehicle). Reported: boardings of those runs, the trips and persons, mean wait,
  ride time and passenger-km. The run's schedule comes from --reference-schedule (default: the reference's
  output_transitSchedule.xml.gz, else the scenario's input schedule).
- against the earlier definition (boarding between 09:00 and 15:00, boarding = leg departure + wait):
  trips in both, only by removed run (boarding at 15:00 or later on a run that started before 15:00), only
  by boarding time (boarding after 09:00 on a run that started before 09:00; no longer in the group).
- former riders kept: share of the group's trips (matched by person and trip number) that use the shuttle
  in the run (shuttle only or shuttle + train, substitute trips not counted), with the rest by mode
  ("rejected, substitute trip" for the substitutes).

Waiting rule on planned routes (decision 5, runs with wait_rule_check.csv): per iteration, the plans
checked before the mobsim, the plans and trips breaking the rule, the plans sent to mode choice, fixed, still
breaking and with no feasible choice; the shares are per checked plan. Mean ± sd over iterations 41-60 and
the last iteration (the rule's compliance on planned routes); one column per run (it covers all agents).
- Mokumflex ratio: shuttle rides a day / reference boardings of the removed runs (Mokumflex kept 15.9 of
  78.1 passengers a day, about 20%; Coutinho et al. 2020). The shuttle's rides include new riders, as
  Mokumflex's did.

Outputs in --out: measures.csv (long: run, service, measure, mean, sd, last iteration), measures.md (the same as
a table, plus the waiting rule), measures_by_iteration.csv, residents.csv, completed_trips.csv,
aborted_by_mode.csv (if any run has event_summary.csv), substitutes_by_iteration.csv (if any run has
shuttle_substitutes.csv), wait_rule.csv and wait_rule_by_iteration.csv (if any run has wait_rule_check.csv),
line342.csv and line342_modes.csv (Le Locle). No person or trip id is written.
"""

import argparse
import os

import numpy as np
import pandas as pd
import shapely

import common as cm

# name, column of the per-iteration table, unit, kind ("drt": mean of 41-60; "trip": iteration 60)
DRT_MEASURES = [
    ("requests", "requests", "per day"),
    ("rides", "rides", "per day"),
    ("rejections", "rejections", "per day"),
    ("rejected share", "rejected_share", "share"),
    ("requests per 1,000 residents", "requests_per_1000", "per day"),
    ("mean wait", "wait_mean_min", "min"),
    ("median wait", "wait_median_min", "min"),
    ("95th percentile wait", "wait_p95_min", "min"),
    ("longest wait", "wait_max_min", "min"),
    ("share of waits above the promised maximum", "wait_over_max_share", "share"),
    ("waits above the promised maximum", "waits_over_max", "per day"),
    ("mean ride time", "ride_min", "min"),
    ("mean ride distance", "ride_km", "km"),
    ("mean direct distance", "direct_km", "km"),
    ("vehicles", "vehicles", "vehicles"),
    ("vehicle-km", "vehicle_km", "per day"),
    ("empty share of vehicle-km", "empty_share", "share"),
    ("passenger-km per vehicle-km", "pkm_per_vkm", "ratio"),
    ("pooled share of rides", "pooled_share", "share"),
    ("pooled share of rides, all shuttles together (not split by mode)", "pooled_share_all_shuttles", "share"),
    ("vehicle-hours in service", "vehicle_hours", "per day"),
    ("service hours per vehicle", "service_hours_per_vehicle", "h"),
    ("rides per vehicle-hour", "rides_per_vehicle_hour", "ratio"),
    ("rides per vehicle-day", "rides_per_vehicle_day", "ratio"),
    # Only for runs with shuttle_substitutes.csv (decisions 1b/1c of 12 December)
    ("rejections with a substitute trip by PT", "substitutes_pt", "per day"),
    ("rejections with a substitute trip on foot", "substitutes_walk", "per day"),
    ("rejections aborted, no substitute route", "substitutes_aborted", "per day"),
]
SUBSTITUTE_OUTCOMES = ("pt", "walk", "aborted")
WAIT_RULE = [   # wait_rule_check.csv (decision 5): label, column
    ("plans checked", "plans_checked"),
    ("plans breaking the waiting rule", "plans_breaking"),
    ("trips breaking the waiting rule", "trips_breaking"),
    ("plans sent to mode choice", "sent_to_mode_choice"),
    ("plans fixed", "fixed"),
    ("plans still breaking the rule", "still_breaking"),
    ("plans with no feasible choice", "no_feasible_choice"),
    ("share of checked plans breaking the rule", "plans_breaking_share"),
    ("share of checked plans still breaking the rule", "still_breaking_share"),
]


def substitutes_by_iteration(substitutes, service, iterations):
    """Rejections of one service by outcome (pt / walk / aborted) per iteration, from shuttle_substitutes.csv;
    iterations without a row count 0."""
    f = substitutes[substitutes.drt_mode == service.drt_mode]
    t = f.pivot_table(index="iteration", columns="outcome", values="travellers", aggfunc="sum")
    t = t.reindex(index=iterations, columns=list(SUBSTITUTE_OUTCOMES)).fillna(0.0)
    return pd.DataFrame({"iteration": iterations,
                         **{f"substitutes_{o}": t[o].to_numpy() for o in SUBSTITUTE_OUTCOMES}})


_SPLIT = {}


def sharing_split_by_mode(run_dir):
    """False if the run has drt_sharing_metrics files for two or more DRT modes with identical content: the
    combined runs of 12 December wrote the pooling of both shuttles into each mode's file (nTotal = the
    rides of both services), so no per-service pooled share can be read from them."""
    if run_dir not in _SPLIT:
        import glob
        contents = []
        for path in sorted(glob.glob(os.path.join(run_dir, "drt_sharing_metrics_*.csv"))):
            with open(path, "rb") as f:
                contents.append(f.read())
        _SPLIT[run_dir] = not (len(contents) > 1 and all(c == contents[0] for c in contents))
        if not _SPLIT[run_dir]:
            print(f"note: {run_name(run_dir)}: the drt_sharing_metrics files of all shuttles are identical; pooled "
                  "share given for all shuttles together, not per service")
    return _SPLIT[run_dir]


def run_name(path):
    return cm.run_name(path)


def drt_iterations(run_dir, service, residents, substitutes=None):
    """Per-iteration shuttle statistics of one service, or None if the run has no DRT files for its mode.
    substitutes: the run's shuttle_substitutes.csv (adds the rejections by outcome) or None."""
    cust = cm.drt_file(run_dir, "drt_customer_stats_{mode}.csv", service.drt_mode)
    veh = cm.drt_file(run_dir, "drt_vehicle_stats_{mode}.csv", service.drt_mode)
    if cust is None or veh is None:
        return None
    t = cust.merge(veh, on="iteration", suffixes=("", "_vehicle"))
    share = cm.drt_file(run_dir, "drt_sharing_metrics_{mode}.csv", service.drt_mode)
    if share is not None:
        t = t.merge(share[["iteration", "poolingRate"]], on="iteration", how="left")
    pooled_split = sharing_split_by_mode(run_dir)
    out = pd.DataFrame({"iteration": t.iteration})
    out["requests"] = t.rides + t.rejections
    out["rides"] = t.rides
    out["rejections"] = t.rejections
    out["rejected_share"] = t.rejections / out.requests.where(out.requests > 0)
    out["requests_per_1000"] = out.requests / residents["residents"] * 1000.0
    out["wait_mean_min"] = t.wait_average / 60.0
    out["wait_median_min"] = t.wait_median / 60.0
    out["wait_p95_min"] = t.wait_p95 / 60.0
    out["wait_max_min"] = t.wait_max / 60.0
    below = f"percentage_WT_below_{service.max_wait_min:.0f}"
    if below in t and float(service.max_wait_min).is_integer():
        out["wait_over_max_share"] = 1.0 - t[below] / 100.0
        out["waits_over_max"] = out.wait_over_max_share * t.rides
    else:
        out["wait_over_max_share"] = out["waits_over_max"] = np.nan
    out["ride_min"] = t.inVehicleTravelTime_mean / 60.0
    out["ride_km"] = t.distance_m_mean / 1000.0
    out["direct_km"] = t.directDistance_m_mean / 1000.0
    out["vehicles"] = t.vehicles
    out["vehicle_km"] = t.totalDistance / 1000.0
    out["empty_share"] = t.totalEmptyDistance / t.totalDistance.where(t.totalDistance > 0)
    out["pkm_per_vkm"] = t.totalPassengerDistanceTraveled / t.totalDistance.where(t.totalDistance > 0)
    if pooled_split:
        out["pooled_share"] = t.poolingRate if "poolingRate" in t else np.nan
    else:   # the DRT module wrote both shuttles' pooling into each mode's file: no per-service value
        out["pooled_share"] = np.nan
        out["pooled_share_all_shuttles"] = t.poolingRate
    out["vehicle_hours"] = t.totalServiceDuration / 3600.0
    out["service_hours_per_vehicle"] = out.vehicle_hours / t.vehicles
    out["rides_per_vehicle_hour"] = t.rides / out.vehicle_hours.where(out.vehicle_hours > 0)
    out["rides_per_vehicle_day"] = t.rides / t.vehicles
    if substitutes is not None:
        out = out.merge(substitutes_by_iteration(substitutes, service, out.iteration.to_numpy()), on="iteration")
        recorded = out[[f"substitutes_{o}" for o in SUBSTITUTE_OUTCOMES]].sum(axis=1)
        last = out.iteration.idxmax()
        if recorded[last] != out.rejections[last]:
            print(f"note: {service.drt_mode}, iteration {out.iteration[last]}: {out.rejections[last]:.0f} rejections in "
                  f"drt_customer_stats, {recorded[last]:.0f} in shuttle_substitutes.csv")
    return out


def wait_rule(run_dir, first, last):
    """wait_rule_check.csv: mean and sd over the settled iterations and the last iteration's value, or None."""
    w = cm.read_wait_rule_check(run_dir)
    if w is None:
        return None, None
    checked = w.plans_checked.where(w.plans_checked > 0) if "plans_checked" in w else np.nan
    if "plans_breaking" in w:
        w["plans_breaking_share"] = w.plans_breaking / checked
    if "still_breaking" in w:
        w["still_breaking_share"] = w.still_breaking / checked
    window = w[(w.iteration >= first) & (w.iteration <= last)]
    final = w[w.iteration == w.iteration.max()].iloc[0]
    rows = [dict(measure=label, unit="share" if col.endswith("share") else "per iteration",
                 mean=float(window[col].mean()), sd=float(window[col].std(ddof=1)) if len(window) > 1 else np.nan,
                 last_iteration=float(final[col]), basis=f"iterations {first}-{last}; last = {int(final.iteration)}")
            for label, col in WAIT_RULE if col in w]
    return rows, w


def settled_summary(it, first, last):
    """Mean and standard deviation over iterations first..last, and the last iteration's value."""
    window = it[(it.iteration >= first) & (it.iteration <= last)]
    if window.empty:
        raise SystemExit(f"no iterations {first}-{last} in the DRT statistics")
    if window.iteration.max() < last:
        print(f"warning: the run stops at iteration {window.iteration.max()}, not {last}")
    final = it[it.iteration == it.iteration.max()].iloc[0]
    return {col: (window[col].mean(), window[col].std(ddof=1), final[col]) for col in it.columns if col != "iteration"}


def area_trip_mask(trips, service, study, stops):
    """Old definition (shuttle_fleet_runs.md): trips with an end in the study area."""
    if service.area == "settlements":
        poly = study["area"]
        return (shapely.contains_xy(poly, trips.start_x.values, trips.start_y.values)
                | shapely.contains_xy(poly, trips.end_x.values, trips.end_y.values))
    d = np.minimum(cm.min_distance(trips.start_x, trips.start_y, stops.x, stops.y),
                   cm.min_distance(trips.end_x, trips.end_y, stops.x, stops.y))
    return d <= service.access_radius_m


def mode_group(main_mode, service):
    """Main mode as reported: the service's two shuttle modes, other shuttles, PT, car, ..."""
    m = str(main_mode)
    if m == service.drt_mode:
        return "shuttle only"
    if m == service.feeder_mode:
        return "shuttle + train"
    return m


def completed_trips(ref, run, counts, service, resident_set, control_changes, study, stops, rejections, events,
                    rejections_aborted=np.nan):
    """Completed trips of the residents, agents aborted near the shuttle, and the old area-trips measure.
    rejections_aborted: rejections that still aborted their agent (no substitute route; last iteration of
    shuttle_substitutes.csv), NaN for runs before 12 December."""
    res = counts[counts.index.isin(resident_set)]
    diff = res.run - res.ref
    lo, hi = cm.sum_noise_band(control_changes, len(res))
    row = dict(residents_persons=len(res), trips_reference=int(res.ref.sum()), trips_run=int(res.run.sum()),
               change=int(diff.sum()), trips_missing=int(-diff[diff < 0].sum()), persons_cut_short=int((diff < 0).sum()),
               trips_gained=int(diff[diff > 0].sum()), persons_cut_short_in_reference=int((diff > 0).sum()),
               noise_band_low=lo, noise_band_high=hi,
               noise_control_persons=len(control_changes),
               noise_control_persons_changed=int((np.asarray(control_changes) != 0).sum()))
    # Agents aborted near the shuttle, in the run and (persons the run lets finish) in the reference
    d = counts.run - counts.ref
    for side, done, complete in (("run", counts.run[d < 0], ref), ("reference", counts.ref[d > 0], run)):
        fm = cm.first_missing(complete, done)
        near = cm.near_service(fm, service, stops)
        persons = set(fm.person[near])
        lost = (counts.ref - counts.run) if side == "run" else (counts.run - counts.ref)
        row[f"aborted_near_shuttle_{side}"] = len(persons)
        row[f"aborted_near_shuttle_{side}_trips"] = int(lost[lost.index.isin(persons)].sum())
        row[f"aborted_near_shuttle_{side}_residents"] = len(persons & resident_set)
    row["all_persons_change"] = int(counts.run.sum() - counts.ref.sum())   # Nelli's "completed trips lost"
    row["drt_rejections_last_iteration"] = rejections
    row["rejections_aborted_last_iteration"] = rejections_aborted
    if events is not None:
        row["shuttle_aborts_events"] = float(events[events.leg_mode == service.drt_mode]["count"].sum())
    else:
        row["shuttle_aborts_events"] = np.nan
    # Old area-trips measure, all persons
    row["area_trips_change"] = int(area_trip_mask(run, service, study, stops).sum()
                                   - area_trip_mask(ref, service, study, stops).sum())
    return row


def line342(ref_legs, ref, run, service, run_dir, rides_mean, rides_last, substitutes=frozenset()):
    """Riders of the removed line-342 runs in the reference ('lost their bus') and what they do in the run.
    substitutes: trip ids of the run's substitute trips (rejected; not kept by the shuttle)."""
    start, end = service.removed_window
    removed = ref_legs[ref_legs.removed_run]
    trips = set(removed.trip_id)
    base = dict(boardings_reference=len(removed), trips_reference=len(trips),
                persons_reference=ref[ref.trip_id.isin(trips)].person.nunique(),
                wait_mean_min=removed.wait_time.mean() / 60.0,
                ride_mean_min=(removed.trav_time - removed.wait_time).mean() / 60.0,
                passenger_km=removed.distance.sum() / 1000.0,
                boardings_reference_in_window=int(ref_legs.in_window.sum()), **cm.group_definitions(ref_legs))
    run_legs = cm.line_legs(run_dir, service.removed_line)
    base["boardings_run_in_window"] = int(((run_legs.boarding >= start) & (run_legs.boarding < end)).sum())
    then = run[run.trip_id.isin(trips)].set_index("trip_id")
    later = set(run_legs.trip_id[run_legs.trip_id.isin(trips)])
    modes = {}
    for t in trips:
        if t not in then.index:
            g = "not completed"
        elif t in substitutes:
            g = "rejected, substitute trip"
        else:
            g = mode_group(then.at[t, "main_mode"], service)
            if g == "pt":
                g = "PT, still on line 342 (a run not removed)" if t in later else "PT, other lines"
        modes[g] = modes.get(g, 0) + 1
    kept = modes.get("shuttle only", 0) + modes.get("shuttle + train", 0)
    base.update(kept_by_shuttle=kept, kept_share=kept / len(trips) if trips else np.nan,
                shuttle_rides_mean_41_60=rides_mean, shuttle_rides_last_iteration=rides_last,
                mokumflex_ratio=rides_mean / len(removed) if len(removed) else np.nan)
    return base, modes


def markdown(table):
    cols = list(table.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in table.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def cell(mean, sd, unit):
    digits = 3 if unit in ("share", "ratio") else 1
    if not np.isfinite(mean):
        return "–"
    if np.isfinite(sd):
        return f"{mean:,.{digits}f} ± {sd:,.{digits}f}"
    return f"{mean:,.{digits}f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cm.add_common_args(ap)
    ap.add_argument("--iterations", nargs=2, type=int, default=list(cm.SETTLED), metavar=("FIRST", "LAST"),
                    help="iterations averaged for the shuttle statistics (default 41 60)")
    ap.add_argument("--reference-schedule", help="schedule with the removed runs (default: the reference's "
                                                 "output_transitSchedule.xml.gz, else the scenario's input schedule)")
    args = ap.parse_args()
    services, everything = cm.service_map(args)
    os.makedirs(args.out, exist_ok=True)
    first, last = args.iterations

    study = cm.baseline_study_area(args.scenario)
    areas = {k: cm.residents(s, args.scenario) for k, s in services.items()}
    stops = {k: cm.read_stops(s.stops) for k, s in services.items()}
    pd.DataFrame([{k: v for k, v in a.items() if k != "homes"} for a in areas.values()]) \
        .to_csv(os.path.join(args.out, "residents.csv"), index=False)

    ref_dir = args.reference
    print(f"reading the reference {cm.run_name(ref_dir)}", flush=True)
    ref = cm.read_trips(ref_dir)
    resident_sets = {k: cm.resident_persons(ref, a) for k, a in areas.items()}
    schedule = args.reference_schedule or cm.reference_schedule(ref_dir, args.scenario)
    line_legs = {k: cm.removed_line_legs(ref_dir, s, schedule) for k, s in services.items() if s.removed_line}
    on_line = set().union(*[set(l.trip_id) for l in line_legs.values()]) if line_legs else set()
    control = cm.unaffected_persons(ref, everything, on_line)
    ref_events = cm.read_event_summary(ref_dir)

    long_rows, iterations, trips_rows, l342_rows, l342_modes, event_rows = [], [], [], [], [], []
    wait_rows, wait_iterations, substitute_files = [], [], []
    if ref_events is not None:
        event_rows.append(ref_events.groupby("leg_mode")["count"].sum().rename(cm.run_name(ref_dir)))
    for run_dir in args.runs:
        name = cm.run_name(run_dir)
        print(f"reading {name}", flush=True)
        run = cm.read_trips(run_dir)
        counts = cm.trip_counts(ref, run)
        control_changes = (counts.run - counts.ref)[counts.index.isin(control)].to_numpy()
        events = cm.read_event_summary(run_dir)
        if events is not None:
            event_rows.append(events.groupby("leg_mode")["count"].sum().rename(name))
        substitutes = cm.read_shuttle_substitutes(run_dir)
        if substitutes is not None:
            substitute_files.append(substitutes.assign(run=name))
        subs = cm.substitute_trips(run_dir, services)
        rule_rows, rule_it = wait_rule(run_dir, first, last)
        if rule_rows is not None:
            wait_rows += [dict(run=name, **r) for r in rule_rows]
            wait_iterations.append(rule_it.assign(run=name))
        for key, s in services.items():
            it = drt_iterations(run_dir, s, areas[key], substitutes)
            rides_mean = rides_last = np.nan
            rejections = rejections_aborted = np.nan
            if it is None:
                print(f"note: {name} has no DRT statistics for {s.drt_mode}; shuttle statistics left out")
            else:
                iterations.append(it.assign(run=name, service=key))
                summary = settled_summary(it, first, last)
                for label, col, unit in DRT_MEASURES:
                    if col not in summary:       # substitute outcomes: only runs with shuttle_substitutes.csv
                        continue
                    mean, sd, final = summary[col]
                    long_rows.append(dict(run=name, service=key, measure=label, unit=unit, mean=mean, sd=sd,
                                          last_iteration=final, basis=f"iterations {first}-{last}"))
                rides_mean, rides_last = summary["rides"][0], summary["rides"][2]
                rejections = summary["rejections"][2]
                if "substitutes_aborted" in summary:
                    rejections_aborted = summary["substitutes_aborted"][2]
            own = subs[subs.service == key]
            served = ~run.trip_id.isin(set(own.trip_id))
            trip_measures = [("shuttle-only trips", int(((run.main_mode == s.drt_mode) & served).sum())),
                             ("shuttle + train trips", int(((run.main_mode == s.feeder_mode) & served).sum()))]
            if len(own) or substitutes is not None:
                trip_measures += [("substitute trips after a rejection, by PT", int((own.substitute == "pt").sum())),
                                  ("substitute trips after a rejection, on foot", int((own.substitute == "walk").sum()))]
            for label, n in trip_measures:
                long_rows.append(dict(run=name, service=key, measure=label, unit="per day", mean=n, sd=np.nan,
                                      last_iteration=n, basis="trips file, last iteration"))
            row = completed_trips(ref, run, counts, s, resident_sets[key], control_changes, study, stops[key],
                                  rejections, events, rejections_aborted)
            trips_rows.append(dict(run=name, service=key, **row))
            for label, col in (("completed trips by residents, change", "change"),
                               ("noise band low (95%)", "noise_band_low"), ("noise band high (95%)", "noise_band_high"),
                               ("trips missing (residents cut short)", "trips_missing"),
                               ("trips gained (residents cut short in the reference)", "trips_gained"),
                               ("agents aborted near the shuttle", "aborted_near_shuttle_run"),
                               ("trips of agents aborted near the shuttle", "aborted_near_shuttle_run_trips"),
                               ("shuttle aborts (event_summary.csv)", "shuttle_aborts_events")):
                long_rows.append(dict(run=name, service=key, measure=label, unit="per day", mean=row[col], sd=np.nan,
                                      last_iteration=row[col], basis="trips file, last iteration"))
            if s.removed_line:
                base, modes = line342(line_legs[key], ref, run, s, run_dir, rides_mean, rides_last, set(own.trip_id))
                l342_rows.append(dict(run=name, service=key, **base))
                l342_modes += [dict(run=name, service=key, mode_in_run=m, trips=n) for m, n in
                               sorted(modes.items(), key=lambda kv: -kv[1])]
                for label, col, unit in (("lost their bus: trips on the removed line-342 runs", "trips_reference",
                                          "per day"),
                                         ("lost their bus, of them boarding 09-15", "trips_in_both", "per day"),
                                         ("trips boarding 09-15 on a run not removed (not in the group)",
                                          "trips_only_by_boarding_time", "per day"),
                                         ("share kept by the shuttle", "kept_share", "share"),
                                         ("shuttle rides / boardings of the removed runs (Mokumflex)",
                                          "mokumflex_ratio", "ratio")):
                    long_rows.append(dict(run=name, service=key, measure=label, unit=unit, mean=base[col], sd=np.nan,
                                          last_iteration=base[col], basis="trips and legs files, last iteration"))
        del run, counts

    long = pd.DataFrame(long_rows)
    long.to_csv(os.path.join(args.out, "measures.csv"), index=False)
    if iterations:
        pd.concat(iterations, ignore_index=True).to_csv(os.path.join(args.out, "measures_by_iteration.csv"), index=False)
    trips = pd.DataFrame(trips_rows)
    trips.to_csv(os.path.join(args.out, "completed_trips.csv"), index=False)
    if l342_rows:
        pd.DataFrame(l342_rows).to_csv(os.path.join(args.out, "line342.csv"), index=False)
        pd.DataFrame(l342_modes).to_csv(os.path.join(args.out, "line342_modes.csv"), index=False)
    if event_rows:
        pd.DataFrame(event_rows).fillna(0).to_csv(os.path.join(args.out, "aborted_by_mode.csv"))
    if substitute_files:
        pd.concat(substitute_files, ignore_index=True).to_csv(os.path.join(args.out, "substitutes_by_iteration.csv"),
                                                              index=False)
    wait_table = None
    if wait_rows:
        pd.DataFrame(wait_rows).to_csv(os.path.join(args.out, "wait_rule.csv"), index=False)
        pd.concat(wait_iterations, ignore_index=True).to_csv(os.path.join(args.out, "wait_rule_by_iteration.csv"),
                                                             index=False)
        w = pd.DataFrame(wait_rows)
        w["cell"] = [f"{cell(m, sd, u)} (last: {cell(f, np.nan, u)})" for m, sd, u, f in
                     zip(w["mean"], w.sd, w.unit, w.last_iteration)]
        wait_table = w.pivot_table(index=["measure", "unit"], columns="run", values="cell", aggfunc="first",
                                   sort=False).reset_index().fillna("–")

    # Readable table: one column per run and service
    long["column"] = long.run + " / " + long.service
    long["cell"] = [cell(m, sd, u) for m, sd, u in zip(long["mean"], long.sd, long.unit)]
    table = long.pivot_table(index=["measure", "unit"], columns="column", values="cell", aggfunc="first", sort=False)
    table = table.reset_index().fillna("–")
    note = (f"Shuttle statistics: mean ± standard deviation over iterations {first}-{last}. Trip measures: last "
            "iteration, against the reference. Definitions in the docstring of measures.py.\n\n"
            "Residents: model residents whose home is within the service's walking distance of a stop (straight "
            "line): " + "; ".join(f"{services[k].label} {a['access_radius_m']:.0f} m, {a['residents']:,.0f}"
                                  for k, a in areas.items()) + ".")
    for a in areas.values():
        if "note_calibration_study_area_residents" in a:
            note += (f" The calibration used the Entre-deux-Lacs study area ({a['note_calibration_study_area_residents']:,.0f} "
                     "residents, ../docs/shuttle_calibration.md); it is no longer the basis.")
    note += "\n\n"
    with open(os.path.join(args.out, "measures.md"), "w", encoding="utf-8") as f:
        f.write(note + markdown(table))
        if wait_table is not None:
            f.write(f"\nWaiting rule on planned routes (decision 5, wait_rule_check.csv): plans checked before the "
                    f"mobsim, mean ± sd over iterations {first}-{last} and the last iteration.\n\n" + markdown(wait_table))
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 60)
    print(table.to_string(index=False))
    if wait_table is not None:
        print("\n== waiting rule on planned routes (wait_rule_check.csv)")
        print(wait_table.to_string(index=False))
    print("\n== completed trips by residents (last iteration)")
    print(trips.T.to_string(header=False))
    if l342_rows:
        print("\n== line 342")
        print(pd.DataFrame(l342_rows).T.to_string(header=False))
        print(pd.DataFrame(l342_modes).to_string(index=False))
    if not event_rows:
        print("\nnote: no event_summary.csv in these runs: aborted agents by leg mode are not available; the trip "
              "files only show agents cut short, not why.")


if __name__ == "__main__":
    main()
