# Le Locle: which bus line and time window to replace?

ABMT 2026, group 1, 13 December 2026. Written in Nelli's chat after her question (item 3 of
[nelli_aenderungsvorschlaege.md](nelli_aenderungsvorschlaege.md)): line 342 from 09:00 to 15:00 was chosen
by hand, and the combined runs show a cost saving but no improvement for its riders
([../combined/results_rerun_window.md](../combined/results_rerun_window.md)). Is there a line or a window in
Le Locle where the replacement pays off more?

**Status: pre-selection from the reference run, no new simulation.** Nothing here is decided; new runs
need Hatim.

## In short

- **Le Locle has two town lines, 341 and 342.** Line 341 is the weaker one: 453 boardings a day on 155
  runs (2.9 per run), against 961 on 163 runs (5.9) for line 342. Both cost about the same to run
  (374 and 465 bus-km a day).
- **Line 341 has other lines beside it; line 342 does not.** For 73% of line 341's boardings another
  line connects the same stops within 20 minutes; for line 342 it is 20%.
- **Within line 342, the morning is the weak part.** 09:00–12:00 has 2.6 boardings per run (87 trips);
  12:00–15:00 has 5.0 (176 trips).
- **Candidates that free more money per affected trip than the present case** (CHF 6.6 per trip):
  line 342 from 09:00 to 12:00 (CHF 9.8), line 341 from 12:00 to 15:00 (CHF 8.3), line 341 from 09:00 to
  15:00 (CHF 7.4).
- **The screening cannot say who gets slower.** In the simulated case about a third of the affected
  trips get slower, whatever their indicator class. No window is likely to bring that share to zero:
  with the shuttle constant of −2.25, few riders choose the shuttle. A better window affects fewer
  travellers per franc saved; it does not turn the replacement into an improvement for the riders.
- **Proposed runs:** line 341 from 09:00 to 15:00 (same window, other line) and line 342 from 09:00 to
  12:00 (same line, shorter window).
- **Canton-wide (added the same evening):** of the six weak town lines, line 342 is the busiest and has
  the fewest other lines beside it. Line 108 in Neuchâtel is the most conspicuous: 196 runs a day with
  1.6 passengers on board, and another line within 20 minutes for 88% of its boardings. See "Other
  places in the canton".

## Method

Script: [../investigations/le_locle_line_screening.py](../investigations/le_locle_line_screening.py)
(13 seconds). Inputs: trips, legs and transit schedule of the reference `comb_ref` (full timetable,
waiting rule, no shuttle), the input network for route lengths, and the trips of
`comb_c-2.25_e3_l2_w` for the check. Person and trip ids stay inside the script. Tables:
`results/le_locle_line_screening/` (not committed).

```bash
cd ~/projects/AgentBased/abmt-2026/assignment3_analysis
../../.venv/bin/python investigations/le_locle_line_screening.py \
  --reference ../../scenario_inputs/runs/comb_ref \
  --run ../../scenario_inputs/runs/comb_c-2.25_e3_l2_w --out results/le_locle_line_screening
```

| Term | Definition |
|---|---|
| Run | One departure of the timetable. It belongs to the window of its first departure (as in `combined/common.py`). |
| Town line | Bus line with at least 90% of its stops in Le Locle (stop name starts with "Le Locle"). |
| Affected trips | Reference trips with a leg on one of the window's runs. |
| Bus cost saved | Bus-km of the window's runs × CHF 12.1 (`combined/bus_cost_rate.json`). |
| Net saving | Bus cost saved − shuttle cost; shuttle = 2 vehicles × (window hours + 0.25) × CHF 60, as in `combined/costs.py`. |
| Net saving per trip | Net saving / affected trips. |
| Other line within 20 min | Another line (bus or train) leaves a stop within 300 m of the boarding stop for a stop within 300 m of the alighting stop, at most 20 min after the reference boarding. |
| Short ride | Boarding and alighting stop at most 750 m apart (straight line). |
| Both ends near the line | Origin and destination within 500 m of a stop of the line. |

