"""Shuttle design, decision 2: where to add shuttle stops so that homes are within walking distance.

Residents come from the Federal Statistical Office's STATPOP hectare counts (residents per
100 m square, data.geo.admin.ch, collection ch.bfs.statistik-bevoelkerung_haushalte). The
coordinates mark the south-west corner of each square (checked: 99% of the model's homes fall into
an existing square under that rule), so distances are measured from the square's centre. The newest
edition (2025) places the stops; the 2023 edition, the year of the model's residents, checks the
model's 10% sample. Squares without an exact location (NOLOC = 1) are left out.

Study area: as in stop_coverage.py (seven Entre-deux-Lacs villages plus smaller settlements within
1 km), applied to the squares: a square counts if it lies in the canton and in that zone, and is not
closer to another settlement of at least 100 model residents (e.g. Marin-Epagnier).

Placement (location set covering, solved greedily):
1. The shuttle stops start as the existing public transport stops in the area.
2. Candidates are road junctions and other network nodes in the area on roads a minibus can use
   (OSM types residential to primary; no motorways, trunk roads, tracks or footways), at least
   SPACING_M from every stop.
3. Repeatedly add the candidate that brings the most residents not yet within the walking limit,
   until the next stop would bring fewer than MIN_GAIN residents. Homes left over are reported.
Distances are straight lines, as in the ARE quality classes; real walking paths are longer.

Checks: residents within the limit of the existing stops, from the model's homes and from both
STATPOP editions; and the model homes that remain beyond the limit after placement.

Usage, from this folder, after service_quality.py:

  python stop_placement.py --scenario ../../scenario_inputs --results results --out results/stop_placement \
      --statpop ../../reference_data/statpop_2025/statistik-bevoelkerung_haushalte_2025_ha_2056.csv \
      --statpop-check ../../reference_data/statpop_2023/statistik-bevoelkerung_haushalte_2023_ha_2056.csv

Only activity number, type and coordinates are read from the activities file.
"""

import argparse
import gzip
import os
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
import pandas as pd
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

import gap_summary as gs
import service_quality as sq
import stop_coverage as sc

SCALE = sq.SCALE
LIMITS = (500.0, 300.0)
SPACING_M = 250.0
MIN_GAIN = 20
HALF_CELL = 50.0
STOP_ROADS = {"residential", "unclassified", "tertiary", "secondary", "primary", "living_street", "service",
              "tertiary_link", "secondary_link", "primary_link"}
COLOURS = {"existing": "#c8c8c8", "new": "#0072B2", "none": "#D55E00"}   # Okabe-Ito blue and vermillion


def read_statpop(path):
    sep = ";" if ";" in open(path, encoding="utf-8-sig").readline() else ","
    d = pd.read_csv(path, sep=sep, usecols=["NOLOC", "E_KOORD", "N_KOORD", "BBTOT"])
    d = d[d.NOLOC == 0]
    return pd.DataFrame({"x": d.E_KOORD.values + HALF_CELL, "y": d.N_KOORD.values + HALF_CELL,
                         "residents": d.BBTOT.values.astype(float)})


def area_cells(cells, st):
    """Squares of the study area, named after the model settlement they belong to."""
    area, s, h = st["area"], st["settlements"], st["homes"]
    minx, miny, maxx, maxy = area.bounds
    c = cells[cells.x.between(minx, maxx) & cells.y.between(miny, maxy)]
    pts = list(map(sq.Point, c.x, c.y))
    c = c[[area.contains(p) and st["boundary"].contains(p) for p in pts]].copy()
    label = gs.nearest_within(c.x.values, c.y.values, h.x.values, h.y.values, h.settlement.values, gs.LINK_M)
    other = set(s.index[s.big]) - set(st["chosen"])
    keep = ~np.isin(label, list(other))
    c, label = c[keep], label[keep]
    c["name"] = np.where(np.isin(label, st["chosen"]), pd.Series(label).map(s["name"]).values, sc.HAMLETS)
    return c.reset_index(drop=True)


def read_roads(path, area):
    """Nodes on roads a minibus can use, inside the area, with a road name; and those road links."""
    nodes, links = {}, []
    for _, el in ET.iterparse(gzip.open(path)):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "node":
            nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
            el.clear()
        elif tag == "link":
            attrs = {a.get("name"): a.text for a in el.iter() if a.tag.rsplit("}", 1)[-1] == "attribute"}
            if "car" in el.get("modes", "").split(",") and attrs.get("osm:way:highway") in STOP_ROADS:
                links.append((el.get("from"), el.get("to"), attrs.get("osm:way:name") or ""))
            el.clear()
    minx, miny, maxx, maxy = area.bounds
    names = {}
    for a, b, name in links:
        for n in (a, b):
            if name or n not in names:
                names[n] = name or names.get(n, "")
    cand = [(n, *nodes[n], names[n]) for n in names
            if minx <= nodes[n][0] <= maxx and miny <= nodes[n][1] <= maxy
            and area.contains(sq.Point(*nodes[n]))]
    cand = pd.DataFrame(cand, columns=["node", "x", "y", "road"])
    segments = [(nodes[a], nodes[b]) for a, b, _ in links
                if minx - 500 <= nodes[a][0] <= maxx + 500 and miny - 500 <= nodes[a][1] <= maxy + 500]
    return cand, segments


