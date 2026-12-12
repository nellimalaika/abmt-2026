#!/usr/bin/env python3
"""Bereitet eine separate Fahrplankopie fuer den Shuttle-Ersatz vor.

Entfernt ausschliesslich die bestaetigten 72 Abfahrten der Linie 342 mit
geplanter erster Abfahrt 09:00 <= t < 15:00. Liest keine Personenplaene oder
Ereignisse. Erstellt keine laufbare DRT-Konfiguration und startet keine Simulation.
Alle neuen Dateien liegen in einem neuen Ordner ausserhalb der B0-Ergebnisse.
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
        raise ValueError("Nichtendlicher Zeitpunkt.")
    return n


def seconds(value):
    parts = value.split(":")
    if len(parts) == 3:
        return number(parts[0]) * 3600 + number(parts[1]) * 60 + number(parts[2])
    if len(parts) == 1:
        return number(value)
    raise ValueError("Unbekanntes Zeitformat im Fahrplan.")


def key(row):
    return row["linie"], row["route"], row["departure_id"]


def config_path(root, config, module, param):
    p = root.find(f"./module[@name='{module}']/param[@name='{param}']")
    if p is None or p.get("value", "") in ("", "null"):
        raise ValueError(f"Konfigurationspfad fehlt: {module}.{param}")
    path = Path(p.get("value"))
    return (path if path.is_absolute() else config.parent / path).resolve(strict=True)


def departure_records(root):
    records = {}
    for line in root.findall("transitLine"):
        for route in line.findall("transitRoute"):
            for dep in route.findall("./departures/departure"):
                k = (line.get("id"), route.get("id"), dep.get("id"))
                if k in records:
                    raise ValueError("Doppelter Abfahrtenschluessel im Fahrplan.")
                records[k] = (dep.get("departureTime"), dep.get("vehicleRefId"),
                              ET.tostring(dep, encoding="unicode"))
    return records


def prepare(args):
    b0 = args.b0_dir.expanduser().resolve(strict=True)
    basis = args.analyse_basis.expanduser().resolve(strict=True)
    config = b0 / "config_B0.xml"
    root_config = ET.parse(config).getroot()
    source = config_path(root_config, config, "transit", "transitScheduleFile")
    network = config_path(root_config, config, "network", "inputNetworkFile")
    sample = root_config.find("./module[@name='eqasim']/param[@name='sampleSize']")
    if sample is None or not math.isclose(number(sample.get("value")), .1, abs_tol=1e-12):
        raise ValueError("Diese Vorbereitung erwartet die bestaetigte 10%-Modellskala.")

    plan_file = basis / "analyse_341_342.json"
    plan = read_json(plan_file)
    signature = digest(plan_file)
    demand = basis / DEMAND
    if read_json(demand / "qualitaet.json").get("szenario_sha256") != signature:
        raise ValueError("Analyseentwurf und vorhandene Fahrtenpruefung passen nicht zusammen.")
    all_trips = read_csv(demand / "05_fahrtenpruefung.csv")
    if len({key(t) for t in all_trips}) != len(all_trips):
        raise ValueError("Doppelte Schluessel in der Fahrtenpruefung.")
    selected = {key(t): t for t in all_trips
                if t["linie"] == LINE and 9 * 3600 <= number(t["geplant_s"]) < 15 * 3600}
    if len(selected) != EXPECTED or any(t["status"] != "auswertbar" for t in selected.values()):
        raise ValueError(f"Erwartet: {EXPECTED} auswertbare Abfahrten; gefunden: {len(selected)}.")
    declared = {(u["linie"], u["route"], d) for u in plan["einheiten"] for d in u["departure_ids"]}
    if not set(selected).issubset(declared):
        raise ValueError("Ausgewaehlte Abfahrten fehlen im bisherigen Analyseentwurf.")
    stop_ids = {s["id"] for u in plan["einheiten"]
                if any((u["linie"], u["route"], d) in selected for d in u["departure_ids"])
                for s in u["haltestellen"]}

    if args.planung_dir:
        planning = args.planung_dir.expanduser().resolve(strict=True)
    else:
        folders = sorted(p.parent for p in (basis / "planung_342_09_15").glob("*/08_pruefprotokoll.json"))
        if not folders:
            raise ValueError("Vorhandener Planungsordner 342 09-15 fehlt.")
        planning = folders[-1]
    qa = read_json(planning / "08_pruefprotokoll.json")
    if qa.get("original_entwurf_sha256") != signature or qa.get("netz_sha256") != digest(network):
        raise ValueError("Planungsordner passt nicht zum Analyseentwurf oder zum B0-Eingabenetz.")
    maps = {}
    for c in CANDIDATES:
        p = planning / ("richtung_" + c) / "01_haltezuordnung.csv"
        rows = read_csv(p)
        if len({r["id"] for r in rows}) != len(rows) or {r["id"] for r in rows} != stop_ids:
            raise ValueError("Haltezuordnung und ausgewaehltes Bediengebiet stimmen nicht ueberein.")
        by_id = {r["id"]: r for r in rows}
        if PRIME not in by_id or by_id[PRIME].get("link_id") != c:
            raise ValueError("Primeveres-Zuordnung passt nicht zur Richtungsvariante.")
        maps[c] = p, rows
    first = {r["id"]: r for r in maps[CANDIDATES[0]][1] if r["id"] != PRIME}
    second = {r["id"]: r for r in maps[CANDIDATES[1]][1] if r["id"] != PRIME}
    if first != second:
        raise ValueError("Weitere Haltezuordnungen unterscheiden sich zwischen den Richtungsvarianten.")

    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rt", encoding="utf-8-sig") as f:
        content = f.read()
    doctype = re.search(r"<!DOCTYPE[^>]*>", content)
    schedule = ET.fromstring(content)
    if schedule.tag != "transitSchedule" or doctype is None:
        raise ValueError("Erwarteter MATSim-Fahrplan oder XML-Dokumenttyp fehlt.")
    before = departure_records(schedule)
    if not set(selected).issubset(before):
        raise ValueError("Mindestens eine ausgewaehlte Abfahrt fehlt im B0-Fahrplan.")
    for k, t in selected.items():
        if not math.isclose(seconds(before[k][0]), number(t["geplant_s"]), abs_tol=.001):
            raise ValueError("Geplante Abfahrtszeit unterscheidet sich von der vorhandenen Auswahl.")
    modes_by_stop = {}
    empty_removed = 0
    for line in schedule.findall("transitLine"):
        for route in list(line.findall("transitRoute")):
            mode = route.findtext("transportMode", "unbekannt")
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
        raise ValueError("Unerwartete Aenderung einer nicht ausgewaehlten Abfahrt.")
    stations = []
    for stop in schedule.findall("./transitStops/stopFacility"):
        name = stop.get("name", "")
        if "le locle" not in name.casefold():
            continue
        modes = modes_by_stop.get(stop.get("id"), set())
        if "gare/centre ville" in name.casefold() or modes & {"rail", "train"}:
            stations.append({"id": stop.get("id"), "name": name,
                             "link_id": stop.get("linkRefId", ""), "modi": " | ".join(sorted(modes)),
                             "im_bediengebiet": stop.get("id") in stop_ids})

    out_root = args.output_root.expanduser().resolve()
    if any(out_root.is_relative_to(p) for p in (b0, basis, planning)):
        raise ValueError("Neue Ausgaben muessen ausserhalb von B0 und bisherigen Analysen liegen.")
    output = out_root / ("S_fahrplan_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    output.mkdir(parents=True, exist_ok=False)
    target = output / "fahrplan_ohne_342_09_15.xml.gz"
    with gzip.open(target, "xt", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n' + doctype.group(0) + "\n")
        f.write(ET.tostring(schedule, encoding="unicode"))
    for c, (p, _) in maps.items():
        shutil.copyfile(p, output / ("halte_richtung_" + c + ".csv"))
    with (output / "bahnhof_haltepunkte.csv").open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "link_id", "modi", "im_bediengebiet"], delimiter=";")
        w.writeheader()
        w.writerows(stations)
    audit = {"typ": "Fahrplanvorbereitung, noch kein lauffaehiges DRT-Szenario", "b0_ordner": str(b0),
             "auswahl": "Linie 342, geplante erste Abfahrt 09:00 <= t < 15:00", "sampleSize": .1,
             "entfernte_abfahrten": len(selected), "abfahrten_vorher": len(before),
             "abfahrten_nachher": len(after), "leere_routen_entfernt": empty_removed,
             "andere_abfahrten_unveraendert": True, "bedienhaltestellen_ids": len(stop_ids),
             "bahnhof_haltepunkte": stations, "primeveres_varianten": list(CANDIDATES),
             "quellen": {"b0_config": {"pfad": str(config), "sha256": digest(config)},
                         "fahrplan": {"pfad": str(source), "sha256": digest(source)},
                         "analyse": {"pfad": str(plan_file), "sha256": signature},
                         "fahrtenpruefung": {"pfad": str(demand / "05_fahrtenpruefung.csv"),
                                               "sha256": digest(demand / "05_fahrtenpruefung.csv")}},
             "neuer_fahrplan_sha256": digest(target), "simulation_gestartet": False,
             "hinweise": ["Haltezuordnungen und Bahnhofsfusswege bleiben zu pruefen.",
                           "Flotte, Kapazitaet und Behandlung der 10%-Stichprobe werden hier nicht festgelegt.",
                           "Die frueheren 25 Teilfahrten sind keine neu ausgewertete B0-Nachfrage.",
                           "Es werden keine Personenkennungen oder individuellen Fahrtdaten exportiert."]}
    with (output / "pruefprotokoll.json").open("x", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Entfernte Abfahrten: {len(selected)} (erwartet: {EXPECTED})")
    print(f"Alle anderen {len(after)} Abfahrten unveraendert.")
    print(f"Bedienhaltestellen-IDs: {len(stop_ids)}; beide Primeveres-Zuordnungen uebernommen.")
    print("Bahnhof-Haltepunkte fuer die naechste Pruefung:")
    for s in stations:
        print(f"  {s['name']} | {s['id']} | Link {s['link_id']} | {s['modi']}")
    print("VORBEREITUNG ERFOLGREICH:", output)
    print("Fahrplankopie erstellt; DRT-Konfiguration folgt. Keine Simulation gestartet.")
    return output


def main():
    home = Path.home()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--b0-dir", type=Path, default=home / "Desktop/ETH/Agentbased/le_locle_shuttle/B0_referenz_20261207_142709_329830")
    p.add_argument("--analyse-basis", type=Path, default=home / "Downloads/abmt_le_locle/ergebnisse/20261207_005457_344806")
    p.add_argument("--planung-dir", type=Path)
    p.add_argument("--output-root", type=Path, default=home / "Desktop/ETH/Agentbased/le_locle_shuttle")
    try:
        prepare(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, csv.Error) as e:
        print("Vorbereitung angehalten:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
