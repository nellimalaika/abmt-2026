"""Shuttle inputs for the simulation: stops, hubs and fleets.

Design decisions this script implements (see docs/shuttle_code_guide.md):
- Pick-up at stops (decision 2): the existing public transport stops in the study area plus the new
  stops for the 500 m walking limit.
- "Many to few": every shuttle trip must start or end at a hub.
- Service every day 05:00-00:30 with 8-seat minibuses; the fleet size is tuned by trials.

1. Stops. The existing stops are the stop areas in results/stop_coverage/stops_in_area.csv (from
   stop_coverage.py); the new ones come from results/stop_placement/new_stops_500m.csv (from
   stop_placement.py). The shuttle drives on the car network and serves a stop on a road link, so every
   stop is attached to the nearest link a minibus can use (same road types as stop_placement.py) and
   moved onto that link, so that passengers walk to the point where the vehicle stops. Most stops move by
   a few metres; a bus stop on a bus-only link of the model can move further (reported).
2. Hubs. A destination is a trip end in the area other than home (baseline trips, all modes); it counts
   for the nearest stop within DESTINATION_RADIUS_M. Hubs are:
   - the railway stations (stops with train departures);
   - per village, the stop with the most destinations (the village's stops are those whose nearest
     model home belongs to that village);
   - the TOP_DESTINATIONS further stops with the most destinations that lie at least HUB_SPACING_M
     from every hub chosen so far.
3. Fleets. One vehicles file per fleet size in FLEETS; vehicles start at the stations in turn and serve
   from SERVICE_START to SERVICE_END.
4. Check. Walking distance (straight line) from every model home in the area to the nearest shuttle stop
   after the move, against the walking limit in the shuttle settings (WALK_LIMIT_M).

Outputs in --out:
  shuttle_stops.xml   stops file for the DRT module (MATSim transit schedule format); the hub flag is the
                      stop attribute "hub", read by the hub rule in the Java code
  shuttle_stops.csv   the same stops for review: name, kind, village, hub reason, destinations nearby,
                      link, how far the stop moved onto the link
  fleet_<n>.xml       DVRP vehicles file with n shuttles
  feeder_station_ids.txt  train platforms of the three stations, where the feeder mode (shuttle + train)
                      transfers (read by RunAdaptConfigForShuttle)
  map_shuttle_stops.png

Usage, from this folder, after stop_coverage.py and stop_placement.py:

  python shuttle_inputs.py --scenario ../../scenario_inputs --results results --out results/shuttle_inputs

From the trips file only trip end coordinates and the end activity type are read (no person column).
"""

import argparse
import gzip
import os
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import patheffects
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

import line_evaluation as le
import service_quality as sq
import stop_coverage as sc
import stop_placement as sp

SCALE = sq.SCALE
TOP_DESTINATIONS = 3
HUB_SPACING_M = 400.0
DESTINATION_RADIUS_M = 500.0     # a destination counts for a stop only if that stop is within walking distance
WALK_LIMIT_M = 550.0             # maxWalkDistance of the shuttle (500 m limit plus a margin, see stop_placement.py)
FLEETS = (1, 2, 3, 4, 6, 8)      # 1 and 3 added on 10 December for the runs at the calibrated constant
SEATS = 8
SERVICE_START = 5 * 3600.0       # 05:00, before the first train (about 05:15)
SERVICE_END = 24.5 * 3600.0      # 00:30, after the last train (about 23:55) and the last bus 131 (00:38 is close)
NOT_DESTINATIONS = {"home", "outside"}
COLOURS = {"existing": "#7f7f7f", "new": "#0072B2", "hub": "#D55E00"}   # grey, Okabe-Ito blue and vermillion


def read_stop_links(path, area):
    """Links a minibus can use (car allowed, road type in stop_placement.STOP_ROADS) near the area."""
    nodes, links = {}, []
    for _, el in ET.iterparse(gzip.open(path)):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "node":
            nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
            el.clear()
        elif tag == "link":
            attrs = {a.get("name"): a.text for a in el.iter() if a.tag.rsplit("}", 1)[-1] == "attribute"}
            if "car" in el.get("modes", "").split(",") and attrs.get("osm:way:highway") in sp.STOP_ROADS:
                links.append((el.get("id"), el.get("from"), el.get("to")))
            el.clear()
    minx, miny, maxx, maxy = area.bounds
    rows = []
    for lid, a, b in links:
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        if minx - 1000 <= ax <= maxx + 1000 and miny - 1000 <= ay <= maxy + 1000:
            rows.append((lid, ax, ay, bx, by))
    return pd.DataFrame(rows, columns=["link", "ax", "ay", "bx", "by"])