def min_distance(px, py, qx, qy):
    out = np.full(len(px), np.inf)
    if len(qx) == 0:
        return out
    for start in range(0, len(px), 2000):
        d = np.hypot(px[start:start + 2000, None] - qx[None, :], py[start:start + 2000, None] - qy[None, :])
        out[start:start + 2000] = d.min(axis=1)
    return out


def place(cells, ex, ey, cand, limit):
    """Greedy set covering. Returns the chosen candidates (with gains) and the coverage flags."""
    cx, cy, w = cells.x.values, cells.y.values, cells.residents.values
    covered = min_distance(cx, cy, ex, ey) < limit
    kx, ky = cand.x.values, cand.y.values
    reach = np.hypot(kx[:, None] - cx[None, :], ky[:, None] - cy[None, :]) < limit
    allowed = min_distance(kx, ky, ex, ey) >= SPACING_M
    rows = []
    while True:
        gain = reach[:, ~covered] @ w[~covered]
        gain[~allowed] = -1
        j = int(gain.argmax())
        if gain[j] < MIN_GAIN:
            break
        newly = reach[j] & ~covered
        name = cells.name.values[newly][np.argmax(w[newly])]
        rows.append(dict(order=len(rows) + 1, node=cand.node.iloc[j], x=kx[j], y=ky[j], road=cand.road.iloc[j],
                         village=name, new_residents=gain[j]))
        covered |= reach[j]
        allowed &= np.hypot(kx - kx[j], ky - ky[j]) >= SPACING_M
    return pd.DataFrame(rows), covered


def coverage_row(source, name, residents, dist):
    row = {"source": source, "settlement": name, "residents": residents.sum()}
    for limit in LIMITS:
        row[f"within_{limit:.0f}m"] = residents[dist < limit].sum()
        row[f"share_{limit:.0f}m"] = row[f"within_{limit:.0f}m"] / row["residents"] if row["residents"] else np.nan
    return row


