#!/usr/bin/env python3
"""Read existing MATSim files locally and print aggregate counts only.

English port of Nelli's le_locle_342_zaehlung.py (decision 16); same logic. Changes: English names and
output keys; the shuttle mode name is an option (--shuttle-mode, combined run: shuttle_lelocle); the
MATSim output folders can be given directly (--reference-output, --shuttle-output, as in the causes script).

No simulation is started; no input file is changed and no network is used.
Window: 09:00 <= event time < 15:00. A bus run, a stop call and a passenger boarding are deliberately
separate units. Shuttle rides are not assumed to have belonged to bus line 342 before the intervention.
Needs the events of the last iteration (ITERS/it.<n>/<n>.events.xml.gz or output_events.xml.gz).
"""

import argparse
import csv
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse


BEGIN, END, DUTY_END = 9 * 3600, 15 * 3600, 15 * 3600 + 15 * 60
MODE = "shuttle_lelocle"   # DRT mode of the Le Locle shuttle (old runs: le_locle_shuttle)
BASE = Path.home() / "Desktop/ETH/Agentbased/le_locle_shuttle"


def xml_open(path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb")


def xml_read(path):
    with xml_open(path) as stream:
        return ET.parse(stream).getroot()


def seconds(text):
    parts = str(text).split(":")
    if len(parts) == 3:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    return float(text)


def in_window(time):
    return BEGIN <= time < END


def value(root, module, name):
    param = root.find("./module[@name='%s']/param[@name='%s']" % (module, name))
    return None if param is None else param.get("value")


def number(text):
    try:
        result = float(text)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def local_reference(text, config):
    if not text or text == "null":
        return None
    parsed = urlparse(text)
    if parsed.scheme == "file" and not parsed.netloc:
        result = Path(unquote(parsed.path))
    elif parsed.scheme:
        raise ValueError("A required input is not a local file.")
    else:
        result = Path(text).expanduser()
    return result if result.is_absolute() else config.parent / result


def config_info(out, input_config):
    candidates = (out / "output_config.xml", input_config)
    config = next((p for p in candidates if p is not None and p.is_file()), None)
    if config is None:
        raise ValueError("Configuration missing in the run: " + str(out))
    root = xml_read(config)
    iteration = value(root, "controller", "lastIteration")
    if iteration is None:
        iteration = value(root, "controler", "lastIteration")
    if iteration is None:
        raise ValueError("lastIteration missing in " + str(config))
    iteration = int(iteration)
    event_candidates = (
        out / "ITERS" / ("it.%d" % iteration) / ("%d.events.xml.gz" % iteration),
        out / "ITERS" / ("it.%d" % iteration) / ("%d.events.xml" % iteration),
        out / "output_events.xml.gz",
        out / "output_events.xml",
    )
    events = next((p for p in event_candidates if p.is_file()), None)
    if events is None:
        raise ValueError("Events of the last iteration missing in " + str(out))
    schedule_candidates = [out / "output_transitSchedule.xml.gz", out / "output_transitSchedule.xml"]
    reference = local_reference(value(root, "transit", "transitScheduleFile"), config)
    if reference is not None:
        schedule_candidates.append(reference)
    schedule = next((p for p in schedule_candidates if p.is_file()), None)
    if schedule is None:
        raise ValueError("Schedule missing in " + str(out))
    sample_values = sorted({p.get("value") for p in root.iter("param")
                            if p.get("name") == "sampleSize" and p.get("value")})
    metadata = {
        "iteration": iteration,
        "configuration": str(config),
        "events_file": str(events),
        "schedule": str(schedule),
        "sampleSize_in_config": [number(v) for v in sample_values],
        "qsim_flowCapacityFactor": number(value(root, "qsim", "flowCapacityFactor")),
        "qsim_storageCapacityFactor": number(value(root, "qsim", "storageCapacityFactor")),
    }
    return metadata, events, schedule


def line_schedule(path, line_id):
    root = xml_read(path)
    lines = [line for line in root.findall("transitLine") if line.get("id") == line_id]
    if len(lines) != 1:
        raise ValueError("The given line is not present exactly once in the schedule.")
    first_stops, selected_departures = {}, set()
    count_all = 0
    for route in lines[0].findall("transitRoute"):
        first = route.find("./routeProfile/stop")
        if first is None:
            raise ValueError("A route of the selected line has no first stop.")
        route_id = route.get("id")
        first_stops[route_id] = first.get("refId")
        for departure in route.findall("./departures/departure"):
            count_all += 1
            if in_window(seconds(departure.get("departureTime"))):
                selected_departures.add((route_id, departure.get("id")))
    return first_stops, selected_departures, count_all


def customer_stats(out, iteration):
    path = out / ("drt_customer_stats_%s.csv" % MODE)
    if not path.is_file():
        return None
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [row for row in csv.DictReader(stream, delimiter=";")
                if number(row.get("iteration")) == iteration]
    if len(rows) != 1:
        raise ValueError("No unique DRT statistics row for the chosen iteration.")
    # These are whole-iteration totals, not strict-window boarding counts.
    return {key: number(rows[0].get(key)) for key in ("rides", "rides_pax", "rejections")}


def count_events(path, line_id, first_stops, selected_departures):
    bus = Counter()
    shuttle = Counter()
    active_bus = {}
    drivers = set()
    bus_started = set()
    requests, rejected, completed = set(), set(), set()
    picked_pairs, dropped_pairs = set(), set()
    selected_bus_boardings = 0
    task_types = Counter()
    shuttle_event_types = Counter()
    total = 0

    with xml_open(path) as stream:
        parser = ET.iterparse(stream, events=("start", "end"))
        _, root = next(parser)
        for action, element in parser:
            if action != "end" or element.tag != "event":
                continue
            a = element.attrib
            total += 1
            time = float(a["time"])
            if not math.isfinite(time):
                raise ValueError("An event has no finite time.")
            inside = in_window(time)
            event_type = a.get("type", "")

            if event_type == "TransitDriverStarts":
                driver = a["driverId"]
                drivers.add(driver)
                active_bus[a["vehicleId"]] = (
                    a["transitLineId"], a["transitRouteId"], a["departureId"], driver
                )
            elif event_type in ("VehicleArrivesAtFacility", "VehicleDepartsAtFacility", "PersonEntersVehicle"):
                service = active_bus.get(a.get("vehicle"))
                if service and service[0] == line_id:
                    route, departure, driver = service[1:]
                    if event_type == "VehicleArrivesAtFacility":
                        if inside:
                            bus["stop_arrivals_09_15"] += 1
                    elif event_type == "VehicleDepartsAtFacility":
                        if inside:
                            bus["stop_departures_09_15"] += 1
                        if route not in first_stops:
                            raise ValueError("A route that was driven is missing in the output schedule.")
                        key = (route, departure)
                        if a["facility"] == first_stops[route] and key not in bus_started:
                            bus_started.add(key)
                            if inside:
                                bus["run_starts_at_first_stop_09_15"] += 1
                    elif a["person"] != driver and a["person"] not in drivers:
                        if inside:
                            bus["passenger_boardings_09_15"] += 1
                        if (route, departure) in selected_departures:
                            selected_bus_boardings += 1

            if a.get("mode") == MODE:
                shuttle_event_types[event_type] += 1
                # DRT reports submitted requests as "DrtRequest submitted".
                if event_type in ("DrtRequest submitted", "PassengerRequest submitted"):
                    if inside:
                        requests.add(a["request"])
                elif event_type == "PassengerRequest rejected":
                    if inside:
                        rejected.add(a["request"])
                elif event_type in ("passenger picked up", "passenger dropped off"):
                    key = (a["request"], a["person"])
                    seen = picked_pairs if event_type == "passenger picked up" else dropped_pairs
                    if key in seen:
                        raise ValueError("Duplicate pick-up/drop-off event; exact count stopped.")
                    seen.add(key)
                    if event_type == "passenger picked up":
                        if inside:
                            shuttle["passenger_boardings_09_15"] += 1
                        if BEGIN <= time < DUTY_END:
                            shuttle["passenger_boardings_09_1515"] += 1
                    else:
                        completed.add(a["request"])
                        if inside:
                            shuttle["passenger_alightings_09_15"] += 1

            if event_type == "dvrpTaskStarted" and a.get("dvrpMode") == MODE:
                task_type = a["taskType"]
                task_types[task_type] += 1
                if inside:
                    if task_type == "DRIVE":
                        shuttle["drive_tasks_started_09_15"] += 1
                    elif task_type == "STOP":
                        shuttle["stop_tasks_started_09_15"] += 1
            element.clear()
            if total % 10000 == 0:
                root.clear()
            if total % 1000000 == 0:
                print("  %.1f million events read ..." % (total / 1e6), file=sys.stderr, flush=True)

    # Reaching this point requires a complete XML document and a valid gzip end.
    bus_result = {key: bus[key] for key in (
        "run_starts_at_first_stop_09_15", "stop_arrivals_09_15",
        "stop_departures_09_15", "passenger_boardings_09_15"
    )}
    bus_result["boardings_on_the_09_15_runs_also_after_15h"] = selected_bus_boardings
    shuttle_result = {key: shuttle[key] for key in (
        "passenger_boardings_09_15", "passenger_boardings_09_1515", "passenger_alightings_09_15"
    )}
    shuttle_result.update({
        "requests_submitted_09_15": len(requests),
        "rejection_events_09_15": len(rejected),
        "completed_requests_whole_iteration": len(completed),
        "drive_tasks_started_09_15": shuttle["drive_tasks_started_09_15"] if task_types else None,
        "stop_tasks_started_09_15": shuttle["stop_tasks_started_09_15"] if task_types else None,
        "vehicle_tasks_whole_iteration": dict(sorted(task_types.items())),
        "passenger_events_whole_iteration": dict(sorted(shuttle_event_types.items())),
    })
    if shuttle_event_types and not (picked_pairs or rejected):
        raise ValueError("Shuttle events present, but no expected pick-up/rejection recognised.")
    return {"xml_read_completely": True, "events_read": total,
            "bus_342": bus_result, "shuttle": shuttle_result}


def inspect_run(out, input_config, line_id):
    metadata, events, schedule = config_info(out, input_config)
    first_stops, departures, count_all = line_schedule(schedule, line_id)
    print("Reading locally: %s (iteration %s)" % (out, metadata["iteration"]), file=sys.stderr, flush=True)
    counts = count_events(events, line_id, first_stops, departures)
    counts["bus_342"]["timetable_departures_09_15"] = len(departures)
    counts["bus_342"]["timetable_departures_whole_day"] = count_all
    counts["shuttle"]["customer_statistics_whole_iteration"] = customer_stats(out, metadata["iteration"])
    return {"source": metadata, **counts}


def main():
    global MODE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-dir", type=Path, default=BASE / "B0_referenz_20261207_142709_329830",
                        help="Folder of the reference run (B0): <folder>/output and <folder>/config_B0.xml.")
    parser.add_argument("--shuttle-run-dir", type=Path,
                        help="S_integration_<timestamp> folder of the shuttle run.")
    parser.add_argument("--variant", default="S1_8plaetze")
    parser.add_argument("--reference-output", type=Path, help="Optional: MATSim output folder of the reference directly.")
    parser.add_argument("--shuttle-output", type=Path, help="Optional: MATSim output folder of the shuttle run directly.")
    parser.add_argument("--line-id", default="92-342-j26-1")
    parser.add_argument("--shuttle-mode", default=MODE,
                        help="DRT mode of the shuttle (default shuttle_lelocle; old runs: le_locle_shuttle).")
    args = parser.parse_args()
    MODE = args.shuttle_mode
    if args.reference_output:
        b0_out, b0_config = args.reference_output.expanduser().resolve(), None
    else:
        b0 = args.reference_dir.expanduser().resolve()
        b0_out, b0_config = b0 / "output", b0 / "config_B0.xml"
    if args.shuttle_output:
        s_out, s_config = args.shuttle_output.expanduser().resolve(), None
    elif args.shuttle_run_dir:
        shuttle = args.shuttle_run_dir.expanduser().resolve() / args.variant
        s_out, s_config = shuttle / "output_check", shuttle / "config_check.xml"
    else:
        raise ValueError("Give --shuttle-run-dir or --shuttle-output.")
    report = {
        "time_window": "09:00:00 <= event time < 15:00:00",
        "line": args.line_id,
        "shuttle_mode": MODE,
        "reference": inspect_run(b0_out, b0_config, args.line_id),
        "shuttle_scenario": inspect_run(s_out, s_config, args.line_id),
        "definitions": {
            "timetable_departures": "Runs by departureTime in the schedule; not a passenger count.",
            "run_starts": "Actual first stop departure of a bus run in the time window.",
            "stop_arrivals": "Every bus stop call counts separately; one run can serve many stops.",
            "passenger_boardings": "Boardings in the time window, drivers excluded; not unique persons.",
            "shuttle_stop_measure": "STOP tasks started, if logged; no fixed line runs.",
            "shuttle_drive_tasks": "DRIVE tasks including empty drives; no counterpart to a whole bus run.",
            "shuttle_attribution": "Whole shuttle service in the replacement area including rail feeders; not shown "
                                   "to be all former line-342 passengers.",
        },
        "caveats": [
            "All passenger counts stay in the simulated population; no scaling.",
            "Schedule, number of vehicles and seats are to be scaled separately for a sampled population.",
            "The last iteration of both runs is under 'source'. The reference and the shuttle run are comparable "
            "only if their last iteration is the same (60).",
            "Bus runs started before 09:00 can still have stops and boardings after 09:00.",
            "Customer statistics for the whole iteration must not be equated with boardings strictly before 15:00.",
            "Aggregated results only; no person, request or vehicle ids are output.",
        ],
    }
    before = report["reference"]["bus_342"]["timetable_departures_09_15"]
    after = report["shuttle_scenario"]["bus_342"]["timetable_departures_09_15"]
    report["schedule_check"] = {
        "removed_timetable_departures_09_15": before - after,
        "equals_the_confirmed_72": before - after == 72,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration, ET.ParseError, EOFError) as error:
        if isinstance(error, KeyError):
            reason = "Expected event or configuration field missing: " + str(error)
        elif isinstance(error, StopIteration):
            reason = "An XML file is empty."
        else:
            reason = str(error)
        print("Count stopped: " + reason + " No complete comparison table produced.", file=sys.stderr)
        sys.exit(1)
