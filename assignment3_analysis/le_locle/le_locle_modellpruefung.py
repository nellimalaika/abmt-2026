#!/usr/bin/env python3
"""Read-only preparation for the Le Locle main comparison.

Reads aggregate CSV results, configuration metadata and local file names only.
Does not open population, household, event or person-trip files, start Java,
modify the simulation, create output files, or use the network.
"""

import argparse
import csv
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


# Muss zu NAMES in le_locle_drt_integration.py passen. Fuer die frueheren Ersttests
# (S_integration_20261208_211720_806013) gelten die alten Namen mit 6 und 18 Plaetzen.
VARIANTS = ("S1_8plaetze", "S2_8plaetze")
MODE = "le_locle_shuttle"
DEFAULT_BASE = Path.home() / "Desktop/ETH/Agentbased"


def number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def config_metadata(path):
    root = ET.parse(path).getroot()
    result = {"datei": str(path), "sampleSize_angaben": sorted({
        p.get("value") for p in root.iter("param")
        if p.get("name") == "sampleSize" and p.get("value")
    })}
    for module in ("controller", "controler", "global", "qsim", "plans", "eqasim"):
        group = root.find("./module[@name='%s']" % module)
        if group is None:
            continue
        params = {p.get("name"): p.get("value") for p in group.findall("param")}
        names = {
            "controller": ("firstIteration", "lastIteration"),
            "controler": ("firstIteration", "lastIteration"),
            "global": ("randomSeed", "coordinateSystem"),
            "qsim": ("flowCapacityFactor", "storageCapacityFactor"),
            "plans": ("inputPlansFile", "inputFile"),
            "eqasim": ("modeParametersPath",),
        }[module]
        result[module] = {key: params[key] for key in names if key in params}
    flags = []
    def inspect(group, location):
        active = {p.get("name"): p.get("value") for p in group.findall("param")
                  if p.get("name", "").lower() in ("activate", "runcalibration")}
        if active:
            flags.append({"modul": location, "schalter": active})
        for child in group.findall("parameterset"):
            inspect(child, location + "/" + child.get("type", "parameterset"))
    for group in root.findall("module"):
        if "calibration" in group.get("name", "").lower():
            inspect(group, group.get("name"))
    result["kalibrierungsschalter"] = flags
    result["bevoelkerungsumfang_nicht_aus_Datei_geprueft"] = True
    return result


def csv_row(path, iteration):
    if not path.is_file():
        return None
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [r for r in csv.DictReader(stream, delimiter=";")
                if number(r.get("iteration")) == iteration]
    if len(rows) != 1:
        raise ValueError("Keine eindeutige Statistik fuer Iteration %s in %s" % (iteration, path))
    return rows[0]


def last_iteration(metadata):
    for group in ("controller", "controler"):
        value = metadata.get(group, {}).get("lastIteration")
        if value is not None:
            return int(value)
    raise ValueError("lastIteration fehlt in " + metadata["datei"])


def inspect_variant(run, name):
    out = run / name / "output_check"
    config = out / "output_config.xml"
    if not config.is_file():
        return {"variante": name, "status": "Kein abgeschlossenes Ausgabe-Config gefunden"}
    metadata = config_metadata(config)
    iteration = last_iteration(metadata)
    customer = csv_row(out / ("drt_customer_stats_%s.csv" % MODE), iteration)
    vehicle = csv_row(out / ("drt_vehicle_stats_%s.csv" % MODE), iteration)
    distance = csv_row(out / ("drt_detailed_distanceStats_%s.csv" % MODE), iteration)
    if customer is None or vehicle is None:
        return {"variante": name, "status": "Aggregierte DRT-Statistik fehlt", "konfiguration": metadata}
    wait = number(customer.get("wait_average"))
    maximum = number(customer.get("wait_max"))
    total_distance = number(vehicle.get("totalDistance"))
    empty_distance = number(vehicle.get("totalEmptyDistance"))
    shared_distance = None
    if distance is not None:
        values = []
        for key, raw in distance.items():
            if key.endswith(" pax distance_m") and key.split(" ", 1)[0].isdigit() and int(key.split(" ", 1)[0]) >= 2:
                values.append(number(raw))
        if values and all(v is not None for v in values):
            shared_distance = sum(values)
    return {
        "variante": name,
        "status": "Aggregierte Statistiken gelesen; Erfolgsmeldung nicht separat geprueft",
        "iteration": iteration,
        "fahrzeuge": number(vehicle.get("vehicles")),
        "modellplaetze_je_fahrzeug_laut_variantenname": int(name.split("_")[1].removesuffix("plaetze")),
        "bediente_anfragen": number(customer.get("rides")),
        "bediente_fahrgastabschnitte": number(customer.get("rides_pax")),
        "abgelehnte_anfragen": number(customer.get("rejections")),
        "wartezeit_mittel_min": None if wait is None else round(wait / 60, 3),
        "wartezeit_max_min": None if maximum is None else round(maximum / 60, 3),
        "fahrzeugkilometer": None if total_distance is None else round(total_distance / 1000, 3),
        "leerkilometer": None if empty_distance is None else round(empty_distance / 1000, 3),
        "kilometer_mit_mindestens_zwei_fahrgaesten": None if shared_distance is None else round(shared_distance / 1000, 3),
        "konfiguration": metadata,
    }


