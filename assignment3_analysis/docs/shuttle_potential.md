# Where would people use the shuttle? Take-up in the simulated cases and a carry-over to the canton

Written 13 December 2026 in Nelli's session (item 8 of `nelli_aenderungsvorschlaege.md`). No new
simulation: reference `comb_ref` and the run with all three shuttles, `comb_c-2.25_e2_l2_n2` (Entre-deux-Lacs
2 vehicles, Le Locle 2, line 108 in Neuchâtel 2), iteration 60. Script
`investigations/shuttle_potential.py`, tables in `results/shuttle_potential/`.

## In short

- **The shuttle is a niche in all three places.** Of the trips that could use it, 0.2% to 0.6% do.
- **Three kinds of users.** Bus riders whose bus was removed and who have no parallel line (Le Locle);
  car passengers; walkers on trips over 1 km. Car drivers do not switch (1 of 17,600 eligible trips).
- **Longer trips, more use.** Under 500 m the take-up is 0.1% everywhere; between 1 and 2 km it reaches
  3–4% on line 108.
- **The hour does not matter.** In the Entre-deux-Lacs, served all day, the take-up is 0.1–0.2% in every
  part of the day.
- **Carried over to the canton, the two cities have the largest potential:** La Chaux-de-Fonds and
  Neuchâtel, about 320–350 shuttle trips each between 09:00 and 15:00 (about 12 per 1,000 residents); every
  other locality has a middle value below 35.
- **The carry-over is rough.** Predicting one simulated shuttle from another is off by a factor of up to 7.
  It ranks places; it does not forecast demand. A run with a shuttle in the two cities would be the test.

## Method

**Eligible trip:** a reference trip with both ends within the walking limit of a stop of the shuttle (500 m;
Entre-deux-Lacs 550 m), a departure in its service hours and a travel mode (no freight, no trips leaving the
model area). **Take-up:** the share of eligible trips that are shuttle trips in the run, matched trip by
trip. **Station trip:** exactly one end near a stop; these can use shuttle + train.

**Carry-over:** take-up rates by reference mode and distance band, from the 09:00–15:00 window, applied to
all local trips of the reference in that window. A local trip has both ends within 500 m of a bus, tram or
funicular stop of the same locality (the part of the stop name before the comma). Cells with fewer than 30
eligible trips use the mode's overall rate. Each locality gets three numbers, one per set of rates; the table
shows the middle one and the range. Only shuttle-only trips are carried over, not shuttle + train.

## Who uses the shuttle

Take-up among eligible local trips, service hours of each shuttle:

| Mode in the reference | Entre-deux-Lacs | Le Locle | Neuchâtel, line 108 |
|---|---|---|---|
| Walk | 14 of 7,264 (0.2%) | 1 of 3,549 (0.0%) | 31 of 7,286 (0.4%) |
| Car passenger | 26 of 2,523 (1.0%) | 2 of 376 (0.5%) | 32 of 350 (9.1%) |
| Public transport | 1 of 682 (0.1%) | 18 of 215 (8.4%) | 3 of 637 (0.5%) |
| Car | 1 of 14,245 (0.0%) | 0 of 1,990 | 0 of 1,396 |
| Bike | 1 of 972 (0.1%) | 0 of 88 | 0 of 160 |
| **All** | **43 of 27,347 (0.2%)** | **21 of 6,608 (0.3%)** | **66 of 10,411 (0.6%)** |

- **Public transport riders** switch where their bus was removed and nothing runs in parallel (Le Locle,
  8.4%). On line 108, also removed but with parallel lines, 0.5% switch; in the Entre-deux-Lacs, where no bus
  was removed, 0.1%.
- **Car passengers** switch in all three places, most on line 108. Their trips get slower
  (`../combined/results_line108.md`); the model gives riding along a low value, so a slower shuttle can win.
- **The same mode behaves differently by place:** car passengers 0.5% to 9.1%, walkers 0.0% to 0.4%. The
  reason for the gap between Le Locle and line 108, which have the same service settings, is not known.

By straight-line distance:

| Distance | Entre-deux-Lacs | Le Locle | Neuchâtel, line 108 |
|---|---|---|---|
| Under 0.5 km | 8 of 9,784 (0.1%) | 5 of 3,597 (0.1%) | 10 of 6,985 (0.1%) |
| 0.5–1 km | 5 of 4,552 (0.1%) | 11 of 2,242 (0.5%) | 23 of 2,467 (0.9%) |
| 1–1.5 km | 2 of 2,275 (0.1%) | 4 of 613 (0.7%) | 23 of 700 (3.3%) |
| 1.5–2 km | 8 of 2,786 (0.3%) | 1 of 136 (0.7%) | 10 of 255 (3.9%) |
| 2–3 km | 5 of 2,757 (0.2%) | 0 of 20 | 0 of 4 |
| Over 3 km | 15 of 5,193 (0.3%) | – | – |

By time of day, Entre-deux-Lacs (the only shuttle that runs all day): 05–07 0 of 1,123; 07–09 8 of 3,413
(0.2%); 09–12 6 of 5,026 (0.1%); 12–15 11 of 5,680 (0.2%); 15–19 11 of 8,371 (0.1%); 19–24:30 7 of 3,734
(0.2%).

