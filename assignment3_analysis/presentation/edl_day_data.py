"""Data for the Entre-deux-Lacs shuttle animation (presentation of 15 December 2026).

Writes two files for the Manim scene `edl_day_scene.py`:
- `edl_bg.png`: the background map, 1920 x 1080, paper colour, roads, railway, canton border, village names;
- `edl_anim.json`: the map frame, the shuttle stops, every shuttle ride of the last iteration (request, pick-up
  and drop-off time, stops, vehicle, shuttle only or shuttle + train), rejections, piecewise-linear vehicle
  tracks and the train calls at the three stations.

Only stop coordinates and times leave this script: no person or trip id, no home or activity location.
Pick-up and drop-off are at shuttle stops; vehicle positions between them are straight-line estimates (the
DRT vehicle routes are not among the collected outputs).

  python edl_day_data.py --run <run folder> --scenario <scenario_inputs> --stops <shuttle_stops.csv> --out <dir>
"""
import argparse, csv, gzip, json, math, os
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
import shapefile  # pyshp

PAPER = "#EFEDE3"
INK, GRAU, NAVY, ORANGE, PETROL, ROT = "#23272F", "#595959", "#1F497D", "#B4530C", "#14919B", "#C0504D"
W_PX, H_PX = 1920, 1080
STATION_IDS = {"8504223": "Cornaux", "8504224": "Cressier", "8504225": "Le Landeron"}
SPEED = 9.0  # m/s straight-line speed of a vehicle between stops (about 32 km/h), estimate


def secs(s):
    if isinstance(s, (int, float)):
        return float(s)
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def frame_from_stops(stops):
    """A 16:9 map frame: the stops in the left half, the right third free for clock, counters and legend."""
    x0, x1 = stops.x.min(), stops.x.max()
    y0, y1 = stops.y.min(), stops.y.max()
    h = (y1 - y0) * 1.24
    w = max(h * 16 / 9, (x1 - x0) * 2.4)
    h = w * 9 / 16
    cx = (x0 + x1) / 2 + 0.13 * w
    cy = (y0 + y1) / 2 + 0.035 * h  # a little room for the title above
    return cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2


def read_network(path, frame):
    x0, x1, y0, y1 = frame
    pad = 3000
    nodes, links = {}, []
    with gzip.open(path) as f:
        for ev, el in ET.iterparse(f, events=("end",)):
            if el.tag == "node":
                nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
                el.clear()
            elif el.tag == "link":
                links.append((el.get("id"), el.get("from"), el.get("to"), float(el.get("freespeed")),
                              el.get("modes")))
                el.clear()
    out = []
    for lid, a, b, fs, modes in links:
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        if not (x0 - pad < ax < x1 + pad and y0 - pad < ay < y1 + pad):
            continue
        out.append((lid, ax, ay, bx, by, fs, modes))
    return out


def read_geometry(path, ids):
    geo = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["LinkId"] in ids:
                pts = row["Geometry"].replace("LINESTRING(", "").rstrip(")").split(",")
                geo[row["LinkId"]] = [tuple(map(float, p.split())) for p in pts]
    return geo


def read_trains(path, t0, t1):
    """Train calls (arrival time, station) at the three stations, and the railway links in order."""
    tree = ET.parse(gzip.open(path))
    root = tree.getroot()
    calls, rail_links = [], []
    for line in root.iter("transitLine"):
        for route in line.iter("transitRoute"):
            mode = route.findtext("transportMode")
            if mode not in ("rail", "train"):
                continue
            prof = route.find("routeProfile")
            offsets = []
            for st in prof.iter("stop"):
                ref = st.get("refId").split(":")[0]
                if ref in STATION_IDS:
                    off = st.get("arrivalOffset") or st.get("departureOffset")
                    offsets.append((STATION_IDS[ref], secs(off)))
            if not offsets:
                continue
            rail_links.append([l.get("refId") for l in route.find("route").iter("link")])
            for dep in route.iter("departure"):
                t = secs(dep.get("departureTime"))
                for station, off in offsets:
                    if t0 <= t + off <= t1:
                        calls.append({"t": t + off, "station": station})
    calls.sort(key=lambda c: c["t"])
    return calls, rail_links


