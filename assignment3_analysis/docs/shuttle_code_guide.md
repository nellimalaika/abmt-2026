# Shuttle code guide (Task 3, group 1)

This guide explains all the code for the Entre-deux-Lacs on-demand shuttle: what each file does, which
design decision it implements, and in which order the pieces run. It is meant for reading the code file by
file. Paths are relative to the workspace folder `AgentBased/`. The decisions behind the code, the test
results and the open points are summarised in [shuttle_progress.md](shuttle_progress.md).

Two code bases are involved:

- `abmt-2026/assignment3_analysis/` (team repository): Python scripts that prepare the shuttle inputs and
  evaluate the runs, and the job scripts for the Piora cluster.
- `abmt2026-projectcode/` (course simulation code, eqasim/MATSim): the Java code of the shuttle in
  `switzerland/src/main/java/org/eqasim/switzerland/ch_cmdp/shuttle/` and two small changes to course
  files. This folder is not under version control yet (it is to be forked on GitHub).

## 1. The pipeline

| Step | Where | What | Output |
|---|---|---|---|
| 1 | local, Python | `stop_coverage.py`, `stop_placement.py`: existing stops in the area, new stops for the walking limit | `results/stop_coverage/`, `results/stop_placement/` |
| 2 | local, Python | `shuttle_inputs.py`: stops on road links, hubs, fleets, feeder platforms | `results/shuttle_inputs/` |
| 3 | local | `synthetic_smoke_test.py` + `jobs/run_synthetic_smoke_test.sh`: the chain of step 4 and one run, on 100 invented agents and a stand-in for the baseline outputs | a 3-iteration test run |
| 4 | Piora | `jobs/piora/prepare.sbatch`: agents from the baseline's output plans, cloned x10 and taken x1 for the 10% timing run (`RunCloneAgents`); run configs (`RunAdaptConfigForShuttle`) | `cloned_*`, `uncloned_*`, `config_*.xml` in the scenario folder |
| 5 | Piora | `timing_test.sh`, `shuttle_test.sh`: time and memory per iteration, a short shuttle run | test runs |
| 6 | Piora | `submit_runs.sh`: reference + fleets 2/4/6/8, 60 iterations each; `calibration.sh`: shuttle constant on the 10% sample; `fleet_runs.sh`: fleets at the calibrated constants; `variants.sh`: open, surcharge, waiting time at one fleet and constant | one folder per run |
| 7 | Piora → local | `collect_outputs.sh`: copy the agreed output files by exact name | `scenario_inputs/runs/<run>/` |
| 8 | local, Python | `shuttle_results.py`: mode shift, use, service, fleet, costs; `calibration_results.py`: shuttle constant | `results/shuttle_results/`, `results/calibration/` |

Steps 4 to 6 need the baseline's output plans and households (personal data). Nelli and Hatim run them;
Claude does not open these files or any output that contains persons, plans or households.

**What every run starts from** (course team, 8 December 2026; built into step 4). Reference and shuttle runs
start alike, so that the shuttle is the only difference:

| | What | Why |
|---|---|---|
| Agents | The baseline's `output_plans.xml.gz`, with its `output_households.xml.gz` and `output_vehicles.xml.gz`; only the selected plan per agent; cloned x10 (main runs) or x1 (10% timing run) | The agents' plans after the baseline's 60 iterations, and each person's calibrated car constant (`carASC`), which the run keeps (`resetAgentAscsToZero=false`, nothing recalibrated) |
| Road network | The input network `neuchatel_network.xml.gz`, not the baseline's `output_network.xml.gz` | The network calibration stays active (nothing updated) and applies the calibrated speed factors at the start of every run, as in the baseline; on the output network they would be applied twice. Capacities are corrected for each run's sample size |
| Settings | `neuchatel_config.xml` + `RunAdaptConfigForShuttle` | The course config is the baseline's config except for the calibration (`calibrate` = "agent,subpopulations" there, "" here) and the number of iterations (checked against the baseline's `output_config.xml`) |
| Iterations | 60 (0 to 60), `LAST_ITERATION` in `piora_env.sh` | As the baseline; `StrategyWeightDecay` then follows the baseline's replanning schedule |

## 2. Design decisions and where the code implements them

