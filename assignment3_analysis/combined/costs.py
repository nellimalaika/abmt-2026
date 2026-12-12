"""Decision 10: costs per day, per ride and per passenger, in the same table layout for both services.

Usage, from this folder in WSL (python = ~/projects/AgentBased/.venv/bin/python):

  python costs.py --reference <reference run> --runs <run> [...] --out results/costs
  python costs.py --preset old --services lelocle --reference ../../../scenario_inputs/runs/lelocle_b0regel \
      --runs ../../../scenario_inputs/runs/lelocle_f8 --out results/old_lelocle_costs

Shuttle cost. All-in rates per vehicle-hour in service (vehicle, staff, administration, IT; no separate
rate per km), docs/shuttle_reference_services.md, section 5: CHF 60 with professional drivers (PostAuto/RBS
estimates for planned Bern services, 52-68) and CHF 35 with volunteer drivers (mybuxi, measured). Every
vehicle counts for its full service hours, busy or idle: vehicle-hours = the fleet's totalServiceDuration
from drt_vehicle_stats_<mode>.csv. Rides = mean over iterations 41-60 (as in measures.py).

Bus cost saved (services with a removed line, i.e. Le Locle). The removed runs are the departures of the
line in the reference schedule whose first departure lies in the window (09:00 <= t < 15:00); if a policy
schedule is available they are checked against the runs it no longer has. The same runs
(common.removed_departures) define the "lost their bus" group of measures.py and winners_losers.py.
- bus-km: length of each run's network route (link lengths of the input network), summed over the runs.
- timetable hours: from the first departure to the arrival at the last stop, summed over the runs.
- production hours: timetable hours x production_hour_factor (turnaround, layover and positioning).
- rates from bus_cost_rate.json (this folder; written by the bus cost rate work, see
  ../docs/bus_cost_rate.md): chf_per_bus_km (central), the low end of range_chf_per_bus_km, and
  chf_per_bus_hour (per production hour). If the file is missing, the script uses no rate and marks the
  bus columns as missing (placeholder rows), so the layout stays the same.
  bus cost saved = bus-km x rate per km, or production hours x rate per hour (one row per rate case).

Table (costs.csv, costs.md), one row per run, service, driver case and bus rate case:
  vehicle-hours, rides a day, shuttle cost a day, bus-km and production hours removed, bus cost saved a day,
  net cost a day = shuttle cost - bus cost saved, shuttle cost per ride, net cost per passenger = net cost /
  shuttle rides. For Entre-deux-Lacs nothing is removed, so net cost = shuttle cost and net cost per
  passenger = cost per ride.
removed_bus_runs.csv: the removed runs per route (runs, km and minutes per run, totals).

Schedules: --reference-schedule (default: the reference run's output_transitSchedule.xml.gz, else the
scenario's input schedule) and --policy-schedule (default: the run's output_transitSchedule.xml.gz; for the
old preset the Le Locle package's schedule without the 72 runs).
"""

import argparse
import json
import os

import numpy as np
import pandas as pd

import common as cm

SHUTTLE_RATES = {"professional drivers": 60.0, "volunteer drivers": 35.0}   # CHF per vehicle-hour in service
BUS_RATE_FILE = os.path.join(cm.HERE, "bus_cost_rate.json")
OLD_POLICY_SCHEDULE = os.path.join(cm.ANALYSIS, "results", "le_locle_piora", "inputs", "fahrplan_ohne_342_09_15.xml.gz")


def removed_runs(service, ref_schedule, policy_schedule, network):
    """Removed runs per route (common.removed_departures), and whether the policy schedule confirms them."""
    routes = cm.line_routes(ref_schedule, service.removed_line)
    lengths = cm.link_lengths(network, {l for r in routes for l in r["links"]})
    runs = cm.removed_departures(service, ref_schedule, routes)
    removed = set(zip(runs.route, runs.departure))
    check = "not checked (no policy schedule)"
    if policy_schedule and os.path.exists(policy_schedule):
        try:
            left = {(r["route"], d) for r in cm.line_routes(policy_schedule, service.removed_line)
                    for d, _, _ in r["departures"]}
        except SystemExit:
            left = set()
        gone = {(r["route"], d) for r in routes for d, _, _ in r["departures"]} - left
        check = (f"confirmed by {os.path.basename(policy_schedule)}" if gone == removed else
                 f"MISMATCH with {os.path.basename(policy_schedule)}: {len(gone)} runs missing there, "
                 f"{len(removed)} in the window")
    rows = []
    for r in routes:
        n = sum((r["route"], d) in removed for d, _, _ in r["departures"])
        if n:
            km = sum(lengths[l] for l in r["links"]) / 1000.0
            rows.append(dict(route=r["route"], mode=r["mode"], runs=n, km_per_run=km, minutes_per_run=r["duration_s"] / 60.0,
                             bus_km=n * km, timetable_hours=n * r["duration_s"] / 3600.0))
    return pd.DataFrame(rows), check


def bus_rates(path):
    """Rate cases from bus_cost_rate.json: (name, CHF per bus-km or None, CHF per production hour or None),
    the production-hour factor, the source text and whether the rates are placeholders."""
    if not os.path.exists(path):
        print(f"PLACEHOLDER: {path} not found; bus cost saved left empty")
        return [("bus rate missing (placeholder)", None, None)], np.nan, "placeholder: bus_cost_rate.json missing", True
    with open(path, encoding="utf-8") as f:
        j = json.load(f)
    cases = []
    if j.get("chf_per_bus_km") is not None:
        cases.append((f"per bus-km, central (CHF {j['chf_per_bus_km']:g})", float(j["chf_per_bus_km"]), None))
    low = (j.get("range_chf_per_bus_km") or [None])[0]
    if low is not None and low != j.get("chf_per_bus_km"):
        cases.append((f"per bus-km, low (CHF {low:g})", float(low), None))
    if j.get("chf_per_bus_hour") is not None:
        cases.append((f"per production hour (CHF {j['chf_per_bus_hour']:g})", None, float(j["chf_per_bus_hour"])))
    factor = float(j.get("production_hour_factor", np.nan))
    return cases, factor, j.get("source", ""), False


