# Shuttle main runs: results

Night of 9 to 10 December 2026. Five runs on Piora, all from the baseline's plans cloned ×10, 60
iterations each: the reference (no shuttle) and the shuttle with 2, 4, 6 and 8 vehicles (f2–f8). All
numbers are for one model day and the last iteration unless stated otherwise. Tables and figures come from
`shuttle_results.py` (output in `results/shuttle_results/`).

## 1. In short

- **All five runs finished cleanly:** iteration 60 reached, no invalid shuttle utilities in any
  iteration, no exceptions. Run time 2 h (reference) to 3 h 40 (f8), and all five ran at the same time.
- **About 1,000 trips a day ask for the shuttle, whatever the fleet size.** Six vehicles serve 955 rides
  and reject 5% of requests, which just meets our target (at most 5%). Eight vehicles reject 2%. Four
  vehicles reject 16% and two reject 52%.
- **Recommendation: 6 vehicles** for the variants. It is the smallest fleet that meets the target. Going
  to 8 adds 2% more rides for a third more vehicle-hours.
- **Two thirds of shuttle trips are shuttle + train.** With 6 vehicles: 562 shuttle + train trips and 324
  shuttle-only trips a day. The three stations account for 36% of all boardings and alightings.
- **Where riders come from (6 vehicles, study area):**
  - about a third are former car drivers and a third car passengers;
  - a fifth come from public transport, a tenth from bike, and the rest from walking.
  - At least 345 more trips a day include a train ride.
- **The demand is very high next to real services.** About 950 rides a day for about 8,400 model
  residents is roughly 12 times Kelheim's rate per resident (section 7). In the model's utility,
  walking is expensive and waiting almost free, so a shuttle that turns walking into waiting looks very
  good. A shuttle + train trip pays no transfer penalty, and booking an on-demand ride costs nothing.
  A sensitivity run with a negative shuttle constant is the most useful next variant.
- **Two model limits matter for reading the results:**
  - **The mode choice does not react to the fleet.** It expects the same wait for every fleet and never
    expects a rejection.
  - **A rejected traveller is aborted for the rest of the day.** With 2 vehicles about 1,300 trips a day
    vanish from the model. With 6 vehicles the assumed wait matches the observed one, so the 6-vehicle
    results are consistent.

## 2. The runs

| Run | Vehicles | Start → end (10 Dec) | Run time | Peak memory | Median / last iteration |
|---|---|---|---|---|---|
| reference | – | 00:45 → 02:44 | 1 h 59 | 57 GB | 1:47 / 4:34 min |
| f2 | 2 | 00:42 → 03:56 | 3 h 13 | 75 GB | 3:01 / 5:49 min |
| f4 | 4 | 00:52 → 04:16 | 3 h 24 | 76 GB | 3:12 / 5:56 min |
| f6 | 6 | 00:42 → 03:58 | 3 h 16 | 70 GB | 3:03 / 5:56 min |
| f8 | 8 | 00:52 → 04:32 | 3 h 40 | 72 GB | 3:30 / 5:54 min |

**Checks, all five runs:**
- Slurm state COMPLETED, exit code 0, last iteration 60.
- In every shuttle run, all 61 iterations logged "no invalid shuttle utilities". 0 mode-choice warnings,
  0 exceptions.
- The only ERROR lines are MATSim's usual note about the last activity of freight drivers, the same as in
  the baseline.

**Scheduling (my changes during the night):**
- Another user's jobs held piora6 and piora7 until about 06:00. I moved the pending reference job to
  piora8.
- I let f4 and f8 run on either piora7 or piora8, with piora1–6 excluded. They started on piora8 at once.
- Slurm on Piora does not count memory when it places jobs, so all five ran together on piora8. Their
  peaks add up to about 350 GB of the node's 512 GB.
- For the variants: a whole batch takes about 3.5–4 hours, so the waiting-time variants (10 and 20 min)
  are affordable.

## 3. Shuttle use and service

| | f2 | f4 | f6 | f8 |
|---|---|---|---|---|
| Requests per day | 884 | 969 | 1,005 | 995 |
| Rides served | 423 | 814 | 955 | 974 |
| Rejected requests | 461 (52%) | 155 (16%) | 50 (5.0%) | 21 (2.1%) |
| Completed trips: shuttle only | 165 | 287 | 324 | 323 |
| Completed trips: shuttle + train | 232 | 469 | 562 | 583 |
| Mean / median wait (min) | 7.8 / 7.7 | 5.9 / 5.5 | 5.2 / 4.6 | 4.5 / 3.6 |
| 95% of waits below (min) | 13.3 | 11.8 | 11.4 | 10.9 |
| Waits over 15 min | 3.3% | 1.0% | 0.6% | 0.5% |
| Mean ride: time / distance | 5.2 min / 3.0 km | 5.0 min / 2.8 km | 4.9 min / 2.7 km | 4.8 min / 2.7 km |
| Vehicle-km per day | 1,090 | 1,780 | 2,070 | 2,260 |
| Empty share of vehicle-km | 43% | 40% | 42% | 44% |
| Passengers on board (passenger-km / vehicle-km) | 1.14 | 1.28 | 1.23 | 1.13 |
| Rides shared with another rider for part of the way | 85% | 84% | 84% | 83% |
| Vehicle-hours in service (05:00–00:30) | 39 | 78 | 117 | 156 |
| Rides per vehicle-hour | 10.8 | 10.4 | 8.2 | 6.2 |

