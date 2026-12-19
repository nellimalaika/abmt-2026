# Le-Locle-Shuttle (Linie 342): Prüfung des Übergabestands

Stand 10. Dezember 2026. Geprüft wurde Nellis Übergabe-ZIP
`ABMT_Assignment3_Claude_20261210_161629.zip` (136 Dateien): die Referenz B0, die vier
Integrationsläufe, `LeLocleShuttle.java`, `CheckShuttleInputs.java` und neun Python-Skripte. Das ZIP
enthält keine Personendaten (nur Code, Konfigurationen und aggregierte Statistiken).

Zum Vergleich gelesen: der öffentliche Fahrplan und die aggregierten Fahrgastzählungen der
Kurs-Baseline (`scenario_inputs/`), der eqasim-Kurscode und Hatims Task-3-Dokumente in diesem Ordner.

**Nachtrag vom Abend des 10. Dezember:** Die Läufe mit 8 Plätzen und 60 Iterationen sind gerechnet.
Die Ergebnisse stehen in Abschnitt 6; die Abschnitte 1 bis 5 beschreiben den Stand davor.

## 1. Kurzfassung

- **Die Technik steht.** Shuttle und Zubringer (Shuttle + Zug) laufen in MATSim/eqasim, die Referenz B0
  ist stabil, und alle Kalibrierungsmodule waren wirkungslos geschaltet.
- **Die dokumentierten Zahlen stimmen.** 72 Kurse, 612 Haltestellenankünfte und 25 Einstiege sind
  nachgerechnet, die Shuttle-Kennzahlen ebenfalls (mit einer Korrektur der Tabelle, Abschnitt 2).
- **Ein Policy-Ergebnis gibt es noch nicht.** Zwei Iterationen zeigen die Einschwingphase: Erst etwa 31 %
  der Agenten haben ihre Verkehrsmittel neu gewählt. Die 13 Anfragen sind deshalb eine Untergrenze.
- **Wichtigster offener Punkt: zwei Studiengebiete.** Hatim hat parallel einen Shuttle für das
  Entre-deux-Lacs gebaut und in voller Grösse gerechnet. Die Gruppe muss entscheiden, wie beide Arbeiten
  in eine Präsentation passen (Abschnitt 3.1).
- **Flottengrösse und Sitzplätze lassen sich mit der 10-%-Stichprobe nicht bestimmen.** Dafür braucht es
  die zehnfach geklonte Bevölkerung, wie in Hatims Läufen (Abschnitt 3.3).
- **8 Sitzplätze sind die richtige Wahl,** ändern an den bisherigen Ergebnissen aber nichts: Kein Fahrzeug
  hatte je mehr als einen Fahrgast an Bord (Abschnitt 4).

## 2. Was nachgeprüft wurde

| Aussage in der Übergabe | Ergebnis | Quelle der Prüfung |
|---|---|---|
| 72 Buskurse der Linie 342 zwischen 09:00 und 15:00 | stimmt | Fahrplan: Abfahrten mit Start 09:00–15:00 |
| 612 Haltestellenankünfte | stimmt | Fahrplan: Halte dieser 72 Kurse |
| 25 Fahrgasteinstiege | stimmt (10-%-Stichprobe, also etwa 250 real) | Fahrgastzählung der Kurs-Baseline, die B0 fortsetzt |
| B0 über 60 Iterationen, Kalibrierung aus | stimmt | `output_config.xml`, `modestats.csv` |
| S1: 12 bedient, 1 abgelehnt, 2,38 min Wartezeit, 20,73 km | stimmt | `drt_customer_stats`, `drt_vehicle_stats`, Iteration 2 |
| S2: 12 bedient, 1 abgelehnt, 2,12 min Wartezeit, 18,97 km | stimmt für 2 Fahrzeuge mit 18 Plätzen | wie oben |
| «S1 = 1 Fahrzeug, 6 Plätze; S2 = 2 Fahrzeuge, 18 Plätze» | ungenau | Es gibt vier Läufe: 1 oder 2 Fahrzeuge, je mit 6 und mit 18 Plätzen |
| «Java-Code von eqasim angepasst» | ungenau | `LeLocleShuttle.java` ist eine eigenständige Erweiterung; der Kurscode bleibt unverändert |
| «Neun ausgewählte Bedienhaltestellen» | gilt nicht für die MATSim-Läufe | Die Skripte übernehmen alle Halte der 72 gestrichenen Kurse: 33 Haltestellen-IDs an 26 Orten (Abschnitt 3.4) |

**Die vier Läufe, Iteration 2:**

| | 1 Fzg., 6 Plätze | 1 Fzg., 18 Plätze | 2 Fzg., 6 Plätze | 2 Fzg., 18 Plätze |
|---|---|---|---|---|
| Bediente Fahrten | 12 | 12 | 12 | 12 |
| Abgelehnte Anfragen | 1 | 1 | 1 | 1 |
| Mittlere Wartezeit | 2,38 min | 2,38 min | 2,09 min | 2,12 min |
| Mittlere Fahrzeit im Fahrzeug | 1,79 min | 1,79 min | 1,84 min | 1,81 min |
| Mittlere Fahrtweite | 801 m | 801 m | 801 m | 801 m |
| Fahrzeugkilometer | 20,73 | 20,73 | 18,97 | 18,97 |
| Leerkilometer-Anteil | 54 % | 54 % | 49 % | 49 % |
| Geteilte Fahrten | 0 | 0 | 0 | 0 |
| Höchste Besetzung | 1 | 1 | 1 | 1 |

Die Sitzplatzzahl hat keinen Einfluss: Die Läufe mit 6 und 18 Plätzen sind bei einem Fahrzeug bis auf die
letzte Stelle gleich. Von den 13 Wegen sind 4 reine Shuttle-Wege und 9 Shuttle + Zug.

**B0 ist eine gültige Referenz.** B0 startet mit den Verkehrsmittelanteilen der Kurs-Baseline und hält sie
über 60 Iterationen:

| Anteil an allen Wegen | Kurs-Baseline, Iteration 60 | B0, Iteration 0 | B0, Iteration 60 |
|---|---|---|---|
| Auto (Fahrer) | 43,84 % | 43,84 % | 43,83 % |
| Auto (Mitfahrer) | 10,76 % | 10,76 % | 10,79 % |
| ÖV | 8,07 % | 8,07 % | 8,09 % |
| Velo | 1,59 % | 1,59 % | 1,59 % |
| Zu Fuss (inkl. `remote_walk`) | 17,84 % | 17,84 % | 17,81 % |

**Kalibrierung: aus, trotz «activate = true» in der Ausgabe.** In `output_config.xml` stehen die vier
Untergruppen von `eqasim:networkCalibration` auf `true`, obwohl die Eingabe `false` setzt. Ursache ist der
Parameter `objective`: Er überschreibt beim Einlesen die Anzeige der Untergruppen. Wirksam ist nur der
Schalter des Moduls selbst, und der steht auf `false`; der Kurscode installiert dann keine einzige
Kalibrierungskomponente (`NetworkCalibrationModule`, Zeile 66). `eqasim:alphaCalibration` und
`eqasim:calibration` stehen ebenfalls auf `false`. Für den Bericht reicht der Satz: «Alle
Kalibrierungsmodule waren deaktiviert.»

## 3. Offene Punkte, nach Gewicht

### 3.1 Zwei Studiengebiete in einer Gruppe

Hatim hat vom 7. bis 10. Dezember einen Shuttle für das **Entre-deux-Lacs** gebaut (Le Landeron, Cressier,
Cornaux, Lignières, Wavre, Thielle, Enges): 33 Haltestellen, 8-Plätzer, 05:00 bis 00:30. Dazu gibt es fünf
Hauptläufe auf Piora in voller Grösse über 60 Iterationen (Referenz und 2, 4, 6, 8 Fahrzeuge), sechs
Kalibrierungsläufe für eine Shuttle-Konstante und fertige Auswertungen
([shuttle_main_runs.md](shuttle_main_runs.md), [shuttle_calibration.md](shuttle_calibration.md)).

Der ganze Ordner `assignment3_analysis/` ist im Team-Repository **nicht eingecheckt**. Über GitHub ist
davon nichts sichtbar.

Die beiden Arbeiten beantworten verschiedene Teile der Aufgabe:

| | Le Locle (Nelli) | Entre-deux-Lacs (Hatim) |
|---|---|---|
| Problem | Schwach genutzte Linie (zu viel Angebot) | Fehlende Verbindungen (zu wenig Angebot) |
| Eingriff | Linie 342 von 09:00 bis 15:00 gestrichen, Shuttle als Ersatz | Shuttle zusätzlich; keine Linie gestrichen |
| Aufgabenpunkt «Remove/adjust lines» | erfüllt | nicht erfüllt |
| Stand | 2 Iterationen, 10-%-Stichprobe, Mac | 60 Iterationen, volle Grösse, Piora |
| Flottengrösse | noch nicht bestimmbar | 6 Fahrzeuge (vor der Kalibrierung) |
| Shuttle-Wahl im Modell | ÖV-Nutzen mit den schlechtesten zugesagten Zeiten | ÖV-Nutzen mit erwarteten Zeiten und kalibrierter Konstante |

Beides zusammen deckt die Aufgabe besser ab als jedes für sich: ein Fall «ersetzen», ein Fall «ergänzen».
Das geht aber nur, wenn Le Locle bis zum 15. Dezember belastbare Läufe hat. Diese Entscheidung liegt bei
euch beiden.

### 3.2 Zwei Iterationen sind kein Ergebnis

- In den Iterationen 1 bis 5 wählen je 17 % der Agenten neu (`StrategyWeightDecay`). Nach zwei Runden
  haben etwa 31 % neu gewählt.
