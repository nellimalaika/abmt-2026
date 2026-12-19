# Rerun with the time-window fix: results (13 December)

The second batch's three runs again, with the fix of
[results_second_batch.md](results_second_batch.md), section 3: the request's time window now counts from the
request, not from the planned departure (fork commit `fdffb57`). Configs byte-identical to the second
batch's; only the jar differs (`switzerland-fdffb57.jar`). Jobs 103990–103992, submitted by Hatim on
13 December, all exit 0, 2 h 07 min to 2 h 17 min. Same reference `comb_ref`, same scripts and conventions;
generated tables in `results/rerun_window/` (not committed). Counts and shares only.

| Run | Entre-deux-Lacs (EDL) vehicles | Le Locle (LL) vehicles |
|---|---|---|
| `comb_c-2.25_e2_l1_w` | 2 | 1 |
| `comb_c-2.25_e3_l2_w` | 3 | 2 |
| `comb_c-2.25_e4_l3_w` | 4 | 3 |

## 1. Findings

0. **Main run with exactly 2 + 2 vehicles (`comb_c-2.25_e2_l2_w`, section 6) confirms the reading below:**
   Entre-deux-Lacs 3.2% rejected, Le Locle 0%, both together CHF 597 a day net. It is the main case for the
   presentation and the report.
1. **The fix works.** Every accepted request in iteration 60 has exactly the promised window: latest
   pick-up 900 s (EDL) or 600 s (LL) after the request, no closed windows left (event check on Piora).
2. **Fleets by the 4% rule (decision 8): Entre-deux-Lacs 2 vehicles, Le Locle 2 vehicles.** EDL rejects
   3.2% with 2 vehicles (was 6.6%), 1.2% with 3, 0.6% with 4. LL rejects 0% with 2 or 3 vehicles and 17.3%
   with 1.
3. **Demand is unchanged:** EDL 83–84 requests a day (9.6–9.7 per 1,000 residents), LL 67–70
   (10.3–10.8). The fix only changes which requests are served.
4. **Costs with 2 + 2 vehicles** (professional drivers, central bus rate): EDL CHF 2,340 a day (CHF 29 per
   ride); LL CHF 750 against CHF 2,493 of bus saved. **Le Locle's saving covers 74% of Entre-deux-Lacs; both
   together cost CHF 597 a day net.** With volunteer drivers both together save CHF 690 a day; at the low
   bus rate they cost CHF 1,648 (professional) or CHF 360 (volunteers) net.
5. **Unchanged from the second batch:** EDL residents complete 12 fewer trips a day (outside the noise
   band −3 to +6), 20–21 cut short at 30:00 near the shuttle; the same 47 plans break the waiting rule and
   none is fixed; new riders from car passenger are about 40 min slower.

## 2. Shuttle statistics

Means over iterations 41–60; second batch (before the fix) in brackets.

| Measure | e2_l1 EDL | e3_l2 EDL | e4_l3 EDL | e2_l1 LL | e3_l2 LL | e4_l3 LL |
|---|---|---|---|---|---|---|
| Vehicles | 2 | 3 | 4 | 1 | 2 | 3 |
| Requests a day | 83.9 (84.7) | 83.9 (83.8) | 82.9 (83.0) | 69.5 (66.5) | 67.3 (69.2) | 66.6 (67.3) |
| Rides a day | 81.2 (79.0) | 82.9 (79.2) | 82.4 (78.5) | 57.5 (55.5) | 67.3 (68.2) | 66.6 (66.3) |
| Rejected share | **3.2%** (6.6%) | **1.2%** (5.4%) | **0.6%** (5.4%) | 17.3% (16.5%) | **0.0%** (1.4%) | **0.0%** (1.5%) |
| Requests per 1,000 residents | 9.7 | 9.7 | 9.6 | 10.8 | 10.4 | 10.3 |
| Mean / 95th percentile / longest wait (min) | 4.4 / 10.4 / 12.7 | 3.7 / 9.9 / 11.5 | 3.5 / 10.0 / 11.0 | 4.7 / 9.5 / 10.1 | 3.3 / 7.8 / 9.0 | 3.1 / 6.0 / 9.0 |
| Waits above the promise (15 / 10 min) a day | 0 | 0 | 0 | 0.6 | 0.2 | 0 |
| Pooled share of rides | 25% | 24% | 21% | 63% | 56% | 59% |
| Rides per vehicle-hour | 2.1 | 1.4 | 1.1 | 9.2 | 5.4 | 3.6 |
| Shuttle only / shuttle + train trips (it. 60) | 47 / 32 | 47 / 34 | 46 / 34 | 18 / 41 | 22 / 44 | 22 / 44 |

- **What is left of EDL's rejections:** with 3 and 4 vehicles one request a day (08:22), with a normal
  window; with 2 vehicles also two at about 18:20. All become substitute trips by PT; no shuttle abort.
- LL's waits above 10 min with 2 vehicles: 0.2 a day on average over iterations 41–60, i.e. single
  requests in a few iterations.

## 3. Trips

Iteration 60 against `comb_ref`; faster or slower means 2 min or more.

