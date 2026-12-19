# Combined runs: both shuttles in one code base and one run

ABMT 2026, group 1. Written 12 December 2026 (night), as stage 1 of the implementation plan in
[consolidation_nelli_hatim.md](consolidation_nelli_hatim.md). It implements decisions 1–6 there and
prepares the runs for decisions 7–8.

**State (12 December, 18:45): first batch done, collected and analysed** (jobs 103801-103807; outputs in
`scenario_inputs/runs/comb_*`; analysis in `combined/results_first_batch.md`). **Second batch at the shared
constant −2.25 ran and is collected** (3 runs, jar `438f7c3`, jobs 103882-103884, all exit 0; first
checks under "Second batch"). **13 December, night:** analysed (`combined/results_second_batch.md`); EDL's
fleet-independent rejections traced to a time-window bug, fixed in the fork, commit `fdffb57` (pushed; 77 unit
tests and the smoke test pass). Jar `switzerland-fdffb57.jar` built on Piora (13 December, 12:08; same
bytecode as the local build except lambda numbering), `piora_env.sh` points to it. **Rerun with the fix ran and is analysed**
(jobs 103990-103992, `comb_c-2.25_*_w`, `combined/results_rerun_window.md`): by the 4% rule Entre-deux-Lacs
needs 2 vehicles (3.2% rejected) and Le Locle 2 (0%). All
decisions of the second question round are built and tested locally (70 unit tests, smoke test with
both runs). Java code: fork `Hatim1709/abmt2026-projectcode`, branch `shuttle`, latest commit `fdffb57`
(window fix; before it `438f7c3` and `b15646e`). Scripts and documents: team repository, branch `assignment3` (on top of Nelli's
`main`), not yet merged into `main`. Every Piora step needs Hatim's OK.

## What changed in the Java code

All in `switzerland/src/main/java/org/eqasim/switzerland/ch_cmdp/` of the fork.

| File | Change | Decision |
|---|---|---|
| `shuttle/ShuttleServiceConfigGroup.java` (new) | Settings of one service: name, DRT and feeder mode, hub rule, zone fares or flat fare, surcharge, delay share, constant, station wait, transfer | 1 |
| `shuttle/ShuttleConfigGroup.java` | Now a list of "service" parameter sets (was one flat group) | 1 |
| `shuttle/ShuttleServices.java` (new) | The services of a run with their stops; every component looks a trip's service up by mode | 1 |
| `ShuttleModeAvailability`, `ShuttleConstraint`, `ShuttlePredictor`, `ShuttleCostModel`, `ShuttleUtilityEstimator`, `ShuttleFeederUtilityEstimator`, `ShuttleModule` | One set of components for all services; each uses the stops, walking distance, hub rule, delay share, constant and terms of the trip's service | 1, 2, 4 |
| `shuttle/ShuttleFares.java` (new) | Zone-exact fares, see below | 6 |
| `shuttle/WaitRuleConfigGroup.java`, `WaitRuleConstraint.java`, `WaitRuleModule.java` (new) | The waiting rule for first and transfer waits; switched on by the "waitRule" group, also in the reference | 3 |
| `shuttle/RunAdaptConfigForShuttle.java` | `--services edl,lelocle` with one value per service or one for all; `--zone-fares`; `--wait-rule-min` (and `--wait-rule-transfer-min`); station-id files one per line or comma-separated | 1, 3, 5, 6 |
| `SwitzerlandConfigurator.java` | Registers the waiting rule | 3 |
| `mode_choice/SwissModeChoiceModule.java` (course code) | Zone registry and SBB distance table loaded once per run instead of once per route predictor (`@Singleton`; both are only read after loading, so no result changes). Without it the two-service smoke test ran out of memory. | – |
| `shuttle/ShuttlePassengerEngine.java`, `ShuttleSubstituteTrip.java`, `ShuttleSubstitutes.java` (new, 12 Dec) | A rejected request no longer aborts the agent: the rest of the trip is routed again from the pickup stop (PT router, walking where nothing is better) and the day goes on; counts per iteration in `shuttle_substitutes.csv` | 12 Dec: 1b, 1c |
| `shuttle/ShuttleSharingMetricsTracker.java` (new, 12 Dec evening, commit `438f7c3`), `ShuttleModule` | Pooled share per shuttle: DRT's sharing tracker counted every DRT mode's events, so both `drt_sharing_metrics_<mode>.csv` of the first batch held the rides of both shuttles; each shuttle mode now gets a tracker that counts only its own events. The combined pooled share was right (distinct vehicle ids); simulation unchanged | first batch, item 9.1 |
| `shuttle/ShuttlePassengerEngine.java` (13 Dec, commit `fdffb57`) | Time window counted from the request: DRT 2025w33 copies the absolute latest pick-up and arrival computed when the leg was routed (planned departure); a traveller arriving late found a closed window and was rejected by any fleet. The engine moves the whole window to the actual request time, on a copy of the route. Test `TestShuttleRequestWindow`; the combined smoke test checks every request gets exactly the promised window | 5 (promise after booking); second batch, section 3 |
| `shuttle/WaitRuleLeakCheck.java` (new, 12 Dec), `WaitRuleConfigGroup` (`fixBypassingPlans`), `WaitRuleModule` | Before every mobsim: selected plans breaking the waiting rule (kept from iteration 0 or from ReRoute) go through the mode choice once, from iteration 1 on; counts in `wait_rule_check.csv` | 12 Dec: 5 |

Outside `switzerland/` (12 December):

| File | Change | Decision |
|---|---|---|
| `core/.../org/matsim/contribs/discrete_mode_choice/model/estimation/CachedTripEstimator.java` (new in the fork) | DMC's trip cache keyed by trip and departure time, backported from DMC 2026w12; takes the place of the class in the DMC jar like the fork's other DMC classes (`TestTripCacheByDepartureTime` shows the built jar uses it) | 12 Dec: 4 |
| `core/.../feeder_drt/analysis/passengers/FeederTripSequenceListener.java` (eqasim) | A feeder trip whose shuttle request is rejected is left out of `eqasim_feeder_drt_trips.csv`; before, its shuttle leg ending without a vehicle stopped the analysis with an exception | 12 Dec: 1b |

Without `--services`, `RunAdaptConfigForShuttle` writes one service with the old modes `shuttle` and
`shuttle_feeder`, so the Entre-deux-Lacs job scripts of 9–11 December still work.

