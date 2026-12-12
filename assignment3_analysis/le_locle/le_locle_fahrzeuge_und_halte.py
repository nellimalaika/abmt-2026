#!/usr/bin/env python3
"""Erstellt und prueft Shuttle-Fahrzeug- und Haltedateien ohne Simulationslauf.

Ein/zwei Fahrzeuge mit acht Fahrgastplaetzen (ueblicher Kleinbus); zwei bisherige
Primeveres-Zuordnungen. Die Pruefung verwendet die MATSim-Leser der Kurs-JAR.
Moduswahl, Tarif und Anschlusssteuerung werden hier noch nicht implementiert.
"""
import argparse
import csv
from datetime import datetime
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

CANDIDATES = ("2561823", "74744")
PRIME = "8593736:0:10000.link:pt_8593736:0:10000"
# Fahrgastplaetze je Fahrzeug. Die Variantennamen (S1_8plaetze, S2_8plaetze) folgen daraus
# und muessen zu NAMES in le_locle_drt_integration.py passen.
SEATS = (8,)
CHECK_JAVA = r'''import java.nio.file.Path;
import org.matsim.core.network.NetworkUtils;
import org.matsim.core.network.io.MatsimNetworkReader;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.scenario.ScenarioUtils;
import org.matsim.pt.transitSchedule.api.TransitScheduleReader;
import org.matsim.contrib.dvrp.fleet.FleetReader;
import org.matsim.contrib.dvrp.fleet.FleetSpecificationImpl;
import org.matsim.contrib.dvrp.load.IntegerLoadType;

public class CheckShuttleInputs {
  public static void main(String[] args) throws Exception {
    if (args.length < 4) throw new IllegalArgumentException("Netz, zwei Haltedateien und mindestens eine Flottendatei erwartet.");
    var network = NetworkUtils.createNetwork();
    new MatsimNetworkReader(network).readFile(args[0]);
    for (int i = 1; i <= 2; i++) {
      var scenario = ScenarioUtils.createScenario(ConfigUtils.createConfig());
      new TransitScheduleReader(scenario).readFile(args[i]);
      var facilities = scenario.getTransitSchedule().getFacilities();
      if (facilities.isEmpty()) throw new IllegalStateException("Leere Haltedatei.");
      for (var stop : facilities.values()) {
        var link = network.getLinks().get(stop.getLinkId());
        if (link == null || !link.getAllowedModes().contains("car"))
          throw new IllegalStateException("Shuttle-Halt ohne befahrbaren car-Link: " + stop.getId());
      }
      System.out.println("HALTE OK: " + Path.of(args[i]).getFileName() + " | " + facilities.size());
    }
    for (int i = 3; i < args.length; i++) {
      var fleet = new FleetSpecificationImpl();
      new FleetReader(fleet, new IntegerLoadType("passengers")).parse(Path.of(args[i]).toUri().toURL());
      if (fleet.getVehicleSpecifications().isEmpty()) throw new IllegalStateException("Leere Flotte.");
      for (var v : fleet.getVehicleSpecifications().values()) {
        var link = network.getLinks().get(v.getStartLinkId());
        if (link == null || !link.getAllowedModes().contains("car"))
          throw new IllegalStateException("Fahrzeugstart ohne car-Link.");
        if (v.getServiceBeginTime() != 32400 || v.getServiceEndTime() != 54900)
          throw new IllegalStateException("Unerwartete Dienstzeit.");
      }
      System.out.println("FLOTTE OK: " + Path.of(args[i]).getFileName()
        + " | Fahrzeuge=" + fleet.getVehicleSpecifications().size());
    }
    System.out.println("MATSIM-EINGABENPRUEFUNG ERFOLGREICH");
  }
}
'''


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError("Nichtendliche Haltekoordinate.")
    return x


def write_xml(path, root, dtd):
    ET.indent(root, space="  ")
    with path.open("x", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                + f'<!DOCTYPE {root.tag} SYSTEM "{dtd}">\n'
                + ET.tostring(root, encoding="unicode"))


def find_jdk(java_home):
    """--java-home, sonst JDK 25 auf dem Mac, sonst JAVA_HOME (z. B. Linux)."""
    if java_home:
        jdk = java_home.expanduser().resolve(strict=True)
    elif Path("/usr/libexec/java_home").is_file():
        jdk = Path(subprocess.check_output(["/usr/libexec/java_home", "-v", "25"], text=True).strip())
    elif os.environ.get("JAVA_HOME"):
        jdk = Path(os.environ["JAVA_HOME"]).resolve(strict=True)
    else:
        raise ValueError("Kein JDK gefunden: --java-home angeben oder JAVA_HOME setzen.")
    for name in ("java", "javac"):
        if not (jdk / "bin" / name).is_file():
            raise ValueError("JDK mit java und javac fehlt: " + str(jdk))
    return jdk


