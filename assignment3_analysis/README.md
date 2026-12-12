# Assignment 3 — public transport lines and on-demand shuttles

Analysis scripts for the final project. They read simulation outputs from a data
folder passed as an argument; no data or results are stored in this repository.
The write-ups are in `docs/`: [preliminary_findings.md](docs/preliminary_findings.md) (step 1, underused
lines) and [gap_analysis.md](docs/gap_analysis.md) (step 2, places and trips that public transport serves badly).
[findings_so_far.md](docs/findings_so_far.md) combines both into one paper with the options for the problem definition.

## Step 1: line evaluation

`line_evaluation.py` computes, for every public transport line in a MATSim run,
its daily departures, vehicle-km and vehicle-hours, boardings and passenger-km,
average passengers on board (passenger-km / vehicle-km), load factor, the daily
load on its weakest and busiest sections, and the same measures by time of day.
Demand is scaled from the 10% sample to full size.

From this folder, with the scenario copy `scenario_inputs/` next to the repository:

```bash
python -m pip install -r requirements.txt
python line_evaluation.py --scenario ../../scenario_inputs --out results/line_evaluation
python line_evaluation_plots.py --tables results/line_evaluation --boundary ../../scenario_inputs/Boundary/neuchatel.shp --figures docs/figures
```

The scenario folder must contain `Boundary/` and `simulation_output/` with
`output_transitSchedule.xml.gz`, `output_transitVehicles.xml.gz`,
`output_network.xml.gz` and `output_legs.csv.gz`. Only the public transport legs
are used, and the person column is never read.

Tables are written to `results/`, which Git ignores, like all data and CSV files
(see `.gitignore`). The figures go to `docs/figures/`, the one exception: they
illustrate the write-ups and contain only line-level totals.

## Step 2: where public transport serves people badly

Four scripts, run in this order from this folder:

```bash
python service_quality.py --scenario ../../scenario_inputs     --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg --are-year 2026 --out results/service_quality
python trip_gaps.py --scenario ../../scenario_inputs     --jar ../../abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar --out results/trip_gaps
python gap_summary.py --scenario ../../scenario_inputs --results results --out results/gap_summary     --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg
python gap_plots.py --results results --boundary ../../scenario_inputs/Boundary/neuchatel.shp --figures docs/figures
```

- `service_quality.py` computes the public transport quality classes (ÖV-Güteklassen, ARE 2022 method)
  from the model timetable and assigns them to residents' homes and other activity locations. With
  `--are-gpkg` it takes the rail hubs from the official ARE layer and compares the result with it.
  The official layer is public: data.geo.admin.ch, collection `ch.are.gueteklassen_oev`, item
  `gueteklassen_oev_2026` (file `gueteklassen_oev_2026_2056.gpkg.zip`, unzipped to `reference_data/are_2026/`).
  The 2026 edition matches the model's 2026 timetable.
- `trip_gaps.py` routes every trip of at least 1 km inside the canton by public transport and by car
  with the eqasim batch routers (`RunBatchPublicTransportRouter`, `RunBatchRoadRouter`) and marks trips
  without a connection. It needs Java 21 or newer and the eqasim jar built with
  `mvn -Pstandalone package` in `abmt2026-projectcode/switzerland`. The routing config it writes keeps
  only input files that exist in the scenario folder, so travellers' plans are never loaded.
  Routing about 30,000 trips takes a few minutes on a laptop.
- `gap_summary.py` groups homes into settlements and sums both views per settlement. With `--are-gpkg` it
  uses the official classes at the homes; without it, the classes computed from the model timetable.
- `gap_plots.py` draws `map_gaps.png` and `no_connection_by_hour.png`.

They read `simulation_output/output_activities.csv.gz` and `output_trips.csv.gz` in addition to the
files of step 1, without the person column. All tables go to the ignored `results/` folder; the
figures show settlement totals only (at least 30 residents, centres rounded to 100 m).


## Step 3: the shuttle (inputs, simulation, results)

The design of the Entre-deux-Lacs shuttle and all of its code (Python here, Java in
`abmt2026-projectcode/.../ch_cmdp/shuttle/`) are explained in [shuttle_code_guide.md](docs/shuttle_code_guide.md),
with the order in which the pieces run. Decisions, findings and open points so far are collected in
[shuttle_progress.md](docs/shuttle_progress.md).

Inputs, from this folder:

```bash
python stop_coverage.py --scenario ../../scenario_inputs --results results --out results/stop_coverage \
    --are-gpkg ../../reference_data/are_2026/OeV_Gueteklassen_ARE.gpkg
python stop_placement.py --scenario ../../scenario_inputs --results results --out results/stop_placement \
    --statpop ../../reference_data/statpop_2025/statistik-bevoelkerung_haushalte_2025_ha_2056.csv \
    --statpop-check ../../reference_data/statpop_2023/statistik-bevoelkerung_haushalte_2023_ha_2056.csv
python shuttle_inputs.py --scenario ../../scenario_inputs --results results --out results/shuttle_inputs
```

`shuttle_inputs.py` writes the DRT stops file (with the hubs), one vehicles file per fleet size, the train
platforms where the feeder mode transfers, and a map. Before using the cluster, the whole Java chain can be
tested on invented agents (no personal data, about 5 minutes):

```bash
bash jobs/run_synthetic_smoke_test.sh /tmp/shuttle_smoke
```

The simulation runs on the Piora cluster with the scripts in `jobs/piora/` (usage at the top of each file:
`prepare.sbatch`, then `timing_test.sh`, `shuttle_test.sh`, `submit_runs.sh`, `variants.sh`,
`collect_outputs.sh`). The results are evaluated with:

```bash
python shuttle_results.py --runs ../../scenario_inputs/runs --reference reference --policies f2 f4 f6 f8 \
    --scenario ../../scenario_inputs --stops results/shuttle_inputs/shuttle_stops.csv --out results/shuttle_results
```

It reads the trips and legs files of each run without the person and trip ID columns.