### Mode names in combined runs

| Service | Shuttle only | Shuttle + train |
|---|---|---|
| `edl` (Entre-deux-Lacs) | `shuttle_edl` | `shuttle_edl_feeder` |
| `lelocle` (Le Locle) | `shuttle_lelocle` | `shuttle_lelocle_feeder` |

### Zone-exact fares (decision 6)

The Swiss fare calculator prices public transport by the fare zones of every stop a route visits. A
shuttle ride is priced the same way:

- Each shuttle stop is matched to a public stop: the stop with the same ID if it has fare zones (all
  Le Locle stops are line-342 stops), otherwise the nearest public stop with fare zones within 3 km
  (the Entre-deux-Lacs stops are new).
- For every pair of stop links, the fastest road path (free speed, car network) is followed node by
  node; the nearest public stop with zones within 1 km of a node is added when it brings a zone not
  yet seen. This extends Nelli's method, which used the two end stops only, to zones passed through.
  Only the fare network that prices the ride counts: the highest-priority network both end stops
  share, as the calculator chooses it. A stop on the way must belong to it; it may lack SBB's
  distance tariff (many bus stops do), which never prices a ride whose ends share a fare network.
  The first version also required SBB and therefore added no stop at all (found in the smoke test,
  fixed and covered by `TestShuttleFares`).
- **Result in our two areas: no ride passes a zone its end stops lack**, so the prices equal Nelli's
  end-stop method. Le Locle's 28 stop links all lie in OndeVerte zone 20. Entre-deux-Lacs's stops lie in
  OndeVerte 11, 14 and 65 (one also in Libero 314); 36 of 1,056 stop pairs cross zone 14 on a straight
  line (e.g. Cornaux → Enges), but the road path only passes zone-11 stops. Checked twice: the Java
  log ("0 stops added") and an independent Python reproduction on the road network (12 December).
  The rule still matters for any other area or a wider stop set.
- These routes live in a private copy of the schedule that is never simulated. For pricing, a shuttle
  leg is replaced by a public transport leg on such a route; the plan is not changed.
- Shuttle only: the calculator's price (passes, half fare, children as for public transport) plus the
  surcharge (0 by default).
- Shuttle + train: priced as one ticket. eqasim prices the train part alone; the feeder estimator adds
  the difference between the whole trip's price and the train parts' price, valued with the public
  transport cost parameters (`estimateWholeTicketUtility`).
- SBB distance pricing has the lowest priority (0, fare networks 1–2), so a stop at a station does not
  turn a shuttle ride into an SBB ticket while both ends share a fare network.

### Waiting rule (decision 3)

`WaitRuleConstraint` removes a candidate whose routed wait before the first public transport vehicle,
or at any transfer (also from a shuttle to the train), exceeds 60 minutes. Trips from or to outside
and border activities are not checked (they keep their mode). The rule checks the routed wait; it
cannot see whether the simulated vehicle is missed or full (see the leak noted under decision 3).

## Tests