def shuttle_figures(run_dir, service, first, last):
    """Vehicle-hours in service and rides a day (means over the settled iterations), or None."""
    cust = cm.drt_file(run_dir, "drt_customer_stats_{mode}.csv", service.drt_mode)
    veh = cm.drt_file(run_dir, "drt_vehicle_stats_{mode}.csv", service.drt_mode)
    if cust is None or veh is None:
        return None
    c = cust[(cust.iteration >= first) & (cust.iteration <= last)]
    v = veh[(veh.iteration >= first) & (veh.iteration <= last)]
    return dict(vehicles=float(v.vehicles.mean()), vehicle_hours=float(v.totalServiceDuration.mean()) / 3600.0,
                rides=float(c.rides.mean()), rides_last_iteration=float(cust.rides.iloc[-1]))


def markdown(table):
    cols = list(table.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in table.itertuples(index=False):
        lines.append("| " + " | ".join("–" if (isinstance(v, float) and np.isnan(v)) else
                                       (f"{v:,.1f}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cm.add_common_args(ap)
    ap.add_argument("--iterations", nargs=2, type=int, default=list(cm.SETTLED), metavar=("FIRST", "LAST"))
    ap.add_argument("--bus-rate", default=BUS_RATE_FILE, help="bus_cost_rate.json (default: this folder)")
    ap.add_argument("--reference-schedule", help="schedule with the line (default: see the docstring)")
    ap.add_argument("--policy-schedule", help="schedule without the removed runs (default: see the docstring)")
    ap.add_argument("--network", help="network for the route lengths (default: the scenario's input network)")
    args = ap.parse_args()
    services, _ = cm.service_map(args)
    os.makedirs(args.out, exist_ok=True)
    first, last = args.iterations
    cases, factor, source, placeholder = bus_rates(args.bus_rate)
    network = args.network or os.path.join(args.scenario, "neuchatel_network.xml.gz")
    ref_schedule = args.reference_schedule or cm.reference_schedule(args.reference, args.scenario)

    removed_tables, rows = [], []
    for run_dir in args.runs:
        name = cm.run_name(run_dir)
        policy = args.policy_schedule or (os.path.join(run_dir, "output_transitSchedule.xml.gz")
                                          if os.path.exists(os.path.join(run_dir, "output_transitSchedule.xml.gz"))
                                          else (OLD_POLICY_SCHEDULE if args.preset == "old" else None))
        for key, s in services.items():
            fig = shuttle_figures(run_dir, s, first, last)
            if fig is None:
                print(f"note: {name} has no DRT statistics for {s.drt_mode}; left out")
                continue
            bus_km = prod_h = timetable_h = 0.0
            runs = 0
            check = "no line removed"
            if s.removed_line:
                rr, check = removed_runs(s, ref_schedule, policy, network)
                removed_tables.append(rr.assign(run=name, service=key))
                bus_km, timetable_h, runs = rr.bus_km.sum(), rr.timetable_hours.sum(), int(rr.runs.sum())
                prod_h = timetable_h * factor
                print(f"{name} / {key}: {runs} runs removed, {bus_km:.1f} bus-km, {timetable_h:.2f} timetable h, "
                      f"{prod_h:.2f} production h (factor {factor:g}); {check}")
            for driver, rate in SHUTTLE_RATES.items():
                shuttle = fig["vehicle_hours"] * rate
                for case, per_km, per_h in (cases if s.removed_line else [("no line removed", None, None)]):
                    if not s.removed_line:
                        saved = 0.0
                    elif per_km is not None:
                        saved = bus_km * per_km
                    elif per_h is not None:
                        saved = prod_h * per_h
                    else:
                        saved = np.nan
                    net = shuttle - saved
                    rows.append(dict(run=name, service=key, drivers=driver, bus_rate=case,
                                     vehicles=fig["vehicles"], vehicle_hours=fig["vehicle_hours"],
                                     rides_per_day=fig["rides"], shuttle_cost_per_day=shuttle,
                                     bus_runs_removed=runs, bus_km_removed=bus_km, bus_production_hours_removed=prod_h,
                                     bus_cost_saved_per_day=saved, net_cost_per_day=net,
                                     shuttle_cost_per_ride=shuttle / fig["rides"] if fig["rides"] else np.nan,
                                     net_cost_per_passenger=net / fig["rides"] if fig["rides"] else np.nan,
                                     removed_runs_check=check))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(args.out, "costs.csv"), index=False)
    if removed_tables:
        pd.concat(removed_tables, ignore_index=True).to_csv(os.path.join(args.out, "removed_bus_runs.csv"), index=False)
    show = table.drop(columns=["removed_runs_check"]) if not table.empty else table
    with open(os.path.join(args.out, "costs.md"), "w", encoding="utf-8") as f:
        f.write(f"CHF a day; rides = mean of iterations {first}-{last}. Shuttle: CHF 60 / 35 per vehicle-hour in service. "
                f"Bus rates from {os.path.basename(args.bus_rate)}"
                f"{' (PLACEHOLDER: file missing)' if placeholder else ''}; production-hour factor {factor:g}. "
                f"Source: {source}\n\n" + markdown(show))
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 40)
    print(show.round(1).to_string(index=False))
    if removed_tables:
        print("\n== removed bus runs")
        print(pd.concat(removed_tables, ignore_index=True).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
