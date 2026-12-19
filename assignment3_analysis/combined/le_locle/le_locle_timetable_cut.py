#!/usr/bin/env python3
"""Prepares a separate copy of the timetable for the shuttle replacement.

English port of Nelli's le_locle_szenario_fahrplan.py (decision 16); same logic. Changes: English names,
comments, messages and output names (folder S_schedule_<timestamp>, files schedule_without_342_09_15.xml.gz,
stops_direction_<candidate>.csv, station_stop_points.csv, check_log.json). The input files of Nelli's earlier
analysis (analyse_341_342.json, 05_fahrtenpruefung.csv, the planning folder) keep their German names and
fields, since they already exist. le_locle_vehicles_and_stops.py reads this script's outputs.

Removes only the confirmed 72 departures of line 342 with a planned first departure 09:00 <= t < 15:00.
Reads no person plans or events. Creates no runnable DRT configuration and starts no simulation.
All new files are written to a new folder outside the B0 results.
"""

import argparse
from datetime import datetime
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

LINE = "92-342-j26-1"
EXPECTED = 72
CANDIDATES = ("2561823", "74744")
PRIME = "8593736:0:10000.link:pt_8593736:0:10000"
DEMAND = "nachfrage/20261207_005511_698693"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def number(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("Non-finite time.")
    return n


def seconds(value):
    parts = value.split(":")
    if len(parts) == 3:
        return number(parts[0]) * 3600 + number(parts[1]) * 60 + number(parts[2])
    if len(parts) == 1:
        return number(value)
    raise ValueError("Unknown time format in the timetable.")


def key(row):
    return row["linie"], row["route"], row["departure_id"]


def config_path(root, config, module, param):
    p = root.find(f"./module[@name='{module}']/param[@name='{param}']")
    if p is None or p.get("value", "") in ("", "null"):
        raise ValueError(f"Configuration path missing: {module}.{param}")
    path = Path(p.get("value"))
    return (path if path.is_absolute() else config.parent / path).resolve(strict=True)


def departure_records(root):
    records = {}
    for line in root.findall("transitLine"):
        for route in line.findall("transitRoute"):
            for dep in route.findall("./departures/departure"):
                k = (line.get("id"), route.get("id"), dep.get("id"))
                if k in records:
                    raise ValueError("Duplicate departure key in the timetable.")
                records[k] = (dep.get("departureTime"), dep.get("vehicleRefId"),
                              ET.tostring(dep, encoding="unicode"))
    return records


def prepare(args):
    b0 = args.b0_dir.expanduser().resolve(strict=True)
    basis = args.analysis_basis.expanduser().resolve(strict=True)
    config = b0 / "config_B0.xml"
    root_config = ET.parse(config).getroot()
    source = config_path(root_config, config, "transit", "transitScheduleFile")
    network = config_path(root_config, config, "network", "inputNetworkFile")
    sample = root_config.find("./module[@name='eqasim']/param[@name='sampleSize']")
    if sample is None or not math.isclose(number(sample.get("value")), .1, abs_tol=1e-12):
        raise ValueError("This preparation expects the confirmed 10% model scale.")

    plan_file = basis / "analyse_341_342.json"
    plan = read_json(plan_file)
    signature = digest(plan_file)
    demand = basis / DEMAND
    if read_json(demand / "qualitaet.json").get("szenario_sha256") != signature:
        raise ValueError("Analysis draft and existing run check do not match.")
    all_trips = read_csv(demand / "05_fahrtenpruefung.csv")
    if len({key(t) for t in all_trips}) != len(all_trips):
        raise ValueError("Duplicate keys in the run check.")
    selected = {key(t): t for t in all_trips
                if t["linie"] == LINE and 9 * 3600 <= number(t["geplant_s"]) < 15 * 3600}
    if len(selected) != EXPECTED or any(t["status"] != "auswertbar" for t in selected.values()):
        raise ValueError(f"Expected: {EXPECTED} evaluable departures; found: {len(selected)}.")
    declared = {(u["linie"], u["route"], d) for u in plan["einheiten"] for d in u["departure_ids"]}
    if not set(selected).issubset(declared):
        raise ValueError("Selected departures are missing in the earlier analysis draft.")
    stop_ids = {s["id"] for u in plan["einheiten"]
                if any((u["linie"], u["route"], d) in selected for d in u["departure_ids"])
                for s in u["haltestellen"]}

    if args.planning_dir:
        planning = args.planning_dir.expanduser().resolve(strict=True)
    else:
        folders = sorted(p.parent for p in (basis / "planung_342_09_15").glob("*/08_pruefprotokoll.json"))
        if not folders:
            raise ValueError("Existing planning folder 342 09-15 missing.")
        planning = folders[-1]
    qa = read_json(planning / "08_pruefprotokoll.json")
    if qa.get("original_entwurf_sha256") != signature or qa.get("netz_sha256") != digest(network):
        raise ValueError("Planning folder does not match the analysis draft or the B0 input network.")
    maps = {}
    for c in CANDIDATES:
        p = planning / ("richtung_" + c) / "01_haltezuordnung.csv"
        rows = read_csv(p)
        if len({r["id"] for r in rows}) != len(rows) or {r["id"] for r in rows} != stop_ids:
            raise ValueError("Stop assignment and selected service area do not match.")
        by_id = {r["id"]: r for r in rows}
        if PRIME not in by_id or by_id[PRIME].get("link_id") != c:
            raise ValueError("Primeveres assignment does not match the direction variant.")
        maps[c] = p, rows
    first = {r["id"]: r for r in maps[CANDIDATES[0]][1] if r["id"] != PRIME}
    second = {r["id"]: r for r in maps[CANDIDATES[1]][1] if r["id"] != PRIME}
    if first != second:
        raise ValueError("Further stop assignments differ between the direction variants.")

    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rt", encoding="utf-8-sig") as f:
        content = f.read()
    doctype = re.search(r"<!DOCTYPE[^>]*>", content)
    schedule = ET.fromstring(content)
    if schedule.tag != "transitSchedule" or doctype is None:
        raise ValueError("Expected MATSim timetable or XML document type missing.")
    before = departure_records(schedule)
    if not set(selected).issubset(before):
        raise ValueError("At least one selected departure is missing in the B0 timetable.")
    for k, t in selected.items():
        if not math.isclose(seconds(before[k][0]), number(t["geplant_s"]), abs_tol=.001):
            raise ValueError("Planned departure time differs from the existing selection.")
    modes_by_stop = {}
    empty_removed = 0
    for line in schedule.findall("transitLine"):
        for route in list(line.findall("transitRoute")):
            mode = route.findtext("transportMode", "unknown")
            for s in route.findall("./routeProfile/stop"):
                modes_by_stop.setdefault(s.get("refId"), set()).add(mode)
            deps = route.find("departures")
            removed_here = 0
            if deps is not None:
                for dep in list(deps.findall("departure")):
                    if (line.get("id"), route.get("id"), dep.get("id")) in selected:
                        deps.remove(dep)
                        removed_here += 1
                if removed_here and not deps.findall("departure"):
                    line.remove(route)
                    empty_removed += 1
    after = departure_records(schedule)
    if set(before) - set(after) != set(selected) or any(after[k] != before[k] for k in after):
        raise ValueError("Unexpected change to a departure that was not selected.")
    stations = []
    for stop in schedule.findall("./transitStops/stopFacility"):
        name = stop.get("name", "")
        if "le locle" not in name.casefold():
            continue
        modes = modes_by_stop.get(stop.get("id"), set())
        if "gare/centre ville" in name.casefold() or modes & {"rail", "train"}:
            stations.append({"id": stop.get("id"), "name": name,
                             "link_id": stop.get("linkRefId", ""), "modes": " | ".join(sorted(modes)),
                             "in_service_area": stop.get("id") in stop_ids})

    out_root = args.output_root.expanduser().resolve()
    if any(out_root.is_relative_to(p) for p in (b0, basis, planning)):
        raise ValueError("New outputs must lie outside B0 and the earlier analyses.")
    output = out_root / ("S_schedule_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    output.mkdir(parents=True, exist_ok=False)
    target = output / "schedule_without_342_09_15.xml.gz"
    with gzip.open(target, "xt", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n' + doctype.group(0) + "\n")
        f.write(ET.tostring(schedule, encoding="unicode"))
    for c, (p, _) in maps.items():
        shutil.copyfile(p, output / ("stops_direction_" + c + ".csv"))
    with (output / "station_stop_points.csv").open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "link_id", "modes", "in_service_area"], delimiter=";")
        w.writeheader()
        w.writerows(stations)
    audit = {"type": "Timetable preparation, not yet a runnable DRT scenario", "b0_folder": str(b0),
             "selection": "Line 342, planned first departure 09:00 <= t < 15:00", "sampleSize": .1,
             "removed_departures": len(selected), "departures_before": len(before),
             "departures_after": len(after), "empty_routes_removed": empty_removed,
             "other_departures_unchanged": True, "service_stop_ids": len(stop_ids),
             "station_stop_points": stations, "primeveres_variants": list(CANDIDATES),
             "sources": {"b0_config": {"path": str(config), "sha256": digest(config)},
                         "timetable": {"path": str(source), "sha256": digest(source)},
                         "analysis": {"path": str(plan_file), "sha256": signature},
                         "run_check": {"path": str(demand / "05_fahrtenpruefung.csv"),
                                       "sha256": digest(demand / "05_fahrtenpruefung.csv")}},
             "new_timetable_sha256": digest(target), "simulation_started": False,
             "notes": ["Stop assignments and station footpaths remain to be checked.",
                       "Fleet, capacity and the treatment of the 10% sample are not set here.",
                       "The earlier 25 partial rides are not newly evaluated B0 demand.",
                       "No person ids or individual trip data are exported."]}
    with (output / "check_log.json").open("x", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Removed departures: {len(selected)} (expected: {EXPECTED})")
    print(f"All other {len(after)} departures unchanged.")
    print(f"Service stop ids: {len(stop_ids)}; both Primeveres assignments taken over.")
    print("Station stop points for the next check:")
    for s in stations:
        print(f"  {s['name']} | {s['id']} | link {s['link_id']} | {s['modes']}")
    print("PREPARATION SUCCESSFUL:", output)
    print("Timetable copy created; DRT configuration follows. No simulation started.")
    return output


def main():
    home = Path.home()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--b0-dir", type=Path, default=home / "Desktop/ETH/Agentbased/le_locle_shuttle/B0_referenz_20261207_142709_329830")
    p.add_argument("--analysis-basis", type=Path, default=home / "Downloads/abmt_le_locle/ergebnisse/20261207_005457_344806")
    p.add_argument("--planning-dir", type=Path)
    p.add_argument("--output-root", type=Path, default=home / "Desktop/ETH/Agentbased/le_locle_shuttle")
    try:
        prepare(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, csv.Error) as e:
        print("Preparation stopped:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