def nearest_link(x, y, links):
    """Nearest link by distance to the link's straight segment; ties go to the link ending closest to the
    stop, because a vehicle serves a stop at the end of its link. Returns the link, the nearest point on
    it and the distance to that point."""
    ax, ay, bx, by = links.ax.values, links.ay.values, links.bx.values, links.by.values
    dx, dy = bx - ax, by - ay
    length2 = np.maximum(dx * dx + dy * dy, 1e-9)
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / length2, 0.0, 1.0)
    px, py = ax + t * dx, ay + t * dy
    dist = np.hypot(px - x, py - y)
    end_dist = np.hypot(bx - x, by - y)
    tied = np.flatnonzero(dist <= dist.min() + 1.0)
    j = tied[np.argmin(end_dist[tied])]
    return links.link.iloc[j], px[j], py[j], dist[j]


def build_stops(results, links):
    existing = pd.read_csv(os.path.join(results, "stop_coverage", "stops_in_area.csv"))
    new = pd.read_csv(os.path.join(results, "stop_placement", "new_stops_500m.csv"))
    place = np.where(new.village == sc.HAMLETS, "hamlet", new.village.str.replace(" NE", ""))
    stops = pd.concat([
        pd.DataFrame({"name": existing.name, "kind": "existing", "rail": existing.rail_departures > 0,
                      "x_original": existing.x, "y_original": existing.y}),
        pd.DataFrame({"name": new.road + " (" + place + ", new)", "kind": "new", "rail": False,
                      "x_original": new.x, "y_original": new.y}),
    ], ignore_index=True)
    stops.insert(0, "id", [f"shuttle_stop_{i + 1:02d}" for i in range(len(stops))])
    found = [nearest_link(x, y, links) for x, y in zip(stops.x_original, stops.y_original)]
    stops["link"] = [f[0] for f in found]
    stops["x"] = [f[1] for f in found]
    stops["y"] = [f[2] for f in found]
    stops["moved_m"] = [round(f[3], 1) for f in found]
    return stops


def destination_counts(scenario, stops, area):
    """Trip destinations other than home in the area, per nearest stop within DESTINATION_RADIUS_M."""
    trips = pd.read_csv(os.path.join(scenario, "simulation_output", "output_trips.csv.gz"), sep=";",
                        usecols=["end_activity_type", "end_x", "end_y"])
    trips = trips[~trips.end_activity_type.isin(NOT_DESTINATIONS)]
    minx, miny, maxx, maxy = area.bounds
    trips = trips[trips.end_x.between(minx, maxx) & trips.end_y.between(miny, maxy)]
    trips = trips[[area.contains(p) for p in map(sq.Point, trips.end_x, trips.end_y)]]
    d = np.hypot(trips.end_x.values[:, None] - stops.x.values[None, :],
                 trips.end_y.values[:, None] - stops.y.values[None, :])
    nearest, dist = d.argmin(axis=1), d.min(axis=1)
    keep = dist < DESTINATION_RADIUS_M
    t = pd.DataFrame({"stop": stops.id.values[nearest[keep]],
                      "purpose": trips.end_activity_type.values[keep]})
    table = t.pivot_table(index="stop", columns="purpose", aggfunc="size", fill_value=0) * SCALE
    table["destinations"] = table.sum(axis=1)
    return table, int(len(trips) * SCALE), int(keep.sum() * SCALE)


def stop_villages(stops, st):
    """Village of each stop: the village of the nearest model home in the area ('hamlet' for the
    smaller settlements)."""
    h = st["area_homes"]
    d = np.hypot(stops.x.values[:, None] - h.x.values[None, :], stops.y.values[:, None] - h.y.values[None, :])
    names = h.name.values[d.argmin(axis=1)]
    return np.where(names == sc.HAMLETS, "hamlet", pd.Series(names).str.replace(" NE", "").values)