- Die Anfragen wachsen entsprechend: 8 nach Iteration 1, 13 nach Iteration 2.
- **Grobe Hochrechnung:** Im eingeschwungenen Zustand sind etwa 40 bis 47 Anfragen in der Stichprobe zu
  erwarten, also 400 bis 470 pro Tag in 6 Stunden in voller Grösse. Der Bus hatte im gleichen Zeitfenster
  250 Einstiege. Das ist eine Schätzung aus zwei Punkten, kein Resultat.
- Auch B0 bewegt sich in den ersten Iterationen (Velo 1,59 % → 1,53 % → zurück auf 1,59 %). Vergleiche
  zwischen B0 und Shuttle gelten nur für die gleiche, späte Iteration.
- `LeLocleShuttle.java` verweigert Läufe mit mehr als 2 Iterationen (Zeile 613) und `prepare` setzt die
  letzte Iteration fest auf 2 (Zeile 602). Für die Policy-Läufe müssen beide Stellen geändert werden, und
  zwar im Java-Text innerhalb von `le_locle_drt_integration.py` (Abschnitt 3.8).
- Laufzeit: etwa 40 Sekunden pro Iteration auf dem Mac. 60 Iterationen der 10-%-Stichprobe dauern rund
  45 Minuten pro Lauf.

### 3.3 Die 10-%-Stichprobe taugt nicht für Flotte und Sitzplätze

- Ein Agent steht für zehn Personen, belegt im Shuttle aber einen Sitz. Ein Fahrzeug bedient in der
  Stichprobe ein Zehntel der Nachfrage.
- Die nötige Flotte wächst nicht linear mit der Nachfrage, weil bei dichterer Nachfrage mehr Fahrten
  geteilt werden. «1 Fahrzeug genügt» aus der Stichprobe lässt sich deshalb nicht auf die Realität
  umrechnen.
- Bei 400 bis 470 realen Fahrten in 6 Stunden (65 bis 80 pro Stunde) und rund 13 ungeteilten Fahrten pro
  Fahrzeug und Stunde wären ungefähr 3 bis 6 Fahrzeuge nötig. Auch das ist eine Schätzung.
- **Lösung, die es schon gibt:** Hatims `RunCloneAgents` klont die Bevölkerung zehnfach; so hat es das
  Kursteam am 8./9. Dezember empfohlen. Solche Läufe brauchen 57 bis 76 GB Arbeitsspeicher und 2 bis
  3,5 Stunden, also Piora statt Mac.
- Die 10-%-Läufe bleiben nützlich für die Nachfrage (mal 10) und für Reisezeitvergleiche.

### 3.4 Haltestellen und Anschlüsse: wer gewinnt, wer verliert

- **Der Shuttle bedient alle Halte der gestrichenen Kurse, nicht neun.** Linie 342 fährt im Zeitfenster
  26 Haltestellen auf zwei Ästen an (Communal und Chemin des Dolines), je Ast und Richtung alle
  20 Minuten. Im Fahrplan sind das 33 Haltestellen-IDs auf 30 Strassenabschnitten.
  `le_locle_planung.py` übernimmt genau diese Liste, und `le_locle_drt_integration.py` schreibt «Zugang
  zu den 33 Halten» in die Hinweise. Die Haltedatei selbst (`drt_halte_2561823.xml`) liegt nicht im ZIP;
  sie würde die Zahl endgültig bestätigen.
- Die «neun Bedienhaltestellen» und «81 Haltestellenpaare» der Übergabe stammen vermutlich aus einem
  früheren Stand des getrennten Routingmodells. Im Bericht muss klar sein, welche Zahl zu welchem Modell
  gehört.
- **Wer den Shuttle wählen darf:** wer höchstens 500 m Luftlinie von einem Shuttle-Halt startet oder
  ankommt. Das sind nicht nur frühere 342-Fahrgäste, sondern alle Wege in diesem Umkreis. Le Locle liegt am
  Hang; 500 m Luftlinie können deutlich mehr Fussweg sein.
- **Shuttle + ÖV ist nur mit einem Zug erlaubt** (`ScopeConstraint`, Zeilen 183–189). Wer bisher von der
  342 auf einen Bus umstieg (360, 361, 341), hat keine kombinierte Shuttle-Alternative. Das ist die
  absehbare Verlierergruppe.
- In der Baseline steigen im Zeitfenster 10 der 25 Fahrgäste an «Hôtel-de-Ville» aus und 7 an
  «gare/centre ville» ein: Die Linie dient vor allem dem Weg ins Zentrum und zum Bahnhof.
- **Kurse am Fensterrand:** Gestrichen wird nach Abfahrt am ersten Halt (09:00 bis 14:59). Kurse mit Start
  vor 09:00 fahren weiter, Kurse mit Start um 14:55 fehlen auch nach 15:00. Der Shuttle nimmt Buchungen
  bis 15:00 an.

### 3.5 Annahmen, die im Bericht stehen müssen

| Annahme | Wert | Bemerkung |
|---|---|---|
| Betrieb | 09:00–15:15, Buchung bis 15:00 | passt zum gestrichenen Fahrplanfenster |
| Zugesagte Wartezeit | höchstens 10 min | sonst Ablehnung |
| Zugesagte Fahrzeit | direkte Fahrzeit + 5 min | erlaubt geteilte Fahrten |
| Haltezeit | 15 s | knapp für Ein- und Aussteigen; Hatim rechnet mit 60 s |
| Umsteigepuffer am Bahnhof | 5 min | keine Anschlussgarantie |
| Verkehrsmittelwahl | ÖV-Nutzenfunktion mit den **schlechtesten** zugesagten Zeiten (10 min warten, direkte Fahrzeit + 5 min) | vorsichtig; beobachtet wurden 2,4 min Warten und 1,8 min Fahrt |
| Tarif | normaler ÖV-Tarif über die Zonen der Shuttle-Halte | gut gelöst: gemeinsame Berechnung mit dem Zugbillett |
| Shuttle-Konstante | keine | Buchungshürde nicht abgebildet; Hatim kalibriert auf etwa −2,4 |

- **Abgelehnte Fahrgäste verschwinden.** MATSim bricht einen Agenten nach einer abgelehnten Anfrage für
  den Rest des Tages ab; zwei bis drei Wege fehlen dann in der Statistik (Befund aus Hatims Läufen). Bei
  einer Ablehnung fällt das nicht auf, bei vielen verfälscht es den Modal Split.
- **Die eine Ablehnung bleibt auch mit zwei Fahrzeugen.** Sie ist also kein Kapazitätsproblem. Wahrscheinlich
  liegt die Anfrage am Rand der Betriebszeit oder verletzt die Zusage auch bei freiem Fahrzeug. Die
  Ablehnungsdatei des Laufs zeigt den Grund.

### 3.6 Vergleichbarkeit von B0 und Shuttle-Läufen

- **Gleich:** Startpläne, Netz, Kalibrierungsschalter, Parameter, Zufallszahl-Startwert.
- **Unterschied 1:** Der Shuttle-Lauf löscht vor dem Start alle ÖV-Routen und berechnet sie neu (Zeilen
  619–621). Das ist nötig, weil die 342-Kurse fehlen. B0 behält die alten Routen. Der Effekt ist klein
  (5 ÖV-Wege in Iteration 0).
- **Unterschied 2:** Der Shuttle-Lauf ordnet Wege mit einem eigenen Hauptverkehrsmittel-Schema zu. In
  Iteration 0 zählt er 63 Wege als `remote_walk`, die B0 als `walk` zählt. Für Vergleiche `walk` und
  `remote_walk` zusammenzählen.
- **Sauberste Lösung:** B0 mit derselben Klasse und denselben Schritten noch einmal rechnen, nur ohne
  Shuttle und mit vollem Fahrplan.

### 3.7 Kleine Datenbasis

- 25 Einstiege in der Stichprobe schwanken zufällig um etwa ±5. Aussagen über einzelne Haltestellen oder
  Personengruppen tragen damit nicht.
- Das Zeitfenster 09:00–15:00 enthält 25 der 93 Tageseinstiege der Linie. Die stärksten Stunden liegen
  ausserhalb (17 Uhr: 16 Einstiege).
- Im Zeitfenster fahren die 72 Kurse zusammen etwa 10 Fahrzeugstunden, also rund 2 Busse im Umlauf
  (eigene Rechnung aus dem Fahrplan). Dagegen ist die Shuttle-Flotte zu rechnen.

### 3.8 Code und Skripte

- **Java:** sauber gekapselt, viele Prüfungen mit klaren Fehlermeldungen, keine Änderung am Kurscode.
  `technicalOnly` wird gesetzt, aber nirgends ausgewertet.
- **Die Java-Klasse steckt als Text in `le_locle_drt_integration.py`** (Zeilen 26–669). Änderungen gehören
  dorthin, nicht in die erzeugte `LeLocleShuttle.java`. Die Iterationssperre steht dort in den Zeilen 627
  und 638.
- **Die Skripte sichern sich gut ab:** Prüfsummen für alle Eingaben, kein Überschreiben früherer
  Ergebnisse, keine Hochrechnung der Stichprobe, keine Datenübertragung ins Netz.
- **Feste Variantennamen:** `le_locle_drt_integration.py` (Zeilen 24 und 713) und
  `le_locle_modellpruefung.py` (Zeile 20) verlangen genau die vier Varianten mit 6 und 18 Plätzen. Eine
  neue Variante bricht ohne Anpassung ab (Abschnitt 4).
- **Der Betriebstest rechnet mit 4 Plätzen** (`le_locle_betriebstest.py`, Zeile 466), die MATSim-Läufe mit
  6 und 18. Die Ergebnisse des getrennten Routingmodells sind deshalb nicht mit den MATSim-Läufen
  vergleichbar.
- **Nur auf dem Mac lauffähig:** Drei Skripte suchen das JDK mit `/usr/libexec/java_home -v 25`. Für Piora
  (Linux, Java 21) braucht es `--java-home` oder eine Anpassung.
