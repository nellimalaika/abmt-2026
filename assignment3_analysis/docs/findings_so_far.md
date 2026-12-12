# Public transport in the canton of Neuchâtel: findings so far

ABMT 2026, Group 1 (Hatim Abdel Ghaffar, Nelli Reiff) · 6 December 2026

This paper combines the two working papers [preliminary_findings.md](preliminary_findings.md) (Part 1) and [gap_analysis.md](gap_analysis.md) (Part 2). The same text, with interactive charts, is in the team's claude.ai doc.

## Summary

Public transport in the canton of Neuchâtel has too much service in some places and too little in others. Frequent town buses run nearly empty during the day, while villages and evenings lack usable service.

**Too much: frequent but empty town lines.** 15 of the 45 regular bus and funicular lines carry fewer than 4 passengers on board on average. They use 18% of all bus and funicular vehicle-hours but carry 3% of the passenger-kilometres. More than half of their vehicle-hours go to six town lines that run 70 to 200 times a day, and the weak lines are weak at every time of day.

**Too little at home: villages without usable service.** 16,540 residents, 12% of the canton's simulated residents, live where public transport has no quality class in the official ARE layer for the 2026 timetable: no stop with at least hourly service within reach. 92% of them live in villages and hamlets of under 5,000 residents, mainly in the Entre-deux-Lacs, the Béroche, the Val-de-Travers and Les Brenets.

**Too little in the evening: no connection after 20:00.** During the day, 4% of trips find no public transport connection. Between 20:00 and 24:00 the share is 28%, and most of these trips start or end in the towns. Le Locle is the clearest case: its town lines 341 and 342 run more than 150 times a day with 1.4 and 3.3 passengers on board, and their last runs leave at 20:30 and 20:44.

Two areas show all three findings at once: Le Locle with Les Brenets, and the Entre-deux-Lacs around Le Landeron. The next decision is which problem the project addresses: rural access, evening service, or both, paid for by moving operating hours away from the empty town runs.

## Goal and approach

The project will recommend to the canton and its communes whether, where and how on-demand shuttles should replace or complement public transport lines. The readers decide on real money and real service, so every proposal has to be affordable and defensible.

The work runs from goal to problem to means. The means, on-demand shuttles, is set by the course topic. The problem has to be chosen first, because it decides the study area, the service design and how success is measured.

Two questions have been answered so far, both with the course's baseline simulation and without new simulation runs:

1. **Where does supply exceed demand?** A screening of every bus and funicular line by passengers on board (Part 1).
2. **Where does demand meet little or no supply?** A gap analysis of homes and trips that public transport serves badly or not at all (Part 2).

The on-demand service itself will be simulated once the problem is chosen.

## Data, model and checks

All results come from the calibrated baseline run of the eqasim scenario for the canton of Neuchâtel (Dib, Sallard & Balac, 2026). It is an agent-based MATSim model of an average weekday with the 2026 timetable. It simulates a 10% sample of residents, and every figure below is multiplied by 10 to full scale. In Task 2 we validated it against the Swiss Mobility and Transport Microcensus 2015.

- **Part 1** adds up the 11,698 simulated public transport legs of the sample per vehicle run and per line.
- **Part 2** looks up the official quality class (ARE, 2026 timetable) at the homes of 142,370 simulated residents. It also routes all 299,100 weekday trips of at least 1 km within the canton by public transport and by car, with the model's own routers.

**What is real and what is simulated.** The timetable is the real 2026 timetable, and the quality classes are the official ones that the Federal Office for Spatial Development (ARE) publishes for that timetable. Where people live, when and where they travel, and how full the buses are come from the simulation, because no real data at that level of detail are available to us. Real passenger counts per line would be the next check for Part 1.

The scenario combines data from different years:

