"""Figures for step 2 (where public transport serves people badly).

  map_gaps.png              left: residents whose home has no ARE quality class (the class source is
                            chosen in gap_summary.py: the official ARE layer, or the model timetable), by settlement;
                            right: evening trips (20-24 h) without a public transport connection
  no_connection_by_hour.png share of trips without a connection, by departure hour

Usage, from this folder, after gap_summary.py:

  python gap_plots.py --results results --boundary ../../scenario_inputs/Boundary/neuchatel.shp \
      --figures docs/figures

The maps use settlement totals only (at least 30 residents, centres rounded to 100 m).
"""

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

import line_evaluation_plots as lep  # shared chart style (sets the rcParams)

INK, INK2, AXIS, GRID = lep.INK, lep.INK2, lep.AXIS, lep.GRID
ACCENT, NEUTRAL, RAIL = "#f47230", "#cfcfcf", "#a8a8a8"
# Sequential orange ramp for the evening share (light to dark), accent as the third step
SHARE_EDGES = [0.0, 0.10, 0.25, 0.50, 1.01]
SHARE_LABELS = ["under 10%", "10 to 25%", "25 to 50%", "50% or more"]
SHARE_COLORS = ["#fbd3b3", "#f8a46c", "#f47230", "#a9461a"]
SIZE = 0.035   # marker area (pt^2) per resident or trip end
MIN_EVENING_ENDS = 100


def labels(ax, frame, value, n, offsets):
    for _, r in frame.sort_values(value, ascending=False).head(n).iterrows():
        dx, dy = offsets.get(r["name"], (6, 4))
        ax.annotate(r["name"], (r.x, r.y), xytext=(dx, dy), textcoords="offset points", fontsize=7.5,
                    color=INK, ha="left" if dx >= 0 else "right", va="center", zorder=8,
                    path_effects=lep.HALO)


def context(ax, boundary, geom, lines):
    lep.draw_polygon(ax, boundary)
    rail = set(lines[lines["mode"] == "rail"].line_id)
    for (_, _), g in geom[geom.line_id.isin(rail)].groupby(["line_id", "route_id"]):
        ax.plot(g.x, g.y, color=RAIL, lw=0.6, zorder=2, solid_capstyle="round")
    ax.set_aspect("equal")
    ax.axis("off")


def size_key(ax, values, label):
    handles = [plt.scatter([], [], s=v * SIZE, color=NEUTRAL, edgecolor="none") for v in values]
    leg = ax.legend(handles, [f"{v:,}" for v in values], title=label, loc="lower right", frameon=False,
                    fontsize=7.5, title_fontsize=7.5, labelspacing=1.4, borderpad=1.0, handletextpad=1.2)
    leg.get_title().set_color(INK2)
    return leg