def vehicle_tracks(rides):
    """Keyframes (t, x, y) per vehicle: stand still at a stop, leave just in time to reach the next one."""
    tracks = {}
    events = {}
    for r in rides:
        if r["vehicle"] is None:
            continue
        events.setdefault(r["vehicle"], []).append((r["pickup"], r["x0"], r["y0"]))
        events[r["vehicle"]].append((r["dropoff"], r["x1"], r["y1"]))
    for v, ev in events.items():
        ev.sort()
        keys = [ev[0]]
        for (t0, xa, ya), (t1, xb, yb) in zip(ev, ev[1:]):
            d = math.hypot(xb - xa, yb - ya)
            travel = min(d / SPEED, max(t1 - t0, 0.0))
            if t1 - travel > t0 + 1:
                keys.append((t1 - travel, xa, ya))
            keys.append((t1, xb, yb))
        tracks[v] = [{"t": round(t, 1), "x": round(x, 1), "y": round(y, 1)} for t, x, y in keys]
    return tracks


def draw_background(out_png, frame, net, geo, rail_paths, border, stops, villages, size_px=(W_PX, H_PX),
                    near_m=None, rounded_px=0, fontsize=22, bg=PAPER):
    """Map image. near_m: roads farther than this from every stop are drawn faint (declutter).
    rounded_px: corner radius of a transparent rounded-rectangle mask (map panel)."""
    import numpy as np
    from PIL import Image, ImageDraw
    x0, x1, y0, y1 = frame
    font_manager.fontManager.addfont("/usr/share/fonts/truetype/crosextra/Caladea-Italic.ttf")
    fig = plt.figure(figsize=(size_px[0] / 100, size_px[1] / 100), dpi=100, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(bg)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.axis("off")
    sx, sy = stops.x.to_numpy(), stops.y.to_numpy()
    for lid, ax_, ay, bx, by, fs, modes in net:
        if "car" not in modes:
            continue
        main = fs >= 16.0
        far = near_m is not None and np.min(np.hypot(sx - (ax_ + bx) / 2, sy - (ay + by) / 2)) > near_m
        pts = geo.get(lid, [(ax_, ay), (bx, by)])
        xs, ys = zip(*pts)
        if far:
            ax.plot(xs, ys, color="#E2DFD4", lw=1.0 if main else 0.5, solid_capstyle="round", zorder=1)
        else:
            ax.plot(xs, ys, color="#C9C4B6" if main else "#D9D5C9", lw=1.8 if main else 0.8,
                    solid_capstyle="round", zorder=2 if main else 1)
    for path in border:
        xs, ys = zip(*path)
        ax.plot(xs, ys, color="#BDB8AB", lw=1.0, ls=(0, (4, 3)), zorder=2)
    for path in rail_paths:
        xs, ys = zip(*path)
        ax.plot(xs, ys, color="#5E6168", lw=4.0, zorder=3, solid_capstyle="round")
        ax.plot(xs, ys, color=bg, lw=1.6, ls=(0, (6, 6)), zorder=4)
    for name, (vx, vy) in villages.items():
        ax.text(vx, vy, name, color=GRAU, fontsize=fontsize, fontfamily="Caladea", fontstyle="italic",
                ha="center", va="center", zorder=5, alpha=0.9)
    fig.savefig(out_png, dpi=100, facecolor=bg)
    plt.close(fig)
    if rounded_px:
        im = Image.open(out_png).convert("RGBA")
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], radius=rounded_px, fill=255)
        im.putalpha(mask)
        im.save(out_png)