| Part of the analysis | Year | Source |
| --- | --- | --- |
| Public transport timetable | 2026 | Timetable of the scenario (line identifiers end in "j26"); it reproduces the official 2026 quality classes |
| Quality classes in Part 2a | 2026 | ARE, official ÖV-Güteklassen, edition 2026 |
| Residents: home, age, household | 2023 | Federal population register (STATPOP 2023), according to the eqasim Switzerland documentation |
| Daily schedules and travel behaviour | 2015 | Swiss Mobility and Transport Microcensus 2015 |
| Road network | Not documented | OpenStreetMap, calibrated against traffic counts |
| Simulation software | 2025 | eqasim 2.0 on MATSim 2025 |

Only the travel behaviour is old: changes since 2015, such as more work from home and e-bikes, are not in the model. This affects how many people travel more than the difference between today's network and a changed one, because both runs use the same behaviour. Comparisons between scenarios are therefore more reliable than absolute passenger numbers.

The model reproduces the official classes. Computed from the model's timetable with the ARE method, the classes give the same shares of residents within about 4 percentage points:

| Residents by class | A | B | C | D | No class |
| --- | --- | --- | --- | --- | --- |
| Official ARE layer, 2026 timetable (used) | 8.7% | 37.0% | 18.8% | 23.8% | 11.6% |
| Computed from the model timetable (check) | 12.5% | 34.0% | 20.4% | 22.0% | 11.1% |

At the 623 stops found in both data sets, 87% have the same stop category, 12% are one category better in the model and 1% worse.

The routers reproduce the simulation. For trips made by car in the simulation, the simulated time is 1.13 times the router's free-flow time (median); the difference is congestion and intersection delays. For trips made by public transport the factor is 1.03.

## Part 1: bus lines with too few passengers

15 of the 45 regular bus and funicular lines carry fewer than 4 passengers on board on average over the day. They take 18% of the vehicle-hours and carry 3% of the passenger-kilometres.

A line counts as **weak** below 4 passengers on board on average: everyone on board would then fit into one car-sized vehicle, while a standard bus in the model has 70 places. The screening covers the bus and funicular lines with at least 10 departures a day. Rail is left out because it belongs to the national and regional network; the seven lake ferries carry almost no one on a simulated weekday.

| Lines | Number | Departures per day | Vehicle-hours per day | Boardings per day | Passenger-km per day | Average on board |
| --- | --- | --- | --- | --- | --- | --- |
| Weak (under 4 on board) | 15 | 1,523 (37%) | 191 (18%) | 6,780 (8%) | 9,467 (3%) | 2.4 |
| All other lines | 30 | 2,561 (63%) | 889 (82%) | 80,490 (92%) | 338,100 (97%) | 15.0 |
| All bus and funicular lines | 45 | 4,084 | 1,080 | 87,270 | 347,567 | 13.1 |

Demand is concentrated on a few lines. The ten busiest carry 67% of all boardings on 51% of the vehicle-km, and line 101 (Cormondrèche – Marin) alone carries 17,160 boardings a day.

### Frequent but empty

Most of the weak lines' operating hours go to frequent town lines, not to rare rural runs. The six weak town lines use 99 of the weak lines' 191 vehicle-hours a day; the six rural feeders use 25. Line 108 alone runs 196 times a day with 1.5 people on board.

![Departures per weekday against average passengers on board for each bus line](figures/scatter_frequency_occupancy.png)

*Baseline simulation of an average weekday, 10% sample scaled to full size · bus lines with at least 10 departures a day; the funiculars are not shown in this figure*

### Where the weak lines are

The weak lines cluster in three kinds of place: the hillside neighbourhoods of Neuchâtel, the town of Le Locle, and small rural branches on the lake shore and in the Jura valleys.