- Unit tests: 73, all passing (`bash jobs/run_shuttle_unit_tests.sh`); the evening's
  `TestShuttleSharingMetricsTracker` (own rides only, DRT's tracker mixes modes, reset per iteration) added
  three. The combined smoke test now also checks that each shuttle's sharing file counts that shuttle's
  rides (smoke run 12 December evening: 39 and 52, simulation otherwise identical). New on 12 December:
  `TestShuttleSubstituteTrip` (substitute by PT from the pickup stop, walk when PT routing fails, plan
  unchanged without any route, feeder egress keeps its train part, counts file, eqasim's feeder analysis
  with a rejection), `TestTripCacheByDepartureTime` and `TestWaitRuleLeakCheck` (iteration 0 counted only,
  a breaking plan goes through mode choice once, no feasible choice leaves the plan, switch off, counts
  file). Before: `TestShuttleFares`
  (zones passed through, stand-in for new stops, pricing leg, the fare predictor sees all zones),
  `TestWaitRuleConstraint`, `TestShuttleServices` (two services: lookups, each service's own stops and
  walking distance), `TestWholeTicket` (shuttle past a zone + train priced as one 4-zone ticket, CHF 6
  against CHF 4 for the train alone; the feeder estimator adds the utility of the difference), and
  two-service, waiting-rule and command-line tests in `TestRunAdaptConfigForShuttle`.
- Smoke test with both services: `bash jobs/run_combined_smoke_test.sh <empty folder>` (invented
  agents, no personal data; about 15 minutes). Result: see [Smoke test result](#smoke-test-result-12-december).

## Job scripts for Piora (`jobs/piora/`)

- `combined_runs.sh` (new): writes the configs and submits one job per run (`DRY_RUN=1` writes and
  shows only). Default batch, 7 runs:

  | Run | Constant | Entre-deux-Lacs vehicles | Le Locle vehicles | Purpose |
  |---|---|---|---|---|
  | `comb_ref` | – | – | – | Reference: line 342 runs all day, no shuttle, waiting rule |
  | `comb_c-2.4_e1_l2` … `comb_c-2.4_e4_l6` | −2.4 | 1, 2, 3, 4 | 2, 3, 4, 6 | Fleet series (decision 8) |
  | `comb_c-1.7_e3_l6`, `comb_c-3.2_e3_l6` | −1.7, −3.2 | 3 | 6 | Flank constants for the recalibration (decision 7) |

  Le Locle's series is lower than Nelli's 4–10 because the constant (−2.4 instead of none), the wider
  promise and zone fares should all lower its demand. If the series misses the 4% rule in an area,
  Sunday's batch adds the next fleet.
- `run_simulation.sbatch`: writes `event_summary.csv` after each run (`event_summary.py`: aborted
  agents and rejected shuttle requests by mode and hour, counts only).
- `collect_outputs.sh`: collects the shuttle statistics per mode (`shuttle`, `shuttle_edl`,
  `shuttle_lelocle`), `event_summary.csv` and the output transit schedule. The per-request DRT files
  (with person IDs) stay excluded.

## Before the first combined run (needs Hatim)

1. Done 12 December: the fork is pushed (`b15646e`, 15 files changed and 18 new since `c2dbac9`).
2. Done 12 December: jar built on Piora from `b15646e` (`~/abmt/jars/switzerland-b15646e.jar`, 24 s);
   `JAR` in `piora_env.sh` points to it, so the older job scripts use it too (without `--services` it
   writes the old single service). Its shuttle classes match the locally tested build except for the
   compiler's lambda numbering; `CachedTripEstimator` is byte-identical.
3. Done 12 December: `jobs/piora/` and `results/combined_inputs/` copied to Piora (`~/abmt/jobs`,
   `~/abmt/combined_inputs`), checked by checksum. The three changed scripts on Piora only lacked
   additions (event summary, new count files, docstring). Fixed on the way: a dry run left its configs in
   `$SCENARIO`, so the real call refused them; a dry run now moves them to `$SCENARIO/dry_run`.
   `combined_inputs` now holds the Le Locle fleets of 1-6, 8 and 10 vehicles (`lelocle/`), the vehicles
   by line class and the fixed network (`transit_vehicles_by_line.xml.gz`, `network_artificial_fixed.xml.gz`).
   Le Locle's stops, rail platforms and timetable come from Nelli's package, already at
   `~/abmt/le_locle/inputs`.
4. Done 12 December, 13:35: `DRY_RUN=1 bash combined_runs.sh` on Piora wrote the 7 configs (now in
   `~/abmt/Neuchatel_10pct/dry_run`, none left in the way). Reference: original timetable, no shuttle;
   combined runs: Le Locle timetable without the 72 runs of line 342, fleets and constants as planned
   (`c-2.4` with 1/2, 2/3, 3/4, 4/6 vehicles, `c-1.7` and `c-3.2` with 3/6); all: waiting rule 60/60
   with `fixBypassingPlans=true`, sample size 1.0, `combined/` vehicles and network. Every input of
   ours the configs name exists in the scenario. The two new inputs were built from the same originals
   the base config uses (`neuchatel_network.xml.gz`, `neuchatel_transit_vehicles.xml.gz`: same
   checksums on Piora and in `scenario_inputs`). Jobs alternate piora7/piora8.
5. Done 12 December, about 13:45: Hatim submitted on Piora (`cd ~/abmt/jobs && bash combined_runs.sh`):
   jobs 103801 `comb_ref`, 103802-103805 `comb_c-2.4_e1_l2` … `e4_l6`, 103806 `comb_c-1.7_e3_l6`, 103807
   `comb_c-3.2_e3_l6`, alternating piora7/piora8, all running in parallel; logs `~/abmt/jobs/comb_*_1038*.log`. Afterwards
   `bash collect_outputs.sh comb_ref comb_c-2.4_e1_l2 comb_c-2.4_e2_l3 comb_c-2.4_e3_l4 comb_c-2.4_e4_l6
   comb_c-1.7_e3_l6 comb_c-3.2_e3_l6`.
   Start checked (13:53, from the job logs, counts only): all 7 past iteration 0 in about 6 min, no
   exception; the shuttle engine is loaded for both modes in the 6 combined runs; fares as in the smoke
   test (0 stops added). Iteration 0 runs the baseline plans: no shuttle request yet; 662 of 281,600
   plans (686 trips) break the waiting rule, as expected only counted. Reference, iteration 1: 548 plans
   break it after replanning, all sent to the mode choice, 501 fixed, 47 still breaking, none without a
   feasible choice. The 47 are 0.02% of the plans; whether they persist shows in `wait_rule_check.csv`
   (in the smoke test every plan was fixed).
6. Nelli's agreement to decisions 2, 5 and 6 (consolidation numbering) is still open.

### Open before submitting (from the side sessions, 12 December): state

- **Agents aborted in Entre-deux-Lacs beyond the rejections: resolved.** The count on Piora is clean (see
  decision 1 below): the shuttle aborts exactly the agents it rejects, and the rest are agents still en
  route at the end of the day, in the reference too. From the combined runs on, rejected travellers
  continue with a substitute trip (decisions 1b, 1c).
- **Scenario artefacts: built and wired.** Vehicles by line class (decision 2) and timetable-based speeds
  on the slow artificial links (decision 3), used by the reference and every run.
- **Code: built.** DMC trip cache keyed by departure time (decision 4) and the check of plans that
  bypass the waiting rule (decision 5).
- **Still open for Hatim (from `combined_inputs_vehicles_network.md`, section 4):** keep the rule "widen
  forward" for the problem segments (applied; capping at 100 km/h gives the same result), and report
  line 381 `16.H`/`18.H` (6 runs a day, up to 6 min late at inner stops) as a model limit.

## Second batch: shared constant −2.25 (planned 12 December, evening)

**Decision (Hatim, 12 December):** one shared constant for both shuttles, **−2.25**, as agreed in
decisions 2 and 7 of the consolidation: recalibrated on Entre-deux-Lacs' target of about 10 requests a
day per 1,000 residents (the first batch puts it at −2.25 for 8,650 residents), Le Locle checked against
Mokumflex. Expected at −2.25: Entre-deux-Lacs about 86 requests a day (10 per 1,000), Le Locle about 67,
about 0.24 of the former line-342 boardings against Mokumflex's 0.20. Mokumflex is a single case, so
0.24 is read as consistent; separate constants (−2.25 and −2.4) were the alternative.

**Runs** (basis: [results_first_batch.md](../combined/results_first_batch.md)):

| Run | Entre-deux-Lacs vehicles | Le Locle vehicles | Why |
|---|---|---|---|
| `comb_c-2.25_e2_l1` | 2 | 1 | EDL: 2 rejected 4.3% at 75 requests a day; LL: 1 vehicle never run |
| `comb_c-2.25_e3_l2` | 3 | 2 | the expected choice in both areas |
| `comb_c-2.25_e4_l3` | 4 | 3 | upper end in both areas |

The two services do not interact and the mode choice does not see the fleet, so each run carries one
fleet per area (decision 8). The reference stays `comb_ref`: it has no shuttle, so the constant does not
change it. The fleet that rejects at most about 4% at −2.25 is the main run's fleet; its run is the main
run.

**Jar:** `switzerland-438f7c3.jar` (built on Piora 12 December, 18:41; `JAR` in `piora_env.sh`): the
first batch's code plus the pooled share per shuttle (decided by Hatim before this batch).

Call on Piora (after the dry run): `cd ~/abmt/jobs && bash combined_runs.sh 60 "c-2.25:2:1 c-2.25:3:2
c-2.25:4:3"`, afterwards `bash collect_outputs.sh comb_c-2.25_e2_l1 comb_c-2.25_e3_l2 comb_c-2.25_e4_l3`.
Local dry run (stand-in scenario, 12 December): 3 configs, constant −2.25 for both services, fleets as in
the table. The script needs no change.

Dry run on Piora (12 December, 20:59, `DRY_RUN=1`, jar `438f7c3`): exit 0, nothing submitted, queue empty;
no run folder or config of this batch existed before. The 3 configs (in `$SCENARIO/dry_run`) have constant
−2.25 for both services and fleets EDL 2/3/4, LL 1/2/3; every input they name exists. Compared with the first
batch's `comb_c-2.4_e2_l3` config, only the Le Locle fleet and the two shuttle constants differ. The configs
keep the base config's `lastIteration` 140; the job script sets 60 (`--config:controller.lastIteration`), as
in the first batch, whose output config says 60. Would submit: e2_l1 and e4_l3 on piora7, e3_l2 on piora8,
20 CPUs and 100 GB each.

**Ran and collected (12 December).** Submitted by Hatim in the evening: jobs 103882-103884, all COMPLETED
(exit 0), 2 h 09 min, 2 h 09 min and 2 h 18 min (iteration 122-132 s, replanning 25-26 s). Collected with
`collect_outputs.sh` and copied to `scenario_inputs/runs/<run>`: 44 files and 109 MB each, checksums
identical to Piora, the same file set as the first batch. First checks (shuttle statistics, means over
iterations 41-60, last iteration in brackets; no trip-level analysis yet):

| Run | EDL requests a day | EDL rejected | LL requests a day | LL rejected | Pooled, last iteration (EDL / LL) |
|---|---|---|---|---|---|
| `comb_c-2.25_e2_l1` | 84.6 | 6.6% (7) | 66.5 | 16.5% (11) | 24% / 56% |
| `comb_c-2.25_e3_l2` | 83.8 | 5.4% (4) | 69.2 | 1.4% (1) | 24% / 58% |
| `comb_c-2.25_e4_l3` | 83.0 | 5.4% (5) | 67.3 | 1.5% (1) | 18% / 55% |

- **Pooled share per shuttle works:** the two sharing files differ, and each file's nTotal equals its
  shuttle's rides in the last iteration (first batch: both files counted all rides of both shuttles).
- **Demand as expected:** Entre-deux-Lacs 83-85 requests a day, 9.6-9.8 per 1,000 residents (8,650;
  target 10). Le Locle 67-69 requests, rides 66-68 a day, about 0.24-0.25 of the 274 former line-342
  boardings (Mokumflex 0.20); 1 vehicle gives 55.5 rides.
- **Le Locle: 2 vehicles** (1.4%); 1 vehicle rejects 16.5%. With 2 and 3 vehicles the one rejection a day
  in the 13:30 bin remains.
- **Entre-deux-Lacs: no fleet meets the 4% rule.** 3 and 4 vehicles both reject about 4.5 requests a day
  (5.4%); 2 vehicles reject 5.6 (6.6%). The fleet-independent rejections have doubled from about 2.2 a day
  at −2.4. In the last iteration they fall in the 17:30 bin (3), 16:30 (1) and with 2 or 4 vehicles also
  08:00 (1); every EDL substitute trip of the last iteration is a shuttle + train trip
  (`shuttle_edl_feeder`). **Cause found (13 December):** their time window had closed before the request
  (DRT counts it from the planned departure; these travellers arrive 1-3 h late, mostly after waiting for
  a full line 96-736 bus). Fixed in commit `fdffb57`; see `combined/results_second_batch.md`, section 3.
- **No shuttle aborts:** every abort is at 30:00, as in `comb_ref` (pt 1,174-1,176 against 1,175).
  Rejections all became substitute trips (none `aborted`).
- **Waiting rule:** the same 47 plans still break the rule in iteration 60 as in every earlier run.
- Next: the trip-level analysis (`measures.py`, `winners_losers.py`, `costs.py`) against `comb_ref`, with
  Hatim's OK.

**Rerun with the window fix (13 December): ran, collected and analysed.** Jobs 103990
(`comb_c-2.25_e2_l1_w`, piora7), 103991 (`_e3_l2_w`, piora8) and 103992 (`_e4_l3_w`, piora7), started
13:09; all three Java processes run `switzerland-fdffb57.jar`. Jar `switzerland-fdffb57.jar`.
`combined_runs.sh` takes `NAME_SUFFIX` (letters, digits, `_.-`), so the same runs can run again under new
names; the reference branch now goes by a run kind, not by the name. Dry run on Piora (12:29):
`DRY_RUN=1 NAME_SUFFIX=_w bash combined_runs.sh 60 "c-2.25:2:1 c-2.25:3:2 c-2.25:4:3"` → exit 0,
`comb_c-2.25_e2_l1_w`, `_e3_l2_w`, `_e4_l3_w`; every input exists, and each config is byte-identical to the
second batch's, so only the jar differs. Would submit e2_l1_w and e4_l3_w on piora7, e3_l2_w on piora8 (both
idle); `/scratch` 679 GB free (91% used), a run takes about 3.3 GB. `comb_ref` stays the reference.
All COMPLETED (exit 0), 2 h 09, 2 h 07 and 2 h 17 min; logs: the benign freight ERROR and, in `e3_l2_w` and
`e4_l3_w`, DRT's note that Le Locle's per-time-bin rejection file was not written (no Le Locle rejection in
the last iteration, as in `comb_c-3.2_e3_l6`). Collected to `scenario_inputs/runs/<run>`: 109 MB each,
checksums identical to Piora. Every accepted request in iteration 60 has exactly the promised window
(900 s EDL, 600 s LL). Results: `combined/results_rerun_window.md`.

**Main run with 2 + 2 vehicles (13 December): ran, collected and analysed** (job 104016, piora7, started
16:18, Java runs `switzerland-fdffb57.jar`; COMPLETED exit 0, 2 h 09 min; same benign ERROR lines as the
reruns; collected 43 files, 109 MB, checksums identical to Piora; results in `combined/results_rerun_window.md`,
section 6). The fleet rule picks 2 vehicles
in each area, but those sit in two runs (`e2_l1_w`, `e3_l2_w`). One run with exactly 2 + 2 gives a single
main case. Dry run on Piora (15:57): `DRY_RUN=1 NAME_SUFFIX=_w bash combined_runs.sh 60 "c-2.25:2:2"` → exit
0, `comb_c-2.25_e2_l2_w` on piora7; every input exists; the config differs from `e2_l1_w`'s only in the Le
Locle fleet and from `e3_l2_w`'s only in the Entre-deux-Lacs fleet. Queue empty, `/scratch` 723 GB free.

**Line 108 runs (Nelli's request, `docs/line108_run.md`; 13 December): ran and collected** (jobs
104054 `_n1` piora7, 104055 `_n2` piora8, 104056 `_n3` piora7; started 18:18; Java runs
`switzerland-fdffb57.jar`). All COMPLETED (exit 0), 2 h 27, 2 h 16 and 2 h 18 min; logs: the benign freight
ERROR and DRT's note on unwritten per-time-bin rejection files (Le Locle in all three, line 108 in `_n3`: no
rejection in the last iteration). Collected with Hatim's OK to `scenario_inputs/runs/<run>`: 54, 54 and 53
files, 110 MB each, checksums identical to Piora; compared with `e2_l2_w` only line 108's shuttle statistics
files are added. Handed to Nelli's session for the analysis.

