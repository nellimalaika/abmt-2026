#!/usr/bin/env python3
"""Le Locle: Gewinner und Verlierer des Shuttle-Szenarios gegenueber B0.

Vergleicht dieselben Wege (gleiche Person, gleiche Wegnummer) in B0 und im Shuttle-Lauf.
Liest die Wege- und Etappentabellen (output_trips, output_legs) ausschliesslich lokal und
gibt nur Anzahlen und Mittelwerte aus: keine Personen-, Weg- oder Fahrzeugkennungen.

Teil A: Wege, die in B0 zwischen 09 und 15 Uhr in die Linie 342 einsteigen. Was wird aus ihnen?
Teil B: Wege, die im Shuttle-Lauf den Shuttle nutzen. Womit wurden sie in B0 zurueckgelegt?
"""
import argparse
import csv
import gzip
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path.home() / "Desktop/ETH/Agentbased/le_locle_shuttle"
SHUTTLE = "le_locle_shuttle"
START, END = 9 * 3600, 15 * 3600
# Zeitangaben nur fuer Gruppen ab dieser Groesse, damit keine Einzelwege erkennbar werden.
MIN_GROUP = 3


def seconds(text):
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def table(path):
    if not path.is_file():
        raise ValueError("Datei fehlt: " + str(path))
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f, delimiter=";")


def read_trips(folder):
    trips = {}
    for r in table(folder / "output_trips.csv.gz"):
        trips[r["trip_id"]] = {"person": r["person"], "zeit": seconds(r["trav_time"]),
                               "warten": seconds(r["wait_time"]), "modi": frozenset(r["modes"].split("-"))}
    return trips


def category(trip, lines=()):
    """Verkehrsmittel eines Wegs, abgeleitet aus seinen Etappen."""
    if trip is None:
        return "nicht abgeschlossen (z. B. abgelehnt)"
    modes = trip["modi"]
    if SHUTTLE in modes:
        return "Shuttle + Zug" if "pt" in modes else "nur Shuttle"
    if "pt" in modes:
        return "OeV ohne Shuttle, mit Linie 342" if LINE in lines else "OeV ohne Shuttle, andere Linien"
    for mode, name in (("car", "Auto"), ("car_passenger", "Mitfahrer"), ("bike", "Velo")):
        if mode in modes:
            return name
    if modes <= {"walk", "remote_walk", "walk_loop"}:
        return "zu Fuss"
    return "sonstiges"


def minutes(values):
    return {"mittel_min": round(statistics.mean(values) / 60, 1), "median_min": round(statistics.median(values) / 60, 1)}


def compare(pairs, threshold):
    """pairs: Liste (B0-Weg, Shuttle-Lauf-Weg); nur in beiden Laeufen abgeschlossene Wege."""
    n = len(pairs)
    result = {"verglichene_wege": n}
    if n < MIN_GROUP:
        result["hinweis"] = ("Kein Weg in beiden Laeufen abgeschlossen: kein Zeitvergleich." if n == 0
                             else "Weniger als %d Wege: keine Zeitangaben." % MIN_GROUP)
        return result
    diff = [s["zeit"] - b["zeit"] for b, s in pairs]
    result.update({
        "reisezeit_B0": minutes([b["zeit"] for b, _ in pairs]),
        "reisezeit_shuttle_lauf": minutes([s["zeit"] for _, s in pairs]),
        "aenderung_reisezeit": minutes(diff),
        "wartezeit_OeV_B0": minutes([b["warten"] for b, _ in pairs]),
        "wartezeit_OeV_shuttle_lauf": minutes([s["warten"] for _, s in pairs]),
        "gewinner_schneller_um_mindestens_schwelle": sum(d <= -threshold for d in diff),
        "unveraendert_innerhalb_schwelle": sum(-threshold < d < threshold for d in diff),
        "verlierer_langsamer_um_mindestens_schwelle": sum(d >= threshold for d in diff),
    })
    return result


def by_category(groups, threshold):
    return {name: {"wege": len(items), "vergleich": compare([p for p in items if p[0] and p[1]], threshold)}
            for name, items in sorted(groups.items(), key=lambda kv: -len(kv[1]))}


