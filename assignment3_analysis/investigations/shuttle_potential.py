"""Where would people use an on-demand shuttle? Take-up in the three simulated shuttles, carried over to
every locality of the model (item 8 of docs/nelli_aenderungsvorschlaege.md, 13 December 2026).

No new simulation. Two steps:

1. Take-up. For each simulated shuttle, the reference trips that could have been shuttle trips ("eligible":
   both trip ends within the walking limit of one of its stops, departure in its service hours, a travel
   mode) and how many of them go by shuttle in the run, by the mode the same trip had in the reference and by
   straight-line distance. A second group, "station trips" (exactly one end near a stop), for shuttle + train.
2. Carry-over. Take-up rates by reference mode and distance band, from the 09:00-15:00 window of the
   simulated shuttles, are applied to all local trips of the reference in that window. A local trip has both
   ends within the walking limit of a public transport stop (bus, tram, funicular; no rail) of the same
   locality; the locality is the part of the stop name before the comma. Three sets of rates: Le Locle, line
   108, Entre-deux-Lacs. The spread between them is the uncertainty of the carry-over.
3. Check. Each simulated shuttle is predicted with the rates of the other two.

Person and trip ids are join keys only; outputs are counts, shares and sums per group. A locality appears only
with at least --min-residents model residents.

Usage (WSL, from assignment3_analysis):
  ../../.venv/bin/python investigations/shuttle_potential.py --reference ../../scenario_inputs/runs/comb_ref \
      --run ../../scenario_inputs/runs/comb_c-2.25_e2_l2_n2 --out results/shuttle_potential
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ANALYSIS, "combined"))
sys.path.insert(0, HERE)
import common as cm                         # noqa: E402
import le_locle_line_screening as ls        # noqa: E402

MODES = ["walk", "car_passenger", "pt", "car", "bike"]
BANDS = [0, 500, 1000, 1500, 2000, 3000, 1e9]
BAND_LABELS = ["under 0.5 km", "0.5-1 km", "1-1.5 km", "1.5-2 km", "2-3 km", "over 3 km"]
WINDOW = (9 * 3600.0, 15 * 3600.0)          # window of the carry-over: the hours of the two town shuttles
ALIASES = {"La Chaux-de-F": "La Chaux-de-Fonds", "Marin": "Marin-Epagnier"}   # shortened names in the schedule
HOURS = [("05-07", 5, 7), ("07-09", 7, 9), ("09-12", 9, 12), ("12-15", 12, 15), ("15-19", 15, 19), ("19-24.5", 19, 24.5)]


def nearest(px, py, qx, qy):
    """Index of and distance to the nearest point q for each point p (chunked)."""
    px, py, qx, qy = map(np.asarray, (px, py, qx, qy))
    idx, dist = np.zeros(len(px), dtype=int), np.full(len(px), np.inf)
    for a in range(0, len(px), 5000):
        d = np.hypot(px[a:a + 5000, None] - qx[None, :], py[a:a + 5000, None] - qy[None, :])
        idx[a:a + 5000], dist[a:a + 5000] = d.argmin(axis=1), d.min(axis=1)
    return idx, dist


def md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:,.1f}" if isinstance(v, float) else f"{v:,}" if isinstance(v, (int, np.integer))
                                       else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reference", required=True)
    ap.add_argument("--run", required=True, help="run with the three shuttles")
    ap.add_argument("--service-map", default=os.path.join(ANALYSIS, "combined", "service_map_line108.json"))
    ap.add_argument("--radius-m", type=float, default=500.0, help="walking limit to a stop in the carry-over")
    ap.add_argument("--min-residents", type=int, default=1000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    args.reference, args.run, args.out = (os.path.abspath(p) for p in (args.reference, args.run, args.out))
    os.makedirs(args.out, exist_ok=True)
    os.chdir(os.path.join(ANALYSIS, "combined"))            # the service map's paths are relative to it
    sm = argparse.Namespace(service_map=args.service_map, preset="combined", set=[], services=None)
    services, _ = cm.service_map(sm)

    ref = cm.read_trips(args.reference)
    run = cm.read_trips(args.run, ["trip_id", "main_mode"]).rename(columns={"main_mode": "mode_run"})
    m = ref.merge(run, on="trip_id", how="left")
    m = m[~m.main_mode.isin(list(cm.NOT_TRAVEL))].reset_index(drop=True)
    m["mode"] = m.main_mode.astype(str).where(m.main_mode.astype(str).isin(MODES), "other")
    m["dist"] = np.hypot(m.end_x - m.start_x, m.end_y - m.start_y)
    m["band"] = pd.cut(m.dist, BANDS, labels=BAND_LABELS, include_lowest=True).astype(str)
    t = m.dep_time.to_numpy()
    in_window = (t >= WINDOW[0]) & (t < WINDOW[1])

    # ------------------------------------------------------------------------------------------ 1. take-up
    takeup, hours, station_rows, cells = [], [], [], {}
    for key, s in services.items():
        stops = cm.read_stops(s.stops)
        near_o = cm.min_distance(m.start_x, m.start_y, stops.x, stops.y) <= s.access_radius_m
        near_d = cm.min_distance(m.end_x, m.end_y, stops.x, stops.y) <= s.access_radius_m
        service_hours = (t >= s.service_window[0]) & (t <= s.service_window[1])
        used = (m.mode_run == s.drt_mode).to_numpy()
        feeder = (m.mode_run == s.feeder_mode).to_numpy()
        local = near_o & near_d & service_hours
        g = m[local].assign(used=used[local])
        for label, col in (("mode in the reference", "mode"), ("straight-line distance", "band")):
            for value, part in g.groupby(col):
                takeup.append(dict(service=s.label, by=label, group=value, eligible=len(part), by_shuttle=int(part.used.sum())))
        takeup.append(dict(service=s.label, by="all", group="all", eligible=len(g), by_shuttle=int(g.used.sum())))
        for label, lo, hi in HOURS:
            part = g[(g.dep_time >= lo * 3600) & (g.dep_time < hi * 3600)]
            if len(part):
                hours.append(dict(service=s.label, hours=label, eligible=len(part), by_shuttle=int(part.used.sum())))
        st = m[(near_o ^ near_d) & service_hours].assign(used=feeder[(near_o ^ near_d) & service_hours])
        for value, part in st.groupby("mode"):
            station_rows.append(dict(service=s.label, group=value, eligible=len(part), by_shuttle_and_train=int(part.used.sum())))
        w = m[local & in_window].assign(used=used[local & in_window])
        cells[key] = w.groupby(["mode", "band"]).used.agg(eligible="size", used="sum")
    takeup = pd.DataFrame(takeup)
    takeup["share_percent"] = (100 * takeup.by_shuttle / takeup.eligible).round(2)
    hours = pd.DataFrame(hours)
    hours["share_percent"] = (100 * hours.by_shuttle / hours.eligible).round(2)
    station = pd.DataFrame(station_rows)
    station["share_percent"] = (100 * station.by_shuttle_and_train / station.eligible).round(2)

    # ------------------------------------------------------------------------------------- 2. carry-over
    all_stops, routes = ls.read_schedule(cm.reference_schedule(args.reference, cm.SCENARIO))
    not_rail = {sid for r in routes if r["mode"] not in ("rail", "train") for sid, _ in r["stops"]}
    sx = np.array([all_stops[s][1] for s in not_rail])
    sy = np.array([all_stops[s][2] for s in not_rail])
    place = np.array([ALIASES.get(all_stops[s][0].split(",")[0].strip(), all_stops[s][0].split(",")[0].strip())
                      for s in not_rail])

    w = m[in_window & (m.dist <= 6000)].reset_index(drop=True)
    io, do = nearest(w.start_x, w.start_y, sx, sy)
    ie, de = nearest(w.end_x, w.end_y, sx, sy)
    w["place"] = place[io]
    w = w[(do <= args.radius_m) & (de <= args.radius_m) & (place[io] == place[ie])]

    homes = m[m.start_activity_type.astype(str) == "home"].drop_duplicates("person")
    ih, dh = nearest(homes.start_x, homes.start_y, sx, sy)
    residents = pd.Series(place[ih][dh <= args.radius_m]).value_counts()

    rates = {}
    for key, c in cells.items():
        r = c.used / c.eligible
        rates[key] = r.where(c.eligible >= 30)        # cells with fewer than 30 eligible trips: no rate
    pooled_mode = {key: (c.groupby("mode").used.sum() / c.groupby("mode").eligible.sum()) for key, c in cells.items()}

    def predict(trips, key):
        """Expected shuttle trips: rate of the cell (mode, distance band), else the mode's rate of that service."""
        counts = trips.groupby(["mode", "band"]).size()
        total = 0.0
        for (mode, band), n in counts.items():
            r = rates[key].get((mode, band), np.nan)
            if np.isnan(r):
                r = pooled_mode[key].get(mode, 0.0)
            total += n * (0.0 if np.isnan(r) else r)
        return total

    rows = []
    for name, part in w.groupby("place"):
        res = int(residents.get(name, 0))
        if res < args.min_residents:
            continue
        p = {key: predict(part, key) for key in services}
        mid = float(np.median(list(p.values())))
        rows.append(dict(locality=name, residents_near_a_stop=res, local_trips_09_15=len(part),
                         walk=int((part["mode"] == "walk").sum()), car_passenger=int((part["mode"] == "car_passenger").sum()),
                         pt=int((part["mode"] == "pt").sum()), car=int((part["mode"] == "car").sum()),
                         over_1_km=int((part.dist > 1000).sum()),
                         **{f"shuttle_trips_rates_{k}": round(v, 1) for k, v in p.items()},
                         shuttle_trips_middle=round(mid, 1), middle_per_1000_residents=round(1000 * mid / res, 1)))
    potential = pd.DataFrame(rows).sort_values("shuttle_trips_middle", ascending=False)

    # ------------------------------------------------------------------------------------------- 3. check
    check = []
    for key, s in services.items():
        c = cells[key]
        actual = int(c.used.sum())
        stops = cm.read_stops(s.stops)
        el = m[in_window & (cm.min_distance(m.start_x, m.start_y, stops.x, stops.y) <= s.access_radius_m)
               & (cm.min_distance(m.end_x, m.end_y, stops.x, stops.y) <= s.access_radius_m)]
        row = dict(service=s.label, eligible_09_15=len(el), by_shuttle_in_the_run=actual)
        for other in services:
            row[f"predicted_with_rates_{other}"] = round(predict(el, other), 1)
        check.append(row)
    check = pd.DataFrame(check)

    takeup.to_csv(os.path.join(args.out, "takeup.csv"), index=False)
    hours.to_csv(os.path.join(args.out, "takeup_by_hours.csv"), index=False)
    station.to_csv(os.path.join(args.out, "takeup_station_trips.csv"), index=False)
    potential.to_csv(os.path.join(args.out, "potential_by_locality.csv"), index=False)
    check.to_csv(os.path.join(args.out, "check.csv"), index=False)
    pd.concat({k: c for k, c in cells.items()}).to_csv(os.path.join(args.out, "cells_09_15.csv"))
    with open(os.path.join(args.out, "potential.md"), "w", encoding="utf-8") as f:
        for title, df in (("Take-up among eligible local trips", takeup), ("Take-up by hours", hours),
                          ("Station trips and shuttle + train", station), ("Check: each shuttle with each set of rates", check),
                          ("Potential by locality, 09:00-15:00", potential.head(30))):
            f.write(f"## {title}\n\n{md(df)}\n\n")
    print(open(os.path.join(args.out, "potential.md"), encoding="utf-8").read())
    print("localities:", len(potential), " local trips 09-15 in them:", int(potential.local_trips_09_15.sum()))


if __name__ == "__main__":
    main()
