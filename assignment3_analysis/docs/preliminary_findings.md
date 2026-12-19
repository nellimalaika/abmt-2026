# Underused public transport lines in the canton of Neuchâtel: preliminary findings

ABMT 2026, Group 1 (Hatim Abdel Ghaffar, Nelli Reiff) · Working paper · 6 December 2026

The figures in [`figures/`](figures/) are made by [`line_evaluation_plots.py`](../line_evaluation_plots.py); the [analysis README](../README.md) shows how to recreate them.

## Summary

In the baseline simulation, 15 of the canton's 45 regular bus and funicular lines carry fewer than 4 passengers on board on average. Together they use 18% of all bus and funicular vehicle-hours but carry only 3% of the passenger-kilometres.

Most of these lines are not rare rural runs. They are short town lines with 70 to 200 runs a day into hillside neighbourhoods: 108, 121 and 106 in Neuchâtel, 341 and 342 in Le Locle, and 312 in La Chaux-de-Fonds. The others are rural feeders with 10 to 45 runs a day, the suburban line 613 and the two funiculars.

The weak lines are weak at every time of day; the peaks lift only a few of them slightly above 4. These figures show where supply exceeds demand in the model. They do not yet say which problem the canton should solve, or whether on-demand shuttles are the right answer.

## Data and method

The analysis uses the calibrated baseline run of the eqasim scenario for the canton of Neuchâtel (Dib, Sallard & Balac, 2026). This is an agent-based MATSim model of an average weekday. It simulates a 10% sample of residents, and every result below is multiplied by 10 to full scale. We validated this run against the Swiss Mobility and Transport Microcensus 2015 in Task 2.

The model records every public transport leg: which vehicle run the traveller took, and at which stops they boarded and alighted. The 10% sample contains 11,698 such legs, and all of them match a run in the timetable. Adding the legs up per run and per line gives the measures below.

| Measure | Definition |
| --- | --- |
| Departures | Runs per weekday, both directions together |
| Vehicle-km, vehicle-hours | Length and scheduled duration of all runs; vehicle-hours are the best proxy for operating cost |
| Boardings | Passengers getting on, per weekday |
| Passenger-km | Distance travelled by all passengers on the line |
| Average passengers on board | Passenger-km divided by vehicle-km: how many people sit in the vehicle on an average kilometre |
| Section load | Passengers per day between two consecutive stops; the busiest section shows the line's core demand |

A line is called **weak** here if it has fewer than 4 passengers on board on average over the day. Below that, everyone on board would fit into one car-sized vehicle; a standard bus in the model has 70 places. The threshold is a screening rule for this study, not an official standard.

The screening covers the 45 bus and funicular lines with at least 10 departures a day. Eleven lines with fewer runs (school runs, night buses, single trips) are left out. Rail lines are also left out: they belong to the national and regional rail network, which this study does not change. The seven lake ferries carry almost no one on a simulated weekday, because their demand is leisure and tourist travel.

## The network at a glance

Bus demand is concentrated on a few lines. The ten busiest lines carry 67% of all boardings on 51% of the vehicle-km. Line 101 alone, which crosses Neuchâtel from Cormondrèche to Marin, carries 17,160 boardings a day, one in five.

At the other end, the 15 weak lines account for 37% of departures and 18% of vehicle-hours. They carry 8% of boardings and 3% of passenger-km. Their passengers ride short distances, so their share of passenger-km is even smaller than their share of boardings.

| Lines | Number | Departures per day | Vehicle-hours per day | Boardings per day | Passenger-km per day | Average on board |
| --- | --- | --- | --- | --- | --- | --- |
| Weak (under 4 on board) | 15 | 1,523 (37%) | 191 (18%) | 6,780 (8%) | 9,467 (3%) | 2.4 |
| All other lines | 30 | 2,561 (63%) | 889 (82%) | 80,490 (92%) | 338,100 (97%) | 15.0 |
| All bus and funicular lines | 45 | 4,084 | 1,080 | 87,270 | 347,567 | 13.1 |

For scale: rail carries 28,950 boardings a day in the same model, a third as many as the buses, but more passenger-km (362,449), because train trips are longer.

## Frequent but empty

Most of the weak lines' operating hours go to frequent town lines, not to rare rural runs. The six weak town lines use 99 of the weak lines' 191 vehicle-hours a day; the six rural feeders use 25. Line 108 alone runs 196 times a day with 1.5 people on board on average.

![Departures per weekday against average passengers on board for each bus line](figures/scatter_frequency_occupancy.png)