| Decision | Code |
|---|---|
| Service 05:00 to 00:30 | `shuttle_inputs.py` `SERVICE_START`/`SERVICE_END` → vehicle start/end times in `fleet_<n>.xml`. Agents cannot book outside these hours: eqasim's `LegTimeConstraint` reads them from the fleet file. |
| Max wait 15 min; max travel time 1.5 x direct + 10 min; reject if violated | `RunAdaptConfigForShuttle.addShuttle` → DRT `maxWaitTime`, `maxTravelTimeAlpha`, `maxTravelTimeBeta`, `rejectRequestIfMaxWaitOrTravelTimeViolated`. Command-line options `--max-wait-min`, `--alpha`, `--beta-min`. |
| Rejections below 5 % | Checked after the runs: `shuttle_results.py` → `rejection_rate` (from the DRT statistics). |
| Stop time 60 s | `addShuttle` → DRT `stopDuration` (`--stop-duration-s`). |
| Max walk 550 m | `addShuttle` → DRT `maxWalkDistance` (`--max-walk-m`); `ShuttleModule.provideShuttleStops` reads the same value, so mode availability and constraints use the same limit. |
| 8-seat minibuses | `shuttle_inputs.py` `SEATS` → capacity in the fleet files. |
| Stop-based: 28 existing + 5 new stops, 13 hubs | `shuttle_inputs.py` → `shuttle_stops.xml` (DRT `transitStopFile`), hub flag as stop attribute `hub`. |
| Many to few (hub rule) | `ShuttleConstraint.validateAfterEstimation`, switched by `ShuttleConfigGroup.useHubRule`. Open variant: `--use-hub-rule false`. |
| Shuttle-only and feeder (shuttle + train) | Two modes: `shuttle` (DRT) and `shuttle_feeder` (eqasim feeder). `ShuttleModeAvailability` offers both; `RunAdaptConfigForShuttle.addFeeder` configures the feeder with the station platforms from `feeder_station_ids.txt`. |
| Fare = normal PT ticket, nothing extra with a train | `ShuttleCostModel`. |
| Surcharge CHF 2 to 3 (sensitivity) | `ShuttleConfigGroup.surcharge_CHF` (`--surcharge-chf`), `variants.sh`. |
| Valued like public transport | `ShuttleUtilityEstimator`, with expected waiting and riding times from `ShuttlePredictor`. |
| Tune only the fleet size (2/4/6/8 at constant 0; 1/2/3/4/6 at the calibrated constants) | `shuttle_inputs.py` `FLEETS`, `prepare.sbatch`, `submit_runs.sh`, `fleet_runs.sh`. Maximum wait 10/20 min: `variants.sh <fleet> <constant> 60 2.5 waits`. |
| Cost cases: human-driven, volunteer-driven, automated | `shuttle_results.py` `COST_CASES`: CHF 60 and 35 per vehicle-hour all-in (set 11 December, `shuttle_reference_services.md` section 5); automated still None, and a case without rates is skipped. `costs.csv` gives cost per day and per ride served. |
| Full-size demand for the fleet | `AgentCloner`/`RunCloneAgents` (10 copies of each agent); `RunAdaptConfigForShuttle.adaptBase` sets sample size 1.0. |
| Compare with a reference run with the same settings | `RunAdaptConfigForShuttle.adaptBase` is applied to the reference (`--shuttle false`) and to every shuttle run. |

## 3. Java code, in reading order

All files are in `abmt2026-projectcode/switzerland/src/main/java/org/eqasim/switzerland/ch_cmdp/shuttle/`
unless stated otherwise.

### How eqasim chooses modes (background)

Each iteration, 5 % of the agents choose new modes for a whole tour (discrete mode choice). For every
candidate mode of every trip, eqasim
1. checks the trip constraints before routing (cheap filters),
2. routes the trip,
3. checks the constraints again with the route,
4. computes a utility from predictor variables (times, cost, person attributes),
5. draws a combination of modes for the tour from a multinomial logit model.

Our code plugs into this at named slots: mode availability (which modes a person may use), trip constraints,
utility estimators and cost models. The config refers to them by name; `ShuttleModule` binds the names.

### ShuttleConfigGroup.java

The config group `shuttle`: everything the standard DRT and feeder groups do not cover. Its presence in a
config switches the shuttle code on. Fields: `mode` (`shuttle`), `feederMode` (`shuttle_feeder`, empty = no
feeder), `useHubRule`, `fare_CHF` 4.40 and `fareHalf_CHF` 2.30 (Onde Verte, 1 to 2 zones),
`surcharge_CHF`, `delayShare` (see `ShuttlePredictor`), `alpha_u` (shuttle constant, 0; added once per
shuttle ride, also on the shuttle part of a shuttle + train trip), `valueStationWait` and `valueTransfer`
(both true; see `ShuttleFeederUtilityEstimator`).

### ShuttleStops.java

Reads `shuttle_stops.xml` and answers two questions: is a place within walking distance of any stop
(straight line, as the DRT router measures it), and is a link a hub link. Hubs are kept as links because a
DRT route records its start and end link, not the stop.

### ShuttleModeAvailability.java

Wraps the Swiss mode availability and adds `shuttle` and `shuttle_feeder` for persons who have at least one
trip starting or ending near a stop. Restricting it keeps the mode choice fast: every extra mode multiplies the
tour combinations for everybody. Freight agents (mode `truck`) are left unchanged. eqasim's own feeder wrapper
is not used because it hides the DRT mode, and we want shuttle-only trips too.