![Map of the canton of Neuchâtel with every bus and funicular line drawn by its average number of passengers on board; the weak lines are highlighted in Neuchâtel, Le Locle, La Chaux-de-Fonds, on the lake shore and in the Jura valleys.](figures/map_occupancy.png)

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
| 385 | Les Brenets, Parc des Pargots – gare | Les Brenets | 40 | 40 |
| 312 | Joux-Perret – Gare | La Chaux-de-Fonds | 790 | 490 |
| 613 | Boudry, Pôle Économique – Cortaillod | Lake shore | 1,390 | 800 |
| 630 | Vaumarcus gare – Gorgier-St-Aubin gare | Lake shore | 60 | 40 |
| 526 | Le Landeron, Vieille-Ville – gare | Lake shore | 10 | 10 |
| 392 | Buttes gare – La Côte-aux-Fées | Val-de-Travers | 80 | 80 |
| 382 | Les Bayards – La Brévine | Val-de-Travers and La Brévine | 60 | 40 |

Several town lines have a busy core and an empty tail. Line 108 carries 520 passengers a day on its busiest section but 60 on the weakest section most of its runs serve; lines 106 and 312 drop from 440 and 490 to 10. Such lines could be shortened, with the tail served on demand.

### Weak all day

The weak lines are weak through the whole day. Only 106, 342, 613 and 312 rise slightly above 4 in the peaks, and 121 and 341 never reach 2. An on-demand service only in the evening would leave most of the empty runs in place.

![Average passengers on board by time of day for the weak lines and the next five lines](figures/heatmap_period_occupancy.png)

*Baseline simulation, 10% sample scaled to full size · the 15 weak lines and the next five lines by passengers on board*

## Part 2a: homes without a quality class

16,540 residents, 12% of the canton's simulated residents, live where public transport has no quality class: no stop near their home is served at least hourly between 06:00 and 20:00, or the nearest such stop is too far away for its service level. Another 33,940 residents (24%) live in class D, the lowest class.

The classes are the official ones that ARE publishes for the 2026 timetable (method ARE 2022); the simulated residents' homes are placed on them. Distance matters as much as frequency: a bus stop served every 20 to 60 minutes gives class D within 300 m and no class beyond; a station with a train every 20 to 40 minutes gives class C within 300 m and class D up to 500 m.

Results are summed by **settlement**: homes less than 400 m apart form one settlement, named after the stop nearest to its centre. The towns merge with their neighbours this way: "Neuchâtel" includes Peseux, Corcelles and Hauterive, and "Boudry Littorail" includes Colombier, Bôle and Cortaillod.

### A village problem

92% of the residents without a class live in settlements of under 5,000 residents. In the four towns almost everyone has a class; in the hamlets almost no one has.

| Settlement size | Settlements | Residents | Without a class | Share without a class |
| --- | --- | --- | --- | --- |
| 5,000 residents or more | 4 | 96,700 | 1,270 | 1% |
| 100 to 5,000 residents | 49 | 40,970 | 11,280 | 28% |
| Under 100 residents | 171 | 4,700 | 3,990 | 85% |
| All | 224 | 142,370 | 16,540 | 12% |

### Where they live

The largest groups are in the Entre-deux-Lacs (Le Landeron, Cressier, Cornaux, Lignières, Wavre), in the Béroche (Bevaix, Fresens, Gorgier-St-Aubin), in the Val-de-Travers (Fleurier), in Les Brenets and in Rochefort.

![Two maps of the canton. Left: settlements as grey circles sized by residents, with an orange circle for the residents whose home has no official quality class. Right: settlements coloured by the share of their evening trips without a public transport connection.](figures/map_gaps.png)

The left map shows Part 2a, the right map Part 2b. Settlements under 30 residents are not shown, and their centres are rounded to 100 m.