Definitions:
- A **request** is one booking. It becomes a **ride** (one shuttle leg) or is **rejected**: the DRT
  module rejects a request when it cannot meet the service promise (wait at most 15 min, arrive at most
  1.5 × direct ride time + 10 min after the request).
- **Completed trips** come from the trips file: a shuttle + train trip has one or two rides.
- Waits over 15 min happen when traffic or later bookings delay a pickup that was promised within 15 min.

![Fleet size against trips, wait, rejections and vehicle-km](../results/shuttle_results/fleet_tradeoff.png)

**Choosing the fleet:**
- From 4 to 6 vehicles: +141 rides (+17%), and rejections fall from 16% to 5%.
- From 6 to 8 vehicles: +19 rides (+2%) for +33% vehicle-hours and +9% vehicle-km.
- So 6 is the smallest fleet that meets the 5% target, but it sits exactly on it. A variant that raises
  demand (the open variant without the hub rule) may push 6 vehicles over 5%. A variant that lowers it
  (surcharge, a shuttle constant) will not.

## 4. Has demand settled?

![Per iteration: share of trips choosing the shuttle, rides, rejections, mean wait](../results/shuttle_results/convergence.png)

- **Settled:** rides grow fast until iteration 20 and slowly after it. f6: 921 rides at iteration 20,
  955 at iteration 60 (+4% over 40 iterations). Rejections and waits are flat after iteration 20.
- **The first panel is the key observation.** The share of trips whose agents choose the shuttle is the
  same in all four runs at every iteration (0.108–0.109% of all trips in the canton at iteration 60, about
  1,030 trips a day). Section 6 explains why.

## 5. Mode shift in the study area

Change in trips per day against the reference, trips with at least one end in the study area:

| Main mode | f2 | f4 | f6 | f8 |
|---|---|---|---|---|
| Shuttle + train | +220 | +445 | +534 | +553 |
| Shuttle only | +165 | +287 | +324 | +323 |
| Car (driver) | −354 | −300 | −302 | −302 |
| Car passenger | −511 | −353 | −300 | −294 |
| Public transport | −236 | −194 | −189 | −181 |
| Bike | −113 | −104 | −104 | −104 |
| Walk | −156 | −73 | −45 | −45 |
| Other (walk loops, cross-border, etc.) | −75 | −20 | −9 | −7 |
| **All trips** | **−1,060** | **−312** | **−91** | **−57** |

![Change in trips per day by mode, study area](../results/shuttle_results/mode_shift.png)

- **Where riders come from (f6):** of the 949 trips that left other modes, 32% were car drivers, 32% car
  passengers, 20% public transport, 11% bike and 5% walking. f8 is almost the same.
- **More train trips:** each shuttle + train trip includes a train. Public transport trips (some of
  which used a train) fell by only 189 while 534 shuttle + train trips appeared, so at least 345 more
  trips a day include a train ride (f6).
- **Trips that vanish:** the "All trips" row should be close to zero but is not. Section 6 explains this.
- **Chance alone is small.** Trips with no end in the study area (825,000 a day) change by at most about
  50 a day per mode between the reference and f4–f8 (at most 0.006 percentage points). The changes in the
  area, 100 to 550 trips per mode, are therefore effects of the shuttle, not chance.
- **Comparing across fleets:** the car, bike and public transport changes are almost the same for 4, 6
  and 8 vehicles, because the mode choice is the same (section 6).

## 6. Two model limits

**The mode choice does not see the fleet:**
- The mode choice predicts the shuttle's wait as half of the slack (maximum travel time minus direct
  ride time): about 6 min for a typical ride, the same for every fleet. It cannot predict a rejection.
- So every run sends the same demand to the shuttle, and the fleet only decides how much of it is served.
- The assumption holds for 6 vehicles. The observed delay (wait plus the ride time beyond the direct ride)
  as a share of the slack:

  | | f2 | f4 | f6 | f8 |
  |---|---|---|---|---|
  | Wait expected by the mode choice | 6.0 min | 6.0 min | 6.0 min | 6.0 min |
  | Observed mean wait | 7.8 min | 5.9 min | 5.2 min | 4.5 min |
  | Observed extra ride time (beyond the direct ride) | 1.0 min | 0.9 min | 0.8 min | 0.8 min |
  | Observed share of the slack (assumed: 0.5) | 0.72 | 0.57 | 0.50 | 0.45 |

