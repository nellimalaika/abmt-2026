# Le Locle in voller Grösse auf Piora: Vorbereitung

Stand 11. Dezember 2026, 01:15 Uhr. Vorbereitet, lokal getestet, nach Piora kopiert und eingereicht:
Slurm-Jobs 102136 (`lelocle_b0regel`), 102137 (`lelocle_f4`), 102138 (`lelocle_f6`), 102139
(`lelocle_f8`) und 102140 (`lelocle_f10`). Eingereicht von Claude nach drei Bestätigungen von Nelli.
Alle fünf Läufe liefen bis Iteration 60 (1:56 bis 2:20 Stunden, höchstens 52 GB). Die vereinbarten
Ergebnisdateien sind eingesammelt und liegen in `scenario_inputs/runs/lelocle_*`; die Auswertung steht
im Review, Abschnitt 6.8. Die Ereignisdateien liegen noch auf Piora.

## Was gerechnet wird

Die Variante S2 mit Wartezeitregel (Review, Abschnitt 6.7) wird nicht mehr mit der 10%-Stichprobe
gerechnet, sondern mit der zehnfach geklonten Bevölkerung, so wie die Läufe für Entre-deux-Lacs
(`docs/shuttle_main_runs.md`). Fünf Läufe, je 60 Iterationen:

| Lauf | Fahrplan | Shuttle | Wartezeitregel |
|---|---|---|---|
| `lelocle_b0regel` | Original | keiner | 60 min |
| `lelocle_f4` | ohne die 72 Kurse der Linie 342 (09:00–15:00) | 4 Fahrzeuge | 60 min |
| `lelocle_f6` | wie oben | 6 Fahrzeuge | 60 min |
| `lelocle_f8` | wie oben | 8 Fahrzeuge | 60 min |
| `lelocle_f10` | wie oben | 10 Fahrzeuge | 60 min |

Alle Fahrzeuge haben 8 Plätze, sind von 09:00 bis 15:15 im Dienst und starten am Bahnhof Le Locle
(Link 1781816), wie in den 10%-Läufen. `lelocle_b0regel` ist die Vergleichsbasis: Die Shuttle-Läufe
werden nur mit diesem Lauf verglichen, nicht mit Hatims Referenzlauf ohne Regel.

**Warum 4 bis 10 Fahrzeuge:** In der 10%-Stichprobe gab es 42 Anfragen in gut sechs Stunden. Mit der
vollen Bevölkerung sind etwa 420 zu erwarten, also rund 70 je Stunde. Zwei Fahrzeuge reichten für
7 Anfragen je Stunde. Die Reihe 4, 6, 8, 10 soll zeigen, ab welcher Flotte kaum noch Anfragen
abgelehnt werden. Die Zahl 420 ist eine Hochrechnung, kein Ergebnis.

## Was gleich bleibt und was sich ändert

Gleich wie in den 10%-Läufen vom 10. Dezember: das Verhaltensmodell des Shuttles, die 33 Halte, die
vier Bahn-Haltepunkte, der Zugangsradius von 500 m, die Wartezeitregel und die Java-Erweiterung
`LeLocleShuttle` aus `le_locle_drt_integration.py`.

Anders, und gleich wie bei Entre-deux-Lacs:

- **Bevölkerung:** die geklonten Agenten, die `prepare.sbatch` am 9. Dezember auf Piora geschrieben
  hat (aus den Baseline-Ausgaben, Faktor 10). Basis jeder Le-Locle-Konfiguration ist
  `config_reference.xml` im Szenario-Ordner auf Piora.
- **Netz:** das Eingabenetz. Die kalibrierten Geschwindigkeiten und Kapazitäten werden beim Start
  angewendet und während des Laufs nicht nachgeführt (`eqasim:networkCalibration`, `activate=true`,
  `calibrate` leer). Die 10%-Läufe nutzten das Ausgabenetz der Baseline, dessen Kapazitäten auf die
  Stichprobe zugeschnitten sind.
- **Stichprobengrösse:** 1.0 (Strassenkapazitäten und Fahrzeuggrössen im ÖV in voller Grösse).
- **Ausgaben:** Ereignisse und Agenten nur in Iteration 0 und 60.

## Änderungen an den Skripten

`le_locle/le_locle_drt_integration.py` (Java-Teil). Der Ablauf auf dem Mac ist unverändert: Die
B0-Konfiguration mit Regel, die das Skript aus Nellis `config_B0.xml` schreibt, ist zeichengleich mit
der vom 10. Dezember.

1. Die Sperre gegen laufende Kalibrierung lässt die Netzkalibrierung zu, wenn `calibrate` leer ist.
   Jede andere aktive Kalibrierung wird weiterhin abgelehnt.