def map_figure(s, boundary, geom, lines, out):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.9))
    for ax in axes:
        context(ax, boundary, geom, lines)

    # Left: homes without a quality class
    ax = axes[0]
    s = s.assign(no_class=s.residents * s.share_none)
    ax.scatter(s.x, s.y, s=s.residents * SIZE, color=NEUTRAL, edgecolor="white", lw=0.4, zorder=4)
    gap = s[s.no_class > 0]
    ax.scatter(gap.x, gap.y, s=gap.no_class * SIZE, color=ACCENT, edgecolor="white", lw=0.4, zorder=5)
    labels(ax, s, "no_class", 10, {"Cressier NE": (-4, 9), "Cornaux": (-6, -7), "Wavre": (6, -5),
                                   "Bevaix": (-6, 4), "Fresens": (-6, 4), "Montalchez": (6, 5),
                                   "Les Brenets": (-6, -4), "Fleurier": (-6, -5)})
    ax.set_title("Homes without a public transport quality class", color=INK)
    first = ax.legend([Line2D([0], [0], marker="o", color="none", markerfacecolor=NEUTRAL, markersize=8),
                       Line2D([0], [0], marker="o", color="none", markerfacecolor=ACCENT, markersize=8),
                       Line2D([0], [0], color=RAIL, lw=1)],
                      ["All residents of the settlement", "Residents whose home has no official ARE class (2026)",
                       "Rail (context)"], loc="upper left", frameon=False, fontsize=7.5)
    ax.add_artist(first)
    size_key(ax, [500, 2000, 10000], "Residents")

    # Right: evening trips without a connection
    ax = axes[1]
    e = s[s.evening_trip_ends >= MIN_EVENING_ENDS].copy()
    e["bin"] = np.digitize(e.no_connection_evening_share, SHARE_EDGES[1:-1])
    e = e.sort_values("evening_trip_ends", ascending=False)  # small markers on top
    ax.scatter(e.x, e.y, s=e.evening_trip_ends * SIZE * 2.5, c=[SHARE_COLORS[b] for b in e.bin],
               edgecolor="white", lw=0.4, zorder=5)
    e["missing"] = e.evening_trip_ends * e.no_connection_evening_share
    labels(ax, e, "missing", 9, {"Cressier NE": (-6, -6), "Fleurier": (-6, -5), "Couvet": (6, -5),
                                 "Les Brenets": (-6, -4), "Neuchâtel": (8, -10), "Le Landeron": (-6, 9),
                                 "Gorgier-St-Aubin": (-8, 3), "La Chaux-de-Fonds": (12, 7)})
    ax.set_title("Evening trips (20 to 24 h) without a public transport connection", color=INK)
    first = ax.legend([Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=8)
                       for c in SHARE_COLORS], SHARE_LABELS, title="Share of the settlement's evening trips",
                      loc="upper left", frameon=False, fontsize=7.5, title_fontsize=7.5)
    first.get_title().set_color(INK2)
    ax.add_artist(first)
    handles = [plt.scatter([], [], s=v * SIZE * 2.5, color=NEUTRAL, edgecolor="none") for v in (200, 1000, 5000)]
    leg = ax.legend(handles, ["200", "1,000", "5,000"], title="Evening trips starting or ending there",
                    loc="lower right", frameon=False, fontsize=7.5, title_fontsize=7.5, labelspacing=1.4,
                    borderpad=1.0, handletextpad=1.2)
    leg.get_title().set_color(INK2)

    fig.text(0.01, 0.985, "Where public transport serves people badly: no class at home, no connection in the evening",
             ha="left", va="top", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.01, 0.935, "Baseline simulation of an average weekday, scaled to full size. Settlements: homes less than "
             "400 m apart; settlements under 30 residents are not shown. Trips: at least 1 km, both ends in the canton.",
             ha="left", va="top", fontsize=9, color=INK2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.01, wspace=0.03)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def hour_figure(h, out):
    h = h[(h.hour >= 5) & (h.hour <= 24)]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    colors = [ACCENT if hr >= 20 else NEUTRAL for hr in h.hour]
    ax.bar(h.hour, h.no_connection_share * 100, width=0.8, color=colors, zorder=3)
    for _, r in h[h.hour.isin([7, 13, 17, 19, 20, 22, 23, 24])].iterrows():
        ax.text(r.hour, r.no_connection_share * 100 + 1.5, f"{r.no_connection_share * 100:.0f}%",
                ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(range(5, 25))
    ax.set_xticklabels([f"{x}" for x in range(5, 24)] + ["24+"])
    ax.set_xlabel("Departure hour")
    ax.set_ylabel("Trips without a connection (%)")
    ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Share of trips for which public transport offers no connection, by departure hour", color=INK)
    fig.text(0.01, 0.015, "No connection: the model's public transport router finds no connection at that time, or "
             "the first departure is more than 60 minutes away.\nTrips of at least 1 km with both ends in the canton, "
             "baseline simulation of an average weekday.", fontsize=7, color=INK2, linespacing=1.4)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.88, bottom=0.2)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--boundary", required=True)
    ap.add_argument("--figures", required=True)
    args = ap.parse_args()
    os.makedirs(args.figures, exist_ok=True)
    s = pd.read_csv(os.path.join(args.results, "gap_summary", "settlements_map.csv"))
    h = pd.read_csv(os.path.join(args.results, "gap_summary", "no_connection_by_hour.csv"))
    lines = pd.read_csv(os.path.join(args.results, "line_evaluation", "line_summary.csv"))
    geom = pd.read_csv(os.path.join(args.results, "line_evaluation", "route_geometry.csv"))
    boundary = lep.boundary_polygons(args.boundary)
    map_figure(s, boundary, geom, lines, os.path.join(args.figures, "map_gaps.png"))
    hour_figure(h, os.path.join(args.figures, "no_connection_by_hour.png"))


if __name__ == "__main__":
    main()
