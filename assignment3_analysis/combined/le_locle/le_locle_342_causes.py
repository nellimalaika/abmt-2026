#!/usr/bin/env python3
"""Le Locle: why do former riders of line 342 not use the shuttle?

English port of Nelli's le_locle_ursachen_342.py (decision 16); same logic. Changes: English names,
comments, labels and output keys; the helpers it took from le_locle_gewinner_verlierer.py are included
here; the shuttle mode name is an option (--shuttle-mode, combined run: shuttle_lelocle); the schedule
that gives each line's mode can be passed directly (--schedule, e.g. the run's output_transitSchedule.xml.gz).

For every trip that boards line 342 between 09:00 and 15:00 in the reference run (B0), checks whether the
shuttle is allowed at all under the rules of LeLocleShuttle.java:

- shuttle only: start AND end lie at most <radius> from a shuttle stop.
- feeder:       exactly one of the two lies in the area; the trip then runs via Le Locle station and
                must contain a train leg.
- otherwise:    no shuttle offer.

The result is set against the mode used in the shuttle run. Reads the trips and legs tables locally and
prints counts only.
"""
import argparse
import csv
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path.home() / "Desktop/ETH/Agentbased/le_locle_shuttle"
START, END = 9 * 3600, 15 * 3600
RAIL = {"rail", "train"}
LINE = "92-342-j26-1"
SHUTTLE = "shuttle_lelocle"   # DRT mode of the Le Locle shuttle (old runs: le_locle_shuttle)


# Helpers from le_locle_gewinner_verlierer.py (unchanged logic)
def seconds(text):
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def table(path):
    if not path.is_file():
        raise ValueError("File missing: " + str(path))
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f, delimiter=";")


def read_trips(folder):
    trips = {}
    for r in table(folder / "output_trips.csv.gz"):
        trips[r["trip_id"]] = {"person": r["person"], "time": seconds(r["trav_time"]),
                               "wait": seconds(r["wait_time"]), "modes": frozenset(r["modes"].split("-"))}
    return trips


def category(trip, lines=()):
    """Mode of a trip, derived from its legs."""
    if trip is None:
        return "not completed (e.g. rejected)"
    modes = trip["modes"]
    if SHUTTLE in modes:
        return "shuttle + train" if "pt" in modes else "shuttle only"
    if "pt" in modes:
        return "PT without shuttle, with line 342" if LINE in lines else "PT without shuttle, other lines"
    for mode, name in (("car", "car"), ("car_passenger", "car passenger"), ("bike", "bike")):
        if mode in modes:
            return name
    if modes <= {"walk", "remote_walk", "walk_loop"}:
        return "walk"
    return "other"


def line_modes(schedule):
    """Mode of each line from the schedule (bus, rail, ...)."""
    if not schedule.is_file():
        raise ValueError("File missing: " + str(schedule))
    modes, line = {}, None
    with gzip.open(schedule) as f:
        for event, e in ET.iterparse(f, events=("start", "end")):
            if event == "start" and e.tag == "transitLine":
                line = e.get("id")
            elif event == "end" and e.tag == "transportMode":
                modes.setdefault(line, e.text)
            elif event == "end" and e.tag == "transitRoute":
                e.clear()
    return modes


def shuttle_settings(run):
    """Stops file and access radius from the shuttle run's configuration (module leLocleShuttle)."""
    config = run / "output_config.xml"
    if not config.is_file():
        raise ValueError("File missing: " + str(config))
    module = ET.parse(config).getroot().find("./module[@name='leLocleShuttle']")
    if module is None:
        raise ValueError("The configuration has no module leLocleShuttle; give --stops-file and --radius-m.")
    values = {p.get("name"): p.get("value") for p in module.findall("param")}
    return Path(values["stopsFile"]), float(values["accessRadius_m"])


def read_stops(path):
    if not path.is_file():
        raise ValueError("Stops file missing: " + str(path))
    stops = [(float(e.get("x")), float(e.get("y"))) for e in ET.parse(path).getroot().iter("stopFacility")]
    if not stops:
        raise ValueError("No shuttle stops found: " + str(path))
    return stops


def distance_class(d, radius):
    if d <= radius:
        return "in the area"
    for limit, name in ((1000, "up to 1 km"), (2000, "1 to 2 km"), (5000, "2 to 5 km")):
        if d <= limit:
            return name
    return "over 5 km"


