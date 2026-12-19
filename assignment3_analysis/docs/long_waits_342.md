# Long waits for bus line 342 in the Le Locle shuttle runs

ABMT 2026, group 1, 12 December 2026. Follows up decisions 9 and 14 of
[consolidation_nelli_hatim.md](consolidation_nelli_hatim.md):
- the 27 trips that in the shuttle runs still take line 342 and wait about three hours for a run after
  15:00 ([le_locle_review.md](le_locle_review.md), section 6.9);
- the longest shuttle wait of 771 s (limit 600 s), the same in every fleet (section 6.8).

It also answers the open point of decision 3: why 972 long first waits remain in `lelocle_b0regel` although
the first-wait rule is on (section 3).

**Sources.**
- Iteration 60 of the six runs in `scenario_inputs/runs/`:
  - `lelocle_b0regel` (no shuttle, 60-min first-wait rule, full timetable);
  - `lelocle_f4`, `f6`, `f8`, `f10` (shuttle, timetable without the 72 runs);
  - `reference` (Hatim's, no rule).
- Inputs: the Le Locle package in `results/le_locle_piora/inputs/`; the full timetable, network and mode-choice
  parameters in `scenario_inputs/`; the Le Locle Java in `../le_locle/le_locle_drt_integration.py`.
- Code: [../investigations/long_waits_342.py](../investigations/long_waits_342.py) (all figures here, about
  2 minutes) and [../investigations/RaptorCheck.java](../investigations/RaptorCheck.java). RaptorCheck runs the
  runs' PT router (SwissRailRaptor with the eqasim parameters from `output_config.xml`) on both timetables:
  for the 27 trips, and for the long first waits of section 3 whose planned route has no run within 60 min.
- Only aggregates are reported. Person ids were used inside the analysis to match clones and runs
  (approved 11 December); no id or coordinate leaves the scripts.

Figures are for `lelocle_f8`. The 27 trips are the same in f4, f6, f8 and f10, with the same chains and waits
(travel time 235.0–235.1 min in every fleet).

## In short

**The first-wait rule works; most of its leak comes from the simulation, not from the rule**
(decision 3, section 3). Of the 972 long first waits left in `lelocle_b0regel`:
- **560 are exempt** outside/border trips.
- **320 come from execution.** In 295 a vehicle of the planned route was missed, almost always refused
  because it was full; in 25 the vehicle came late. Buses have 70 seats and no standing room, while the
  cloned population is at full scale: 1.1% of all PT legs are refused at a stop.
- **92 are routes that break the rule:**
  - 46 were not checked at the executed time: ReRoute and the iteration-0 routes skip the rule;
  - 46 were routed for another departure.

Against the waits the router plans at the executed time, the rule removes 87%. For long transfer waits the
picture is the same: the new transfer rule can remove about half of them (275 of 603 non-exempt); 44% are
refused boardings.

**The 27 trips are 22 persons**, i.e. 10 sampled persons. The cloned population copies each sampled person
ten times, and copies of one person often make the same choice. The three-hour waits have three model causes.
None of them is a choice a traveller would make.

| Cause | Trips | Sampled trips | Longest wait |
|---|---:|---:|---|
| 1. Missed connection: the regional bus 96-110-6 runs 33 min behind its timetable because its network route crosses "artificial" links with a free speed of 3.6 km/h | 8 | 2 | 370 min |
| 2. Long transfer wait planned by the router: the first-wait rule does not check transfers, and the mode choice barely charges waiting | 10 | 4 | 64–145 min |
| 3. Plan and execution at different times: a route planned for a later departure (DMC trip cache), or an agent that never went back through mode choice | 2 | 2 | 147 and 252 min (first wait) |
| Follow-on: the next trip of a cause-2 person leaves on arrival at home | 5 | 2 | 9–19 min |
| Not a long wait (41-min first wait; one run that still exists) | 2 | 2 | 41 min |

**The 771 s shuttle wait has cause 3 as well.** Two copies of one sampled person plan a feeder whose
shuttle leg starts after 09:00. They execute it 13 minutes earlier (08:47). The DRT module takes the time
window from the planned route, so it accepts the request. The first vehicle is at the station from 09:00,
so the wait is the same with every fleet size.

### Recommendations for the combined Java

1. **Give buses their real capacity, and judge the wait rule on planned routes** (section 3).
   - **Capacity.** Add standing room to the bus vehicle types (`Bus`, `BUS`: 70 seats, 0 standing), for
     example to about 100 places for a standard bus. The cloned population is at full scale, so these are
     real-world loads.
   - **Check.** In the reference, refused boardings (`left_behind` in the script) should drop from 1.1% of
     PT legs to close to zero.
   - **Measure the rule on planned routes.** Report its compliance as the trips whose planned route has no
     run within 60 min at the executed time (`first_wait_leak`, "no run within 60 min").
   - **Report the rest by cause.** Executed long waits from refused boardings and late vehicles go
     separately. No routing-side rule can remove them.
2. **Fix the artificial links before the next runs** (cause 1). Buses drive on the road network
   (`SBBTransit.deterministicServiceModes` has no `bus`), while the router plans with the timetable.
   - **The links.** 35 network links of mode `artificial` (33 km in total) have a free speed of 3.6 km/h.
     37 bus routes cross at least 5 min of them, together 257 runs a day.
   - **Worst affected.** Line 92-101 towards Marin (about 110 runs) and 96-110-6 in both directions
     (17 runs each) run about 30 min late. Line 92-101 runs through Hatim's Entre-deux-Lacs area, so both cases are hit.
   - **The fix.** At scenario load, set the free speed of every link whose modes contain `artificial` to a
     road speed (for example 50 km/h), in the combined runs and in their reference.
   - **Check.** Report the arrival lateness per bus line in every run (`lateness_summary` in the script);
     the median should stay within a few minutes.
   - **Alternative.** Add `bus` to `deterministicServiceModes`: buses then keep their timetable exactly, but
     lose congestion.
3. **Key the DMC trip cache by departure time** (cause 3, and the 771 s). In DiscreteModeChoice 2025w33,
   `CachedTripEstimator` keys candidates by person and trip index only. With `tourEstimator=Cumulative`, a PT
   or feeder candidate routed for one estimated departure is reused for another.
   - **Fix.** Port the departure-time key of DMC 2026w12 into the fork through an overriding `TripEstimator`
     binding.
   - **Fallback.** Remove `pt`, `le_locle_shuttle` and `le_locle_shuttle_pt` from `cachedModes`; this
     costs routing time.
4. **Keep the transfer-wait rule** (decision 3, `maxTransferWait_min` 60). It removes cause 2, provided it
   checks every PT leg, including the PT part of shuttle feeder trips. It can remove about half of the long
   transfer waits (section 3.2). It cannot see cause 1, where the planned transfer is 3 min; only
   recommendation 2 removes those waits.
5. **Check the plans that bypass mode choice.** The rule acts only inside mode choice, so two kinds of route
   never meet it:
   - the routes recomputed at iteration 0, which agents not re-chosen since keep (about 2.6% of agents
     under the `StrategyWeightDecay` weights);
   - ReRoute (weight 0.05 per iteration), which re-routes PT at the planned activity end times.

   Together they leave 46 long first waits in `lelocle_b0regel`.
   - **Fix.** After replanning in every iteration, check each selected plan's PT routes against the rule
     (e.g. in a `BeforeMobsimListener`). Send violators through mode choice once, starting with iteration 1.
   - **Otherwise** report the count.
6. **Count the shuttle's edge cases in every run** (decision 14), in both areas:
   - shuttle legs that start before service begin;
   - waits above the promised maximum;
   - rejections and `stuckAndAbort` by mode.
   - **Fix.** The DRT module takes the time window from the planned route and does not check service begin
     at request time. Recommendation 3 closes most of the gap between plan and execution. A request check
     would turn these cases into stuck agents, which is worse.
7. **Report outside/border trips separately** in every wait figure. They are 29% of PT trips and 58% of
   the long first waits. The rule cannot act on them.
8. **Define "lost their option" (decision 9) by removed runs**, i.e. runs whose first stop departs
   09:00–14:59, not by boarding time. One of the 27 trips boards at 09:05 a run that left its first stop
   at 08:57 and still exists.

## 1 The 27 trips

**Selection.** Trips that in `lelocle_b0regel` board line 342 between 09:00 and 15:00 (Nelli's definition,
`le_locle_gewinner_verlierer.py`). That is 276 trips, 131 sampled trips and 108 sampled persons. The 342
group of a shuttle run is those trips that are PT trips with a 342 leg there. In f8 that is 27 trips; f4,
f6 and f10 have the same 27 trips, of the same kinds.

**Clones.**
- `AgentCloner.java` numbers copy *k* of person *i* as *k*·10^*d* + *i*, where *d* = 8 (the digits of the
  largest original id).
- Every person id therefore maps back to its sampled person as id mod 10^8. The 224,345 persons with trips
  come from 22,436 sampled persons, at most 10 copies each.
- Copies of one household share one random time shift of up to ±10 min.

**Kinds.** These are defined from the waits of the PT legs in `output_legs`:
- *long transfer wait*: a wait of 60 min or more before a later vehicle;
- *long first wait*: a wait of 60 min or more before the first vehicle;
- *delayed start*: no long wait, but the trip leaves 10 min or more later than in `lelocle_b0regel`;
- *no long wait*: the rest.

### 1.1 Chains (f8)

| Group | Trips (copies / sampled) | Trip, distance | Departure | Chain and waits | Arrival | Lost at next activity |
|---|---|---|---|---|---|---|
| A Missed connection | 7 / 1 | home→work, 15.1 km | 07:03–07:21 | 96-110-6 Neuchâtel écluse → Le Locle Hôtel-de-Ville (first wait 12–29 min, ride 82 min, arrives 33 min late), walk to gare/centre ville (arrives 09:00), **342 at 15:10 (wait 370 min)** → Beau-Site | 15:15 | 360 min at work |
| A | 1 / 1 | outside→work, 16.2 km | 06:59 | as above from Neuchâtel gare sud, 342 at 15:10 (wait 370 min) → Billodes | 15:12 | 360 min |
| B Planned transfer wait | 6 / 1 | education→home, 5.8 km | 12:13–12:29 | rail 91-20-J La Chaux-de-Fonds Les Forges → Le Locle, walk to gare/centre ville, **342 at 15:10 (wait 113–145 min)** → Fiottets | 15:16 | 13–28 min |
| B | 2 / 1 | education→home, 9.6 km | 11:54–12:00 | rail 91-22-E → Les Ponts-de-Martel, 96-110-6 → Chemin-Blanc (33 min late), walk to Chemin des Dolines, **342 at 15:01 (wait 64 min)** → Tertre | 15:08 | 37–43 min |
| B | 1 / 1 | education→home, 10.4 km | 12:00 | 92-302, 92-361, 96-110-6 → Chemin-Blanc, **342 at 15:01 (wait 115 min)** → Tertre | 15:06 | (last activity) |
| B | 1 / 1 | home→work_secondary, 1.8 km | 13:57 | 92-341 → Croisette, walk to Beau-Site, **342 at 15:12 (wait 66 min)** → Communal | 15:21 | 60 min |
| C First wait above the rule | 1 / 1 | home→education, 16.0 km | 10:43 | **342 from Chemin des Dolines at 15:01 (first wait 252 min)**, rail 91-20-J and 91-6-V → Neuchâtel | 16:06 | 240 min |
| C | 1 / 1 | leisure→home, 0.6 km | 12:47 | **342 from Piste Vita at 15:17 (first wait 147 min)** → Fiottets, 1 min ride | 15:20 | 140 min at home |
| D Follow-on | 4 / 1 | home→education, 5.8 km | 15:16 | 342 from Fiottets (wait 19 min), rail 91-20-J | 16:01 | 98–103 min |
| D | 1 / 1 | home→education, 9.6 km | 15:08 | 342 from Tertre (wait 9 min), rail 91-2I-Y, bus 92-311 | 15:51 | 98 min |
| E | 1 / 1 | home→leisure, 3.3 km | 14:19 | 342 from Tertre at 15:03 (first wait 41 min), 92-341 | 15:27 | 40 min |
| E | 1 / 1 | home→other, 3.6 km | 09:02 | 342 at 09:05 (a run that left its first stop at 08:57), rail to Les Brenets | 09:27 | 0 |

The rows sum to 27 trips and 12 sampled trips from 10 sampled persons: the group-D trips are the next trips
of two group-B persons. In 26 of the 27 trips the 342 run leaves after 15:00. The mean travel time is
235.0 min (median 182.4); in both references it is 64.6 min.

### 1.2 Clone outcomes

The ten copies of each sampled trip show whether the outcome is one draw or systematic.
- **Group A home→work.** f8: 7 copies by PT, all with the 370-min wait, and 3 car passengers.
  `lelocle_b0regel`: 7 by PT, 3 car passengers. This is systematic.
- **Group A outside→work.** 1 of 10 copies. The other 9 copies also take line 342, but without a long wait,
  in both runs.
- **Group B, 5.8 km.** f8: 6 by PT with the long wait, 4 car passengers. `lelocle_b0regel`: 7 by PT,
  2 car passengers, 1 walks.
- **Group C, 16.0 km.** 1 of 10 copies. Of the 8 PT copies in `lelocle_b0regel`, 7 switched to the shuttle
  feeder in f8.
- **Group C, 0.6 km.** 1 of 10 copies; the other 9 walk or go by car or car passenger, in both runs alike.

## 2 Causes

### 2.1 Cause 1: missed connection after a late bus (group A, 8 trips)

The router plans these trips for a short transfer. RaptorCheck at the executed departure (07:03–07:21), on
the timetable without the 72 runs:
- 96-110-6 from Neuchâtel at 07:34 reaches Hôtel-de-Ville about 08:24;
- the 342 leaves gare/centre ville at 08:30, a planned wait of 3 min;
- arrival at work 08:34.

The full timetable gives the same route. The first-wait rule checks this planned route and passes it.

In the simulation the bus reaches Hôtel-de-Ville 32.8 min late (median of the 8 legs). The passengers miss
the 08:30 and 08:50 runs. The next run of the same route leaves at 15:10. In the references the same delay
costs only 10 min, because a run left at 09:10. The executed 370-min wait is therefore a missed connection,
not a choice. Walking the remaining 0.5–0.6 km from gare/centre ville would take 9–11 min, but an agent
follows its planned route and cannot change it during the day.

**Why the bus is late.** Along route 4.R of 96-110-6 the median boarding lateness is about 0–1 min up to
La Chaux-du-Milieu (timetable +43 min). From Le Locle Haut-du-Quartier (+46 min) onwards it is 31–34 min.
The 3-minute section between the two (8 links, 3.0 km) has 33 min of free-flow time. 31 min of it come from
three links of mode `artificial,bus`:
- 500–706 m long;
- free speed 3.6 km/h (1 m/s).

These links fill gaps in the map-matching of the bus routes. Since buses drive on the network
(`deterministicServiceModes` = rail, tram, funicular, ferry and others, not bus), they cost their full
free-flow time.

The same happens on:
- route 3.H, the opposite direction: 27–31 min late from Les Grattes onwards, artificial links between
  La Tourne and Les Grattes;
- line 92-101 towards Marin: 32 min late from Croix-du-Marché onwards; the section Prébarreau–Croix-du-Marché
  has two artificial links at 3.6 km/h (1.6 km and 0.3 km, 33 min of free-flow time).

| Run-wide, `lelocle_f8` | Value |
|---|---|
| Artificial links in the network / at 3.6 km/h | 553 / 35 (33.2 km) |
| Bus routes crossing artificial links / with ≥ 5 min free-flow on them | 111 / 37 (257 runs a day) |
| Bus legs arriving ≥ 15 min late | 9.6% (7,966 of 83,132); 6,418 of them on 92-101, 1,444 on 96-110-6 |
| Median arrival lateness of 96-110-6 legs / of all bus legs | 21.6 / 0.6 min |
| Median boarding lateness on 92-101 towards Marin, from Croix-du-Marché on | 29–34 min by stop |
| Rail legs arriving ≥ 5 min late | 0.0% |

The values are the same in all six runs, the references included. This is a property of the base
scenario, not of the shuttle.

### 2.2 Cause 2: long transfer waits that the router plans and the mode choice accepts (group B, 10 trips)

**The router plans these waits.** RaptorCheck returns the executed route at the executed departure, for
example a planned wait of 145 min at gare/centre ville for the 12:13 departure. The router accepts it for
two reasons:
- **Only line 342 within reach.** Except for the 1.8 km trip, the only line that stops within 400 m of
  home (the router's `searchRadius`) is 342. Other lines stop further away; gare/centre ville, for example,
  is 0.56 km from the 5.8 km trips' homes. Without the 72 runs, the router has nothing else to offer
  between 09:00 and 15:00.
- **One wait was shorter than planned.** For the two 9.6 km trips the router planned 97 min at Chemin des
  Dolines. The 96-110-6 arrived 33 min late, which cut the wait to 64 min.
- **A direct walk costs more.** Walking 5.8–10.4 km, multiplied by `directWalkFactor` 3, costs more than
  the PT route.

**The mode choice accepts them.** A transfer wait costs `pt.betaWaitingTime_u_min` = −0.02 per 10 min:
- 145 min cost −0.29;
- walking the whole 5.8 km (97 min) costs about −5.6 in its base terms.

**The first-wait rule does not look at transfers.**

**Shuttle options:**
- **The 6 trips of 5.8 km could use the feeder.** Home is 88 m from a shuttle stop, the chain has a rail
  leg to Le Locle station, and the shuttle leg would start inside the window (12:47 for the first copy).
  No copy chose it; the PT alternative pays only −0.23 to −0.29 for its long wait.
- **The other 4 trips cannot use the shuttle.** Their chains have no rail leg (shuttle + bus is not
  allowed), and the origins lie 7.8–8.7 km away or, for the 1.8 km trip, 694 m from the nearest shuttle
  stop (radius 500 m).

With the transfer rule of decision 3, these PT candidates become infeasible.

### 2.3 Cause 3: plan and execution at different times (group C, 2 trips; the 771 s)

**Leisure→home, 0.6 km, first wait 147 min.**
- RaptorCheck at the executed departure (12:47) returns no PT route: the direct walk (11 min) times 3 is
  cheaper.
- The executed route (342 Piste Vita → Fiottets) is the router's answer only for departures from about
  14:47.
- The route was therefore planned for a departure about two hours later than the trip left. It is the
  third trip of the day; the two before are by car passenger (09:00 and 11:59).
- **Likely mechanism** (to confirm on Piora, section 4). `tourEstimator=Cumulative` moves the estimated departure of later trips behind the
  estimated arrival of earlier ones. With the 342 gap, an earlier trip by PT arrives late in some
  candidates. The DMC 2025w33 trip cache stores the PT candidate under person and trip index, without the
  departure time, and reuses it for the candidate that is executed (earlier trips by car passenger,
  departure 12:47).
- The first-wait rule checks the cached candidate (planned wait short) and passes it.

**Home→education, 16.0 km, first wait 252 min.**
- RaptorCheck at the executed departure (10:43) returns exactly this route. Within 400 m of home only line
  342 stops; its next run leaves at 15:01.
- The rule would reject it in mode choice. This first trip of the day cannot be shifted.
- The likely explanation is an agent that was never re-chosen after iteration 0, where all PT routes are
  recomputed with the new timetable without the rule.
- 7 of the 8 PT copies left PT for the feeder, which fits.
- To verify on Piora (section 4).

**The 771 s shuttle wait** (`lelocle_f4` to `f10` alike):
- **The legs.** Two shuttle legs depart 08:47 at Le Locle gare/centre ville for Côte de la Jaluse, vehicle
  `le_locle_shuttle_0`, pickup 09:00:15 (service begin plus the 15 s stop).
- **The trips.** Both are other→education trips by `le_locle_shuttle_pt`, leaving 07:27 and 07:28. Their
  train reaches Le Locle at 08:40.
- **One sampled person.** The two legs are 2 of the 10 copies of one sampled person. The other copies:
  3 car passenger, 2 shuttle + PT, 5 PT on other lines; in `lelocle_b0regel` 5 car passenger and 5 PT.
- **Planned after 09:00.** The Le Locle scope constraint admits a shuttle leg only if it starts at or after
  09:00. The legs were therefore planned to start later than they did.
- **Why the request is accepted.** The DRT request takes its latest pickup and drop-off from the route's
  stored constraints, i.e. from the planned time, not from the submission time. Nothing in the DRT module
  checks the service begin.
- **Why every fleet gives 771 s.** Every vehicle starts at the station at 09:00, so the pickup time does
  not depend on the fleet size.
- **The likely cause** is the same as above: the feeder candidate was estimated for a later departure
  than the one executed. The submitted request's time window, an iteration-60 event, settles it
  (section 4).

**Per iteration** (`drt_customer_stats`, identical in all four fleets):
- the maximum shuttle wait is above 600 s in every iteration from 1 to 60;
- 2,711 s in iterations 4–6, 11–17 and 29–37;
- 3,018 s in iterations 7–10 and 18–28;
- 771 s from iteration 38 on.

Requests 45–50 min before service begin were served then. In iteration 60, 2 requests in the 08:00 time bin
were rejected. These are not copies of the 771 s trip: all ten copies completed their trip.

## 3 The first-wait rule's leak, run-wide

PT trips (main mode `pt`) with a wait of 60 min or more:

| | `reference` (no rule) | `lelocle_b0regel` | `lelocle_f8` |
|---|---:|---:|---:|
| PT trips | 74,416 | 74,012 | 73,834 |
| of which outside/border (exempt, mode fixed) | 21,486 | 21,480 | 21,489 |
| First wait ≥ 60 min | 1,297 | 972 | 981 |
| of which not exempt | 731 | 412 | 421 |
| of these, after an activity shorter than 1 min | 76 | 54 | 55 |
| Transfer wait ≥ 60 min | 1,225 | 1,207 | 1,224 |
| of which not exempt | 616 | 603 | 620 |
| of all, after a leg arriving ≥ 5 min late | 227 | 225 | 236 |

### 3.1 Why 972 long first waits remain

`lelocle_b0regel` keeps 972 long first waits, against 1,297 in `reference`. The rule
(`FirstWaitConstraint.validateAfterEstimation`) checks the routed first wait of every `pt` and feeder candidate
at the departure that mode choice estimates. A long first wait in the simulation therefore has one of four
origins:
1. the trip is exempt;
2. the simulation did not run as the timetable says (a full vehicle, an early or a late vehicle);
3. the plan was routed at another time than the trip left;
4. the plan was never checked.

**Classes.** The script (`first_wait_leak`) gives each long first wait the first class that applies, from the
first PT leg, the timetable of its planned line and route, and the boardings of all other passengers:
- **Missed a run of the planned route.** A run of the planned line and route was due at the stop within
  60 min after the agent arrived, and before the run it boarded. An agent boards any vehicle of its planned
  route, so it was refused or the vehicle had already gone. The sub-class is "refused" if other passengers
  boarded that run at that stop after the agent arrived.
- **Boarded run came late.** The boarded run was due within 60 min of arrival; the wait is long only because
  that vehicle was late.
- **No run within 60 min.** The planned route has no run in the first 60 min after the agent's arrival, so
  the route itself breaks the rule at the executed time. RaptorCheck then routes the trip at the executed
  departure (full timetable, router set-up of the run):
  - if it returns the same long wait (same line, route variant and stop), the rule would have rejected PT at
    this time, so the plan was not checked at this time;
  - if it returns a first wait under 60 min, the plan was routed for another departure.

| PT trips with a first wait ≥ 60 min | `reference` (no rule) | `lelocle_b0regel` (rule) |
|---|---:|---:|
| All | 1,297 | 972 |
| Exempt (outside or border activity at either end) | 566 | 560 |
| Missed a run of the planned route: refused (others boarded it after the agent arrived) | 205 | 207 |
| Missed a run of the planned route: no other boarding at that stop | 77 | 81 |
| Missed a run of the planned route: it left about 1 min before its timetable | 7 | 7 |
| Boarded run due within 60 min, came late | 25 | 25 |
| No run within 60 min; the router returns this wait at the executed departure | 362 | 46 |
| No run within 60 min; the router returns a first wait under 60 min | 52 | 46 |
| No run within 60 min; the router returns no PT route | 3 | 0 |

**What the rule does.**
- It removes 316 of the 362 long first waits that the router plans at the executed time (87%).
- For first trips of the day, which leave exactly when mode choice expects them to, it removes 110 of 112.
- The execution classes are the same with and without the rule (314 and 320 trips). The rule cannot see
  them, because the router plans with the timetable and without vehicle capacity.

**Refused boardings: the largest non-exempt class.**
- The missed vehicle was at capacity when it left the stop in 272 of 318 "refused" cases and in 172 of 194
  "no other boarding" cases (all trips, exempt included). So both classes are mostly full vehicles.
- **Bus capacity.** Every bus vehicle type has 70 seats and no standing room (`Bus`, `BUS` in
  `neuchatel_transit_vehicles.xml.gz`); most trains have 400. The cloned population is at full scale
  (`flowCapacityFactor` 1.0).
- **Scale.** In `lelocle_b0regel`, 1,244 of 112,297 PT legs (1.1%) were refused by a vehicle of their own
  route; in 1,127 of them the vehicle was at capacity (median load 70). 88% of the refusals are on buses.
- **Worst lines.** 96-736 (411), 92-120 (247), rail 91-6-V (149), 96-163 (116) and 96-110-6 (89).
- The figures are the same in all six runs.

**The 92 route cases.**
- **46 plans were not checked at the executed time.** In 2 of them the trip is the first of the day, so the
  agent's PT plan never passed the rule. Three mechanisms leave a plan unchecked:
  - the routes recomputed at iteration 0 without the rule, kept by agents not re-chosen since;
  - ReRoute (weight 0.05 in every iteration), which re-routes PT at the planned activity end times without
    the rule;
  - mode choice estimating a later trip at another departure (the trip cache of section 2.3).
- **46 plans were routed for another departure.** These are later trips that left at another time than
  their route was planned for.
- **Fallback ruled out.** The other candidate, "all alternatives infeasible, the fallback keeps PT", is
  excluded: `fallbackBehaviour` is `EXCEPTION`, so such an agent would stop the run.

### 3.2 The same for transfer waits (decision 3)

Long transfer waits classified in the same way. The class is that of the first transfer wait of 60 min or
more in the trip. The 1,207 long transfer waits in `lelocle_b0regel`, of which 603 are not exempt:

| Not exempt, `lelocle_b0regel` | Trips | Share |
|---|---:|---:|
| No run within 60 min; previous leg on time: a long transfer planned by the router | 275 | 46% |
| Refused or missed a run of the planned route | 263 | 44% |
| No run within 60 min; previous leg ≥ 5 min late: planned connection missed | 65 | 11% |

The transfer rule can remove the first row, about half. The rest are refused boardings and late buses, as
for first waits. In `reference` the split is the same: 284, 264 and 67.

## 4 Still to do on Piora (Sunday)

Only aggregates; no person ids leave Piora. Never open plans, persons, households or `*dmc_utilities*` files.

1. **`output_events.xml.gz`** of `lelocle_b0regel` and `lelocle_f4`–`f10` (iteration 60):
   - `stuckAndAbort` events: count by run and leg mode (decision 14);
   - DRT `PassengerRequest rejected` events of `le_locle_shuttle`: count by hour, and the trip type behind the
     2 rejections before 09:00;
   - DRT request-submitted events of `le_locle_shuttle` before 09:00: submission time and the latest pickup
     and drop-off times the event carries, which give the planned departure behind the 771 s legs.
2. **`ITERS/it.0/0.trips.csv.gz` and `0.legs.csv.gz`** of `lelocle_f8` (iteration 0, after the routes were
   recomputed with the new timetable). For the 27 trips (matched by trip id inside the script):
   - mode and chain at iteration 0;
   - whether the 16.0 km home→education trip already had the 252-min route, which confirms "never re-chosen";
   - whether the group A routes already had the 3-min planned transfer.
3. **Per-iteration DRT legs** (`ITERS/it.N/N.drt_legs_le_locle_shuttle.csv`, iterations 4–37, if written).
   Legs with a wait above 600 s: departure time, start and end stop, vehicle; this locates the 2,711 s and
   3,018 s waits. These files hold person ids, so ask Hatim first whether they count as agreed files.
4. **For the combined runs.**
   - Apply recommendation 2, then check with `lateness_summary` that 92-101 and 96-110-6 run within a few
     minutes of their timetable.
   - Apply recommendation 1, then check with `left_behind` that refused boardings are close to zero.

Iterations 1–59 do not write trips, so re-choice between iteration 0 and 60 cannot be observed directly.

## 5 Notes on method

- **Waits** are the `wait_time` of PT legs in `output_legs` (arrival at the stop until boarding).
- **Lateness** uses the leg's `vehicle_id`, which identifies one timetable run (4,865 runs, 4,865 vehicles).
  It is computed against the timetable the run used: full for the references, without the 72 runs for the
  shuttle runs. Stops served twice by a run are matched by time.
- **Shuttle access** follows `LeLocleShuttle.Scope`:
  - 500 m straight line to one of the 33 shuttle stops;
  - shuttle + PT only with a rail leg at Le Locle station;
  - shuttle leg start in [09:00, 15:00).
  The script checks the executed chain only. A feeder that would need a different PT chain is reported as
  not checked.
- **RaptorCheck** reproduces the runs' router set-up (`RaptorUtils` static config, `EqasimRaptorUtils`
  parameters). Check: on the full timetable it returns the `lelocle_b0regel` chains of the two group C
  trips (same line, stop and run). On the timetable without the 72 runs it returns the executed f8 chain for
  every trip of groups B, D and E, and the 16.0 km group C trip.
- **Walk times** use 1.3 m/s and a beeline factor of 1.3, as the runs do. Utility terms are indicative: base
  terms only, without person attributes.
