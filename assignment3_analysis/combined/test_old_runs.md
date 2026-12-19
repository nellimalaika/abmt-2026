# Test on the old runs (10–11 December)

The scripts of this folder were run with `--preset old` on the single-service runs:

- Entre-deux-Lacs: `reference` against `c-2.4_f2` (main case, 2 vehicles).
- Le Locle: `lelocle_b0regel` against `lelocle_f8` (8 vehicles).

They are compared with `../docs/shuttle_fleet_runs.md` (EDL) and section (b) of
`../docs/consolidation_nelli_hatim.md` (Le Locle). The documents give iteration 60; the scripts give the
mean of iterations 41–60 and iteration 60, so the table shows iteration 60 unless marked. Outputs:
`results/old_edl*`, `results/old_lelocle*` (not committed). Last run on 12 December, with decisions 6, 7
and 8 of 12 December (`../docs/combined_runs.md`) built in.

## 1. Shuttle statistics (`measures.py`)

| Measure | EDL documented | EDL script | Le Locle documented | Le Locle script |
|---|---|---|---|---|
| Requests | 83 | 83 (mean 83.0 ± 0.6) | 436 | 436 (mean 433.4 ± 2.0) |
| Requests per 1,000 residents | 9.9 (study area, 8,390) | 9.6 (within 550 m, 8,650) | – | 67.1 (within 500 m, 6,460) |
| Rides | 80 | 80 (mean 79.5) | 422 | 422 (mean 421.0) |
| Rejected | 4% | 3.6% (mean 4.2%) | 14 (3%) | 14 (3%) |
| Mean wait | 5.5 min | 5.6 min (mean 5.4) | 2.2 min | 2.2 min |
| 95th percentile wait | 12.0 min | 12.2 min (mean 11.9) | 4.6 min | 4.6 min |
| Longest wait | – | 14.2 min (mean) | 771 s | 771 s |
| Mean ride | 5.1 min | 5.1 min | 3.0 min, 1.3 km | 3.0 min, 1.3 km |
| Vehicle-km (empty share) | 505 (56%) | 505 (56%) | 439 (23%) | 439 (23.5%) |
| Rides sharing the vehicle | 23–33% | 27.5% (mean 25.7%) | 76% | 75.6% |
| Vehicle-hours in service | 39 | 39 | 50 | 50 |
| Rides per vehicle-hour | 2.1 | 2.05 (mean 2.04) | 8.4 | 8.44 |
| Rides per vehicle-day | 40 | 40 (19.5 h) | – | 52.8 (6.25 h, new) |
| Shuttle-only trips | +43 to +47 | 43 | 164 | 164 |
| Shuttle + train trips | +32 to +34 | 36 | 258 | 258 |

All values agree. The small differences have a known cause:

- Requests per 1,000 residents in Entre-deux-Lacs: decision 8 changed the basis from the study area
  (8,390, the calibration's basis; 83 requests give 9.9) to the residents within 550 m of a stop (8,650;
  9.6). The study-area count is reproduced exactly and given once as a note.
- EDL waits: the document's 5.5 / 12.0 min come from the trips file (wait of the shuttle trips: 5.52 /
  11.96 min). The DRT module's own file, which the script reads, gives 5.59 / 12.20 min for iteration 60.
- EDL shuttle + train: the document counts only residents' trips within the study area (+32 to +34); the
  script counts all shuttle + train trips (36). Shuttle-only and shuttle + train trips add up to the 79–80
  rides.

## 2. Completed trips and aborted agents (`measures.py`)

Residents are those within walking distance of a stop (decision 8): 8,650 in Entre-deux-Lacs (8,576 of
them found in the runs), 6,460 in Le Locle.

| Measure | EDL | Le Locle |
|---|---|---|
| Completed trips by residents, change | −49 (75 missing from 23 persons, 26 gained from 10) | −12 (from 7 persons) |
| Noise band (95%) | 0 to +1 | −3 to +1 |
| Completed trips by all persons, change | +32 | −29 (documented: 29 lost ✓) |
| Area trips, old definition | +11 (documented: +11 ✓) | −19 |
| Agents aborted near the shuttle (their trips) | 27 (81); 23 of them residents | 11 (29) |
| DRT rejections, iteration 60 | 3 | 14 |

With the earlier study-area basis, the EDL residents' change was −48 (22 persons cut short): the new
basis adds one person cut short.

**Finding: in Entre-deux-Lacs, agents are aborted near the shuttle beyond the rejections.**

- The same 21 study-area residents (73 trips) are cut short in every c-2.4 run (2, 3, 4 and 6 vehicles),
  whatever the fleet, while the DRT module rejects only 1–3 requests a day. With 1 vehicle the change is
  −100 with 24 rejections.
- Their first missing trips are short (1–4 km), have both ends within 550 m of a stop, mostly depart at
  07:00–08:00 (to education), and were mostly car passenger trips in the reference. 12 of them complete
  no trip at all.