All numbers are per day in the cloned population (each sampled person is 10 agents). A window with 100
trips rests on a few dozen sampled persons at most, so single hours are noisy.

## Bus lines that serve Le Locle

| Line | Stops (in Le Locle) | Runs a day | Bus-km a day | Boardings a day | Boardings per run | Boardings with both stops in Le Locle |
|---|---|---|---|---|---|---|
| 341 | 37 (37) | 155 | 374 | 453 | 2.9 | 453 |
| 342 | 36 (36) | 163 | 465 | 961 | 5.9 | 961 |
| 360 | 42 (15) | 25 | 197 | 841 | 33.6 | 133 |
| 361 | 39 (14) | 66 | 608 | 2,214 | 33.5 | 194 |
| 380 | 68 (14) | 34 | 1,086 | 2,174 | 63.9 | 107 |
| 381 | 66 (12) | 37 | 720 | 319 | 8.6 | 111 |
| 450 | 30 (8) | 3 | 90 | 38 | 12.7 | 0 |
| EV | 8 (4) | 44 | 242 | 47 | 1.1 | 0 |

Only 341 and 342 are town lines. The others run on to other places and carry far more riders per run;
a town shuttle cannot replace them. "EV" has 4 of its 8 stops outside Le Locle and no boarding with both
stops in the town; what it is has not been checked.

## The two town lines by window

| Line | Window | Runs | Boardings | Per run | Affected trips | Bus cost saved (CHF) | Net saving, 2 shuttles (CHF) | Net saving per trip (CHF) | Other line within 20 min | Short ride | Both ends near the line |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 341 | 05–07 | 12 | 26 | 2.2 | 26 | 330 | 60 | 2.3 | 96% | 73% | 19% |
| 341 | 07–09 | 24 | 131 | 5.5 | 130 | 700 | 430 | 3.3 | 77% | 60% | 18% |
| 341 | 09–12 | 36 | 103 | 2.9 | 103 | 1,050 | 660 | 6.4 | 52% | 57% | 49% |
| 341 | 12–15 | 36 | 80 | 2.2 | 80 | 1,050 | 660 | 8.3 | 79% | 68% | 40% |
| **341** | **09–15** | 72 | 183 | 2.5 | 183 | 2,101 | 1,351 | **7.4** | 63% | 62% | 45% |
| 341 | 15–19 | 42 | 101 | 2.4 | 101 | 1,243 | 733 | 7.3 | 86% | 46% | 48% |
| 341 | 19–end | 5 | 12 | 2.4 | 12 | 156 | −114 | −9.5 | 8% | 100% | 17% |
| 341 | all day | 155 | 453 | 2.9 | 452 | 4,529 | 2,579 | 5.7 | 73% | 59% | 36% |
| 342 | 05–07 | 14 | 121 | 8.6 | 101 | 481 | 211 | 2.1 | 13% | 46% | 2% |
| 342 | 07–09 | 24 | 167 | 7.0 | 167 | 831 | 561 | 3.4 | 27% | 47% | 13% |
| **342** | **09–12** | 36 | 94 | 2.6 | 87 | 1,246 | 856 | **9.8** | 32% | 45% | 53% |
| 342 | 12–15 | 36 | 180 | 5.0 | 176 | 1,246 | 856 | 4.9 | 19% | 48% | 48% |
| 342 (present case) | 09–15 | 72 | 274 | 3.8 | 263 | 2,493 | 1,743 | 6.6 | 23% | 47% | 49% |
| 342 | 15–19 | 47 | 352 | 7.5 | 338 | 1,613 | 1,103 | 3.3 | 15% | 48% | 28% |
| 342 | 19–end | 6 | 47 | 7.8 | 46 | 203 | −67 | −1.4 | 24% | 65% | 28% |
| 342 | all day | 163 | 961 | 5.9 | 914 | 5,622 | 3,672 | 4.0 | 20% | 48% | 29% |

