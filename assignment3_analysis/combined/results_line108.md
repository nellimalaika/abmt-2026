# Line 108 in Neuchâtel replaced by a shuttle: results

Written 13 December 2026 in Nelli's session. Runs `comb_c-2.25_e2_l2_n1`, `_n2`, `_n3` (Piora jobs
104054–104056, submitted by Hatim, all completed, 60 iterations, jar `fdffb57`). Case and inputs:
`../docs/line108_run.md`. Tables: `results/line108/` and `../results/line108_check/`.

## In short

- **The shuttle does not replace the bus for its riders.** Of the 267 trips that used the 72 removed runs,
  2 go by shuttle. 232 (87%) use other bus lines, mainly line 101.
- **The former riders lose little.** 109 trips get slower by 2 minutes or more and 55 faster; the typical
  change is under 1 minute (median +0.6 min without the 6 trips below). Nobody loses a trip.
- **6 trips wait for the first line 108 run after 15:00**, up to 5 hours. This is the model artefact known
  from line 342 (`../docs/long_waits_342.md`), not a plausible behaviour.
- **The shuttle finds other customers:** 66 rides a day with 2 vehicles, from former walkers (30) and car
  passengers (32). 46 of these 63 trips take longer than before.
- **Money:** removing the runs saves CHF 2,280 a day; 2 shuttle vehicles cost CHF 750; net saving CHF 1,530.
  Almost all of the saving comes from cutting the bus, not from the shuttle.
- **Fleet:** 2 vehicles (1.2% rejected); 1 vehicle rejects 24%.

## Conditions

All three runs: Entre-deux-Lacs shuttle with 2 vehicles, Le Locle shuttle with 2 vehicles (line 342 cut),
and the line 108 shuttle with 1, 2 or 3 vehicles at the 17 stop facilities of the line, 09:00–15:15, no
shuttle + train (variant `line`). Constant −2.25, all other settings as in `../docs/combined_runs.md`.

- **Reference:** `comb_ref` (full timetable, no shuttle).
- **Control:** `comb_c-2.25_e2_l2_w`, the same run without the line 108 cut and shuttle. Of the 267 trips,
  266 keep their travel time there and 1 gets slower. The changes below are therefore caused by the line 108
  case, not by the other two shuttles or by noise.
- **Measures:** shuttle statistics are means over iterations 41–60; trip comparisons are iteration 60 against
  the same trip of the same person in the reference; faster or slower means 2 minutes or more door to door
  (our convention).

## The shuttle by fleet size

| | 1 vehicle | 2 vehicles | 3 vehicles |
|---|---|---|---|
| Requests a day | 62.9 | 66.8 | 61.9 |
| Rides a day | 48.0 | 66.0 | 61.9 |
| Rejected | 23.7% | 1.2% | 0.0% |
| Mean wait (min) | 5.8 | 3.8 | 3.3 |
| 95th percentile wait (min) | 10.0 | 9.1 | 8.1 |
| Longest wait (min) | 10.4 | 10.4 | 10.4 |
| Pooled share of rides | 60% | 60% | 56% |
| Rides per vehicle-hour | 7.7 | 5.3 | 3.3 |
| Vehicle-km a day | 87 | 103 | 113 |
| Requests per 1,000 residents within 500 m (10,690) | 5.9 | 6.2 | 5.8 |

- **Fleet by the 4% rule: 2 vehicles.**
- Requests per 1,000 residents are lower than in Le Locle (10.1) and the Entre-deux-Lacs (9.6).
- About one ride a day waits 10.4 minutes, above the promised 10.
- Every rejected request got a substitute trip by public transport; none was aborted.

## What the former riders do (2 vehicles)

"Former riders" are the 267 reference trips (257 persons) with a leg on one of the 72 removed runs.

| In the run | Trips | Faster | Same | Slower | Mean change (min) |
|---|---|---|---|---|---|
| Other bus or train lines | 232 | 32 | 100 | 100 | −0.8 |
| Car passenger | 14 | 14 | 0 | 0 | −12.1 |
| Walk | 8 | 4 | 1 | 3 | −1.7 |
| Line 108, first run after 15:00 | 6 | 0 | 0 | 6 | +159.9 |
| Car | 5 | 4 | 1 | 0 | −10.2 |
| Shuttle | 2 | 1 | 1 | 0 | – |
| **All** | **267** | **55** | **103** | **109** | **+2.0** |
| All without the 6 trips waiting for line 108 | 261 | 55 | 103 | 103 | −1.6 |

