#!/usr/bin/env python3
"""Le Locle: baut das Paket fuer die Laeufe in voller Groesse auf Piora.

Liest nur oeffentliche Szenariodateien (Fahrplan, Netz) und die Shuttle-Halte, keine
Personen-, Plan- oder Ereignisdateien. Startet keine Simulation und uebertraegt nichts.

Das Paket enthaelt:
  inputs/LeLocleShuttle.java            Java-Erweiterung aus le_locle_drt_integration.py
  inputs/fahrplan_ohne_342_09_15.xml.gz Fahrplan ohne die 72 Kurse der Linie 342 (09-15 Uhr)
  inputs/drt_halte.xml                  Shuttle-Halte (Kopie der Datei aus den 10%-Laeufen)
  inputs/fleet_<N>.xml                  Flotten mit N Fahrzeugen, 8 Plaetze, Dienst 09:00-15:15
  inputs/bahnhof_ids.txt                Bahn-Haltepunkte am Bahnhof Le Locle
  jobs/                                 Job-Dateien aus jobs/piora_le_locle
  MANIFEST.json                         Pruefsummen und Kennzahlen

Die Regeln sind dieselben wie in le_locle_szenario_fahrplan.py und
le_locle_fahrzeuge_und_halte.py: Linie 92-342-j26-1, geplante Abfahrt 09:00 <= t < 15:00,
genau 72 Abfahrten; alle anderen Abfahrten bleiben unveraendert.
"""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

import le_locle_drt_integration as integration

LINE = "92-342-j26-1"
EXPECTED_DEPARTURES = 72
EXPECTED_STOPS = 33
SERVICE = ("32400.0", "54900.0")
RAIL_IDS = ("8504316:0:1.link:pt_8504316:0:1", "8504316:0:2.link:pt_8504316:0:2",
            "8504316:0:3.link:pt_8504316:0:3",
            "StopPoint:OCETrain:::TER-85043166.link:pt_StopPoint:OCETrain:::TER-85043166")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def seconds(value):
    parts = [float(p) for p in value.split(":")]
    if len(parts) != 3 or not all(math.isfinite(p) for p in parts):
        raise ValueError("Unbekanntes Zeitformat im Fahrplan: " + value)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def departure_records(schedule):
    records = {}
    for line in schedule.findall("transitLine"):
        for route in line.findall("transitRoute"):
            for dep in route.findall("./departures/departure"):
                key = (line.get("id"), route.get("id"), dep.get("id"))
                if key in records:
                    raise ValueError("Doppelter Abfahrtenschluessel im Fahrplan.")
                records[key] = ET.tostring(dep, encoding="unicode")
    return records