def dataset_inventory(base):
    roots = sorted(p for p in base.iterdir() if p.is_dir() and "neuchatel" in p.name.lower()) if base.is_dir() else []
    found, problems = [], []
    skip = {".git", "target", "ITERS", "simulation_output", "output", "__MACOSX"}
    for root in roots:
        for folder, dirs, files in os.walk(root, followlinks=False):
            current = Path(folder)
            depth = len(current.relative_to(root).parts)
            dirs[:] = sorted(d for d in dirs if d not in skip and not d.startswith(".") and depth < 4)
            for filename in sorted(files):
                if "config" not in filename.lower() or not filename.lower().endswith(".xml"):
                    continue
                path = current / filename
                if path.stat().st_size > 5000000:
                    continue
                try:
                    found.append(config_metadata(path))
                except (OSError, ValueError, ET.ParseError):
                    problems.append(str(path))
    return {"durchsuchte_datenordner": [str(p) for p in roots],
            "gefundene_eingabekonfigurationen": found,
            "nicht_lesbare_konfigurationen": problems,
            "hinweis": "sampleSize-Angaben sind Hinweise auf weitere Datensaetze. Die Population selbst wurde nicht geoeffnet; Vollstaendigkeit und Herkunft sind damit nicht bestaetigt."}


def available_drt_classes(jar):
    if not jar.is_file():
        return {"status": "Kurs-JAR am erwarteten Ort nicht gefunden"}
    with zipfile.ZipFile(jar) as source:
        classes = sorted(n.removesuffix(".class").replace("/", ".") for n in source.namelist()
                         if n.startswith("org/eqasim/") and "/modes/drt/" in n
                         and n.endswith(".class") and "$" not in n
                         and any(word in n.lower() for word in ("predict", "estimat", "config")))
    return {"status": "Nur Klassenverzeichnis der vorhandenen JAR gelesen", "klassen": classes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--run-dir", type=Path, required=True,
                        help="S_integration_<Zeitstempel>-Ordner des Laufs mit 8 Plaetzen.")
    args = parser.parse_args()
    base = args.base_dir.expanduser().resolve()
    run = args.run_dir.expanduser().resolve()
    print("Lese vorhandene Konfigurationen und aggregierte Ergebnisse; keine Simulation.", file=sys.stderr, flush=True)
    baseline_config = base / "le_locle_shuttle/B0_referenz_20261207_142709_329830/output/output_config.xml"
    result = {
        "typ": "Vorbereitung des Hauptvergleichs; keine neue Simulation",
        "kennzahlen_zeitbezug": "Gesamte letzte Iteration und Fahrzeugdienst; keine neue Ereigniszaehlung strikt 09-15 Uhr",
        "B0": config_metadata(baseline_config) if baseline_config.is_file() else {"status": "B0-Ausgabe-Config fehlt"},
        "varianten": [inspect_variant(run, name) for name in VARIANTS],
        "datensatzsuche": dataset_inventory(base),
        "vorhandene_drt_bausteine": available_drt_classes(base / "abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar"),
        "offene_modellfragen": [
            "Verfuegbarkeit einer groesseren, eigenstaendig erzeugten Population pruefen. sampleSize=1 allein ergaenzt keine Personen.",
            "Aktueller Ersttest bewertet DRT in ShuttlePredictor mit maximaler Warte-/Fahrzeit. Erwartete Zeiten fuer die Verkehrsmittelwahl von betrieblichen Obergrenzen unterscheiden.",
            "B0 und Shuttle mit einheitlicher Ausgangsbasis und vergleichbarer Konvergenz auswerten; Kalibrierung bei Policy-Laeufen deaktiviert lassen.",
            "Fuer den Bus-Ersatz auch bisherige 342-Nutzer lokal verfolgen und nur aggregierte Moduswechsel und Zeitveraenderungen ausgeben.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError, zipfile.BadZipFile) as error:
        print("Modellpruefung angehalten: " + str(error), file=sys.stderr)
        sys.exit(1)
