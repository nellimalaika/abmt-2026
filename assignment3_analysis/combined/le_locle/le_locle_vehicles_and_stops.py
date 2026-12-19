#!/usr/bin/env python3
"""Creates and checks shuttle vehicle and stop files without a simulation run.

English port of Nelli's le_locle_fahrzeuge_und_halte.py (decision 16); same logic. Changes: English names,
comments, messages and output names (folder S_inputs_<timestamp>, drt_stops_<candidate>.xml,
S<fleet>_<seats>seats_vehicles.xml, station_assignment.csv, inputs_check_log.json; Java messages). It reads
the outputs of le_locle_timetable_cut.py and, for an older preparation folder, also the German file names and
fields of le_locle_szenario_fahrplan.py.

One or two vehicles with eight passenger seats (a usual minibus); the two existing Primeveres assignments.
The check uses the MATSim readers of the course JAR. Mode choice, fare and connection control are not
implemented here.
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
# Passenger seats per vehicle. The variant names (S1_8seats, S2_8seats) follow from them.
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
    if (args.length < 4) throw new IllegalArgumentException("Expected a network, two stop files and at least one fleet file.");
    var network = NetworkUtils.createNetwork();
    new MatsimNetworkReader(network).readFile(args[0]);
    for (int i = 1; i <= 2; i++) {
      var scenario = ScenarioUtils.createScenario(ConfigUtils.createConfig());
      new TransitScheduleReader(scenario).readFile(args[i]);
      var facilities = scenario.getTransitSchedule().getFacilities();
      if (facilities.isEmpty()) throw new IllegalStateException("Empty stops file.");
      for (var stop : facilities.values()) {
        var link = network.getLinks().get(stop.getLinkId());
        if (link == null || !link.getAllowedModes().contains("car"))
          throw new IllegalStateException("Shuttle stop without a drivable car link: " + stop.getId());
      }
      System.out.println("STOPS OK: " + Path.of(args[i]).getFileName() + " | " + facilities.size());
    }
    for (int i = 3; i < args.length; i++) {
      var fleet = new FleetSpecificationImpl();
      new FleetReader(fleet, new IntegerLoadType("passengers")).parse(Path.of(args[i]).toUri().toURL());
      if (fleet.getVehicleSpecifications().isEmpty()) throw new IllegalStateException("Empty fleet.");
      for (var v : fleet.getVehicleSpecifications().values()) {
        var link = network.getLinks().get(v.getStartLinkId());
        if (link == null || !link.getAllowedModes().contains("car"))
          throw new IllegalStateException("Vehicle start without a car link.");
        if (v.getServiceBeginTime() != 32400 || v.getServiceEndTime() != 54900)
          throw new IllegalStateException("Unexpected service time.");
      }
      System.out.println("FLEET OK: " + Path.of(args[i]).getFileName()
        + " | vehicles=" + fleet.getVehicleSpecifications().size());
    }
    System.out.println("MATSIM INPUT CHECK SUCCESSFUL");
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
        raise ValueError("Non-finite stop coordinate.")
    return x


def pick(folder, *names):
    """The first of the given files that exists in the folder (English name first, then the German one)."""
    for name in names:
        if (folder / name).exists():
            return folder / name
    raise ValueError("None of these files in " + str(folder) + ": " + ", ".join(names))


def field(record, *names):
    """The first of the given keys that the record has (English first, then German)."""
    for name in names:
        if name in record:
            return record[name]
    raise KeyError(names[0])


def write_xml(path, root, dtd):
    ET.indent(root, space="  ")
    with path.open("x", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                + f'<!DOCTYPE {root.tag} SYSTEM "{dtd}">\n'
                + ET.tostring(root, encoding="unicode"))


def find_jdk(java_home):
    """--java-home, otherwise JDK 25 on the Mac, otherwise JAVA_HOME (e.g. Linux)."""
    if java_home:
        jdk = java_home.expanduser().resolve(strict=True)
    elif Path("/usr/libexec/java_home").is_file():
        jdk = Path(subprocess.check_output(["/usr/libexec/java_home", "-v", "25"], text=True).strip())
    elif os.environ.get("JAVA_HOME"):
        jdk = Path(os.environ["JAVA_HOME"]).resolve(strict=True)
    else:
        raise ValueError("No JDK found: give --java-home or set JAVA_HOME.")
    for name in ("java", "javac"):
        if not (jdk / "bin" / name).is_file():
            raise ValueError("JDK with java and javac missing: " + str(jdk))
    return jdk


def prepare(args):
    source = args.schedule_dir.expanduser().resolve(strict=True)
    qa = json.loads(pick(source, "check_log.json", "pruefprotokoll.json").read_text(encoding="utf-8"))
    schedule = pick(source, "schedule_without_342_09_15.xml.gz", "fahrplan_ohne_342_09_15.xml.gz")
    if field(qa, "removed_departures", "entfernte_abfahrten") != 72 \
            or not field(qa, "other_departures_unchanged", "andere_abfahrten_unveraendert"):
        raise ValueError("The timetable preparation was not confirmed for the 72 selected departures.")
    if digest(schedule) != field(qa, "new_timetable_sha256", "neuer_fahrplan_sha256"):
        raise ValueError("The timetable copy was changed after the preparation.")
    b0_source = field(field(qa, "sources", "quellen"), "b0_config")
    config = Path(field(b0_source, "path", "pfad"))
    if digest(config) != b0_source["sha256"]:
        raise ValueError("The B0 configuration was changed after the preparation.")
    cfg = ET.parse(config).getroot()
    sample = cfg.find("./module[@name='eqasim']/param[@name='sampleSize']")
    if sample is None or number(sample.get("value")) != .1:
        raise ValueError("The confirmed 10% model scale is expected.")
    param = cfg.find("./module[@name='network']/param[@name='inputNetworkFile']")
    if param is None:
        raise ValueError("B0 input network missing.")
    network = Path(param.get("value"))
    network = (network if network.is_absolute() else config.parent / network).resolve(strict=True)
    jar = args.jar.expanduser().resolve(strict=True)
    maps = {}
    for candidate in CANDIDATES:
        rows = read_csv(pick(source, "stops_direction_" + candidate + ".csv", "halte_richtung_" + candidate + ".csv"))
        by_id = {r["id"]: r for r in rows}
        if len(rows) != len(by_id) or len(rows) != field(qa, "service_stop_ids", "bedienhaltestellen_ids"):
            raise ValueError("Unexpected number of stop ids.")
        if by_id[PRIME]["link_id"] != candidate:
            raise ValueError("The Primeveres direction assignment was changed.")
        for r in rows:
            number(r["netz_x"])
            number(r["netz_y"])
            if not r.get("link_id"):
                raise ValueError("Shuttle stop without a road link.")
        maps[candidate] = rows
    one = {r["id"]: r for r in maps[CANDIDATES[0]] if r["id"] != PRIME}
    two = {r["id"]: r for r in maps[CANDIDATES[1]] if r["id"] != PRIME}
    if one != two:
        raise ValueError("Further stops differ between the direction variants.")
    stations = read_csv(pick(source, "station_stop_points.csv", "bahnhof_haltepunkte.csv"))
    rail = [s for s in stations if s["name"].strip().casefold() == "le locle"
            and "rail" in field(s, "modes", "modi").split(" | ")]
    bus = [s for s in stations if "gare/centre ville" in s["name"].casefold()
           and field(s, "in_service_area", "im_bediengebiet").lower() == "true"]
    if not rail or not bus or any(s["id"] not in one for s in bus):
        raise ValueError("Rail or shuttle stop points at the main station missing.")
    depot_links = {one[s["id"]]["link_id"] for s in bus}
    if args.depot_link not in depot_links:
        raise ValueError("Start link not among the station assignments: " + ", ".join(sorted(depot_links)))
    rail_ids = {s["id"] for s in rail}
    coords = {}
    with gzip.open(schedule, "rb") as f:
        for _, element in ET.iterparse(f, events=("end",)):
            if element.tag == "stopFacility" and element.get("id") in rail_ids:
                coords[element.get("id")] = number(element.get("x")), number(element.get("y"))
            element.clear()
    if set(coords) != rail_ids:
        raise ValueError("Rail stop points missing in the timetable copy.")
    jdk = find_jdk(args.java_home)
    output = source.parent / ("S_inputs_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    output.mkdir(exist_ok=False)
    stops_files = []
    for candidate, rows in maps.items():
        root = ET.Element("transitSchedule")
        stops = ET.SubElement(root, "transitStops")
        for r in rows:
            ET.SubElement(stops, "stopFacility", id=r["id"], x=str(number(r["netz_x"])),
                          y=str(number(r["netz_y"])), linkRefId=r["link_id"],
                          name=r["name"], isBlocking="false")
        path = output / ("drt_stops_" + candidate + ".xml")
        write_xml(path, root, "http://www.matsim.org/files/dtd/transitSchedule_v2.dtd")
        stops_files.append(path)
    variants = []
    fleet_files = []
    for capacity in SEATS:
        for fleet in (1, 2):
            name = f"S{fleet}_{capacity}seats"
            root = ET.Element("vehicles")
            for i in range(fleet):
                ET.SubElement(root, "vehicle", id=f"le_locle_shuttle_{i}", start_link=args.depot_link,
                              t_0="32400.0", t_1="54900.0", capacity=str(capacity))
            path = output / (name + "_vehicles.xml")
            write_xml(path, root, "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd")
            fleet_files.append(path)
            variants.append({"name": name, "vehicles_model": fleet, "seats_per_vehicle_model": capacity,
                             "vehicles_file": str(path), "start_link": args.depot_link})
    distances = []
    for b in bus:
        r = one[b["id"]]
        x, y = number(r["netz_x"]), number(r["netz_y"])
        for s in rail:
            rx, ry = coords[s["id"]]
            distances.append({"shuttle_stop_id": b["id"], "rail_stop_id": s["id"],
                              "straight_line_m": math.hypot(x-rx, y-ry), "buffer_assumption_s": 300})
    with (output / "station_assignment.csv").open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(distances[0]), delimiter=";")
        w.writeheader()
        w.writerows(distances)
    java_source = output / "CheckShuttleInputs.java"
    java_source.write_text(CHECK_JAVA, encoding="utf-8")
    classes = output / "classes"
    classes.mkdir()
    print("Checking with the MATSim readers of the course JAR; no simulation run.", flush=True)
    subprocess.run([str(jdk/"bin/javac"), "-encoding", "UTF-8", "-cp", str(jar),
                    "-d", str(classes), str(java_source)], check=True, cwd=output)
    subprocess.run([str(jdk/"bin/java"), "-Xmx2g", "-cp", str(classes)+os.pathsep+str(jar),
                    "CheckShuttleInputs", str(network), *map(str, stops_files), *map(str, fleet_files)],
                   check=True, cwd=output)
    audit = {"type": "Checked vehicle and stop inputs; not yet a runnable policy configuration",
             "timetable_preparation": str(source), "b0_config": str(config), "network": str(network),
             "sampleSize": .1, "variants": variants, "stop_variants": list(map(str, stops_files)),
             "rail_connection_ids": sorted(rail_ids), "station_shuttle_ids": sorted(s["id"] for s in bus),
             "transfer_buffer_assumption_s": 300, "matsim_readers_successful": True, "simulation_started": False,
             "file_sha256": {p.name: digest(p) for p in stops_files+fleet_files},
             "open": ["Add local trips and rail feeders with a shared pool.",
                      "Implement and test the connection rule and the 5-min buffer; no guarantee yet.",
                      "Integrate the fare for local trips and feeders.",
                      "Straight lines are not checked footpaths; check stop points on the ground.",
                      "Seats and vehicles remain model parameters of the 10% sample; real sizing open."]}
    with (output / "inputs_check_log.json").open("x", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2, allow_nan=False)
    print("Start link at the station (model assumption):", args.depot_link)
    print(f"Station: {len(bus)} shuttle stop ids, {len(rail)} rail stop ids at Le Locle main station.")
    d = [r["straight_line_m"] for r in distances]
    print(f"Shuttle-rail straight lines: {min(d):.1f} to {max(d):.1f} m; footpaths still to be checked.")
    print("VEHICLES AND STOPS CHECKED SUCCESSFULLY:", output)
    return output


def main():
    h = Path.home()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schedule-dir", type=Path, default=h / "Desktop/ETH/Agentbased/le_locle_shuttle/S_fahrplan_20261207_214205_594912",
                   help="Output folder of le_locle_timetable_cut.py (or of the German le_locle_szenario_fahrplan.py).")
    p.add_argument("--jar", type=Path, default=h / "Desktop/ETH/Agentbased/abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar")
    p.add_argument("--depot-link", default="1781816", help="Start link among the existing station assignments (default: 1781816).")
    p.add_argument("--java-home", type=Path, help="Optional: own JDK folder; default JDK 25 on the Mac, otherwise JAVA_HOME.")
    try:
        prepare(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, csv.Error, subprocess.CalledProcessError) as e:
        print("Input preparation stopped:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