def build_schedule(source, target):
    """Removes the 72 departures; returns counts, the stops they served and the rail stops."""
    with gzip.open(source, "rt", encoding="utf-8-sig") as f:
        content = f.read()
    doctype = re.search(r"<!DOCTYPE[^>]*>", content)
    schedule = ET.fromstring(content)
    if schedule.tag != "transitSchedule" or doctype is None:
        raise ValueError("Erwarteter MATSim-Fahrplan oder XML-Dokumenttyp fehlt.")
    before = departure_records(schedule)
    removed, served, rail_stops, empty_routes, stop_visits = set(), set(), set(), 0, 0
    for line in schedule.findall("transitLine"):
        for route in list(line.findall("transitRoute")):
            profile = [s.get("refId") for s in route.findall("./routeProfile/stop")]
            if route.findtext("transportMode") in ("rail", "train"):
                rail_stops.update(profile)
            if line.get("id") != LINE:
                continue
            departures = route.find("departures")
            here = 0
            for dep in list(departures.findall("departure")):
                if 9 * 3600 <= seconds(dep.get("departureTime")) < 15 * 3600:
                    departures.remove(dep)
                    removed.add((line.get("id"), route.get("id"), dep.get("id")))
                    here += 1
            if here:
                served.update(profile)
                stop_visits += here * len(profile)
                if not departures.findall("departure"):
                    line.remove(route)
                    empty_routes += 1
    after = departure_records(schedule)
    if len(removed) != EXPECTED_DEPARTURES:
        raise ValueError(f"Erwartet: {EXPECTED_DEPARTURES} Abfahrten; gefunden: {len(removed)}.")
    if set(before) - set(after) != removed or any(after[k] != before[k] for k in after):
        raise ValueError("Unerwartete Aenderung einer nicht ausgewaehlten Abfahrt.")
    facilities = {s.get("id") for s in schedule.findall("./transitStops/stopFacility")}
    with gzip.open(target, "xt", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n' + doctype.group(0) + "\n")
        f.write(ET.tostring(schedule, encoding="unicode"))
    return {"abfahrten_vorher": len(before), "abfahrten_nachher": len(after),
            "entfernte_abfahrten": len(removed), "leere_routen_entfernt": empty_routes,
            "halte_der_entfernten_kurse": len(served), "haltebedienungen_entfernt": stop_visits}, \
        served, rail_stops, facilities


def car_links(network):
    links = set()
    with gzip.open(network, "rb") as f:
        for _, element in ET.iterparse(f, events=("end",)):
            if element.tag == "link":
                if "car" in (element.get("modes") or "").split(","):
                    links.add(element.get("id"))
                element.clear()
    if not links:
        raise ValueError("Keine car-Links im Netz gefunden.")
    return links


def check_stops(path, served, facilities, links):
    # MATSim picks its reader from the document type; without it the run stops when it reads the stops.
    if "<!DOCTYPE transitSchedule" not in path.read_text(encoding="utf-8-sig")[:500]:
        raise ValueError("Halte-Datei ohne Dokumenttyp transitSchedule: " + path.name)
    root = ET.parse(path).getroot()
    stops = root.findall("./transitStops/stopFacility")
    ids = [s.get("id") for s in stops]
    if len(ids) != EXPECTED_STOPS or len(set(ids)) != len(ids):
        raise ValueError(f"Erwartet: {EXPECTED_STOPS} Shuttle-Halte; gefunden: {len(ids)}.")
    if set(ids) != served:
        raise ValueError("Die Shuttle-Halte sind nicht genau die Halte der 72 entfernten Kurse.")
    for stop in stops:
        if stop.get("id") not in facilities:
            raise ValueError("Shuttle-Halt fehlt im Fahrplan (Tarifberechnung): " + stop.get("id"))
        if stop.get("linkRefId") not in links:
            raise ValueError("Shuttle-Halt ohne befahrbaren car-Link: " + stop.get("id"))
        if not all(math.isfinite(float(stop.get(k))) for k in ("x", "y")):
            raise ValueError("Shuttle-Halt ohne gueltige Koordinate: " + stop.get("id"))
    return ids


def write_fleet(path, vehicles, seats, depot_link):
    root = ET.Element("vehicles")
    for i in range(vehicles):
        ET.SubElement(root, "vehicle", id=f"le_locle_shuttle_{i}", start_link=depot_link,
                      t_0=SERVICE[0], t_1=SERVICE[1], capacity=str(seats))
    ET.indent(root, space="  ")
    with path.open("x", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE vehicles SYSTEM "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd">\n'
                + ET.tostring(root, encoding="unicode"))


def build(args):
    scenario = args.scenario_dir.expanduser().resolve(strict=True)
    schedule_source = (scenario / "neuchatel_transit_schedule.xml.gz").resolve(strict=True)
    network = (scenario / "neuchatel_network.xml.gz").resolve(strict=True)
    stops_source = args.stops_file.expanduser().resolve(strict=True)
    jobs_source = args.jobs_dir.expanduser().resolve(strict=True)
    fleets = sorted({int(n) for n in args.fleets.split(",")})
    if not fleets or min(fleets) < 1 or args.seats < 1:
        raise ValueError("Flotten und Plaetze muessen positiv sein.")
    output = args.output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=False)
    inputs = output / "inputs"
    inputs.mkdir()

    java = inputs / "LeLocleShuttle.java"
    java.write_text(integration.JAVA_SOURCE, encoding="utf-8", newline="\n")

    schedule = inputs / "fahrplan_ohne_342_09_15.xml.gz"
    counts, served, rail_stops, facilities = build_schedule(schedule_source, schedule)
    missing = [i for i in RAIL_IDS if i not in facilities or i not in rail_stops]
    if missing:
        raise ValueError("Bahn-Haltepunkt fehlt im Fahrplan oder wird nicht von der Bahn bedient: " + ", ".join(missing))
    (inputs / "bahnhof_ids.txt").write_text(",".join(sorted(RAIL_IDS)) + "\n", encoding="utf-8", newline="\n")

    links = car_links(network)
    if args.depot_link not in links:
        raise ValueError("Startlink der Fahrzeuge ist kein car-Link: " + args.depot_link)
    stop_ids = check_stops(stops_source, served, facilities, links)
    shutil.copyfile(stops_source, inputs / "drt_halte.xml")
    for n in fleets:
        write_fleet(inputs / f"fleet_{n}.xml", n, args.seats, args.depot_link)

    jobs = output / "jobs"
    jobs.mkdir()
    for path in sorted(jobs_source.iterdir()):
        if path.is_file() and path.suffix in (".sh", ".sbatch"):
            # Windows checkouts may carry CRLF; bash on the cluster needs LF.
            (jobs / path.name).write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))

    files = sorted(p for p in output.rglob("*") if p.is_file())
    manifest = {
        "typ": "Le Locle, Laeufe in voller Groesse (geklonte Bevoelkerung) auf Piora: Eingaben und Jobs",
        "linie": LINE, "zeitfenster": "09:00:00 <= geplante Abfahrt < 15:00:00",
        "fahrplan_quelle": {"datei": schedule_source.name, "sha256": digest(schedule_source)},
        "netz_quelle": {"datei": network.name, "sha256": digest(network)},
        "halte_quelle": {"datei": stops_source.name, "sha256": digest(stops_source), "halte": len(stop_ids)},
        "fahrplan": counts, "flotten": fleets, "plaetze_je_fahrzeug": args.seats,
        "dienstzeit_s": [float(SERVICE[0]), float(SERVICE[1])], "startlink": args.depot_link,
        "bahn_haltepunkte": sorted(RAIL_IDS),
        "java_quelle_sha256": digest(java),
        "dateien_sha256": {str(p.relative_to(output)).replace("\\", "/"): digest(p) for p in files},
    }
    with (output / "MANIFEST.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Fahrplan: {counts['entfernte_abfahrten']} Abfahrten entfernt "
          f"({counts['abfahrten_vorher']} -> {counts['abfahrten_nachher']}), "
          f"{counts['haltebedienungen_entfernt']} Haltebedienungen, {counts['halte_der_entfernten_kurse']} Halte.")
    print(f"Halte: {len(stop_ids)} auf car-Links. Flotten: {', '.join(map(str, fleets))} x {args.seats} Plaetze.")
    print("PAKET ERSTELLT:", output)
    return output


def main():
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scenario-dir", type=Path, default=root / "scenario_inputs",
                   help="Ordner mit neuchatel_transit_schedule.xml.gz und neuchatel_network.xml.gz.")
    p.add_argument("--stops-file", type=Path, required=True,
                   help="drt_halte_2561823.xml aus dem S_eingaben-Ordner der 10%%-Laeufe.")
    p.add_argument("--jobs-dir", type=Path, default=here.parent / "jobs" / "piora_le_locle")
    p.add_argument("--fleets", default="4,6,8,10", help="Fahrzeugzahlen, mit Komma getrennt.")
    p.add_argument("--seats", type=int, default=8)
    p.add_argument("--depot-link", default="1781816", help="Startlink der Fahrzeuge am Bahnhof, wie in den 10%%-Laeufen.")
    p.add_argument("--output-dir", type=Path, required=True, help="Neuer Ordner fuer das Paket.")
    try:
        build(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as error:
        print("Paketbau angehalten:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
