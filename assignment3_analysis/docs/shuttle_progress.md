# Entre-deux-Lacs shuttle: decisions, work done and findings

State on 9 December 2026. This note collects in one place what we decided, what has been built, what the
tests showed, and what is still open. How the code works, file by file, is in
[shuttle_code_guide.md](shuttle_code_guide.md).

## 1. In short

- **Service:** an on-demand shuttle for the Entre-deux-Lacs area (Le Landeron, Cressier, Cornaux,
  Lignières, Wavre, Thielle, Enges). It runs from stop to stop, 05:00 to 00:30, with 8-seat minibuses.
  Every trip starts or ends at a hub. Two kinds of trip are possible: the shuttle alone, or the shuttle
  plus a train.
- **Stops:** 33 in total, the 28 existing ones and 5 new ones. With them every model home is within
  550 m of a stop (the farthest is 517 m away).
- **Code:** all of it is written and tested: inputs, simulation code, cluster job scripts, analysis. A
  test simulation with 100 invented agents runs from start to finish.
- **Adapted to Milos's answers (9 December):** every run starts from the baseline's output plans (cloned
  ×10), on the input road network, for 60 iterations (sections 5 and 10).
- **Bugs fixed:** the test simulation found four bugs that would have crashed or distorted the real
  runs. All four are fixed.
- **Not run yet:** the real simulations on Piora. They need the baseline's three output files on Piora
  (personal data; your decision, section 10) and the code there.
- **Not committed:** nothing is committed or pushed yet.

## 2. Problem and study area

The gap analysis (step 2, [gap_analysis.md](gap_analysis.md)) found places that public transport serves
badly. We chose rural access in Entre-deux-Lacs.

**Who lives there.** In the model, 8,390 residents live in the area (10% sample × 10). Of these, 4,530
have no official public transport quality class (ARE ÖV-Güteklasse) at home.

**Distance is not the main problem.** The area has 28 public transport stops:
- 90% of residents live within 500 m of a stop, and 62% within 300 m;
- 82% of the residents without a quality class also live within 500 m of a stop.

**Frequency is.** Only 5 of the 28 stops have at least one departure per hour. These are the 3 railway
stations (a train about every 37 min) and 2 bus stops in Le Landeron.

**Who is too far from a stop.** 830 residents live more than 500 m from a stop, 500 of them in Cornaux.

## 3. Design decisions

| Topic | Decision | Why / source |
|---|---|---|
| Concept | Shuttle alone within the area, and shuttle + train via the 3 stations | Rural services that go "anywhere to anywhere" tend to fail; feeding the main lines works better (Currie & Fournier 2020; Sörensen et al. 2021, abstract) |
| Pick-up | At stops: 28 existing + 5 new, every home within about 500 m | Colditz: stops within 600 m reached almost everyone, door-to-door needed twice the fleet for 4% more users (Viergutz & Schmidt 2019) |
| Hours | Every day 05:00 to 00:30 | First to last train. Kelheim: all-day service brought 2–4 times the demand (Schlenther & Nagel 2025); in our data, 38% of car trips after 20:00 have no PT connection |
| Service promise | Wait at most 15 min; arrive at most 1.5 × direct ride time + 10 min after booking; requests that cannot meet this are rejected; target below 5% rejected | Colditz used 30 min and 1.5 × + 5 min with below 5% rejected; Kelheim 20 min and 1.6 × + 20 min. 15 min so that train connections hold; Mokumflex lost riders when it missed its 15-min window (Coutinho et al. 2020) |
| Stop time | 60 s per stop | Boarding and alighting |
| Walking limit | 550 m (500 m plus a margin for stops moved onto roads) | See section 4 |
| Vehicles | 8-seat minibuses; fleet of 2, 4, 6 or 8, chosen by trials | Demand is small: Mokumflex ran 8-seat vans, mostly only one at a time. Only the fleet size is tuned |
| Many to few | Every shuttle-only trip must start or end at a hub | "Many to few" services fail less often than "anywhere to anywhere" (Currie & Fournier 2020) |
| Open variant | The same without the hub rule, for comparison | Shows what the hub rule costs and saves |
| Fare | Normal public transport ticket: CHF 4.40, or 2.30 with a half-fare card or up to age 16 (Onde Verte, 1–2 zones); free with travel passes; nothing extra if combined with a train | Part of the public transport offer. The fare is not the main lever: Mokumflex was free and still lost riders |
| Surcharge | CHF 2–3 per ride as a sensitivity test | Shows how sensitive demand is to price |
| Mode choice | Times and fare valued like public transport (same parameters); a shuttle constant (0 by default) for a sensitivity test | Kelheim valued time and distance like public transport and tuned only the shuttle's constant to real bookings (Schlenther & Nagel 2025). We have no bookings to tune against |
| Costs | Two cases, human-driven and automated, computed after the runs | Drivers were 59–61% of the on-demand service's cost (Coutinho et al. 2020); rates to come from Bösch et al. (2018) |
| Waiting-time grid | 10 / 20 min, only if the runs are cheap | Decided after the timing test |
| Booking | Instant booking only (app and phone in the proposal) | Having to book is itself a hurdle, especially for older people (Coutinho, Viergutz, Kelheim). MATSim cannot model it: a limitation in the report |

**Plausibility check for the results.** Kelheim's human-driven service carries about 159 passengers a
day for about 17,000 residents (Schlenther & Nagel 2025). For the roughly 8,400 model residents of
Entre-deux-Lacs, a result of several hundred shuttle passengers a day would need an explanation.

## 4. Stops and hubs

**New stops.** `stop_placement.py` places new stops so that every home is within 500 m of one. It uses
the real resident counts (BFS STATPOP 2025, 100 m grid) and a greedy method on road junctions: each new
stop is the one that covers the most residents not yet covered, at least 250 m from other stops. This
gives 5 new stops:

| New stop | Village | Residents newly within 500 m |
|---|---|---|
| Grand-Pont | Cornaux | 595 |
| Les Champsrayés | Le Landeron | 231 |
| Combes | small settlement | 50 |
| Champ-de-la-Croix | small settlement | 40 |
| Chemin des Ecrieux | Lignières | 30 |

With them, the share of residents within 500 m of a stop rises from 90% to 99% (10,233 of 10,375; 142
remain beyond). A 300 m limit would need 23 new stops.

**Stops in the simulation.** `shuttle_inputs.py` attaches every stop to the nearest road a minibus can
use. Most stops move by a few metres (median 4 m); the largest move is 229 m (Lignières, Moulin
Navilot). After the move, every model home is within 550 m of a stop.

