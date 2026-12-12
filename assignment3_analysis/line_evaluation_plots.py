#!/usr/bin/env python3
"""Figures for the line evaluation (ABMT 2026, Task 3, step 1).

Reads the CSV tables written by line_evaluation.py and the canton boundary,
and writes PNG figures to <tables>/figures, or to the folder given by --figures:

    map_occupancy.png          bus and funicular lines by average passengers on board
    scatter_frequency_occupancy.png
                               departures per day against average occupancy
    heatmap_period_occupancy.png
                               occupancy by time of day for the weakest lines

Usage:
    python line_evaluation_plots.py --tables <line_evaluation folder> --boundary <neuchatel.shp> [--figures <folder>]
"""
import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapefile  # pyshp
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import shape
from shapely.ops import unary_union

# Chart chrome (reference palette, light mode)
SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS, PLANE = "#e7e7e7", "#c2c2c2", "#f4f4f4"
# Ordinal blue ramp, lightest step 250 so every class stays visible on white
CLASS_EDGES = [0, 2, 4, 8, 15, 1000]
CLASS_LABELS = ["under 2", "2 to 4", "4 to 8", "8 to 15", "15 or more"]
CLASS_COLORS = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]
CMAP = ListedColormap(CLASS_COLORS)
NORM = BoundaryNorm(CLASS_EDGES, CMAP.N)
# Categorical slots 1-3 (validated all-pairs) for the three area groups
AREA_COLORS = {"Neuchâtel city": "#257de0", "La Chaux-de-Fonds / Le Locle": "#f47230",
               "Regional": "#00b894"}
MIN_DEPARTURES = 10  # lines with fewer daily departures are special runs, not services
WEAK = 4  # "weak" line: under 4 passengers on board on average over the day
WEAK_COLOR, OTHER_COLOR, RAIL = "#f47230", "#84b9f3", "#a8a8a8"  # accent, recessive blue, gray

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 9, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})
HALO = [pe.withStroke(linewidth=2.5, foreground=SURFACE)]


def area_group(ends):
    a, b = [s.strip() for s in ends.split(" - ", 1)]
    if a.startswith("Neuchâtel") and b.startswith("Neuchâtel"):
        return "Neuchâtel city"
    mont = ("La Chaux-de-F", "Le Locle")
    if a.startswith(mont) and b.startswith(mont):
        return "La Chaux-de-Fonds / Le Locle"
    return "Regional"


def load(tables):
    lines = pd.read_csv(os.path.join(tables, "line_summary.csv"))
    lines["label"] = lines["line_name"].astype(str)
    lines["area"] = lines["main_route_ends"].map(area_group)
    geom = pd.read_csv(os.path.join(tables, "route_geometry.csv"))
    period = pd.read_csv(os.path.join(tables, "line_by_period.csv"))
    return lines, geom, period


def boundary_polygons(path):
    reader = shapefile.Reader(path)
    return unary_union([shape(s.__geo_interface__) for s in reader.shapes()])