def main():
    global LINE, SHUTTLE
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reference-dir", type=Path, default=BASE / "B0_referenz_20261207_142709_329830",
                        help="Folder of the reference run (B0); its MATSim output is in <folder>/output.")
    parser.add_argument("--shuttle-run-dir", type=Path, help="S_integration_<timestamp> folder of the shuttle run.")
    parser.add_argument("--variant", default="S2_8plaetze")
    parser.add_argument("--reference-output", type=Path, help="Optional: MATSim output folder of the reference directly.")
    parser.add_argument("--shuttle-output", type=Path, help="Optional: MATSim output folder of the shuttle run directly.")
    parser.add_argument("--schedule", type=Path,
                        help="Optional: transit schedule for the lines' modes, e.g. the run's output_transitSchedule.xml.gz "
                             "(default: output_transitSchedule.xml.gz in the reference output folder).")
    parser.add_argument("--stops-file", type=Path, help="Optional: shuttle stops (otherwise from the run's configuration).")
    parser.add_argument("--radius-m", type=float, help="Optional: access radius (otherwise from the run's configuration).")
    parser.add_argument("--line-id", default="92-342-j26-1")
    parser.add_argument("--shuttle-mode", default=SHUTTLE,
                        help="DRT mode of the shuttle (default shuttle_lelocle; old runs: le_locle_shuttle).")
    args = parser.parse_args()
    LINE = line = args.line_id
    SHUTTLE = args.shuttle_mode
    try:
        b0 = (args.reference_output or args.reference_dir / "output").expanduser().resolve()
        if args.shuttle_output:
            run = args.shuttle_output.expanduser().resolve()
        elif args.shuttle_run_dir:
            run = (args.shuttle_run_dir / args.variant / "output_check").expanduser().resolve()
        else:
            raise ValueError("Give --shuttle-run-dir or --shuttle-output.")
        if args.stops_file and args.radius_m:
            stops_file, radius = args.stops_file.expanduser().resolve(), args.radius_m
        else:
            stops_file, radius = shuttle_settings(run)
            stops_file = args.stops_file.expanduser().resolve() if args.stops_file else stops_file
            radius = args.radius_m or radius
        stops = read_stops(stops_file)
        print("Reading the trips and legs tables locally; output aggregated only.", file=sys.stderr)

        schedule = (args.schedule.expanduser().resolve() if args.schedule
                    else b0 / "output_transitSchedule.xml.gz")
        modes = line_modes(schedule)

        # PT legs per trip in the reference; affected are trips that board the line in the window.
        chains, affected, boardings = defaultdict(list), set(), 0
        for r in table(b0 / "output_legs.csv.gz"):
            if r["transit_line"]:
                dep = seconds(r["dep_time"])
                chains[r["trip_id"]].append((dep, r["transit_line"]))
                if r["transit_line"] == line and START <= dep + seconds(r["wait_time"]) < END:
                    boardings += 1
                    affected.add(r["trip_id"])

        # Start and end coordinates of the affected trips in the reference.
        ends = {}
        for r in table(b0 / "output_trips.csv.gz"):
            if r["trip_id"] in affected:
                ends[r["trip_id"]] = ((float(r["start_x"]), float(r["start_y"])), (float(r["end_x"]), float(r["end_y"])),
                                      r["start_activity_type"], r["end_activity_type"])
        if set(ends) != affected:
            raise ValueError("Legs without a matching trip in the reference; the tables do not fit together.")

        trips_s = read_trips(run)
        lines_s = defaultdict(set)
        for r in table(run / "output_legs.csv.gz"):
            if r["transit_line"] and r["trip_id"] in affected:
                lines_s[r["trip_id"]].add(r["transit_line"])

        def nearest(point, activity):
            if activity in ("outside", "border"):
                return math.inf
            return min(math.hypot(point[0] - x, point[1] - y) for x, y in stops)

        rule_by_outcome = defaultdict(Counter)
        chain_by_rule = defaultdict(Counter)
        far_end = defaultdict(Counter)
        rules = Counter()
        for trip in affected:
            a, b, type_a, type_b = ends[trip]
            da, db = nearest(a, type_a), nearest(b, type_b)
            sequence = [modes.get(l, "?") if l != line else "342" for _, l in sorted(chains[trip])]
            others = {m for m in sequence if m != "342"}
            has_rail = bool(others & RAIL)
            chain = ("line 342 only" if not others else "342 and train" if others <= RAIL
                     else "342, other bus and train" if has_rail else "342 and other bus, no train")
            near_a, near_b = da <= radius, db <= radius
            if near_a and near_b:
                rule = "shuttle only allowed (start and end in the area)"
            elif near_a != near_b:
                rule = ("feeder allowed, reference trip with train" if has_rail
                        else "feeder allowed only with train, reference trip without train")
                far_end[rule][distance_class(db if near_a else da, radius)] += 1
            else:
                rule = "no shuttle offer (start and end outside the area)"
                far_end[rule][distance_class(min(da, db), radius) + " (nearer end)"] += 1
            outcome = category(trips_s.get(trip), lines_s.get(trip, ()))
            rules[rule] += 1
            rule_by_outcome[rule][outcome] += 1
            chain_by_rule[rule][chain] += 1

        result = {
            "source": {"reference": str(b0), "shuttle_run": str(run), "line": line, "schedule": str(schedule),
                       "stops_file": str(stops_file), "shuttle_stops": len(stops), "access_radius_m": radius,
                       "shuttle_mode": SHUTTLE, "time_window": "09:00:00 <= boarding time < 15:00:00"},
            "reference_boardings_in_window": boardings,
            "trips": len(affected),
            "eligibility_by_rules": {
                rule: {"trips": n,
                       "mode_in_shuttle_run": dict(rule_by_outcome[rule].most_common()),
                       "reference_trip_chain": dict(chain_by_rule[rule].most_common()),
                       **({"distance_of_other_end_to_nearest_shuttle_stop": dict(far_end[rule])}
                          if rule in far_end else {})}
                for rule, n in rules.most_common()},
            "definitions": {
                "in_the_area": "Straight-line distance from start or end to the nearest shuttle stop at most the access "
                               "radius; activities of type outside/border count as outside.",
                "feeder": "Shuttle between the end in the area and Le Locle station, then PT with at least one train leg.",
                "reference_trip_chain": "Modes of the trip's PT legs in the reference, from the schedule.",
            },
            "caveats": [
                "Counts for the simulated population as run (10% sample or cloned population); no scaling.",
                "Eligibility follows the area rules. Time window and vehicle availability are not checked here.",
                "An eligible shuttle trip need not be chosen: the mode choice weighs all alternatives.",
                "Start and end come from the trips table; the model uses the activity coordinates, so small "
                "differences at the edge of the radius are possible.",
            ],
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, ET.ParseError) as exc:
        print("Analysis stopped: " + str(exc), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