| Settlement | Residents | Without a class | Class D | Bus lines nearby |
| --- | --- | --- | --- | --- |
| Le Landeron | 3,750 | 1,520 (41%) | 31% | 131, 133, 151, 527, 526* |
| Fleurier | 3,000 | 1,000 (33%) | 44% | 154, 383, 590, 591 |
| Bevaix | 2,720 | 950 (35%) | 65% | 152, 612 |
| Cressier | 1,640 | 720 (44%) | 28% | 133, 151 |
| Lignières | 660 | 660 (100%) | 0% | 131 |
| Cornaux | 1,360 | 650 (48%) | 35% | 133, 151 |
| Wavre | 450 | 450 (100%) | 0% | 133, 151 |
| Les Brenets | 600 | 410 (68%) | 32% | EV*, 385* |
| Fresens | 280 | 280 (100%) | 0% | 640 |
| Rochefort | 570 | 250 (44%) | 56% | 120, 154, 155, 380, 424 |
| Gorgier-St-Aubin | 3,080 | 250 (8%) | 70% | 152, 612, 640, 630* |
| 171 hamlets under 100 residents | 4,700 | 3,990 (85%) | 15% |  |

Residents are scaled to full size and rounded to tens. Lines marked * are weak lines from Part 1. The table lists the settlements with at least 250 residents without a class, except Neuchâtel (840 of 51,040 residents). Smaller places where no resident has a class include Montalchez (230 residents), Thielle (220), La Côte-aux-Fées (210) and Enges (190). With the classes computed from the model timetable, the list is the same except for Rochefort, where the model finds a class for almost every home.

Most of these places have buses, but the buses run less than hourly. In the 2026 timetable, line 131 runs 29 times a day in both directions together, so the stops of Lignières are served every 67 to 140 minutes in each direction between 06:00 and 20:00; those of Fresens every 129 minutes. In Le Landeron, Cressier and Cornaux there are 23 trains per direction between 06:00 and 20:00, one every 37 minutes. That gives the stations a class only within 500 m, and the outer parts of the villages are farther away.

## Part 2b: trips without a connection

During the day, public transport offers a connection for almost every trip: 4% of trips between 06:00 and 20:00 have none. After 20:00 the share rises to 28%, or 5,700 of 20,600 trips.

For every simulated trip of at least 1 km with both ends in the canton (299,100 trips on a weekday), eqasim's routing tools compute the door-to-door time by public transport and by car at the simulated departure time. A trip has **no connection** when the router finds no public transport connection at that time, or when the first departure is more than 60 minutes away. Trips to and from the canton border, which stand for travel outside the canton, are left out.

![Share of trips without a public transport connection by departure hour](figures/no_connection_by_hour.png)

*Baseline simulation of an average weekday, 10% sample scaled to full size · 299,100 trips of at least 1 km with both ends in the canton*

Trips made by car in the simulation lack a connection more often than trips made by public transport: 8.0% against 1.2%. This holds at every time of day (5% against 1% between 06:00 and 20:00, 38% against 4% after 20:00), so it is about places as well as hours. In the model, people choose public transport where and when it offers a connection, and make the other trips by car. Those 15,430 car trips a day without a connection are the trips an on-demand service could win; looking only at today's public transport users would miss them.

### Most evening gaps are in the towns

| Settlement | Residents | Evening trips starting or ending there | Without a connection | Bus lines nearby |
| --- | --- | --- | --- | --- |
| Neuchâtel | 51,040 | 16,180 | 14% | 101 to 155, 380, 421, 422, 450, 612; weak: 106, 108, 110, 111, 121, 613 |
| La Chaux-de-Fonds | 29,380 | 6,270 | 28% | 301 to 311, 352 to 354, 360, 361, 371, 450; weak: 312 |
| Le Locle | 7,510 | 1,690 | 49% | 360, 361, 380, 381, 450; weak: EV, 341, 342 |
| Boudry Littorail | 8,770 | 2,290 | 26% | 152, 155, 612; weak: 613 |
| Le Landeron | 3,750 | 830 | 64% | 131, 133, 151, 527; weak: 526 |
| Gorgier-St-Aubin | 3,080 | 930 | 30% | 152, 612, 640; weak: 630 |
| Fleurier | 3,000 | 610 | 46% | 154, 383, 590, 591 |
| Cressier | 1,640 | 410 | 49% | 133, 151 |