- **Kein Skript für B0:** `le_locle_basis_prueflauf.py` erzeugt nur einen Prüflauf mit 0 Iterationen. Wie
  `B0_referenz` gestartet wurde, steht in keinem der neun Skripte.
- **Die Zählung misst nicht «was der Shuttle ersetzt».** `le_locle_342_zaehlung.py` zählt nach Zeitpunkt
  des Ereignisses, gestrichen wird nach Abfahrt am ersten Halt. Kurse mit Start vor 09:00 zählen in B0
  mit, fahren im Shuttle-Lauf aber weiter. Das Skript weist selbst darauf hin.

## 4. Umstellung auf 8 Sitzplätze

- **Begründung trägt.** 8-Plätzer sind der übliche Fahrzeugtyp solcher Dienste; Hatims Entwurf nutzt
  dieselbe Grösse (Quelle dort: Mokumflex, Coutinho et al. 2020). Beide Fälle wären damit einheitlich.
- **Wirkung heute: keine.** Die höchste Besetzung war 1, die Läufe mit 6 und 18 Plätzen sind gleich.
- **Wirkung später:** Erst in voller Grösse (geklonte Bevölkerung) kann die Sitzplatzzahl binden. In der
  10-%-Stichprobe entspricht ein 8-Plätzer rechnerisch 80 Plätzen.
- **Umgesetzt am 10. Dezember:** Die angepassten Skripte (8 Plätze, 60 Iterationen) liegen in
  [../le_locle/](../le_locle/README.md). Die Tabelle unten zeigt den Stand davor.
- **Umsetzung:** Die Sitzplatzzahl steht als `capacity` in den Flottendateien. Eine Flottendatei von Hand
  zu ändern geht nicht, weil die Integration ihre Prüfsumme vergleicht. Anzupassen sind:

  | Datei | Zeile | Heute | Neu |
  |---|---|---|---|
  | `le_locle_fahrzeuge_und_halte.py` | 172 | `for capacity in (6, 18):` | `for capacity in (8,):` |
  | `le_locle_drt_integration.py` | 24 | `NAMES = ("S1_6plaetze", "S2_6plaetze", "S1_18plaetze", "S2_18plaetze")` | `NAMES = ("S1_8plaetze", "S2_8plaetze")` |
  | `le_locle_modellpruefung.py` | 20 | `VARIANTS = (...)` wie oben | `VARIANTS = ("S1_8plaetze", "S2_8plaetze")` |
  | `le_locle_342_zaehlung.py` | 281 | `default="S1_6plaetze"` | `default="S1_8plaetze"` |
  | `le_locle_feeder_diagnose.py` | 153 | `"S1_6plaetze"` | `"S1_8plaetze"` |

  Danach die Kette neu laufen lassen: Flotte und Halte, Integration, Läufe.
- **Betriebstest:** Wenn das getrennte Routingmodell weiter gezeigt wird, dort ebenfalls 8 statt 4 Plätze
  setzen (`--capacity 8`).

## 5. Vorschlag für die nächsten Schritte

1. Mit Hatim klären, ob Le Locle und Entre-deux-Lacs beide in die Präsentation kommen.
2. Iterationssperre entfernen und B0 sowie den Shuttle mit 8 Plätzen über 60 Iterationen auf der
   10-%-Stichprobe rechnen (je etwa 45 Minuten auf dem Mac).
3. Für die Flottengrösse zwei bis drei Läufe in voller Grösse auf Piora, mit Hatims Klon- und
   Job-Skripten.
4. Auswertung: Nachfrage, Wartezeiten, Reisezeit vorher/nachher für die früheren 342-Fahrgäste,
   Verlierer nach Haltestelle, Fahrzeugkilometer und Fahrzeugstunden gegen die rund 10 Busstunden.
5. Entscheiden, ob Shuttle + Bus erlaubt wird, und die Haltestellenzahl im Bericht richtigstellen
   (26 Orte, nicht neun).

Schritt 2 ist seit dem 10. Dezember erledigt, die Ergebnisse stehen in Abschnitt 6.

## 6. Ergebnisse: 8 Plätze, 60 Iterationen, 10-%-Stichprobe

Stand 10. Dezember 2026, abends. Nelli hat beide Varianten auf dem Mac gerechnet
(`S_integration_20261210_173456_258361`). Die aggregierten Statistiken liegen in
[../le_locle/ergebnisse_8plaetze_60it/](../le_locle/ergebnisse_8plaetze_60it/), die Abbildung dazu
erzeugt `le_locle_abbildung_nachfrage.py`. Alle Zahlen gelten für Iteration 60 und die Stichprobe;
für reale Tageswerte mal 10.

### 6.1 Kennzahlen

| | Bus 342 in B0 (09–15 Uhr) | S1: 1 Fahrzeug | S2: 2 Fahrzeuge |
|---|---|---|---|
| Angebot | 72 Kurse, 612 Halte | auf Anfrage | auf Anfrage |
| Anfragen | entfällt | 40 | 40 |
| Bediente Fahrten | 25 Einstiege | 28 | 37 |
| Abgelehnte Anfragen | entfällt | 12 (30 %) | 3 (7,5 %) |
| Wartezeit Mittel / Median / Maximum | 442 / 324 / 1176 s | 167 / 177 / 337 s | 158 / 127 / 393 s |
| Fahrzeit im Fahrzeug, Mittel | 356 s | 171 s | 177 s |
| Warten + Fahren, Mittel | 798 s (13,3 min) | 338 s (5,6 min) | 335 s (5,6 min) |
| Fahrstrecke je Fahrt, Mittel | 1,76 km | 1,16 km | 1,22 km |
| Personenkilometer | 44,0 | 32,4 | 45,1 |
| Fahrzeugkilometer | 200,4 | 56,7 | 70,3 |
| davon leer | nicht ausgewertet | 25,2 km (44 %) | 27,8 km (40 %) |
| Fahrten mit geteiltem Fahrzeug | entfällt | 6 von 28 | 12 von 37 |
| Höchste Besetzung | 2 | 2 | 2 |
| Dienstzeit der Fahrzeuge | 9,9 Fahrplanstunden | 6,25 h | 12,5 h |

Quellen der Busspalte:

- 72 Kurse, 612 Halte, 25 Einstiege: B0, Iteration 60 (`le_locle_342_zaehlung.py`).
- Buskilometer und Fahrplanstunden: öffentlicher Fahrplan und Netz (im Mittel 2,78 km je Kurs, ohne
  Wendezeiten).
- Wartezeit, Fahrzeit, Strecke, Personenkilometer, höchste Besetzung: Wegetabelle der Kurs-Baseline
  (`scenario_inputs/simulation_output/output_legs.csv.gz`), Einstiege zwischen 09 und 15 Uhr. Die
  Kurs-Baseline hat dort ebenfalls 25 Einstiege; B0 gibt sie also wieder. Für den Bericht dieselben Werte
  aus der Wegetabelle von B0 nachziehen.

Zwei Dinge sind beim Lesen der Tabelle zu beachten:

- **Bus und Shuttle bedienen nicht dieselben Wege.** Die Shuttle-Fahrten sind kürzer (1,2 km gegen
  1,8 km), weil viele nur bis zum Bahnhof führen. Die kürzere Zeit je Fahrt ist deshalb kein reiner
  Vorteil des Shuttles.
- **Die Buskilometer gelten für die ganze Nachfrage, die Shuttle-Kilometer für ein Zehntel.** Der Bus
  fährt seine 200 km unabhängig von der Stichprobe. Hochgerechnet stehen 440 Personenkilometer im Bus
  gegen 200 Fahrzeugkilometer.

Mittel der letzten zehn Iterationen (51–60): S1 28,3 Fahrten und 11,2 Ablehnungen, S2 37,3 Fahrten und
2,6 Ablehnungen. Iteration 60 ist also kein Ausreisser.

### 6.2 Was die Läufe zeigen

- **Die Nachfrage pendelt sich bei rund 40 Anfragen ein.** Ab Iteration 12 liegt sie in beiden Läufen
  zwischen 35 und 40. Das entspricht der Abschätzung aus Abschnitt 3.2 (40 bis 47). Hochgerechnet sind
  das etwa 400 Anfragen in sechs Stunden.
- **Ein Fahrzeug reicht schon für die Stichprobe nicht.** Es lehnt 30 % der Anfragen ab. Zwei Fahrzeuge
  lehnen 7,5 % ab. Da die Stichprobe nur ein Zehntel der Nachfrage enthält, braucht der reale Betrieb
  deutlich mehr als zwei Fahrzeuge. Wie viele, zeigt erst ein Lauf mit der geklonten Bevölkerung.
- **8 Plätze werden nicht ausgeschöpft.** Nie sitzen mehr als zwei Fahrgäste gleichzeitig im Fahrzeug.
  In der Stichprobe ist das zu erwarten und sagt nichts über die nötige Grösse im realen Betrieb.
- **Wer bedient wird, wartet kurz.** Im Mittel unter drei Minuten, im Maximum 5,6 bis 6,6 Minuten.
- **Der Shuttle fährt je Fahrgast mehr als der Bus.** Je bediente Fahrt 2,0 km (S1) und 1,9 km (S2),
  gegen 0,8 km je Einstieg beim Bus (200,4 km für 250 hochgerechnete Einstiege). Mit zehnfacher Nachfrage
  bündelt der Shuttle besser; wie stark, ist offen.
- **Zwei Drittel der Shuttle-Wege sind Zubringer zum Zug.** In S1 sind es 26 von 41 Wegen, in S2 25 von
  40 (je 15 nur Shuttle). Der Modus `pt` verliert etwa gleich viele Wege (Tabelle unten). Woher die
  Shuttle-Wege wirklich kommen, zeigt erst der Vergleich Weg für Weg in Abschnitt 6.4: 59 % aus dem ÖV,
  35 % von Auto und Mitfahrern.
