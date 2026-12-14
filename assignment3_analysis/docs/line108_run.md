# Run for line 108 in Neuchâtel: inputs and hand-over

Written 13 December 2026 for item 7 of `nelli_aenderungsvorschlaege.md` (Nelli: "a run for line 108").
Line 108 was the most conspicuous weak town line of the canton in `le_locle_line_screening.md`.

**State (13 December, evening): run, collected and analysed.** Dry run on Piora at 18:12, three jobs
submitted by Hatim at 18:18, all completed. Results: `../combined/results_line108.md`.

## In short

- **Case:** the 72 runs of bus line 108 (Place Pury – Temple des Valangines) that start between 09:00 and
  14:59 are removed and replaced by an on-demand shuttle at the same stops. Same window as line 342 in Le Locle.
- **No Java change.** The config tool of the fork takes any number of services; the new one is `ntl108`
  (modes `shuttle_ntl108`, `shuttle_ntl108_feeder`).
- **Three runs proposed:** both existing shuttles with their fleets by the 4% rule (Entre-deux-Lacs 2,
  Le Locle 2) and 1, 2 and 3 vehicles for line 108. Reference stays `comb_ref`.
- **One decision is open:** whether the shuttle also serves the railway station (see "Two variants").
- **Expectation from the screening, not a result:** few riders will use the shuttle, because 94% of the
  boardings have another bus line within 20 minutes.

## The case

| | Line 108, 09:00–15:00 | For comparison: line 342, 09:00–15:00 |
|---|---|---|
| Runs removed | 72 | 72 |
| Runs of the line that stay | 124 (last before the window 08:59, first after it 15:06) | 91 |
| Stop calls removed | 648 | 612 |
| Boardings on the removed runs in the reference | 267 | 274 |
| Mean passengers on board | 1.4 | 2.0 |
| Bus cost saved per day, CHF 12.1 per bus-km | 2,280 | 2,493 |
| Shuttle cost per day, 2 vehicles, CHF 60 per vehicle-hour | 750 | 750 |
| Net per day with 2 shuttles | 1,530 | 1,743 |
| Boardings with another line within 20 min | 94% | 23% |

Source: `results/line_screening_canton/` (reference `comb_ref`, iteration 60), script
`investigations/le_locle_line_screening.py`.

Line 108 is 2.6 km long (8 minutes, 13 stop names) and climbs the hillside west of the centre. The model's
walking times do not know the slope, so walking looks better in the model than it is on this line. This
limits what the run can show for riders who switch to walking.

## Two variants of the shuttle

| | `line` (default) | `station` |
|---|---|---|
| Stops | the 17 stop facilities of the removed runs (13 names) | the same plus "gare nord" and "gare sud" (23 facilities, 15 names) |
| Shuttle + train | no | yes, at the 9 platforms of Neuchâtel station |
| Meaning | strict replacement of the bus line | adds a direct ride to the station that line 108 never offered |
| Longest free-flow drive between two stops | 3.4 min | 5.9 min |

Line 108 does not serve the station: its nearest stop (Louis-Favre) is 514 m from the platforms. In Le
Locle the station was a stop of line 342, so the question did not come up there. The `line` variant is the
like-for-like comparison; the `station` variant shows what on-demand service can add. Each variant is a
separate set of runs.

## Settings of the new service

Same as Le Locle unless noted; all other conditions are those of the combined runs (`combined_runs.md`).

| Setting | Value |
|---|---|
| Fleet | 1, 2 or 3 vehicles of 8 seats, starting at Place Pury |
| Service hours | 09:00–15:15 |
| Maximum wait | 10 min |
| Maximum ride | 1.5 × direct + 10 min |
| Stop time | 60 s |
| Walk to a stop | at most 500 m |
| Hub rule | off |
| Shuttle constant | −2.25, shared with the other two shuttles (calibrated for the Entre-deux-Lacs) |
| Fares | zone-exact; every stop lies in zone 10 of Onde Verte |
| Waiting rule | 60 min, as in all runs |

## Files

| File | Content |
|---|---|
| `combined_setup/town_line_inputs.py` | builds the inputs for any bus line and window: cut timetable, stops, fleets, station platforms |
| `results/town_line_inputs/line108_09_15/` | variant `line`: `drt_stops.xml`, `fleet_1/2/3.xml`, both timetables, `stops.csv`, `MANIFEST.json` |
| `results/town_line_inputs/line108_09_15_station/` | variant `station`: the same plus `station_ids.txt` |
| `schedule_without_108_09_15.xml.gz` (in both folders) | reference timetable without the 72 runs of line 108 |
| `schedule_without_342_and_108_09_15.xml.gz` (in both folders) | Le Locle timetable (without the 72 runs of 342) without the 72 runs of line 108 |
| `jobs/piora/line108_runs.sh` | writes the configs and submits the runs; `DRY_RUN=1` only writes and shows them |
| `jobs/piora/collect_outputs.sh` | one change: the statistics files of `shuttle_ntl108` are on the list |

Commands that built the inputs (WSL, from `assignment3_analysis`):

```bash
../../.venv/bin/python combined_setup/town_line_inputs.py --line-name 108 --window 9 15 --key ntl108 --start-stop "Neuchâtel, Place Pury" --fleets 1 2 3 --second-schedule results/le_locle_piora/inputs/fahrplan_ohne_342_09_15.xml.gz schedule_without_342_and_108_09_15.xml.gz --out results/town_line_inputs/line108_09_15
```

