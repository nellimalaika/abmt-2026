"""Transit vehicles by line class for the combined runs (decision 2 of 12 December, docs/combined_runs.md).

The scenario has one transit vehicle per departure; every bus vehicle has the type "Bus" (70 seats, no
standing room). This script gives each bus vehicle a new type by the line of the departure that uses it (the
transitLine's name attribute, i.e. the public line number), in both schedules the runs use:

- Bus_trolleybus_140: lines 101, 102, 107, 302; 42 seats + 98 standing (transN lighTram 19 DC design book);
- Bus_city_85: the other transN city lines 106, 108, 109, 301, 303, 304, 310, 311, 312, 341, 342;
  31 seats + 54 standing (12 m Citaro, BLS and TPF sheets);
- Bus_interurban_78: every other bus line; 42 seats + 36 standing (Citaro LE Ü, TPF sheet).

The new types copy every other attribute of "Bus" (access and egress time, door operation, length, width, pce,
network mode, flow efficiency; "Bus" has no maximum velocity, so neither do they). Trains, ferries and
funiculars keep their types. A vehicle used by lines of two classes gets the larger type and is reported.
The file is edited as text, so everything else stays as it is.

Checks (printed and written to the --check file): every vehicle referenced by either schedule exists; vehicles
used by lines of two classes; vehicles by type before and after; capacity of lines 342 and 133 (96-736) before
and after.

Usage, from assignment3_analysis/ (a few seconds):

  python combined_setup/transit_vehicles_by_line.py
"""

import argparse
import gzip
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent
PROJECT = ANALYSIS.parent.parent
SCENARIO = PROJECT / "scenario_inputs"

CLASSES = [  # (type id, seats, standing room, line names; None = every other bus line)
    ("Bus_trolleybus_140", 42, 98, {"101", "102", "107", "302"}),
    ("Bus_city_85", 31, 54, {"106", "108", "109", "301", "303", "304", "310", "311", "312", "341", "342"}),
    ("Bus_interurban_78", 42, 36, None),
]
BASE_TYPE = "Bus"
REPORT_LINES = ("342", "133")


def line_class(name):
    for i, (_, _, _, names) in enumerate(CLASSES):
        if names is None or name in names:
            return i
    raise AssertionError


def read_schedule(path):
    """vehicle id -> set of (line name, mode) of the departures that use it."""
    root = ET.parse(gzip.open(path)).getroot()
    uses = defaultdict(set)
    for line in root.iter("transitLine"):
        name = line.get("name") or line.get("id")
        for route in line.findall("transitRoute"):
            mode = route.findtext("transportMode")
            for departure in route.iter("departure"):
                uses[departure.get("vehicleRefId")].add((name, mode))
    return uses


def read_vehicles(text):
    root = ET.fromstring(text)
    ns = root.tag[:root.tag.index("}") + 1] if root.tag.startswith("{") else ""
    capacity = {}
    for vt in root.findall(ns + "vehicleType"):
        cap = vt.find(ns + "capacity")
        capacity[vt.get("id")] = int(cap.get("seats", 0)) + int(cap.get("standingRoomInPersons", 0))
    vehicles = {v.get("id"): v.get("type") for v in root.findall(ns + "vehicle")}
    return capacity, vehicles


