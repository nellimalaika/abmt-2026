# Second combined batch: results at the shared constant −2.25 (12–13 December)

> **Superseded for fleets, rejections and costs by [results_rerun_window.md](results_rerun_window.md)**
> (same runs with the time-window fix of section 3, 13 December): Entre-deux-Lacs now meets the 4% rule
> with 2 vehicles (3.2%), Le Locle rejects nothing with 2. Demand and the trip findings stay as below.

Three combined runs at the recalibrated shared constant −2.25, against the same reference `comb_ref` as the
first batch ([results_first_batch.md](results_first_batch.md)). Jar `switzerland-438f7c3.jar`: the first
batch's code plus the pooled share per shuttle. Jobs 103882–103884 (submitted by Hatim on 12 December),
all exit 0, 2 h 09 min to 2 h 18 min.

| Run | Entre-deux-Lacs (EDL) vehicles | Le Locle (LL) vehicles |
|---|---|---|
| `comb_c-2.25_e2_l1` | 2 | 1 |
| `comb_c-2.25_e3_l2` | 3 | 2 |
| `comb_c-2.25_e4_l3` | 4 | 3 |

Same scripts and conventions as the first batch: `measures.py`, `winners_losers.py` and `costs.py` (default
preset, both services) against `comb_ref`. Shuttle statistics are means over iterations 41–60; trip
measures are from iteration 60. Generated tables: `results/second_batch/` (not committed). Counts and
shares only.

## 1. Findings

1. **The constant hits the target.** EDL gets 83.0–84.7 requests a day, **9.6–9.8 per 1,000 residents**
   (target 10; at −2.4: 8.4–9.0). LL gets 66.5–69.2 requests a day (10.3–10.7 per 1,000). LL's shuttle
   rides are **0.24–0.25 times the former line-342 boardings** with 2 or 3 vehicles (Mokumflex 0.20; at
   −2.4: 0.20–0.21).
2. **Le Locle: 2 vehicles.** They reject 1.4% (the one request a day in the 13:30 bin that no fleet
   serves). 1 vehicle rejects 16.5% and breaks the 10-min promise once a day.
3. **Entre-deux-Lacs: no fleet meets the 4% rule, but not for lack of vehicles.** 3 and 4 vehicles
   reject the same 4.5 requests a day (5.4%); 2 vehicles reject 5.6 (6.6%). The rejections that no fleet
   removes are requests whose time window had closed before they were made: DRT counts the window from
   the planned departure, and these travellers arrive 1–3 h late, mostly after waiting for a full line
   96-736 bus. Fixed in code, rerun pending (section 3).
4. **Pooled share per shuttle** (new; the first batch could only give both together): EDL 25%, 23% and
   18% of rides with 2, 3 and 4 vehicles; LL 60%, 60% and 57%.
5. **No shuttle aborts.** Every rejection became a substitute trip; the end-of-day aborts equal
   `comb_ref`'s (PT 1,174–1,176 against 1,175).
6. **Costs with 3 + 2 vehicles:** EDL CHF 3,510 a day with professional drivers (CHF 44 per ride), CHF 2,048
   with volunteers; with 2 vehicles CHF 2,340 (CHF 30 per ride). LL's 2 vehicles cost CHF 750 and save
   CHF 2,493 of bus cost at the central rate: **net saving CHF 1,743 a day** (CHF 692 at the low rate).
7. **What still looks wrong** (section 7): the shuttle's new riders come mostly from car passenger and get
   about 35–40 min slower; EDL residents still lose 12–18 completed trips a day to end-of-day aborts; the
   same 47 plans break the waiting rule as before.

## 2. Shuttle statistics

Means over iterations 41–60.

