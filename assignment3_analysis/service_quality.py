"""Step 2a: public transport quality classes (ÖV-Güteklassen) for homes and destinations.

The classes follow the method of the Federal Office for Spatial Development:
ARE (2022), ÖV-Güteklassen - Berechnungsmethodik ARE, Grundlagenbericht, update of January 2022.
They are computed from the model's own timetable, so they describe the public transport
supply that the simulated travellers see.

1. Departures per stop. All departures between 06:00 and 20:00 on the simulated weekday
   are counted per stop (all platforms of a stop together) and per mode group:
   A rail, B bus, tram and ferry, C funicular. The count is halved because departures
   in both directions are counted; for lines that leave a stop in one direction only
   (terminus, one-way loop) it is not halved, which is the correction the method asks for.
   Interval = 840 minutes / departures per direction, per group.
2. Stop category (I best to V) from the group and the interval: see STOP_CATEGORY.
   Rail hubs (Bahnknoten: several rail lines in different directions) are taken from the
   official ARE stop layer when it is given, otherwise a stop with more than one rail
   line counts as a hub. Stops served less often than hourly get no category.
3. Quality class (A very good to D low, or none) of a place from the best stop within
   1000 m straight-line distance: see CLASS_TABLE.

The classes are assigned to residents (the first activity of the day, at home, inside the
canton) and to all other activities inside the canton, then summed per class and per
1 km grid cell, scaled from the 10% sample to full size. Cells with fewer than 10
simulated residents or activities are not reported.

Two comparisons check the result:
- the official ARE layer of the given edition (classes ARE computed from the real timetable of
  that year), for residents and per stop. ARE publishes one edition a year on data.geo.admin.ch,
  collection ch.are.gueteklassen_oev; the 2026 edition matches the model's 2026 timetable;
- the classes the eqasim scenario computes itself (stopCategory in the timetable). That
  implementation gives category V to every stop, however rarely it is served, so it
  cannot show places with no usable service.

Usage, from this folder:

  python service_quality.py --scenario ../../scenario_inputs \
      --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg --are-year 2026 \
      --out results/service_quality

Only activity number, type and coordinates are read from the activities file; the person
column is never read.
"""

import argparse
import collections
import gzip
import os
import sqlite3
import struct
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
from shapely import wkb
from shapely.geometry import Point, box
from shapely.strtree import STRtree

import line_evaluation as le

SAMPLE_SHARE = 0.1
SCALE = 1.0 / SAMPLE_SHARE
CELL_M = 1000.0
MIN_CELL = 10
WINDOW = (6 * 3600, 20 * 3600)
GROUP = {"rail": "A", "bus": "B", "tram": "B", "ferry": "B", "metro": "B", "funicular": "C"}
CLASSES = ["A", "B", "C", "D", "none"]
NO_CATEGORY = 6  # stop without a category (categories are 1 = I to 5 = V)

# Stop category by interval (minutes): upper bound of the band, category per group.
# ARE 2022, chapter 5. Groups: A hub, A line, B, C.
INTERVAL_BANDS = [(5, 1, 1, 2, 5), (10, 1, 2, 3, 5), (20, 2, 3, 4, 5), (40, 3, 4, 5, 5), (60, 4, 5, 5, 5)]

# Quality class (index into CLASSES) by stop category (rows I-V) and distance band
# (< 300 m, 300-500 m, 501-750 m, 751-1000 m). ARE 2022, chapter 5.
CLASS_TABLE = np.array([[0, 0, 1, 2], [0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 4], [3, 4, 4, 4]])
BAND_EDGES = np.array([300.0, 500.0, 750.0, 1000.0])


def category(interval, column):
    if not np.isfinite(interval):
        return NO_CATEGORY
    for upper, *cats in INTERVAL_BANDS:
        if interval < upper or (upper == 60 and interval <= 60):
            return cats[column]
    return NO_CATEGORY


def area_number(area):
    digits = "".join(ch for ch in str(area) if ch.isdigit())
    return int(digits) if digits else None


def read_are_stops(path):
    with sqlite3.connect("file:" + os.path.abspath(path) + "?mode=ro", uri=True) as db:
        rows = db.execute('SELECT "Haltestellen_No", "Name", "Bahnknoten", "Hst_Kat" FROM "OeV_Haltestellen_ARE"').fetchall()
    return pd.DataFrame(rows, columns=["number", "are_name", "are_hub", "are_category"]).astype({"number": int})


def decode_gpkg_geometry(blob):
    """GeoPackage binary header (OGC GeoPackage 2.1.3) followed by WKB."""
    if blob is None or blob[:2] != b"GP":
        raise ValueError("Unsupported GeoPackage geometry.")
    flags = blob[3]
    srs = struct.unpack("<i" if flags & 1 else ">i", blob[4:8])[0]
    if srs != 2056:
        raise ValueError("Reference geometry is not in EPSG:2056.")
    envelope = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(flags >> 1) & 7]
    return wkb.loads(blob[8 + envelope:])


