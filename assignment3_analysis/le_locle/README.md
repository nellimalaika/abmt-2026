# Le-Locle-Shuttle (Linie 342, 09:00–15:00): Skripte

ABMT 2026, Gruppe 1. Nellis Skripte für den On-Demand-Shuttle, der die Buslinie 342 in Le Locle
zwischen 09:00 und 15:00 ersetzt. Stand 10. Dezember 2026: 8 Plätze je Fahrzeug, 60 Iterationen,
10-%-Stichprobe.

Die Bewertung des Stands steht in [../docs/le_locle_review.md](../docs/le_locle_review.md).

## Was am 10. Dezember geändert wurde

| Datei | Änderung |
|---|---|
| `le_locle_fahrzeuge_und_halte.py` | 8 statt 6 und 18 Plätze (`SEATS`); Varianten `S1_8plaetze`, `S2_8plaetze`; `--java-home` |
| `le_locle_drt_integration.py` | Varianten wie oben (`NAMES`); neue Option `--iterations` (Standard 60, höchstens 60 wie B0); die Sperre «höchstens 2 Iterationen» im Java-Teil ist ersetzt; JDK auch über `JAVA_HOME` |
| `le_locle_342_zaehlung.py` | Standardvariante `S1_8plaetze`; `--shuttle-run-dir` ist Pflicht |
| `le_locle_modellpruefung.py` | Varianten wie oben; `--run-dir` ist Pflicht |
| `le_locle_feeder_diagnose.py` | `--variant`; liest die Ereignisse der letzten Iteration statt fest Iteration 2 |

Die übrigen vier Skripte sind unverändert. `le_locle_planung.py` darf nicht geändert werden:
`le_locle_betriebstest.py` prüft seine Prüfsumme.

Geprüft: Alle Skripte sind syntaktisch korrekt, der Java-Teil kompiliert gegen die Kurs-JAR, und der
Schritt `prepare` schreibt eine Konfiguration mit `lastIteration = 60`, die sich von der bisherigen nur
in Iterationszahl und Pfaden unterscheidet. Eine Simulation wurde mit dieser Fassung noch nicht
gerechnet.

## Ablauf auf dem Mac

Voraussetzung: der Ordner `S_fahrplan_20261207_214205_594912` (Fahrplan ohne die 72 Kurse) und
`B0_referenz_20261207_142709_329830` liegen unter `~/Desktop/ETH/Agentbased/le_locle_shuttle/`.

1. **Flotte und Halte neu schreiben** (Sekunden). Am Ende steht der neue Ordner `S_eingaben_<Zeitstempel>`.

   ```bash
   python3 le_locle_fahrzeuge_und_halte.py
   ```

2. **Kurzer Test mit 2 Iterationen** (etwa 3 Minuten), um die neue Fassung einmal ganz durchlaufen zu
   lassen.

   ```bash
   python3 le_locle_drt_integration.py --eingaben-dir <S_eingaben-Ordner> --iterations 2 --run-check S1_8plaetze
   ```

3. **Lauf mit 60 Iterationen, 1 Fahrzeug** (etwa 45 Minuten). Am Anfang steht der neue Ordner
   `S_integration_<Zeitstempel>`.

   ```bash
   python3 le_locle_drt_integration.py --eingaben-dir <S_eingaben-Ordner> --run-check S1_8plaetze
   ```

4. **Lauf mit 60 Iterationen, 2 Fahrzeuge** (etwa 45 Minuten), aus demselben Ordner.

   ```bash
   sh <S_integration-Ordner>/start_check_S2_8plaetze.sh
   ```

5. **Auswerten.**

   ```bash
   python3 le_locle_modellpruefung.py --run-dir <S_integration-Ordner>
   python3 le_locle_342_zaehlung.py --shuttle-run-dir <S_integration-Ordner> --variant S1_8plaetze
   ```

Die Ordner- und Dateinamen `output_check`, `config_check.xml` und `start_check_*.sh` stammen aus der
Erstintegration und gelten jetzt auch für die Läufe mit 60 Iterationen.

## Ergebnisse vom 10. Dezember

Die aggregierten Statistiken beider Läufe liegen in `ergebnisse_8plaetze_60it/`.
`le_locle_abbildung_nachfrage.py` zeichnet daraus Anfragen und bediente Fahrten je Iteration.
Die Auswertung steht in [../docs/le_locle_review.md](../docs/le_locle_review.md), Abschnitt 6.

`le_locle_gewinner_verlierer.py` (neu) vergleicht dieselben Wege in B0 und im Shuttle-Lauf: was aus den
früheren Fahrgästen der Linie 342 wird und womit die Shuttle-Wege vorher zurückgelegt wurden. Es liest
die Wege- und Etappentabellen lokal und gibt nur Anzahlen und Mittelwerte aus. Getestet an der
Kurs-Baseline und an einem künstlichen Shuttle-Lauf mit bekannten Änderungen.

```bash
python3 le_locle_gewinner_verlierer.py --shuttle-run-dir <S_integration-Ordner> --variant S2_8plaetze
```