**Hubs.** There are 13 hubs, chosen by three rules:
- the 3 railway stations;
- in each village, the stop near the most trip destinations;
- 3 more frequent destinations, at least 400 m from every other hub.

A destination is a trip end other than home in the baseline run. 93% of the destinations in the area
(17,610 of 18,850) are within 500 m of a shuttle stop.

| Hub | Village | Reason | Destinations nearby |
|---|---|---|---|
| Cornaux NE (station) | Cornaux | railway station | 170 |
| Cressier NE (station) | Cressier | railway station | 720 |
| Le Landeron (station) | Le Landeron | railway station | 690 |
| Le Landeron, gare | Le Landeron | main destination in the village | 2,030 |
| Cornaux, gare | Cornaux | main destination in the village | 1,440 |
| Cressier NE, gare | Cressier | main destination in the village | 1,460 |
| Lignières, bureau communal | Lignières | main destination in the village | 770 |
| Enges, village | Enges | main destination in the village | 380 |
| Thielle, Le Verger | Thielle | main destination in the village | 460 |
| Wavre, Les Motteresses | Wavre | main destination in the village | 240 |
| Le Landeron, Vieille-Ville | Le Landeron | frequent destination | 1,480 |
| Le Landeron, zone industrielle | Le Landeron | frequent destination | 1,000 |
| Cressier NE, Sansfoin | Cressier | frequent destination | 970 |

**Hubs next to the stations (decided 8 December: keep).** In Le Landeron, Cornaux and Cressier, the
"main destination in the village" hub is the bus stop next to the railway station, so in these villages
the village rule adds no hub away from the station. We keep it: in the model, the area around these
stations really is where most trips end.

The map is `results/shuttle_inputs/map_shuttle_stops.png`.

## 5. Agents: where they come from and why they are cloned

**Start from the baseline outputs (course team, 8 December; built in on 9 December).** Every run, reference
and shuttle alike, starts from the baseline's output plans: each agent's plan after the baseline's 60
iterations and the car preference (`carASC`) the baseline calibrated per person. The households and vehicles
come from the same output folder. The road network is the input network, not the baseline's output network
(section 10). Details:
- **One plan per agent.** The output plans hold two plans for agents that changed their plan in the last
  iteration (the plan memory is 1, and MATSim removes the surplus plan before replanning, not after). The
  cloning tool keeps only the selected plan, for originals and copies. This changes nothing in the
  simulation: only the selected plan is ever executed, and the first replanning would remove the other one.
- **Scores kept.** The baseline's plan scores stay; copies get their original's. They have no effect:
  scores are overwritten after the first iteration (learning rate 1.0) and no strategy chooses plans by score.
- **Households and vehicles: the baseline's output files.** They belong to the output plans by
  construction. Checked on 8 December: `output_vehicles.xml.gz` has exactly the vehicles of the input file
  (74,982, same IDs and types), and the output network and output facilities have the same link and
  facility IDs as the input files, so the plans' routes and activities match the files our runs read.
- **The 10% timing run** starts from the same agents, taken as they are (factor 1, one plan per agent).
- **Cross-border agents: nothing special to do** (code read on 9 December with your OK). eqasim's
  calibration can copy cross-border agents (flag `cloned`, IDs ending in `_cbexpand` + a number, with own
  vehicles) or take their border crossings out (flag `removed`). That part was **off in the baseline**
  (`calibrateCrossBorder` = false): the baseline only moved freight and cross-border activities to other
  existing places, which leaves ordinary plans. The output vehicles and facilities confirm it: no new IDs.
  And even if some agents carried the flags, our runs would treat them as normal agents: with the
  calibration off its code does nothing, no other code reads the flags, and which agents are "removed" is
  kept only in memory during a calibrated run, not in the files. Cross-border and freight agents have no
  household, so the cloning tool copies them one by one, ×10 like everyone else (they are a 10% sample
  too). The tool logs how many agents carry each flag, so the prepare log on Piora confirms the expected 0.

**Why the agents are cloned.** The scenario simulates 10% of the population. Road and public transport
capacities can be scaled to 10%, but a shuttle fleet cannot: 4 vehicles serving a tenth of the demand would
be nearly empty, with unrealistically short waits. So the shuttle runs use the population copied 10 times:
- every person is copied together with their household;
- the departure times of each copy are shifted by up to ±10 min, the same shift for the whole household;
- each copy gets its own cars;
- capacities are set back to full scale.

The reference run (no shuttle) uses the same cloned population, so the comparison is fair.

**Finding: the model population is too small.** The model has about 20% fewer residents than the
official counts: 142,370 against 177,292 in the canton (STATPOP 2023), and 8,390 against 10,109 in the
study area. Shares are not affected: 90% within 500 m of a stop in the model, 89% in STATPOP. But
absolute numbers (residents, passengers) come out about 20% low, and the cloned population is about 80%
of the real one. A factor of about 12.5 instead of 10 would correct this. The cloning tool accepts any
factor.

## 6. What has been built

**Python, in `assignment3_analysis/`:**
- [stop_coverage.py](../stop_coverage.py), [stop_placement.py](../stop_placement.py): existing and new stops.
- [shuttle_inputs.py](../shuttle_inputs.py): writes the inputs for the simulation:
  - the shuttle's stops file with the hubs;
  - one vehicles file each for 2, 4, 6 and 8 shuttles;
  - the list of train platforms (5 platforms at the 3 stations) where shuttle + train trips change.
- [synthetic_smoke_test.py](../synthetic_smoke_test.py) and
  [jobs/run_synthetic_smoke_test.sh](../jobs/run_synthetic_smoke_test.sh): a test simulation with 100
  invented agents (no real person involved), to check the whole chain before using the cluster. Since
  9 December it starts like the real runs, from a stand-in for the baseline outputs (two plans per agent,
  one selected, a car preference each).
- [shuttle_results.py](../shuttle_results.py): compares each shuttle run with the reference run:
  - mode shift;
  - shuttle trips per day and per hour;
  - waiting and ride times;
  - rejected requests;
  - vehicle-km, empty share and passengers on board;
  - costs.

**Java, in the course code** (`abmt2026-projectcode/.../ch_cmdp/shuttle/`):
- **Mode choice for the shuttle:**
  - who may use it (people with a trip near a stop);
  - the stop-distance check and the hub rule;
  - fare;
  - expected waiting and ride time;
  - utility.
- **Two command-line tools:**
  - one writes the run configs: reference, fleet sizes, variants;
  - one takes the agents from the baseline outputs and clones them.