The present case reproduces the combined analysis: 72 runs, 274 boardings, 263 trips by 242 persons,
206 bus-km, CHF 2,493 saved, CHF 750 for 2 shuttles.

Boardings by hour of the run's first departure (runs in brackets):

| Hour | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 341 | 0 (1) | 26 (11) | 58 (12) | 73 (12) | 45 (12) | 33 (12) | 25 (12) | 32 (12) | 25 (12) | 23 (12) | 36 (12) | 15 (12) | 34 (10) | 16 (8) | 12 (3) | 0 (2) |
| 342 | 16 (1) | 105 (13) | 102 (12) | 65 (12) | 27 (12) | 35 (12) | 32 (12) | 71 (12) | 69 (12) | 40 (12) | 80 (13) | 99 (12) | 130 (11) | 43 (11) | 13 (2) | 34 (4) |

Which other line connects the same stops within 20 minutes (boardings):

| Line | Window | Boardings | With another line | by 342 | by 341 | by 360 | by 361 | by 380 | by 381 | by EV | by train R24 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 341 | 09–15 | 183 | 116 | 40 | – | 30 | 28 | 1 | 1 | 15 | 1 |
| 341 | all day | 453 | 330 | 96 | – | 67 | 96 | 4 | 17 | 39 | 11 |
| 342 | 09–15 | 274 | 64 | – | 14 | 6 | 12 | 27 | 5 | 0 | 0 |
| 342 | all day | 961 | 186 | – | 35 | 19 | 28 | 88 | 16 | 0 | 0 |

## Check on the simulated case

Line 342, 09:00–15:00, against `comb_c-2.25_e3_l2_w` (2 vehicles, constant −2.25, window fix). Faster or
slower: 2 minutes or more. The totals equal the combined analysis (84 slower, 22 by shuttle).

| Indicator class | Trips | Faster | Same | Slower | Slower share | By shuttle | Other PT | Car passenger | Car | Walk |
|---|---|---|---|---|---|---|---|---|---|---|
| Other line within 10 min | 42 | 8 | 17 | 17 | 40% | 5 | 31 | 4 | 0 | 2 |
| Other line in 10–20 min | 19 | 4 | 9 | 6 | 32% | 2 | 16 | 1 | 0 | 0 |
| Other line in 20–60 min | 14 | 9 | 4 | 1 | 7% | 2 | 2 | 2 | 6 | 2 |
| No other line within 60 min | 188 | 110 | 18 | 60 | 32% | 13 | 72 | 64 | 19 | 20 |
| Only line 342 | 120 | 63 | 24 | 33 | 28% | 11 | 47 | 27 | 13 | 22 |
| With another bus line | 54 | 28 | 6 | 20 | 37% | 6 | 25 | 18 | 3 | 2 |
| With a train | 89 | 40 | 18 | 31 | 35% | 5 | 49 | 26 | 9 | 0 |
| Both ends near the line | 130 | 69 | 25 | 36 | 28% | 13 | 52 | 29 | 12 | 24 |
| An end farther away | 133 | 62 | 23 | 48 | 36% | 9 | 69 | 42 | 13 | 0 |
| Short ride (at most 750 m) | 123 | 67 | 28 | 28 | 23% | 13 | 53 | 37 | 14 | 6 |
| Longer ride | 140 | 64 | 20 | 56 | 40% | 9 | 68 | 34 | 11 | 18 |

- **Another line nearby does not protect riders here.** Trips with another line within 20 minutes stay
  in public transport (47 of 61) but get slower as often as the others (38% against 32%). 61 trips are
  few, and they rest on fewer sampled persons.
- **The only indicator with a signal is the length of the ride:** 23% of short rides get slower, 40% of
  longer ones. Line 341 has more short rides (62% against 47% in 09:00–15:00).
- **"Faster" here includes trips that move to car passenger, car or walking** (Nelli's objection,
  item 1 of her list): of the 131 faster trips, 110 are in the class without another line, and most of
  those leave public transport. They are not gains.