| Measure | e2_l1 EDL | e3_l2 EDL | e4_l3 EDL | e2_l1 LL | e3_l2 LL | e4_l3 LL |
|---|---|---|---|---|---|---|
| Vehicles | 2 | 3 | 4 | 1 | 2 | 3 |
| Requests a day | 84.7 | 83.8 | 83.0 | 66.5 | 69.2 | 67.3 |
| Rides a day | 79.0 | 79.2 | 78.5 | 55.5 | 68.2 | 66.3 |
| Rejected share | 6.6% | 5.4% | 5.4% | 16.5% | 1.4% | 1.5% |
| Rejections a day | 5.6 | 4.5 | 4.5 | 11.0 | 1.0 | 1.0 |
| … substitute by PT / on foot | 3.6 / 2.0 | 2.5 / 2.0 | 2.5 / 2.0 | 11.0 / 0 | 1.0 / 0 | 1.0 / 0 |
| Requests per 1,000 residents | 9.8 | 9.7 | 9.6 | 10.3 | 10.7 | 10.4 |
| Mean / 95th percentile / longest wait (min) | 4.6 / 10.6 / 14.1 | 3.8 / 9.7 / 12.0 | 3.3 / 9.5 / 11.4 | 4.6 / 9.4 / 10.2 | 3.5 / 8.8 / 9.5 | 2.9 / 6.0 / 9.0 |
| Waits above the promise (15 / 10 min) a day | 0 | 0 | 0 | 1.0 | 0.1 | 0 |
| Pooled share of rides | 25% | 23% | 18% | 60% | 60% | 57% |
| Empty share of vehicle-km | 56% | 57% | 58% | 39% | 44% | 47% |
| Rides per vehicle-hour | 2.0 | 1.4 | 1.0 | 8.9 | 5.5 | 3.5 |
| Shuttle only / shuttle + train trips (it. 60) | 48 / 29 | 46 / 33 | 46 / 30 | 18 / 37 | 21 / 46 | 21 / 44 |

## 3. Entre-deux-Lacs: rejections no fleet removes

Event analysis of iteration 60 on Piora (13 December, `~/abmt/event_check/rejections/`, counts and times
only).

**The rejections that no fleet removes are requests whose time window had already closed when they
were made.** All rejections are DRT's `no_insertion_found`, 1 s after the request. For accepted EDL
requests, the latest pick-up is 857–900 s after the request (the 15-min promise). The four EDL
rejections that 2, 3 and 4 vehicles share (16:43, 17:36, 17:50 and 17:57; the first two also at −2.4)
have a latest pick-up **45 min to 2 h 45 min before the request** (−2,704 to −9,906 s); LL's one
persistent rejection (13:59, every fleet, also at −2.4) has −1,216 s. No vehicle can meet a window
that has passed.

- **Why:** DRT 2025w33 computes the window when the leg is routed, for the planned departure, and
  copies these absolute times into the request (`DrtRequestCreator`). A traveller who reaches the
  shuttle later than planned therefore finds a window that has already closed; one who comes early
  gets a longer one (LL: up to 688 s instead of 600). Decision 5 promises the times after booking.
- **Why they are late:** in 3 of the 4 EDL cases the traveller had waited for a line 96-736 bus that
  passed full (section 7.2): 230 min and 233 min at Marin-Epagnier gare, 59 min at Marin, Village. The
  fourth waited 57 min for a train at St-Blaise CFF. The LL traveller waited 29 min for a bus at
  Corcelles NE, Pharmacie, on the way to the shuttle.
- **The other rejections are ordinary capacity rejections**, with a normal window: EDL 08:22 (2 and 4
  vehicles) and 18:21/18:24 (2 vehicles); LL 10 a day with 1 vehicle.
- **So the fleet rule is missed only because of this.** In iteration 60, all 4 EDL rejections with 3
  vehicles and 4 of 5 with 4 vehicles are closed windows; without them EDL would reject 0–1 a day.
- **Fix (13 December, fork commit `fdffb57`):** the shuttle's passenger engine now moves the
  whole window to the actual request time (`ShuttlePassengerEngine.windowFromRequest`; the plan's own
  route stays as it is). Unit test `TestShuttleRequestWindow` (4 tests, 77 in all pass); the local
  smoke test checks that every request gets exactly the promised window (EDL 900 s, LL 600 s: passed,
  `~/smoke/combined_window_1213`). The three combined runs need a rerun; the reference has no shuttle.