2. `prepare` und `prepare-b0` nehmen nach den festen Argumenten MATSim-Optionen
   `--config:modul.parameter wert` an, `prepare` zusätzlich `--drt-threads N`. Damit setzen die
   Piora-Skripte den Fahrplan ohne die 72 Kurse, die Schreibintervalle und 8 Rechenkerne für die
   Fahrzeugzuteilung. Ohne `--drt-threads` nimmt MATSim die Kernzahl der Maschine, die die
   Konfiguration schreibt (Login-Knoten: 128), und der Lauf bricht beim Start ab.
3. Mehr als 60 Iterationen werden auch über eine Option abgelehnt.

Neu:

| Datei | Zweck |
|---|---|
| `le_locle/le_locle_piora_paket.py` | baut das Paket für Piora: Java-Quelltext, Fahrplan ohne die 72 Kurse, Halte, Flottendateien, Job-Dateien, `MANIFEST.json` mit Prüfsummen |
| `jobs/piora_le_locle/le_locle_env.sh` | Einstellungen (liest `~/abmt/jobs/piora_env.sh`) |
| `jobs/piora_le_locle/prepare_le_locle.sh` | kompiliert die Erweiterung und schreibt die fünf Konfigurationen |
| `jobs/piora_le_locle/submit_le_locle.sh` | reicht die Läufe ein; `DRY_RUN=1` zeigt sie nur an |
| `jobs/piora_le_locle/run_le_locle.sbatch` | ein Lauf: 20 Kerne, 100 GB, Java mit 90 GB |
| `jobs/piora_le_locle/collect_le_locle.sh` | sammelt die erlaubten Ausgabedateien nach Namen |
| `jobs/run_le_locle_smoke_test.sh`, `le_locle/le_locle_smoke_agents.py` | lokaler Probelauf mit erfundenen Agenten |

Das Paketskript entfernt die Kurse nach derselben Regel wie `le_locle_szenario_fahrplan.py` (Linie
`92-342-j26-1`, geplante Abfahrt 09:00 ≤ t < 15:00) und bricht ab, wenn es nicht genau 72 sind, wenn
sich eine andere Abfahrt ändert, wenn die Halte-Datei nicht genau die 33 Halte dieser Kurse enthält
oder wenn ein Halt nicht auf einem Strassenlink für Autos liegt.

## Ablauf

Die Schritte 1 bis 6 sind erledigt (11. Dezember). Offen ist Schritt 7, sobald die Läufe durch sind.
Die Schritte auf Piora brauchen Hatims Konto und das VPN.

1. **Halte-Datei von Nelli** (erledigt am 11. Dezember). `drt_halte_2561823.xml` aus
   `S_eingaben_20261210_173129_441078`: 33 Haltestellen mit Koordinaten und Strassenlinks, keine
   Personendaten. Die Zuordnung der Halte zu Strassenlinks stammt aus Nellis Planungsschritt.
   SHA-256: `cf00661949782540e5198cac684729550b6dd4a6e447e37836281f2d9245e109`.
2. **Paket bauen** (erledigt, liegt in `results/le_locle_piora/`). Zum Neubauen in WSL, in
   `assignment3_analysis/`, mit einem neuen Zielordner:

   ```bash
   ~/projects/AgentBased/.venv/bin/python le_locle/le_locle_piora_paket.py --stops-file results/le_locle_piora/inputs/drt_halte.xml --output-dir <neuer Ordner>
   ```

3. **Nach Piora kopieren** (VPN an):

   ```bash
   rsync -a results/le_locle_piora/ Piora:abmt/le_locle/
   ```

4. **Konfigurationen schreiben** (auf Piora, Login-Knoten, etwa eine Minute, liest keine Agenten):

   ```bash
   bash ~/abmt/le_locle/jobs/prepare_le_locle.sh
   ```

5. **Anzeigen, was eingereicht würde:**

   ```bash
   DRY_RUN=1 bash ~/abmt/le_locle/jobs/submit_le_locle.sh
   ```

6. **Einreichen.** Vorher `df -h /scratch` prüfen: Jeder Lauf schreibt zwei Ereignisdateien von
   mehreren GB.

   ```bash
   bash ~/abmt/le_locle/jobs/submit_le_locle.sh
   ```

   Die fünf Läufe verteilen sich auf piora7 und piora8. Die geklonten Läufe für Entre-deux-Lacs
   brauchten 2:00 bis 3:40 Stunden und höchstens 76 GB.