- So the screening ranks windows by riders affected and money freed. It does not predict the share of
  slower trips. As a first guess, about a third of the affected trips get slower in any window.

## Reading

| Candidate | Affected trips | Net saving a day (2 shuttles) | Per affected trip | What speaks for it | What speaks against it |
|---|---|---|---|---|---|
| Line 342, 09–15 (present) | 263 | CHF 1,743 | CHF 6.6 | simulated | 84 trips slower; few other lines beside it |
| Line 341, 09–15 | 183 | CHF 1,351 | CHF 7.4 | weaker line, 30% fewer affected trips, 63% have another line within 20 min, more short rides | saves CHF 392 a day less; the check does not confirm that another line helps |
| Line 342, 09–12 | 87 | CHF 856 | CHF 9.8 | a third of the affected trips for half the saving | small case; a 3-hour shuttle shift |
| Line 341, all day | 452 | CHF 2,579 | CHF 5.7 | largest saving on the weak line | includes the peaks (07–09: 5.5 boardings per run, 77% chains with train or bus) |
| Either line after 19:00 | 12 / 46 | negative | – | sparse service, a shuttle could improve it | the 5–6 runs save less than 2 shuttles cost |

- With one shuttle instead of two, every net saving rises by CHF 60 per window hour. Whether one vehicle
  is enough depends on the demand, which only a run gives (line 342, 09–15: one vehicle rejected 17%).
- Removing both lines in the same window: see "Lines 341 and 342 together".

## Other places in the canton

Nelli's follow-up question: is there a better or more conspicuous place or line in the canton? Same
script with `--all-bus-lines --out results/line_screening_canton`: the 43 bus lines with at least 10
runs a day, same reference. An earlier screening on the 10% baseline
([findings_so_far.md](findings_so_far.md), Part 1, 6 December) found 15 weak lines (under 4 passengers on
board); the 13 bus lines among them are the same 13 found here.

On board = passenger-km / bus-km. Area = the most frequent place in the line's stop names and its share
of the stops.

**Weak bus lines, whole day** (under 4 on board):

| Line | Area | Runs | Bus-km | Boardings | On board | Bus cost (CHF a day) | Other line within 20 min | Short ride |
|---|---|---|---|---|---|---|---|---|
| 341 | Le Locle (100%) | 155 | 374 | 453 | 1.2 | 4,529 | 73% | 59% |
| 108 | Neuchâtel (100%) | 196 | 513 | 779 | 1.6 | 6,206 | 88% | 55% |
| 121 | Neuchâtel (100%) | 112 | 303 | 598 | 1.8 | 3,666 | 100% | 39% |
| 312 | La Chaux-de-Fonds (76%) | 78 | 209 | 600 | 3.0 | 2,528 | 69% | 38% |
| 106 | Neuchâtel (100%) | 70 | 189 | 621 | 3.3 | 2,291 | 100% | 45% |
| 342 | Le Locle (100%) | 163 | 465 | 961 | 3.4 | 5,622 | 20% | 48% |
| 613 | Boudry (39%) | 102 | 807 | 1,350 | 3.6 | 9,767 | 21% | 26% |
| 385 | Les Brenets (100%) | 18 | 47 | 20 | 0.6 | 574 | 0% | 60% |
| 630 | St-Aubin NE (62%) | 32 | 103 | 74 | 0.9 | 1,240 | 31% | 3% |
| EV | Le Locle (50%) | 44 | 242 | 47 | 0.9 | 2,930 | 57% | 0% |
| 526 | Le Landeron (100%) | 11 | 9 | 12 | 1.0 | 114 | 0% | 100% |
| 382 | Les Bayards (28%) | 12 | 247 | 30 | 1.5 | 2,994 | 0% | 0% |
| 392 | La Côte-aux-Fées (71%) | 24 | 160 | 62 | 1.9 | 1,930 | 0% | 0% |

The first seven are frequent lines (70 to 196 runs a day); the last six are rural feeders with 11 to 44
runs.

