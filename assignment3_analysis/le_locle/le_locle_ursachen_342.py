#!/usr/bin/env python3
"""Le Locle: Warum nutzen fruehere Fahrgaeste der Linie 342 den Shuttle nicht?

Prueft fuer jeden Weg, der in B0 zwischen 09 und 15 Uhr in die Linie 342 einsteigt, ob der
Shuttle nach den Regeln in LeLocleShuttle.java ueberhaupt zulaessig ist:

- nur Shuttle:  Start UND Ziel liegen hoechstens <Radius> von einem Shuttle-Halt entfernt.
- Zubringer:    genau eines der beiden liegt im Gebiet; der Weg fuehrt dann ueber den Bahnhof
                Le Locle und muss eine Zugetappe enthalten.
- sonst:        kein Shuttle-Angebot.

Das Ergebnis wird dem Verkehrsmittel im Shuttle-Lauf gegenuebergestellt. Liest die Wege- und
Etappentabellen lokal und gibt nur Anzahlen aus. Braucht le_locle_gewinner_verlierer.py im
selben Ordner.
"""
import argparse
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import le_locle_gewinner_verlierer as gv

START, END = 9 * 3600, 15 * 3600
RAIL = {"rail", "train"}


def line_modes(schedule):
    """Verkehrsmittel je Linie aus dem Fahrplan (bus, rail, ...)."""
    if not schedule.is_file():
        raise ValueError("Datei fehlt: " + str(schedule))
    modes, line = {}, None
    with gzip.open(schedule) as f:
        for event, e in ET.iterparse(f, events=("start", "end")):
            if event == "start" and e.tag == "transitLine":
                line = e.get("id")
            elif event == "end" and e.tag == "transportMode":
                modes.setdefault(line, e.text)
            elif event == "end" and e.tag == "transitRoute":
                e.clear()
    return modes


def shuttle_settings(run):
    """Halte-Datei und Zugangsradius aus der Konfiguration des Shuttle-Laufs."""
    config = run / "output_config.xml"
    if not config.is_file():
        raise ValueError("Datei fehlt: " + str(config))
    module = ET.parse(config).getroot().find("./module[@name='leLocleShuttle']")
    if module is None:
        raise ValueError("Konfiguration enthaelt kein Modul leLocleShuttle.")
    values = {p.get("name"): p.get("value") for p in module.findall("param")}
    return Path(values["stopsFile"]), float(values["accessRadius_m"])


def read_stops(path):
    if not path.is_file():
        raise ValueError("Halte-Datei fehlt: " + str(path))
    stops = [(float(e.get("x")), float(e.get("y"))) for e in ET.parse(path).getroot().iter("stopFacility")]
    if not stops:
        raise ValueError("Keine Shuttle-Halte gefunden: " + str(path))
    return stops