def read_are_polygons(path, bounds):
    envelope = box(*bounds)
    geometries, classes = [], []
    with sqlite3.connect("file:" + os.path.abspath(path) + "?mode=ro", uri=True) as db:
        columns = [r[1] for r in db.execute('PRAGMA table_info("OeV_Gueteklassen_ARE")')]
        column = "KLASSE" if "KLASSE" in columns else "Klasse"   # 2015: Klasse, 2026: KLASSE
        for label, blob in db.execute(f'SELECT "{column}", "geom" FROM "OeV_Gueteklassen_ARE"'):
            g = decode_gpkg_geometry(blob)
            if g.intersects(envelope):
                geometries.append(g)
                classes.append(CLASSES.index(label))
    return geometries, classes


def stop_categories(stops, routes, are_stops=None):
    """Departures per direction, intervals and category for every stop area."""
    counts = collections.defaultdict(float)                  # (area, group, line) -> departures
    nexts, prevs = collections.defaultdict(set), collections.defaultdict(set)
    rail_lines = collections.defaultdict(set)
    for r in routes:
        group = GROUP.get(r["mode"])
        if group is None:
            continue
        areas = [stops[s]["area"] for s, _, _ in r["profile"]]
        for i, (_, _, offset) in enumerate(r["profile"][:-1]):  # no departure at the last stop
            key = (areas[i], group, r["line_id"])
            nexts[key].add(areas[i + 1])
            if i > 0:
                prevs[key].add(areas[i - 1])
            if group == "A":
                rail_lines[areas[i]].add(r["line_id"])
            counts[key] += sum(WINDOW[0] <= t + offset < WINDOW[1] for _, t, _ in r["departures"])

    per_direction = collections.defaultdict(float)           # (area, group) -> departures per direction
    for key, n in counts.items():
        directions = min(2, len(nexts[key]), max(1, len(prevs[key])))
        per_direction[key[:2]] += n / directions

    area_xy = collections.defaultdict(list)
    names = {}
    for s in stops.values():
        area_xy[s["area"]].append((s["x"], s["y"]))
        names.setdefault(s["area"], s["name"].split(".link:")[0])
    hubs = {}
    if are_stops is not None:
        hubs = dict(zip(are_stops.number, are_stops.are_hub.astype(bool)))

    rows = []
    for area, xy in area_xy.items():
        dep = {g: per_direction.get((area, g), 0.0) for g in "ABC"}
        interval = {g: 840.0 / dep[g] if dep[g] > 0 else np.inf for g in "ABC"}
        number = area_number(area)
        hub = hubs.get(number, False) if are_stops is not None else len(rail_lines[area]) > 1
        cat = min(category(interval["A"], 0 if hub else 1), category(interval["B"], 2),
                  category(interval["C"], 3))
        xs, ys = zip(*xy)
        rows.append(dict(area=area, number=number, name=names[area], x=np.mean(xs), y=np.mean(ys),
                         rail_departures=dep["A"], bus_departures=dep["B"], funicular_departures=dep["C"],
                         rail_interval_min=interval["A"], bus_interval_min=interval["B"],
                         rail_hub=hub, category=cat))
    return pd.DataFrame(rows)


def read_builtin_categories(path):
    """stopCategory attribute that the eqasim scenario pipeline wrote into the timetable."""
    result = {}
    for _, el in ET.iterparse(gzip.open(path)):
        if le.local(el.tag) == "stopFacility":
            for a in el.iter():
                if le.local(a.tag) == "attribute" and a.get("name") == "stopCategory":
                    result[el.get("id")] = int(a.text)
            el.clear()
    return result


def assign_classes(px, py, sx, sy, scat):
    """Best class from stops within 1000 m (vectorised in chunks)."""
    out = np.full(len(px), 4, dtype=int)
    valid = scat < NO_CATEGORY
    sx, sy, scat = sx[valid], sy[valid], scat[valid] - 1
    for start in range(0, len(px), 4000):
        d = np.hypot(px[start:start + 4000, None] - sx[None, :], py[start:start + 4000, None] - sy[None, :])
        band = np.searchsorted(BAND_EDGES, d, side="left")      # 0..3 within 1000 m, 4 beyond
        band = np.where(d < 300.0, 0, np.maximum(1, band))     # exactly 300 m is in the second band
        cls = np.where(band < 4, CLASS_TABLE[scat[None, :].repeat(len(d), 0), np.minimum(band, 3)], 4)
        out[start:start + 4000] = cls.min(axis=1)
    return out


def official_classes(px, py, geometries, classes):
    tree = STRtree(geometries)
    out = np.full(len(px), 4, dtype=int)
    for i, (x, y) in enumerate(zip(px, py)):
        p = Point(x, y)
        hits = [classes[j] for j in tree.query(p) if geometries[j].covers(p)]
        if hits:
            out[i] = min(hits)
    return out


def table(values, label):
    counts = pd.Series(values).value_counts().reindex(range(5), fill_value=0) * SCALE
    return pd.DataFrame({label: counts.values, label + "_share": counts.values / counts.sum()}, index=CLASSES)


