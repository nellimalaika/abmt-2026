"""Shuttle design, decision 2 (pick-up at stops): how far homes in the study area are from a stop.

The study area is a list of settlements from gap_summary.py (default: the seven Entre-deux-Lacs
villages) plus all smaller settlements (under 100 residents) within 1 km of them. Settlements are
built and named exactly as in gap_summary.py.

For every resident's home (10% sample, scaled to full size) the script computes the straight-line
distance to the nearest existing public transport stop of any mode, as the ARE quality classes do.
Real walking paths are longer. Reported per settlement:
- residents within 300 m and within 500 m of a stop (the two walking limits under discussion);
- residents without an official ARE class, and how many of them live within 300 m / 500 m of a
  stop. For those, the problem is too few departures, not the distance to a stop;
- the number of existing stops in the area, and how many are served at least hourly (ARE stop
  category I to V, from service_quality.py).

Usage, from this folder, after service_quality.py:

  python stop_coverage.py --scenario ../../scenario_inputs --results results --out results/stop_coverage \
      --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg

Only activity number, type and coordinates are read from the activities file.
"""

import argparse
import os

import numpy as np
import pandas as pd
from shapely.geometry import MultiPoint

import gap_summary as gs
import line_evaluation as le
import service_quality as sq

SCALE = sq.SCALE
LIMITS = (300.0, 500.0)
BANDS = [0, 300, 500, 750, 1000, np.inf]
BAND_LABELS = ["under 300 m", "300 to 500 m", "500 to 750 m", "750 to 1000 m", "1000 m or more"]
HULL_BUFFER_M = 1000.0
DEFAULT_AREA = ["Le Landeron", "Cressier NE", "Cornaux", "Lignières", "Wavre", "Thielle", "Enges"]
HAMLETS = "smaller settlements (under 100 residents each)"


def nearest_distance(px, py, sx, sy):
    out = np.empty(len(px))
    for start in range(0, len(px), 2000):
        d = np.hypot(px[start:start + 2000, None] - sx[None, :], py[start:start + 2000, None] - sy[None, :])
        out[start:start + 2000] = d.min(axis=1)
    return out


def summary_row(name, h):
    row = {"settlement": name, "residents": len(h) * SCALE,
           "median_distance_m": h.dist.median() if len(h) else np.nan}
    for limit in LIMITS:
        row[f"within_{limit:.0f}m"] = (h.dist < limit).sum() * SCALE
    none = h[h.cls == 4]
    row["no_class"] = len(none) * SCALE
    for limit in LIMITS:
        row[f"no_class_within_{limit:.0f}m"] = (none.dist < limit).sum() * SCALE
    return row