Station trips (one end near a stop), by shuttle + train:

| Mode in the reference | Entre-deux-Lacs | Le Locle |
|---|---|---|
| Public transport | 0 of 2,891 | 24 of 1,337 (1.8%) |
| Car passenger | 25 of 11,047 (0.2%) | 13 of 1,695 (0.8%) |
| Walk | 7 of 321 (2.2%) | 0 of 341 |
| Car | 0 of 39,913 | 2 of 5,984 (0.0%) |

Line 108 has no shuttle + train. In Le Locle the 24 public transport riders are people whose bus to the
station was removed.

## Check: how well do the rates carry over?

Each shuttle's eligible trips of 09:00–15:00, predicted with each set of rates (shuttle-only trips):

| Shuttle | In the run | With Entre-deux-Lacs rates | With Le Locle rates | With line 108 rates |
|---|---|---|---|---|
| Entre-deux-Lacs | 17 | (16) | 27 | 116 |
| Le Locle | 21 | 8 | (21) | 42 |
| Neuchâtel, line 108 | 66 | 16 | 56 | (66) |

Values in brackets use the shuttle's own rates. The others are off by a factor of 1.2 to 7. Le Locle's rates
predict line 108 well (56 against 66), but for the wrong reason: they expect bus riders, while the actual
users were walkers and car passengers.

## Potential by locality, 09:00–15:00

Localities with at least 1,000 model residents within 500 m of a stop; the 10 with the largest middle value.
All 24 are in `results/shuttle_potential/potential_by_locality.csv`.

| Locality | Residents near a stop | Local trips 09–15 | Of them over 1 km | Shuttle trips: middle | Range | Middle per 1,000 residents |
|---|---|---|---|---|---|---|
| La Chaux-de-Fonds | 30,053 | 39,137 | 13,068 | 347 | 74–490 | 11.6 |
| Neuchâtel | 26,833 | 35,040 | 10,153 | 319 | 64–356 | 11.9 |
| Le Locle | 7,905 | 8,628 | 1,840 | 31 | 11–68 | 3.9 |
| Marin-Epagnier | 4,017 | 4,538 | 393 | 17 | 5–31 | 4.3 |
| Le Landeron | 3,560 | 4,233 | 1,146 | 8 | 7–46 | 2.3 |
| Peseux | 4,750 | 2,454 | 10 | 7 | 3–8 | 1.4 |
| Colombier | 4,270 | 3,269 | 120 | 6 | 4–19 | 1.3 |
| Cortaillod | 4,050 | 2,517 | 175 | 5 | 3–16 | 1.1 |
| Bevaix | 2,620 | 2,056 | 158 | 4 | 3–16 | 1.6 |
| St-Blaise | 2,350 | 1,172 | 18 | 3 | 1–4 | 1.2 |

- **The two cities stand out** in total and per resident, because they have many local trips over 1 km. In
  the villages most local trips are under 500 m, where almost nobody takes a shuttle.
- **The middle and upper values assume that a bus is removed** (Le Locle rates) or behaviour as on line 108.
  A shuttle added without removing a bus is closer to the lower end (Entre-deux-Lacs rates).
- For comparison, shuttle-only trips in the run per 1,000 residents: line 108 6.2, Le Locle 3.3,
  Entre-deux-Lacs 2.0 (09–15).

## Reading

- In this model the place matters less than two conditions: many local trips between 1 and 3 km, and a bus
  that is removed without a parallel line. Line 342 met the second, line 108 the first; neither met both.
- The times of day we chose are not the reason for the low use.
- The overall level follows from the shuttle constant (−2.25, calibrated so that the Entre-deux-Lacs shuttle
  matches Mokumflex). A different constant moves all numbers together; the ranking of places stays.

## Next step, if wanted

A potential run (variant 2 of item 8): the shuttle at the bus stops of Neuchâtel or La Chaux-de-Fonds, no
line removed, with a generous fleet. It would show whether the cities' potential is real and where in the
city the requests arise. It needs a stops file and a fleet (`combined_setup/town_line_inputs.py` builds
them for one line; a city needs all lines) and a run on Piora, which Hatim starts.

## Check with the city run (14 December)

The potential run was done (`../combined/results_cities.md`). Trips that chose the shuttle alone: Neuchâtel
475 against 319 predicted (range 64–356), La Chaux-de-Fonds 476 against 347 (74–490). The order of
magnitude and the ranking of the localities hold; the middle values were too low by a third. With the two
cities' own rates the middle values of the other localities rise as well (Le Locle 51 instead of 31):
`../results/shuttle_potential_cities/potential.md`.

## Limits

- One run, one iteration. Counts under about 10 are uncertain by themselves.
- The Entre-deux-Lacs shuttle has the hub rule and a 15-minute maximum wait; its rates are not like for like
  with the two town shuttles.
- Localities come from stop names; a trip between two localities is not a local trip, also inside one town
  area.
- Shuttle + train is not carried over. In Le Locle it is 39 of 60 shuttle trips in the window.
- Walking times ignore slopes.