```bash
../../.venv/bin/python combined_setup/town_line_inputs.py --line-name 108 --window 9 15 --key ntl108 --start-stop "Neuchâtel, Place Pury" --station "Neuchâtel" --extra-stops "Neuchâtel, gare nord" "Neuchâtel, gare sud" --fleets 1 2 3 --second-schedule results/le_locle_piora/inputs/fahrplan_ohne_342_09_15.xml.gz schedule_without_342_and_108_09_15.xml.gz --out results/town_line_inputs/line108_09_15_station
```

## Checks done (13 December, local)

- **Timetable:** 72 departures removed in each timetable (4,865 → 4,793 and 4,793 → 4,721); no other
  departure changed (compared one by one); no route became empty. Line 342 keeps its 72 runs in the first
  timetable and has none in the window in the second.
- **Stops:** every shuttle stop is a stop facility of both timetables (the fare code needs the id) and lies
  in fare zone 10. 13 of the 17 stop facilities keep their own road link; "St-Honoré" (2 facilities, 8 m)
  and "Place Pury" (2 facilities, 50 m) sit on bus-only links and are attached to the nearest road link.
  In the `station` variant 2 of the 4 "gare nord" facilities move as well (1 and 2 m).
- **Network:** every stop link and the start link exist in the scenario network and in the fixed network of
  the combined runs, and each can be reached from the start link and back; no stop pair is unreachable.
- **Config tool:** `RunAdaptConfigForShuttle` (local jar of the fork) wrote configs for three services and
  for line 108 alone, exit 0. The three default configs differ only in the fleet file of line 108.
- **Job script:** `DRY_RUN=1` locally with a stand-in scenario: 5 configs (default series, `station`
  variant, line 108 alone), right timetable in each, a fleet file that does not exist is refused.

Not checked, because it needs a run: demand, rejections, waits, and whether the MATSim readers accept the
files inside a simulation.

## On Piora (Hatim)

Every job needs Hatim's own confirmations. Nothing here touches `/scratch` outside the new run folders.

1. Copy `results/town_line_inputs/` to `~/abmt/town_line_inputs/`, and `jobs/piora/line108_runs.sh` and
   `jobs/piora/collect_outputs.sh` to `~/abmt/jobs/`.
2. Dry run: `cd ~/abmt/jobs && DRY_RUN=1 bash line108_runs.sh`. It writes
   `config_comb_c-2.25_e2_l2_n1/n2/n3.xml` to `$SCENARIO/dry_run` and submits nothing.
3. Runs: `bash line108_runs.sh` submits 3 jobs (20 CPUs, 100 GB each, piora7 and piora8), jar `fdffb57`.
   For the `station` variant: `VARIANT=station bash line108_runs.sh` (run names end in `st`).
4. Collect: `bash collect_outputs.sh comb_c-2.25_e2_l2_n1 comb_c-2.25_e2_l2_n2 comb_c-2.25_e2_l2_n3`, then
   copy `collect/` to `scenario_inputs/runs/` as before.

The three runs also contain the Entre-deux-Lacs and Le Locle shuttles with 2 vehicles each. That is the
"2 + 2" main case that `results_rerun_window.md` lists as open, here with a third shuttle in another town.
To keep the main case free of the third shuttle, line 108 can run alone: `bash line108_runs.sh 60
"c-2.25:0:0:1 c-2.25:0:0:2 c-2.25:0:0:3"` (line 342 then runs all day).

## After the run

The runs were submitted by Hatim on 13 December at 18:18 (jobs 104054–104056, `combined_runs.md`). Once
their outputs are in `scenario_inputs/runs/`, from `assignment3_analysis/combined` in WSL:

```bash
~/projects/AgentBased/.venv/bin/python measures.py --service-map service_map_line108.json --reference ~/projects/AgentBased/scenario_inputs/runs/comb_ref --runs ~/projects/AgentBased/scenario_inputs/runs/comb_c-2.25_e2_l2_n1 ~/projects/AgentBased/scenario_inputs/runs/comb_c-2.25_e2_l2_n2 ~/projects/AgentBased/scenario_inputs/runs/comb_c-2.25_e2_l2_n3 --out results/line108/measures
```

The same call with `winners_losers.py` and `costs.py` (output folders `results/line108/winners_losers` and
`results/line108/costs`).

- `combined/service_map_line108.json` (new) describes the three services for the `combined/` scripts;
  `common.py` is unchanged. Tested on `comb_c-2.25_e3_l2_w` with `--services edl lelocle`: the map loads
  and the Le Locle numbers equal those of `results_rerun_window.md` (263 trips, 22 by shuttle).
- In the scripts' tables the rows of service `ntl108` under "line 342" mean the removed runs of line 108
  (the label is fixed in `measures.py`; the file is `line342.csv`).
- Residents within 500 m of a line 108 stop: 10,690 (Le Locle 6,460, Entre-deux-Lacs 8,650), the base of
  "requests per 1,000 residents".
- `investigations/le_locle_line_screening.py --run <run> --check-line 108 --check-window 9,15` adds the
  former riders by the screening's classes (other line nearby, ride length).
- The fleet for line 108 is the smallest of the three that rejects at most about 4%.
- The 2 + 2 main run without line 108 (`comb_c-2.25_e2_l2_w`) has the same config except for line 108, so
  the difference between an n-run and it isolates the effect of line 108.

## Limits

- The constant −2.25 was calibrated for the Entre-deux-Lacs shuttle against Mokumflex. Whether it fits an
  inner-city hillside line is not known.
- Walking times ignore the slope (see above).
- The window 09:00–15:00 is taken over from Le Locle. Line 108 is weak all day (1.6 passengers on board
  over 196 runs), so a longer window is a possible later case.