def load_study_area(scenario, names):
    """Model homes of the study area, with settlements built and named as in gap_summary.py.

    Returns the canton boundary, the timetable stops (dict and coordinate arrays), all homes in the
    canton with their settlement, the settlement table, the chosen settlements, the area polygon
    (convex hull of their homes plus HULL_BUFFER_M) and the homes in the area with a 'name' column.
    """
    output = os.path.join(scenario, "simulation_output")
    boundary = le.read_boundary(os.path.join(scenario, "Boundary", "neuchatel.shp"))
    stops, _ = le.read_schedule(os.path.join(output, "output_transitSchedule.xml.gz"))
    sid = list(stops)
    sx = np.array([stops[s]["x"] for s in sid])
    sy = np.array([stops[s]["y"] for s in sid])
    acts = pd.read_csv(os.path.join(output, "output_activities.csv.gz"), sep=";",
                       usecols=["activity_number", "activity_type", "coord_x", "coord_y"])
    homes = acts[(acts.activity_number == 1) & (acts.activity_type == "home")]
    homes = homes[[boundary.contains(p) for p in map(sq.Point, homes.coord_x, homes.coord_y)]]
    hx, hy = homes.coord_x.values, homes.coord_y.values
    label = gs.settlements(hx, hy)
    h = pd.DataFrame({"settlement": label, "x": hx, "y": hy})
    g = h.groupby("settlement")
    s = pd.DataFrame({"sim_residents": g.size(), "x": g.x.mean(), "y": g.y.mean()})
    d = np.hypot(sx[None, :] - s.x.values[:, None], sy[None, :] - s.y.values[:, None])
    s["name"] = [stops[sid[j]]["name"].split(",")[0].split(".link:")[0] for j in d.argmin(1)]
    s["big"] = s.sim_residents >= gs.MIN_RESIDENTS

    # The named settlements plus smaller settlements within HULL_BUFFER_M of them
    chosen = s.index[s.big & s["name"].isin(names)]
    missing = set(names) - set(s["name"][chosen])
    if missing:
        raise SystemExit(f"settlements not found: {sorted(missing)}")
    core = h[h.settlement.isin(chosen)]
    area = MultiPoint(list(zip(core.x, core.y))).convex_hull.buffer(HULL_BUFFER_M)
    extra = h[h.settlement.isin(s.index[~s.big])]
    extra = extra[[area.contains(p) for p in map(sq.Point, extra.x, extra.y)]]
    a = pd.concat([core, extra])
    a["name"] = np.where(a.settlement.isin(chosen), a.settlement.map(s["name"]), HAMLETS)
    return dict(boundary=boundary, stops=stops, sx=sx, sy=sy, homes=h, settlements=s,
                chosen=chosen, area=area, area_homes=a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--results", required=True, help="folder with service_quality/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--are-gpkg", required=True, help="official ARE GeoPackage, for the classes at the homes")
    ap.add_argument("--settlements", nargs="+", default=DEFAULT_AREA, help="settlement names from gap_summary.py")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    st = load_study_area(args.scenario, args.settlements)
    sx, sy, area, a = st["sx"], st["sy"], st["area"], st["area_homes"].copy()

    # Distance to the nearest stop and official class at each home
    a["dist"] = nearest_distance(a.x.values, a.y.values, sx, sy)
    bounds = (a.x.min() - 2000, a.y.min() - 2000, a.x.max() + 2000, a.y.max() + 2000)
    a["cls"] = sq.official_classes(a.x.values, a.y.values, *sq.read_are_polygons(args.are_gpkg, bounds))

    # Tables
    order = [n for n in args.settlements] + [HAMLETS]
    rows = [summary_row(n, a[a.name == n]) for n in order]
    rows.append(summary_row("study area", a))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(args.out, "by_settlement.csv"), index=False)

    a["band"] = pd.cut(a.dist, BANDS, right=False, labels=BAND_LABELS)
    bands = pd.DataFrame({
        "residents": a.groupby("band", observed=False).size() * SCALE,
        "no_class": a[a.cls == 4].groupby("band", observed=False).size() * SCALE,
    })
    bands.to_csv(os.path.join(args.out, "distance_bands.csv"))

    cats = pd.read_csv(os.path.join(args.results, "service_quality", "stop_categories.csv"))
    inside = cats[[area.contains(p) for p in map(sq.Point, cats.x, cats.y)]]
    stop_summary = pd.DataFrame([{
        "stops_in_area": len(inside),
        "at_least_hourly": int((inside.category < sq.NO_CATEGORY).sum()),
        "rail_stations": int((inside.rail_departures > 0).sum()),
    }])
    stop_summary.to_csv(os.path.join(args.out, "stop_summary.csv"), index=False)
    stop_list = inside[["name", "category", "rail_departures", "bus_departures", "rail_interval_min",
                        "bus_interval_min", "x", "y"]].sort_values(["category", "name"])
    stop_list.to_csv(os.path.join(args.out, "stops_in_area.csv"), index=False)

    pd.set_option("display.width", 200)
    print("study area:", ", ".join(args.settlements), f"+ smaller settlements within {HULL_BUFFER_M:.0f} m")
    print(table.round(0).to_string(index=False))
    print("== distance from home to the nearest existing stop (straight line)")
    print(bands.to_string())
    print("== existing stops (stop areas) in the area")
    print(stop_summary.to_string(index=False))
    print(stop_list.drop(columns=["x", "y"]).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