`le_locle_ursachen_342.py` (neu) prüft für die früheren Fahrgäste der Linie 342, ob der Shuttle nach den
Gebietsregeln zulässig war (nur Shuttle, Zubringer, kein Angebot), und stellt das dem Verkehrsmittel im
Shuttle-Lauf gegenüber. Es braucht `le_locle_gewinner_verlierer.py` im selben Ordner.

```bash
python3 le_locle_ursachen_342.py --shuttle-run-dir <S_integration-Ordner> --variant S2_8plaetze
```

`le_locle_342_zaehlung.py` zählt eingereichte Anfragen seit dem 10. Dezember über das Ereignis
`DrtRequest submitted`; vorher stand dort fälschlich 0.

## Wartezeitregel (neu, 10. Dezember abends)

Das ÖV-Nutzenmodell bewertet die Wartezeit vor dem ersten Fahrzeug nicht, und die Abgangszeiten sind
fest. Nach dem Streichen der Linie 342 «wählen» deshalb einzelne Personen den ersten Kurs nach 15 Uhr
und warten bis zu drei Stunden (Review, Abschnitt 6.5). Die Option `--max-first-wait-min` schliesst
solche Verbindungen aus der Verkehrsmittelwahl aus:

- Betroffen sind die Verkehrsmittel `pt` und `le_locle_shuttle_pt`, wenn das erste Fahrzeug ein
  ÖV-Fahrzeug ist und später als die Grenze nach Ankunft an der Haltestelle abfährt.
- Ausgenommen sind Wege mit Grenz- oder Aussenaktivität, weil sie ihr Verkehrsmittel nicht wechseln
  dürfen.
- Die Regel greift nur, wenn eine Person neu wählt. In 60 Iterationen tun das rund 97 % mindestens
  einmal (Gewichte aus `StrategyWeightDecay`).
- Mit der Option entsteht zusätzlich `B0_wartezeitregel`: B0 mit derselben Regel, gleichem Fahrplan
  und gleichen Eingabeplänen. **Läufe mit Regel nur mit diesem B0 vergleichen.**

Empfohlene Grenze: 60 Minuten. In der Kurs-Baseline warten 83 von 7679 ÖV-Wegen (1,1 %) länger als
60 Minuten auf das erste Fahrzeug, bei 30 Minuten wären es 412 (5,4 %). Mit 60 Minuten bleibt ein
Stundentakt uneingeschränkt wählbar.

```bash
python3 le_locle_drt_integration.py --eingaben-dir <S_eingaben-Ordner> --max-first-wait-min 60 --run-check B0_wartezeitregel
```

```bash
sh <S_integration-Ordner>/start_check_S2_8plaetze.sh
```

```bash
python3 le_locle_gewinner_verlierer.py --b0-dir <S_integration-Ordner>/B0_wartezeitregel --shuttle-run-dir <S_integration-Ordner> --variant S2_8plaetze
```

Geprüft: Die Regel selbst an nachgebauten Verbindungen (12 Fälle), das Schreiben der drei
Konfigurationen und die Einbindung über Guice. Die B0-Konfiguration mit Regel unterscheidet sich von
der des bestehenden B0-Laufs nur durch die Regel und den Ausgabeordner. Ohne die Option entsteht
dieselbe Konfiguration wie bisher.

Nelli hat B0 mit Regel, S1 und S2 am 10. Dezember gerechnet (`S_integration_20261210_222057_383113`).
Die aggregierten Statistiken und die Ausgaben der Auswerteskripte liegen in
`ergebnisse_8plaetze_60it_wartezeitregel/`, die Auswertung steht im Review, Abschnitt 6.7.

## Was die Läufe aussagen

- **Nachfrage, Wartezeiten, Reisezeiten:** ja, mit Faktor 10 für die Stichprobe. Vergleich mit B0 nur für
  Iteration 60.
- **Flottengrösse und Sitzplätze:** nein. Ein Fahrzeug bedient in der Stichprobe ein Zehntel der
  Nachfrage; das lässt sich nicht linear umrechnen. Dafür braucht es Läufe mit der zehnfach geklonten
  Bevölkerung auf Piora.

## Läufe in voller Grösse auf Piora (vorbereitet am 11. Dezember)

B0 mit Wartezeitregel und der Shuttle mit 4, 6, 8 und 10 Fahrzeugen, mit der zehnfach geklonten
Bevölkerung, aufgebaut wie die Läufe für Entre-deux-Lacs. Ablauf, Änderungen und Tests stehen in
`docs/le_locle_piora.md`. `le_locle_piora_paket.py` baut das Paket für Piora, die Job-Dateien liegen in
`jobs/piora_le_locle/`. Auf dem Mac ändert sich nichts.

## Nicht ins Repository

Keine Ordner `B0_*`, `S_fahrplan_*`, `S_eingaben_*`, `S_integration_*`, keine Ereignis-, Plan- oder
Personendateien und nichts aus `neuchatel-data`. Ins Repository gehören nur die Skripte und diese Datei.