### ShuttleConstraint.java

- Before routing: a shuttle-only trip needs both ends near a stop; a feeder trip needs one end near a stop.
- After routing: if the hub rule is on, a shuttle-only trip must start or end at a hub link. Feeder trips
  always end or start at a station.

- After estimation: shuttle and feeder options whose utility was not a valid number are removed (they
  carry the marker `ShuttleDiagnostics.INVALID_UTILITY`, see below).

Trips that the router turns into pure walking are removed by eqasim's `DrtWalkConstraint` and
`FeederConstraint`, which `RunAdaptConfigForShuttle` also lists.

### ShuttlePredictor.java

When the mode choice evaluates a shuttle trip, the ride has not happened. The router knows the direct ride
time and the service promise: arrive at most `alpha x direct + beta` after the request, wait at most 15 min.
The predictor assumes a share `delayShare` (0.5) of the slack is used, first as waiting (up to the maximum
wait), the rest as detour:

```
delay = delayShare x max(0, maxTravelTime - directRide)
wait  = min(maxWait, delay)
ride  = directRide + delay - wait
```

eqasim's default DRT predictor counts the maximum wait and the maximum travel time together, which counts
the waiting twice. `TestShuttlePredictor` checks the formula. After the shuttle test run, compare the
predicted waits and detours with the observed ones and adjust `delayShare` if they differ clearly.

### ShuttleCostModel.java

The fare as the mode choice sees it:
- shuttle part of a feeder trip: only the surcharge (the train ticket covers the shuttle, and
  `SwissPtCostModel` prices the train part);
- shuttle-only trip: free with the same passes as in `SwissPtCostModel` (general abonnement, under 6,
  junior card, Gleis 7 at night, regional pass within its radius around home); otherwise CHF 4.40, or 2.30
  with a half-fare card or up to age 16; plus the surcharge.

`isFeederSegment` tells the two cases apart by the routing mode the router writes on every leg.

### ShuttleUtilityEstimator.java

Extends the Swiss public transport estimator. A shuttle-only trip gets the whole PT utility (constant, person
and trip terms, times, fare) with the shuttle's times from `ShuttlePredictor`, plus `alpha_u`. For the
shuttle part of a feeder trip, eqasim's feeder estimator adds our value to the PT utility of the train part,
which already contains the constant and the person terms. So only `alpha_u`, the times and the surcharge are
added there. Following Schlenther and Nagel (2025, Kelheim), the shuttle uses the PT parameters. With the
calibrated parameters a minute of waiting weighs much less than a minute in the vehicle (-0.02 against
-0.231, both per 10 minutes: the Swiss utility divides times by `timeScale_min` = 10); this is one of the
questions for the course team.

### ShuttleFeederUtilityEstimator.java

eqasim's estimator for feeder trips (`DefaultFeederDrtUtilityEstimator`: PT utility of the train part plus
our shuttle utility of each shuttle part), with four additions:
- **Rounding.** The train part is routed from the moment the shuttle arrives, a time with a fraction of a
  second. The SBB rail router counts in whole seconds, so the walk from the shuttle stop to the platform can
  last between -1 and 0 s. The Swiss PT utility raises walking time to the power 0.449, which is not a
  number for a negative time, and the whole feeder option became invalid. Such legs now count as 0 s, for
  the utility only (the plan is unchanged). Ordinary PT trips start at whole seconds and were never affected.