- **18 automatic tests.** All pass.
- **Two small changes to course files** (needed; runs without a shuttle are unchanged):
  - `SwitzerlandConfigurator` switches the shuttle code on when the config has a shuttle section;
  - `RunSimulation` adds the components that make the shuttle vehicles actually drive.

**Cluster job scripts, in [jobs/piora/](../jobs/piora/)** (run in this order):
1. prepare: take the agents from the baseline outputs, clone them and write the run configs;
2. timing test;
3. short shuttle test;
4. main runs: reference + 4 fleet sizes, 60 iterations each;
5. variants: open, surcharge, waiting time;
6. collect the output files.

## 7. What the test simulation showed

**Setup.**
- 100 invented agents living near shuttle stops, cloned ×2.
- 2 shuttles, 3 iterations.
- The invented agents travel at 07:00 and 16:00–17:00 only, so demand is far more concentrated than in
  reality.

The numbers below only show that everything works. They say nothing about the real service.

**Results (last iteration):**

| Measure | Value |
|---|---|
| Shuttle rides | 45 |
| Rejected requests | 22 (33%, caused by the bunched invented demand) |
| Mean wait | 7.8 min (95% of waits below 14 min) |
| Longest wait | 15.3 min |
| Mean ride | 8.5 min, 5.7 km |
| Vehicle-km | 296, of which 42% empty |
| Trips by shuttle alone / shuttle + train | 17.5% / 1.5% of the invented agents' trips |

**Rerun on 9 December, starting like the real runs** (from a stand-in for the baseline outputs, see
section 5): the clones had one plan each, the selected one, with its car preference; every config named the
input network; the run reached its last iteration with 48 shuttle rides in it. The stand-in gives every
invented agent a random car preference, so the mode choice differs from the first run and the numbers are
not comparable to the table above.

**The 15-minute limit is checked when a ride is booked.** The actual wait can end up slightly longer
because of traffic and other stops on the way (here 15.3 min once). Worth mentioning in the report.

**The analysis script was tested on this output.** Its waiting time and ride distance agree with the
shuttle module's own statistics.

**Bugs the test found, all fixed.** Without the test, the first four would have crashed or distorted
the real runs.

| Problem | Effect without the fix | Fix |
|---|---|---|
| The mode choice needs numeric person IDs | every cloned run crashes | clones get numeric IDs (copy k of person 123 → k·10^d + 123) |
| The course simulation setup dropped the parts that make DRT vehicles drive | shuttle trips are not simulated at all, then a crash | `RunSimulation` adds them when a shuttle is configured |
| MATSim's mode statistics do not know shuttle + train trips | crash | own rule for shuttle trips; all other trips are labelled exactly as in the reference run |
| eqasim's own report on shuttle + train trips only works with eqasim's simple public transport engine, not the SBB engine our scenario uses | crash | report switched off; these trips are counted from the trips file instead |
| Two wiring errors in the code | crash at start | fixed |

**One fix needed a second fix.** The first version of the mode-statistics fix would also have relabelled
some ordinary trips (for example a public transport trip that turns out to be walking only). Mode shares
would then have differed from the reference run for reasons unrelated to the shuttle. The final version
changes only shuttle trips; a test checks this.

## 8. Piora

**Java 21.** The nodes only had Java 11, and the code needs Java 21. Installed with your OK in our home
folder: `/home/hatim1709/opt/jdk-21.0.13.1+2`.
- **Source:** `OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz` (Eclipse Temurin, 208 MB, from
  github.com/adoptium), checked against the publisher's checksum.
- **Is that a problem on a cluster?** No:
  - no admin rights were needed, and nothing changes for other users;
  - the compute nodes see the home folder;
  - `.bashrc` is unchanged, because the job scripts set the Java path themselves.

**The program on Piora (9 December):**
- **Code:** `~/abmt/abmt2026-projectcode`, branch `shuttle` of the fork, commit `ab326a9`.
- **Build:** on the login node with Maven, `mvn -B -ntp -pl switzerland -am -DskipTests -Pstandalone package`:
  successful in 136 s, including the first download of the libraries (172 MB in `~/.m2`). Log in
  `~/abmt/build_20261209_1207.log`. Tests were skipped there; all 18 passed on the laptop.
- **Jar:** `~/abmt/jars/switzerland-ab326a9.jar` (131 MB), named after its commit so a later build cannot
  replace the program under a running job. `piora_env.sh` points to it and describes how to rebuild.
- **Check:** the jar holds the shuttle classes, and `RunCloneAgents` and `RunAdaptConfigForShuttle` start
  with Java 21 (they stop asking for their missing options, as expected).

**Scenario and shuttle inputs on Piora (9 December):**
- **Scenario:** `~/abmt/Neuchatel_10pct` (26 MB, 41 files), copied from our `scenario_inputs/` without
  the baseline outputs: config, network, transit schedule and vehicles, facilities, vehicles, parameter,
  fare and target files, `network_calibration_files/`, `Boundary/`.
- **Shuttle inputs:** `~/abmt/shuttle_inputs` (7 files: stops, feeder stations, fleets 2–8; without the
  map).
- **Check:** checksums identical to the local copies. Every file `neuchatel_config.xml` names exists,
  except the course's input agents and households files. Those are not needed: `RunCloneAgents` reads
  the baseline's output files given with `--plans-path` etc. and writes configs that name the clones.
- **Space:** home 351 GB free; `/scratch` (run outputs) 613 GB free (92% full).

**Job scripts on Piora (9 December):** `~/abmt/jobs` holds a copy of `jobs/piora/` (8 files, checksums
identical). There `piora_env.sh` loads, Java 21, Maven and `sbatch` are found, all scripts pass a syntax
check, and every path exists except `BASELINE_OUTPUT`. The copy does not follow local edits: after
changing a script here, copy it again with
`rsync -a jobs/piora/ Piora:abmt/jobs/` (from `assignment3_analysis/`, in WSL).

**Private folders (9 December, at your request).** Your home folder on Piora can be read by other
cluster users (`drwxr-xr-x`). So `~/abmt` and the run folder `/scratch/hatim1709/abmt_shuttle` are now
`chmod 700` (`drwx------`): only your account can enter them, which also covers every file written
there later (baseline files, clones, run outputs). The rest of the home folder is unchanged; the
cluster administrators can still read everything. Undo with `chmod 755`. Not done: `umask 077` in
`piora_env.sh`, which would also make each new file private on its own.

