# Le Locle with a shuttle constant of its own (−1.3): results (14 December)

Written 14 December 2026 in Nelli's session for item 12 of
[../docs/nelli_aenderungsvorschlaege.md](../docs/nelli_aenderungsvorschlaege.md). Case and reasoning:
[../docs/lelocle_constant_run.md](../docs/lelocle_constant_run.md).

Runs `comb_e2c-2.25_l4c-1.3_w`, `_l5c-1.3_w` and `_l6c-1.3_w` (Piora jobs 104077–104079, submitted by
Hatim on 14 December at 12:02, all exit 0, 2 h 08 min to 2 h 18 min, 60 iterations; collected by Hatim's
session). Le Locle has the constant −1.3 and 4, 5 or 6 vehicles. The Entre-deux-Lacs is unchanged at −2.25
with 2 vehicles. Everything else is as in the main run `comb_c-2.25_e2_l2_w`, which is the comparison.
Reference `comb_ref`.

Analysis: `measures.py`, `winners_losers.py` and `costs.py` with the standard service map. Tables are in
`results/llconst/` (not committed). Shuttle statistics are means over iterations 41–60. Trip comparisons
use iteration 60 against the same trip in the reference; faster or slower means a change of 2 min or more.
Only counts and shares are reported.

## 1. In short

- **−1.3 is an upper bound, not a more realistic value.** It was chosen to reach about 20% of the former
  riders (Mokumflex in the second reading), i.e. set to a target. −2.25 rests on observed demand of real
  services. The run answers: what happens if the shuttle were accepted almost like the bus?
- **18% of the former trips stay on the shuttle** (47–48 of 263), against 7.6% at −2.25.
- **Demand rises 2.5-fold:** 162–167 requests a day instead of 66, or 25 per 1,000 residents. That is twice
  the level of real add-on services (EBuxi 9–12, Kelheim 9.4) and about the level of the city potential
  run (21–24). In the first reading of Mokumflex (shuttle rides against former boardings), the ratio rises
  from 0.24 to 0.60, three times Mokumflex's 0.20.
- **4 vehicles are enough.** They reject 1.2% (2 requests a day), and 5 or 6 vehicles reject none. By the
  4% rule, the fleet is 4.
- **The former riders hardly gain.** With 4 vehicles, 123 trips are faster, 60 the same and 80 slower,
  against 132 / 47 / 84 at −2.25. The shuttle takes trips mainly from other bus lines (101 instead of
  114) and from car and car passenger (78 instead of 96). Of the 47 former trips on the shuttle, 11 are
  slower.
- **Most new users are slower.** 120 trips gained the shuttle as a new option (45 at −2.25), and 90 of them
  are slower. They come from other bus lines (61) and from car passenger (41, about 40 min slower on
  average) and car (12).
- **The saving falls by CHF 750 a day.** 4 vehicles cost CHF 1,500 a day; the net saving in Le Locle drops
  from CHF 1,743 to CHF 993. Both services together then cost CHF 1,347 a day net (main run: CHF 597).
- **The Entre-deux-Lacs is unaffected:** 83–85 requests a day, 2.8–3.1% rejected, the same winners and
  losers as in the main run, within the run-to-run spread.

## 2. Shuttle in Le Locle

| Measure (iterations 41–60) | Main run: −2.25, 2 vehicles | −1.3, 4 vehicles | −1.3, 5 vehicles | −1.3, 6 vehicles |
|---|---|---|---|---|
| Requests a day | 65.5 | 167.3 | 162.1 | 164.4 |
| Requests per 1,000 residents | 10.1 | 25.9 | 25.1 | 25.5 |
| Rejected share | 0.0% | 1.2% | 0.0% | 0.0% |
| Mean / 95th percentile / longest wait (min) | 3.7 / 8.4 / 10.1 | 3.9 / 9.1 / 10.2 | 3.7 / 8.8 / 10.2 | 3.8 / 8.9 / 10.0 |
| Waits above 10 min a day | 1.0 | 1.1 | 1.7 | 0.2 |
| Pooled share of rides | 56% | 77% | 74% | 72% |
| Rides per vehicle-hour | 5.2 | 6.6 | 5.2 | 4.4 |
| Empty share of vehicle-km | 45% | 30% | 29% | 36% |
| Shuttle only / shuttle + train trips (it. 60) | 20 / 45 | 61 / 106 | 61 / 103 | 61 / 105 |
| Share of the 263 former trips kept | 7.6% | 17.9% | 18.3% | 18.3% |
| Shuttle rides / former boardings (Mokumflex 0.20) | 0.24 | 0.60 | 0.59 | 0.60 |

The rejections with 4 vehicles become 2 walks a day (both faster than before). Waits above the promise
are single requests just above 10 min, as in the main run.

## 3. Trips

**Lost their bus** (the 263 trips of the 72 removed runs):