- How the share is computed: the direct ride time is estimated from the ratio of direct to driven
  distance (means of the DRT statistics, so an approximation).
- Waiting weighs little in the utility, so the gap for f2 and f4 matters less than the rejections do.

**A rejected traveller loses the rest of the day:**
- MATSim aborts an agent whose shuttle request is rejected ("stuckAndAbort"). That agent makes no further
  trips that day.
- In the events of the last iteration, the number of aborted shuttle travellers equals the number of
  rejected requests:

  | | reference | f2 | f4 | f6 | f8 |
  |---|---|---|---|---|---|
  | Travellers aborted after a rejected shuttle request | 0 | 461 | 155 | 50 | 21 |
  | Other aborts (agents still travelling when the simulation ends) | 2,843 | 2,795 | 2,829 | 2,833 | 2,834 |
  | Trips per day missing against the reference (area + outside) | – | 1,291 | 362 | 95 | 48 |

- Two to three trips go missing per aborted traveller. The other aborts are the same in every run, so they
  have nothing to do with the shuttle.

**What this means for the report:**
- f2 and f4 show what happens when the fleet is too small for the predicted demand. In reality people
  who get rejected would stop booking; the model cannot show that.
- f6 is the run whose assumptions hold, and the run to report in detail.
- In the report: "Fleet size was chosen as the smallest fleet that serves the predicted demand within the
  service promise."

## 7. Is the demand plausible?

- **Comparison with Kelheim:** Kelheim's human-driven on-demand service carried about 159 passengers a
  day for about 17,000 residents (Schlenther & Nagel 2025), about 9 per 1,000 residents.
- **Our model:** f6 serves 955 rides a day for about 8,400 model residents of the study area, about 114
  per 1,000. That is roughly 12 times as many. Some of the riders live elsewhere and travel to the area,
  but that does not explain a factor of 12.
- **Likely reasons.** They follow from the utility functions; how much each one adds has not been
  measured.
  1. **Walking is expensive and waiting almost free.** The shuttle is valued with the calibrated public
     transport parameters (`calibrated_dmc_parameters.yml`, time unit 10 minutes). Each of these costs
     this much utility:

     | | Utility |
     |---|---|
     | 10 min waiting | −0.02 |
     | 10 min in the vehicle | −0.23 |
     | 2 / 5 / 15 min walking | −0.42 / −0.64 / −1.04 (−0.87 × (minutes / 10)^0.449) |
     | One transfer | −0.44 |

     A service that replaces walking with waiting therefore looks very good. Example: walking 15 minutes
     to the station costs −1.04. Walking 3 minutes to a shuttle stop, waiting 6 minutes and riding 5
     minutes costs about −0.63.
  2. **No transfer penalty between shuttle and train.** A bus + train trip pays −0.44 for the change, as
     much as about 19 minutes in the vehicle. eqasim values the shuttle part and the train part of a
     shuttle + train trip separately. The train part alone has no change, so the change from shuttle to
     train costs nothing. This favours shuttle + train trips, two thirds of the demand.
  3. **No shuttle constant** (`alpha_u` = 0). The mode choice values the shuttle like a bus with the
     predicted times. Kelheim needed a negative constant to match real bookings: having to book, and not
     knowing exactly when the vehicle comes, deter people.
  4. **Price:** the normal public transport fare, free with travel passes.
- **Not a reason after all: the wait at the station.** The first version of this report listed it.
  - eqasim leaves out the wait before the first vehicle of every public transport trip: agents are
    assumed to leave in time for the timetable.
  - In a shuttle + train trip, the station wait is the train part's first wait, so it is left out too
    (2 to 25 minutes in the logs).
  - At −0.02 per 10 minutes, counting it would change a trip's utility by at most about −0.05.
  - Since 10 December the code counts it anyway (`valueStationWait`, on by default); the runs above ran
    without it.
- **Reason 2 is addressed in the code since 10 December:** the change between shuttle and train is valued
  like a PT transfer (`valueTransfer`, on by default; the runs above ran without it). The calibration
  batch has one run with the old setting (`cal_c0_asmain`) to measure what the two terms change.
- **Recommendation: a sensitivity run with a negative shuttle constant**, for example one that brings
  demand down to Kelheim's rate per resident, with 6 vehicles.
  - Prepared on 10 December: `RunAdaptConfigForShuttle --shuttle-constant <value>` and
    `jobs/piora/calibration.sh`, one 10% run per constant (0, −0.5, −1, −2, −3) plus one with the old
    setting.
  - **Ran on 10 December:** [shuttle_calibration.md](shuttle_calibration.md).
    - The station wait and the change cut demand by 28% (reason 2 above).
    - Kelheim's rate needs a constant of about −2.5.
    - The target is still to be chosen.