- **Regional ändert sich nichts Messbares.** Kein Modus verschiebt sich um mehr als 0,04 Prozentpunkte.
  Bei den ÖV-Personenkilometern wechselt das Vorzeichen zwischen den Läufen (S1 −72 km, S2 +89 km
  gegenüber B0). Solche Unterschiede sind Rauschen eines einzelnen Laufs.

Wege nach Hauptverkehrsmittel, Differenz zu B0 in Wegen der Stichprobe (von 95 465 Wegen):

| Modus | S1 | S2 |
|---|---|---|
| Nur Shuttle (`le_locle_shuttle`) | +15 | +15 |
| Shuttle + Zug (`le_locle_shuttle_pt`) | +26 | +25 |
| Übriger ÖV (`pt`) | −26 | −21 |
| Auto | −6 | −8 |
| Mitfahrer | −18 | −34 |
| Zu Fuss (`walk` und `remote_walk`) | +8 | +22 |
| Velo | +1 | +1 |

Aus diesen Salden allein lässt sich nicht ablesen, wer zum Shuttle wechselt; dafür Abschnitt 6.4.

### 6.3 Was vor der Präsentation zu klären ist

- **Die Nachfrage reagiert nicht auf die Flotte.** Beide Läufe haben 40 Anfragen. Die Verkehrsmittelwahl
  rechnet mit festen Höchstwerten für Warte- und Fahrzeit (`ShuttlePredictor`) und kennt keine
  Ablehnungen. Aussage für die Folie: Die Flotte bestimmt im Modell die Bedienqualität, nicht die
  Nachfrage.
- **Abgelehnte Fahrgäste bleiben stehen.** Nelli hat die `stuckAndAbort`-Ereignisse in Iteration 60
  gezählt: B0 170, S2 174, S1 183. Das sind 4 und 13 mehr als in B0, bei 3 und 12 Ablehnungen. Dazu passt
  der mittlere Score: −3,497 (B0), −3,561 (S2), −3,696 (S1). Wer abgelehnt wird, setzt seinen Tag im
  Modell nicht fort. S1 mit 30 % Ablehnungen ist deshalb kein zulässiges Szenario, sondern zeigt nur,
  dass ein Fahrzeug nicht reicht. Die Zuordnung beruht auf den Anzahlen; einzelne Ereignisse wurden nicht
  abgeglichen.
- **Eine Fahrt wartet 775 s.** Der Wert steht in den meisten Iterationen beider Läufe und liegt über der
  Grenze von 600 s. Die Ursache ist offen.
- **Frühere Busfahrgäste:** erledigt, siehe Abschnitt 6.4.
- **Zählskript korrigiert, ungetestet.** `le_locle_342_zaehlung.py` meldete 0 eingereichte Anfragen
  zwischen 09 und 15 Uhr, weil es den falschen Ereignisnamen suchte (`PassengerRequest submitted` statt
  `DrtRequest submitted`). Die Zahl 40 aus der ganzen Iteration ist richtig.

### 6.4 Gewinner und Verlierer

Quelle: `le_locle_gewinner_verlierer.py`, von Nelli lokal auf B0 und beide Shuttle-Läufe angewendet.
Verglichen wird derselbe Weg derselben Person (Tür zu Tür, einschliesslich Fusswegen und Wartezeit).
Gewinner und Verlierer ab 2 Minuten Unterschied. Zahlen für die Stichprobe, Hauptfall S2 (2 Fahrzeuge).

**Was aus den früheren Busfahrgästen wird.** In B0 steigen zwischen 09 und 15 Uhr 25-mal Fahrgäste in
die Linie 342 ein; das sind 23 Wege von 21 Personen.

| Im Shuttle-Lauf (S2) | Wege | Reisezeit B0 | Reisezeit S2 | Änderung im Mittel | Gewinner / gleich / Verlierer |
|---|---|---|---|---|---|
| Nur Shuttle | 5 | 20,7 min | 10,0 min | −10,7 min | 5 / 0 / 0 |
| Shuttle + Zug | 3 | 53,5 min | 55,2 min | +1,6 min | 0 / 2 / 1 |
| Zu Fuss | 4 | 14,1 min | 11,6 min | −2,5 min | 2 / 2 / 0 |
| ÖV ohne Shuttle, andere Linien | 7 | 49,0 min | 67,1 min | +18,1 min | 0 / 1 / 6 |
| ÖV ohne Shuttle, späterer 342-Kurs | 4 | 65,4 min | 209,1 min | +143,7 min | 0 / 0 / 4 |
| Alle | 23 | 40,2 min | 68,2 min | +28,0 min (Median +0,6) | 7 / 5 / 11 |

- **Nur 8 der 23 Wege nutzen den Shuttle** (35 %). 11 bleiben im ÖV ohne Shuttle (48 %), 4 gehen zu Fuss.
  Niemand wechselt aufs Auto.
- **Wer den Shuttle allein nutzt, gewinnt deutlich:** im Mittel 10,7 Minuten, die Wartezeit sinkt von 8,2
  auf 2,0 Minuten.
- **11 von 23 Wegen werden langsamer.** 7 weichen auf andere Linien aus und brauchen 18 Minuten länger.
- **4 Wege warten im Mittel 171 Minuten** auf den ersten 342-Kurs nach 15 Uhr. Im Modell kann niemand
  seine Abfahrtszeit verschieben; in der Realität würden diese Personen früher oder später fahren oder
  den Weg anders zurücklegen. Die vier Wege sind in S1 und S2 identisch, also kein Zufall. Sie treiben
  den Mittelwert (+28 Minuten); für die Folie den Median und die Anzahlen verwenden.
- **Warum diese 11 Wege den Shuttle nicht nutzen, ist offen.** In der Kurs-Baseline bestehen die 23 Wege
  aus 10 reinen 342-Fahrten, 7 Wegen mit 342 und Zug und 6 Wegen mit 342 und einem weiteren Bus. Der
  Zubringermodus verlangt eine Zugetappe; ein Weg mit Shuttle und Bus allein ist nicht zugelassen
  (Abschnitt 3.4). Das erklärt höchstens einen Teil und ist lokal zu prüfen.
- **S1 zum Vergleich:** 6 statt 8 Wege mit Shuttle, 2 Wege nach einer Ablehnung nicht abgeschlossen,
  5 Gewinner, 5 unverändert, 11 Verlierer.

**Woher die Shuttle-Wege kommen.** Im Lauf S2 nutzen 37 abgeschlossene Wege den Shuttle (15 nur
Shuttle, 22 Shuttle + Zug) von 36 Personen.

| In B0 | Wege | Reisezeit B0 | Reisezeit S2 | Änderung im Mittel |
|---|---|---|---|---|
| Anderer ÖV | 14 | 47,2 min | 64,8 min | +17,6 min |
| Mitfahrer | 9 | 10,7 min | 34,9 min | +24,2 min |
| Bus 342 im Zeitfenster | 8 | 33,0 min | 26,9 min | −6,1 min |
| Auto | 4 | 8,0 min | 22,1 min | +14,2 min |
| Zu Fuss | 2 | keine Angabe | keine Angabe | keine Angabe |
| Alle | 37 | 29,3 min | 41,7 min | +12,5 min |

- **Der Shuttle ersetzt den Bus nur für 8 von 37 Wegen** (22 %). 14 kommen aus dem übrigen ÖV, 13 von
  Auto und Mitfahrern (35 %), 2 vom Fussverkehr.
- **13 Wege wechseln vom Auto in den ÖV.** Hochgerechnet rund 130 am Tag. Das ist die verkehrspolitisch
  erwünschte Wirkung; sie korrigiert die frühere Aussage, es gebe keinen Umstieg vom Auto.
- **25 der 37 Shuttle-Wege dauern länger als vorher.** Diese Personen wählen den Shuttle im Modell
  freiwillig; sie sind keine Verlierer im Sinn der Massnahme. Die Verkehrsmittelwahl bewertet nicht nur
  die Zeit (Fussweg, Kosten, Verfügbarkeit eines Autos) und enthält einen Zufallsanteil.
- **Zu prüfen: Bewertet das Modell den Shuttle zu günstig?** Frühere Mitfahrer tauschen 11 Minuten gegen
  35. Der Shuttle wird mit dem ÖV-Schätzer bewertet; ob Umsteigen und eine eigene Konstante enthalten
  sind, ist im Schätzer nachzusehen. Hatims Shuttle hat eine kalibrierte Konstante von etwa −2,4.
- **Zubringer warten lang auf den Zug.** Bei den 14 Wegen aus dem übrigen ÖV steigt die Wartezeit von
  12 auf 27 Minuten. Der Zubringer plant mit den Höchstwerten für Warte- und Fahrzeit des Shuttles und
  5 Minuten Puffer; der Shuttle ist meist viel früher am Bahnhof.

Die Spalte Wartezeit enthält die Wartezeit auf den Shuttle (reine Shuttle-Wege: 2,0 Minuten, passend zur
DRT-Statistik).

### 6.5 Warum frühere Busfahrgäste den Shuttle nicht nutzen

Frage aus 6.4: 11 der 23 früheren Buswege bleiben im ÖV ohne Shuttle und werden langsamer. Liegt es am
Bediengebiet? Nelli schlug vor, den Shuttle auf ganz Le Locle auszudehnen.

**Das Gebiet ist nicht die Ursache.** `le_locle_ursachen_342.py` prüft für jeden der 23 Wege die
Gebietsregeln aus `LeLocleShuttle.java`. Ergebnis für die Kurs-Baseline (gleiche 25 Einstiege, 23 Wege,
21 Personen wie B0), mit den 33 Haltestellen der gestrichenen Kurse aus dem öffentlichen Fahrplan als
Shuttle-Halte und 500 m Radius:

