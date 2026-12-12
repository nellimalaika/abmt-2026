"""Step 2c: where public transport serves people badly, by settlement.

Combines the two views of step 2:
- place view: the ARE quality class at every resident's home. With --are-gpkg it is the
  official class published by ARE (the 2026 edition matches the model's 2026 timetable);
  without it, the class computed from the model timetable by service_quality.py;
- trip view (trip_gaps.py): trips for which public transport offers no connection.

Homes are grouped into settlements: homes less than 400 m apart belong to the same
settlement (single linkage on the 10% sample). A settlement is named after the stop
nearest to its centre. A trip end counts for a settlement if it lies within 400 m of one
of its homes. The bus and funicular lines listed for a settlement stop within 500 m of
one of its homes; lines marked * are weak lines from step 1 (under 4 passengers on board).

Settlements with fewer than 10 simulated residents (100 people at full scale) are not
listed individually in the table; they are summed in one row. The map table keeps
settlements from 3 simulated residents (30 people), with centres rounded to 100 m.

Usage, from this folder, after line_evaluation.py, service_quality.py and trip_gaps.py:

  python gap_summary.py --scenario ../../scenario_inputs --results results --out results/gap_summary       --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg

Only activity number, type and coordinates are read from the activities file.
"""

import argparse
import collections
import os

import numpy as np
import pandas as pd

import line_evaluation as le
import service_quality as sq

SCALE = sq.SCALE
LINK_M = 400.0
LINE_M = 500.0
MIN_RESIDENTS = 10          # simulated residents, for the table
MAP_MIN = 3                 # simulated residents, for the maps (30 people at full scale)
EVENING = (20 * 3600, 24 * 3600)