def prepare(args):
    source = args.fahrplan_dir.expanduser().resolve(strict=True)
    qa = json.loads((source / "pruefprotokoll.json").read_text(encoding="utf-8"))
    schedule = source / "fahrplan_ohne_342_09_15.xml.gz"
    if qa.get("entfernte_abfahrten") != 72 or not qa.get("andere_abfahrten_unveraendert"):
        raise ValueError("Fahrplanvorbereitung wurde nicht fuer die 72 ausgewaehlten Abfahrten bestaetigt.")
    if digest(schedule) != qa.get("neuer_fahrplan_sha256"):
        raise ValueError("Fahrplankopie wurde seit der Vorbereitung veraendert.")
    config = Path(qa["quellen"]["b0_config"]["pfad"])
    if digest(config) != qa["quellen"]["b0_config"]["sha256"]:
        raise ValueError("B0-Konfiguration wurde seit der Vorbereitung veraendert.")
    cfg = ET.parse(config).getroot()
    sample = cfg.find("./module[@name='eqasim']/param[@name='sampleSize']")
    if sample is None or number(sample.get("value")) != .1:
        raise ValueError("Erwartet wird die bestaetigte 10%-Modellskala.")
    param = cfg.find("./module[@name='network']/param[@name='inputNetworkFile']")
    if param is None:
        raise ValueError("B0-Eingabenetz fehlt.")
    network = Path(param.get("value"))
    network = (network if network.is_absolute() else config.parent / network).resolve(strict=True)
    jar = args.jar.expanduser().resolve(strict=True)
    maps = {}
    for candidate in CANDIDATES:
        rows = read_csv(source / ("halte_richtung_" + candidate + ".csv"))
        by_id = {r["id"]: r for r in rows}
        if len(rows) != len(by_id) or len(rows) != qa["bedienhaltestellen_ids"]:
            raise ValueError("Unerwartete Anzahl Halte-IDs.")
        if by_id[PRIME]["link_id"] != candidate:
            raise ValueError("Primeveres-Richtungszuordnung wurde veraendert.")
        for r in rows:
            number(r["netz_x"])
            number(r["netz_y"])
            if not r.get("link_id"):
                raise ValueError("Shuttle-Halt ohne Strassenlink.")
        maps[candidate] = rows
    one = {r["id"]: r for r in maps[CANDIDATES[0]] if r["id"] != PRIME}
    two = {r["id"]: r for r in maps[CANDIDATES[1]] if r["id"] != PRIME}
    if one != two:
        raise ValueError("Weitere Halte unterscheiden sich zwischen den Richtungsvarianten.")
    stations = read_csv(source / "bahnhof_haltepunkte.csv")
    rail = [s for s in stations if s["name"].strip().casefold() == "le locle"
            and "rail" in s["modi"].split(" | ")]
    bus = [s for s in stations if "gare/centre ville" in s["name"].casefold()
           and s["im_bediengebiet"].lower() == "true"]
    if not rail or not bus or any(s["id"] not in one for s in bus):
        raise ValueError("Bahn- oder Shuttle-Haltepunkte am Hauptbahnhof fehlen.")
    depot_links = {one[s["id"]]["link_id"] for s in bus}
    if args.depot_link not in depot_links:
        raise ValueError("Startlink fehlt unter den Bahnhof-Zuordnungen: " + ", ".join(sorted(depot_links)))
    rail_ids = {s["id"] for s in rail}
    coords = {}
    with gzip.open(schedule, "rb") as f:
        for _, element in ET.iterparse(f, events=("end",)):
            if element.tag == "stopFacility" and element.get("id") in rail_ids:
                coords[element.get("id")] = number(element.get("x")), number(element.get("y"))
            element.clear()
    if set(coords) != rail_ids:
        raise ValueError("Bahn-Haltepunkte fehlen in der Fahrplankopie.")
    jdk = find_jdk(args.java_home)
    output = source.parent / ("S_eingaben_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    output.mkdir(exist_ok=False)
    stops_files = []
    for candidate, rows in maps.items():
        root = ET.Element("transitSchedule")
        stops = ET.SubElement(root, "transitStops")
        for r in rows:
            ET.SubElement(stops, "stopFacility", id=r["id"], x=str(number(r["netz_x"])),
                          y=str(number(r["netz_y"])), linkRefId=r["link_id"],
                          name=r["name"], isBlocking="false")
        path = output / ("drt_halte_" + candidate + ".xml")
        write_xml(path, root, "http://www.matsim.org/files/dtd/transitSchedule_v2.dtd")
        stops_files.append(path)
    variants = []
    fleet_files = []
    for capacity in SEATS:
        for fleet in (1, 2):
            name = f"S{fleet}_{capacity}plaetze"
            root = ET.Element("vehicles")
            for i in range(fleet):
                ET.SubElement(root, "vehicle", id=f"le_locle_shuttle_{i}", start_link=args.depot_link,
                              t_0="32400.0", t_1="54900.0", capacity=str(capacity))
            path = output / (name + "_fahrzeuge.xml")
            write_xml(path, root, "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd")
            fleet_files.append(path)
            variants.append({"name": name, "fahrzeuge_modell": fleet, "plaetze_je_fahrzeug_modell": capacity,
                             "fahrzeugdatei": str(path), "start_link": args.depot_link})
    distances = []
    for b in bus:
        r = one[b["id"]]
        x, y = number(r["netz_x"]), number(r["netz_y"])
        for s in rail:
            rx, ry = coords[s["id"]]
            distances.append({"shuttle_halt_id": b["id"], "bahn_halt_id": s["id"],
                              "luftlinie_m": math.hypot(x-rx, y-ry), "puffer_annahme_s": 300})
    with (output / "bahnhof_zuordnung.csv").open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(distances[0]), delimiter=";")
        w.writeheader()
        w.writerows(distances)
    java_source = output / "CheckShuttleInputs.java"
    java_source.write_text(CHECK_JAVA, encoding="utf-8")
    classes = output / "classes"
    classes.mkdir()
    print("Pruefe mit den MATSim-Lesern der Kurs-JAR; kein Simulationslauf.", flush=True)
    subprocess.run([str(jdk/"bin/javac"), "-encoding", "UTF-8", "-cp", str(jar),
                    "-d", str(classes), str(java_source)], check=True, cwd=output)
    subprocess.run([str(jdk/"bin/java"), "-Xmx2g", "-cp", str(classes)+os.pathsep+str(jar),
                    "CheckShuttleInputs", str(network), *map(str, stops_files), *map(str, fleet_files)],
                   check=True, cwd=output)
    audit = {"typ": "Gepruefte Fahrzeug- und Halteeingaben; noch keine lauffaehige Policy-Konfiguration",
             "fahrplan_vorbereitung": str(source), "b0_config": str(config), "network": str(network),
             "sampleSize": .1, "varianten": variants, "halte_varianten": list(map(str, stops_files)),
             "bahnanschluss_ids": sorted(rail_ids), "bahnhof_shuttle_ids": sorted(s["id"] for s in bus),
             "umsteigepuffer_annahme_s": 300, "matsim_leser_erfolgreich": True, "simulation_gestartet": False,
             "datei_sha256": {p.name: digest(p) for p in stops_files+fleet_files},
             "offen": ["Lokale Fahrten und Bahnzubringer mit gemeinsamem Pool ergaenzen.",
                        "Anschlussregel und 5-min-Puffer implementieren und testen; noch keine Garantie.",
                        "Tarif fuer lokale Fahrten und Zubringer integrieren.",
                        "Luftlinien sind keine geprueften Fusswege; Haltepunkte raeumlich pruefen.",
                        "Plaetze und Fahrzeuge bleiben Modellparameter der 10%-Stichprobe; reale Dimensionierung offen."]}
    with (output / "eingaben_pruefprotokoll.json").open("x", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2, allow_nan=False)
    print("Startlink am Bahnhof (Modellannahme):", args.depot_link)
    print(f"Bahnhof: {len(bus)} Shuttle-Halte-IDs, {len(rail)} Bahn-Halte-IDs am Hauptbahnhof Le Locle.")
    d = [r["luftlinie_m"] for r in distances]
    print(f"Shuttle-Bahn-Luftlinien: {min(d):.1f} bis {max(d):.1f} m; Fusswege noch zu pruefen.")
    print("FAHRZEUGE UND HALTE ERFOLGREICH GEPRUEFT:", output)
    return output


def main():
    h = Path.home()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fahrplan-dir", type=Path, default=h / "Desktop/ETH/Agentbased/le_locle_shuttle/S_fahrplan_20261207_214205_594912")
    p.add_argument("--jar", type=Path, default=h / "Desktop/ETH/Agentbased/abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar")
    p.add_argument("--depot-link", default="1781816", help="Startlink unter den bisherigen Bahnhof-Zuordnungen (Standard: 1781816).")
    p.add_argument("--java-home", type=Path, help="Optional: eigenes JDK-Verzeichnis; Standard auf dem Mac JDK 25, sonst JAVA_HOME.")
    try:
        prepare(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, csv.Error, subprocess.CalledProcessError) as e:
        print("Eingabenvorbereitung angehalten:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