def draw_polygon(ax, geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    for p in polys:
        x, y = p.exterior.xy
        ax.fill(x, y, color=PLANE, zorder=0, lw=0)
        ax.plot(x, y, color=AXIS, lw=0.8, zorder=1)


def map_figure(lines, geom, boundary, out):
    road = lines[lines["mode"].isin(["bus", "funicular"]) & (lines["departures"] >= MIN_DEPARTURES)]
    rail = lines[lines["mode"] == "rail"]
    routes = {k: g.sort_values("seq") for k, g in geom.groupby("route_id")}
    route_line = geom.drop_duplicates("route_id").set_index("route_id")["line_id"]

    # zoom windows: central 96% of the urban lines' geometry, so long tails don't stretch them
    def window(names, q=(0.02, 0.98), pad=700):
        sel = geom[geom["line_id"].isin(road[road["area"].isin(names)]["line_id"])]
        x0, x1 = sel.x.quantile(list(q))
        y0, y1 = sel.y.quantile(list(q))
        return (x0 - pad, x1 + pad, y0 - pad, y1 + pad)

    panels = [("Canton of Neuchâtel", None, 1.3),
              ("Neuchâtel city", window(["Neuchâtel city"]), 2.4),
              ("La Chaux-de-Fonds and Le Locle", window(["La Chaux-de-Fonds / Le Locle"], q=(0.0, 0.98)), 2.4)]
    fig = plt.figure(figsize=(13, 7.4))
    axes = [fig.add_axes([0.01, 0.08, 0.47, 0.78]), fig.add_axes([0.50, 0.49, 0.49, 0.37]),
            fig.add_axes([0.50, 0.08, 0.49, 0.37])]
    weak = road[road["avg_occupancy"] < WEAK]
    for ax, (title, win, lw) in zip(axes, panels):
        draw_polygon(ax, boundary)
        for rid, line_id in route_line.items():
            if line_id in set(rail["line_id"]):
                g = routes[rid]
                ax.plot(g.x, g.y, color=RAIL, lw=0.7, zorder=2, solid_capstyle="round")
        # other lines first and recessive, the weak lines (the subject) on top in the accent
        for _, ln in road.iterrows():
            is_weak = ln["avg_occupancy"] < WEAK
            for rid in route_line[route_line == ln["line_id"]].index:
                g = routes[rid]
                ax.plot(g.x, g.y, color=WEAK_COLOR if is_weak else OTHER_COLOR,
                        lw=lw * (1.25 if is_weak else 0.8), zorder=4 if is_weak else 3,
                        solid_capstyle="round", solid_joinstyle="round")
        if win is not None:
            ax.set_xlim(win[0], win[1])
            ax.set_ylim(win[2], win[3])
            cx, cy = (win[0] + win[1]) / 2, (win[2] + win[3]) / 2
            # selective labels: weak lines only, at the outer end of their longest route
            # (feeder lines radiate from the centre, so the outer ends are spread apart)
            for _, ln in weak.iterrows():
                rids = route_line[route_line == ln["line_id"]].index
                g = max((routes[r] for r in rids), key=len)
                inside = g[(g.x > win[0]) & (g.x < win[1]) & (g.y > win[2]) & (g.y < win[3])]
                if inside.empty:
                    continue
                far = inside.iloc[((inside.x - cx) ** 2 + (inside.y - cy) ** 2).argmax()]
                ax.text(far.x, far.y, ln["label"], fontsize=9, fontweight="bold", color=INK,
                        ha="center", va="center", zorder=6, path_effects=HALO)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(title, color=INK, pad=4)
    for name, x, y in [("Neuchâtel", 2561300, 1204300), ("La Chaux-de-Fonds", 2553500, 1218200),
                       ("Le Locle", 2547600, 1212600), ("Fleurier", 2537500, 1195200),
                       ("Cernier", 2560300, 1211300), ("Le Landeron", 2570800, 1212300)]:
        axes[0].text(x, y, name, fontsize=8, color=INK2, ha="center", zorder=6, path_effects=HALO)
    handles = [Line2D([0], [0], color=WEAK_COLOR, lw=3.5, solid_capstyle="round"),
               Line2D([0], [0], color=OTHER_COLOR, lw=2.5, solid_capstyle="round"),
               Line2D([0], [0], color=RAIL, lw=1)]
    fig.legend(handles, [f"Bus or funicular line, under {WEAK} passengers on board on average",
                         f"Bus or funicular line, {WEAK} or more", "Rail (context)"],
               loc="lower left", ncol=3, frameon=False, bbox_to_anchor=(0.01, 0.0), fontsize=9)
    fig.suptitle("Where buses run nearly empty: lines averaging under 4 passengers on board",
                 x=0.01, y=0.985, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.01, 0.94, "Weekday, baseline MATSim run, 10% sample scaled to 100%. Average on board = "
             "passenger-km / vehicle-km over the whole day.\nLines with fewer than "
             f"{MIN_DEPARTURES} departures a day are left out. Labels name the weak lines.",
             fontsize=9, color=INK2, ha="left", va="top", linespacing=1.4)
    fig.savefig(os.path.join(out, "map_occupancy.png"), dpi=200)
    plt.close(fig)


def scatter_figure(lines, out):
    road = lines[(lines["mode"] == "bus") & (lines["departures"] >= MIN_DEPARTURES)]
    fig, ax = plt.subplots(figsize=(9, 5.6))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.84, bottom=0.11)
    ax.axhspan(0, WEAK, color=PLANE, zorder=0, lw=0)
    for area, color in AREA_COLORS.items():
        d = road[road["area"] == area]
        ax.scatter(d["departures"], d["avg_occupancy"], s=46, color=color, edgecolor=SURFACE,
                   linewidth=1.5, zorder=3, label=area)
    band = Patch(color=PLANE, label=f"Under {WEAK} passengers on board on average")
    # labels that would run into a neighbouring point go below-left instead
    below_left = {"106"}
    for _, r in road.iterrows():
        if r["avg_occupancy"] < WEAK or r["avg_occupancy"] > 19:
            left = r["label"] in below_left
            ax.annotate(r["label"], (r["departures"], r["avg_occupancy"]),
                        xytext=(-5, -9) if left else (5, 3), ha="right" if left else "left",
                        textcoords="offset points", fontsize=8, color=INK, path_effects=HALO, zorder=2)
    ax.set_xscale("log")
    ax.set_xticks([10, 20, 50, 100, 200])
    ax.set_xticklabels(["10", "20", "50", "100", "200"])
    ax.set_xlim(9, 320)
    ax.set_ylim(0, max(45, road["avg_occupancy"].max() * 1.05))
    ax.set_xlabel("Departures per weekday (both directions)")
    ax.set_ylabel("Average passengers on board")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles + [band], labels + [band.get_label()], frameon=False, loc="upper right",
              fontsize=8.5)
    fig.suptitle("Frequent but empty: several town lines run 100+ times a day with 1-4 people on board",
                 x=0.01, y=0.975, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, 0.905, f"Bus lines with at least {MIN_DEPARTURES} departures. Baseline MATSim run, "
             "10% sample scaled to 100%.", fontsize=9, color=INK2)
    fig.savefig(os.path.join(out, "scatter_frequency_occupancy.png"), dpi=200)
    plt.close(fig)