- **Size of the changes** (261 trips): slower by 5 minutes or more 54, by 10 or more 27, by 20 or more 14;
  faster by 5 or more 44, by 10 or more 24, by 20 or more 16.
- **Where they go:** line 101 carries 115 of these trips (19 in the reference), line 120 44 (19), line 106
  30 (0), line 109 28 (13), line 107 27 (20).
- **Trips that stay on public transport** walk 589 m instead of 514 m and wait 9.5 instead of 11.4 minutes.
- **The 6 trips still on line 108** board between 15:07 and 15:10 after waiting 159 minutes on average (up
  to 311). They raise the mean of the whole group from −1.6 to +2.0 minutes.
- **Nelli's reading (item 1 of her list):** a switch to a mode that existed before is not a gain. By that
  reading only the 2 shuttle trips can count as gained by the replacement; the 22 faster trips by car
  passenger, car and walk fell back on an option they had before.

## Who uses the shuttle (2 vehicles)

65 shuttle trips in iteration 60, of them 63 by people who were not riders of the removed runs:

| Mode in the reference | Trips | Faster | Same | Slower | Mean change (min) |
|---|---|---|---|---|---|
| Car passenger | 32 | 0 | 1 | 31 | +11.8 |
| Walk | 30 | 8 | 7 | 15 | +1.5 |
| Other public transport | 1 | – | – | – | – |
| All | 63 | 9 | 8 | 46 | +6.6 |

The shuttle draws short walking and car-passenger trips. Their mean door-to-door time rises from 9.6 to 16.2
minutes.

## Costs a day (line 108 only)

| | 1 vehicle | 2 vehicles | 3 vehicles |
|---|---|---|---|
| Bus cost saved, CHF 12.1 per bus-km (188 bus-km) | 2,280 | 2,280 | 2,280 |
| Shuttle cost, CHF 60 per vehicle-hour | 375 | 750 | 1,125 |
| Net saving | 1,905 | 1,530 | 1,155 |
| Net saving at the low bus rate (CHF 7 per bus-km) | 944 | 569 | 194 |
| Shuttle cost per ride | 7.8 | 11.4 | 18.2 |

With volunteer drivers (CHF 35 per vehicle-hour) 2 vehicles cost CHF 438 and the net saving is CHF 1,842.

## Compared with line 342 in Le Locle

| | Line 108 (this run, 2 vehicles) | Line 342 (`comb_c-2.25_e3_l2_w`) |
|---|---|---|
| Trips on the removed runs | 267 | 263 |
| Of them by shuttle | 2 (0.7%) | 22 (8.4%) |
| Other public transport lines | 232 (87%) | 114 (43%) |
| Car passenger, car or walk | 27 (10%) | 120 (46%) |
| Slower by 2 min or more | 109 (41%) | 84 (32%) |
| Shuttle rides a day | 66 | 67 |
| Net saving a day, 2 vehicles | 1,530 | 1,743 |

Line 108 riders stay on public transport because parallel lines are close; line 342 riders leave it. In
both cases the shuttle carries few of the former riders.

## Reading

- The screening expected this: 94% of the boardings on the removed runs had another line within 20 minutes.
- For line 108 the on-demand shuttle is not needed as a replacement. Removing the runs alone would save
  CHF 2,280 a day with nearly the same outcome for the former riders. This variant was not simulated.
- The case is a weak example of "on-demand instead of a bus line", and a clear example of a line whose midday
  service overlaps with others.

## Limits

- **About half of the former riders had no shuttle option** (found 13 December after Nelli's question on the
  walking limit). 142 of the 267 trips combine line 108 with another line; their other end is not near a
  line 108 stop, and this variant has no shuttle + train. Only 135 trips have both ends within 500 m of a
  shuttle stop. The 2 shuttle trips are 2 of these 135, not of 267. The walking limit itself excludes none of
  the 125 trips that use only line 108.

- One run per fleet size, one iteration (60) for the trip comparisons.
- Walking times ignore the slope of the hillside. Longer walks to parallel lines (589 m instead of 514 m)
  are harder in reality than in the model.
- The constant −2.25 was calibrated for the Entre-deux-Lacs shuttle.
- Whether lines 101 and 120 have room for the extra riders was not checked.
- The labels "line 342" in `results/line108/measures/` stand for the removed line of each service.
- 2 persons near the line 108 stops do not finish their day in all three runs (6 trips); the cause was not
  examined.