**City potential run (Nelli's request, `docs/city_potential_run.md`; 13 December): ran and collected**
(job 104057, submitted by Hatim, piora7, 13 December 22:02 to 14 December 03:15, COMPLETED exit 0, 5 h 14 min,
about twice the other runs; 60 iterations; log: the benign freight ERROR and Le Locle's unwritten per-time-bin
rejection file; jar by `piora_env.sh` `fdffb57`, the process could no longer be checked). Collected with
Hatim's OK on 14 December to `scenario_inputs/runs/comb_c-2.25_e2_l2_ntl12_cdf12`: 65 files, 110 MB, checksums
identical to Piora; compared with `e2_l2_w` only the two city shuttles' statistics files are added (11 each).
Handed to Nelli's session for the analysis. **Analysed** there (`combined/results_cities.md`, 14 December): Neuchatel 698 and La
Chaux-de-Fonds 623 requests a day (24 and 21 per 1,000 residents), 10.1% and 7.4% rejected with 12 vehicles.
In the same run Entre-deux-Lacs has 78.6 requests a day against 83.9 in `e2_l2_w` (Le Locle 66.4 against
65.5); not explained yet, so the two areas are not fully independent of the city shuttles.

**Le Locle with its own constant (Nelli's request, `docs/lelocle_constant_run.md`; 14 December): submitted
by Hatim at 12:02** (jobs 104077 `_l4c-1.3_w` piora7 and 104078 `_l5c-1.3_w` piora8: COMPLETED exit 0 at
14:10, 2 h 08 min; 104079 `_l6c-1.3_w` piora7: COMPLETED exit 0 at 14:20, 2 h 18 min; logs: only the benign
ERROR lines). Collected with Hatim's OK (14 December) to `scenario_inputs/runs/<run>`: 44, 43 and 43 files,
110 MB each, checksums identical to Piora; same files as `e2_l2_w`, plus Le Locle's per-time-bin rejection
file in `_l4c-1.3_w` (Le Locle rejected requests with 4 vehicles). Handed to Nelli's session for the analysis. Le Locle at −1.3 with 4, 5 or 6 vehicles, Entre-deux-Lacs at −2.25 with 2,
everything else as the main run: `comb_e2c-2.25_l4c-1.3_w`, `_l5c-1.3_w`, `_l6c-1.3_w`. A sensitivity
reading next to the main case (Mokumflex's 0.20 read as the share of former riders), not a recalibration:
the constant raises the shuttle's appeal for everyone in Le Locle, while 150 of the 263 former riders also
use another line and cannot reach the shuttle (no shuttle + bus in the model). Copied with Hatim's OK:
`lelocle_constant_runs.sh` → `~/abmt/jobs/` (checksum equal). Dry run (12:01): exit 0, l4 and l6 on piora7,
l5 on piora8, every input exists. Against the main run `e2_l2_w` the config differs in two lines only: Le
Locle's fleet file and the `alpha_u` of the service block `lelocle` (−1.3); the block `edl` keeps −2.25
(checked by block name; the name follows `alpha_u` in the block). To submit:
`cd ~/abmt/jobs && bash lelocle_constant_runs.sh`. One run `comb_c-2.25_e2_l2_ntl12_cdf12`: the main run plus add-on shuttles in Neuchatel
(`shuttle_ntl`, 197 stops) and La Chaux-de-Fonds (`shuttle_cdf`, 234 stops), 12 vehicles each, no bus line
removed in the two cities. Copied to Piora with Hatim's OK: `city_ntl_09_15/`, `city_cdf_09_15/` →
`~/abmt/town_line_inputs/`, `city_runs.sh` and `collect_outputs.sh` (now also `shuttle_ntl`, `shuttle_cdf`) →
`~/abmt/jobs/`; the previous `collect_outputs.sh` is kept as `collect_outputs.sh.before_city`; checksums
equal. Dry run (21:25): `DRY_RUN=1 bash city_runs.sh` → exit 0, piora7, every input exists, eight shuttle
modes, fleets 2 / 2 / 12 / 12. Against the main run `e2_l2_w` only the cached modes change (the two city
shuttles added); the rest are the two added service blocks, the timetable is the same. To submit:
`cd ~/abmt/jobs && bash city_runs.sh`. Analysis in Nelli's session. Copied to Piora with Hatim's OK: `results/town_line_inputs/` → `~/abmt/town_line_inputs/`,
`line108_runs.sh` and `collect_outputs.sh` (now with `shuttle_ntl108`) → `~/abmt/jobs/`; the previous
`collect_outputs.sh` is kept as `collect_outputs.sh.before_line108`; checksums equal on both sides. Dry run
(18:12): `DRY_RUN=1 bash line108_runs.sh` → exit 0, `comb_c-2.25_e2_l2_n1/_n2/_n3` (n1 and n3 on piora7, n2
on piora8), every input exists, five shuttle modes in each config. The configs differ from each other only
in line 108's fleet, and from the main run `e2_l2_w` only in the timetable (also without line 108's 72 runs),
the cached modes (`shuttle_ntl108` added) and the added blocks of the third service: the Entre-deux-Lacs and
Le Locle parts are identical. Submitted with `bash line108_runs.sh`. **Collected and analysed in Nelli's session** (Hatim, 13 December),
including the third service entry (`ntl108`) in `combined/common.py`; compare each run with `comb_ref` and,
for line 108 alone, with the main run `comb_c-2.25_e2_l2_w`.

## First combined batch (12 December, 13:45-16:07)

All 7 jobs COMPLETED (exit 0), 60 iterations, no exception in any log: reference 1 h 48 min, combined
runs 2 h 08 min to 2 h 19 min, all in parallel on piora7/piora8. Collected with `collect_outputs.sh`
and copied to `scenario_inputs/runs/<run>` (109-110 MB each, checksums identical to Piora): 21 files for
the reference, 44 for the combined runs (43 for `comb_c-3.2_e3_l6`: no Le Locle rejection, so no
rejections-per-time-bin file). First checks from the count files (counts only; the analysis follows):

| Run | Entre-deux-Lacs rides / rejections | Le Locle rides / rejections | Substitutes (pt / walk / aborted) |
|---|---|---|---|
| `comb_c-2.4_e1_l2` | 52 / 24 | 58 / 1 | 14 / 11 / 0 |
| `comb_c-2.4_e2_l3` | 70 / 4 | 56 / 1 | 4 / 1 / 0 |
| `comb_c-2.4_e3_l4` | 77 / 2 | 54 / 1 | 2 / 1 / 0 |
| `comb_c-2.4_e4_l6` | 75 / 2 | 57 / 1 | 2 / 1 / 0 |
| `comb_c-1.7_e3_l6` | 146 / 3 | 116 / 1 | 3 / 1 / 0 |
| `comb_c-3.2_e3_l6` | 32 / 3 | 29 / 0 | 1 / 2 / 0 |

Last iteration (60), from `drt_customer_stats_*`, `shuttle_substitutes.csv` and `event_summary.csv`.

- **Rejections no longer abort anyone.** Every rejection became a substitute trip; no shuttle-mode
  abort before the end of the day. Aborts at hour 30 (agents still travelling when the day ends):
  2,589-2,614 per combined run, 2,611 in the reference.
- **Waiting rule:** 662 of 281,600 plans broke it in iteration 0 (baseline plans, only counted). From
  iteration 2 on the same **47 plans** keep breaking it in every run, the reference included: mode
  choice runs on them each iteration, reports a feasible choice, and the plan still breaks the rule. So
  the constraint inside mode choice and the check on the finished plan judge these trips differently
  (likely the departure time used). Compliance on planned routes: 99.98% of plans. Open: find the cause.
- **Iteration time:** replanning 26 s per iteration in the combined runs (old shuttle runs 82 s), 9 s
  in the reference (old 23 s); mobsim unchanged (85-96 s). The cache by departure time costs nothing
  visible; the drop most likely comes from loading the zone registry and SBB table once (`@Singleton`).
- Le Locle has exactly 1 rejection, between 13:00 and 14:00, in every run except `comb_c-3.2_e3_l6`
  (none). Entre-deux-Lacs at -2.4 rejects 32% of requests with 1 vehicle and 3-5% with 2-4.

## Smoke test result (12 December)

### Afternoon: with the decisions of the second question round

Same test, jar with the substitute trip, the departure-time cache and the waiting-rule check
(`~/smoke/combined_full_1212c`, WSL):

- Combined run: iterations 0-2, no invalid utility. Entre-deux-Lacs: 28 rejected requests in the last
  iteration, 28 substitute trips (26 shuttle-only trips, 22 of them by PT and 4 on foot; 2 shuttle +
  train trips by PT), no abort on a shuttle mode, no abort at all. Shuttle legs: Entre-deux-Lacs 67 (was
  34: travellers no longer drop out after a rejection), Le Locle 52. eqasim's feeder analysis ran in the
  last iteration with a rejected feeder trip and did not fail.
- Waiting-rule check: combined run 20 / 14 / 0 breaking plans in iterations 0 / 1 / 2, all 14 fixed;
  reference 12 / 8 / 0, all 8 fixed.
- Reference: no aborts, no rejections.
- Whole-trip ticket log present (CHF 6.60 as one ticket, CHF 6.60 for the train parts).
- Again with the vehicles by line class and the fixed network in both runs (`~/smoke/combined_inputs_1212d`):
  same results; both output configs name the two files, and the buses run with the new types
  (`Bus_city_85` 1,576, `Bus_interurban_78` 1,202, `Bus_trolleybus_140` 824 vehicles).
- Job script, local dry run (stand-in scenario from the smoke test): `DRY_RUN=1 bash combined_runs.sh`
  wrote the 7 configs, each with the vehicles and network files in `combined/`, the waiting rule 60/60 and
  `fixBypassingPlans=true`; fleets and constants as in the table above; piora7/piora8 alternating; a
  second call refused to overwrite.

### Night: the combined code of decisions 1-6 (consolidation)

Invented agents in both areas (no personal data), 3 iterations each, jar with all changes above.

- Configs: two shuttle modes and two feeder modes; promised maximum wait 15 min (Entre-deux-Lacs)
  and 10 min (Le Locle); walking distance 550 and 500 m; constant −2.4 for both; hub rule on for Entre-deux-Lacs only; zone
  fares on; waiting rule 60/60 min in the trip constraints; Le Locle's timetable without the 09–15 h
  runs of line 342. Service hours reach the feeder modes: Entre-deux-Lacs 05:00–24:30, Le Locle
  09:00–15:15.
- Combined run: iterations 0–2, no invalid utility. Shuttle legs in iteration 2: Entre-deux-Lacs 34,
  Le Locle 52. Entre-deux-Lacs had 18 rejected requests (1 vehicle for many invented agents); each
  rejection aborts its agent, and `event_summary.csv` counts them.
- Fares: built for both services (33 and 28 stop links); no stop added for zones passed through,
  which is correct here (see above).
- Shuttle + train: feeder trips were estimated (the whole-trip log appeared: CHF 3.30 as one ticket,
  CHF 3.30 for the train part alone, so the shuttle ride added no zone), but none was chosen by
  iteration 2 in this small test. The one-ticket price is therefore covered by `TestWholeTicket`,
  not by the smoke test.
- Reference with the waiting rule: iterations 0–2, no invalid utility, no aborts or rejections. (The
  invented agents' shuttle legs are turned into walks first; on Piora the reference starts from the
  baseline plans, which have no shuttle.)
- Job script: `DRY_RUN=1 bash combined_runs.sh` wrote the 7 configs with the right fleets, constants,
  timetable and waiting rule, alternated piora7/piora8, and a second call refused to overwrite.

## Decisions of 12 December (second question round, Hatim)

1. **Unexplained aborts in Entre-deux-Lacs:** first count the old run's aborts by mode on Piora
   (`event_summary.py` on `c-2.4_f2`, about a minute, needs nothing new); if clean, submit the batch
   straight away; if the shuttle aborts agents beyond its rejections, fix that first.
   **Result (12 December, Piora, `~/abmt/event_check/`): clean.** Shuttle aborts equal its rejections
   exactly (c-2.4_f2: 3 and 3; c-2.4_f1: 24 and 24). Every other abort happens at 30:00, the end of the
   simulation, in the reference as much as in the runs: about 1,400 on `pt`, about 607 on `car`, 734 with
   unknown leg mode, about 71 on `walk`, 20 on `remote_walk`, 4-5 on `car_passenger` (reference: 1,407 /
   606 / 734 / 72 / 20 / 4). So the 21 residents cut short near Entre-deux-Lacs are agents still en
   route when the day ends, not shuttle aborts; the PT totals point to waits at overloaded stops (the
   school peak on CarPostal 133, `96-736`). Decision 2 (capacity) acts on this only slightly at 78
   places; the combined runs' `event_summary.csv` shows whether it changes.
1b. **Rejected shuttle requests: fallback trip (option C).** A rejected traveller no longer loses the
   rest of the day: the rejected shuttle part is replaced by a substitute and the day goes on. Chosen
   over a soft promise (B: every request accepted, served late) and over keeping the abort (A). The
   kind of substitute is question 1c.
1c. **The substitute is the model's own router (option C3).** At the rejection the rest of the trip is
   routed again from the pickup stop to the destination, at that time, with the public transport router
   (walking where no connection is better); the agent then continues its day. No invented values; a
   rejected traveller is treated like any other public transport user. Chosen over walking the shuttle
   part (C1) and a lift or taxi with assumed values (C2).
   - Implementation note: MATSim 2025w33 has no abort hook; `DefaultPassengerEngine` (final) aborts
     the agent in `doSimStep` (`setStateToAbort`). A copy of it for the shuttle modes replans the
     current trip instead (`WithinDayAgentUtils`, `TripRouter`, as `EditTrips` does), on the agent's
     own plan copy, so the stored plan for the next mode choice is unchanged. The substitute legs are
     labelled so the analysis counts them and their time loss; the stuck-and-abort count should then
     drop to the agents aborted for other reasons.
   - Test: the smoke test's Entre-deux-Lacs (1 vehicle, 18 rejections) must show the rejections, no
     abort on a shuttle mode, and those agents completing their trips.
   - **Built (12 December).** `ShuttlePassengerEngine` is DVRP's engine with the rejection branch
     replaced, installed for each shuttle mode as an overriding QSim module (the log shows it in place
     of the default engine). `ShuttleSubstituteTrip` rebuilds the rest of the trip: the rejected leg ends
     where it started (distance 0, it lasted from request to rejection), a "<mode> interaction" stop
     activity follows, then the router's legs. All legs keep the trip's routing mode, so mode shares
     count the chosen shuttle trip. The substitute is the router's best connection at that time; the
     waiting rule constrains choices, not substitutes, so it can include a long wait. Only if neither PT
     nor walk routing finds a route is the agent aborted as before (`aborted` in the counts).
   - **In the outputs.** Legs file: one leg of the DRT mode with distance 0 and the same start and end
     link per substitute trip. Trips file: main mode still the shuttle mode, longest-distance mode `pt`
     or `walk`, travel time including the substitute. `shuttle_substitutes.csv` per run: iteration,
     shuttle mode, trip mode, outcome (`pt`, `walk`, `aborted`), travellers. The analysis session has
     the rule (substitute trip = trip with a zero-distance DRT leg).
   - **Result.** Smoke test: 28 rejections in the last iteration, 28 substitute trips (2 on shuttle +
     train trips), no shuttle abort; the reference run has none. The first run of the smoke test caught
     a bug (stop activities of MATSim's lightweight type, whose start time the mobsim cannot set), now
     fixed and covered by the unit test.
2. **Transit vehicles by line class, as close to the real fleet as the sources allow (option A).** A
   script writes a vehicles file from the line numbers; the reference and all runs use it.
   - Articulated trolleybus, lines 101, 102, 107 (Neuchâtel) and 302 (La Chaux-de-Fonds, since
     February 2026): 42 seated + 98 standing = 140 (transN's design book for the Hess lighTram 19 DC;
     the Swisstrolley 3, 46 + 89 = 135 on TPF's sheet, is close).
   - Other transN city lines (Neuchâtel 106, 108, 109; La Chaux-de-Fonds 301, 303, 304, 310-312;
     Le Locle 341, 342): 12 m city bus, 31 + 54 = 85 (BLS and TPF sheets for the Citaro).
   - All other bus lines (regional transN, CarPostal and other operators): 12 m interurban low-entry
     bus, 42 + 36 = 78 (TPF sheet for the Citaro LE Ü).
   - Trains, ferries and funiculars unchanged (400 places is about one FLIRT or Domino with standing;
     seats per line and peak double units are not known).
   - Only the trolleybus lines' vehicles are confirmed; the other assignments are inferred from the
     fleet and stated as such. transN's about 40 articulated diesel/hybrid buses are not assigned, so
     city lines may be undersized. CarPostal 133 in Entre-deux-Lacs (`96-736`) stays overloaded at
     78 places: that is the model's school peak, reported as a model limit.
   - Sources (accessed 12 December 2026): transN lighTram design book (ne.ch), TPF fleet sheets,
     BLS Citaro sheets, Mercedes-Benz Citaro facts, busphoto.eu transN list, canton PT master-plan
     diagnostic 2023, transN tender 2026 (TED 244870-2026), PostAuto fleet page and Le Landeron map.
   - **Built (12 December, side session).** `combined_setup/transit_vehicles_by_line.py` writes
     `results/combined_inputs/transit_vehicles_by_line.xml.gz`: types `Bus_trolleybus_140` (824
     vehicles), `Bus_city_85` (1,576), `Bus_interurban_78` (1,202); all 4,865 vehicles of both
     schedules exist; no vehicle serves two classes. Line 342: 70 → 85 places; line 133 (`96-736`):
     70 → 78. Details: [combined_inputs_vehicles_network.md](combined_inputs_vehicles_network.md).
3. **Slow artificial bus links: speed from the timetable (option A).** 35 of the 210 bus-only
   artificial links (33 km) have 3.6 km/h, apparently a default where the network builder's speed
   derivation failed (the other bus links have 22-72 km/h). They are used by lines 101 (3 links), 342
   (2), 380, 381, 385 and 392 (29); line 101 runs about 30 min late towards Marin. For each of the 35,
   the speed at which every route using it keeps its scheduled time between the surrounding stops
   (after the time on the normal links); the fastest requirement wins. A script writes a corrected
   network copy for the reference and all runs; a static check confirms no bus route is slower than
   its timetable. Rail artificial links are irrelevant (trains run to the timetable).
   - **Built (12 December, side session).** `combined_setup/network_artificial_fixed.py` writes
     `results/combined_inputs/network_artificial_fixed.xml.gz`: 34 links get 6-98 km/h, only their
     free speed differs; the 35th is used by no route. Where two stops share a minute or the route
     detours, the segment is widened forward to the next stop (rule "widen forward"; capping at 100 km/h
     gives the same result). Routes slower than their timetable by more than 2 min, first to last stop:
     21 before, 2 after, neither on these links. Line 101 towards Marin: 55.6 → 21.5 min at free flow
     (timetable 39-58 min). The course's speed calibration touches car links only, so these speeds stay
     as written.
   - **Wired (12 December).** `combined_runs.sh` copies both files to `$SCENARIO/combined/` and passes
     them to every config, the reference included (`transit.vehiclesFile`, `network.inputNetworkFile`);
     the smoke test does the same and checks they are in the output config.
4. **Mode-choice trip cache keyed by departure time (option A).** DMC 2025w33's `CachedTripEstimator`
   (package `model.estimation`) keys by mode and trip only; DMC 2026w12 adds the departure time
   (`Map<Long, TripCandidate>` per trip). The fork overrides the class in its core module with that
   key, as it already does for other DMC classes (`TripBasedModel`, the selectors). Unit test: the same
   trip at two departure times gets two estimates; the smoke test measures the extra routing time.
   - **Built (12 December).** Copied from DMC 2026w12 with a header note. The unit test runs against the
     built jar, so it also shows that the jar uses this class and not the jar's own.
   - **Cost.** Not measurable in the smoke test (replanning 1 s per iteration either way). Old Piora
     runs: replanning 23 s per iteration in the reference, 82 s in the shuttle runs, of 116-177 s per
     iteration. The combined runs' `stopwatch.csv` gives the new figure; the fallback (fewer cached
     modes) is not needed unless replanning grows several times.
5. **Close the waiting rule's leak (option A).** Routes from iteration 0 kept by agents never picked
   for mode choice (about 2.6%) and ReRoute (weight 0.05) bypass the rule (46 long planned first waits
   in the old Le Locle reference). After replanning in every iteration, a `BeforeMobsimListener`
   checks every selected plan's PT trips with `WaitRuleConstraint` (exemptions as in mode choice) and
   sends each plan that breaks it through the DMC algorithm once. It also writes the counts per
   iteration (plans checked, plans breaking the rule, fixed, still breaking; no IDs), so the report has
   the rule's compliance on planned routes. Chosen over count only (B) and post-run measurement (C).
   - **Built (12 December).** `WaitRuleLeakCheck`, registered with the waiting rule, so the reference
     has it too. Iteration 0 is only counted (the initial plans run as they are); from iteration 1 on
     each breaking plan goes once through the mode choice, with all its constraints, one model per
     thread and a random seed per person and iteration (reproducible). `fixBypassingPlans=false` in the
     "waitRule" group turns it into a count. Counts per iteration: `wait_rule_check.csv`.
   - **Result.** Smoke test (320 invented agents): combined run 20 / 14 / 0 breaking plans in
     iterations 0 / 1 / 2, all 14 fixed in iteration 1; reference 12 / 8 / 0, all 8 fixed.
6. **"Lost their bus" (Le Locle) by removed run (option A).** A trip belongs to the group if the
   line-342 run it used in the reference is one of the 72 removed runs (`removed_bus_runs.csv`; the
   run is identified by the transit vehicle in the legs file), not by boarding between 09:00 and 15:00.
   Example of the difference: a trip boarding at 09:05 a run that left its first stop at 08:57 (still
   running) is no longer counted. Losers stay defined in step 2: slower or not completed.
7. **"Same" = a change of less than 2 minutes (option B).** Winners and losers use a perceptible
   threshold: faster or slower only if the door-to-door time changes by 2 min or more. The noise band
   (about 0.15 min, the change 95% of unaffected trips stay within) is far below it, so every change
   counted is real, not chance. The report gives the counts at the noise band and at 5 min as a
   robustness line, and states the 2 min as our definition (a convention, not a literature value).
8. **Residents basis: one rule for both areas (option A).** Requests a day per 1,000 residents use the
   model residents whose home is within the service's walking distance of a stop (straight line):
   550 m in Entre-deux-Lacs (8,650 residents, 3% more than the study area used for the calibration),
   500 m in Le Locle (6,460).
9. **Bus cost rate: central CHF 12.1 per bus-km, range CHF 7.0-12.1 (option A)** (`docs/bus_cost_rate.md`).
   Central: transN 2023 (CHF 64 million road-sector costs / 5.29 million bus and trolleybus km);
   low: Federal Council 2019 national regional diesel bus figure at 2023 prices. The text names
   CHF 10.6 (trolleybus premium removed, ratio from a different cost scope) as the likely value for a
   diesel line; the hourly rate only as a cross-check. Cite the public audit synthesis only, never
   the confidential full audit.
10. **Keep `@Singleton` on the zone registry and SBB distance providers (option A).** Checked: both
    objects are built completely inside their provider (including the SBB zone merge) and only read
    afterwards (`getZones`, `getDistance`), so one shared copy is thread-safe and changes no result.
    Without it the two-service runs run out of memory. Noted as a technical fix to the course code.

Not adopted (no decision): the indirect-loser check (slower trips outside the three groups against
chance) suggested with decision 6.

