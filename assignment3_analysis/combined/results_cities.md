# Results: shuttle in Neuchâtel and in La Chaux-de-Fonds (potential run)

Written 14 December 2026 in Nelli's session. Case and inputs: `../docs/city_potential_run.md`. One run,
one random seed; no line is removed in the two cities, so this is a test of demand, not a replacement case.

## In short

- **The cities use the shuttle about ten times as much as the three earlier cases.** Neuchâtel has 698
  requests a day, La Chaux-de-Fonds 623, against 66 in Le Locle and 79 in the Entre-deux-Lacs. Per 1,000
  residents near a stop that is 24 and 21 requests against 10 and 9.
- **The carry-over was right in order of magnitude and too low.** It predicted 319 and 347 shuttle-only
  trips; 475 and 476 trips chose the shuttle alone, and 224 and 148 more chose shuttle + train.
- **12 vehicles per city are too few.** 10.1% of the requests are rejected in Neuchâtel and 7.4% in La
  Chaux-de-Fonds; the fleet rule allows about 4%.
- **Almost nine in ten users come from public transport or a car passenger seat, and most are slower
  than before.** 9% come from driving a car.
- **The shuttle costs CHF 4,500 a day per city and saves nothing**, because no bus is removed: CHF 7.2 and
  7.8 per ride.

## Conditions

Run `comb_c-2.25_e2_l2_ntl12_cdf12` (Piora job 104057, 60 iterations, 5 h 14 min), the main run
`comb_c-2.25_e2_l2_w` plus the two city shuttles. Both city shuttles: every bus stop of the town (197 and
234 stop facilities), 12 vehicles of 8 seats, service 09:00–15:15, 10 min maximum wait, 500 m walk,
shuttle + train at the station, constant −2.25, zone fares. Shuttle statistics are means over iterations
41–60; trip comparisons use iteration 60 against the same trip of the same person in the reference
`comb_ref`. Faster and slower mean a change of 2 min or more door to door (our convention).

Files: `results/cities/measures/`, `results/cities/winners_losers/`, `results/cities/costs/`,
`../results/shuttle_potential_cities/`, `../results/city_boardings/`.

## Shuttle statistics

| | Neuchâtel | La Chaux-de-Fonds | Le Locle | Entre-deux-Lacs |
|---|---|---|---|---|
| Vehicles | 12 | 12 | 2 | 2 |
| Residents within walking distance of a stop | 28,570 | 29,430 | 6,460 | 8,650 |
| Requests a day | 697.5 | 623.0 | 66.4 | 78.6 |
| Rides a day | 627.1 | 576.6 | 66.4 | 76.0 |
| Rejected | 10.1% | 7.4% | 0.0% | 3.3% |
| Requests per 1,000 residents | 24.4 | 21.2 | 10.3 | 9.1 |
| Mean wait (min) | 5.5 | 5.7 | 3.8 | 4.6 |
| 95th percentile wait (min) | 9.7 | 9.9 | 9.1 | 11.1 |
| Waits above the promised maximum, a day | 14.2 | 21.7 | 0.0 | 0.0 |
| Mean ride (min / km) | 7.5 / 3.2 | 7.1 / 2.8 | 3.5 / 1.4 | 4.8 / 3.1 |
| Pooled share of rides | 88% | 87% | 60% | 24% |
| Rides per vehicle-hour | 8.4 | 7.7 | 5.3 | 1.9 |
| Vehicle-km a day | 1,546 | 1,252 | 117 | 456 |
| Empty share of vehicle-km | 24% | 24% | 40% | 57% |

All four columns are from the same run. Le Locle and the Entre-deux-Lacs stay as in the main run (66 and
84 requests there).

Every rejected request got a substitute trip by public transport (70 and 46 a day); none aborted.

By type of trip (iteration 60): Neuchâtel 410 shuttle-only trips, 224 shuttle + train, 65 rejected with a
substitute; La Chaux-de-Fonds 442, 148 and 34.

## Where and when

- **By hour:** about 100 boardings an hour in each city from 09:00 to 15:00, highest at 12:00 in
  Neuchâtel (120) and at 13:00 in La Chaux-de-Fonds (114). There is no peak a small fleet could not follow.
- **By stop:** use is spread over the whole town. 76 of the 81 stop names in Neuchâtel and 97 of the 105
  in La Chaux-de-Fonds have at least one boarding or alighting. The station is by far the busiest stop:
  "gare sud" has 234 of 1,268 boardings and alightings (18%), "La Chaux-de-Fonds, gare" 160 of 1,180
  (14%). The ten busiest stops carry 43% and 38%.
- Neuchâtel after the station: Rocher 53, Les Carrels 39, Hôpital Pourtalès 37, Place Pury 36. La
  Chaux-de-Fonds: Eplatures Nord 40, Chapelle 37, Entilles 35, Versoix 33. Tables:
  `../results/city_boardings/ntl_by_stop.csv`, `cdf_by_stop.csv`.

## Who uses it

Trips carried by the shuttle in iteration 60, by the mode of the same trip in the reference:

| Mode before | Neuchâtel | faster / same / slower | mean change | La Chaux-de-Fonds | faster / same / slower | mean change |
|---|---|---|---|---|---|---|
| Public transport | 333 (53%) | 69 / 73 / 191 | +4.3 min | 216 (37%) | 93 / 67 / 56 | −1.4 min |
| Car passenger | 236 (37%) | 1 / 2 / 233 | +12.0 min | 290 (49%) | 0 / 0 / 290 | +20.0 min |
| Car | 48 (8%) | 0 / 0 / 48 | +14.1 min | 64 (11%) | 0 / 0 / 64 | +16.9 min |
| Walk | 14 (2%) | 8 / 1 / 5 | −7.8 min | 20 (3%) | 10 / 4 / 6 | −4.0 min |
| Bike | 3 | 0 / 0 / 3 | +5.4 min | 0 | | |
| **All** | **634** | **78 / 76 / 480** | **+7.6 min** | **590** | **103 / 71 / 416** | **+11.0 min** |