**Baseline files and prepare step (9 December).** You copied the baseline's three output files to
`~/abmt/baseline_output` and ran `prepare.sbatch` (job 100905, piora7). It finished in 59 s with exit code
0 and no errors, using at most 7.5 GB of memory. Its log (`~/abmt/jobs/prepare_100905.log`) shows:
- **Agents:** 28,160 (21,091 residents, 3,849 cross-border, 3,220 freight), 15,126 households, 74,982
  vehicles. Cloned ×10: 281,600 agents, 151,260 households, 749,820 vehicles. The 10% copy keeps the
  numbers as they are.
- **Plans:** 610 non-selected plans removed. These belong to agents with a second plan from the last
  iteration (section 5).
- **Cross-border flags:** 0 and 0, as expected.
- **Network:** all six run configs name `neuchatel_network.xml.gz` (the input network).
- **Files** in `~/abmt/Neuchatel_10pct`:
  - the cloned agents (plans file 198 MB) and the uncloned ones (20 MB), each with households and
    vehicles;
  - `config_cloned`, `config_uncloned`, `config_reference_10pct`, `config_reference` and
    `config_shuttle_f2/4/6/8`.

**Config check (9 December).** I compared the configs with each other and with the course config. The
agents files were only listed, not opened.
- **Reference 10% vs. reference:** they differ only in three things:
  - the sample size (0.1 → 1.0);
  - the road capacities (flow 0.1 → 1.0, storage 0.178 → 1.0);
  - the agents files.
- **Reference vs. shuttle:** only the shuttle parts are added:
  - the DRT service: stops, fleet, a 15 min maximum wait, maximum travel time 1.5 × direct + 10 min,
    550 m maximum walk, 60 s stop time;
  - the feeder mode to the three railway stations;
  - a time window of 05:00–24:30, the same as in the fleet file;
  - the shuttle mode choice;
  - the `shuttle` group: fare 4.40/2.30 CHF, delay share 0.5, hub rule on, surcharge 0.

  The four fleet configs differ only in the fleet file.
- **Calibration:** `calibrate` is empty, so nothing is updated during a run.
  - The four network-calibration parts (link penalties, speeds, agent constants, subpopulations) are
    written as `activate=true`, although the course config lists them as `false`.
  - This changes nothing. The course config's `objective` setting names all four, and it overrides those
    values. They were active in the baseline too, whose `output_config.xml` shows `true`.
- **Absolute paths:** the config loader wrote the network-calibration files (counts, special regions,
  travel times) with their full paths. The configs therefore only work in `~/abmt/Neuchatel_10pct`.
- **Iterations:** the configs still say `lastIteration 140`, from the course config. `run_simulation.sbatch`
  sets 60 for each run.
- **Threads:** the config uses 48 threads (`global.numberOfThreads`; 12 for the traffic simulation, 8 for
  the shuttle), while `run_simulation.sbatch` asks Slurm for 24 CPUs. Not an error, and the timing test
  showed it does not matter: a run uses about 3 CPUs on average.

**Maven** (to build the program on Piora from the sources): installed on 9 December at your request, in
`/home/hatim1709/opt/apache-maven-3.10.2`.
- **Source:** `apache-maven-3.10.2-bin.tar.gz` (9.3 MB, downloads.apache.org), checked against the
  published SHA-512 checksum.
- **Tested:** `mvn -v` runs with our Java 21.
- **Settings:** `piora_env.sh` puts it on the path for our jobs; `.bashrc` is unchanged.

The code comes from the fork: `git clone -b shuttle https://github.com/Hatim1709/abmt2026-projectcode.git`.

**Runs and iterations: what the time is spent on.**
- **Words:**
  - a **run** is one complete simulation of one scenario, e.g. the reference without the shuttle or the
    shuttle with 4 vehicles. On Piora, each run is one Slurm **job**.
  - An **iteration** is one pass through the same simulated weekday inside a run. A run does iterations
    0 to 60, so 61 passes.
  - An **agent** is one simulated person with a plan for the day; our runs have 281,600.
- **One iteration** (MATSim with eqasim):
  1. **Plans:** every agent has a plan: its activities (home → work → shopping → home) and the mode of
     each trip between them.
  2. **Traffic simulation:** all agents carry out their plans at the same time. Cars share the roads,
     buses follow the timetable, shuttles serve the requests. The result is each agent's real travel and
     waiting times.
  3. **Re-choosing:** some agents re-choose their trips' modes with eqasim's mode-choice model. It
     compares travel time, waiting, walking, transfers and cost, and picks with some randomness. The share
     is 17% per iteration at first, 5% from iteration 16, and lower over the last iterations.
  4. The next iteration simulates the same day with the updated plans.
- **Why many iterations:** choices and travel times depend on each other.
  - Nobody uses the new shuttle in iteration 0; agents discover it only when they re-choose.
  - The more riders it gets, the longer the waits and detours and the more requests are refused, so some
    switch back.

  After enough iterations the mode shares stop moving systematically, and the results come from this
  stable end state.
- **Why 60:** the course team's number for everyone, the same as the baseline's. Because we start from the
  baseline's already-settled end state, the 60 iterations are spent only on reacting to the shuttle.
- **Why these runs:**
  - **The reference** is our runs without the shuttle. They differ from the baseline (cloned agents, full
    road capacities, a new start), so the shuttle's effect is shuttle run minus reference, not minus the
    baseline.
  - **The fleets of 2/4/6/8 vehicles** show how waits, refusals, riders and cost per rider change, so we
    can choose one.
  - **The variants** test the chosen fleet's sensitivity.
  - **The tests** are short runs to measure time and check that the shuttle works.

**Timing test (9 December).** The reference run without the shuttle ran for iterations 0–2, started from
the baseline outputs like the main runs (`timing_test.sh`, jobs 101199 and 101200). Both jobs completed
all three iterations.

| | 10% (piora7) | cloned ×10 (piora8) |
|---|---|---|
| Whole job | 2 min 21 s | 13 min 20 s |
| Iterations 0 / 1 / 2 | 31 s / 40 s / 50 s | 4:04 / 2:56 / 4:50 min |
| Peak memory (MaxRSS) | 14.6 GB | 47.4 GB |
| CPUs used on average | about 3 of 24 | about 3 of 24 |
| Output folder | 326 MB | 2.9 GB |

**The parts of one iteration**, cloned run (from `stopwatch.csv`):