**The six weak town lines, 09:00–15:00** (the present window; net saving with 2 shuttles, CHF 750):

| Line | Town | Runs | Boardings | On board | Bus cost saved (CHF) | Net saving (CHF) | Per affected trip (CHF) | Other line within 20 min | Short ride | With a train |
|---|---|---|---|---|---|---|---|---|---|---|
| 341 | Le Locle | 72 | 183 | 1.0 | 2,101 | 1,351 | 7.4 | 63% | 62% | 27% |
| 108 | Neuchâtel | 72 | 267 | 1.4 | 2,280 | 1,530 | 5.7 | 94% | 65% | 16% |
| 121 | Neuchâtel | 48 | 260 | 1.9 | 1,571 | 821 | 3.2 | 100% | 40% | 16% |
| 342 (present) | Le Locle | 72 | 274 | 2.0 | 2,493 | 1,743 | 6.6 | 23% | 47% | 34% |
| 106 | Neuchâtel | 36 | 228 | 2.3 | 1,178 | 428 | 1.9 | 100% | 47% | 48% |
| 312 | La Chaux-de-Fonds | 36 | 254 | 3.0 | 1,167 | 417 | 1.6 | 69% | 34% | 31% |

- **Line 342 is the least suited of the six by two measures:** it is the busiest of the weak town lines
  over the day (3.4 on board), and its riders have the fewest other lines (20%). It was a defensible
  first choice (frequent, weak, in the area where the gap analysis also found evening gaps), but not the
  best one.
- **Line 108 (Neuchâtel, Place Pury – Temple des Valangines) is the most conspicuous line of the
  canton:** the most runs of all weak lines (196 a day), 1.6 passengers on board, CHF 6,200 of bus cost
  a day, and another line within 20 minutes for 88% of its boardings. In the 09:00–15:00 window it frees
  about as much money as line 342 with the same number of affected trips, but 94% of them have another
  line.
- **Line 341 (Le Locle) is the emptiest frequent line** (1.2 on board) and needs the least new work:
  same town, same station, same fare zone as the present case.
- **Lines 121 and 106 (Neuchâtel)** have another line for every boarding, but fewer runs, so less to
  save in the window.
- **The rural feeders** (385, 526, 630, 382, 392) are the "lifeline" lines of the gap analysis: few
  runs, no other line, long rides (382: 82 bus-km for 5 boardings in the window). A shuttle there is a
  different service (large area, long rides), closer to the Entre-deux-Lacs case than to a town
  replacement.

What this does not show:

- **The check on line 342 did not confirm that another line protects riders** (see above). That line 108
  or 341 would leave fewer riders slower is plausible from the denser network, not shown.
- **The model has too few short public transport trips in towns** (Task 2: about 4 percentage points less
  PT share for trips of 1 to 5 km). Town lines are probably busier in reality; real counts per line
  would be the check.
- **Slopes are not in the model.** Lines 108, 106 and 121 climb the hillside of Neuchâtel; a 300 m walk to
  another line is longer there than on the map.
- **Funding:** town lines are paid by canton and communes, regional lines also by the Confederation
  (`findings_so_far.md`); a saving in one town does not simply pay for a service elsewhere.

**Effort of a new place.** Line 341 reuses the Le Locle setup (stops file of the line, timetable cut).
Line 108 needs a new service in the combined code: stops, the station platforms of Neuchâtel for
shuttle + train, a fare-zone check, a fleet series, and the calibration question (the constant was set
for Entre-deux-Lacs and checked for Le Locle). That is several runs, not one.

## Lines 341 and 342 together

Nelli's second follow-up: can both town lines be combined and replaced by one shuttle, and how do they
lie? Computed with the screening's functions on `comb_ref` (ad-hoc, not a script option).

**Position.** Both lines start at the station and the town centre and fan out to different quarters.