def line_capacity(uses, vehicles, capacity, name):
    values = Counter(capacity[vehicles[v]] for v, u in uses.items() if any(n == name for n, _ in u) and v in vehicles)
    return {str(k): n for k, n in sorted(values.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vehicles", type=Path, default=SCENARIO / "neuchatel_transit_vehicles.xml.gz")
    parser.add_argument("--schedules", type=Path, nargs="+", default=[
        SCENARIO / "neuchatel_transit_schedule.xml.gz",
        ANALYSIS / "results" / "le_locle_piora" / "inputs" / "fahrplan_ohne_342_09_15.xml.gz"])
    parser.add_argument("--out", type=Path, default=ANALYSIS / "results" / "combined_inputs" /
                        "transit_vehicles_by_line.xml.gz")
    parser.add_argument("--check", type=Path, default=ANALYSIS / "results" / "combined_inputs" /
                        "transit_vehicles_by_line_check.json")
    args = parser.parse_args()

    text = gzip.open(args.vehicles).read().decode("utf-8")
    capacity, vehicles = read_vehicles(text)
    uses_by_schedule = {p.name: read_schedule(p) for p in args.schedules}
    uses = defaultdict(set)
    for u in uses_by_schedule.values():
        for v, s in u.items():
            uses[v] |= s

    check = {"inputs": {"vehicles": str(args.vehicles), "schedules": [str(p) for p in args.schedules]},
             "vehicles_in_file": len(vehicles),
             "referenced_by_schedule": {k: len(u) for k, u in uses_by_schedule.items()},
             "referenced_but_missing": {k: sorted(set(u) - set(vehicles)) for k, u in uses_by_schedule.items()},
             "not_referenced_by_any_schedule": len(set(vehicles) - set(uses))}

    new_type, two_classes, non_bus_type, mixed_modes = {}, [], Counter(), []
    for v, u in uses.items():
        modes = {m for _, m in u}
        if "bus" not in modes:
            continue
        if modes != {"bus"}:
            mixed_modes.append(v)
        names = {n for n, m in u if m == "bus"}
        classes = {line_class(n) for n in names}
        best = max(classes, key=lambda i: CLASSES[i][1] + CLASSES[i][2])
        if len(classes) > 1:
            two_classes.append({"vehicle_lines": sorted(names), "type": CLASSES[best][0]})
        if vehicles.get(v) != BASE_TYPE:
            non_bus_type[vehicles.get(v)] += 1
        new_type[v] = CLASSES[best][0]
    check["bus_vehicles_reassigned"] = len(new_type)
    check["bus_vehicles_with_lines_of_two_classes"] = two_classes
    check["bus_vehicles_whose_type_was_not_Bus"] = dict(non_bus_type)
    check["vehicles_used_by_bus_and_other_modes"] = len(mixed_modes)

    # New vehicle types: copies of the "Bus" block with another id and capacity, inserted after it.
    block = re.search(r'(\t<vehicleType id="%s">.*?</vehicleType>\n)' % re.escape(BASE_TYPE), text, re.S).group(1)
    copies = ""
    for type_id, seats, standing, _ in CLASSES:
        copy = block.replace('<vehicleType id="%s">' % BASE_TYPE, '<vehicleType id="%s">' % type_id)
        copy, n = re.subn(r'<capacity seats="\d+" standingRoomInPersons="\d+">',
                          '<capacity seats="%d" standingRoomInPersons="%d">' % (seats, standing), copy)
        assert n == 1, "capacity element of type Bus not found"
        copies += "\n" + copy
    out = text.replace(block, block + copies, 1)

    def retype(match):
        vehicle = match.group(1)
        return '<vehicle id="%s" type="%s"' % (vehicle, new_type.get(vehicle, match.group(2)))
    out, n_vehicles = re.subn(r'<vehicle id="([^"]+)" type="([^"]+)"', retype, out)
    assert n_vehicles == len(vehicles)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.out, "wb") as f:
        f.write(out.encode("utf-8"))

    # Re-read the written file for the checks after the change.
    capacity_after, vehicles_after = read_vehicles(gzip.open(args.out).read().decode("utf-8"))
    assert set(vehicles_after) == set(vehicles)
    assert all(vehicles_after[v] == t for v, t in new_type.items())
    check["referenced_but_missing_after"] = {k: len(set(u) - set(vehicles_after)) for k, u in uses_by_schedule.items()}
    check["vehicles_by_type_before"] = dict(Counter(vehicles.values()).most_common())
    check["vehicles_by_type_after"] = dict(Counter(vehicles_after.values()).most_common())
    check["capacity_of_new_types"] = {t: capacity_after[t] for t, _, _, _ in CLASSES}
    check["bus_lines_by_type"] = {t: sorted({n for v, u in uses.items() if new_type.get(v) == t for n, m in u
                                             if m == "bus"}, key=lambda s: (len(s), s)) for t, _, _, _ in CLASSES}
    check["line_capacity_places_to_vehicles"] = {
        name: {"before": line_capacity(uses, vehicles, capacity, name),
               "after": line_capacity(uses, vehicles_after, capacity_after, name)} for name in REPORT_LINES}
    args.check.write_text(json.dumps(check, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in check.items() if k != "bus_lines_by_type"}, indent=1, ensure_ascii=False))
    print("written: %s, %s" % (args.out, args.check))


if __name__ == "__main__":
    main()