def map_figure(cells, results, ex, ey, segments, labels, out):
    fig, axes = plt.subplots(1, len(results), figsize=(7.2 * len(results), 7.6))
    minx, miny = cells.x.min() - 400, cells.y.min() - 400
    maxx, maxy = cells.x.max() + 400, cells.y.max() + 400
    for ax, (limit, new, covered_before, covered_after) in zip(axes, results):
        ax.add_collection(LineCollection(segments, colors="#e3e3e3", linewidths=0.6, zorder=1))
        status = np.where(covered_before, "existing", np.where(covered_after, "new", "none"))
        for key in ("existing", "new", "none"):
            sel = cells[status == key]
            ax.add_collection(PatchCollection(
                [Rectangle((x - HALF_CELL, y - HALF_CELL), 100, 100) for x, y in zip(sel.x, sel.y)],
                facecolor=COLOURS[key], edgecolor="white", linewidth=0.3, zorder=2))
        ax.scatter(ex, ey, s=14, c="black", zorder=4, linewidths=0)
        ax.scatter(new.x, new.y, s=70, c=COLOURS["new"], edgecolors="white", linewidths=1.2, zorder=5)
        for _, r in new.iterrows():
            ax.annotate(str(r.order), (r.x, r.y), xytext=(5, 4), textcoords="offset points", fontsize=7,
                        color="#1a1a1a", zorder=6,
                        path_effects=[patheffects.withStroke(linewidth=2, foreground="white")])
        for name, (x, y) in labels.items():
            ax.annotate(name.replace(" NE", ""), (x, y), xytext=(0, 22), textcoords="offset points", ha="center",
                        fontsize=9, fontweight="bold", color="#333333", zorder=7,
                        path_effects=[patheffects.withStroke(linewidth=3, foreground="white")])
        ax.set_xlim(minx, maxx)
        ax.set_ylim(miny, maxy)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for side in ax.spines.values():
            side.set_visible(False)
        before = cells.residents[covered_before].sum() / cells.residents.sum()
        after = cells.residents[covered_after].sum() / cells.residents.sum()
        ax.set_title(f"Walking limit {limit:.0f} m: {len(new)} new stops\n"
                     f"residents within reach {before:.0%} today, {after:.0%} with the new stops",
                     fontsize=10.5, loc="left")
        ax.plot([maxx - 1300, maxx - 300], [miny + 250, miny + 250], color="#333333", lw=1.5)
        ax.annotate("1 km", (maxx - 800, miny + 250), xytext=(0, 4), textcoords="offset points", ha="center",
                    fontsize=8, color="#333333")
    handles = [Patch(facecolor=COLOURS["existing"], label="Residents within reach of an existing stop"),
               Patch(facecolor=COLOURS["new"], label="Residents within reach of a new stop"),
               Patch(facecolor=COLOURS["none"], label="Residents still out of reach"),
               Line2D([], [], marker="o", ls="", color="black", markersize=4, label="Existing stop"),
               Line2D([], [], marker="o", ls="", color=COLOURS["new"], markeredgecolor="white", markersize=8,
                      label="New shuttle stop (number = order added)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=9)
    fig.text(0.01, 0.005, "Squares: 100 m cells with residents, STATPOP 2025 (BFS). Straight-line distance. "
             "Roads: model network, minibus-usable roads.", fontsize=7.5, color="#555555")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out, dpi=170)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--results", required=True, help="folder with service_quality/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--statpop", required=True, help="STATPOP hectare CSV used to place the stops")
    ap.add_argument("--statpop-check", required=True, help="STATPOP hectare CSV of the model's year, for checks")
    ap.add_argument("--settlements", nargs="+", default=sc.DEFAULT_AREA)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    st = sc.load_study_area(args.scenario, args.settlements)
    cells = area_cells(read_statpop(args.statpop), st)
    check = area_cells(read_statpop(args.statpop_check), st)
    homes = st["area_homes"]

    # Existing stops in the area (stop areas, as in service_quality.py)
    cats = pd.read_csv(os.path.join(args.results, "service_quality", "stop_categories.csv"))
    existing = cats[[st["area"].contains(p) for p in map(sq.Point, cats.x, cats.y)]]
    ex, ey = existing.x.values, existing.y.values
    cand, segments = read_roads(os.path.join(args.scenario, "simulation_output", "output_network.xml.gz"),
                                st["area"])

    # 1. Coverage by the existing stops, model homes vs. STATPOP
    rows = []
    for source, frame, weight in (("model 2023 (10% sample x 10)", homes, np.full(len(homes), SCALE)),
                                  ("STATPOP 2023", check, check.residents.values),
                                  ("STATPOP 2025", cells, cells.residents.values)):
        dist = min_distance(frame.x.values, frame.y.values, ex, ey)
        for name in list(args.settlements) + [sc.HAMLETS]:
            sel = (frame.name == name).values
            rows.append(coverage_row(source, name, weight[sel], dist[sel]))
        rows.append(coverage_row(source, "study area", weight, dist))
    sample = pd.DataFrame(rows)
    sample.to_csv(os.path.join(args.out, "coverage_existing_stops.csv"), index=False)

    # 2. Placement per walking limit
    summary, results = [], []
    for limit in LIMITS:
        new, covered = place(cells, ex, ey, cand, limit)
        new.to_csv(os.path.join(args.out, f"new_stops_{limit:.0f}m.csv"), index=False)
        before = min_distance(cells.x.values, cells.y.values, ex, ey) < limit
        allx, ally = np.r_[ex, new.x.values if len(new) else []], np.r_[ey, new.y.values if len(new) else []]
        model_dist = min_distance(homes.x.values, homes.y.values, allx, ally)
        left = cells[~covered]
        summary.append(dict(
            walking_limit_m=limit, existing_stops=len(existing), new_stops=len(new),
            residents=cells.residents.sum(), within_reach_today=cells.residents[before].sum(),
            within_reach_after=cells.residents[covered].sum(), out_of_reach_after=left.residents.sum(),
            out_of_reach_squares=len(left), model_homes_beyond_limit=int((model_dist >= limit).sum() * SCALE),
            model_homes_max_distance_m=round(model_dist.max())))
        results.append((limit, new, before, covered))
    summary = pd.DataFrame(summary)
    summary.to_csv(os.path.join(args.out, "summary.csv"), index=False)

    s = st["settlements"]
    labels = {s.loc[k, "name"]: (s.loc[k, "x"], s.loc[k, "y"]) for k in st["chosen"]}
    map_figure(cells, results, ex, ey, segments, labels, os.path.join(args.out, "map_new_stops.png"))

    pd.set_option("display.width", 220)
    print("== residents within reach of the existing stops (model vs. STATPOP)")
    print(sample.round(2).to_string(index=False))
    print("== placement")
    print(summary.to_string(index=False))
    for limit, new, _, _ in results:
        print(f"== new stops, {limit:.0f} m")
        print(new.drop(columns=["node"]).round(0).to_string(index=False))


if __name__ == "__main__":
    main()