| Part | Iteration 0 | Iteration 1 | Iteration 2 (last) |
|---|---|---|---|
| Re-choosing modes (17% of agents) | none in iteration 0 | 35 s | 35 s |
| Writing all plans | 30 s | 32 s | 32 s |
| Traffic simulation | 2:58 (with events file) | 1:14 | 3:06 (with events file) |
| Analysis at the end of the iteration | 34 s | 33 s | 35 s |
| **Total** | **4:04** | **2:56** | **4:50** |

Plus 46 s of setup before iteration 0 (reading network, timetable and agents) and 42 s of final outputs
after the last iteration. For comparison, in the 10% run iteration 1 takes 40 s (re-choosing 19 s,
traffic 13 s). That is only 4–5 times faster, because building the routers and the public transport engine
costs the same at any size.

- **Big files are written only in a few iterations:**
  - the events file (every vehicle movement, 585 MB per iteration) in the first and the last iteration
    (`writeEventsInterval` = last iteration). It costs about 2 minutes, which is why iterations 0 and 2
    are slower;
  - the plans and the trip, leg and activity tables in iteration 0, iteration 1 (MATSim's default) and
    the last iteration.

  In a main run, 58 of the 61 iterations write none of this.
- **Estimate for a main run (iterations 0–60):**
  - full-size reference: 58 plain iterations of 2–2.5 min each, plus about 12 min for iterations 0, 1
    and 60, plus 1.5 min for setup and final outputs: **about 2.5 hours, at most 3**. Plain iterations get
    shorter as fewer agents re-choose.
  - 10%: about 45 minutes.
  - Shuttle runs: longer. Shuttle dispatching and the shuttle options in mode choice add work. The shuttle
    test will measure how much.
  - All five main runs in parallel: about 3–4 hours of wall-clock time, if the shuttle adds little.

  The earlier guess of half a day to a day per cloned run was far too high.

**Hardware, reservation and threads: three different things.**

| Level | What it is | Our numbers |
|---|---|---|
| Node (the machine) | piora7 / piora8: 2 processors × 64 cores = 128 real cores each (no hyper-threading, so one Slurm "CPU" is one real core), 512 GB memory | Both idle on 9 December |
| Slurm reservation | Cores and memory set aside for one job | 24 cores and 150 GB per run (`--cpus-per-task`, `--mem`) |
| Java threads | Parallel work streams inside the program; the operating system spreads them over the cores, and if there are more threads than cores they take turns | 48 for re-choosing and routing (`global.numberOfThreads`), 12 for the traffic simulation, 8 for shuttle dispatching (shuttle runs only) |
| Measured use | CPU time ÷ elapsed time | 41 CPU-minutes in 13.3 minutes: on average 3 of the 24 cores busy |

Much of a run is sequential, done by one thread at a time:
- writing the large compressed output files;
- reading the inputs;
- the analysis after each iteration;
- parts of the traffic simulation.

Only re-choosing really uses many cores, for about 35 s per iteration. More cores would not make a run
faster.

Memory is the real limit:
- Java may use up to `JAVA_MEM` (135 GB), and Slurm reserves and enforces `--mem` (150 GB).
- The peak actually used was 47 GB.
- With 150 GB per run, three runs fit on one node.
- **Memory:** 47 GB of the 150 GB requested. Agents keep only one plan (`maxAgentPlanMemorySize=1`), so
  memory should not grow much over 60 iterations. With 150 GB, three runs fit on one node (512 GB), so
  all five main runs can run at the same time on piora7 and piora8. Requesting less memory would only
  help for the variants; decide after the shuttle test.
- **Threads:** a run uses about 3 CPUs on average, so the 48 threads in the config against the 24 CPUs
  requested do not matter (table above).
- **Disk:** about 3 GB per cloned run. `/scratch` has 602 GB free (92% full).
- **Starting from the baseline outputs works.** In iteration 0, every mode share in both runs equals the
  baseline's share in its last iteration exactly (car 43.84%, public transport 8.07%, …), with one
  exception:
  - `remote_walk` (0.38% in the baseline) starts at 0 and is counted as walk;
  - it comes back as agents re-choose (0.08% after iteration 1, 0.14% after iteration 2);
  - the baseline started the same way: its `remote_walk` shares in iterations 1 and 2 are identical to
    those of our 10% run.

  So this is how the model treats that mode at the start of a run, not a fault in our preparation. It
  is the same in reference and shuttle runs.
- **Log:** two kinds of harmless messages, the usual config and network warnings aside:
  - the only "error" is a standard MATSim notice about one freight agent's last activity;
  - `module load` prints "couldn't read file modulecmd.tcl" on the compute nodes, which is harmless
    because the jobs do not need it.

  MATSim's own `logfile.log` in the output folder stays empty; the full log is the Slurm log in
  `~/abmt/jobs`.
- **The test outputs** stay in `/scratch/hatim1709/abmt_shuttle/timing_*` (private) until you delete them.

**Shuttle test (9 December): crashed in iteration 1.** The run used 4 vehicles, cloned agents and
iterations 0–5 (job 101732, piora7). It stopped after 6 min 24 s with peak memory 44 GB.
- **Iteration 0 ran normally:** 4:05, as long as in the reference. It had no shuttle rides, as expected,
  because nobody has the shuttle in their plan yet; the 4 vehicles stayed idle.
- **The crash came while agents re-chose modes at the start of iteration 1.** Two things combined:
  1. **Invalid utilities (ours).** For many agents who can use the shuttle, some of their mode options got
     a utility that is not a valid number (NaN or infinite). The log has about 3,150 such warnings before
     the crash, most of them for options that contain shuttle + train. The reference run had none, so they
     come from the shuttle options.
  2. **A bug in the mode-choice library (MATSim's discrete mode choice, `TourBasedModel`).** It is meant
     to skip such an option and write a warning. But the code that writes the warning looks up the trip
     with the wrong index: its own count, which starts at 1 and runs over the whole day, used as a position
     within one tour. For any tour after the agent's first one, the index is past the end of the list and
     the thread crashes (`IndexOutOfBoundsException`). 11 of the 48 threads died, and MATSim stops when a
     thread dies. The newer library version (2026w12) still has the same code.

  So the warnings' "trip 1 (mode)" does not name the faulty option; it is simply the second trip of the
  tour.
- **Cause found (same day, locally with the synthetic smoke test):** the train part of a shuttle + train
  trip.
  - The train part is routed from the moment the shuttle arrives at the station. That time has a fraction
    of a second, because the shuttle's planned arrival is 1.5 × direct ride + 10 min.
  - The rail router (SwissRailRaptor) counts in whole seconds. So the short walk from the shuttle stop to
    the platform got a duration between −1 and 0 s.
  - The Swiss public transport utility raises walking time to the power 0.449. For a negative time that is
    not a number, so the whole shuttle + train option became invalid.
  - Ordinary public transport trips start at whole seconds (activity end times) and were never affected;
    shuttle-only trips were fine too.
- **The smoke test had the same warnings all along:** 60 in 3 iterations (6 invalid options per
  iteration). With its invented agents (one tour per day) they only produce warnings, not the crash, and
  the first checks only looked at whether the run finished.
- **Fix (code in the fork, `ShuttleFeederUtilityEstimator`).** Such legs count as 0 s for the utility; the
  plan itself is unchanged.
- **Safety net (`ShuttleDiagnostics`).** Any other invalid shuttle or shuttle + train utility is now
  logged with its terms and inputs (no person IDs, locations or clock times). The option is made
  unavailable, so the library bug cannot be reached. Each iteration ends with a log line: "no invalid
  shuttle utilities", or a count per kind.
- **Side question checked:** the train part's utility uses its own route, not the values of the same
  trip's plain public transport route. The invalid values came from the shuttle + train route's own walk.
- **Smoke test after the fix:** no invalid utilities and no warnings in any iteration (before: 6 per
  iteration). The smoke test script now fails if any appear. 29 unit tests pass, among them one with the
  −0.4 s walk valued like the Swiss utility (invalid before the fix).
- **Next:** you rerun `bash shuttle_test.sh` with the new jar (see the next steps).

**Shuttle test rerun (9 December, job 101912): passed.** Same setup (4 vehicles, cloned agents, iterations
0–5, piora7, jar `b2fb8a3`).
- **Checks:** every iteration logged "no invalid shuttle utilities"; 0 mode-choice warnings; no errors
  apart from MATSim's usual note on freight agents; last iteration 5 reached.
- **Time and memory:** 26 min 46 s in total. Iterations 0–5: 4:07, 4:24, 3:14, 3:42, 3:33, 6:12 (the first
  and last write the large files). Re-choosing modes takes about 1:50 per iteration, the traffic simulation
  1:20–1:40. Peak memory 58 GB (reference: 47 GB), about 3.6 CPUs busy on average.
- **Estimate for a 60-iteration shuttle run:** about 3–3.5 hours, somewhat more than the reference (about
  2.5 hours). After iteration 15 only 5% of agents re-choose, so the mode choice gets faster. The five main
  runs (150 GB each, 3 on piora7 and 2 on piora8) fit on the two nodes at once.

| Iteration | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Shuttle rides | 191 | 304 | 421 | 518 | 567 |
| Rejected requests | 5 (3%) | 8 (3%) | 25 (6%) | 46 (8%) | 78 (12%) |
| Mean wait (min) | 4.5 | 5.0 | 5.7 | 5.9 | 6.2 |
| 95% of waits below (min) | 11.0 | 11.9 | 12.7 | 12.1 | 12.7 |
| Waits under 15 min | 100% | 100% | 98.6% | 98.8% | 98.2% |
| Mean ride (min) / distance (km) | 4.6 / 2.9 | 4.9 / 2.9 | 5.0 / 2.8 | 4.9 / 2.9 | 4.8 / 2.7 |
| Vehicle-km per day (empty share) | 891 (53%) | 1,163 (50%) | 1,367 (46%) | 1,539 (45%) | 1,625 (45%) |
| Rides shared with another rider | 52% | 63% | 70% | 74% | 76% |

- **Demand is still rising** after 5 iterations (shuttle 0.024% and shuttle + train 0.047% of all trips in
  the canton at iteration 5), as expected: only 10–17% of agents re-choose per iteration. These numbers say
  nothing yet about the final run.
- **Rejections rise with demand** (12% at iteration 5, mostly 07:00–08:30, 12:00 and 17:30–18:30): 4
  vehicles are near their limit. The main runs compare 2, 4, 6 and 8 vehicles.
- **Waits above 15 min** are rare (1.8% at iteration 5, the longest 23 min; one of 37 min in iteration 4).
  The 15-minute limit is checked at booking; traffic and later bookings can delay the pickup.
- **Delay share (ShuttlePredictor, 0.5).** The mode choice expects half the slack (maximum travel time
  minus direct ride) as delay, all of it as waiting here. Observed delay = wait + (ride − direct ride); the
  direct ride time is estimated from the ratio of direct to driven distance (means only, rejected requests
  excluded):

  | Iteration | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|
  | Expected wait (s) | 356 | 364 | 363 | 359 | 361 |
  | Observed wait (s) | 268 | 302 | 344 | 356 | 374 |
  | Observed extra ride time (s) | 53 | 38 | 45 | 56 | 44 |
  | Observed share of the slack | 0.45 | 0.47 | 0.53 | 0.57 | 0.58 |

  The expected wait matches the observed one well; the extra ride time (about 45 s) is not expected by the
  model. The share grows with demand, so in the 60-iteration runs it will probably be somewhat above 0.5.
  Waiting weighs little in the utility (−0.02 against −0.231 per unit for riding), so 0.5 vs 0.6 changes
  the shuttle's utility only slightly. Kept at 0.5; checked again on the main runs' last iteration and
  mentioned in the report.

## 9. Output files and data protection

`collect_outputs.sh` copies files by exact name only, so agents, plans and households files can never
slip through.

- **Always copied:** the file types we already use from the baseline:
  - trips, legs, activities;
  - mode statistics;
  - configs;
  - traffic and public transport counts.

  The events file only on request.
- **Also always copied (agreed 8 December):** the shuttle module's statistics files and the timing file.
  They hold totals per iteration, hour, stop or vehicle, with no person column (checked on the test run).
  They give the rejected requests and the vehicle-km for the costs.
- **Never copied:** three shuttle files that list each person's requests with their ID:
  - `output_drt_legs_shuttle.csv`;
  - `output_drt_rejections_shuttle.csv`;
  - `output_drt_detours_shuttle.csv`.

**Change to the plan.** The analysis reads trips and legs without the person and trip ID columns, so it
measures the **net** mode shift: how many car, bus, walking trips etc. there are with the shuttle against
without it. The earlier plan also wanted to know which mode each shuttle user came from. That needs the
same person in both runs, so it can only be computed on Piora, by a script you run that writes totals
only. Possible if you want it.

## 10. Open points

**Answers from Milos (8 December).**
1. There is no 100% population; cloning each agent 10 times is fine. The factor stays 10; the model
   population being about 20% low goes into the report as a limitation.
2. The policy runs start from the baseline outputs.
3. 60 iterations per run.

The mode-choice parameters stay our decision: public transport parameters, with a shuttle constant as a
sensitivity test. A minute of waiting weighs only about a tenth of a minute in the vehicle (−0.02 against
−0.231 per minute), which may make the shuttle look too attractive; the Kelheim comparison in section 3
is the check.

**What "start from the baseline outputs" means in practice (built into the scripts on 9 December):**
- **Agents:** the baseline's output plans: each agent's plan after the baseline's 60 iterations, and the
  car preference per person that the baseline calibrated (kept: nothing is recalibrated, and the setting
  `resetAgentAscsToZero=false` leaves it as it is). `prepare.sbatch` reads `output_plans.xml.gz`,
  `output_households.xml.gz` and `output_vehicles.xml.gz` from a folder set in `piora_env.sh`
  (`BASELINE_OUTPUT`), keeps one plan per agent, and clones ×10 (×1 for the 10% timing run). Section 5
  has the details: plans, scores, households, vehicles, cross-border agents.
- **Road network: not the output network.** Its speeds are the input speeds with the calibrated speed
  factors already applied, and it still carries the factors. Our config applies them at the start of a
  run, so they would count twice (a road at factor 0.87 would end up at 0.76). The configs keep the input
  network; `prepare.sbatch` prints the network file of every config as a check. The 977 calibrated links
  whose output speed differs by more than the factor need no explanation for our runs: the baseline also
  started from the input network with the same settings (freespeed and penalties not recalibrated), so our
  runs repeat whatever the baseline did at its start. The input network also recalculates 1,333
  capacities for our full-size population instead of the 10% sample.
- **Settings:** the course config equals the baseline's except for the calibration switch and the number
  of iterations (compared on 9 December with the baseline's `output_config.xml`).
- **60 iterations:** `LAST_ITERATION=60` in `piora_env.sh`, used by `submit_runs.sh` and `variants.sh`. With
  60, the share of agents that re-choose modes each iteration follows the baseline's schedule (17% at
  first, 5% from iteration 16, lowered over the last 30). eqasim's convergence check could in principle
  stop a run early; in practice it cannot (the baseline's car share still moved 3,000 times more than its
  threshold), and `run_simulation.sbatch` reports the last iteration reached.
- **Cross-border agents:** checked, nothing special needed (section 5).

**Your partner.** Do their changes touch the bus lines in Entre-deux-Lacs (131, 133, 526)? This decides
which bus network our runs start from.

**Decided 8 December:** keep the hubs as they are (section 4); copy the shuttle statistics files
(section 9).

**Decided 8–9 December:** adapt the scripts to Milos's answers and read the cross-border calibration code
(done 9 December; the temporary copy of the code is deleted again).

**Decisions for you:**
- Optionally, the "which mode did riders come from" totals (section 9).

(The baseline output files went on Piora on 9 December, copied by you; see section 8.)

**Assumptions still to check:**
- **Expected delay share (0.5).** The mode choice cannot know the actual wait before a ride, so it
  assumes half of the allowed slack is used, first as waiting. Compare with the waits in the shuttle
  test run and adjust if needed.
- **`--samplingRateForPT`.** 0.1 for 10% runs and 1.0 for cloned runs, the same in reference and shuttle
  runs.
- **Hub rule by road link.** A stop counts as a hub if it is on a hub's road link.
- **Junior card.** The course code reads it from the "GA" attribute. We keep this as it is.
- **Cost rates for the two cost cases.** Still empty: Bösch et al. (2018) not read yet.
- **Random variation between runs.** Not measured. A second reference run with another random seed
  would show how much of a difference is noise.

## 11. Next steps

1. **Done 9 December:** scripts adapted to Milos's answers (agents from the baseline output plans, input
   network with the calibration applied at start, 60 iterations); cross-border agents checked.
2. **Fork done (9 December):** https://github.com/Hatim1709/abmt2026-projectcode (public). Our code is on
   its branch `shuttle` (commit `ab326a9`, author Hatim1709 with GitHub's no-reply address); `abmt2026`
   stays the unchanged course code. Local copy: `origin` = the fork, `upstream` = the course repository
   (for course updates).
3. **Done 9 December:** code on Piora from the fork, built there with Maven, `JAR` set in
   `jobs/piora/piora_env.sh`; scenario and shuttle inputs copied (paths in `piora_env.sh` match).
   Job scripts copied to `~/abmt/jobs`; `~/abmt` and the run folder made private. The baseline's three
   output files copied by you into `~/abmt/baseline_output`.
4. **Done 9 December:** prepare step (job 100905), no errors. 0 flagged cross-border agents, 610 plans
   removed, and every config names `neuchatel_network.xml.gz`. The configs were checked (section 8).
5. **Done 9 December:** timing test. A cloned reference run of 60 iterations takes about 2.5 hours (at
   most 3) and 47 GB of memory; all five main runs fit on the two nodes at once (section 8). Threads do
   not matter.
   The waiting-time grid is decided once the shuttle test has shown the waits.
6. **Shuttle test, first try 9 December: crashed in iteration 1** (invalid shuttle + train utilities plus a
   bug in the mode-choice library's warning; section 8). Cause found and fixed the same day (commit
   `b2fb8a3`, jar `~/abmt/jars/switzerland-b2fb8a3.jar`, set in `piora_env.sh` on Piora). **Rerun passed
   (job 101912, 27 min):** no invalid utilities, 58 GB, about 3–3.5 h estimated per shuttle run; riders,
   waits, rejections and the delay share in section 8 (delay share kept at 0.5).
7. **Done 10 December:** main runs (jobs 101971–101975, all on piora8 at once, 2 h to 3 h 40, all clean).
8. **Done 10 December:** outputs collected and analysed. Results, checks and model limits in
   [shuttle_main_runs.md](shuttle_main_runs.md). In short: about 1,000 requests a day whatever the
   fleet; 6 vehicles is the smallest fleet that meets the 5% rejection target (5.0%; 8 vehicles 2%);
   demand looks about 12 times Kelheim's per resident, so a shuttle-constant variant is recommended.
   **You:** choose the fleet for the variants (recommended: 6) and whether to add the
   shuttle-constant variant; then `bash variants.sh <fleet> 60 2.5 [waits]`. (Superseded on 10
   December: constant −2.4 with 2 vehicles, see item 9; the script now also takes the constant.)
9. **Prepared 10 December (not yet committed or run):** in shuttle + train trips the station wait and the
   change between shuttle and train (as a PT transfer, −0.438) are now valued (`valueStationWait`,
   `valueTransfer`, both on by default; code guide open assumption 8), the shuttle constant can be set
   (`--shuttle-constant`), and `jobs/piora/calibration.sh` runs one 10% run per constant (0, −0.5, −1, −2,
   −3) plus one with the main runs' setting, `cal_c0_asmain` (fleet 6, 60 iterations, about 45 min each,
   all at once). Unit tests (38) and the synthetic smoke test pass. Committed and pushed as `2ade887`,
   jar built on Piora, `piora_env.sh` and the job scripts synced. **First submission failed at the start**
   (jobs 102075–102080, 8 s each): the DRT thread count came from the login node's 128 cores. Fixed in
   `c2dbac9` (`RunAdaptConfigForShuttle` sets 8, as in the main runs), pushed, jar
   `switzerland-c2dbac9.jar` built and set in `piora_env.sh`; checked on the login node.
   **Done 10 December:** resubmitted by Hatim (jobs 102081–102086, 61–64 min each, all clean), outputs
   collected, analysed with `calibration_results.py`. Results in
   [shuttle_calibration.md](shuttle_calibration.md). In short:
   - The station wait and the change cut demand by 28%.
   - Demand falls by a factor of e for every −1.07 of constant.
   - Kelheim's rate (9.4 per 1,000) needs a constant of about −2.5 (90% range −3.0 to −2.1).
   - The 10% runs may read about 20% high against the cloned runs.

   - Swiss reference figures (searched and read 10 December, incl. the canton of Bern's on-demand
     report and the MyShuttle report): [shuttle_reference_services.md](shuttle_reference_services.md).
     - EBuxi in Herzogenbuchsee, a train feeder for about 8,500 residents, carried 9–12 passengers a
       day per 1,000, the same as Kelheim. PubliCar Appenzell carried 4.6.
     - Measured services carry 20–50 passengers per vehicle and day, and the canton of Bern requires
       32. The main runs had about 170.

   **Decided:** about 10 per 1,000 for the main case (constant −2.4). Sensitivity cases: constant 0 and
   20 per 1,000 (−1.7), possibly 4.6 (−3.2). Keep it flexible.

   **Prepared 10 December: 11 fleet runs** at these constants (cloned, 60 iterations), `jobs/piora/fleet_runs.sh`:
   - constant −2.4 with 1, 2, 3, 4 and 6 vehicles;
   - constant −1.7 with 2, 3, 4 and 6;
   - constant −3.2 with 1 and 2.

   The fleets are deliberately wider than the 1–3 the reference services suggest, so the simulation
   decides. The runs with few rejections double as the cloned check of the constant.
   - `fleet_1.xml` and `fleet_3.xml` were made and copied to Piora.
   - A dry run on the login node checked all 11 configs: the only difference from f6 is the constant and
     the two terms.
   - Both nodes were idle at 16:00.

   **Done 10 December** (jobs 102100–102110, all completed, 3–3.4 h each; results in
   [shuttle_fleet_runs.md](shuttle_fleet_runs.md)):
   - **Constant confirmed:** the cloned runs give the demand the 10% fit predicts (main case 82.5–86.2
     requests a day against 85, i.e. 10.0 per 1,000).
   - **Fleet:** 2 vehicles for the main case (4% rejected, mean wait 5.5 min, 40 rides per vehicle-day,
     as EBuxi; meets the canton of Bern's minimum of 32). Middle case 3, low case 2. One vehicle rejects
     22–29% in every case.
   - **Variants prepared:** the 4 variants (open, surcharge CHF 2.50, maximum wait 10 and 20 min) are
     ready on 2 vehicles at −2.4. `variants.sh` now takes the constant (`<fleet> <constant> [last]
     [surcharge] [waits]`). A dry run checked the configs: each differs from `c-2.4_f2` only in its
     setting.
   - **Variants done 11 December** (jobs 102113–102116; [shuttle_variants.md](shuttle_variants.md)):
     - open service: no extra demand;
     - surcharge CHF 2.50: −15% requests, about CHF 160 a day;
     - maximum wait 10 min: 12% rejected with 2 vehicles;
     - maximum wait 20 min: no change.

     The base design (hub rule, 15 min, no surcharge) stays.
   - **Open:** the middle case loses about 20 area trips a day that rejections do not explain.
10. Cost rates: Swiss figures found (10 December, `shuttle_reference_services.md`, section 5). They
    are about CHF 50–70 per vehicle-hour human-driven with professional drivers, and CHF 30–35 with
    volunteers.

    **Set 11 December:** CHF 60 and CHF 35 per vehicle-hour in `shuttle_results.py` (`COST_CASES`).
    - **Main case** (2 vehicles): CHF 2,340 a day, CHF 29 per ride; with volunteers, CHF 17. That is
      close to mybuxi Andermatt's CHF 27 per passenger.
    - **Details:** [shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 5.
    - **Still open:** a mature driverless rate still needs Bösch et al. (2018). Vehicle-hours and vehicle-km per fleet are in `shuttle_main_runs.md`,
    section 3.
11. Slides for 15 December: problem, area, stops and hubs map, design, method, and first test results if
    Piora is ready.
12. Later: merge the write-ups of steps 1–3 into the report (due about 15 January).

## 12. Where everything is

| What | Where |
|---|---|
| Code guide (file by file) | [docs/shuttle_code_guide.md](shuttle_code_guide.md) |
| Main runs: results (10 December) | [docs/shuttle_main_runs.md](shuttle_main_runs.md), tables and figures in `results/shuttle_results/` |
| Steps 1–2 write-ups | [findings_so_far.md](findings_so_far.md), [gap_analysis.md](gap_analysis.md), [preliminary_findings.md](preliminary_findings.md) |
| Python scripts | `abmt-2026/assignment3_analysis/*.py` |
| Shuttle inputs (stops, hubs, fleets, map) | `abmt-2026/assignment3_analysis/results/shuttle_inputs/` (not in Git) |
| Java code and tests | `abmt2026-projectcode/switzerland/src/{main,test}/java/org/eqasim/switzerland/ch_cmdp/shuttle/` |
| Changed course files | `abmt2026-projectcode/switzerland/src/main/java/org/eqasim/switzerland/ch_cmdp/SwitzerlandConfigurator.java`, `RunSimulation.java` |
| Cluster job scripts | `abmt-2026/assignment3_analysis/jobs/piora/` |
| Java 21 on Piora | `/home/hatim1709/opt/jdk-21.0.13.1+2` |