| Regel | Wege | Wegekette in B0 | Anderes Ende |
|---|---|---|---|
| Nur Shuttle zulässig (Start und Ziel im Gebiet) | 10 | nur Linie 342 | – |
| Zubringer zulässig, B0-Weg mit Zug | 12 | 7 × 342 und Zug, 5 × 342, anderer Bus und Zug | alle über 5 km entfernt |
| Zubringer nicht zulässig (B0-Weg ohne Zug) | 1 | 342 und anderer Bus | über 5 km entfernt |

- Kein einziger Weg hat sein anderes Ende knapp ausserhalb des Gebiets. Die 13 Wege, die Le Locle
  verlassen, führen alle mehr als 5 km weit. Ein grösseres Gebiet in Le Locle hilft keinem dieser Wege.
- Die 10 Wege im Gebiet sind versorgt: In S2 fahren 5 mit dem Shuttle, 4 gehen zu Fuss.
- Von den 12 Wegen, für die der Zubringer zulässig ist, nutzen ihn in S2 nur 3.

**Die Ursache liegt in der Bewertung der Wartezeit.** Zwei Stellen im Code:

- `PtPredictor.java` (eqasim-Kurscode, Zeilen 65–69) zählt die Wartezeit vor dem ersten Fahrzeug nicht
  zum Nutzen. Das Modell unterstellt, dass man passend zum Fahrplan losgeht. Die Abgangszeiten sind in
  der Simulation aber fest.
- `ShuttlePredictor` rechnet für den Shuttle mit den Höchstwerten: 10 Minuten Warten und Direktfahrzeit
  plus 5 Minuten, dazu 5 Minuten Puffer am Bahnhof. Tatsächlich warten die Fahrgäste im Mittel
  2,6 Minuten.

Für die Verkehrsmittelwahl kostet es deshalb nichts, drei Stunden auf den ersten 342-Kurs nach 15 Uhr zu
warten, während der Zubringer mit rund 20 Minuten Aufschlag belastet wird. Das erklärt die 4 Wege mit
+144 Minuten und plausibel auch die 7 Wege über andere Linien (Wartezeit 30 statt 16 Minuten). Die
Erklärung folgt aus dem Code und passt zu den Zahlen; für einzelne Wege ist sie nicht nachgewiesen.

**Folgen für die Aussage:**

- Die gemessenen Verluste sind grossteils Wartezeit vor dem ersten Fahrzeug. In der Realität würden
  diese Personen später losgehen und später ankommen, oder den Shuttle zum Bahnhof nehmen.
- Eine Shuttle-Bewertung mit erwarteten statt maximalen Zeiten (zum Beispiel 3 Minuten Warten aus dem
  60-Iterationen-Lauf) macht den Zubringer konkurrenzfähiger, behebt das Problem aber nur zum Teil:
  Solange Warten auf das erste Fahrzeug nichts kostet, bleibt der späte Bus mindestens gleich attraktiv.
  Nicht umgesetzt.

**Bestätigt mit Nellis Lauf** (B0 gegen S2, echte Halte-Datei mit 33 Halten, 500 m): Die Einteilung ist
identisch (10, 12 und 1 Wege, gleiche Wegeketten, alle fernen Enden über 5 km). Der Abgleich mit dem
Verkehrsmittel in S2:

| Regel | Wege | Verkehrsmittel in S2 |
|---|---|---|
| Nur Shuttle zulässig | 10 | 5 nur Shuttle, 4 zu Fuss, 1 ÖV über andere Linien |
| Zubringer zulässig, B0-Weg mit Zug | 12 | 2 Shuttle + Zug, 6 ÖV über andere Linien, 4 ÖV mit späterem 342-Kurs |
| Zubringer zulässig, B0-Weg ohne Zug | 1 | 1 Shuttle + Zug |

10 der 11 Verlierer-Wege aus Abschnitt 6.4 liegen damit in der Gruppe, für die der Zubringer erlaubt war
und nicht gewählt wurde. Der eine Weg ohne Zug in B0 findet in S2 eine Zugverbindung; die Regel «nur mit
Zug» schliesst also keinen der 23 Wege aus.

### 6.6 Wartezeitregel (eingebaut am 10. Dezember)

Entscheid Nelli: das Modell korrigieren statt die Grenze nur zu beschreiben. `le_locle_drt_integration.py`
hat dafür die Option `--max-first-wait-min`.

**Regel.** Eine ÖV-Verbindung ist in der Verkehrsmittelwahl nicht wählbar, wenn ihr erstes Fahrzeug
später als die Grenze nach Ankunft an der Haltestelle abfährt. Das gilt für `pt` und für
`le_locle_shuttle_pt` mit ÖV als erstem Fahrzeug. Wege mit Grenz- oder Aussenaktivität sind ausgenommen,
weil `BorderConstraint` und `OutsideConstraint` ihnen kein anderes Verkehrsmittel erlauben. Zu Fuss und
Mitfahren bleiben für alle anderen Wege immer wählbar (`SwissDetailedModeAvailability`), es entsteht also
keine Person ohne Alternative.

**Vergleichsbasis.** Mit der Option wird zusätzlich `B0_wartezeitregel` vorbereitet: B0 mit derselben
Regel, gleichem Fahrplan, gleichen Eingabeplänen, gleicher Abfolge wie `RunSimulation`. Läufe mit Regel
werden nur mit diesem B0 verglichen. Die bisherigen Ergebnisse (Abschnitte 6.1 bis 6.5) bleiben als Stand
ohne Regel stehen.

**Grenze: 60 Minuten (Annahme).** Wartezeit vor dem ersten Fahrzeug in der Kurs-Baseline, 7679 ÖV-Wege,
Mittel 8,5 und Median 3,9 Minuten:

| Grenze | ÖV-Wege darüber | Anteil |
|---|---|---|
| 30 Minuten | 412 | 5,4 % |
| 45 Minuten | 201 | 2,6 % |
| 60 Minuten | 83 | 1,1 % |
| 120 Minuten | 20 | 0,3 % |

Bei 60 Minuten bleibt ein Stundentakt uneingeschränkt wählbar, und B0 ändert sich für rund 1 % der
ÖV-Wege. Bei 30 Minuten würde die Regel die Hälfte der zufällig getakteten Fahrgäste einer stündlichen
Linie ausschliessen, obwohl sie in der Realität einfach passend losgehen. Die 4 Wege mit 171 Minuten
Wartezeit fallen unter beide Grenzen.

**Was die Regel nicht leistet.**

- Sie verschiebt keine Abgangszeiten. Wer ausgeschlossen wird, wechselt das Verkehrsmittel.
- Sie greift nur bei einer neuen Wahl. Nach den Gewichten in `StrategyWeightDecay` (17, 14, 10 % in den
  ersten 15 Iterationen, danach 5 % und abnehmend) wählt eine Person in 60 Iterationen im Mittel 3,5-mal
  neu; 2,6 % wählen nie neu und behalten ihren Plan.
- Die 6 Wege über andere Linien (Wartezeit im Mittel 30 Minuten) betrifft sie kaum.

**Geprüft ohne Simulation:** die Regel an 12 nachgebauten Verbindungen (4, 60, 61 und 171 Minuten,
Umsteigewartezeit, Grenz- und Aussenwege, Shuttle zuerst, ÖV zuerst, Auto, `pt_loop`), das Schreiben der
drei Konfigurationen, die Einbindung über Guice. Die B0-Konfiguration mit Regel unterscheidet sich von
der Ausgabe-Konfiguration des bestehenden B0-Laufs nur durch die Regel und den Ausgabeordner
(Thread-Zahlen und die Unterschalter der Netzkalibrierung setzt MATSim zur Laufzeit, in allen Läufen
gleich). Ohne die Option entsteht dieselbe Konfiguration wie bisher.

Gerechnet sind B0 mit Regel, S1 und S2; die Ergebnisse stehen in Abschnitt 6.7.

### 6.7 Ergebnisse mit Wartezeitregel (Grenze 60 Minuten)

Stand 11. Dezember 2026. Nelli hat B0 mit Regel, S1 und S2 auf dem Mac gerechnet
(`S_integration_20261210_222057_383113`, 60 Iterationen, 10-%-Stichprobe). Die aggregierten Statistiken
und die Ausgaben der Auswerteskripte liegen in
[../le_locle/ergebnisse_8plaetze_60it_wartezeitregel/](../le_locle/ergebnisse_8plaetze_60it_wartezeitregel/).
Alle Zahlen gelten für Iteration 60 und die Stichprobe. Vergleichsbasis der Shuttle-Läufe ist
`B0_wartezeitregel`.

**Was die Regel in B0 ändert.** B0 mit Regel gegen B0 ohne Regel (95 465 Wege):

| Kennzahl | B0 ohne Regel | B0 mit Regel | Differenz |
|---|---|---|---|
| ÖV-Wege (`pt`) | 7722 | 7687 | −35 (−0,5 %) |
| Auto | 41 838 | 41 857 | +19 |
| Mitfahrer | 10 296 | 10 308 | +12 |
| Zu Fuss (`walk`) | 16 646 | 16 652 | +6 |
| ÖV-Personenkilometer | 72 162 | 71 799 | −363 (−0,5 %) |
| Mittlerer Score | −3,497 | −3,478 | +0,019 |
| Stehen gebliebene Agenten | 170 | 169 | −1 |
| Einstiege Linie 342, 09–15 Uhr | 25 | 26 | +1 |

Die Regel nimmt dem ÖV ein halbes Prozent der Wege. Die Richtung ist wie erwartet, die Grösse liegt unter
den höchstens 83 betroffenen Wegen aus Abschnitt 6.6. Sie liegt aber auch im Rauschen einzelner Läufe:
Bei gleichem B0 unterscheidet sich die Zahl der Auto-Wege zwischen S1 und S2 um 48. B0 mit Regel ist für
die Linie 342 gleichwertig zum bisherigen B0 (26 statt 25 Einstiege).