Each dot is one bus line, coloured by area; the shaded band marks fewer than 4 passengers on board. The funiculars are not shown. For comparison, the strongest lines (101, 120, 422, 612) carry about 20 people on board on average, and the regional line 133 about 40.

## Where the weak lines are

The weak lines cluster in three kinds of place: the hillside neighbourhoods of Neuchâtel, the town of Le Locle, and small rural branches on the lake shore and in the Jura valleys. In the map, weak lines are orange, all other bus lines blue, rail grey.

![Map of the canton of Neuchâtel with weak bus lines in orange, other bus lines in blue and rail in grey, with zooms on Neuchâtel and on La Chaux-de-Fonds and Le Locle](figures/map_occupancy.png)

| Line | Route | Area | Boardings per day | Busiest section (passengers per day) |
| --- | --- | --- | --- | --- |
| 108 | Place Pury – Temple des Valangines | Neuchâtel | 750 | 520 |
| 106 | Place Pury – Vallon de l'Ermitage | Neuchâtel | 630 | 440 |
| 121 | Place Pury – Piscines | Neuchâtel | 480 | 210 |
| 110 (funicular) | Gare – Université | Neuchâtel | 960 | 960 |
| 111 (funicular) | La Coudre – Chaumont | Neuchâtel | 30 | 30 |
| 342 | Gare – Communal | Le Locle | 930 | 280 |
| 341 | Gare – Château des Monts | Le Locle | 500 | 150 |
| EV (rail replacement bus) | Le Locle gare – Les Brenets gare | Le Locle and Les Brenets | 70 | 70 |
| 385 | Les Brenets, Parc des Pargots – gare | Le Locle and Les Brenets | 40 | 40 |
| 312 | Joux-Perret – Gare | La Chaux-de-Fonds | 790 | 490 |
| 613 | Boudry, Pôle Économique – Cortaillod | Lake shore | 1,390 | 800 |
| 630 | Vaumarcus gare – Gorgier-St-Aubin gare | Lake shore | 60 | 40 |
| 526 | Le Landeron, Vieille-Ville – gare | Lake shore | 10 | 10 |
| 392 | Buttes gare – La Côte-aux-Fées | Val-de-Travers | 80 | 80 |
| 382 | Les Bayards – La Brévine | Val-de-Travers and La Brévine | 60 | 40 |

Several town lines have a busy core and an empty tail. Line 108 carries 520 passengers a day on its busiest section but 60 on the weakest section most of its runs serve. Lines 106 and 312 drop from 440 and 490 to 10. Such lines could be shortened with the tail served on demand, instead of being replaced as a whole.

One simulated passenger counts as 10 at full scale. Values of 10 to 40 a day therefore rest on one to four simulated people and are uncertain.

## All day, not only in the evening

The weak lines are weak through the whole day, not only in the evening. The peaks lift only 106, 342, 613 and 312 slightly above 4 on board. Lines 121 and 341 never reach 2, and 108 reaches 3 only on its few runs before 6:00.

![Average passengers on board by time of day for the 20 lines with the fewest passengers on board](figures/heatmap_period_occupancy.png)

An on-demand service only in the evening would therefore leave most of the empty runs in place. Periods with only a few departures, such as 342 before 6:00 with a single run, rest on very few simulated passengers.

## What this shows and what it does not

Low occupancy is a symptom, not yet a problem. It becomes one only against a goal. If the goal is lower cost per passenger, 108, 121 and 341 are clear candidates. If the goal is access, a nearly empty bus up a steep hill may be doing its job: it gives older residents and people without a car a way into town.

The screening has four limits:

- **Demand on short trips is likely underestimated.** In Task 2 the model gave public transport about 4 percentage points less share than the Microcensus for trips of 1 to 5 km. Town lines live on such trips, so they are probably busier in reality.
- **Only a weekday is simulated.** Leisure lines such as the Chaumont funicular and the ferries carry their passengers at weekends and in summer.
- **There are no cost or revenue data.** Vehicle-hours stand in for operating cost; the model knows nothing about subsidies, fares collected or vehicle types.
- **Only existing lines are examined.** The screening finds service with too few passengers. It does not find the opposite: places or trips that public transport serves badly or not at all.

## Open questions

- Which problem do the canton and the towns want solved: the cost of nearly empty buses, poor access in some neighbourhoods, or thin service outside the peaks?
- Do real ridership counts for the candidate lines confirm the simulated loads?
- Which form fits each candidate: full replacement by on-demand shuttles, a fixed line in the peaks with on-demand service between them, or a shortened line with the tail served on demand?
- Should the policy runs start from the calibrated baseline outputs, with calibration switched off? This is to be confirmed with the course team.
