# Übergabe an ChatGPT: ABMT 2026, Gruppe 1, Assignment 3 (Stand 14.12.2026, abends)

Diesen Text als Ganzes in einen neuen ChatGPT-Chat kopieren. Er fasst den Stand der Arbeit zusammen, damit
der Chat ohne den bisherigen Verlauf weiterarbeiten kann. Alle Zahlen stammen aus den Ergebnisdateien im
Repository (Branch `assignment3`, Ordner `assignment3_analysis/`); die Datei steht jeweils dabei.

---

## 0. Deine Rolle und Regeln

Du hilfst Nelli Reiff (zusammen mit Hatim Abdel Ghaffar, ETH-Kurs «Agent-Based Modelling in
Transportation», ABMT 2026, Gruppe 1) bei Präsentation und Bericht. Antworte auf Deutsch (Schweizer
Schreibweise mit «ss»), Folien und Bericht sind auf Englisch.

- **Keine Zahlen erfinden.** Jede Zahl muss aus diesem Text oder einer genannten Datei kommen. Fehlt eine
  Zahl, sag das und frag nach.
- **Datenschutz:** Die Simulation beruht auf synthetischen, aber aus Personendaten abgeleiteten Daten des
  Kantons Neuchâtel. Es dürfen keine Personendaten, individuellen Bewegungsprofile oder rohen MATSim-Events
  geteilt oder verlangt werden. Eigener Code und aggregierte Ergebnisse (Zählungen, Anteile, Mittelwerte)
  sind erlaubt.
- **Wissenschaftlich sauber:** Vorläufige Ergebnisse nicht als endgültige Schlüsse darstellen; Grenzen
  offen nennen; Kategorien definieren; Quellen angeben (Rückmeldung des Kursteams zu Task 1 und 2).
- **Ziel ist ein realistisches Bild, nicht ein gewünschtes Ergebnis** (Nelli, 14.12.): Parameter werden
  nicht so eingestellt, dass ein Zielwert herauskommt.

## 1. Aufgabe und Termine

- Kurs-Thema 2: On-demand vs. öffentlicher Verkehr, Kanton Neuchâtel. Auftrag (Task 3): schwach genutzte
  Linien und fehlende Verbindungen finden, Linien streichen oder anpassen, einen On-demand-Dienst
  vorschlagen (Flotte, Preis), bewerten (Reisezeit, Kosten), Empfehlungen geben.
- **Zwischenpräsentation: 15.12.2026.** Länge: Nelli plant 12 Minuten; in Hatims Sitzung steht in
  `docs/presentation_recap.md` «8 minutes». **Bitte mit Hatim klären.** Note: Präsentation 10%.
- **Bericht:** etwa 15.01.2027.

## 2. Die zwei Fälle

| | Fall 1: Ersetzen (Nelli) | Fall 2: Ergänzen (Hatim) |
|---|---|---|
| Ort | Le Locle, Buslinie 342 | Entre-deux-Lacs (Le Landeron, Cressier, Cornaux, Lignières, Enges, Wavre, Thielle) |
| Idee | 72 von 163 Kursen der schwachen Linie 342 zwischen 09:00 und 15:00 streichen, Shuttle stattdessen | Dörfer mit weniger als stündlichem Bus bekommen einen Shuttle, den ganzen Tag |
| Warum dieser Ort | Linie 342: 5,9 Einstiege pro Kurs über den Tag (961 auf 163 Kursen), 09–12 Uhr nur 2,6; nur für 20% ihrer Einstiege fährt eine andere Linie innert 20 min (`docs/le_locle_line_screening.md`) | 4'530 von 8'390 Einwohnern im Gebiet ohne offizielle ÖV-Güteklasse (ARE 2026); nur 5 von 28 Halten mindestens stündlich; 90% wohnen schon innert 500 m eines Halts, das Problem ist die Häufigkeit (`docs/shuttle_progress.md`) |
| Shuttle | 26 Halte, 2 Kleinbusse à 8 Plätze, max. 10 min Wartezeit, 09:00–15:00 | 33 Halte (28 bestehend, 5 neu; 99% der Einwohner innert 500 m), 2 Kleinbusse à 8 Plätze, max. 15 min Wartezeit, 05:00–00:30 |
| Beide | Shuttle allein oder Shuttle + Zug; normaler ÖV-Tarif (Zonen) | |

## 3. Modell