**Kennzahlen des Shuttles.**

| | S1 ohne Regel | S1 mit Regel | S2 ohne Regel | S2 mit Regel |
|---|---|---|---|---|
| Anfragen | 40 | 42 | 40 | 42 |
| Bediente Fahrten | 28 | 29 | 37 | 41 |
| Abgelehnte Anfragen | 12 (30 %) | 13 (31 %) | 3 (7,5 %) | 1 (2,4 %) |
| Wartezeit Mittel / Median / Maximum | 167 / 177 / 337 s | 184 / 201 / 649 s | 158 / 127 / 393 s | 142 / 112 / 398 s |
| Fahrzeit im Fahrzeug, Mittel | 171 s | 176 s | 177 s | 181 s |
| Fahrstrecke je Fahrt, Mittel | 1,16 km | 1,23 km | 1,22 km | 1,22 km |
| Personenkilometer | 32,4 | 35,6 | 45,1 | 50,0 |
| Fahrzeugkilometer | 56,7 | 58,4 | 70,3 | 74,3 |
| davon leer | 25,2 km (44 %) | 24,5 km (42 %) | 27,8 km (40 %) | 26,5 km (36 %) |
| Fahrten mit geteiltem Fahrzeug | 6 von 28 | 8 von 29 | 12 von 37 | 12 von 41 |
| Stehen gebliebene Agenten, Differenz zu B0 | +13 | +13 | +4 | +3 |
| Mittlerer Score, Differenz zu B0 | −0,199 | −0,201 | −0,064 | −0,049 |

Mittel der Iterationen 51–60 mit Regel: S1 28,7 Fahrten und 13,3 Ablehnungen, S2 41,7 Fahrten und
0,2 Ablehnungen.

- **Die Nachfrage ändert sich kaum:** 42 statt 40 Anfragen, in beiden Varianten gleich.
- **Zwei Fahrzeuge bedienen die Stichprobe fast vollständig.** S2 lehnt in den Iterationen 51–58 keine
  Anfrage ab, in 59 und 60 je eine. Ohne Regel waren es im Mittel 2,6. Ob das an der Regel liegt oder an
  der zufälligen Lage der Anfragen, lässt sich aus einem Lauf nicht sagen.
- **Ein Fahrzeug reicht weiterhin nicht:** 31 % Ablehnungen, 13 stehen gebliebene Agenten mehr als in B0,
  43 abgeschlossene Wege weniger. S1 bleibt ein Beleg für die Untergrenze, kein zulässiges Szenario.
- **Die Fahrt mit 775 s Wartezeit gibt es weiter** (S1 in den meisten Iterationen, S2 in den Iterationen
  30–58, in Iteration 60 nicht). Die Ursache ist offen.

**Verkehrsmittel.** Differenz zu B0 mit Regel in Wegen der Stichprobe:

| Modus | S1 mit Regel | S2 mit Regel |
|---|---|---|
| Nur Shuttle (`le_locle_shuttle`) | +15 | +15 |
| Shuttle + Zug (`le_locle_shuttle_pt`) | +27 | +27 |
| Übriger ÖV (`pt`) | −16 | −20 |
| Auto | +18 | −30 |
| Mitfahrer | −29 | 0 |
| Zu Fuss (`walk` und `remote_walk`) | −15 | −1 |
| Velo (`bike` und `bike_loop`) | −1 | +8 |
| Rundweg zu Fuss (`walk_loop`) | +1 | +1 |

- **42 Wege mit Shuttle in beiden Varianten,** davon 27 als Zubringer zum Zug (64 %).
- **Die Salden für Auto und Mitfahrer sind Rauschen.** Dieselbe Massnahme ergibt +18 und −30 Auto-Wege
  sowie −29 und 0 Mitfahrer-Wege. Die ÖV-Personenkilometer ändern sich um −90 (S1) und +226 (S2). Wer
  wirklich wechselt, zeigt nur der Vergleich Weg für Weg unten.

**Was aus den früheren Busfahrgästen wird.** In B0 mit Regel steigen zwischen 09 und 15 Uhr 26-mal
Fahrgäste in die Linie 342 ein: 24 Wege von 22 Personen. Hauptfall S2:

| Im Shuttle-Lauf (S2) | Wege ohne Regel | Wege mit Regel | Reisezeit B0 | Reisezeit S2 | Änderung im Mittel | Gewinner / gleich / Verlierer |
|---|---|---|---|---|---|---|
| Nur Shuttle | 5 | 6 | 22,3 min | 10,4 min | −11,9 min | 6 / 0 / 0 |
| Shuttle + Zug | 3 | 6 | 59,3 min | 60,1 min | +0,7 min | 1 / 3 / 2 |
| Zu Fuss | 4 | 4 | 14,1 min | 11,6 min | −2,5 min | 2 / 2 / 0 |
| Mitfahrer | 0 | 2 | keine Angabe | keine Angabe | keine Angabe | keine Angabe |
| ÖV ohne Shuttle, andere Linien | 7 | 6 | 52,0 min | 67,9 min | +15,9 min | 0 / 1 / 5 |
| ÖV ohne Shuttle, späterer 342-Kurs | 4 | 0 | entfällt | entfällt | entfällt | entfällt |
| Alle | 23 | 24 | 39,6 min | 37,3 min | −2,4 min (Median −0,5) | 11 / 6 / 7 |

Die Zeitangaben gelten für den Lauf mit Regel; Gruppen unter 3 Wegen erhalten keine. Ohne Regel lautete
die Summenzeile +28,0 Minuten (Median +0,6) und 7 / 5 / 11.

- **Kein Weg wartet mehr auf den ersten 342-Kurs nach 15 Uhr.** Die Regel wirkt wie vorgesehen.
- **Die Hälfte der früheren Buswege nutzt jetzt den Shuttle:** 12 von 24 statt 8 von 23. Der Zuwachs liegt
  beim Zubringer (6 statt 3 Wege).
- **Der Mittelwert kippt von +28,0 auf −2,4 Minuten.** Das liegt fast ganz an den 4 Wegen mit drei
  Stunden Wartezeit, die es nicht mehr gibt. Der Median ändert sich kaum.
- **7 Wege bleiben Verlierer.** 5 davon weichen auf andere Linien aus und brauchen 15,9 Minuten länger;
  ihre Wartezeit steigt von 17,9 auf 30,8 Minuten.
- **Welchen Weg die 4 früheren Fälle jetzt nehmen, ist nicht belegt.** Die Tabelle vergleicht zwei
  Laufpaare mit unterschiedlichem B0; die Wege wurden zwischen den Paaren nicht abgeglichen.
- **S1 mit Regel:** 8 Wege mit Shuttle (4 und 4), 7 über andere Linien (+13,8 Minuten), 4 zu Fuss,
  1 Mitfahrer, 4 nach einer Ablehnung nicht abgeschlossen. Von den 20 abgeschlossenen Wegen sind
  7 Gewinner, 7 unverändert und 6 Verlierer; die mittlere Änderung ist 0,0 Minuten.

**Ursachen mit Regel** (`le_locle_ursachen_342.py`, S2 gegen B0 mit Regel, 33 Halte, 500 m):

| Regel | Wege | Verkehrsmittel in S2 mit Regel | Zum Vergleich ohne Regel |
|---|---|---|---|
| Nur Shuttle zulässig | 12 | 6 nur Shuttle, 4 zu Fuss, 1 Mitfahrer, 1 ÖV über andere Linien | 10 Wege: 5 nur Shuttle, 4 zu Fuss, 1 andere Linien |
| Zubringer zulässig, B0-Weg mit Zug | 11 | 5 Shuttle + Zug, 5 ÖV über andere Linien, 1 Mitfahrer | 12 Wege: 2 Shuttle + Zug, 6 andere Linien, 4 späterer 342-Kurs |
| Zubringer zulässig, B0-Weg ohne Zug | 1 | 1 Shuttle + Zug | 1 Weg: 1 Shuttle + Zug |

- **Der Zubringer wird öfter gewählt:** von 5 der 11 Wege, für die er zulässig ist, statt von 2 der 12.
- **Das Gebiet bleibt unauffällig:** Alle 12 Wege, die Le Locle verlassen, führen über 5 km weit.
- **5 der 7 Verlierer hätten den Zubringer nehmen dürfen** und fahren stattdessen über andere Linien mit
  31 Minuten Wartezeit. Die Regel erfasst sie nicht, weil ihre Wartezeit unter 60 Minuten liegt. Der
  verbleibende Hebel ist die Bewertung des Zubringers mit Höchstwerten (`ShuttlePredictor`, Abschnitt
  6.5). Nicht umgesetzt.

**Woher die Shuttle-Wege kommen.** S2 mit Regel: 41 abgeschlossene Wege mit Shuttle (15 nur Shuttle,
26 Shuttle + Zug) von 40 Personen; ohne Regel 37 (15 und 22).

| In B0 mit Regel | Wege | Reisezeit B0 | Reisezeit S2 | Änderung im Mittel | Wege ohne Regel |
|---|---|---|---|---|---|
| Bus 342 im Zeitfenster | 12 | 40,8 min | 35,2 min | −5,6 min | 8 |
| Anderer ÖV | 12 | 45,5 min | 62,3 min | +16,8 min | 14 |
| Mitfahrer | 11 | 11,1 min | 38,2 min | +27,2 min | 9 |
| Auto | 4 | 13,9 min | 47,2 min | +33,4 min | 4 |
| Zu Fuss | 2 | keine Angabe | keine Angabe | keine Angabe | 2 |
| Alle | 41 | 30,3 min | 43,9 min | +13,6 min | 37 |

