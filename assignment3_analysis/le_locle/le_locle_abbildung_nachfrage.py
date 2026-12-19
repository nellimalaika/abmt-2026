#!/usr/bin/env python3
"""Le Locle shuttle: requests and served rides per iteration, 1 vs 2 vehicles.

Reads only the aggregated drt_customer_stats files in ergebnisse_8plaetze_60it/.
Writes abb_nachfrage_1_vs_2_fahrzeuge.png into the same folder.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent / "ergebnisse_8plaetze_60it"
PANELS = (("S1_8plaetze", "1 vehicle"), ("S2_8plaetze", "2 vehicles"))
BUS_BOARDINGS_B0 = 25  # line 342, 09:00-15:00, B0 iteration 60 (le_locle_342_zaehlung.py)

BLUE, ORANGE = "#257de0", "#f47230"          # categorical slots 1 and 2 (validated pair)
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def read(variant):
    with (HERE / variant / "drt_customer_stats_le_locle_shuttle.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    it = [int(r["iteration"]) for r in rows]
    rides = [int(float(r["rides"])) for r in rows]
    rejected = [int(float(r["rejections"])) for r in rows]
    return it, rides, [a + b for a, b in zip(rides, rejected)], rejected


plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
for ax, (variant, title) in zip(axes, PANELS):
    it, rides, requests, rejected = read(variant)
    ax.fill_between(it, rides, requests, color=ORANGE, alpha=0.12, linewidth=0)
    ax.axhline(BUS_BOARDINGS_B0, color=AXIS, linewidth=1)
    ax.plot(it, requests, color=ORANGE, linewidth=2, solid_capstyle="round", solid_joinstyle="round", label="Requests")
    ax.plot(it, rides, color=BLUE, linewidth=2, solid_capstyle="round", solid_joinstyle="round", label="Served rides")
    for value, color in ((requests[-1], ORANGE), (rides[-1], BLUE)):
        ax.plot(it[-1], value, "o", color=color, markersize=8, markeredgecolor="white", markeredgewidth=2, zorder=5,
                clip_on=False)
    ax.annotate(f"{requests[-1]} requests", (it[-1], requests[-1]), xytext=(9, 2), textcoords="offset points",
                color=INK, va="center")
    ax.annotate(f"{rides[-1]} served", (it[-1], rides[-1]), xytext=(9, -2), textcoords="offset points",
                color=INK, va="center")
    ax.annotate(f"{rejected[-1]} rejected", (33, (requests[-1] + rides[-1]) / 2 if rejected[-1] > 6 else requests[-1] + 2.2),
                color=INK2, ha="center", va="center", fontsize=10)
    ax.annotate(f"Bus 342 before: {BUS_BOARDINGS_B0} boardings", (59.5, BUS_BOARDINGS_B0 - 1.6), color=INK2,
                ha="right", va="center", fontsize=10)
    ax.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold", pad=8)
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 48)
    ax.set_xticks(range(0, 61, 10))
    ax.set_yticks(range(0, 41, 10))
    ax.set_xlabel("Iteration", color=INK2)
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK2, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
axes[0].set_ylabel("Per day, 10 % sample", color=INK2)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.985, 0.90), ncol=2, frameon=False,
           labelcolor=INK2, handlelength=1.4, columnspacing=1.6)
fig.suptitle("Demand settles at about 40 requests; one vehicle cannot serve them all",
             x=0.055, y=0.975, ha="left", color=INK, fontsize=14, fontweight="bold")
fig.text(0.055, 0.885, "Le Locle on-demand shuttle replacing bus line 342, 09:00–15:00, 8 seats", color=INK2, fontsize=11)
fig.subplots_adjust(left=0.055, right=0.90, top=0.78, bottom=0.12, wspace=0.28)
target = HERE / "abb_nachfrage_1_vs_2_fahrzeuge.png"
fig.savefig(target, dpi=200, facecolor="white")
print(target)