- **Wait at the station** (added 10 December; `valueStationWait`, on by default, `--value-station-wait
  false` switches it off). eqasim's PT predictor leaves out the wait before the first vehicle, which after
  a shuttle ride is a real wait at the station (open assumption 8). It is added for every train part that
  follows a shuttle part: the routed wait (boarding time of the first train minus the train leg's start,
  which is the shuttle's latest promised arrival) plus the part of the shuttle leg that `ShuttlePredictor`
  does not expect to be used (leg duration minus expected wait and ride: the shuttle on average arrives that
  much earlier). Valued with the PT waiting parameters on top of the train part's other waits. The wait
  after the train, before the shuttle home, is already the shuttle's own waiting time. Tested in
  `TestShuttleFeederUtilityEstimator`.
- **Change between shuttle and train** (added 10 December; `valueTransfer`, on by default,
  `--value-transfer false` switches it off). A bus + train trip pays the PT line-switch term for its change
  (−0.438 × switches^1.0394, about 19 minutes in the vehicle). eqasim values the train part of a feeder trip
  alone, where the change from or to the shuttle does not appear, so it was free. Each change between a
  shuttle ride and the train part (to the train, from the train, or both) is now added to the line switches
  inside the train part and valued with the same term. Parts without a shuttle ride (walking only) count
  neither as a change nor for the station wait.
- **Guard.** If the sum is still not a valid number, `ShuttleDiagnostics` logs each part and the option is
  made unavailable.

`ShuttleModule` installs it in place of eqasim's estimator, under the name the config already uses, so the
configs did not change.

### ShuttleDiagnostics.java

Why it exists: the discrete mode choice is meant to skip an option with an invalid utility (NaN or
infinite) and log a warning. But the code that writes the warning uses an index that only fits an agent's
first tour; for later tours it throws, the replanning thread dies and MATSim stops (first shuttle test on
Piora, 9 December). So the shuttle estimators never pass an invalid utility on. They pass
`INVALID_UTILITY` (-10,000, finite) instead, and `ShuttleConstraint` removes options that carry it. The log
lines (`[ShuttleDiagnostics]`) give the kind of option, the utility terms, the variables and the legs
(modes, durations, the DRT route's direct ride, maximum travel time and maximum wait); never person IDs,
locations or clock times. The first 20 cases of each kind are logged in full; every iteration ends with a
count per kind ("no invalid shuttle utilities" when there are none).

### ShuttleMainModeIdentifier.java

Decides the `main_mode` column of `output_trips.csv` and the mode statistics. MATSim's default fails on
feeder trips (it does not know the mode `shuttle`). This class returns the routing mode for shuttle and
feeder trips and asks MATSim's default for all other trips. The reference run uses MATSim's default, so all
other trips are labelled the same way in both runs. (A pure routing-mode rule would label a walk-only PT trip
"pt" in the shuttle runs and "walk" in the reference.) `TestShuttleMainModeIdentifier` checks both cases.

### ShuttleModule.java

Binds the names used in the config: `ShuttleModeAvailability`, `ShuttleUtilityEstimator`,
`ShuttleCostModel`, `ShuttleConstraint`. It also provides `ShuttleStops` (stops file and walking limit read
from the shuttle's DRT config) and the main mode identifier. The DRT simulation itself (vehicles,
dispatching, stops) and the feeder mode come from eqasim's DRT and feeder modules, which the configurator
installs when their config groups are present.

It also binds `ShuttleDiagnostics` (one instance, also an iteration listener) and replaces eqasim's feeder
estimator with `ShuttleFeederUtilityEstimator`. The replacement works because eqasim installs every module
as an overriding module and `ShuttleModule` is registered after eqasim's feeder module
(`SwitzerlandConfigurator`).

### RunAdaptConfigForShuttle.java

Command-line tool that turns the course config into a run config:

```
java -cp switzerland-2.0.0.jar org.eqasim.switzerland.ch_cmdp.shuttle.RunAdaptConfigForShuttle \
  --input-config-path config_cloned.xml --output-config-path config_shuttle_f4.xml --sample-size 1.0 \
  --fleet-path shuttle/fleet_4.xml --stops-path shuttle/shuttle_stops.xml \
  --feeder-station-ids-path shuttle/feeder_station_ids.txt
```

- `adaptBase` (reference and shuttle runs): no calibration during the run (network calibration stays active
  with the calibrated values, but nothing is updated: `calibrate` = ""; the freespeed adapter still applies
  the input network's speed factors at the start, the penalties still act in routing, and the per-person
  car constants stay; the cross-border/freight `Calibrator` is inactive), sample size (flow capacity s, storage capacity
  s^0.75, eqasim sample size), simulated time 0 to 30:00.
- `addShuttle`: eqasim's `AdaptConfigForDrt` (DRT group, routing, scoring, estimator and cost model names,
  leg-time constraint), then the service promise, stop file, stop time, walking limit and the
  `ShuttleConstraint`. The DRT module's thread count is set to 8 (`--drt-threads`): MATSim's default is the
  number of cores of the machine that writes the config, and a run stops at the start if that is more than
  the job's cores (see section 5).
- `addFeeder`: eqasim's `AdaptConfigForFeederDrt`. Transfers are limited to the platforms in
  `feeder_station_ids.txt`: eqasim searches transfer stops by transit mode and by ID together, so the mode
  list names a mode no route has (`none`), which leaves only the IDs. eqasim's own feeder analysis is
  switched off (see section 5).
- `addShuttleConfigGroup`: hub rule, surcharge, delay share, shuttle constant (`--shuttle-constant`,
  default 0), station wait (`--value-station-wait`, default true), change between shuttle and train
  (`--value-transfer`, default true); empty feeder mode if there is no feeder.

The output config must be in the same folder as the input config, because the configs refer to other files
by relative paths. `TestRunAdaptConfigForShuttle` checks every value on a test config.

### AgentCloner.java and RunCloneAgents.java

The scenario is a 10 % sample. A fleet of 4 vehicles would serve a tenth of the real demand, so the shuttle
runs use the population cloned 10 times. `AgentCloner`:
- first removes every plan but the selected one, from every agent. The baseline's output plans hold two plans
  for an agent that replanned in the last iteration: the plan memory is 1, and MATSim removes surplus plans
  before replanning, not after. Only the selected plan is executed, and the first replanning of our run would
  drop the other, so the simulation does not change; originals and copies just start alike. Plan scores are
  kept, and copies get their original's: with the scoring learning rate 1.0 a score is overwritten after the
  first iteration, and no strategy selects plans by score (KeepLastSelected, mode choice, ReRoute; the plan
  removal takes the non-selected plan), so they have no effect;
- copies whole households (members together), plus persons without a household one by one;
- shifts every activity and departure time of a household copy by the same random amount within
  +/- 10 min, so the copies do not all leave at the same second;
- copies the persons' vehicles and points the routes to the new vehicles;
- gives the copies numeric IDs: copy k of person 123 becomes k x 10^d + 123 (d = digits of the largest ID).
  The mode choice converts person IDs to numbers (`Long.parseLong`, for repeatable random draws), so IDs
  like `123_c1` crash the run (found by the smoke test). Non-numeric IDs (freight) get `_c<k>`.

`RunCloneAgents` reads an agents, a households and a vehicles file: by default the ones named in the input
config, or the ones given with `--plans-path`, `--households-path` and `--vehicles-path` (relative to the
working folder). On Piora these name the baseline's three output files. It writes them again, with one plan per
agent and the copies, into the folder of the output config as prefix + original name (`cloned_output_plans.xml.gz`
etc.), and writes the output config: the input config with only these three file names replaced (relative
paths), so the input network and every other file stay as they were. Factor 1 makes no copies and only
rewrites the files (prefix `uncloned_`, for the 10% timing run). The tool logs the agents per subpopulation
before and after cloning, the number of plans removed, and the agents flagged by the cross-border
calibration (see below).

**Cross-border agents** (eqasim's `demand_calibration/subpopulations/` code, read on 9 December from a
temporary copy, since deleted). Its cross-border volume calibration (`CrossBorderVolumeCalibrator`) copies
cross-border agents (person attribute `cloned` = true, IDs `<donor>_cbexpand<n>`, own vehicles
`<id>:<mode>`, sometimes new facilities) or takes their border crossings out (attribute `removed` = true;
the original plan is kept in `CrossBorderState`, in memory only). It runs only with
`calibrateCrossBorder` = true, which the baseline did not have; the baseline only relocated freight and
cross-border activities to other existing facilities (`BackgroundPlanRelocator`), which leaves ordinary
plans and no flags. The baseline's output vehicles and facilities have no new IDs, which agrees. Our runs
set `calibrate` = "", so `Calibrator` is inactive and does nothing, and no other code reads the two
attributes. A flagged agent would therefore just be simulated with the plan in the file, and a `_cbexpand`
copy is an ordinary agent. `AgentCloner` needs no special case: these agents have no household and are
copied one by one; non-numeric IDs get `_c<k>` (they do not choose modes, the `crossborder` subpopulation
only re-routes); vehicle IDs that start with the owner's ID are renamed as for everyone else. How the
calibration edits a removed agent's plan (`CrossBorderPopulationEditor.java`) was not read, because our
rules block that file name; it does not matter for the reasons above.

Options were chosen over a hand-made config that points into the baseline output folder: the clones then land
next to the configs, and the rule "output config next to the input config, relative paths" stays.

`TestAgentCloner` checks IDs, shifts, vehicles, the fractional factor, factor 1, and that only the selected
plan (not the first) is kept, with its score and the agent's `carASC`. `TestRunCloneAgents` runs the tool on
made-up "baseline output" files: it must read those (not the files the config names), write the clones next
to the output config, keep the config's network, and stop on a missing file; it also checks the count of
flagged cross-border agents.

### Changes to course files

- `ch_cmdp/SwitzerlandConfigurator.java`: registers `ShuttleConfigGroup` and `ShuttleModule` (active only
  if the config has the `shuttle` group). Runs without that group are unchanged.
- `ch_cmdp/RunSimulation.java`: the course code sets the QSim components for the SBB public transport
  engine and in doing so dropped the DVRP components that DRT needs; DRT legs were then teleported instead of
  simulated. The new lines add the DVRP components when the config has a DRT group. Runs without DRT are
  unchanged.

### Tests

`switzerland/src/test/java/org/eqasim/switzerland/ch_cmdp/shuttle/`: `TestShuttlePredictor`,
`TestAgentCloner`, `TestRunCloneAgents`, `TestRunAdaptConfigForShuttle`, `TestShuttleMainModeIdentifier`,
`TestShuttleDiagnostics`, `TestShuttleFeederUtilityEstimator` (29 tests).

## 4. Python and job scripts

In `abmt-2026/assignment3_analysis/`:

- `shuttle_inputs.py`: stops, hubs, fleets, feeder platforms and a map (docstring lists the rules).
- `synthetic_smoke_test.py`: invents 100 agents with homes near shuttle stops (work trips to another stop,
  to Neuchâtel station by PT, leisure walks) and writes a small scenario around the real network, timetable
  and shuttle inputs. With `--baseline-output` it also writes a stand-in for the baseline outputs
  (`baseline_output/`): every agent with a `carASC` and two plans, an old walk plan first and the selected
  plan second. `--check-cloned` checks a cloned agents file (one plan per agent, the selected one, a
  `carASC`). No real person is involved, so its files may be opened freely (but not the simulation's
  `output_plans`/`output_persons`/`output_households` files, by the general rule).
- `jobs/run_synthetic_smoke_test.sh`: the chain of `prepare.sbatch` and one run: invent agents and the stand-in
  → clone x2 and x1 from the stand-in (`--plans-path` etc.) → check the clones → reference and shuttle configs
  → 3 iterations of the shuttle run → check that the last iteration was reached.
- `shuttle_results.py`: evaluation of the runs (docstring has all definitions). It never reads the person
  or trip ID columns. Extended on 10 December with:
  - the "outside" trip group (noise gauge);
  - per-iteration statistics and the convergence figure;
  - the delay-share check (observed share of the slack);
  - requests, and trips that vanish when rejected travellers are aborted;
  - rejections by hour, stop use and the mode-shift figure.

  Results of the main runs: [shuttle_main_runs.md](shuttle_main_runs.md).
- `calibration_results.py` (10 December): evaluation of the calibration runs (`calibration.sh`). Per run:
  constant and settings from `output_config.xml`, shuttle requests per day (DRT customer statistics) and
  chosen shuttle-only and shuttle + train trips (mode statistics), averaged over the last 20 iterations and
  scaled to full size.
  - **Counting noise:** treated as a Poisson count of the sample.
  - **Fit:** ln(requests) = a + b x constant, weighted by that noise, with a chi-square against it.
  - **Constant for each target:** given in requests per 1,000 residents (default targets 5, Kelheim's
    9.4, 20 and 40), from the fit with a 90% range (refits to Poisson redraws), and by interpolation
    between the two neighbouring runs.
  - **Data read:** only the `main_mode` column of the trips file.
  - **Outputs:** tables and figures in `results/calibration/`.
  - **Tests:** on invented runs it recovers the slope and level built into them. It reads the main runs
    f2–f8 (f6: 1,001 requests a day over iterations 41–60).
  - **Results:** [shuttle_calibration.md](shuttle_calibration.md).
- `jobs/piora/`: `piora_env.sh` (paths including `BASELINE_OUTPUT`, the folder with the baseline's three
  output files; `LAST_ITERATION=60`; Java 21 in the home folder), `prepare.sbatch`, `run_simulation.sbatch`,
  `timing_test.sh`, `shuttle_test.sh`, `submit_runs.sh`, `calibration.sh`, `variants.sh`,
  `collect_outputs.sh`. Each file starts with its usage.
  - `calibration.sh` (10 December): one 10% run per shuttle constant (default 0, -0.5, -1, -2, -3) and one
    at constant 0 with neither station wait nor transfer (`cal_c0_asmain`, the setting of the main runs),
    from `config_uncloned.xml`, fleet 6, 60 iterations, 12 CPUs and 40 GB per job. Needs a jar with the new
    options.
  - `fleet_runs.sh` (10 December): fleet runs at the calibrated constants on the cloned population.
    - **Runs:** 11 by default, named `c<constant>_f<fleet>`:
      - constant −2.4 with fleets 1, 2, 3, 4, 6;
      - constant −1.7 with fleets 2, 3, 4, 6;
      - constant −3.2 with fleets 1, 2.
    - **Settings:** both feeder terms on. Everything else as in f2–f8 (from `config_cloned.xml`).
    - **Resources:** 20 CPUs and a 90 GB heap per job, so all 11 fit on piora7 and piora8 at once.
    - **Options:** cases can be given as an argument (`"-2.4:2,3"`). `DRY_RUN=1` writes and shows the
      configs and submits nothing.
    - **Checked on the login node on 10 December:** the −2.4 config with 6 vehicles differs from f6's only
      in `alpha_u` and the two terms, and the thread settings are identical.
    - **Fleet files:** `fleet_1.xml` and `fleet_3.xml` were added for these runs (`FLEETS` in
      `shuttle_inputs.py`). They are the first vehicles of the same sequence, and the existing files are
      unchanged.
    - **Analysis:** `shuttle_results.py` once per constant against `reference` (its fleet figure draws
      one line, so one constant per call), output in `results/fleet_runs/<case>/`; `calibration_results.py`
      with the 11 runs as `--compare` runs, output in `results/fleet_runs/calibration_check/`. Results:
      [shuttle_fleet_runs.md](shuttle_fleet_runs.md). The first panel of `fleet_tradeoff.png` is now
      labelled "shuttle-only trips per day": it never counted shuttle + train trips.
  - `variants.sh` (rewritten 10 December):
    - **Usage:** `<fleet> <constant> [last] [surcharge] [waits]`. The constant is now required.
    - **Variants:** each changes one setting of the base run `c<constant>_f<fleet>`:
      - open (`--use-hub-rule false`);
      - `surcharge<x>` (`--surcharge-chf`);
      - with `waits`, also `wait10` and `wait20` (`--max-wait-min`).
    - **Run names:** `c<constant>_<variant>_f<fleet>`.
    - **Resources, checks and `DRY_RUN=1`:** as in `fleet_runs.sh`.
    - **Checked on the login node on 10 December** (2 vehicles, −2.4): each config differs from
      `c-2.4_f2`'s in that one setting only.
    - **Analysis:** `shuttle_results.py` with `c-2.4_f2` and the 4 variants against `reference`, output
      in `results/variants/c-2.4_f2/`. `shuttle_results.py` now skips the fleet figure when all runs
      have the same fleet. Results: [shuttle_variants.md](shuttle_variants.md).
    - **Note:** `wait_over_max_share` in `shuttle_results.py` counts waits over a fixed 15 minutes
      (`MAX_WAIT_MIN`), not over each run's own maximum.
  - `prepare.sbatch` checks that the three baseline files exist, clones them x10 (`config_cloned.xml`) and
    x1 (`config_uncloned.xml`) with `--plans-path` etc., writes the reference and shuttle configs from these,
    and prints the network file of every config (it must be `neuchatel_network.xml.gz`).
  - `run_simulation.sbatch` takes the last iteration as an argument; `submit_runs.sh` and `variants.sh`
    default to `LAST_ITERATION`. After the run it reports the last iteration actually run (from
    `modestats.csv`) and warns if it is not the one asked for.

## 5. Problems the synthetic test found, and the fixes

| Problem | Fix |
|---|---|
| `NumberFormatException` in the mode choice for person `synthetic_022` | Numeric IDs for clones (and synthetic agents), see `AgentCloner`. Would have crashed every cloned run. |
| DRT legs teleported, then a crash in the DRT distance statistics | `RunSimulation` adds the DVRP QSim components. |
| MATSim's mode statistics fail on a feeder trip (unknown mode `shuttle`) | `ShuttleMainModeIdentifier`. |
| eqasim's feeder analysis fails ("two drt sub-trips appear one after the other") | It reads the train part from transit events that only eqasim's simple PT engine writes; the Swiss scenario uses the SBB engine. Switched off (`performAnalysis = false`); feeder trips are counted from `output_trips.csv` instead. |
| Guice: config group bound twice; `ShuttleCostModel` not bound | MATSim already provides every config group; explicit `bind(ShuttleCostModel.class)`. |
| "Undefined time" in the router | Test data only: invented legs need departure and travel times. |
| Calibration runs on Piora stopped after 8 s (10 December, jobs 102075–102080): "numberOfThreads is higher than the number of logical cores available to JVM" | Not a synthetic-test finding. The DRT module's thread count defaults to the cores of the machine that writes the config: 8 for the main runs (configs written inside a Slurm job), 128 for configs written on the login node (`calibration.sh`, `variants.sh`). `RunAdaptConfigForShuttle` now sets it to 8. |
| Feeder options with utility NaN (60 "illegal utility" warnings in 3 iterations; on Piora, with several tours per agent, the crash of 9 December) | Not noticed in the first smoke tests: single-tour agents only produce warnings, no crash. The train part's first walk lasted between -1 and 0 s (rounding, see `ShuttleFeederUtilityEstimator`). Counted as 0 s; `ShuttleDiagnostics` guards against any other invalid value. |

## 6. Output files

`collect_outputs.sh` copies by exact file name only:
- always: the files we already use from the baseline (trips, legs, activities, mode statistics, configs,
  traffic and PT counts), without the events file (`--events` adds it);
- also always (agreed on 8 December): the shuttle's statistics files (totals per iteration, hour, stop
  or vehicle, no person column; checked on the synthetic run) and `stopwatch.csv`;