## 8. When and where

![Shuttle trips and rejected requests per hour](../results/shuttle_results/shuttle_by_hour.png)

**When:**
- Peaks at 07:00 (about 105 trips per hour with 6–8 vehicles), 13:00 (about 80) and 17:00 (77 with 6
  vehicles, 91 with 8).
- With 6 vehicles the rejections fall mostly at 16:00–18:00 (26 of 50) and at 07:00 (7). The evening
  peak is the binding one.

**Where (f6, boardings + alightings per day):**
- The three valley villages with a station dominate: Le Landeron 637, Cornaux 518, Cressier 493
  (86% of all).
- The hill villages see little use: Wavre 81, Enges 71, Lignières 44, the hamlets 51 and Thielle 15.
- Busiest stops:
  - Cornaux NE station 312;
  - Le Landeron station 201;
  - Cressier NE station 178;
  - Cressier NE, gare 127;
  - Cressier NE, Sansfoin 123;
  - Le Landeron, Vieille-Ville 116;
  - the new stop Grand-Pont (Cornaux) 112.
- Hubs carry 76% of boardings and alightings and the three stations 36%. The five new stops carry 8%,
  three quarters of it at Grand-Pont.
- Unused with 6 vehicles: Thielle-Wavre, Lignières Les Sassels, Enges Verger-du-Bas and the new stops
  Champ-de-la-Croix and Chemin des Ecrieux (Lignières).

## 9. Not done yet, and next steps

**Not done:**
- **Costs (added 11 December):** CHF 60 (professional drivers) and CHF 35 (volunteers) per vehicle-hour,
  all-in. Per ride served: f2 CHF 5.5 / 3.2, f4 5.7 / 3.4, f6 7.4 / 4.3, f8 9.6 / 5.6
  (`results/shuttle_results/costs.csv`). These are low only because the demand at constant 0 is about 12
  times that of comparable services; the calibrated main case costs CHF 29 / 17 per ride
  ([shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 5).

**Next steps (your decisions):**
1. **Fleet for the variants:** I recommend 6 vehicles. Then `bash variants.sh 6 60 2.5 waits` in
   `~/abmt/jobs` runs four variants at once (about 4 hours): open (no hub rule), surcharge CHF 2.50, and
   maximum wait 10 and 20 min. Without `waits`, only the first two. The script puts half the runs on
   piora7; if that node is busy again, I can move them as tonight. (Superseded on 10 December: the
   variants run at the calibrated constant −2.4 with 2 vehicles, see
   [shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 7.)
2. **Shuttle constant** (section 7): calibrated in [shuttle_calibration.md](shuttle_calibration.md).
   With a calibrated constant demand falls to about a tenth, so the fleet choice above has to be redone
   before the variants.
3. **Cost rates** from Bösch et al. (2018), then the cost per ride. (Done 11 December for human-driven
   service, from Swiss figures; the automated rate is still open.)
4. **Slides for 15 December:** the fleet table, the convergence figure, the mode shift and the
   plausibility point are the natural results slides.
5. **Clean up /scratch** (92% full): the timing runs and the shuttle test (about 3 GB each) are no longer
   needed. Each main run folder holds about 3 GB, including the events.
6. **Commit:** `shuttle_results.py` (extended, see below) and these docs are not committed (the whole
   `assignment3_analysis/` folder is untracked in the team repository).

## 10. What I did and read

- **Copied home** (agreed list in `collect_outputs.sh`, 109 MB per run):
  - the five runs to `scenario_inputs/runs/<run>/`;
  - for testing the script beforehand, the shuttle test and the cloned timing run.
- **Read on Piora:**
  - job logs (only counts and messages with numbers masked), Slurm accounting, `stopwatch.csv`,
    `modestats.csv` and the DRT statistics files;
  - in the events of the last iteration, only the number of events by type and mode (no person IDs
    printed).
- **`shuttle_results.py` additions:**
  - the "outside" trip group (noise gauge);
  - per-iteration statistics and the convergence figure;
  - the delay-share check, requests and missing trips;
  - rejections by hour, stop use and the mode-shift figure.
  - Its trip and leg reading is unchanged (no person column read).
- **Outputs** in `results/shuttle_results/`: `summary.csv`, `drt_stats.csv`, `mode_shares.csv`,
  `mode_shift.csv`, `iteration_stats.csv`, `shuttle_by_hour.csv`, `rejections_by_time.csv`,
  `stop_use.csv`, `shuttle_legs.csv`, the four figures, and the console output in
  `results/shuttle_results.log`.