## 4. Le Locle: lost their bus

The 263 reference trips (242 persons) on the 72 removed runs of line 342, by mode in the run. 2 vehicles
(`e3_l2`); the other fleets differ by at most 3 trips per row.

| Mode in the run | Trips | Faster / same / slower / not completed (2 min) | Mean change |
|---|---|---|---|
| All | 263 | 132 / 47 / 84 / 0 | −4.2 min |
| Other PT lines | 114 | 9 / 35 / 70 / 0 | +11.4 min |
| Car passenger | 71 | 71 / 0 / 0 / 0 | −28.1 min |
| Car | 25 | 25 / 0 / 0 / 0 | −24.8 min |
| Walk | 25 | 15 / 7 / 3 / 0 | −4.4 min |
| Shuttle only | 12 | 11 / 1 / 0 / 0 | −8.1 min |
| Shuttle + train | 9 | 1 / 4 / 4 / 0 | +3.5 min |
| Still on line 342 (a run not removed) | 7 | 0 / 0 / 7 / 0 | +56.1 min |

- **Kept by the shuttle:** 21 of 263 (8.0%) with 2 or 3 vehicles; 17 (6.5%) with 1 vehicle, where 4 former
  riders are rejected and continue by PT. At −2.4: 7.2%.
- **Gained an option in Le Locle** (shuttle trips not on line 342): 44–46 with 2 or 3 vehicles. From other
  PT lines 23–26 (about the same time, +1 to +2 min), from car passenger 18–19 (+40 min on average).
- As in the first batch, "faster" for car passenger, car and walk means a shorter trip by a mode that the
  traveller already had in the reference and did not choose. Nelli's objection (review, section 6.9)
  applies: these are not gains in the model's own terms.

## 5. Entre-deux-Lacs: gained an option and substitutes

3 vehicles (`e3_l2`); the other fleets differ by at most 3 trips per row.

| Group | Trips | Faster / same / slower | Mean change | Mean time reference → run |
|---|---|---|---|---|
| Gained an option, all | 75 | 10 / 4 / 61 | +19.3 min | 24.1 → 43.4 min |
| … from car passenger | 48 | 0 / 0 / 48 | +35.0 min | 12.1 → 47.1 min |
| … from walk | 21 | 9 / 4 / 8 | −13.8 min | 48.4 → 34.6 min |
| Rejected, substitute trip | 4 | 1 / 0 / 3 | +99.4 min | 37.7 → 137.2 min |

- Substitute trips are rare with 3 or 4 vehicles (4–5 a day) but slow: about +100 min on average, most of
  them former car-passenger trips.
- **Forced losers:** 20–21 EDL residents are cut short near the shuttle at the end of the day (42–46 trips),
  while 13–14 who were cut short in the reference finish their day in the run. Net change in completed
  trips by EDL residents: −18, −13 and −12 a day (noise band −3 to +1 for e2_l1, −3 to +6 for the others).
  None of them is a shuttle abort
  (section 7).

## 6. Costs

CHF a day; rides are means over iterations 41–60. Shuttle CHF 60 (professional drivers) or CHF 35
(volunteers) per vehicle-hour; bus CHF 12.1 per bus-km (central) or CHF 7.0 (low),
[../docs/bus_cost_rate.md](../docs/bus_cost_rate.md).

| Service, vehicles | Shuttle cost (prof. / volunteers) | Per ride (prof.) | Bus cost saved (central / low) | Net (prof., central / low) |
|---|---|---|---|---|
| EDL, 2 | 2,340 / 1,365 | 29.6 | – | 2,340 |
| EDL, 3 | 3,510 / 2,048 | 44.3 | – | 3,510 |
| EDL, 4 | 4,680 / 2,730 | 59.7 | – | 4,680 |
| LL, 1 | 375 / 219 | 6.8 | 2,493 / 1,442 | −2,118 / −1,067 |
| LL, 2 | 750 / 438 | 11.0 | 2,493 / 1,442 | −1,743 / −692 |
| LL, 3 | 1,125 / 656 | 17.0 | 2,493 / 1,442 | −1,368 / −317 |