| | Line 341 | Line 342 |
|---|---|---|
| Stops (stop names) | 37 (21) | 36 (26) |
| Stop names shared | 2: gare/centre ville, Daniel-JeanRichard | |
| Stops within 300 m of a stop of the other line | 15 of 37 | 10 of 36 |
| Stops within 500 m of a stop of the other line | 29 of 37 | 17 of 36 |
| Farthest stop from the station | 1.8 km | 1.1 km |
| Mean length of a run | 2.4 km | 2.9 km |

All stops of both lines lie within 2.4 km east–west and 2.1 km north–south: one compact area with the
station in the middle, which suits one shuttle service.

**Both lines removed from 09:00 to 15:00:**

| Measure | Line 342 alone (present) | Both lines |
|---|---|---|
| Runs removed | 72 | 144 |
| Bus-km | 206 | 380 |
| Boardings | 274 | 457 |
| Affected trips (persons) | 263 (242) | 438 (410) |
| Bus cost saved, central / low rate (CHF) | 2,493 / 1,442 | 4,594 / 2,657 |
| Shuttle cost with 2 / 3 / 4 vehicles (CHF) | 750 / 1,125 / 1,500 | 750 / 1,125 / 1,500 |
| Net saving with 2 / 3 / 4 vehicles, central rate (CHF) | 1,743 / 1,368 / 993 | 3,844 / 3,469 / 3,094 |
| Another line (not 341 or 342) within 20 min | 23% | 35% |
| No other line within 60 min | 72% | 48% |
| Both trip ends within 500 m of a stop | 49% | 49% |

- **The saving more than doubles** for 1.7 times the affected trips, because one shuttle fleet replaces
  both lines.
- **The town then has no town bus between 09:00 and 15:00.** Only 35% of the affected trips have a
  regional line or train on the same stops within 20 minutes; the shuttle becomes the only local
  service for the rest. Only 16 of the 457 boardings lose their one alternative because the other town
  line goes too.
- **Fleet (estimate, not a result):** the present case has 67 requests a day for 274 removed boardings.
  Scaled to 457 boardings that is about 110 requests in six hours; at the 5 to 7 rides per vehicle-hour
  of the present runs, about 3 vehicles. A run with a fleet series decides.
- **A real case of this kind:** Gronau switched its whole town bus service to on demand (a lead in
  `consolidation_nelli_hatim.md`, not yet read in full).
- Needed for a run: one timetable without the 144 runs, the stops of both lines as shuttle stops, a
  fare-zone check for line 341's stops (line 342's are all in zone 20), and the Le Locle inputs as
  parameters of the job script.

## Proposed next step

For the presentation on 15 December: keep line 342 as the simulated case and show this screening as
the finding that the line choice matters. For the report: two runs against the same reference `comb_ref`,
and line 108 as a further case if Nelli and Hatim want a second town. Removing both town lines of
Le Locle together is the alternative to runs 1 and 2 if the team prefers one larger case:

1. **Line 341, 09:00–15:00.** Same window as now, other line: answers "which line".
2. **Line 342, 09:00–12:00.** Same line, shorter window: answers "which window".

Needed for each: the timetable without the runs (`combined/le_locle/le_locle_timetable_cut.py`), the
stops of the removed runs as shuttle stops (`le_locle_vehicles_and_stops.py`; line 341 has 37 stops),
fleet files with the service window, and the Le Locle inputs as parameters of `jobs/piora/combined_runs.sh`
(now fixed to Nelli's package). About 2 h 15 min per run on Piora, submitted by Hatim.

To fix before the runs, so the result is not chosen after the fact: what "pays off" means. Proposal: the
net saving per affected trip, and the share of affected trips that get slower (now 32%), with a threshold
Nelli and Hatim set together.

## Limits

- One working day; no weekend or holiday timetable, where on-demand services often replace buses.
- The mode choice does not see vehicle capacity or the fleet; the shuttle constant (−2.25) decides most
  of the take-up.
- Bus cost per km is a company average (`bus_cost_rate.md`); a short town line may cost more per km and
  less per hour.
- In the report, a line chosen after seeing the first result must be described as a second selection
  round, with line 342 from 09:00 to 15:00 as the first case.
