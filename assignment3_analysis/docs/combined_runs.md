# Combined runs: both shuttles in one code base and one run

ABMT 2026, group 1. Written 12 December 2026 (night), as stage 1 of the implementation plan in
[consolidation_nelli_hatim.md](consolidation_nelli_hatim.md). It implements decisions 1–6 there and
prepares the runs for decisions 7–8.

**State (12 December, afternoon): nothing is committed, pushed or submitted.** All decisions of the
second question round are built and tested locally (70 unit tests, smoke test with both runs). The Java changes are in the local clone of the
fork (`abmt2026-projectcode`, branch `shuttle`, on top of `c2dbac9`); the scripts are in the local
clone of the team repository. Hatim reviews them and gives the OK for each commit and push, and for
every Piora step.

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

- Unit tests: 70, all passing (`bash jobs/run_shuttle_unit_tests.sh`). New on 12 December:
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

1. Review this document and the diff of the fork (15 files changed and 18 new since `c2dbac9`, among them
   the substitute trip, the waiting-rule check and the DMC cache class of 12 December).
2. OK to commit and push the fork (branch `shuttle`), then build the jar on Piora and set `JAR` in
   `piora_env.sh` (the jar of `c2dbac9` has none of the combined code).
3. Copy `jobs/piora/` and `results/combined_inputs/` to Piora (`~/abmt/jobs`, `~/abmt/combined_inputs`).
   `combined_inputs` now holds the Le Locle fleets of 1-6, 8 and 10 vehicles (`lelocle/`), the vehicles
   by line class and the fixed network (`transit_vehicles_by_line.xml.gz`, `network_artificial_fixed.xml.gz`).
   Le Locle's stops, rail platforms and timetable come from Nelli's package, already at
   `~/abmt/le_locle/inputs`.
4. `DRY_RUN=1 bash combined_runs.sh`, check the printed configs (fleets, constants, timetable, waiting
   rule, vehicles and network files), then submit (Hatim's own three confirmations for jobs under his
   account).
5. Nelli's agreement to decisions 2, 5 and 6 (consolidation numbering) is still open.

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