class UnionFind:
    def __init__(self, n):
        self.parent = np.arange(n)

    def find(self, i):
        root = i
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[i] != root:
            self.parent[i], i = root, self.parent[i]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def buckets(x, y, size):
    table = collections.defaultdict(list)
    for i, key in enumerate(zip((x // size).astype(int), (y // size).astype(int))):
        table[key].append(i)
    return {k: np.array(v) for k, v in table.items()}


def neighbours(table, key):
    kx, ky = key
    parts = [table.get((kx + dx, ky + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    parts = [p for p in parts if p is not None]
    return np.concatenate(parts) if parts else np.array([], dtype=int)


def settlements(x, y):
    """Single-linkage clusters of points closer than LINK_M."""
    uf = UnionFind(len(x))
    table = buckets(x, y, LINK_M)
    for key, members in table.items():
        cand = neighbours(table, key)
        for i in members:
            close = cand[np.hypot(x[cand] - x[i], y[cand] - y[i]) < LINK_M]
            for j in close:
                uf.union(i, j)
    return np.array([uf.find(i) for i in range(len(x))])


def nearest_within(px, py, x, y, labels, radius):
    """Label of the nearest point within radius, or -1."""
    table = buckets(x, y, radius)
    out = np.full(len(px), -1)
    for k, (a, b) in enumerate(zip(px, py)):
        cand = neighbours(table, (int(a // radius), int(b // radius)))
        if len(cand):
            d = np.hypot(x[cand] - a, y[cand] - b)
            j = d.argmin()
            if d[j] < radius:
                out[k] = labels[cand[j]]
    return out


def lines_near(settlement_homes, stops, routes, weak):
    """Bus and funicular lines with a stop within LINE_M of a settlement's homes."""
    stop_lines = collections.defaultdict(set)
    for r in routes:
        if r["mode"] in ("bus", "funicular"):
            for s, _, _ in r["profile"]:
                stop_lines[s].add(r["line_name"])
    sid = [s for s in stops if s in stop_lines]
    sx = np.array([stops[s]["x"] for s in sid])
    sy = np.array([stops[s]["y"] for s in sid])
    result = {}
    for label, (hx, hy) in settlement_homes.items():
        names = set()
        for a, b in zip(hx, hy):
            for k in np.nonzero(np.hypot(sx - a, sy - b) < LINE_M)[0]:
                names |= stop_lines[sid[k]]
        result[label] = " ".join(sorted((n + ("*" if n in weak else "") for n in names),
                                        key=lambda n: (len(n), n)))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--results", required=True, help="folder with line_evaluation/, service_quality/, trip_gaps/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--are-gpkg", help="official ARE GeoPackage; its classes replace the model's own")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    output = os.path.join(args.scenario, "simulation_output")

    # Homes and their quality class (stop categories from service_quality.py)
    boundary = le.read_boundary(os.path.join(args.scenario, "Boundary", "neuchatel.shp"))
    stops, routes = le.read_schedule(os.path.join(output, "output_transitSchedule.xml.gz"))
    cats = pd.read_csv(os.path.join(args.results, "service_quality", "stop_categories.csv"))
    area_cat = dict(zip(cats.area, cats.category))
    sid = list(stops)
    sx = np.array([stops[s]["x"] for s in sid])
    sy = np.array([stops[s]["y"] for s in sid])
    scat = np.array([area_cat[stops[s]["area"]] for s in sid])
    acts = pd.read_csv(os.path.join(output, "output_activities.csv.gz"), sep=";",
                       usecols=["activity_number", "activity_type", "coord_x", "coord_y"])
    homes = acts[(acts.activity_number == 1) & (acts.activity_type == "home")]
    homes = homes[[boundary.contains(le_point) for le_point in map(sq.Point, homes.coord_x, homes.coord_y)]]
    hx, hy = homes.coord_x.values, homes.coord_y.values
    cls_model = sq.assign_classes(hx, hy, sx, sy, scat)
    if args.are_gpkg:
        bounds = (hx.min() - 2000, hy.min() - 2000, hx.max() + 2000, hy.max() + 2000)
        cls = sq.official_classes(hx, hy, *sq.read_are_polygons(args.are_gpkg, bounds))
    else:
        cls = cls_model
    label = settlements(hx, hy)

    # Trip ends
    trips = pd.read_csv(os.path.join(args.results, "trip_gaps", "trips_classified.csv.gz"),
                        usecols=["start_x", "start_y", "end_x", "end_y", "departure_time", "no_connection",
                                 "pt_found", "ratio", "main_mode"])
    ends = []
    for x, y in (("start_x", "start_y"), ("end_x", "end_y")):
        e = trips[[x, y, "departure_time", "no_connection", "ratio", "main_mode"]].rename(columns={x: "x", y: "y"})
        ends.append(e)
    ends = pd.concat(ends, ignore_index=True)
    ends["settlement"] = nearest_within(ends.x.values, ends.y.values, hx, hy, label, LINK_M)
    ends["day"] = (ends.departure_time >= sq.WINDOW[0]) & (ends.departure_time < sq.WINDOW[1])
    ends["evening"] = (ends.departure_time >= EVENING[0]) & (ends.departure_time < EVENING[1])

    # Weak lines from step 1
    lines = pd.read_csv(os.path.join(args.results, "line_evaluation", "line_summary.csv"))
    weak = set(lines[(lines["mode"].isin(["bus", "funicular"])) & (lines.departures >= 10)
                     & (lines.avg_occupancy < 4)].line_name.astype(str))

    # Aggregate
    h = pd.DataFrame({"settlement": label, "x": hx, "y": hy, "cls": cls, "cls_model": cls_model})
    g = h.groupby("settlement")
    s = pd.DataFrame({"sim_residents": g.size(), "x": g.x.mean(), "y": g.y.mean()})
    for k, c in enumerate(sq.CLASSES):
        s[f"share_{c}"] = g.cls.apply(lambda v, k=k: (v == k).mean())
    s["share_none_model"] = g.cls_model.apply(lambda v: (v == 4).mean())
    s["residents"] = s.sim_residents * SCALE
    eg = ends[ends.settlement >= 0].groupby("settlement")
    s["trip_ends"] = eg.size() * SCALE
    s["day_trip_ends"] = eg.day.sum() * SCALE
    s["evening_trip_ends"] = eg.evening.sum() * SCALE
    s["no_connection_day_share"] = eg.apply(lambda d: d.no_connection[d.day].mean())
    s["no_connection_evening_share"] = eg.apply(lambda d: d.no_connection[d.evening].mean())
    s["median_ratio"] = eg.ratio.median()
    s["pt_share"] = eg.apply(lambda d: (d.main_mode == "pt").mean())
    d = np.hypot(sx[None, :] - s.x.values[:, None], sy[None, :] - s.y.values[:, None])
    s["name"] = [stops[sid[j]]["name"].split(",")[0].split(".link:")[0] for j in d.argmin(1)]
    big = s.sim_residents >= MIN_RESIDENTS
    near = lines_near({k: (h.x.values[label == k], h.y.values[label == k]) for k in s.index[big]},
                      stops, routes, weak)
    s["bus_lines"] = pd.Series(near)

    listed = s[big].drop(columns="sim_residents").sort_values("residents", ascending=False)
    small = s[~big]
    rest = pd.DataFrame([{
        "name": f"{len(small)} small settlements (under {MIN_RESIDENTS * SCALE:.0f} residents each)",
        "residents": small.residents.sum(),
        **{f"share_{c}": (small[f"share_{c}"] * small.residents).sum() / small.residents.sum() for c in sq.CLASSES},
    }])
    table = pd.concat([listed, rest], ignore_index=True)
    table.to_csv(os.path.join(args.out, "settlements.csv"), index=False)
    # For the maps: settlements with at least MAP_MIN simulated residents, centres rounded to 100 m
    mapped = s[s.sim_residents >= MAP_MIN].drop(columns=["sim_residents", "bus_lines"]).copy()
    mapped[["x", "y"]] = mapped[["x", "y"]].round(-2)
    mapped.to_csv(os.path.join(args.out, "settlements_map.csv"), index=False)
    by_hour = trips.assign(hour=(trips.departure_time // 3600).clip(upper=24).astype(int)).groupby("hour")
    pd.DataFrame({"trips": by_hour.size() * SCALE, "no_connection_share": by_hour.no_connection.mean()}
                 ).to_csv(os.path.join(args.out, "no_connection_by_hour.csv"))

    # Ranking for the write-up: residents without a class, and evening trips without a connection
    table["residents_no_class"] = table.residents * table.share_none
    table["residents_D_or_none"] = table.residents * (table.share_D + table.share_none)
    pd.set_option("display.width", 230)
    pd.set_option("display.max_colwidth", 40)
    cols = ["name", "residents", "share_none", "share_none_model", "share_D", "no_connection_day_share",
            "no_connection_evening_share", "evening_trip_ends", "median_ratio", "pt_share", "bus_lines"]
    print(f"settlements: {len(s)}; listed (>= {MIN_RESIDENTS * SCALE:.0f} residents): {big.sum()}")
    print("classes from:", args.are_gpkg or "model timetable")
    print("residents per class:", (pd.Series(cls).value_counts().sort_index() * SCALE).to_dict(),
          "model:", (pd.Series(cls_model).value_counts().sort_index() * SCALE).to_dict())
    size = pd.cut(s.residents, [0, 100, 5000, np.inf], right=False,
                  labels=["under 100", "100 to 5,000", "5,000 or more"])
    print(s.assign(no_class=s.residents * s.share_none, size=size).groupby("size", observed=True)
          .agg(settlements=("residents", "size"), residents=("residents", "sum"), no_class=("no_class", "sum")))
    print("residents in small settlements:", small.residents.sum())
    print("== by residents without a class")
    print(table.sort_values("residents_no_class", ascending=False)[cols].head(25).round(2).to_string(index=False))
    print("== by residents in class D or without a class")
    print(table.sort_values("residents_D_or_none", ascending=False)[cols].head(15).round(2).to_string(index=False))
    print("== by evening no-connection share (>= 200 evening trip ends)")
    print(table[table.evening_trip_ends >= 200].sort_values("no_connection_evening_share", ascending=False)[cols]
          .head(20).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