Evening means 20:00 to 24:00. Settlements with fewer than 100 evening trips are not shown; Lignières, for example, has 90% of 100.

Neuchâtel has the most evening trips without a connection in absolute numbers, about 2,300. The shares are highest in Le Landeron (64%), Le Locle and Cressier (49% each) and Fleurier (46%).

The timetable explains Le Locle. Its town lines 341 and 342 run 155 and 163 times a day with 1.4 and 3.3 passengers on board on average, and their last runs start at 20:30 and 20:44. The last runs of lines 360 and 361 between Le Locle and La Chaux-de-Fonds start at 20:54 and 19:13. La Chaux-de-Fonds does it differently: it replaces its daytime town lines with three evening lines (352 to 354, from 20:32 to 23:46), which carry 11.8, 8.9 and 6.9 passengers on board on average, more than most of its daytime lines.

### Slow everywhere compared with the car

For trips with a connection, public transport takes 3.5 times as long as the car for the median trip, and 2.6 times without the wait for the first departure. The trips that people make by public transport today have a median ratio of 3.1, and 85% of them take more than twice as long as by car. Places differ in degree: the median ratio is about 3 in Neuchâtel and 7 to 8 in Lignières, Montalchez and Wavre.

The work plan defined badly served trips as those taking more than twice as long as by car. That rule applies to 88% of trips with a connection, so it cannot single out places. It was replaced by the two measures above: no quality class at home, and no connection at the time of the trip. The ratio remains useful as context and as a limit for the project (see the options below).

## How the two parts connect

The weak lines and the gaps meet in two areas: Le Locle with Les Brenets, and the Entre-deux-Lacs around Le Landeron. In Neuchâtel they do not meet: its weak lines run in a city that is well served.

| Weak lines | Place | What Part 2 finds there |
| --- | --- | --- |
| 341, 342 | Le Locle | 49% of evening trips without a connection; the last town buses start at 20:30 and 20:44 |
| EV, 385 | Les Brenets | 68% of residents without a class; 45% of evening trips without a connection |
| 526 | Le Landeron | 41% of residents without a class; 64% of evening trips without a connection |
| 630 | Vaumarcus, Gorgier-St-Aubin | 30% of Gorgier-St-Aubin's evening trips without a connection |
| 392 | Buttes, La Côte-aux-Fées | No resident of La Côte-aux-Fées has a class (210 residents) |
| 613 | Boudry, Cortaillod | 26% of evening trips in Boudry Littorail without a connection |
| 312 | La Chaux-de-Fonds | 28% of evening trips without a connection; the evening lines 352 to 354 already exist |
| 106, 108, 121, 110, 111 | Neuchâtel | Well served: 2% of residents without a class, 14% of evening trips without a connection, the lowest share of the towns |
| 382 | Les Bayards, La Brévine | Small villages, not analysed separately |

### Two areas where the findings come together

1. **Le Locle with Les Brenets.** Four weak lines (341, 342, EV, 385), the highest evening share of the towns (49%), and Les Brenets with 68% of its residents without a class. The town buses run more than 150 times a day almost empty and stop before 21:00.
2. **Entre-deux-Lacs around Le Landeron.** One weak line (526), the highest evening shares of all settlements shown (64% in Le Landeron, 49% in Cressier), and the largest group of residents without a class: about 4,200 in Le Landeron, Cressier, Cornaux, Lignières, Wavre and Thielle together.

### The operating hours that could be moved

The 15 weak lines use 191 vehicle-hours a day. The six weak town lines account for 99 of them, the six rural feeders for 25. These hours are what a reallocation can draw on: an hour of a nearly empty bus could become an hour of an on-demand vehicle where people have no service today. Costs per hour differ between a standard bus and a small on-demand vehicle; the analysis has no cost data yet.

## Options for the problem definition

Three problem definitions follow from the findings. Each moves operating hours from nearly empty buses to places or times without service, on the condition that no one loses more than a fixed amount of travel time.