- 76% of the shuttle trips in Neuchâtel and 71% in La Chaux-de-Fonds are slower than the same trip before.
- Former car passengers are slower in all but 3 of 526 trips. Their trips were 7–9 min long by car and
  take 19–29 min with the shuttle.
- Former public transport users are the only large group that gains in La Chaux-de-Fonds (93 faster, 56
  slower). In Neuchâtel 191 of 333 are slower.
- 112 trips (9%) come from driving a car. This is the only shift that takes cars off the road.

Rejected requests (substitute trip by public transport): 65 trips in Neuchâtel (2 faster, 20 same, 43
slower, mean +6.1 min) and 34 in La Chaux-de-Fonds (0 / 7 / 27, +16.0 min).

## Take-up and the carry-over

Share of eligible local trips (both ends within 500 m of a shuttle stop, in the service hours) that chose
the shuttle alone, rejected requests included:

| | Neuchâtel | La Chaux-de-Fonds | line 108 | Le Locle | Entre-deux-Lacs |
|---|---|---|---|---|---|
| All eligible trips | 458 of 43,424 (1.1%) | 459 of 39,961 (1.1%) | 0.6% | 0.4% | 0.1% |
| Car passenger before | 11.1% | 8.0% | 9.1% | 0.5% | 0.9% |
| Public transport before | 2.5% | 3.9% | 0.5% | 9.3% | 0.1% |
| Car before | 0.5% | 0.5% | 0.0% | 0.0% | 0.0% |
| Walk before | 0.1% | 0.1% | 0.4% | 0.1% | 0.2% |
| Under 0.5 km | 0.2% | 0.3% | 0.1% | 0.2% | 0.1% |
| 0.5–1 km | 1.2% | 0.9% | 0.9% | 0.5% | 0.1% |
| 1–2 km | 2.3% | 1.9% | 3.5% | 0.8% | 0.2% |
| Over 2 km | 2.6% | 3.0% | | | 0.3% |

Line 108 is from `../docs/shuttle_potential.md` (run `comb_c-2.25_e2_l2_n2`); the other columns are from
this run. Le Locle and the Entre-deux-Lacs differ slightly from the earlier run because they are one
random outcome each.

Carry-over (`shuttle_potential.md`, shuttle-only trips, 09:00–15:00) against this run:

| | Predicted, middle (range) | Chose the shuttle alone | Of them carried |
|---|---|---|---|
| Neuchâtel | 319 (64–356) | 475 | 410 |
| La Chaux-de-Fonds | 347 (74–490) | 476 | 442 |

Neuchâtel lies above the predicted range, La Chaux-de-Fonds inside it near the top. The rates of line 108
came closest (356 and 490); the rates of the Entre-deux-Lacs were too low by a factor of 6. The carry-over
did not cover shuttle + train, which adds 224 and 148 trips.

The two cities now agree with each other: with Neuchâtel's rates La Chaux-de-Fonds comes out at 503
instead of 459, with La Chaux-de-Fonds' rates Neuchâtel at 465 instead of 458.

## Costs

| | Neuchâtel | La Chaux-de-Fonds |
|---|---|---|
| Vehicle-hours a day | 75 | 75 |
| Shuttle cost a day, professional drivers (CHF 60 per vehicle-hour) | CHF 4,500 | CHF 4,500 |
| per ride | CHF 7.2 | CHF 7.8 |
| Shuttle cost a day, volunteer drivers (CHF 35) | CHF 2,625 | CHF 2,625 |
| per ride | CHF 4.2 | CHF 4.6 |
| Bus cost saved | none | none |

The cost per ride is the lowest of all our cases (Le Locle CHF 11.3, Entre-deux-Lacs CHF 30.8), because
the vehicles are well used. It is a pure addition all the same: no bus runs less.

## Reading

1. **The demand for a shuttle is in the cities.** The same offer under the same conditions draws about ten
   times the requests of a small town, and twice as many per resident.
2. **It is demand taken from the bus and from car passenger seats, not from cars.** Nine in ten users had
   another way without driving, and three in four are slower with the shuttle. By Nelli's objection (item
   1 of her list) most of them are not winners.
3. **A city-wide add-on shuttle is not a case for replacing public transport.** It runs next to a full bus
   network and costs CHF 4,500 a day per city. What the run does show is where a replacement could work:
   a town network with many local trips of 1–3 km, where the shuttle takes over a weak line or weak hours.
4. **The level depends on the constant.** −2.25 was calibrated for the Entre-deux-Lacs. In a city with a
   bus every few minutes the shuttle may be less attractive than the model assumes.

## Limits

- One run, one seed. Shuttle statistics vary by about ±1% between iterations 41 and 60.
- The fleet of 12 rejects 7–10% of the requests. The mode choice does not see the rejection, so the
  requests measure the demand; rides and waits would change with a larger fleet.
- 14 and 22 rides a day wait longer than the promised 10 min.
- The 500 m walking limit is a straight line and ignores slopes; both cities are steep.
- No shuttle + bus: the shuttle can only be combined with the train.
- 4 persons near Neuchâtel stops do not finish their day (18 trips); the main run has 3 such persons (13
  trips). Cause not examined.
- Fare revenue is not in the costs.