- Persons far from both shuttles show almost no change (noise band 0 to +1), so this is not noise.
- The old area-trips measure (+11) hides it: 31 persons near Entre-deux-Lacs who were cut short in the
  reference finish their day in the run.
- Likely cause: the shuttle or its routing aborts these agents (for example, no route found or a stop
  problem), not the fleet size. `event_summary.csv` of the combined runs will show it (aborts by leg mode).

**The 771 s wait in Le Locle** comes from the 2 requests made at about 08:47, before the service starts at
09:00 (`output_waitStats_le_locle_shuttle.csv`, time bin 08:30). They are the 0.5% of waits above
10 min. It is the same in every fleet because the first vehicle leaves at 09:00 whatever the fleet.

## 3. Lost their bus and winners and losers (`measures.py`, `winners_losers.py`)

**Group by removed run (decision 6).** The group is the reference trips with a leg on one of the 72
removed runs. Each of the 72 departures has its own transit vehicle (4,865 departures, 4,865 vehicles in
the schedule), and all 970 line-342 legs of the reference ride a vehicle of the schedule.

| | Trips |
|---|---|
| Lost their bus (on a removed run) | 276 (254 persons, 288 boardings) |
| Also boarding between 09:00 and 15:00 | 275 |
| Only by removed run: boards at 15:01 a removed run that started before 15:00 | 1 (slower) |
| No longer in the group: boards at 09:06 a run that started at 08:57 | 1 ("same") |

So the group stays at 276 trips; one trip leaves and one joins. Mean wait 7.5 min, ride 4.7 min,
441.5 passenger-km (boarding-time group: 439.8).

**Winners and losers at 2 min (decision 7)**, lost their bus, by mode in the run:

| Mode in the run | Trips | Faster / same / slower / not completed | Mean change |
|---|---|---|---|
| All | 276 | 121 / 54 / 100 / 1 | +15.3 min |
| Other PT lines | 85 | 5 / 19 / 61 / 0 | +16.5 min |
| Shuttle only | 67 | 56 / 8 / 3 / 0 | −8.9 min |
| Shuttle + train | 33 | 5 / 21 / 7 / 0 | +1.7 min |
| Car passenger | 31 | 31 / 0 / 0 / 0 | −30.5 min |
| Still on line 342 (a run not removed) | 27 | 0 / 0 / 27 / 0 | +170.9 min |
| Walk | 24 | 16 / 6 / 2 / 0 | −5.1 min |
| Car | 8 | 8 / 0 / 0 / 0 | −25.7 min |
| Not completed | 1 | 0 / 0 / 0 / 1 | – |

Losers (slower or not completed): 101 of 276. The trips by mode, and the rows other than "still on
line 342", are the same as in Nelli's `gewinner_verlierer_f8.json` (2-min band, boarding-time group).
Both swapped trips are still on line 342 in the run: the one that leaves the group was unchanged
(0.0 min), the one that joins is 13.2 min slower. So that row becomes 27 slower (boarding-time group:
26 slower, 1 same), its mean +170.4 → +170.9 min, and the group 121 / 54 / 100 / 1 (before: 121 / 55 /
99 / 1).

**Robustness line:** faster / same / slower / not completed at other thresholds.

| Group | Trips | 2 min (definition) | Noise band | 5 min |
|---|---|---|---|---|
| Le Locle, lost their bus | 276 | 121 / 54 / 100 / 1 | 136 / 24 / 115 / 1 | 98 / 88 / 89 / 1 |
| Le Locle, gained an option | 322 | 41 / 43 / 238 / 0 | 52 / 16 / 254 / 0 | 30 / 88 / 204 / 0 |
| Entre-deux-Lacs, gained an option | 64 | 11 / 5 / 48 / 0 | 11 / 5 / 48 / 0 | 10 / 8 / 46 / 0 |

The noise band (±0.15 min in Le Locle, ±0.13 min in Entre-deux-Lacs: the change 95% of unaffected trips
stay within) is far below 2 min, so every change counted is real, not chance.

- Kept by the shuttle: 100 of 276 trips (36%). Shuttle rides / boardings of the removed runs = 1.46
  (documented 1.3–1.5 ✓). Mokumflex kept about 20%.
- Gained an option, Le Locle: 322 trips (148 from other PT, 125 car passenger, 34 car, 15 walk), as in
  Nelli's part B.
- Gained an option, Entre-deux-Lacs: 64 completed trips (33 from car passenger, mean +44 min; 20 from
  PT; 11 from car) and 15 trips not completed in the reference.
- Former car-passenger trips get much slower on the shuttle in both areas (EDL +44 min, Le Locle +37 min).
- Unaffected trips: about 70% have the same travel time to the second, 0.2% change mode.

## 4. Costs (`costs.py`)