- **Der Shuttle ersetzt den Bus für 12 von 41 Wegen** (29 %, ohne Regel 22 %).
- **15 Wege kommen von Auto und Mitfahrern** (ohne Regel 13). Dieser Befund ist in beiden Laufpaaren
  stabil, anders als die Salden der Verkehrsmittel.
- **26 der 41 Shuttle-Wege dauern länger als vorher** (9 Gewinner, 6 unverändert). Frühere Mitfahrer
  tauschen 11 Minuten gegen 38. Die Frage aus 6.4, ob das Modell den Shuttle zu günstig bewertet, bleibt
  offen; die Wartezeitregel ändert daran nichts.
- **S1 mit Regel:** 29 Wege mit Shuttle (12 und 17); 10 von Mitfahrern, 8 vom Bus 342, 7 aus dem übrigen
  ÖV, 3 vom Auto, 1 vom Fussverkehr.

**Einordnung.** Je ein Lauf mit einem Zufallsstartwert, 24 Wege früherer Busfahrgäste: Unterschiede von
einem oder zwei Wegen sind Rauschen. Belastbar sind drei Aussagen. Die Wege mit drei Stunden Wartezeit
verschwinden. Der Zubringer wird häufiger gewählt. Mit zwei Fahrzeugen verlieren die früheren Busfahrgäste
im Mittel keine Zeit mehr, 7 von 24 Wegen werden aber langsamer.

**Offen:**

- Bewertung des Zubringers mit erwarteten statt maximalen Zeiten (betrifft die 5 Wege über andere
  Linien).
- Ob das Modell den Shuttle für frühere Mitfahrer und Autofahrer zu günstig bewertet.
- Die Fahrt mit 775 s Wartezeit.
- Die Bus-Kennzahlen aus Abschnitt 6.1 (Wartezeit, Fahrzeit, Personenkilometer der Linie 342) stammen
  aus der Kurs-Baseline ohne Regel und sind für B0 mit Regel nicht neu berechnet.
- Flottengrösse für die volle Nachfrage: gerechnet am 11. Dezember, Abschnitt 6.8.

### 6.8 Läufe in voller Grösse auf Piora (11. Dezember)

Fünf Läufe mit der zehnfach geklonten Bevölkerung, je 60 Iterationen, alle mit Wartezeitregel
(60 Minuten): `lelocle_b0regel` ohne Shuttle als Vergleichsbasis und der Shuttle mit 4, 6, 8 und
10 Fahrzeugen zu 8 Plätzen. Aufbau, Tests und Ablauf stehen in `docs/le_locle_piora.md`. Die Läufe
(Slurm-Jobs 102136 bis 102140) dauerten 1:56 bis 2:20 Stunden und liefen alle bis Iteration 60. Die
Statistikdateien liegen in `le_locle/ergebnisse_piora_voll_60it_wartezeitregel/`.

Alle Zahlen gelten für Iteration 60 und für die volle Bevölkerung (954 650 Wege), also ohne
Hochrechnungsfaktor. «Mittel 51–60» ist der Mittelwert der Iterationen 51 bis 60.

**Shuttle-Betrieb nach Flottengrösse**

| | 4 Fahrzeuge | 6 Fahrzeuge | 8 Fahrzeuge | 10 Fahrzeuge |
|---|---|---|---|---|
| Anfragen | 434 | 433 | 436 | 437 |
| Fahrten | 377 | 404 | 422 | 431 |
| Ablehnungen | 57 (13 %) | 29 (7 %) | 14 (3 %) | 6 (1 %) |
| Ablehnungen, Mittel 51–60 | 68,7 (16 %) | 29,4 (7 %) | 12,1 (3 %) | 6,4 (1 %) |
| Wartezeit Mittel / Median / 95 % (s) | 154 / 147 / 290 | 144 / 142 / 291 | 130 / 128 / 278 | 122 / 113 / 270 |
| Längste Wartezeit (s) | 771 | 771 | 771 | 771 |
| Fahrzeit im Fahrzeug (s) | 175 | 175 | 179 | 179 |
| Fahrtlänge (km) | 1,30 | 1,28 | 1,32 | 1,32 |
| Personenkilometer | 491 | 516 | 557 | 569 |
| Fahrzeugkilometer | 414 | 433 | 439 | 447 |
| davon leer | 122 (29 %) | 112 (26 %) | 103 (23 %) | 96 (21 %) |
| Fahrzeugkilometer je Fahrzeug | 104 | 72 | 55 | 45 |
| Dienststunden der Flotte | 25,0 | 37,5 | 50,0 | 62,5 |
| Fahrten mit geteiltem Fahrzeug | 292 (77 %) | 307 (76 %) | 319 (76 %) | 320 (74 %) |
| Kleinste Zahl freier Fahrzeuge | 0 | 0,2 | 1,5 | 2,9 |
| Mittlerer Nutzen (Score), B0 mit Regel: −5,237 | −5,314 | −5,272 | −5,258 | −5,237 |

Eine Anfrage ist ein Weg mit Shuttle oder mit Shuttle und Zug. Abgelehnt wird eine Anfrage, wenn kein
Fahrzeug sie innerhalb von 600 s Wartezeit und der zulässigen Fahrzeit bedienen kann. Die Person
bleibt dann stehen. «Kleinste Zahl freier Fahrzeuge» ist der tiefste Stand über den Tag, gemittelt je
Zeitintervall.

**Wege je Verkehrsmittel, Differenz zu B0 mit Regel**

| Verkehrsmittel | 4 Fahrzeuge | 6 Fahrzeuge | 8 Fahrzeuge | 10 Fahrzeuge |
|---|---|---|---|---|
| Shuttle (nur Shuttle) | +169 | +171 | +167 | +170 |
| Shuttle + Zug | +267 | +267 | +269 | +267 |
| ÖV ohne Shuttle | −196 | −198 | −183 | −184 |
| Auto | −148 | −165 | −168 | −136 |
| Mitfahrer | −108 | −76 | −95 | −89 |
| Velo | −9 | −17 | −11 | −17 |
| Zu Fuss | +25 | +18 | +21 | −11 |

**Personenkilometer, Differenz zu B0 mit Regel**

| Verkehrsmittel | 4 Fahrzeuge | 6 Fahrzeuge | 8 Fahrzeuge | 10 Fahrzeuge |
|---|---|---|---|---|
| ÖV (Bus und Bahn, ohne Shuttle-Etappen) | +1 371 | +1 624 | +1 955 | +1 879 |
| Shuttle | +491 | +516 | +557 | +569 |
| Auto | −1 346 | −791 | −1 118 | −903 |
| Mitfahrer | −1 426 | −1 294 | −1 366 | −1 152 |

**Vergleich mit dem Bus.** Die 72 gestrichenen Kurse fahren 200 Fahrzeugkilometer in rund
10 Busstunden (Abschnitt 6.1). In `lelocle_b0regel` steigen auf der Linie 342 zwischen 09:00 und 15:00
288 Personen ein (Zählung je Halt und Stunde aus `pt_passenger_counts.csv.gz`; ein Einstieg davon
gehört zu einem Kurs, der vor 09:00 startet). Der Shuttle befördert
377 bis 431 Fahrten und fährt dafür 414 bis 447 Kilometer.

**Einordnung**

- **Nachfrage.** Rund 435 Anfragen in allen vier Läufen. Die Hochrechnung aus der Stichprobe
  (42 Anfragen mal 10) trifft das auf 4 % genau. Die Nachfrage hängt nicht von der Flotte ab: Das
  Modell bewertet den Shuttle mit festen Höchstwerten für Warte- und Fahrzeit, nicht mit den erlebten
  Zeiten.
- **Flottengrösse.** 4 Fahrzeuge reichen nicht: 13 bis 18 % der Anfragen werden abgelehnt, und zeitweise
  ist kein Fahrzeug frei. Mit 8 Fahrzeugen sind es 3 %, mit 10 Fahrzeugen 1 %. Mit 10 Fahrzeugen stehen
  jederzeit mindestens knapp 3 frei. Der Schritt von 8 auf 10 bringt 9 Fahrten mehr für 12,5 zusätzliche
  Dienststunden.
- **Der Shuttle ersetzt den Bus nicht eins zu eins.** Er befördert 1,3- bis 1,5-mal so viele
  Fahrten, wie der Bus Einsteiger hatte, und fährt gut doppelt so viele Kilometer. 74 bis 77 % der
  Fahrten teilen das Fahrzeug zeitweise mit anderen.
- **Bilanz der Verkehrsmittel.** Der ÖV ohne Shuttle verliert netto etwa 190 Wege, Auto und Mitfahrt
  zusammen 225 bis 265. Anders als in der Stichprobe (Abschnitt 6.7) ist dieser Wechsel in allen vier
  Läufen gleich gerichtet und ähnlich gross, also kein Zufall einzelner Wege. Das ist eine Bilanz, nicht
  die Herkunft der Shuttle-Wege; die steht in Abschnitt 6.9.
- **Zubringer.** 267 bis 269 der Shuttle-Wege führen weiter mit dem Zug. Die ÖV-Personenkilometer
  steigen um 1 400 bis 2 000, obwohl der ÖV ohne Shuttle 180 bis 200 Wege verliert.
- **Nutzen.** Mit 10 Fahrzeugen ist der mittlere Score gleich wie in B0 mit Regel. Mit weniger
  Fahrzeugen ist er tiefer, weil abgelehnte Personen stehen bleiben.

**Offen**

- Wer gewinnt und wer verliert: ausgewertet in Abschnitt 6.9.
- Zahl der stehen gebliebenen Personen je Lauf: braucht die Ereignisdateien, die noch auf Piora liegen.
- Die längste Wartezeit von 771 s über der Grenze von 600 s tritt in allen Flotten auf und hängt nicht
  an der Fahrzeugzahl.