|  | A: Rural access | B: Evening service in the towns | C: Both, in one area |
| --- | --- | --- | --- |
| Problem | 16,540 residents have no quality class, 92% of them in villages under 5,000 residents | 28% of evening trips have no connection, most of them in the towns | Weak lines, homes without a class and evening gaps in the same place |
| Who would gain | Residents of Lignières, Wavre, Fresens, Montalchez, Les Brenets, the outer parts of Le Landeron, Cressier and Cornaux, and the hamlets | Evening travellers in Le Locle, Le Landeron, Cressier, Fleurier and La Chaux-de-Fonds | Le Locle with Les Brenets, or the Entre-deux-Lacs |
| Strength of the evidence | Strong: official ARE classes for the 2026 timetable; only the homes come from the model | Strong pattern (28% in the evening against 4% by day), but it depends on the model's evening demand | As for A and B, in a smaller area |
| Why on demand fits | Demand is thin and spread out; a bus every one to two hours could become a service available at any time within its operating hours | Few trips per hour; late fixed-route buses would run as empty as the daytime ones | A small fleet can serve the empty daytime runs, the village and the evening together |
| Operating hours to draw on | Rural feeders (25 vehicle-hours a day), e.g. 526, 630, 392, 382 | Town lines, e.g. 341 and 342 in Le Locle, 108, 121 and 106 in Neuchâtel | The weak lines of that area |
| Main risk | Few simulated people per village (one stands for ten), so village results are uncertain; long on-demand trips are expensive | Evening demand is a model result for an average weekday only; weekends are not covered | Results hold for one area and do not transfer directly to the rest of the canton |

Funding sets a limit on moving hours between lines. Regional lines (regionaler Personenverkehr) are co-funded by the Confederation and the canton; local town lines (Ortsverkehr) by the canton and the communes. Savings on town lines therefore cannot simply pay for regional service. A proposal is easiest to defend when the savings and the new service fall under the same funding.

**Suggestion.** Option C in Le Locle with Les Brenets is the most compact case: four weak lines, the largest evening gap of the towns and a village where most residents have no class, all within a few kilometres. That keeps the simulation area small and the proposal concrete for the decision-makers. The Entre-deux-Lacs is the alternative if the project should focus on homes without a class.

Still to decide, whichever option is chosen:

- the study area and the lines to change or remove;
- the travel-time condition, i.e. how much longer any single trip may become;
- operating hours, fleet size and fare of the on-demand service.

## Limits

- **Low occupancy is a symptom, not yet a problem.** A nearly empty bus up a steep hill may give older residents and people without a car their only way into town. This is why any proposal needs the travel-time condition.
- **Demand comes from the model.** Passengers on board, trips and evening travel are simulated; no real counts or trip data were available. Real passenger counts for the candidate lines would be the most useful check.
- **The model underestimates short public transport trips.** In Task 2 it gave public transport about 4 percentage points less share than the Microcensus for trips of 1 to 5 km. Town lines live on such trips, so they are probably busier in reality.
- **Homes come from the model.** The quality classes are official, but the homes are those of the simulated residents. The population grid of the Federal Statistical Office (residents per hectare) would replace them with real counts.
- **Only an average weekday is simulated.** Weekend, holiday and summer travel, which the Chaumont funicular and the ferries live on, is not covered, and neither are weekend evening gaps.
- **Small places rest on few simulated people.** One simulated resident stands for ten real ones, so values for settlements of a few hundred residents are uncertain. Trip shares are shown only for settlements with at least 100 trip ends.
- **Distances are straight lines and ignore slopes**, as in the ARE method. In the hillside parts of Neuchâtel and Le Locle the real walk to a stop is longer.
- **"No connection" includes some short trips where the router prefers walking** to any public transport. This affects mainly daytime trips of a few kilometres; the evening pattern is far too strong to come from it.
- **There are no cost or revenue data.** Vehicle-hours stand in for operating cost; the model knows nothing about subsidies, fares collected or vehicle types.