| | Documented | Script |
|---|---|---|
| EDL, 2 vehicles: CHF a day (per ride), CHF 60 / 35 | 2,340 / 1,365 (29 / 17) | 2,340 / 1,365 (29.4 / 17.2) |
| EDL, 1 vehicle: CHF per ride | 20 / 12 | 19.9 / 11.6 |
| Le Locle: removed runs | 72 | 72 (18 on each of 4 routes; checked against the policy schedule) |
| Le Locle: bus-km removed | about 200 | 206.0 |
| Le Locle: timetable hours removed | 9.9 | 9.90 (12.87 production hours) |

The removed runs come from `common.removed_departures`, which also defines the "lost their bus" group;
the results did not change when that code moved there.

Le Locle, 8 vehicles, CHF a day (rates from `bus_cost_rate.json`):

| Drivers | Shuttle cost (per ride) | Bus saved | Net cost | Net per passenger |
|---|---|---|---|---|
| Professional (CHF 60) | 3,000 (7.1) | 2,493 (CHF 12.1 per km) | 507 | 1.2 |
| Professional | | 1,442 (CHF 7.0 per km) | 1,558 | 3.7 |
| Professional | | 2,420 (CHF 188 per production hour) | 580 | 1.4 |
| Volunteer (CHF 35) | 1,750 (4.2) | 2,493 | −743 | −1.8 |
| Volunteer | | 1,442 | 308 | 0.7 |
| Volunteer | | 2,420 | −670 | −1.6 |

## 5. Ports of Nelli's scripts

Each port was run next to its original on the same inputs:

| Port | Test | Result |
|---|---|---|
| `le_locle_342_causes.py` | `lelocle_b0regel` / `lelocle_f8`, input schedule | Identical counts (130 / 90 / 56 trips per rule, same breakdowns) |
| `le_locle_342_count.py` | Synthetic events and schedule | Identical counts and schedule check |
| `le_locle_timetable_cut.py` | Synthetic inputs of Nelli's layout (72 departures) | Identical schedule, stop lists, station rows and check numbers |
| `le_locle_vehicles_and_stops.py` | Outputs of both timetable scripts, course JAR | Identical stop and fleet files and station assignment; Java check successful |

The causes script keeps Nelli's group (boarding between 09:00 and 15:00), as the port should; on the old
runs that differs from the "lost their bus" group by the two trips above.

## 6. Substitute trips and the new count files (synthetic test, 12 December)

The old runs have no substitute trips: their shortest shuttle leg is 36 m (EDL) and 117 m (Le Locle), so
the rule (a DRT-mode leg of distance 0) finds none. They also have no `shuttle_substitutes.csv` or
`wait_rule_check.csv`. Re-run after building in decisions 1b/1c: all `.md` tables, `winners_losers*`,
`noise_band.csv` and the cost outputs are identical. `completed_trips.csv` has one new, empty column
(`rejections_aborted_last_iteration`).

To test the new code, a copy of `lelocle_f8` was made with 20 real shuttle rides turned into
substitute trips: 10 shuttle-only and 10 shuttle + train trips, their shuttle leg set to distance 0 and
start link = end link. Made-up `shuttle_substitutes.csv` and `wait_rule_check.csv` files were added. The
copy was deleted afterwards, as it holds person ids. Results:

| Check | Expected | Script |
|---|---|---|
| Substitute trips, by PT / on foot (from the leg after the rejected one) | 4 / 16 | 4 / 16 |
| Shuttle-only / shuttle + train trips, substitutes taken out | 154 / 248 | 154 / 248 |
| Rejection outcomes, last iteration (pt / walk / aborted, sum = 14 rejections) | 9 / 2 / 3 | 9 / 2 / 3, no mismatch note |
| An iteration without a walk row | counts 0 | counts 0 |
| Waiting rule: plans breaking, mean ± sd over 41–60 (last) | 247.5 ± 29.6 (200) | 247.5 ± 29.6 (200) |
| Lost their bus: former riders with a substitute trip | 5 | 5 (4 on foot, 1 by PT); kept share 95/276 |
| Rejected, substitute trip: trips, completed, overlap with lost their bus | 20, all, 5 | 20, all labelled, none "not completed", 5 |
| Gained an option without substitutes | 322 − 15 = 307 | 307 |
| Forced losers: rejections aborted, no substitute route | 3 | 3 |

The faster / same / slower counts of this test mean nothing: the made-up substitutes keep the travel time
of the real ride.

## 7. Combined preset

Dress rehearsal (11–12 December, before decisions 6–8): the c-2.4_f2 trips and legs with the mode names
rewritten to `shuttle_edl` / `shuttle_edl_feeder`, the Le Locle DRT files renamed to `shuttle_lelocle`, and
a synthetic `event_summary.csv`. All three scripts ran with the default preset in 40 s, read the aborts by
leg mode and wrote `aborted_by_mode.csv`. The test data was deleted afterwards. Decisions 6–8 use only
files the old runs also have (legs with `vehicle_id`, the schedule), so they were tested on the old runs.