- never: `output_drt_legs_shuttle.csv`, `output_drt_rejections_shuttle.csv` and
  `output_drt_detours_shuttle.csv` (one row per person and request, with the person ID), and as before the
  agents, plans, households and utility files.

## 7. Open assumptions

1. Utility parameters: the shuttle uses the calibrated PT parameters; waiting is cheap (-0.02 per 10 min,
   against -0.231 per 10 min in the vehicle). Our
   own decision (the course team has no on-demand parameters). The main runs (constant 0) give about 12 times
   the ridership per resident of comparable services ([shuttle_main_runs.md](shuttle_main_runs.md), section
   7), so the constant is calibrated (`calibration.sh`, [shuttle_calibration.md](shuttle_calibration.md)).
   Main case: −2.4, about 10 requests a day per 1,000 residents (decided 10 December), with −1.7 and −3.2
   as sensitivity cases (`fleet_runs.sh`).
2. `delayShare` 0.5: check against the waits and detours of the shuttle test run.
3. Iterations per run: 60 (Milos, 2026-12-08), the same for every run of a comparison. Two things in a run
   depend on this number: `StrategyWeightDecay` (in `RunSimulation`) sets the share of agents that re-choose
   modes: 17 %, 14 % and 10 % in iterations 1–15, then 5 %, lowered in four steps over the last 30
   iterations (to 3.5 %, 2.5 %, 1.8 %, 1.2 %); with 60 iterations this is the baseline's schedule. eqasim's
   termination criterion could stop a run early, but only if every mode share changed by less than 1e-7
   over the last iterations (baseline at iteration 59: car share still 3e-4), so in practice it never does;
   `run_simulation.sbatch` reports the last iteration actually run. Innovation is never switched off
   (`fractionOfIterationsToDisableInnovation` = Infinity).
