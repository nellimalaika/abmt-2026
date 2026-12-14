"""Inputs for replacing one town bus line in a time window by an on-demand shuttle.

Written 13 December 2026 for item 7 of docs/nelli_aenderungsvorschlaege.md (a run for line 108 in
Neuchatel, chosen in docs/le_locle_line_screening.md). It builds, for one bus line and one window, the
same kind of package as Nelli's Le Locle package (results/le_locle_piora/inputs):

  schedule_without_<line>_<hh>_<hh>.xml.gz   the timetable without the line's runs whose first departure
                                             lies in the window (start <= t < end); nothing else changes
  drt_stops.xml          the stops of the removed runs as shuttle stops: same ids, names and coordinates
                         as the public stops (the fare code looks the zones up by id). A stop keeps its
                         link if cars may use it; otherwise it is attached to the nearest road link a
                         minibus can use (shuttle_inputs.nearest_link, road types of
                         stop_placement.STOP_ROADS). --extra-stops adds public stops by name that the
                         line does not serve, e.g. the station forecourt.
  <second name>          with --second-schedule: the same cut applied to another timetable, e.g. the Le
                         Locle timetable without line 342, for a run with both replacements
  station_ids.txt        rail platforms for shuttle + train, only with --station
  fleet_<n>.xml          n vehicles of 8 seats, starting at --start-stop, in service from the window's
                         start to 15 minutes after its end (as the Le Locle fleets)
  stops.csv              review table: stop, name, link, distance to the link, fare zones, distance to
                         the station
  MANIFEST.json          sources with checksums, counts, settings

With --place instead of --line-name the shuttle serves every bus, tram and funicular stop of one or more
localities (the part of the stop name before the comma) and no timetable is cut: a potential run, item 9 of
the list (Neuchatel and La Chaux-de-Fonds, docs/city_potential_run.md).

It reads the schedule, the network and the fare-zone table only: no persons, plans or events. It starts
no simulation; the job scripts and the service list of the combined runs are not changed here.

Usage (WSL, from assignment3_analysis):
  ../../.venv/bin/python combined_setup/town_line_inputs.py --line-name 108 --window 9 15 --key ntl108 \
      --start-stop "Neuchâtel, Place Pury" --fleets 1 2 3 --out results/town_line_inputs/line108_09_15
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.dirname(HERE)
SCENARIO = os.path.join(os.path.dirname(os.path.dirname(ANALYSIS)), "scenario_inputs")
sys.path.insert(0, ANALYSIS)
SEATS = 8
AFTER_WINDOW_S = 900.0


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def seconds(value):
    parts = [float(p) for p in value.split(":")]
    if len(parts) != 3 or not all(math.isfinite(p) for p in parts):
        raise ValueError("unknown time format in the schedule: " + value)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def departure_records(schedule):
    records = {}
    for line in schedule.findall("transitLine"):
        for route in line.findall("transitRoute"):
            for dep in route.findall("./departures/departure"):
                key = (line.get("id"), route.get("id"), dep.get("id"))
                if key in records:
                    raise ValueError("departure key twice in the schedule")
                records[key] = ET.tostring(dep, encoding="unicode")
    return records


def cut_schedule(source, target, line_name, start, end):
    """Removes the line's departures with start <= first departure < end (seconds). Checks that no other
    departure changes. Returns counts, the stop facilities (id -> element attributes), the stops the
    removed runs served (in route order, first variant first) and the rail stops."""
    with gzip.open(source, "rt", encoding="utf-8-sig") as f:
        content = f.read()
    doctype = re.search(r"<!DOCTYPE[^>]*>", content)
    schedule = ET.fromstring(content)
    if schedule.tag != "transitSchedule" or doctype is None:
        raise ValueError("not a MATSim transit schedule, or the document type is missing")
    lines = [l for l in schedule.findall("transitLine") if l.get("name") == line_name]
    if len(lines) != 1:
        raise ValueError(f"{len(lines)} lines named {line_name}")
    line_id = lines[0].get("id")
    before = departure_records(schedule)
    removed, served, rail_stops, empty_routes, visits = set(), [], set(), 0, 0
    for line in schedule.findall("transitLine"):
        for route in list(line.findall("transitRoute")):
            profile = [s.get("refId") for s in route.findall("./routeProfile/stop")]
            if route.findtext("transportMode") in ("rail", "train"):
                rail_stops.update(profile)
            if line.get("id") != line_id:
                continue
            departures = route.find("departures")
            here = 0
            for dep in list(departures.findall("departure")):
                if start <= seconds(dep.get("departureTime")) < end:
                    departures.remove(dep)
                    removed.add((line_id, route.get("id"), dep.get("id")))
                    here += 1
            if here:
                served += [s for s in profile if s not in served]
                visits += here * len(profile)
                if not departures.findall("departure"):
                    line.remove(route)
                    empty_routes += 1
    after = departure_records(schedule)
    if not removed:
        raise ValueError("no departure of the line in the window")
    if set(before) - set(after) != removed or any(after[k] != before[k] for k in after):
        raise ValueError("a departure outside the selection changed")
    facilities = {s.get("id"): dict(s.attrib) for s in schedule.findall("./transitStops/stopFacility")}
    with gzip.open(target, "xt", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n' + doctype.group(0) + "\n")
        f.write(ET.tostring(schedule, encoding="unicode"))
    counts = {"line_id": line_id, "departures_before": len(before), "departures_after": len(after),
              "departures_removed": len(removed), "empty_routes_removed": empty_routes,
              "stops_of_removed_runs": len(served), "stop_visits_removed": visits}
    return counts, facilities, served, rail_stops


def schedule_stops(source):
    """Stop facilities and the stops that rail routes and other routes serve; the schedule is not changed."""
    with gzip.open(source, "rb") as f:
        root = ET.parse(f).getroot()
    facilities = {s.get("id"): dict(s.attrib) for s in root.findall("./transitStops/stopFacility")}
    rail, other = set(), set()
    for route in root.iter("transitRoute"):
        profile = [s.get("refId") for s in route.findall("./routeProfile/stop")]
        (rail if route.findtext("transportMode") in ("rail", "train") else other).update(profile)
    return facilities, rail, other


def read_zones(path, stop_ids):
    """Fare zones per stop from gtfs_zones.csv (looked up by the id before ':', as the table lists stations)."""
    wanted = {}
    for s in stop_ids:
        wanted.setdefault(re.split(r"[.:]", s)[0], []).append(s)
    zones = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            for s in wanted.get(row["stop_id"], []):
                zones[s] = f"{row['tarif network']} {row['zones']}".strip()
    return zones


def car_links(network):
    links = set()
    with gzip.open(network, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag == "link":
                if "car" in (el.get("modes") or "").split(","):
                    links.add(el.get("id"))
                el.clear()
    return links


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--line-name", help="line name in the schedule, e.g. 108: its runs in the window are removed")
    ap.add_argument("--place", nargs="+", help="instead of --line-name: localities whose stops the shuttle serves "
                                               "(stop name before the comma); no timetable is cut")
    ap.add_argument("--window", nargs=2, type=float, default=[9, 15], metavar=("START_H", "END_H"))
    ap.add_argument("--key", required=True, help="service key, e.g. ntl108 (modes shuttle_<key>, vehicle ids)")
    ap.add_argument("--start-stop", required=True, help="name of the stop where the vehicles start")
    ap.add_argument("--station", help="name of the railway station for shuttle + train; without it no station_ids.txt")
    ap.add_argument("--extra-stops", nargs="*", default=[], help="names of further public stops to serve")
    ap.add_argument("--max-move-m", type=float, help="leave out stops farther than this from a road link")
    ap.add_argument("--fleets", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--scenario", default=SCENARIO)
    ap.add_argument("--schedule", help="timetable to cut (default: the scenario's input schedule)")
    ap.add_argument("--second-schedule", nargs=2, metavar=("PATH", "NAME"),
                    help="another timetable to cut in the same way, and the output file name")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    import shuttle_inputs as si          # nearest_link, read_stop_links (imports the plotting stack)
    from shapely.geometry import box

    os.makedirs(args.out, exist_ok=False)
    source = args.schedule or os.path.join(args.scenario, "neuchatel_transit_schedule.xml.gz")
    network = os.path.join(args.scenario, "neuchatel_network.xml.gz")
    start, end = args.window[0] * 3600.0, args.window[1] * 3600.0
    if bool(args.line_name) == bool(args.place):
        raise SystemExit("give either --line-name or --place")
    if args.place:
        if args.second_schedule:
            raise SystemExit("--second-schedule needs --line-name")
        facilities, rail_stops, other = schedule_stops(source)
        served = sorted(s for s in other - rail_stops
                        if (facilities[s].get("name") or "").split(",")[0].strip() in set(args.place))
        if not served:
            raise SystemExit(f"no stop of {args.place}")
        counts = {"places": args.place, "stops_of_the_places": len(served), "departures_removed": 0}
    else:
        tag = f"{args.line_name}_{int(args.window[0]):02d}_{int(args.window[1]):02d}"
        target = os.path.join(args.out, f"schedule_without_{tag}.xml.gz")
        counts, facilities, served, rail_stops = cut_schedule(source, target, args.line_name, start, end)

    second = None
    if args.second_schedule:
        second, _, served2, _ = cut_schedule(args.second_schedule[0], os.path.join(args.out, args.second_schedule[1]),
                                             args.line_name, start, end)
        if second["departures_removed"] != counts["departures_removed"] or served2 != served:
            raise ValueError("the second timetable does not hold the same runs of the line")
        second["source"] = {"file": os.path.basename(args.second_schedule[0]), "sha256": digest(args.second_schedule[0])}
    line_stops = len(served)
    for name in args.extra_stops:
        extra = [s for s, a in facilities.items() if a.get("name") == name and s not in rail_stops and s not in served]
        if not extra:
            raise ValueError(f"no public stop named {name}")
        served += sorted(extra)
    xy = np.array([[float(facilities[s]["x"]), float(facilities[s]["y"])] for s in served])
    links = si.read_stop_links(network, box(xy[:, 0].min(), xy[:, 1].min(), xy[:, 0].max(), xy[:, 1].max()))
    cars = car_links(network)
    found = []
    for s, (x, y) in zip(served, xy):          # keep the public stop's own link where a minibus can drive
        own = facilities[s].get("linkRefId")
        found.append((own, x, y, 0.0) if own in cars else si.nearest_link(x, y, links))
    if any(str(f[0]) not in cars for f in found):
        raise ValueError("a shuttle stop is not on a car link")
    dropped = []
    if args.max_move_m is not None:      # a stop far from any road cannot be served where passengers wait
        keep = [float(f[3]) <= args.max_move_m for f in found]
        dropped = sorted({facilities[s].get("name") or s for s, k in zip(served, keep) if not k})
        served = [s for s, k in zip(served, keep) if k]
        found = [f for f, k in zip(found, keep) if k]
        xy = xy[np.array(keep)]
    zones = read_zones(os.path.join(args.scenario, "gtfs_zones.csv"), served)

    station = sorted(s for s in rail_stops if args.station and facilities[s].get("name") == args.station)
    if args.station and not station:
        raise ValueError(f"no rail platform named {args.station}")
    sxy = np.array([[float(facilities[s]["x"]), float(facilities[s]["y"])] for s in station]) if station else None

    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<!DOCTYPE transitSchedule SYSTEM "http://www.matsim.org/files/dtd/transitSchedule_v2.dtd">',
             "<transitSchedule>", "  <transitStops>"]
    rows = []
    for s, (x, y), (link, _, _, moved) in zip(served, xy, found):
        name = facilities[s].get("name") or s
        lines.append(f'    <stopFacility id={quoteattr(s)} x="{x}" y="{y}" linkRefId={quoteattr(str(link))} '
                     f'name={quoteattr(name)} isBlocking="false" />')
        row = {"stop": s, "name": name, "x": round(x, 1), "y": round(y, 1), "link": link,
               "distance_to_link_m": round(float(moved), 1), "fare_zones": zones.get(s, "")}
        if station:
            row["distance_to_station_m"] = round(float(np.hypot(sxy[:, 0] - x, sxy[:, 1] - y).min()))
        rows.append(row)
    lines += ["  </transitStops>", "</transitSchedule>", ""]
    with open(os.path.join(args.out, "drt_stops.xml"), "x", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(args.out, "stops.csv"), "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if station:
        with open(os.path.join(args.out, "station_ids.txt"), "x", encoding="utf-8") as f:
            f.write(",".join(station) + "\n")

    starts = [r for r in rows if r["name"] == args.start_stop]
    if not starts:
        raise ValueError(f"no stop named {args.start_stop} among the line's stops")
    start_link = starts[0]["link"]
    for n in args.fleets:
        fl = ['<?xml version="1.0" encoding="utf-8"?>',
              '<!DOCTYPE vehicles SYSTEM "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd">', "<vehicles>"]
        fl += [f'  <vehicle id="{args.key}_shuttle_{i}" start_link="{start_link}" t_0="{start}" '
               f't_1="{end + AFTER_WINDOW_S}" capacity="{SEATS}" />' for i in range(n)]
        with open(os.path.join(args.out, f"fleet_{n}.xml"), "x", encoding="utf-8") as f:
            f.write("\n".join(fl + ["</vehicles>"]))

    manifest = {"line_name": args.line_name, "window_h": args.window, "service_key": args.key,
                "schedule_source": {"file": os.path.basename(source), "sha256": digest(source)},
                "network_source": {"file": os.path.basename(network), "sha256": digest(network)},
                "schedule": counts, "second_schedule": second, "shuttle_stops": len(rows), "stop_names": len({r["name"] for r in rows}),
                "stops_of_the_line": line_stops, "extra_stops": args.extra_stops,
                "stops_left_out_far_from_a_road": dropped, "stops_without_a_zone_in_the_table": sum(not r["fare_zones"] for r in rows),
                "stops_moved_to_a_road_link": sum(r["distance_to_link_m"] > 0 for r in rows),
                "largest_distance_to_link_m": max(r["distance_to_link_m"] for r in rows),
                "fare_zones": sorted({r["fare_zones"] for r in rows}), "station": args.station, "station_platforms": station,
                "fleets": args.fleets, "seats": SEATS, "service_s": [start, end + AFTER_WINDOW_S],
                "start_stop": args.start_stop, "start_link": start_link,
                "files": {f: digest(os.path.join(args.out, f)) for f in sorted(os.listdir(args.out))}}
    with open(os.path.join(args.out, "MANIFEST.json"), "x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in manifest.items() if k != "files"}, indent=1, ensure_ascii=False))
    for r in rows if len(rows) <= 40 else sorted(rows, key=lambda r: -r["distance_to_link_m"])[:15]:
        print(" | ".join(str(v) for v in r.values()))
    near = sorted({facilities[s].get("name") for s in rail_stops
                   if np.hypot(xy[:, 0] - float(facilities[s]["x"]), xy[:, 1] - float(facilities[s]["y"])).min() <= 1500})
    print("rail stops within 1.5 km of a line stop:", near)
    if station:
        close = sorted({a.get("name") for s, a in facilities.items() if s not in rail_stops
                        and np.hypot(sxy[:, 0] - float(a["x"]), sxy[:, 1] - float(a["y"])).min() <= 250})
        print("public stops within 250 m of the station platforms:", close)


if __name__ == "__main__":
    main()