def heatmap_figure(lines, period, out, n=20):
    road = lines[lines["mode"].isin(["bus", "funicular"]) & (lines["departures"] >= MIN_DEPARTURES)]
    rows = road.sort_values("avg_occupancy").head(n)
    cols = ["00-06", "06-09", "09-16", "16-19", "19-end"]
    col_labels = ["00-06", "06-09", "09-16", "16-19", "19-end", "Whole day"]
    occ = period.pivot_table(index="line_id", columns="period", values="avg_occupancy")
    dep = period.pivot_table(index="line_id", columns="period", values="departures")
    fig, ax = plt.subplots(figsize=(8.6, 0.33 * n + 1.9))
    fig.subplots_adjust(left=0.43, right=0.99, top=1 - 1.15 / (0.33 * n + 1.9), bottom=0.03)
    for i, (_, r) in enumerate(rows.iterrows()):
        vals = [occ.loc[r["line_id"]].get(c, np.nan) if r["line_id"] in occ.index else np.nan for c in cols]
        vals.append(r["avg_occupancy"])
        for j, v in enumerate(vals):
            if np.isnan(v):
                ax.text(j, i, "-", ha="center", va="center", color=AXIS, fontsize=8.5)
                continue
            k = int(NORM(v))
            ax.add_patch(plt.Rectangle((j - 0.5 + 0.03, i - 0.5 + 0.06), 0.94, 0.88,
                                       color=CLASS_COLORS[k], lw=0))
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.5,
                    color=SURFACE if k >= 2 else INK)
    ax.set_xlim(-0.5, len(col_labels) - 0.5)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xticks(range(len(col_labels)))
    ax.set_xticklabels(col_labels)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)))
    def short(text, n=40):
        return text if len(text) <= n else text[: n - 1].rstrip(" ,-") + "…"

    ax.set_yticklabels([f"{r['label']}  {short(r['main_route_ends'])}  ({int(r['departures'])}/day)"
                        for _, r in rows.iterrows()], fontsize=8)
    ax.axvline(len(cols) - 0.5, color=AXIS, lw=0.8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.suptitle(f"The {n} weakest lines are weak at every time of day, not only in the evening",
                 x=0.01, y=0.995, ha="left", va="top", fontsize=11, fontweight="bold", color=INK)
    fig.text(0.01, 1 - 0.42 / (0.33 * n + 1.9), "Average passengers on board by departure period, "
             "weekday, 10% sample scaled to 100%. '-' = no departures.", fontsize=8.5, color=INK2, va="top")
    fig.savefig(os.path.join(out, "heatmap_period_occupancy.png"), dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tables", required=True)
    ap.add_argument("--boundary", required=True)
    ap.add_argument("--figures", help="output folder for the PNGs (default: <tables>/figures)")
    args = ap.parse_args()
    out = args.figures or os.path.join(args.tables, "figures")
    os.makedirs(out, exist_ok=True)
    lines, geom, period = load(args.tables)
    map_figure(lines, geom, boundary_polygons(args.boundary), out)
    scatter_figure(lines, out)
    heatmap_figure(lines, period, out)
    print(f"figures written to {out}")


if __name__ == "__main__":
    main()