## Definitions

| Term | Meaning in this paper |
| --- | --- |
| Departures | Runs per weekday, both directions together |
| Vehicle-hours | Scheduled duration of all runs of a line; the best available stand-in for operating cost |
| Boardings | Passengers getting on, per weekday |
| Passenger-km | Distance travelled by all passengers on the line |
| Average on board | Passenger-km divided by vehicle-km: how many people sit in the vehicle on an average kilometre |
| Weak line | A bus or funicular line with fewer than 4 passengers on board on average over the day; a screening rule for this study, not an official standard |
| Section load | Passengers per day between two consecutive stops; the busiest section shows the line's core demand |
| Stop category | I (best) to V, from the mode and the interval between departures from 06:00 to 20:00 (table below); none if served less than hourly |
| Quality class | A (very good) to D (low), from the best stop within 1 km and the distance to it (table below); no class if no stop qualifies |
| Resident | A simulated person whose day starts at home inside the canton; 142,400 at full scale |
| Settlement | Homes less than 400 m apart, named after the stop nearest to the centre |
| Trip set | The 299,100 simulated trips of at least 1 km with both ends in the canton, without trips to and from the canton border |
| No connection | The router finds no public transport connection at the departure time, or the first departure is more than 60 minutes away |
| Evening | 20:00 to 24:00 |

Stop categories (ARE 2022). Rail hubs are taken from the official ARE stop layer.

| Interval between departures | Rail hub | Other rail stop | Bus, tram, ferry | Funicular, cable car |
| --- | --- | --- | --- | --- |
| Under 5 minutes | I | I | II | V |
| 5 to under 10 minutes | I | II | III | V |
| 10 to under 20 minutes | II | III | IV | V |
| 20 to under 40 minutes | III | IV | V | V |
| 40 to 60 minutes | IV | V | V | V |

Quality classes (ARE 2022), by straight-line distance to the stop.

| Stop category | Under 300 m | 300 to 500 m | 500 to 750 m | 750 to 1,000 m |
| --- | --- | --- | --- | --- |
| I | A | A | B | C |
| II | A | B | C | D |
| III | B | C | D | none |
| IV | C | D | none | none |
| V | D | none | none | none |

## References and how to recreate the results

- ARE, Bundesamt für Raumentwicklung (2022). *ÖV-Güteklassen: Berechnungsmethodik ARE.* Grundlagenbericht, update of January 2022. Bern.
- ARE, Bundesamt für Raumentwicklung (2026). *ÖV-Güteklassen ARE*, edition 2026 (classes and stops for the 2026 timetable). data.geo.admin.ch, collection ch.are.gueteklassen_oev, item gueteklassen_oev_2026.
- BFS and ARE (2017). *Verkehrsverhalten der Bevölkerung. Ergebnisse des Mikrozensus Mobilität und Verkehr 2015.* Neuchâtel and Bern. Used for the Task 2 validation.
- Bundesgesetz über die Personenbeförderung (PBG, SR 745.1) and Verordnung über die Abgeltung des regionalen Personenverkehrs (ARPV, SR 745.16): funding of regional and local lines.
- The baseline scenario is the eqasim model of the canton of Neuchâtel provided by the course (Dib, Sallard & Balac, 2026).

All results can be recreated from the team repository (abmt-2026), folder assignment3_analysis. Its README lists the commands.

| Step | Scripts | Working paper |
| --- | --- | --- |
| Part 1: line screening | line_evaluation.py, line_evaluation_plots.py | docs/preliminary_findings.md |
| Part 2: quality classes, routing, settlements, figures | service_quality.py, trip_gaps.py, gap_summary.py, gap_plots.py | docs/gap_analysis.md |

The scripts read the baseline outputs (network, timetable, public transport legs, trips and activities) without the person column. Routing uses eqasim's batch routers and needs Java 21. Tables stay out of the repository; the figures show line and settlement totals only.