- MATSim mit eqasim (Szenario Schweiz/Neuchâtel, Dib et al. 2026), diskrete Moduswahl (Auto, Mitfahrt,
  ÖV, Velo, zu Fuss, Shuttle, Shuttle + Zug). 10%-Stichprobe, jede Person zehnmal geklont, 60 Iterationen,
  gerechnet auf dem Piora-Cluster der ETH (startet nur Hatim).
- Jedes Ergebnis vergleicht dieselben Wege mit einem Referenzlauf ohne Shuttle (`comb_ref`). «Schneller»
  oder «langsamer» heisst: Tür-zu-Tür-Zeit ändert sich um mindestens 2 Minuten (eigene Konvention).
- **Shuttle-Konstante −2,25** (Nutzen pro Shuttle-Fahrt, sonst wie ÖV bewertet). Kalibriert auf die
  beobachtete Nachfrage echter Zusatzdienste: rund 10 Anfragen am Tag pro 1'000 Einwohner (EBuxi 9–12,
  Kelheim 9,4, PubliCar Appenzell 3,6–4,6). Bei Konstante 0 wären es rund 100 (`docs/shuttle_calibration.md`).
- Kostenansätze: Shuttle CHF 60 pro Fahrzeugstunde (CHF 35 mit Freiwilligen); Bus CHF 12,1 pro Bus-km
  (transN 2023), tiefe Variante CHF 7 (`docs/bus_cost_rate.md`).

## 4. Hauptergebnisse (Hauptlauf `comb_c-2.25_e2_l2_w`, 2 + 2 Fahrzeuge)

Quelle: `combined/results_rerun_window.md`, Abschnitt 6; Tabellen in `combined/results/main_e2_l2_w/`
(nicht im Repository, lokal erzeugt).

