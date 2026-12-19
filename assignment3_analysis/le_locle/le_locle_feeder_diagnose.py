#!/usr/bin/env python3
"""Liest bestehende MATSim-Ereignisse lokal und gibt ausschliesslich Aggregate aus.

Keine Simulation, keine Aenderung der Szenariodaten, keine Datenuebertragung.
Personen- und Fahrzeugkennungen werden nur intern zum Zaehlen verwendet.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

DRT = "le_locle_shuttle"
FEEDER = "le_locle_shuttle_pt"


def new_trip():
    return {"drt": 0, "pt": 0, "feeder": False, "pattern": [],
            "pt_since": False, "public_since": False, "board_since": False,
            "alight_since": False, "stage_since": False}


def analyze(path):
    totals = Counter()
    repeated = Counter()
    egress = Counter()
    patterns = Counter()
    trips = {}
    transit_vehicles = set()
    transit_drivers = set()
    complete = True
    problem = None
    opener = gzip.open if path.suffix == ".gz" else open
    try:
        with opener(path, "rb") as stream:
            parser = ET.iterparse(stream, events=("start", "end"))
            _, root = next(parser)
            for event, element in parser:
                if event != "end":
                    continue
                if element.tag != "event":
                    element.clear()
                    continue
                a = element.attrib
                kind = a.get("type", "")
                person = a.get("person")
                if kind == "TransitDriverStarts":
                    vehicle = a.get("vehicleId", a.get("vehicle"))
                    if vehicle:
                        transit_vehicles.add(vehicle)
                    driver = a.get("driverId", a.get("driver"))
                    if driver:
                        transit_drivers.add(driver)
                    totals["native_transit_driver_starts"] += 1
                elif kind == "actstart":
                    if not a.get("actType", "").endswith(" interaction"):
                        trip = trips.pop(person, None)
                        if trip and trip["drt"]:
                            totals["completed_activity_trips_with_drt"] += 1
                            if trip["feeder"]:
                                totals["completed_activity_trips_with_feeder_routing_mode"] += 1
                elif kind == "actend":
                    if a.get("actType") == FEEDER + " interaction" and person in trips:
                        trips[person]["stage_since"] = True
                elif kind == "departure":
                    if person:
                        trip = trips.setdefault(person, new_trip())
                        mode = a.get("legMode", "")
                        routing_mode = a.get("computationalRoutingMode", a.get("routingMode"))
                        trip["feeder"] |= routing_mode == FEEDER
                        if "computationalRoutingMode" in a:
                            totals["departures_with_computational_routing_mode"] += 1
                        elif "routingMode" in a:
                            totals["departures_with_legacy_routing_mode"] += 1
                        else:
                            totals["departures_without_routing_mode_attribute"] += 1
                        if mode == DRT:
                            totals["drt_departures"] += 1
                            if trip["feeder"]:
                                totals["drt_departures_in_feeder_routed_trip"] += 1
                            if not trip["drt"] and trip["pt"]:
                                egress["first_drt_after_pt_departure"] += 1
                                if trip["board_since"] and not trip["public_since"]:
                                    egress["first_drt_after_native_pt_boarding_without_eqasim_event"] += 1
                            if trip["drt"]:
                                repeated["second_or_later_drt_in_same_activity_trip"] += 1
                                repeated["pt_departure_between" if trip["pt_since"] else "no_pt_departure_between"] += 1
                                repeated["eqasim_pt_event_between" if trip["public_since"] else "no_eqasim_pt_event_between"] += 1
                                repeated["native_transit_boarding_between" if trip["board_since"] else "no_native_transit_boarding_between"] += 1
                                repeated["native_transit_alighting_between" if trip["alight_since"] else "no_native_transit_alighting_between"] += 1
                                repeated["feeder_stage_between" if trip["stage_since"] else "no_feeder_stage_between"] += 1
                                if trip["pt_since"] and trip["board_since"] and not trip["public_since"]:
                                    repeated["pt_departure_and_native_boarding_but_no_eqasim_pt_event"] += 1
                                label = " > ".join([*trip["pattern"], "DRT"])
                                patterns[label] += 1
                            trip["drt"] += 1
                            trip["pattern"].append("DRT")
                            for key in ("pt_since", "public_since", "board_since", "alight_since", "stage_since"):
                                trip[key] = False
                        elif mode in ("pt", "train"):
                            totals["pt_departures"] += 1
                            trip["pt"] += 1
                            trip["pt_since"] = True
                            trip["pattern"].append("PT")
                        elif mode not in ("walk", "non_network_walk", "transit_walk"):
                            trip["pattern"].append("OTHER")
                elif kind == "pt_transit":
                    totals["eqasim_pt_transit_events"] += 1
                    if person in trips:
                        trips[person]["public_since"] = True
                elif kind in ("PersonEntersVehicle", "PersonLeavesVehicle"):
                    vehicle = a.get("vehicle", a.get("vehicleId"))
                    if vehicle in transit_vehicles and person not in transit_drivers:
                        boarding = kind == "PersonEntersVehicle"
                        totals["native_transit_boardings" if boarding else "native_transit_alightings"] += 1
                        if person in trips:
                            trips[person]["board_since" if boarding else "alight_since"] = True
                totals["events_read"] += 1
                element.clear()
                if totals["events_read"] % 10000 == 0:
                    root.clear()
    except (ET.ParseError, EOFError, gzip.BadGzipFile, StopIteration):
        # The failed run may have left a truncated final event file. Prefix
        # counts remain useful diagnostics, never completed-run statistics.
        complete = False
        problem = "Ereignisdatei unvollstaendig; nur der lesbare Anfang wurde gezaehlt."
    totals["open_activity_trips_with_drt_at_file_end"] = sum(bool(t["drt"]) for t in trips.values())
    keys = ("events_read", "drt_departures", "drt_departures_in_feeder_routed_trip", "pt_departures",
            "departures_with_computational_routing_mode", "departures_with_legacy_routing_mode",
            "departures_without_routing_mode_attribute",
            "eqasim_pt_transit_events", "native_transit_driver_starts", "native_transit_boardings",
            "native_transit_alightings", "completed_activity_trips_with_drt",
            "completed_activity_trips_with_feeder_routing_mode", "open_activity_trips_with_drt_at_file_end")
    result = {"ereignisdatei": str(path), "xml_vollstaendig_gelesen": complete,
              "hinweis": problem, "summen": {k: totals[k] for k in keys},
              "wiederholte_drt_abschnitte": dict(sorted(repeated.items())),
              "bahn_vor_erster_drt_abfahrt": dict(sorted(egress.items())),
              "aggregierte_modusfolgen_bis_zum_wiederholten_drt_abschnitt": dict(patterns.most_common(20)),
              "simulation_gestartet": False, "kennungen_ausgegeben": False}
    result["interpretationshinweis"] = "Gueltiges XML bestaetigt nur Dateilesbarkeit. Ein abgebrochener Lauf kann trotzdem Ereignisse und die ausloesende Abfahrt nicht mehr in diese Datei geschrieben haben."
    if repeated["pt_departure_and_native_boarding_but_no_eqasim_pt_event"] or egress["first_drt_after_native_pt_boarding_without_eqasim_event"]:
        result["diagnosehinweis"] = "OeV-Abfahrt und reales Transit-Boarding zwischen DRT-Abschnitten beobachtet, aber kein eqasim-pt_transit-Ereignis. Das stuetzt eine Inkompatibilitaet der Zubringer-Auswertung mit der SBB-Simulation."
    elif repeated["no_pt_departure_between"]:
        result["diagnosehinweis"] = "Wiederholte DRT-Abfahrt ohne OeV-Abfahrt dazwischen beobachtet. Fahrtenfolge oder Zuordnung der Aktivitaetsgrenzen muss geprueft werden."
    else:
        result["diagnosehinweis"] = "Die entscheidende Abfolge ist in dieser Datei noch nicht eindeutig belegt."
    return result


def find_events(run, variant):
    output = run if run.name == "output_check" else run / variant / "output_check"
    # output_events gehoert zur letzten Iteration eines abgeschlossenen Laufs (2 oder 60).
    candidates = [output / "output_events.xml.gz", output / "output_events.xml"]
    for p in candidates:
        if p.is_file():
            return p, None
    earlier = []
    for folder in (output / "ITERS").glob("it.*"):
        try:
            iteration = int(folder.name.split(".")[1])
        except (ValueError, IndexError):
            continue
        for p in folder.glob("*.events.xml*"):
            earlier.append((iteration, p))
    if earlier:
        iteration, p = max(earlier, key=lambda item: item[0])
        return p, "Kein output_events gefunden (Lauf nicht abgeschlossen?). Verwendet werden die Ereignisse aus Iteration " + str(iteration) + "; ein spaeterer Abbruch ist darin moeglicherweise nicht enthalten."
    raise FileNotFoundError("Keine Ereignisdatei unter " + str(output) + " gefunden.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, help="S_integration_<Zeitstempel>-Ordner oder dessen output_check.")
    parser.add_argument("--variant", default="S1_8plaetze")
    parser.add_argument("--events-file", type=Path, help="Optional: eine konkrete lokale events.xml(.gz)-Datei.")
    args = parser.parse_args()
    try:
        if args.events_file:
            path, warning = args.events_file.expanduser().resolve(strict=True), None
        elif args.run_dir:
            path, warning = find_events(args.run_dir.expanduser().resolve(strict=True), args.variant)
        else:
            raise ValueError("--run-dir oder --events-file angeben.")
        result = analyze(path)
        if warning:
            result["dateiauswahl_hinweis"] = warning
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        print("Lokale Diagnose angehalten:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