4. `--samplingRateForPT`: 0.1 for 10 % runs, 1.0 for cloned runs; the same in reference and shuttle runs.
5. Sample size of cloned runs = 1.0 (10 x 10 %). The 10 % sample underestimates absolute numbers by about
   20 %, so the cloned population is about 80 % of the real one.
6. The hub rule is applied by link: a stop is a hub if its link carries a hub stop.
7. Junior subscription: the course code reads the junior card from the `GA` attribute (course quirk, used
   as it is).
8. Waiting at the station in shuttle + train trips (found 9 December in the diagnostic log). eqasim's public
   transport predictor never counts the wait before the first train or bus. It assumes people leave home just
   in time, which is sensible for ordinary public transport trips. In a shuttle + train trip, the train part
   is routed from the shuttle's latest promised arrival (1.5 × direct ride + 10 min). The wait from then to
   the train's departure is not in the utility: in the logged cases between about 2 and 25 minutes. Waiting
   for the shuttle itself is counted (`ShuttlePredictor`). So shuttle + train was valued somewhat too
   favourably when the shuttle does not connect well to the train. **Since 10 December** this wait is valued
   (`ShuttleFeederUtilityEstimator`, switch `valueStationWait`); the main runs f2–f8 ran without it. Its
   effect is small: with the calibrated weight of -0.02 per 10 minutes, even 25 minutes at the station cost
   0.05 utility units, against 0.23 for 10 minutes in the vehicle. The larger bias was the change between
   shuttle and train: within PT each change costs -0.438 (as much as about 19 minutes in the vehicle), but
   the feeder trip counted only the changes inside its train part. **Since 10 December** that change is
   valued as a PT transfer too (`valueTransfer`, an option at Hatim's request; on by default as proposed,
   to be confirmed). Standard MATSim/eqasim practice treats an
   on-demand feeder like an access mode (no transfer), but the shuttle competes with bus + train, which pays
   for the change, and the traveller depends on a vehicle whose arrival time is less certain than a bus's.
   The main runs f2–f8 ran with neither term; `cal_c0_asmain` reproduces that setting.