def grid(points, value_cols):
    cx = (np.floor(points.x / CELL_M) * CELL_M).astype(int)
    cy = (np.floor(points.y / CELL_M) * CELL_M).astype(int)
    frame = points.assign(cell_x=cx, cell_y=cy)
    return frame.groupby(["cell_x", "cell_y"])[value_cols]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--are-gpkg", help="official ARE GeoPackage (hub flags and comparison)")
    ap.add_argument("--are-year", type=int, default=2026, help="edition of the ARE GeoPackage, for output names")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    output = os.path.join(args.scenario, "simulation_output")

    boundary = le.read_boundary(os.path.join(args.scenario, "Boundary", "neuchatel.shp"))
    schedule_path = os.path.join(output, "output_transitSchedule.xml.gz")
    stops, routes = le.read_schedule(schedule_path)
    are_stops = read_are_stops(args.are_gpkg) if args.are_gpkg else None
    cats = stop_categories(stops, routes, are_stops)
    cats.to_csv(os.path.join(args.out, "stop_categories.csv"), index=False)

    # Category per platform, for distances
    area_cat = dict(zip(cats.area, cats.category))
    sid = list(stops)
    sx = np.array([stops[s]["x"] for s in sid])
    sy = np.array([stops[s]["y"] for s in sid])
    scat = np.array([area_cat[stops[s]["area"]] for s in sid])
    builtin = read_builtin_categories(schedule_path)
    bcat = np.array([builtin.get(s, NO_CATEGORY) for s in sid])

    acts = pd.read_csv(os.path.join(output, "output_activities.csv.gz"), sep=";",
                       usecols=["activity_number", "activity_type", "coord_x", "coord_y"])
    acts = acts.rename(columns={"coord_x": "x", "coord_y": "y"})
    inside = np.array([boundary.contains(Point(x, y)) for x, y in zip(acts.x, acts.y)])
    acts = acts[inside]
    homes = acts[(acts.activity_number == 1) & (acts.activity_type == "home")].copy()
    others = acts[~acts.activity_type.isin(["home", "outside"])].copy()

    homes["cls"] = assign_classes(homes.x.values, homes.y.values, sx, sy, scat)
    homes["cls_builtin"] = assign_classes(homes.x.values, homes.y.values, sx, sy, bcat)
    others["cls"] = assign_classes(others.x.values, others.y.values, sx, sy, scat)
    summary = [table(homes.cls, "residents"), table(others.cls, "activities"),
               table(homes.cls_builtin, "residents_eqasim_builtin")]

    if args.are_gpkg:
        bounds = (homes.x.min() - 2000, homes.y.min() - 2000, homes.x.max() + 2000, homes.y.max() + 2000)
        geometries, classes = read_are_polygons(args.are_gpkg, bounds)
        are = f"are{args.are_year}"
        homes["cls_are"] = official_classes(homes.x.values, homes.y.values, geometries, classes)
        summary.append(table(homes.cls_are, f"residents_{are}"))
        transition = pd.crosstab(pd.Categorical(homes.cls.map(dict(enumerate(CLASSES))), CLASSES),
                                 pd.Categorical(homes.cls_are.map(dict(enumerate(CLASSES))), CLASSES),
                                 rownames=["model_2022_method"], colnames=[are], dropna=False) * SCALE
        transition.to_csv(os.path.join(args.out, f"residents_model_vs_{are}.csv"))
        matched = cats.merge(are_stops, on="number", how="inner")
        stop_check = pd.crosstab(matched.category.replace(NO_CATEGORY, 0), matched.are_category,
                                 rownames=["model_category"], colnames=[f"{are}_category"])
        stop_check.to_csv(os.path.join(args.out, f"stops_model_vs_{are}.csv"))
        print(f"stops matched to ARE {args.are_year}: {len(matched)} of {len(cats)}")
        print(stop_check.to_string())

    summary = pd.concat(summary, axis=1)
    summary.to_csv(os.path.join(args.out, "class_summary.csv"), index_label="class")

    # Grid: residents and activities per class and cell
    for name, frame in (("residents", homes), ("activities", others)):
        for k, c in enumerate(CLASSES):
            frame[f"{name}_{c}"] = (frame.cls == k).astype(int)
        frame[name] = 1
    cols_r = ["residents"] + [f"residents_{c}" for c in CLASSES]
    cols_a = ["activities"] + [f"activities_{c}" for c in CLASSES]
    cells = grid(homes, cols_r).sum().join(grid(others, cols_a).sum(), how="outer").fillna(0)
    small_r = cells.residents < MIN_CELL
    small_a = cells.activities < MIN_CELL
    cells.loc[small_r, cols_r] = np.nan
    cells.loc[small_a, cols_a] = np.nan
    cells = cells[~(small_r & small_a)] * SCALE
    cells["residents_poor_share"] = (cells.residents_D + cells.residents_none) / cells.residents
    cells["residents_none_share"] = cells.residents_none / cells.residents
    cells.reset_index().to_csv(os.path.join(args.out, "cells.csv"), index=False)

    pd.set_option("display.width", 160)
    print(summary.round(3).to_string())
    print(cats.category.value_counts().sort_index().rename("stops per category").to_string())


if __name__ == "__main__":
    main()