## 7. What looks wrong or surprising

1. **EDL's fleet-independent rejections are a code issue, not a fleet issue** (section 3). Fixed in the
   fork (commit `fdffb57`); the three combined runs need a rerun (the reference has no shuttle and stays).
2. **Line 96-736 (CarPostal 133) is overloaded all day, in the reference as much as in the runs.** In
   `comb_ref`, direction `.R` leaves Marin-Epagnier gare full (78 on board) on 11 of its runs, from 07:11
   to 18:31, with 87–140 boardings per run. At Cornaux gare 317 travellers start waiting between 14:00 and
   18:59; the 15:45, 16:46, 17:46 and 18:45 buses all pass full, and 298 are still waiting at 30:00. The
   line's Entre-deux-Lacs stops account for about 770 of the 1,175 PT aborts at 30:00 (Cornaux gare
   298, Marin-Epagnier gare 215, Cressier gare 129, Marin Centre 94, Cressier Sansfoin 81, Le Landeron
   ZI 44). Within 1 km of the shuttle's stops the runs add +4 aborts, within 3 km +11.
   - Cause: the router does not see vehicle capacity, and the mode choice never learns that a bus was
     full, so the same travellers choose the same full bus every iteration. Cloning ×10 makes it lumpy:
     each sampled traveller is 10 agents on the same run.
   - Consequence for the comparison: small, because it is the same in the reference and all runs.
     Consequence for the shuttle: 3 of the 4 travellers who reach it after their window closed had
     waited 59–233 min for this line earlier (section 3).
   - This is more than the "school peak" reported on 12 December: it lasts the whole day.
3. **New shuttle riders come mostly from car passenger and get slower.** EDL: 48 of 75 trips with a new
   option were car-passenger trips, now 35 min slower on average (12.1 → 47.1 min); LL: 18–19 trips,
   about 40 min slower. In the model this is a utility gain, not a time gain: the Swiss mode choice
   gives car passenger a strongly negative constant (a driver is rarely available). It should be
   reported as such and not as faster travel.
4. **EDL residents complete 12–18 fewer trips a day** (outside the noise band). 20–21 residents are cut
   short at 30:00 near the shuttle, 13–14 others finish their day instead; none is a shuttle abort. Not
   yet explained: whether their new plans run into line 96-736 (item 2) or end later for another reason.
5. **The same 47 plans break the waiting rule** in the reference and every run, and the fixer repairs
   none of them (wait_rule_check.csv: 47 breaking, 0 fixed). Unchanged from the first batch; not yet
   looked at.

## 8. Open points

1. **Window fix (section 3):** committed and pushed (`fdffb57`); build the jar on Piora, rerun the three
   combined runs at −2.25 (about 2 h 15 min each, in parallel). Needs Hatim's OK, and the Piora jobs his
   own confirmations. `comb_ref` stays as it is.
2. **EDL fleet:** with the fix, 3 vehicles are expected to meet the 4% rule (in iteration 60 all 4 of
   its rejections were windows already passed). Decide after the rerun; main run candidate
   `comb_c-2.25_e3_l2` (3 + 2 vehicles).
3. **Line 96-736:** report as a model limit with the numbers of section 7.2 (recommended: it is the same
   in the reference and the runs), or run a sensitivity with more capacity on the line (needs a new
   reference as well).
4. **Car-passenger switchers** (7.3) and **Nelli's objection** (modes the traveller already had are no
   gains, review section 6.9): not yet in `winners_losers.py`.
5. **EDL trip loss** (7.4) and **the 47 plans** (7.5): not yet explained.
6. **From Nelli:** agreement to the constant, the promise and the fares; which `le_locle/` version is
   final; her screening push.