- Ob das Modell den Shuttle für frühere Auto- und Mitfahrer zu günstig bewertet. Der Wechsel von
  225 bis 265 Wegen aus Auto und Mitfahrt ist dafür jetzt der konkrete Prüffall.
- Die Nachfrage reagiert nicht auf die erlebte Wartezeit (feste Höchstwerte im Modell). Mit 4 Fahrzeugen
  ist die Nachfrage deshalb gleich hoch wie mit 10.
- Je Lauf ein Zufallsstartwert. Die Unterschiede zwischen den Flotten bei Auto, Mitfahrt und zu Fuss
  (einige Dutzend Wege) liegen im Bereich der Streuung zwischen Läufen.

### 6.9 Gewinner und Verlierer in voller Grösse (11. Dezember)

`le_locle_gewinner_verlierer.py` mit `--volle-bevoelkerung`, je Flotte gegen `lelocle_b0regel`,
Iteration 60. Das Skript vergleicht denselben Weg derselben Person in beiden Läufen und liest nur die
Wege- und Etappentabellen. Die Ausgaben liegen als `gewinner_verlierer_f<N>.json` in
`le_locle/ergebnisse_piora_voll_60it_wartezeitregel/`.

Gewinner ist ein Weg, der mindestens 2 Minuten schneller wird, Verlierer einer, der mindestens
2 Minuten langsamer wird. Reisezeit ist die Zeit von Tür zu Tür mit Fusswegen und Wartezeit. Je zehn
Klone gehen auf dieselbe Person der Stichprobe zurück; 276 Wege sind deshalb nicht 276 unabhängige
Beobachtungen.

**A. Frühere Fahrgäste der Linie 342.** In `lelocle_b0regel` gibt es zwischen 09:00 und 15:00 Uhr
288 Einstiege auf 276 Wegen von 254 Personen. Was aus diesen Wegen mit 8 Fahrzeugen wird:

| Verkehrsmittel im Shuttle-Lauf | Wege | Reisezeit B0 → Lauf (min) | Änderung Mittel / Median (min) | Gewinner / unverändert / Verlierer |
|---|---|---|---|---|
| ÖV, andere Linien | 85 | 54,7 → 71,2 | +16,5 / +6,3 | 5 / 19 / 61 |
| Nur Shuttle | 67 | 18,6 → 9,7 | −8,9 / −8,6 | 56 / 8 / 3 |
| Shuttle + Zug | 33 | 58,1 → 59,8 | +1,7 / 0,0 | 5 / 21 / 7 |
| Mitfahrer | 31 | 40,8 → 10,3 | −30,5 / −25,7 | 31 / 0 / 0 |
| ÖV mit einem 342-Kurs nach 15 Uhr | 27 | 64,6 → 235,0 | +170,4 / +139,9 | 0 / 1 / 26 |
| Zu Fuss | 24 | 18,2 → 13,1 | −5,1 / −5,2 | 16 / 6 / 2 |
| Auto | 8 | 38,6 → 12,8 | −25,7 / −25,9 | 8 / 0 / 0 |
| Nicht abgeschlossen | 1 | | | |
| Alle abgeschlossenen | 275 | 42,1 → 57,3 | +15,2 / −0,1 | 121 / 55 / 99 |

Dasselbe nach Flottengrösse:

| | 4 Fahrzeuge | 6 Fahrzeuge | 8 Fahrzeuge | 10 Fahrzeuge |
|---|---|---|---|---|
| Nur Shuttle (Wege) | 58 | 65 | 67 | 68 |
| Shuttle + Zug (Wege) | 29 | 27 | 33 | 33 |
| Nicht abgeschlossen (Wege) | 13 | 9 | 1 | 0 |
| Änderung der Reisezeit, Mittel / Median (min) | +16,3 / 0,0 | +15,5 / −0,1 | +15,2 / −0,1 | +15,1 / −0,1 |
| Gewinner / unverändert / Verlierer | 110 / 56 / 97 | 118 / 54 / 95 | 121 / 55 / 99 | 122 / 56 / 98 |

Die Gruppen «andere Linien» (85 oder 86 Wege), «Mitfahrer» (31), «342-Kurs nach 15 Uhr» (27), «zu Fuss»
(24) und «Auto» (8) sind in allen vier Läufen gleich gross.

**Die 27 Wege mit einem 342-Kurs nach 15 Uhr.** Diese Wege warten im Mittel 184 Minuten. 26 der
27 steigen zwischen 15 und 16 Uhr in die Linie 342, also nach der Lücke. Bei 18 ist die erste
ÖV-Etappe eine andere Linie; die lange Wartezeit entsteht beim Umsteigen. Die Wartezeitregel begrenzt
nur die Wartezeit vor dem ersten Fahrzeug, nicht die beim Umsteigen. Bei 2 Wegen liegt auch die erste
Wartezeit über 60 Minuten, was die Regel in der Moduswahl nicht zulässt. Eine mögliche Erklärung: Diese
Wege wurden in 60 Iterationen nie neu gewählt, sondern nur neu geroutet. Geprüft ist das nicht. Ohne
die 27 Wege sind die früheren Fahrgäste mit 8 Fahrzeugen im Mittel
1,7 Minuten schneller als in B0 (248 Wege, 121 Gewinner, 73 Verlierer).

**B. Woher die Shuttle-Wege kommen (8 Fahrzeuge).** 422 Wege von 400 Personen, davon 164 nur mit dem
Shuttle und 258 mit Shuttle und Zug:

| Verkehrsmittel in B0 | Wege | Reisezeit B0 → Lauf (min) | Änderung Mittel / Median (min) | Gewinner / unverändert / Verlierer |
|---|---|---|---|---|
| Anderer ÖV | 148 | 44,8 → 49,9 | +5,1 / +3,6 | 32 / 38 / 78 |
| Mitfahrer | 125 | 14,6 → 51,4 | +36,8 / +33,0 | 0 / 1 / 124 |
| Bus 342 im Zeitfenster | 100 | 31,6 → 26,2 | −5,4 / −4,5 | 61 / 29 / 10 |
| Auto | 34 | 11,7 → 42,3 | +30,6 / +26,3 | 0 / 3 / 31 |
| Zu Fuss | 15 | 12,5 → 9,6 | −2,9 / −2,8 | 9 / 1 / 5 |
| Alle | 422 | 28,9 → 42,7 | +13,8 / +5,0 | 102 / 72 / 248 |

**Abgeschlossene Wege je Lauf.** B0 mit Regel: 948 133. Mit 4 Fahrzeugen 149 weniger, mit 6 Fahrzeugen
66 weniger, mit 8 Fahrzeugen 29 weniger, mit 10 Fahrzeugen 4 weniger. Eine abgelehnte Person bleibt
stehen und schliesst auch ihre späteren Wege nicht ab.

**Einordnung**

- **Wer den Shuttle nutzt, gewinnt.** 67 frühere Buswege fahren nur noch mit dem Shuttle und sind im
  Mittel 8,9 Minuten schneller. Die 33 Wege mit Shuttle und Zug dauern etwa gleich lang wie vorher.
- **Die grösste Verlierergruppe weicht auf andere Linien aus.** 85 Wege, im Mittel 16,5 Minuten
  langsamer, 61 davon Verlierer. Ihre ÖV-Wartezeit steigt von 18 auf 29 Minuten. Mehr Fahrzeuge ändern
  daran nichts.
- **Die Flotte entscheidet nur über die Ablehnungen.** Von 4 auf 10 Fahrzeuge sinkt die Zahl der nicht
  abgeschlossenen früheren Buswege von 13 auf 0, und 10 Wege mehr fahren nur mit dem Shuttle. Alle
  anderen Gruppen bleiben gleich.
- **159 von 422 Shuttle-Wegen kommen aus Mitfahrt und Auto, und fast alle werden langsamer.** 125 frühere
  Mitfahrer-Wege dauern mit dem Shuttle im Mittel 37 Minuten länger, 34 frühere Autowege 31 Minuten
  länger. Eine Wahl, die den Weg von 15 auf 51 Minuten verlängert, ist nicht plausibel. Das ist der
  stärkste Hinweis darauf, dass das Modell den Shuttle für diese Gruppe zu günstig bewertet.
- **Die Bilanz der Verkehrsmittel ist grösser als diese 159 Wege.** Auto und Mitfahrt verlieren in der
  Bilanz 263 Wege (Abschnitt 6.8). 159 gehen an den Shuttle, 39 frühere Buswege kommen dazu. Rund 140
  weitere Wege wechseln also von Auto und Mitfahrt zu einem anderen Verkehrsmittel, ohne selbst den
  Shuttle zu nutzen. Welche Wege das sind, ist nicht ausgewertet.
- **Der Mittelwert von +15 Minuten täuscht.** Er kommt fast ganz von den 27 Wegen mit drei Stunden
  Wartezeit. Der Median liegt bei null.

**Offen**

- Warum 27 Wege drei Stunden auf einen 342-Kurs warten. Zu prüfen: die Wartezeitregel auf das Umsteigen
  ausdehnen, und ob diese Wege in 60 Iterationen nie neu gewählt wurden.
- Warum frühere Mitfahrer und Autofahrer den Shuttle wählen, obwohl ihr Weg 30 bis 37 Minuten länger
  dauert.
- Warum 85 frühere Buswege auf andere Linien ausweichen statt auf den Shuttle. Für die Stichprobe hat
  `le_locle_ursachen_342.py` das beantwortet (Abschnitt 6.7); für die vollen Läufe braucht das Skript
  den Ausgabefahrplan des Laufs, der nicht eingesammelt wurde.
- Die Zahl der stehen gebliebenen Personen je Lauf (Ereignisdateien auf Piora). Die Differenz der
  abgeschlossenen Wege ist nur ein Näherungswert.
