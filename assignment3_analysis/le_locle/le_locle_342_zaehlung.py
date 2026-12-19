#!/usr/bin/env python3
"""Read existing MATSim files locally and print aggregate counts only.

No simulation is started; no input file is changed and no network is used.
Window: 09:00 <= event time < 15:00. A bus course, a stop call and a
passenger boarding are deliberately separate units. Shuttle rides are not
assumed to have belonged to bus line 342 before the intervention.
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
MODE = "le_locle_shuttle"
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
        raise ValueError("Eine benoetigte Eingabe ist keine lokale Datei.")
    else:
        result = Path(text).expanduser()
    return result if result.is_absolute() else config.parent / result


def config_info(out, input_config):
    candidates = (out / "output_config.xml", input_config)
    config = next((p for p in candidates if p.is_file()), None)
    if config is None:
        raise ValueError("Konfiguration fehlt im Lauf: " + str(out))
    root = xml_read(config)
    iteration = value(root, "controller", "lastIteration")
    if iteration is None:
        iteration = value(root, "controler", "lastIteration")
    if iteration is None:
        raise ValueError("lastIteration fehlt in " + str(config))
    iteration = int(iteration)
    event_candidates = (
        out / "ITERS" / ("it.%d" % iteration) / ("%d.events.xml.gz" % iteration),
        out / "ITERS" / ("it.%d" % iteration) / ("%d.events.xml" % iteration),
        out / "output_events.xml.gz",
        out / "output_events.xml",
    )
    events = next((p for p in event_candidates if p.is_file()), None)
    if events is None:
        raise ValueError("Ereignisse der letzten Iteration fehlen in " + str(out))
    schedule_candidates = [out / "output_transitSchedule.xml.gz", out / "output_transitSchedule.xml"]
    reference = local_reference(value(root, "transit", "transitScheduleFile"), config)
    if reference is not None:
        schedule_candidates.append(reference)
    schedule = next((p for p in schedule_candidates if p.is_file()), None)
    if schedule is None:
        raise ValueError("Fahrplan fehlt in " + str(out))
    sample_values = sorted({p.get("value") for p in root.iter("param")
                            if p.get("name") == "sampleSize" and p.get("value")})
    metadata = {
        "iteration": iteration,
        "konfiguration": str(config),
        "ereignisdatei": str(events),
        "fahrplan": str(schedule),
        "sampleSize_in_config": [number(v) for v in sample_values],
        "qsim_flowCapacityFactor": number(value(root, "qsim", "flowCapacityFactor")),
        "qsim_storageCapacityFactor": number(value(root, "qsim", "storageCapacityFactor")),
    }
    return metadata, events, schedule


def line_schedule(path, line_id):
    root = xml_read(path)
    lines = [line for line in root.findall("transitLine") if line.get("id") == line_id]
    if len(lines) != 1:
        raise ValueError("Die angegebene Linie ist im Fahrplan nicht eindeutig vorhanden.")
    first_stops, selected_departures = {}, set()
    count_all = 0
    for route in lines[0].findall("transitRoute"):
        first = route.find("./routeProfile/stop")
        if first is None:
            raise ValueError("Eine Route der ausgewaehlten Linie hat keinen ersten Halt.")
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
        raise ValueError("Keine eindeutige DRT-Statistik fuer die gewaehlte Iteration.")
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
                raise ValueError("Ein Ereignis hat keine endliche Zeit.")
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
                            bus["haltestellenankuenfte_09_15"] += 1
                    elif event_type == "VehicleDepartsAtFacility":
                        if inside:
                            bus["haltestellenabfahrten_09_15"] += 1
                        if route not in first_stops:
                            raise ValueError("Eine gefahrene Route fehlt im ausgegebenen Fahrplan.")
                        key = (route, departure)
                        if a["facility"] == first_stops[route] and key not in bus_started:
                            bus_started.add(key)
                            if inside:
                                bus["kursstarts_am_ersten_halt_09_15"] += 1
                    elif a["person"] != driver and a["person"] not in drivers:
                        if inside:
                            bus["fahrgasteinstiege_09_15"] += 1
                        if (route, departure) in selected_departures:
                            selected_bus_boardings += 1

            if a.get("mode") == MODE:
                shuttle_event_types[event_type] += 1
                # DRT meldet eingereichte Anfragen als "DrtRequest submitted".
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
                        raise ValueError("Doppeltes Ein-/Ausstiegsereignis; exakte Zaehlung angehalten.")
                    seen.add(key)
                    if event_type == "passenger picked up":
                        if inside:
                            shuttle["fahrgasteinstiege_09_15"] += 1
                        if BEGIN <= time < DUTY_END:
                            shuttle["fahrgasteinstiege_09_1515"] += 1
                    else:
                        completed.add(a["request"])
                        if inside:
                            shuttle["fahrgastausstiege_09_15"] += 1

            if event_type == "dvrpTaskStarted" and a.get("dvrpMode") == MODE:
                task_type = a["taskType"]
                task_types[task_type] += 1
                if inside:
                    if task_type == "DRIVE":
                        shuttle["begonnene_fahrabschnitte_09_15"] += 1
                    elif task_type == "STOP":
                        shuttle["begonnene_haltebedienungen_09_15"] += 1
            element.clear()
            if total % 10000 == 0:
                root.clear()
            if total % 1000000 == 0:
                print("  %.1f Mio. Ereignisse gelesen ..." % (total / 1e6), file=sys.stderr, flush=True)

    # Reaching this point requires a complete XML document and a valid gzip end.
    bus_result = {key: bus[key] for key in (
        "kursstarts_am_ersten_halt_09_15", "haltestellenankuenfte_09_15",
        "haltestellenabfahrten_09_15", "fahrgasteinstiege_09_15"
    )}
    bus_result["einstiege_in_die_09_15_fahrplankurse_auch_nach_15_uhr"] = selected_bus_boardings
    shuttle_result = {key: shuttle[key] for key in (
        "fahrgasteinstiege_09_15", "fahrgasteinstiege_09_1515", "fahrgastausstiege_09_15"
    )}
    shuttle_result.update({
        "eingereichte_anfragen_09_15": len(requests),
        "ablehnungsereignisse_09_15": len(rejected),
        "abgeschlossene_anfragen_ganze_iteration": len(completed),
        "begonnene_fahrabschnitte_09_15": shuttle["begonnene_fahrabschnitte_09_15"] if task_types else None,
        "begonnene_haltebedienungen_09_15": shuttle["begonnene_haltebedienungen_09_15"] if task_types else None,
        "fahrzeugaufgaben_ganze_iteration": dict(sorted(task_types.items())),
        "passagierereignisse_ganze_iteration": dict(sorted(shuttle_event_types.items())),
    })
    if shuttle_event_types and not (picked_pairs or rejected):
        raise ValueError("Shuttle-Ereignisse vorhanden, aber kein erwartetes Einsteigen/Ablehnen erkannt.")
    return {"xml_vollstaendig_gelesen": True, "ereignisse_gelesen": total,
            "bus_342": bus_result, "shuttle": shuttle_result}


def inspect_run(out, input_config, line_id):
    metadata, events, schedule = config_info(out, input_config)
    first_stops, departures, count_all = line_schedule(schedule, line_id)
    print("Lese lokal: %s (Iteration %s)" % (out, metadata["iteration"]), file=sys.stderr, flush=True)
    counts = count_events(events, line_id, first_stops, departures)
    counts["bus_342"]["fahrplanabfahrten_09_15"] = len(departures)
    counts["bus_342"]["fahrplanabfahrten_ganzer_tag"] = count_all
    counts["shuttle"]["kundenstatistik_ganze_iteration"] = customer_stats(out, metadata["iteration"])
    return {"quelle": metadata, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b0-dir", type=Path, default=BASE / "B0_referenz_20261207_142709_329830")
    parser.add_argument("--shuttle-run-dir", type=Path, required=True,
                        help="S_integration_<Zeitstempel>-Ordner des Shuttle-Laufs.")
    parser.add_argument("--variant", default="S1_8plaetze")
    parser.add_argument("--line-id", default="92-342-j26-1")
    args = parser.parse_args()
    b0 = args.b0_dir.expanduser().resolve()
    shuttle = args.shuttle_run_dir.expanduser().resolve() / args.variant
    report = {
        "zeitfenster": "09:00:00 <= Ereigniszeit < 15:00:00",
        "linie": args.line_id,
        "B0": inspect_run(b0 / "output", b0 / "config_B0.xml", args.line_id),
        "Shuttle_Szenario": inspect_run(shuttle / "output_check", shuttle / "config_check.xml", args.line_id),
        "definitionen": {
            "fahrplanabfahrten": "Kurse nach departureTime im Fahrplan; keine Fahrgastzahl.",
            "kursstarts": "Tatsaechliche erste Haltestellenabfahrt eines Buskurses im Zeitfenster.",
            "haltestellenankuenfte": "Jeder Bus-Halt zaehlt separat; ein Kurs kann viele Halte bedienen.",
            "fahrgasteinstiege": "Einsteigevorgaenge im Zeitfenster, Fahrer ausgeschlossen; keine eindeutigen Personen.",
            "shuttle_haltemass": "Beginnende STOP-Aufgaben, sofern protokolliert; keine festen Linienkurse.",
            "shuttle_fahrabschnitte": "DRIVE-Aufgaben einschliesslich Leerfahrten; kein Gegenstueck zu einem ganzen Buskurs.",
            "shuttle_zuordnung": "Gesamter Shuttle-Dienst im Ersatzgebiet einschliesslich Bahnzubringer; nicht nachgewiesen alles fruehere 342-Fahrgaeste.",
        },
        "einordnung": [
            "Alle Fahrgastzahlen bleiben in der simulierten Stichprobe; keine Hochrechnung.",
            "Die Quelle ist die 10%-Population. Fahrplan, Fahrzeuganzahl und Plaetze sind separat zu skalieren.",
            "Die letzte Iteration beider Laeufe steht unter 'quelle'. Nur bei gleicher letzter Iteration (60) sind B0 und Shuttle-Lauf vergleichbar.",
            "Vor 09 Uhr gestartete Buskurse koennen nach 09 Uhr noch Halte und Einstiege haben.",
            "Kundenstatistik fuer die ganze Iteration darf nicht mit Einstiegen strikt vor 15 Uhr gleichgesetzt werden.",
            "Nur aggregierte Ergebnisse; keine Personen-, Anfrage- oder Fahrzeugkennungen werden ausgegeben.",
        ],
    }
    before = report["B0"]["bus_342"]["fahrplanabfahrten_09_15"]
    after = report["Shuttle_Szenario"]["bus_342"]["fahrplanabfahrten_09_15"]
    report["fahrplanpruefung"] = {
        "entfernte_fahrplanabfahrten_09_15": before - after,
        "entspricht_den_bestaetigten_72": before - after == 72,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration, ET.ParseError, EOFError) as error:
        if isinstance(error, KeyError):
            reason = "Erwartetes Ereignis-/Konfigurationsfeld fehlt: " + str(error)
        elif isinstance(error, StopIteration):
            reason = "Eine XML-Datei ist leer."
        else:
            reason = str(error)
        print("Zaehlung angehalten: " + reason + " Keine vollstaendige Vergleichstabelle erzeugt.", file=sys.stderr)
        sys.exit(1)