9. Cost rates: human-driven CHF 60 and volunteer-driven CHF 35 per vehicle-hour set 11 December (Swiss
   figures); the automated rate is still to be taken from Bösch et al. (2018).
10. Random variation: each comparison is one reference run against one shuttle run. How large the noise
   of a single run is, is not known yet; a second reference run with another random seed
   (`--config:global.randomSeed`) would measure it, if Piora time allows.

## 8. Building and testing locally

From WSL, in `abmt2026-projectcode/` (Maven offline, standalone jar):

```bash
mvn -o -q -pl switzerland -am -DskipTests -Pstandalone package
```

The jar is `switzerland/target/switzerland-2.0.0.jar`. Maven's test runner plugin is not in the offline
repository, so the tests run directly with JUnit. Since 12 December one script builds the jar and runs all
shuttle tests (including the combined-run tests `TestShuttleFares`, `TestWaitRuleConstraint` and
`TestShuttleServices`):

```bash
bash ~/projects/AgentBased/abmt-2026/assignment3_analysis/jobs/run_shuttle_unit_tests.sh
```

The combined code (both shuttles in one run) is described in [combined_runs.md](combined_runs.md); its
smoke test is `bash jobs/run_combined_smoke_test.sh <empty folder>` (about 15 minutes).

Smoke test, from `abmt-2026/assignment3_analysis/` (about 5 minutes):

```bash
bash jobs/run_synthetic_smoke_test.sh /tmp/shuttle_smoke
```