def main():
    global LINE
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--b0-dir", type=Path, default=BASE / "B0_referenz_20261207_142709_329830")
    parser.add_argument("--shuttle-run-dir", type=Path, help="S_integration_<Zeitstempel>-Ordner des Shuttle-Laufs.")
    parser.add_argument("--variant", default="S2_8plaetze")
    parser.add_argument("--b0-output", type=Path, help="Optional: MATSim-Ausgabeordner von B0 direkt angeben.")
    parser.add_argument("--shuttle-output", type=Path, help="Optional: MATSim-Ausgabeordner des Shuttle-Laufs direkt angeben.")
    parser.add_argument("--line-id", default="92-342-j26-1")
    parser.add_argument("--schwelle-min", type=float, default=2.0,
                        help="Ab dieser Aenderung der Reisezeit zaehlt ein Weg als Gewinner oder Verlierer.")
    parser.add_argument("--volle-bevoelkerung", action="store_true",
                        help="Laeufe mit der zehnfach geklonten Bevoelkerung (Piora): Anzahlen ohne Hochrechnungsfaktor.")
    args = parser.parse_args()
    LINE = args.line_id
    try:
        if args.schwelle_min <= 0:
            raise ValueError("--schwelle-min muss positiv sein.")
        b0 = (args.b0_output or args.b0_dir / "output").expanduser().resolve()
        if args.shuttle_output:
            run = args.shuttle_output.expanduser().resolve()
        elif args.shuttle_run_dir:
            run = (args.shuttle_run_dir / args.variant / "output_check").expanduser().resolve()
        else:
            raise ValueError("--shuttle-run-dir oder --shuttle-output angeben.")
        threshold = args.schwelle_min * 60
        print("Lese Wege- und Etappentabellen lokal; Ausgabe nur aggregiert.", file=sys.stderr)

        trips_b0, trips_s = read_trips(b0), read_trips(run)

        # Teil A: Einstiege in die Linie 342 in B0, Einstiegszeit im Zeitfenster.
        boardings, affected = 0, set()
        for r in table(b0 / "output_legs.csv.gz"):
            if r["transit_line"] == LINE:
                boarding = seconds(r["dep_time"]) + seconds(r["wait_time"])
                if START <= boarding < END:
                    boardings += 1
                    affected.add(r["trip_id"])
        missing = [t for t in affected if t not in trips_b0]
        if missing:
            raise ValueError("Etappen ohne zugehoerigen Weg in B0; Tabellen passen nicht zusammen.")

        # Linien der betroffenen Wege im Shuttle-Lauf und Einstiege in die Linie 342 dort.
        lines_s, boardings_s = defaultdict(set), 0
        for r in table(run / "output_legs.csv.gz"):
            if r["transit_line"]:
                if r["trip_id"] in affected:
                    lines_s[r["trip_id"]].add(r["transit_line"])
                if r["transit_line"] == LINE and START <= seconds(r["dep_time"]) + seconds(r["wait_time"]) < END:
                    boardings_s += 1

        groups_a = defaultdict(list)
        for t in affected:
            s = trips_s.get(t)
            groups_a[category(s, lines_s.get(t, ()))].append((trips_b0[t], s))
        pairs_a = [p for items in groups_a.values() for p in items if p[1]]

        # Teil B: Wege mit Shuttle im Shuttle-Lauf und ihr Verkehrsmittel in B0.
        shuttle_trips = {t: s for t, s in trips_s.items() if SHUTTLE in s["modi"]}
        groups_b = defaultdict(list)
        for t, s in shuttle_trips.items():
            b = trips_b0.get(t)
            if t in affected:
                name = "Bus 342 im Zeitfenster"
            elif b is None:
                name = "in B0 nicht abgeschlossen"
            else:
                name = category(b).replace("OeV ohne Shuttle, andere Linien", "anderer OeV")
            groups_b[name].append((b, s))
        pairs_b = [p for items in groups_b.values() for p in items if p[0]]
        kinds = Counter(category(s) for s in shuttle_trips.values())

        result = {
            "quelle": {"B0": str(b0), "shuttle_lauf": str(run), "linie": LINE,
                       "zeitfenster": "09:00:00 <= Einstiegszeit < 15:00:00",
                       "schwelle_gewinner_verlierer_min": args.schwelle_min,
                       "abgeschlossene_wege_B0": len(trips_b0), "abgeschlossene_wege_shuttle_lauf": len(trips_s)},
            "A_fruehere_fahrgaeste_linie_342": {
                "einstiege_B0_im_zeitfenster": boardings,
                "wege_mit_solchem_einstieg": len(affected),
                "personen": len({trips_b0[t]["person"] for t in affected}),
                "einstiege_linie_342_im_zeitfenster_shuttle_lauf": boardings_s,
                "verkehrsmittel_im_shuttle_lauf": by_category(groups_a, threshold),
                "alle_abgeschlossenen_zusammen": compare(pairs_a, threshold),
            },
            "B_shuttle_wege_im_shuttle_lauf": {
                "wege_mit_shuttle": len(shuttle_trips),
                "davon": dict(kinds),
                "personen": len({s["person"] for s in shuttle_trips.values()}),
                "verkehrsmittel_in_B0": by_category(groups_b, threshold),
                "alle_in_B0_abgeschlossenen_zusammen": compare(pairs_b, threshold),
            },
            "definitionen": {
                "weg": "Tuer-zu-Tuer-Weg zwischen zwei Aktivitaeten; verglichen wird derselbe Weg derselben Person.",
                "reisezeit": "Abgang bis Ankunft, einschliesslich Fusswegen und Wartezeit.",
                "wartezeit_OeV": "Wartezeit laut Wegetabelle; ob Shuttle-Wartezeit enthalten ist, nicht geprueft.",
                "nicht_abgeschlossen": "Der Weg fehlt in der Wegetabelle des Shuttle-Laufs, z. B. nach einer abgelehnten Anfrage.",
                "OeV_mit_linie_342": "Der Weg nutzt weiterhin einen 342-Kurs, der vor 09 oder nach 15 Uhr startet.",
            },
            "einordnung": [
                ("Alle Anzahlen gelten fuer die zehnfach geklonte Bevoelkerung (volle Groesse); je zehn Klone "
                 "gehen auf dieselbe Person der Stichprobe zurueck." if args.volle_bevoelkerung
                 else "Alle Anzahlen gelten fuer die 10%-Stichprobe; keine Hochrechnung."),
                "Gruppen mit weniger als %d Wegen erhalten keine Zeitangaben." % MIN_GROUP,
                "Ein Lauf mit einem Zufallsstartwert: kleine Unterschiede koennen Zufall sein.",
                "Abgelehnte Fahrgaeste setzen ihren Tag im Modell nicht fort; in der Realitaet wuerden sie ausweichen.",
            ],
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError) as exc:
        print("Auswertung angehalten: " + str(exc), file=sys.stderr)
        raise SystemExit(1) from None


LINE = "92-342-j26-1"

if __name__ == "__main__":
    main()