- **Le Locle, lost their bus (2 vehicles):** 263 trips, 131 faster, 48 same, 84 slower, none lost; mean
  −4.0 min. Kept by the shuttle: 22 trips (8.4%). By mode: other PT lines 114 (+11.6 min), car passenger 71
  (−27.8), car 25, walk 24, shuttle only 13 (−7.7), shuttle + train 9 (+3.5), still on line 342 7.
- **Entre-deux-Lacs, gained an option (2 vehicles):** 75 trips, 11 faster, 4 same, 60 slower. From car
  passenger 49 (+40.5 min, 11.8 → 52.4 min), from walk 22 (−13.5 min).
- **Rejected, substitute trip:** EDL 3 trips a day with 2 vehicles (+55 min), 1 with 3 or 4; LL none with 2
  or 3 vehicles.

## 4. Costs

CHF a day, iterations 41–60; rates as in the second batch ([../docs/bus_cost_rate.md](../docs/bus_cost_rate.md)).

| Service, vehicles | Shuttle cost (prof. / volunteers) | Per ride (prof.) | Bus cost saved (central / low) | Net (prof., central / low) |
|---|---|---|---|---|
| EDL, 2 | 2,340 / 1,365 | 28.8 | – | 2,340 |
| EDL, 3 | 3,510 / 2,048 | 42.3 | – | 3,510 |
| EDL, 4 | 4,680 / 2,730 | 56.8 | – | 4,680 |
| LL, 1 | 375 / 219 | 6.5 | 2,493 / 1,442 | −2,118 / −1,067 |
| LL, 2 | 750 / 438 | 11.1 | 2,493 / 1,442 | −1,743 / −692 |
| LL, 3 | 1,125 / 656 | 16.9 | 2,493 / 1,442 | −1,368 / −317 |

**Both services, 2 + 2 vehicles:** net CHF 597 a day (professional drivers, central bus rate); −690
(volunteers, central); 1,648 (professional, low); 360 (volunteers, low).

## 5. Open points

1. ~~Main run with 2 + 2~~ **done**, section 6.
2. EDL's 2 vehicles reject 3.2%, close to the 4% line; with 3 vehicles 1.2% at CHF 1,170 a day more.
3. Still open from the second batch: line 96-736 overload (report as a model limit), EDL trip loss, the 47
   plans, car-passenger switchers and Nelli's objection in `winners_losers.py`, Nelli's agreement.

## 6. Main run: 2 + 2 vehicles (`comb_c-2.25_e2_l2_w`)

Job 104016 (submitted by Hatim, 13 December 16:18, piora7), exit 0, 2 h 09 min, jar `fdffb57`; config equal
to `e2_l1_w`'s except Le Locle's fleet and to `e3_l2_w`'s except Entre-deux-Lacs' fleet. Every accepted
request in iteration 60 has exactly the promised window (900 s / 600 s). Generated tables:
`results/main_e2_l2_w/` (not committed).

| Measure (iterations 41–60) | Entre-deux-Lacs, 2 vehicles | Le Locle, 2 vehicles |
|---|---|---|
| Requests a day | 83.9 | 65.5 |
| Rides a day | 81.2 | 65.5 |
| Rejected share | 3.2% | 0.0% |
| Requests per 1,000 residents | 9.7 | 10.1 |
| Mean / 95th percentile / longest wait (min) | 4.5 / 10.4 / 12.7 | 3.7 / 8.4 / 10.1 |
| Waits above the promise a day | 0 | 1.0 (just above 10 min) |
| Pooled share of rides | 25% | 56% |
| Rides per vehicle-hour | 2.1 | 5.2 |
| Empty share of vehicle-km | 55% | 45% |
| Cost a day, professional / volunteers (CHF) | 2,340 / 1,365 | 750 / 438 |
| Cost per ride, professional (CHF) | 28.8 | 11.5 |
| Bus cost saved (CHF a day, central rate) | – | 2,493 |

- **Same as the two runs it replaces:** Entre-deux-Lacs equals `e2_l1_w` to one decimal (the same three
  rejections at 08:22, 18:22 and 18:24; the files are not byte-identical), Le Locle equals `e3_l2_w` within
  the run-to-run spread (65.5 against 67.3 requests, 0% rejected in both). The two areas do not affect each
  other measurably, which the fleet series assumed.
- **Le Locle, lost their bus:** 263 trips, 132 faster, 47 same, 84 slower, none lost; mean −4.1 min. Kept by
  the shuttle 20 trips (7.6%); Mokumflex ratio 0.24.
- **Entre-deux-Lacs, gained an option:** 76 trips, 11 faster, 4 same, 61 slower; from car passenger 49
  (+40.6 min), from walk 23 (−12.7 min). Rejected, substitute trip by PT: 3 a day (+55 min).
- **Entre-deux-Lacs residents complete 18 fewer trips a day** (noise band −3 to 0; `e2_l1_w`: −12); 20
  agents cut short near the shuttle (42 trips), no shuttle abort. Same open point as before.
- **Both services together:** CHF 597 a day net with professional drivers, a saving of CHF 690 with
  volunteers (central bus rate); at the low rate CHF 1,648 and CHF 360 net cost.
- Waiting rule: 47 plans breaking, 0 fixed, as in all combined runs.