| Mode in the run | Main run: −2.25, 2 veh. | −1.3, 4 veh. | −1.3, 5 veh. | −1.3, 6 veh. |
|---|---|---|---|---|
| Other bus lines | 114 (9 / 35 / 70) | 101 (7 / 33 / 61) | 100 (7 / 33 / 60) | 101 (7 / 33 / 61) |
| Car passenger | 71 (all faster) | 59 (all faster) | 60 (all faster) | 59 (all faster) |
| Car | 25 (all faster) | 19 (all faster) | 19 (all faster) | 19 (all faster) |
| Walk | 26 (16 / 7 / 3) | 29 (20 / 7 / 2) | 30 (21 / 7 / 2) | 29 (20 / 7 / 2) |
| Shuttle only | 11 (10 / 1 / 0) | 27 (12 / 9 / 6) | 28 (17 / 7 / 4) | 28 (17 / 7 / 4) |
| Shuttle + train | 9 (1 / 4 / 4) | 20 (4 / 11 / 5) | 20 (4 / 12 / 4) | 20 (4 / 12 / 4) |
| Line 342 after 15:00 | 7 (all slower) | 6 (all slower) | 6 (all slower) | 7 (all slower) |
| Rejected, walk instead | – | 2 (both faster) | – | – |
| **All** | **263: 132 / 47 / 84** | **263: 123 / 60 / 80** | **263: 128 / 59 / 76** | **263: 126 / 59 / 78** |
| Mean / median change (min) | −4.1 / −2.0 | −3.4 / −0.5 | −3.5 / −0.9 | −3.3 / −0.6 |

In brackets: faster / same / slower. None of the trips is lost.

**Gained an option** (trips near the shuttle that did not use line 342):

| | Main run | −1.3, 4 veh. | −1.3, 5 veh. | −1.3, 6 veh. |
|---|---|---|---|---|
| All | 45 (7 / 1 / 37) | 120 (18 / 12 / 90) | 116 (18 / 14 / 84) | 118 (18 / 15 / 85) |
| From other bus lines | 24 | 61 | 60 | 61 |
| From car passenger | 19 (+43 min) | 41 (+41 min) | 39 (+41 min) | 41 (+40 min) |
| From car | 2 | 12 (+23 min) | 13 (+22 min) | 12 (+23 min) |
| From walk | – | 6 | 4 | 4 |

## 4. Costs

CHF a day, professional drivers; rates as in the main run ([../docs/bus_cost_rate.md](../docs/bus_cost_rate.md)).

| Le Locle | Shuttle cost | Per ride | Net, central bus rate (CHF 12.1/km) | Net, low rate (CHF 7/km) | Net, volunteers, central |
|---|---|---|---|---|---|
| −2.25, 2 vehicles (main run) | 750 | 11.5 | −1,743 | −692 | −2,055 |
| −1.3, 4 vehicles | 1,500 | 9.1 | −993 | +58 | −1,618 |
| −1.3, 5 vehicles | 1,875 | 11.6 | −618 | +433 | −1,399 |
| −1.3, 6 vehicles | 2,250 | 13.7 | −243 | +808 | −1,180 |

Negative = saving. **Both services together** (Entre-deux-Lacs CHF 2,340, or CHF 1,365 with volunteers):
with Le Locle at −1.3 and 4 vehicles, CHF 1,347 net cost with professional drivers (main run CHF 597), a
saving of CHF 253 with volunteers (main run: a saving of CHF 690), and CHF 2,398 at the low bus rate.
Le Locle's saving covers 42% of the Entre-deux-Lacs shuttle (main run 74%).

## 5. What it means

- **The higher constant shows what a better-liked replacement would do, not that the riders would be
  better off.** The share of former riders kept rises from 8% to 18%, but the faster / same / slower
  balance of the 263 trips hardly changes. Most former riders still cannot use the shuttle well: 150 of
  the 263 trips also use another line, and the model has no shuttle + bus.
- **The constant applies to everyone in Le Locle.** It brings in more new users (120 trips) than former
  riders (47), and most of them are slower than before. That is the effect Nelli's idea wanted to avoid;
  a constant for the former riders only would need person-specific constants in the mode choice, i.e. a code change.
- **The two readings of Mokumflex now point in opposite directions:** 18% of the former riders (close to
  20%), but 0.60 rides per former boarding (three times 0.20). Which reading is right cannot be settled
  from the paper. This is the open question for the course team.
- **What holds with both constants is the robust result:** the former riders gain nothing (80–84 of the
  263 trips slower, about 11 min more on other bus lines), the faster trips are car trips, and new shuttle
  users are mostly slower. What depends on the constant: 8–18% of the former riders on the shuttle, 2 or 4
  vehicles, a saving of CHF 1,000–1,750 a day.
- **For the presentation and the report** (Nelli, 14 December: the aim is a realistic picture, not a value
  tuned to 20%): −2.25 stays the main case; −1.3 is the upper bound, reported as ranges.

## 6. Limits

- One run per fleet size. The run-to-run spread is small (requests ±1 a day between iterations; EDL
  equal to the main run within its spread), but there is no second seed.
- The fleet steps (4, 5, 6) change little beyond 4 vehicles. The differences between them (e.g. 27 or 28
  shuttle-only trips) are within the run-to-run spread.
- The same model limits as the main run apply: 47 plans break the waiting rule and none is fixed (as in
  all combined runs); Entre-deux-Lacs residents complete 12–18 fewer trips a day than in the reference.