**Le Locle (Ersetzen)**
- 65,5 Anfragen am Tag (10,1 pro 1'000 Einwohner), 0% abgewiesen, Wartezeit im Mittel 3,7 min.
- Die 263 Wege, die ihren Bus verloren: 132 schneller, 47 gleich, 84 langsamer, keiner fällt aus.
  - Andere Buslinien 114 (im Mittel +11,4 min), Mitfahrt im Auto 71 (−28 min), Auto 25, zu Fuss 26,
    Shuttle allein 11, Shuttle + Zug 9, 7 warten auf Linie 342 nach 15 Uhr (Modellartefakt).
  - **96 der 132 schnelleren Wege sind Autofahrten**, eine Möglichkeit, die die Leute schon vorher hatten
    (Nellis Einwand: kein Gewinn durch den Shuttle).
  - Nur 7,6% der früheren 342-Wege nutzen den Shuttle.
- Kosten: Shuttle CHF 750 am Tag (CHF 11,5 je Fahrt); gestrichene Buskurse CHF 2'493; **Ersparnis netto
  CHF 1'743 am Tag** (tiefer Busansatz: CHF 692).

**Entre-deux-Lacs (Ergänzen)**
- 83,9 Anfragen am Tag (9,7 pro 1'000), 3,2% abgewiesen, Wartezeit im Mittel 4,5 min; 47 Wege nur
  Shuttle, 32 Shuttle + Zug.
- 76 Wege haben den Shuttle als neue Möglichkeit genutzt: 11 schneller, 4 gleich, 61 langsamer. Davon
  49 frühere Mitfahrer (im Median 20 min, im Mittel 41 min langsamer) und 23 frühere Fussgänger.
  Realismus-Frage: Dass Mitfahrer auf einen deutlich langsameren Shuttle wechseln, ist eine Eigenschaft der
  Moduswahl im Modell; als Grenze nennen, nicht als «Unabhängigkeit» deuten.
- Kosten: CHF 2'340 am Tag (CHF 28,8 je Fahrt), mit Freiwilligen CHF 1'365.

**Kosten nicht verrechnen** (Nelli, 14.12.): Das in Le Locle gesparte und im Entre-deux-Lacs ausgegebene
Geld ist kein gemeinsamer Topf. Die Kosten werden je Fall getrennt berichtet, keine Nettosumme beider
Dienste als Hauptaussage.

## 5. Zusätzliche Läufe

- **Linie 108 in Neuchâtel ersetzt** (`combined/results_line108.md`): 267 betroffene Wege, nur 2 nehmen
  den Shuttle, 232 andere Linien (vor allem 101); kaum Verlust (Median +0,6 min); Ersparnis netto CHF 1'530
  am Tag. Grund: für 88% der Einstiege fährt eine andere Linie innert 20 min.
- **Shuttle in den Städten Neuchâtel und La Chaux-de-Fonds** als Zusatzangebot, 12 Fahrzeuge je Stadt,
  keine Linie gestrichen (`combined/results_cities.md`): 698 und 623 Anfragen am Tag (24,4 und 21,2 pro
  1'000), 7–10% abgewiesen; 9 von 10 Nutzern kommen vom ÖV oder vom Mitfahren, 71–76% ihrer Wege werden
  langsamer; CHF 4'500 am Tag je Stadt.
- **Eigene Konstante −1,3 für Le Locle** (`combined/results_lelocle_constant.md`): 4, 5, 6 Fahrzeuge.
  −1,3 wurde so gewählt, dass etwa 20% der früheren Fahrgäste den Shuttle nutzen (Mokumflex Amsterdam,
  zweite Lesart). **Das ist deshalb eine obere Grenze, kein realistischerer Wert.**
  - 18% der früheren Wege im Shuttle (statt 7,6%); 162–167 Anfragen am Tag (25 pro 1'000, mehr als
    doppelt so viel wie jeder echte Dienst); Fahrten pro früherem Einstieg 0,60 (Mokumflex 0,20).
  - 4 Fahrzeuge reichen (1,2% abgewiesen); Ersparnis in Le Locle sinkt auf CHF 993 am Tag.
  - **Die früheren Fahrgäste gewinnen auch hier kaum:** 123 schneller, 60 gleich, 80 langsamer.
  - Belastbar, weil mit beiden Konstanten gleich: die früheren Fahrgäste gewinnen nicht; die schnelleren
    Wege sind Autofahrten; neue Nutzer werden meist langsamer. Unsicher: 8–18% Nutzung, 2 oder 4
    Fahrzeuge, Ersparnis CHF 1'000–1'750 am Tag.

## 6. Grenzen des Modells

- Kein Shuttle + Bus (nur Shuttle + Zug): 150 der 263 früheren 342-Wege nutzten noch eine andere Linie und
  können den Shuttle kaum nutzen. Wahrscheinlich die grösste Verzerrung.
- Keine neuen Wege, nur Wechsel von Verkehrsmittel und Route.
- Konstante auf Zusatzdienste kalibriert, nicht auf Ersatzdienste.
- Modellbevölkerung rund 20% unter den offiziellen Zahlen (142'370 statt 177'292 im Kanton).
- Shuttle-Halte nur bis 500 m Luftlinie (Entre-deux-Lacs 550 m) erreichbar; im ganzen Modell gehen 5% der
  ÖV-Wege weiter als 500 m zur Haltestelle (Nelli hat entschieden, die 500 m zu belassen).
- 7 Wege warten in Le Locle auf die erste Linie 342 nach 15 Uhr (Modellartefakt).
- Im Entre-deux-Lacs schliessen Einwohner 12–18 Wege am Tag weniger ab als in der Referenz (offen).

## 7. Offene Entscheide (Liste: `docs/nelli_aenderungsvorschlaege.md`)

1. Gewinner/Verlierer: Wer auf ein schon vorher verfügbares Verkehrsmittel ausweicht, ist kein Gewinner
   (Punkt 1, im Auswertungsskript noch nicht umgesetzt).
2. Haltezeit des Shuttles 45 s statt 60 s (Punkt 2, offen, keine Quelle für 45 s).
3. Weitere Läufe: Linie 341 oder 342 nur 09–12 Uhr, Linien 341 + 342 zusammen (Punkte 3–5, nicht gerechnet).
4. Konstante: −2,25 bleibt Hauptfall, −1,3 als obere Grenze (Punkt 12, Vorschlag, noch nicht bestätigt).
5. Kosten getrennt je Fall (Punkt 13).
6. Frage ans Kursteam (Grace, Milos): Darf ein Shuttle, der einen Bus ersetzt, eine eigene Konstante haben?

## 8. Präsentation (Stand Nelli, 14.12.)

Datei: `presentation/slides/ABMT_Gruppe1_Praesentation.pptx` (Nellis Fassung, 14 Folien, Stil der
NumCS-Übungsstunden: Papierhintergrund, Cambria-Titel, Morph-Übergänge; Titel- und Schlussfolie in
EB Garamond). Nelli hat die Kostenfolie (Wasserfall) entfernt.

Folien: 1 Titel · 2 Aufgabe und Region · 3 Wie wir die Orte gewählt haben · 4 Modell · 5 Ersetzen: Linie
342 · 6–7 Wohin gehen die 263 Wege · 8 Ergänzen: Entre-deux-Lacs · 9 Wer nutzt den Shuttle dort ·
10 Grenzen und Fazit · 11 Questions · 12–14 Backup (Linie 108, Städte, Konstante).

**Noch zu korrigieren in Nellis Fassung:**
- Folie 2: Leitfrage «Can the money saved by replacing pay for filling?» passt nicht mehr (kein
  gemeinsamer Topf). Vorschlag: nach Nutzen und Kosten je Fall fragen.
- Folie 10: «Filling a gap costs CHF 29 per ride and needs the saving or volunteers» → ohne «the saving»;
  «saves CHF 1,743 a day» → «CHF 1,000–1,750 a day» (Spanne mit der Konstante); «Constant calibrated on
  add-on feeder services» → mit dem Satz zur oberen Grenze −1,3.
- Folie 14 (Backup Konstante): Zeile −1,3 zeigt noch «runs prepared / ≈ 20% (target)» → «25.9 (Le Locle),
  18%, upper bound»; Mokumflex-Zeile um «0.60 at −1.3» ergänzen.
- Seitenzahlen sind fester Text: nach dem Löschen stimmen sie ab Folie 10 nicht mehr (zeigen 12–16).
- Morph-Fehler: Auf Folie 9 und 10 liegen noch die Objekte der gelöschten Kostenfolie ausserhalb des
  sichtbaren Bereichs; beim Übergang 9 → 10 fliegt der Wasserfall quer über den Bildschirm. Die Objekte mit
  Namen `!!w9_…`, `!!c9_…`, `!!b9…`, `!!T9` auf diesen beiden Folien löschen (Auswahlbereich in PowerPoint).
- Sprechernotizen 2, 10 und 14 erwähnen noch die Verrechnung bzw. «runs prepared».
- Kosten zeigen jetzt nirgends mehr in den Hauptfolien: allenfalls je Fall eine Zahl ergänzen (Le Locle
  spart CHF 1'743 am Tag; Entre-deux-Lacs kostet CHF 2'340, CHF 29 je Fahrt).

## 9. Wichtige Dateien im Repository (`assignment3_analysis/`)

| Datei | Inhalt |
|---|---|
| `docs/README.md` | Übersicht aller Dokumente |
| `docs/findings_so_far.md`, `docs/gap_analysis.md` | Problemanalyse (Task 1/2): Lücken, Güteklassen |
| `docs/le_locle_line_screening.md` | Linien-Screening Le Locle und Kanton |
| `docs/shuttle_progress.md`, `docs/shuttle_calibration.md` | Entre-deux-Lacs: Halte, Kalibrierung der Konstante |
| `docs/consolidation_nelli_hatim.md`, `docs/combined_runs.md` | Zusammenführung beider Fälle, Läufe, Entscheide |
| `docs/bus_cost_rate.md` | Kostenansätze Bus und Shuttle |
| `combined/results_first_batch.md`, `results_second_batch.md`, `results_rerun_window.md` | Ergebnisse der kombinierten Läufe (Hauptlauf: rerun_window, Abschnitt 6) |
| `combined/results_line108.md`, `results_cities.md`, `results_lelocle_constant.md` | Zusatzläufe |
| `docs/shuttle_potential.md`, `docs/city_potential_run.md`, `docs/line108_run.md`, `docs/lelocle_constant_run.md` | Begründung und Aufbau der Zusatzläufe |
| `docs/nelli_aenderungsvorschlaege.md` | Nellis Korrekturen und Vorschläge mit Stand |
| `docs/presentation_recap.md` | Hatims Rückblick und Ablauf für die Präsentation |
| `combined/*.py`, `investigations/*.py` | Auswertungsskripte (nur Zählungen und Anteile als Ausgabe) |
| `presentation/` | Folien und Skripte für Folien und Animation |

## 10. Literatur und Quellen (bisher verwendet)

- Dib et al. (2026): eqasim-Szenario Schweiz (genaue Angabe in `docs/findings_so_far.md`).
- Coutinho et al. (2020): Mokumflex, Amsterdam (15,9 Fahrgäste am Tag statt 78,1 im Bus).
- ARE (2022, 2026): ÖV-Güteklassen, Berechnungsmethodik und Ausgabe 2026.
- Bischoff et al. (2018): Haltezeit 60 s (Cottbus).
- transN (2023): Kosten Strassensparte; BAV-Benchmarking 2021 (`docs/bus_cost_rate.md`).
- EBuxi Herzogenbuchsee, DRT Kelheim, PubliCar Appenzell: Nachfragewerte (`docs/shuttle_calibration.md`).
