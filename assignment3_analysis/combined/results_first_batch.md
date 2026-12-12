# First combined batch: results (12 December)

Six combined runs (both shuttles in one run) against their own reference `comb_ref`. The reference has the
original timetable, line 342 running all day, no shuttle, the waiting rule, and the new vehicles and
network. The runs are:

- `comb_c-2.4_e1_l2` … `comb_c-2.4_e4_l6`: fleet series at constant −2.4. `eN_lM` = N vehicles in
  Entre-deux-Lacs (EDL), M in Le Locle (LL).
- `comb_c-1.7_e3_l6` and `comb_c-3.2_e3_l6`: flank constants for the recalibration.

All six runs come from `measures.py`, `winners_losers.py` and `costs.py` of this folder (default preset,
both services), against `comb_ref`. The three scripts took 3 min for all six. Shuttle statistics are means
over iterations 41–60 (last iteration in brackets where it matters). Trip measures are from the last
iteration (60). Generated tables: `results/first_batch/` (not committed). Counts and shares only.

## 1. Findings

1. **Constant:** −2.4 gives Entre-deux-Lacs 8.4–9.0 requests a day per 1,000 residents, below the target
   of 10. The fit over the three constants puts the target at **−2.25** (−2.28 on the calibration's
   8,390 residents). Le Locle at −2.4 matches the Mokumflex check: shuttle rides are 0.20–0.21 times the
   former bus boardings, against Mokumflex's 0.20.
2. **Fleet (at most about 4% rejected):**
   - Entre-deux-Lacs: **2 vehicles** reject 4.3% (3 vehicles: 2.9%).
   - Le Locle: **2 vehicles** reject 1.7%, the smallest fleet tested.
   - About 2 rejections a day in EDL and 1 in LL do not depend on the fleet (section 3). They set a floor
     under the rejected share.
3. **Rejections no longer abort anyone:** every rejection became a substitute trip. Substitutes are slow,
   though: in Entre-deux-Lacs with 1 vehicle, the 22 substitute trips take on average 71 min longer than
   in the reference.
4. **Le Locle, lost their bus (263 trips):** 128–133 faster, 48–54 same, 78–86 slower, none not
   completed (2-min threshold). Only 7% of the former riders use the shuttle (19 of 263 at −2.4): 44%
   move to other bus lines (11.5 min slower on average), 27% to car passenger (28 min faster).
5. **Costs at 2 + 2 vehicles:** Entre-deux-Lacs CHF 2,340 a day with professional drivers (CHF 34 per
   ride), CHF 1,365 with volunteers. Le Locle's shuttle costs CHF 750 (CHF 438) a day and saves
   CHF 2,493 of bus cost at the central rate: net saving CHF 1,743 a day.
6. **What looks wrong** (section 9):
   - the pooled share is not split by shuttle;
   - EDL residents lose 13–34 trips a day to end-of-day aborts, and the loss grows with shuttle demand;
   - the shuttle draws mostly car-passenger trips, which become much slower.

## 2. Recalibration

Requests a day, mean ± sd over iterations 41–60. Residents within walking distance of a stop: EDL 8,650,
LL 6,460 (decision 8 of 12 December).

| Constant | Runs | EDL requests | EDL per 1,000 | LL requests | LL per 1,000 | LL rides / former boardings |
|---|---|---|---|---|---|---|
| −3.2 | e3_l6 | 33.7 ± 0.7 | 3.9 | 30.4 ± 0.8 | 4.7 | 0.11 |
| −2.4 | 4 fleets | 72.7–77.5 (mean 75.0) | 8.4–9.0 | 56.8–59.8 (mean 58.2) | 8.8–9.2 | 0.20–0.21 |
| −1.7 | e3_l6 | 145.6 ± 2.7 | 16.8 | 115.8 ± 0.5 | 17.9 | 0.42 |