def choose_hubs(stops):
    reasons = {sid: [] for sid in stops.id}
    for sid in stops.id[stops.rail]:
        reasons[sid].append("railway station")
    for village, group in stops[stops.village != "hamlet"].groupby("village"):
        top = group.sort_values("destinations", ascending=False).iloc[0]
        reasons[top.id].append(f"main destination in {village}")
    hub = np.array([bool(reasons[sid]) for sid in stops.id])
    added = 0
    for i in stops.sort_values("destinations", ascending=False).index:
        if added == TOP_DESTINATIONS:
            break
        far = np.hypot(stops.x[hub] - stops.x[i], stops.y[hub] - stops.y[i]).min() >= HUB_SPACING_M
        if not hub[i] and far:
            reasons[stops.id[i]].append("frequent destination")
            hub[i] = True
            added += 1
    stops["hub"] = hub
    stops["hub_reason"] = ["; ".join(reasons[sid]) for sid in stops.id]
    return stops


def write_stops_xml(stops, path):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<!DOCTYPE transitSchedule SYSTEM "http://www.matsim.org/files/dtd/transitSchedule_v2.dtd">',
             "<transitSchedule>", "\t<transitStops>"]
    for r in stops.itertuples():
        lines.append(f'\t\t<stopFacility id="{r.id}" x="{r.x:.1f}" y="{r.y:.1f}" linkRefId="{r.link}" '
                     f'name={quoteattr(r.name)} isBlocking="false">')
        lines.append("\t\t\t<attributes>")
        lines.append(f'\t\t\t\t<attribute name="hub" class="java.lang.Boolean">{str(r.hub).lower()}</attribute>')
        lines.append("\t\t\t</attributes>")
        lines.append("\t\t</stopFacility>")
    lines += ["\t</transitStops>", "</transitSchedule>", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def feeder_station_ids(scenario, stops):
    """Platform stop facilities (train stops) of the railway stations among the shuttle stops.

    The feeder mode (shuttle + train) transfers at these platforms only; the Java config tool reads them from
    feeder_station_ids.txt. A station's shuttle stop and its platforms are separate facilities with the same
    name, so the platforms are found by name among the stops that trains serve.
    """
    schedule, routes = le.read_schedule(os.path.join(scenario, "simulation_output", "output_transitSchedule.xml.gz"))
    train_stops = {stop for r in routes if r["mode"] == "rail" for stop, _, _ in r["profile"]}
    names = set(stops.name[stops.rail])
    ids = sorted(s for s in train_stops if schedule[s]["name"] in names)
    missing = names - {schedule[s]["name"] for s in ids}
    if missing:
        raise SystemExit(f"no train platforms found for {sorted(missing)}")
    return ids


def write_fleet(stops, n, path):
    starts = stops.link[stops.rail].tolist()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<!DOCTYPE vehicles SYSTEM "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd">', "<vehicles>"]
    for i in range(n):
        lines.append(f'\t<vehicle id="shuttle_{i + 1}" start_link="{starts[i % len(starts)]}" '
                     f't_0="{SERVICE_START:.1f}" t_1="{SERVICE_END:.1f}" capacity="{SEATS}"/>')
    lines += ["</vehicles>", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def map_figure(stops, segments, st, out):
    fig, ax = plt.subplots(figsize=(8.5, 8.0))
    ax.add_collection(LineCollection(segments, colors="#e3e3e3", linewidths=0.6, zorder=1))
    bx, by = st["area"].exterior.xy
    ax.plot(bx, by, color="#bbbbbb", lw=0.8, ls="--", zorder=2)
    for kind in ("existing", "new"):
        sel = stops[stops.kind == kind]
        ax.scatter(sel.x, sel.y, s=22 if kind == "existing" else 40, c=COLOURS[kind], zorder=4,
                   edgecolors="white", linewidths=0.6)
    hubs = stops[stops.hub].sort_values("rail", ascending=False)
    ax.scatter(hubs.x, hubs.y, s=150, facecolors="none", edgecolors=COLOURS["hub"], linewidths=1.6, zorder=5)
    placed = []   # one label per group of hubs within 250 m (a station and its bus stop); left if crowded
    for r in hubs.itertuples():
        if any(np.hypot(r.x - x, r.y - y) < 250 for x, y in placed):
            continue
        crowded = any(0 < x - r.x < 1500 and abs(y - r.y) < 300 and np.hypot(x - r.x, y - r.y) >= 250
                      for x, y in zip(hubs.x, hubs.y))
        label = r.name.split(" (")[0].replace(" NE", "") + (" station" if r.rail else "")
        ax.annotate(label, (r.x, r.y), xytext=(-8 if crowded else 8, 5), textcoords="offset points",
                    ha="right" if crowded else "left", fontsize=7, color="#1a1a1a", zorder=6,
                    path_effects=[patheffects.withStroke(linewidth=2.5, foreground="white")])
        placed.append((r.x, r.y))
    minx, miny, maxx, maxy = st["area"].bounds
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    ax.plot([maxx - 1300, maxx - 300], [miny + 300, miny + 300], color="#333333", lw=1.5)
    ax.annotate("1 km", (maxx - 800, miny + 300), xytext=(0, 4), textcoords="offset points", ha="center",
                fontsize=8, color="#333333")
    ax.set_title(f"Shuttle stops: {len(stops)} ({(stops.kind == 'new').sum()} new), "
                 f"{stops.hub.sum()} of them hubs", fontsize=11, loc="left")
    handles = [Line2D([], [], marker="o", ls="", color=COLOURS["existing"], markersize=5, label="Existing stop"),
               Line2D([], [], marker="o", ls="", color=COLOURS["new"], markersize=6, label="New stop"),
               Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=COLOURS["hub"],
                      markersize=11, label="Hub: every trip starts or ends at one")]
    ax.legend(handles=handles, loc="lower left", frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--results", required=True, help="folder with stop_coverage/ and stop_placement/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--settlements", nargs="+", default=sc.DEFAULT_AREA)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    st = sc.load_study_area(args.scenario, args.settlements)
    network = os.path.join(args.scenario, "simulation_output", "output_network.xml.gz")
    links = read_stop_links(network, st["area"])
    stops = build_stops(args.results, links)
    stops["village"] = stop_villages(stops, st)
    dest, dest_total, dest_near = destination_counts(args.scenario, stops, st["area"])
    stops = stops.join(dest, on="id").fillna({c: 0 for c in dest.columns})
    stops = choose_hubs(stops)

    write_stops_xml(stops, os.path.join(args.out, "shuttle_stops.xml"))
    stops.to_csv(os.path.join(args.out, "shuttle_stops.csv"), index=False)
    for n in FLEETS:
        write_fleet(stops, n, os.path.join(args.out, f"fleet_{n}.xml"))
    stations = feeder_station_ids(args.scenario, stops)
    with open(os.path.join(args.out, "feeder_station_ids.txt"), "w", encoding="utf-8") as f:
        f.write("# Train platforms where the feeder mode (shuttle + train) transfers, one stop facility id per line\n")
        f.write("\n".join(stations) + "\n")
    _, segments = sp.read_roads(network, st["area"])
    map_figure(stops, segments, st, os.path.join(args.out, "map_shuttle_stops.png"))

    homes = st["area_homes"]
    walk = sp.min_distance(homes.x.values, homes.y.values, stops.x.values, stops.y.values)

    pd.set_option("display.width", 220)
    print(f"== {len(stops)} stops ({(stops.kind == 'new').sum()} new), {stops.hub.sum()} hubs")
    print(f"   feeder transfer platforms: {', '.join(stations)}")
    print(f"   destinations other than home in the area: {dest_total}, of them within "
          f"{DESTINATION_RADIUS_M:.0f} m of a stop: {dest_near}")
    print(f"   stop moved onto its link: median {stops.moved_m.median():.0f} m, max {stops.moved_m.max():.0f} m")
    print(f"   model residents in the area: {len(homes) * SCALE:.0f}; beyond 500 m of a stop: "
          f"{(walk >= 500).sum() * SCALE:.0f}; beyond the walking limit {WALK_LIMIT_M:.0f} m: "
          f"{(walk >= WALK_LIMIT_M).sum() * SCALE:.0f}; farthest {walk.max():.0f} m")
    cols = ["id", "name", "village", "hub_reason", "destinations", "moved_m"]
    print(stops[cols].sort_values(["hub_reason", "destinations"], ascending=[True, False]).to_string(index=False))


if __name__ == "__main__":
    main()