7. **Einsammeln und heimkopieren:**

   ```bash
   bash ~/abmt/le_locle/jobs/collect_le_locle.sh lelocle_b0regel lelocle_f4 lelocle_f6 lelocle_f8 lelocle_f10
   ```

   ```bash
   rsync -av Piora:/scratch/hatim1709/abmt_shuttle/collect/ ~/projects/AgentBased/scenario_inputs/runs/
   ```

   Kopiert werden dieselben Dateitypen wie bei Entre-deux-Lacs. Die Dateien mit einer Zeile je Person
   (`output_drt_legs_*`, `output_drt_rejections_*`, `output_drt_detours_*`,
   `eqasim_feeder_drt_trips.csv`), die Agenten- und Haushaltsdateien stehen auf keiner Liste.

`prepare_le_locle.sh` und `run_le_locle.sbatch` überschreiben nichts: Gibt es eine Konfiguration oder
einen Ausgabeordner schon, brechen sie ab.

## Tests

Alle Tests liefen am 11. Dezember lokal in WSL, ohne Bevölkerungsdaten.

1. **Java-Teil.** Kompiliert gegen die JAR des Zweigs `shuttle` (c2dbac9), auch mit `--release 21`
   (auf Piora läuft Java 21).
2. **Mac-Ablauf unverändert.** Aus Nellis `config_B0.xml` entstehen dieselben Konfigurationen wie
   vor der Änderung (B0 mit Regel und Shuttle, Vergleich Zeile für Zeile). 61 Iterationen und die
   alte Argumentzahl werden weiterhin abgelehnt.
3. **Konfigurationen auf Hatims geklonter Referenz.** Als Basis diente `output_config.xml` des
   Referenzlaufs. B0 mit Regel unterscheidet sich von ihr nur durch die Regel, den Ausgabeordner und
   das Überschreibverbot. Die Shuttle-Konfiguration hat Stichprobengrösse 1.0, den Fahrplan ohne die
   72 Kurse, die Flottendatei, 8 Kerne für die Fahrzeugzuteilung und Schreibintervall 60.
4. **Ablehnungen.** Netzkalibrierung mit nicht leerem `calibrate`, unbekannte Optionen, 61 Iterationen
   über eine Option und `--drt-threads` für B0 werden abgelehnt, ohne dass eine Datei entsteht. Das
   Paketskript lehnt Halte-Dateien ohne Dokumenttyp und Halte auf Links ohne Autoverkehr ab.
5. **Probelauf mit erfundenen Agenten** (`jobs/run_le_locle_smoke_test.sh`, Nellis Halte-Datei,
   100 erfundene Agenten in Le Locle, zweifach geklont). Der Test baut `config_reference.xml` mit
   denselben Programmen wie `prepare.sbatch` und ruft dann die Piora-Skripte selbst auf:
   `prepare_le_locle.sh`, `submit_le_locle.sh` im Probemodus, `run_le_locle.sbatch` für B0 mit Regel
   und für einen Shuttle-Lauf mit 2 Fahrzeugen (je Iterationen 0 bis 2), `collect_le_locle.sh`. Beide
   Läufe liefen durch. Der Shuttle hatte 12 Fahrten in Iteration 1 und 18 in Iteration 2, ohne
   Ablehnung. Die Netzkalibrierung wurde beim Start angewendet. Ein zweiter Aufruf von `prepare` und
   ein zweiter Start desselben Laufs wurden abgelehnt. Die eingesammelten Ordner enthalten 18 und 28
   Dateien, keine davon mit einer Zeile je Person aus den Shuttle-Protokollen.
6. **Paket.** Java-Quelltext, Halte, Bahn-Haltepunkte, Job-Dateien und Fahrplaninhalt des Probelaufs
   sind identisch mit `results/le_locle_piora/`.

Nicht getestet: ein Lauf in voller Grösse (Laufzeit, Speicher) und Slurm selbst. Die Werte dafür
(20 Kerne, 90 GB für Java) stammen aus den Läufen für Entre-deux-Lacs. Der Probelauf sagt nichts über
die Nachfrage aus, die Agenten sind erfunden.

## Offen

- Schritt 7: Ergebnisse einsammeln, heimkopieren und gegen `lelocle_b0regel` auswerten.
- Die Flottenreihe beruht auf der Hochrechnung von 42 auf 420 Anfragen. Lehnt auch die Flotte mit
  10 Fahrzeugen viele Anfragen ab, oder reicht schon die mit 4, wird die Reihe verschoben.
- Alle Fahrzeuge starten am selben Link am Bahnhof. Bei 10 Fahrzeugen ist das eine Vereinfachung.
- Die Auswertung der früheren Busfahrgäste (`le_locle_gewinner_verlierer.py`,
  `le_locle_ursachen_342.py`) braucht die Ereignisdateien. Dafür `collect_le_locle.sh --events`
  verwenden; die Dateien haben mehrere GB je Lauf.
- Die offenen Punkte aus Abschnitt 6.7 des Reviews gelten weiter (Bewertung des Zubringers mit
  Maximalwerten, Shuttle für frühere Mitfahrer, die Fahrt mit 775 s Wartezeit).