def distance_class(d, radius):
    if d <= radius:
        return "im Gebiet"
    for limit, name in ((1000, "bis 1 km"), (2000, "1 bis 2 km"), (5000, "2 bis 5 km")):
        if d <= limit:
            return name
    return "ueber 5 km"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--b0-dir", type=Path, default=gv.BASE / "B0_referenz_20261207_142709_329830")
    parser.add_argument("--shuttle-run-dir", type=Path, help="S_integration_<Zeitstempel>-Ordner des Shuttle-Laufs.")
    parser.add_argument("--variant", default="S2_8plaetze")
    parser.add_argument("--b0-output", type=Path, help="Optional: MATSim-Ausgabeordner von B0 direkt angeben.")
    parser.add_argument("--shuttle-output", type=Path, help="Optional: MATSim-Ausgabeordner des Shuttle-Laufs direkt angeben.")
    parser.add_argument("--stops-file", type=Path, help="Optional: Shuttle-Halte (sonst aus der Konfiguration des Laufs).")
    parser.add_argument("--radius-m", type=float, help="Optional: Zugangsradius (sonst aus der Konfiguration des Laufs).")
    parser.add_argument("--line-id", default="92-342-j26-1")
    args = parser.parse_args()
    gv.LINE = line = args.line_id
    try:
        b0 = (args.b0_output or args.b0_dir / "output").expanduser().resolve()
        if args.shuttle_output:
            run = args.shuttle_output.expanduser().resolve()
        elif args.shuttle_run_dir:
            run = (args.shuttle_run_dir / args.variant / "output_check").expanduser().resolve()
        else:
            raise ValueError("--shuttle-run-dir oder --shuttle-output angeben.")
        if args.stops_file and args.radius_m:
            stops_file, radius = args.stops_file.expanduser().resolve(), args.radius_m
        else:
            stops_file, radius = shuttle_settings(run)
            stops_file = args.stops_file.expanduser().resolve() if args.stops_file else stops_file
            radius = args.radius_m or radius
        stops = read_stops(stops_file)
        print("Lese Wege- und Etappentabellen lokal; Ausgabe nur aggregiert.", file=sys.stderr)

        modes = line_modes(b0 / "output_transitSchedule.xml.gz")

        # OeV-Etappen je Weg in B0; betroffen sind Wege mit Einstieg in die Linie im Zeitfenster.
        chains, affected, boardings = defaultdict(list), set(), 0
        for r in gv.table(b0 / "output_legs.csv.gz"):
            if r["transit_line"]:
                dep = gv.seconds(r["dep_time"])
                chains[r["trip_id"]].append((dep, r["transit_line"]))
                if r["transit_line"] == line and START <= dep + gv.seconds(r["wait_time"]) < END:
                    boardings += 1
                    affected.add(r["trip_id"])

        # Start- und Zielkoordinaten der betroffenen Wege in B0.
        ends = {}
        for r in gv.table(b0 / "output_trips.csv.gz"):
            if r["trip_id"] in affected:
                ends[r["trip_id"]] = ((float(r["start_x"]), float(r["start_y"])), (float(r["end_x"]), float(r["end_y"])),
                                      r["start_activity_type"], r["end_activity_type"])
        if set(ends) != affected:
            raise ValueError("Etappen ohne zugehoerigen Weg in B0; Tabellen passen nicht zusammen.")

        trips_s = gv.read_trips(run)
        lines_s = defaultdict(set)
        for r in gv.table(run / "output_legs.csv.gz"):
            if r["transit_line"] and r["trip_id"] in affected:
                lines_s[r["trip_id"]].add(r["transit_line"])

        def nearest(point, activity):
            if activity in ("outside", "border"):
                return math.inf
            return min(math.hypot(point[0] - x, point[1] - y) for x, y in stops)

        rule_by_outcome = defaultdict(Counter)
        chain_by_rule = defaultdict(Counter)
        far_end = defaultdict(Counter)
        rules = Counter()
        for trip in affected:
            a, b, type_a, type_b = ends[trip]
            da, db = nearest(a, type_a), nearest(b, type_b)
            sequence = [modes.get(l, "?") if l != line else "342" for _, l in sorted(chains[trip])]
            others = {m for m in sequence if m != "342"}
            has_rail = bool(others & RAIL)
            chain = ("nur Linie 342" if not others else "342 und Zug" if others <= RAIL
                     else "342, anderer Bus und Zug" if has_rail else "342 und anderer Bus, kein Zug")
            near_a, near_b = da <= radius, db <= radius
            if near_a and near_b:
                rule = "nur Shuttle zulaessig (Start und Ziel im Gebiet)"
            elif near_a != near_b:
                rule = ("Zubringer zulaessig, B0-Weg mit Zug" if has_rail
                        else "Zubringer nur mit Zug zulaessig, B0-Weg ohne Zug")
                far_end[rule][distance_class(db if near_a else da, radius)] += 1
            else:
                rule = "kein Shuttle-Angebot (Start und Ziel ausserhalb des Gebiets)"
                far_end[rule][distance_class(min(da, db), radius) + " (naeheres Ende)"] += 1
            outcome = gv.category(trips_s.get(trip), lines_s.get(trip, ()))
            rules[rule] += 1
            rule_by_outcome[rule][outcome] += 1
            chain_by_rule[rule][chain] += 1

        result = {
            "quelle": {"B0": str(b0), "shuttle_lauf": str(run), "linie": line, "halte_datei": str(stops_file),
                       "shuttle_halte": len(stops), "zugangsradius_m": radius,
                       "zeitfenster": "09:00:00 <= Einstiegszeit < 15:00:00"},
            "einstiege_B0_im_zeitfenster": boardings,
            "wege": len(affected),
            "zulaessigkeit_nach_regeln": {
                rule: {"wege": n,
                       "verkehrsmittel_im_shuttle_lauf": dict(rule_by_outcome[rule].most_common()),
                       "wegekette_in_B0": dict(chain_by_rule[rule].most_common()),
                       **({"entfernung_des_anderen_endes_vom_naechsten_shuttle_halt": dict(far_end[rule])}
                          if rule in far_end else {})}
                for rule, n in rules.most_common()},
            "definitionen": {
                "im_gebiet": "Luftlinie vom Start oder Ziel zum naechsten Shuttle-Halt hoechstens der Zugangsradius; "
                             "Aktivitaeten vom Typ outside/border gelten als ausserhalb.",
                "zubringer": "Shuttle zwischen dem Ende im Gebiet und dem Bahnhof Le Locle, danach OeV mit mindestens einer Zugetappe.",
                "wegekette_in_B0": "Verkehrsmittel der OeV-Etappen des Wegs in B0 laut Fahrplan.",
            },
            "einordnung": [
                "Anzahlen fuer die 10%-Stichprobe; keine Hochrechnung.",
                "Die Zulaessigkeit folgt den Gebietsregeln. Zeitfenster und Fahrzeugverfuegbarkeit sind hier nicht geprueft.",
                "Ein zulaessiger Shuttle-Weg muss nicht gewaehlt werden: Die Verkehrsmittelwahl bewertet alle Alternativen.",
                "Start und Ziel stammen aus der Wegetabelle; das Modell nutzt die Aktivitaetskoordinaten, kleine Abweichungen am Rand des Radius sind moeglich.",
            ],
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, ET.ParseError) as exc:
        print("Auswertung angehalten: " + str(exc), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