def panel_frame(stops, aspect):
    """Map frame for a panel of the given width/height ratio, tight around the stops."""
    x0, x1 = stops.x.min(), stops.x.max()
    y0, y1 = stops.y.min(), stops.y.max()
    h = (y1 - y0) * 1.12
    w = max(h * aspect, (x1 - x0) * 1.25)
    h = w / aspect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--stops", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--t0", default="05:00:00")
    ap.add_argument("--t1", default="24:30:00")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0, t1 = secs(a.t0), secs(a.t1)

    stops = pd.read_csv(a.stops)
    frame = frame_from_stops(stops)

    legs = pd.read_csv(f"{a.run}/output_legs.csv.gz", sep=";", low_memory=False,
                       usecols=["trip_id", "dep_time", "trav_time", "wait_time", "distance", "mode",
                                "start_x", "start_y", "end_x", "end_y", "vehicle_id"])
    edl = legs[legs["mode"] == "shuttle_edl"].copy()
    trip_modes = legs[legs["trip_id"].isin(edl["trip_id"])].groupby("trip_id")["mode"].apply(set)
    rides, rejected = [], []
    for _, r in edl.iterrows():
        dep = secs(r.dep_time)
        feeder = "pt" in trip_modes[r.trip_id]
        if pd.isna(r.vehicle_id):
            rejected.append({"t": dep, "x": round(r.start_x, 1), "y": round(r.start_y, 1), "feeder": feeder})
            continue
        rides.append({"request": dep, "pickup": dep + secs(r.wait_time), "dropoff": dep + secs(r.trav_time),
                      "x0": round(r.start_x, 1), "y0": round(r.start_y, 1),
                      "x1": round(r.end_x, 1), "y1": round(r.end_y, 1),
                      "vehicle": r.vehicle_id, "feeder": bool(feeder)})
    rides.sort(key=lambda r: r["request"])

    net = read_network(f"{a.scenario}/neuchatel_network.xml.gz", frame)
    geo = read_geometry(f"{a.scenario}/neuchatel_network_geometry.csv", {n[0] for n in net})
    calls, rail_routes = read_trains(f"{a.scenario}/neuchatel_transit_schedule.xml.gz", t0, t1)
    byid = {n[0]: n for n in net}
    rail_paths, seen = [], set()
    for route in rail_routes:
        for lid in route:
            if lid in seen or lid not in byid:
                continue
            seen.add(lid)
            _, ax_, ay, bx, by, _, _ = byid[lid]
            rail_paths.append(geo.get(lid, [(ax_, ay), (bx, by)]))

    border = []
    sf = shapefile.Reader(f"{a.scenario}/Boundary/neuchatel.shp")
    for shp in sf.shapes():
        parts = list(shp.parts) + [len(shp.points)]
        for i, j in zip(parts, parts[1:]):
            border.append(shp.points[i:j])

    # Village names beside their stops (offsets in metres, set by eye so they clear the railway)
    offsets = {"Cornaux": (-1150, 0), "Cressier": (-1150, 250), "Le Landeron": (300, 850),
               "Lignières": (1300, 250), "Enges": (-800, 250), "Wavre": (-950, 0), "Thielle": (850, -250)}
    villages = {}
    for name, g in stops.groupby("village"):
        if name in offsets:
            dx, dy = offsets[name]
            villages[name] = (g.x.mean() + dx, g.y.mean() + dy)

    draw_background(f"{a.out}/edl_bg.png", frame, net, geo, rail_paths, border, stops, villages)
    # Map panel for the boxed layouts: 1100 x 880 px, roads beyond 1.2 km of a stop faint, rounded corners
    pframe = panel_frame(stops, 1100 / 880)
    draw_background(f"{a.out}/edl_panel.png", pframe, net, geo, rail_paths, border, stops, villages,
                    size_px=(1100, 880), near_m=1200, rounded_px=22, fontsize=21, bg="#F8F7F2")

    st = [{"name": s["name"], "x": round(s.x, 1), "y": round(s.y, 1), "hub": bool(s.hub), "station": bool(s.rail),
           "village": s.village}
          for _, s in stops.iterrows()]
    data = {"frame": frame, "panel_frame": pframe, "px": [W_PX, H_PX], "stops": st, "rides": rides,
            "rejected": rejected,
            "tracks": vehicle_tracks(rides), "trains": calls,
            "note": "last iteration (60) of comb_c-2.25_e2_l2_w; vehicle paths between stops are straight-line estimates"}
    with open(f"{a.out}/edl_anim.json", "w") as f:
        json.dump(data, f, indent=1)

    hours = pd.Series([int(r["request"] // 3600) for r in rides]).value_counts().sort_index()
    print(f"rides {len(rides)} (feeder {sum(r['feeder'] for r in rides)}), rejected {len(rejected)}, "
          f"vehicles {sorted(data['tracks'])}, train calls {len(calls)}, road links {len(net)}, rail links {len(rail_paths)}")
    print("rides by hour of request:", hours.to_dict())


if __name__ == "__main__":
    main()