- **Fit:** ln(requests a day) = a + b × constant, weighted by the counting noise. The −2.4 point is the
  mean of its four fleets: the mode choice does not see the fleet.
  - EDL: a = 6.626, b = 0.964.
  - LL: a = 6.304, b = 0.925.
  - Both slopes are close to the calibration's 0.934.
- **Constant for the EDL target of 10 per 1,000:**
  - **−2.25** for 86.5 requests (8,650 residents, decision 8);
  - −2.28 for 83.9 requests (8,390, the calibration's basis);
  - log-linear interpolation between −2.4 and −1.7 gives the same values.
- **Demand at −2.4 fell** from 83 requests a day in the single-service run of 10 December to 75. The
  EDL promise is the same as then (15 min, 1.5 × direct + 10 min). What changed:
  - zone-exact fares (decision 6);
  - the waiting rule, now also on transfer waits (decision 3);
  - vehicles by line class and the network fix (decision 2);
  - substitute trips after a rejection.

  The runs do not separate which of these lowers demand.
- **Le Locle against Mokumflex.** Mokumflex carried 15.9 passengers a day where the bus had 78.1 (0.20).
  Here the shuttle's rides are divided by the boardings of the 72 removed runs in `comb_ref` (274). The
  ratio would be exactly 0.20 at about −2.45 (−2.45 interpolating between −3.2 and −2.4, −2.47 by the
  fit), so −2.4 passes the check. The kept share (former riders
  who now use the shuttle) is much lower, 7%: most shuttle riders are new to it (section 5).
- **If the constant moves to −2.25,** EDL demand rises by about 15% (75 → 86) and Le Locle's by about 15%
  (58 → 67). This matters for the fleet (section 3).

## 3. Fleet

Rejected share, mean over iterations 41–60 (last iteration).

| Fleet | EDL vehicles | EDL rejected | EDL rejections a day | LL vehicles | LL rejected | LL rejections a day |
|---|---|---|---|---|---|---|
| e1_l2 | 1 | 30.7% (31.6%) | 22.7 | 2 | 1.7% (1.7%) | 1.0 |
| e2_l3 | 2 | **4.3%** (5.4%) | 3.1 | 3 | 1.7% (1.8%) | 1.0 |
| e3_l4 | 3 | 2.9% (2.5%) | 2.2 | 4 | 1.8% (1.8%) | 1.0 |
| e4_l6 | 4 | 2.6% (2.6%) | 2.0 | 6 | 1.7% (1.7%) | 1.0 |
| c-1.7, e3_l6 | 3 | 1.6% (2.0%) | 2.4 | 6 | 0.9% (0.9%) | 1.0 |
| c-3.2, e3_l6 | 3 | 8.9% (8.6%) | 3.0 | 6 | 0% | 0 |

- **Some rejections do not depend on the fleet.**
  - EDL rejects 2–3 requests a day whatever the fleet (2, 3 or 4 vehicles) and the constant. In the last
    iteration they fall in the 30-min bins:
    - with 3 or 4 vehicles: 16:30 and 17:30 (the two runs are identical);
    - with 2 vehicles: 16:30, 17:30 and 18:00;
    - at −1.7: 13:00 and twice 17:30;
    - at −3.2: 16:30, 17:30 and 18:30. With only 34 requests and 3 vehicles, these 3 make 8.9%.
  - LL rejects exactly one request a day, in the 13:30 bin, with 2, 3, 4 or 6 vehicles (none at −3.2).
  - These requests probably cannot be served within the promise from where the vehicles wait. More
    vehicles will not help. Which requests they are needs the per-request file, which stays excluded
    (person ids).
  - They put a floor of about 2.6% (EDL) and 1.7% (LL) under the rejected share at −2.4.
- **Entre-deux-Lacs: 2 vehicles** (4.3%, "about 4%"; Colditz: below 5%).
  - The last iteration gives 5.4%, and 3 vehicles give 2.9%.
  - At −2.25 demand rises by about 15%, which would push 2 vehicles above 5%. If the constant is
    recalibrated, the fleet series should be checked again: 2 or 3 vehicles.
- **Le Locle: 2 vehicles** (1.7%, the one fleet-independent rejection).
  - One vehicle was not tested. With 2 vehicles the 95th-percentile wait is 8.8 min, against the 10-min
    promise, and the longest wait is 9.9 min.
  - One vehicle would need 59 rides in 6.25 h (9.4 an hour). That is likely too many for the 10-min
    promise; it would need a run.

## 4. Shuttle statistics at −2.4, chosen fleets

| Measure | EDL, 2 vehicles (e2_l3) | LL, 2 vehicles (e1_l2) |
|---|---|---|
| Requests a day (per 1,000 residents) | 72.7 (8.4) | 59.8 (9.2) |
| Rides; rejected | 69.5; 4.3% | 58.8; 1.7% |
| Mean / median / 95th percentile wait | 4.7 / 4.3 / 10.0 min | 3.8 / 3.2 / 8.8 min |
| Longest wait (promise) | 13.5 min (15) | 9.9 min (10) |
| Waits above the promise | 0 | 0.2 a day (0.3%) |
| Mean ride | 4.9 min, 3.3 km | 3.6 min, 1.4 km |
| Vehicle-km (empty share) | 436 (55%) | 106 (43%) |
| Vehicle-hours in service | 39.0 | 12.5 |
| Rides per vehicle-hour | 1.8 | 4.7 |
| Rides per vehicle-day (service hours) | 34.8 (19.5 h) | 29.4 (6.25 h) |
| Shuttle-only / shuttle + train trips | 42 / 27 | 21 / 37 |
| Substitute trips (by PT / on foot) | 3 / 1 | 1 / 0 |

- Bern's 32 passengers per vehicle-day (decision 8, reported as an outcome): EDL 34.8, LL 29.4.
- **Pooled share:** not available per shuttle (section 9). Both shuttles together: 37% of rides in e2_l3
  and 40% in e1_l2.

## 5. Le Locle: lost their bus

The reference trips on the 72 removed runs of line 342: 263 trips by 242 persons, 274 boardings. Mean
wait 7.4 min, ride 4.3 min, 418 passenger-km. By the earlier boarding-time definition: also 263 trips, one
leaves and one joins (decision 6).

By mode in the run, constant −2.4, 2 vehicles in Le Locle (`e1_l2`). The other −2.4 fleets differ by at
most 2 trips per row.

| Mode in the run | Trips | Faster / same / slower / not completed (2 min) | Mean change |
|---|---|---|---|
| All | 263 | 128 / 49 / 86 / 0 | −3.9 min |
| Other PT lines | 116 | 9 / 35 / 72 / 0 | +11.5 min |
| Car passenger | 71 | 71 / 0 / 0 / 0 | −28.2 min |
| Car | 25 | 25 / 0 / 0 / 0 | −24.9 min |
| Walk | 25 | 15 / 7 / 3 / 0 | −4.5 min |
| Shuttle only | 11 | 8 / 3 / 0 / 0 | −6.4 min |
| Shuttle + train | 8 | 0 / 4 / 4 / 0 | +6.7 min |
| Still on line 342 (a run not removed) | 7 | 0 / 0 / 7 / 0 | +56.2 min |

- **Losers** (slower or not completed): 86 of 263 at −2.4, 78 at −1.7, 81 at −3.2.
- **Kept by the shuttle:** 19 of 263 (7.2%) at −2.4, 37 (14.1%) at −1.7, 10 (3.8%) at −3.2.
- **Gained an option in Le Locle:** 35–39 shuttle trips that were not on line 342.
  - From other PT lines: 21–22 (about the same time).
  - From car passenger: 12–13 (+36 to +41 min).
  - From car: 2–4.

## 6. Entre-deux-Lacs: gained an option and substitutes

At 2 vehicles (`e2_l3`), 2-min threshold:

| Group | Trips | Faster / same / slower | Mean change |
|---|---|---|---|
| Gained an option, all | 67 | 7 / 3 / 57 | +20.7 min |
| from car passenger | 48 | 0 / 0 / 48 | +33.4 min |
| from walk | 17 | 7 / 3 / 7 | −16.7 min |
| from bike, car | 2 | 0 / 0 / 2 | – |
| Rejected, substitute trip | 4 | 1 / 0 / 3 | +40.2 min |

- 2 more shuttle trips were not completed in the reference.
- **With 1 vehicle**, 22 substitute trips: 1 faster, 1 same, 20 slower, mean +71 min.
  - By PT: 11 trips, +108 min.
  - On foot: 11 trips, +35 min.

  The PT router's substitute from the pickup stop is often a long wait for a rural connection. The
  waiting rule does not apply to substitutes.
- **Robustness line**, gained an option at 2 vehicles: 7 / 3 / 57 at 2 min, 8 / 0 / 59 at the noise band
  (±0.13 min), 7 / 6 / 54 at 5 min. The noise band is far below 2 min in every run, so every change
  counted is real, not chance.

## 7. Completed trips and aborts

| Run | EDL residents' trips, change | Noise band (95%) | EDL trips missing / gained (residents cut short) | LL residents' trips, change |
|---|---|---|---|---|
| e1_l2 | −14 | −3 to +6 | 22 / 8 | +1 |
| e2_l3 | −13 | −3 to +6 | 21 / 8 | +1 |
| e3_l4 | −15 | −3 to +11 | 28 / 13 | +1 |
| e4_l6 | −13 | −3 to +6 | 21 / 8 | +1 |
| c-1.7 | −34 | −3 to +9 | 47 / 13 | +1 |
| c-3.2 | −7 | −3 to 0 | 10 / 3 | +1 |

- **No shuttle aborts:** every rejection got a substitute (outcome "aborted": 0); `event_summary.csv`
  has no shuttle-mode abort.
- **End-of-day aborts:** all are at hour 30, agents still travelling when the day ends. By leg mode in the
  combined runs: pt 1,153–1,178, unknown 734, car 607–609, walk 69–71, remote walk 20, car passenger 4.
  In `comb_ref`: pt 1,175, car 607, walk 71. The total barely changes: 2,589–2,614 a day against 2,611.
- **Entre-deux-Lacs residents still lose trips** (−13 to −34 a day, outside the noise band); see
  section 9.

## 8. Costs

CHF a day; shuttle CHF 60 (professional) / 35 (volunteer) per vehicle-hour; bus rates from
`bus_cost_rate.json`. Le Locle: 72 runs removed, 206.0 bus-km, 9.9 timetable hours, 12.9 production
hours, confirmed by each run's own transit schedule.

| Run | EDL vehicles | EDL cost (per ride) | LL vehicles | LL cost (per ride) | Bus saved, central / low km rate / hourly | LL net, central |
|---|---|---|---|---|---|---|
| e1_l2 | 1 | 1,170 / 682 (22.8 / 13.3) | 2 | 750 / 438 (12.8 / 7.4) | 2,493 / 1,442 / 2,420 | −1,743 / −2,055 |
| e2_l3 | 2 | 2,340 / 1,365 (33.6 / 19.6) | 3 | 1,125 / 656 (19.6 / 11.5) | same | −1,368 / −1,837 |
| e3_l4 | 3 | 3,510 / 2,048 (46.7 / 27.2) | 4 | 1,500 / 875 (26.9 / 15.7) | same | −993 / −1,618 |
| e4_l6 | 4 | 4,680 / 2,730 (63.6 / 37.1) | 6 | 2,250 / 1,312 (39.5 / 23.0) | same | −243 / −1,180 |

- **Le Locle saves money with up to 6 vehicles at the central rate.**
  - With 2 vehicles the net is −CHF 1,743 a day with professional drivers, −CHF 29.7 per passenger.
  - At the low km rate (CHF 7) the net is still −CHF 692.
- **Entre-deux-Lacs** costs CHF 33.6 per ride with 2 vehicles (10 December: CHF 29). Demand is lower now
  (69.5 rides against 80).

## 9. What looks wrong or surprising

1. **Pooled share not split by shuttle.**
   - In every run `drt_sharing_metrics_shuttle_edl.csv` and `…_shuttle_lelocle.csv` are byte-identical.
   - Their `nTotal` is the rides of both shuttles together (e1_l2, last iteration: 110 = 52 + 58).
   - The DRT module's sharing tracker seems to count all DRT modes in each mode's file.
   - `measures.py` now detects this and reports the pooled share for all shuttles together only.
   - A per-shuttle pooled share needs a fix in the run's output or another source (occupancy profiles).
2. **Entre-deux-Lacs residents lose trips to end-of-day aborts, more with more shuttle demand.**
   - Residents cut short: 3 persons at −3.2, 9 at −2.4 (e3_l4), 14 at −1.7.
   - Almost none of them used the shuttle in the run (0, 1, 0).
   - Their first missing trip ends within 550 m of a stop. Most of them (22 of 26 in the three runs)
     leave between 07:00 and 10:00 or between 14:00 and 16:00. In the reference it was most often a
     car-passenger trip (14 of 26).
   - They are aborted only at the end of the day (hour 30). The run-wide total of end-of-day aborts
     barely changes (2,589–2,614 against 2,611). So who gets stuck shifts towards these villages; the
     shuttle does not abort them.
   - The event check of 12 December (`docs/combined_runs.md`) found the same in the old runs: 21
     residents cut short, all en route at the end of the day. It pointed to the school peak on CarPostal
     133, overloaded at 78 places. That this grows with the shuttle's demand is new. The trips are not
     visible in the outputs, so the mechanism is not confirmed.
   - The "forced losers" row of `winners_losers.py` counts these agents (7–24 persons); they are not
     rejected travellers.
3. **The shuttle draws mostly car-passenger trips, which become much slower.**
   - In Entre-deux-Lacs, 48 of 67 gained trips come from car passenger, +33 min on average.
   - In Le Locle, 12–13 come from car passenger, +36 to +41 min.
   - Conversely, Le Locle's former bus riders who switch to car passenger get 28 min faster. In the
     reference they rode the bus although car passenger was 28 min faster.
   - The Le Locle review found the same at constant 0: former car and car-passenger trips 31–37 min
     longer, read as a sign that the model values the shuttle too favourably for them. Nelli's reading
     (11 December) also applies: a faster car-passenger trip is not a gain, since the option existed
     before. At −2.4 the pattern is still there, in both areas.
4. **Fleet-independent rejections:** about 2 a day in EDL (16:30, 17:30) and 1 in LL (13:30); section 3.
5. **Substitute trips are slow** (EDL, 1 vehicle: by PT +108 min). This is what the PT router offers
   from the pickup stop at that time. It is a real cost of a rejection, not an error, but worth stating.
6. **Waiting rule:** the same 47 plans (0.02% of 281,600) break the rule from iteration 2 on in every
   run, `comb_ref` included. Mode choice reports a feasible choice each time, but the plan still breaks
   the rule. Compliance on planned routes is 99.98%. The cause is being investigated separately.
7. **Le Locle keeps few of its bus riders.** The ratio of rides to former boardings matches Mokumflex
   (0.20), but only 7% of the former riders use the shuttle. The rest of its rides are new riders, mostly
   from other PT lines and car passenger.

## 10. Open points

- **Constant:** recalibrate to about −2.25, or keep −2.4 (8.4–9.0 per 1,000) and say so. If it changes,
  check the EDL fleet again (2 vehicles at 4.3% now).
- **Le Locle with 1 vehicle** was not run.
- **The fleet-independent rejections:** which requests, and why.
- **Pooled share per shuttle:** needs a fix in the output.
- **EDL end-of-day aborts:** who is stuck where. This needs the run's events or a per-agent abort count
  by area.
- **Car-passenger valuation:** look at it before the main run.
- **`le_locle/le_locle_342_causes.py`** counts substitute trips as shuttle trips (README). Here this
  concerns 1 trip in Le Locle per run.
