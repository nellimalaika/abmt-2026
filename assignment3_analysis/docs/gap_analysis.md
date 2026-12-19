# Where public transport serves people badly in the canton of Neuchâtel

ABMT 2026, Group 1 (Hatim Abdel Ghaffar, Nelli Reiff) · Working paper 2 · 6 December 2026

The first working paper ([preliminary_findings.md](preliminary_findings.md)) looked at existing lines and found service with too few passengers. This paper looks at the opposite: places and trips that public transport serves badly or not at all. The figures are made by [`gap_plots.py`](../gap_plots.py); the [analysis README](../README.md) shows how to recreate all results.

## Summary

**Homes.** 16,540 residents, 12% of the canton's simulated residents, live where public transport has no quality class in the official ARE layer for the 2026 timetable: no stop with at least hourly service within reach. 92% of them live in villages and hamlets of under 5,000 residents. The largest groups are in the Entre-deux-Lacs (Lignières, Enges, Wavre and Thielle entirely; Le Landeron, Cressier and Cornaux in part), in the Béroche (Fresens, Montalchez), in the Val-de-Travers (La Côte-aux-Fées, the edges of Fleurier), in Les Brenets, and in 171 hamlets with 4,000 residents between them.

**Trips.** During the day, public transport offers a connection for almost every trip: 4% of trips between 06:00 and 20:00 have none. After 20:00 the share rises to 28%. Most evening trips without a connection start or end in the towns, not in the villages: Le Locle (49% of its evening trips), La Chaux-de-Fonds (28%) and Neuchâtel (14%). Le Locle's two town lines, 341 and 342, run more than 150 times a day with 1.4 and 3.3 passengers on board, and their last runs start at 20:30 and 20:44.

**Travel time.** In the model, public transport takes 3.5 times as long as the car for the median trip, also for the trips people make by public transport today. The work plan's rule "badly served = more than twice the car time" applies to 88% of trips and therefore does not single out places. This paper uses the ratio as context only.

The two kinds of gap point to two different problems: rural places with less than hourly service, and evenings without service in the towns. Both are candidates for the problem definition of the project.

## Two views and their definitions

### Place view: public transport quality classes

The quality classes (ÖV-Güteklassen) are the federal standard for how well a place is served by public transport. They are used in spatial planning and in the agglomeration programmes. The Federal Office for Spatial Development (ARE) publishes them every year from the real timetable; this paper uses the 2026 edition, which matches the model's 2026 timetable. As a check, we also compute them from the model's own timetable with the ARE method (ARE 2022):

1. **Departures per stop.** All departures between 06:00 and 20:00 on the simulated weekday are counted at each stop (all platforms together), separately for rail, for bus, tram and ferry, and for funiculars. The count is halved because departures in both directions are counted; for a line that leaves the stop in one direction only (a terminus or a one-way loop) it is not halved. The interval is 840 minutes divided by the departures per direction.
2. **Stop category** (I best to V) from the mode and the interval. A rail stop served every 10 to 19 minutes is category III, a bus stop with that interval category IV. Rail hubs rank one category higher; they are taken from the official ARE stop layer. A stop served less often than hourly gets no category.
3. **Quality class** of a place, from the best stop within 1 km straight-line distance:

| Stop category | under 300 m | 300 to 500 m | 500 to 750 m | 750 to 1,000 m |
| --- | --- | --- | --- | --- |
| I | A | A | B | C |
| II | A | B | C | D |
| III | B | C | D | none |
| IV | C | D | none | none |
| V | D | none | none | none |

A is very good service, D low service. **No class** means that no stop within reach is served at least hourly, or that the nearest such stop is too far away for its service level.

The classes are assigned to the home of every simulated resident (the place where their simulated day starts, inside the canton: 142,370 people at full scale) and to every other activity location.

The eqasim scenario computes quality classes itself, for its mode choice model. That implementation gives category V to every stop, however rarely it is served, so it reports only 6% of residents without a class instead of 11%. It cannot show the places this paper is looking for, and we do not use it.

### Trip view: trips without a connection

For every simulated trip of at least 1 km with both ends in the canton (299,100 trips on a weekday), the batch routers of eqasim compute the door-to-door time by public transport and by car, at the simulated departure time, with the model's network, timetable and routing settings. Trips between home and the canton border, which stand for travel outside the canton, are left out.

- **Public transport time:** walk to the first stop, wait for the first departure, ride, transfers, walk from the last stop.
- **Car time:** driving at free-flow speed on the calibrated network, plus the walk to and from the road. The model adds no parking time for cars.
- **No connection:** the router finds no public transport connection at that departure time, or the first departure is more than 60 minutes away.

### Settlements

Results are summed by settlement: homes less than 400 m apart belong to one settlement, named after the stop nearest to its centre. The towns merge with their neighbours this way: "Neuchâtel" includes Peseux, Corcelles and Hauterive, and "Boudry Littorail" includes Colombier, Bôle and Cortaillod. Trip ends count for the settlement of the nearest home within 400 m. Settlements under 100 residents are summed in one row of the tables, and settlements under 30 residents are not shown on the maps.

## Checks

**Model timetable against the official classes.** Computed from the model's timetable, the classes give the same shares of residents as the official 2026 layer within about 4 percentage points:

| Residents by class | A | B | C | D | No class |
| --- | --- | --- | --- | --- | --- |
| Official ARE layer, 2026 timetable (used) | 8.7% | 37.0% | 18.8% | 23.8% | 11.6% |
| Computed from the model timetable (check) | 12.5% | 34.0% | 20.4% | 22.0% | 11.1% |
| eqasim's built-in classes (not used) | 9.5% | 41.7% | 16.6% | 26.0% | 6.2% |

At the 623 stops found in both data sets, 87% have the same category, 12% are one category better in the model and 1% are worse.

**Against the simulation.** For the trips made by car in the simulation, the router's car time is close to the simulated time: the median simulated time is 1.13 times the router's, the difference being congestion and intersection delays. For trips made by public transport the factor is 1.03. The routers therefore reproduce what the simulated travellers experience.

## Homes without a quality class

![Two maps of the canton. Left: settlements as grey circles sized by residents, with an orange circle for the residents whose home has no quality class. Right: settlements coloured by the share of their evening trips without a public transport connection.](figures/map_gaps.png)

Homes without a class are a village problem. The four largest settlements, with 96,700 residents, have 1,270 residents without a class between them. The 49 settlements of 100 to 5,000 residents have 11,280, and the hamlets under 100 residents another 3,990.

| Settlement | Residents | Without a class | Class D | Evening trips without a connection | Bus lines nearby |
| --- | --- | --- | --- | --- | --- |
| Le Landeron | 3,750 | 1,520 (41%) | 31% | 64% of 830 | 131, 133, 151, 527, 526* |
| Fleurier | 3,000 | 1,000 (33%) | 44% | 46% of 610 | 154, 383, 590, 591 |
| Bevaix | 2,720 | 950 (35%) | 65% | 20% of 840 | 152, 612 |
| Cressier | 1,640 | 720 (44%) | 28% | 49% of 410 | 133, 151 |
| Lignières | 660 | 660 (100%) | 0% | 90% of 100 | 131 |
| Cornaux | 1,360 | 650 (48%) | 35% | 33% of 240 | 133, 151 |
| Wavre | 450 | 450 (100%) | 0% | too few trips | 133, 151 |
| Les Brenets | 600 | 410 (68%) | 32% | 45% of 330 | EV*, 385* |
| Fresens | 280 | 280 (100%) | 0% | too few trips | 640 |
| Rochefort | 570 | 250 (44%) | 56% | 67% of 150 | 120, 154, 155, 380, 424 |
| Gorgier-St-Aubin | 3,080 | 250 (8%) | 70% | 30% of 930 | 152, 612, 640, 630* |
| 171 hamlets under 100 residents | 4,700 | 3,990 (85%) | 15% | too few trips | |

Residents are scaled to full size and rounded to tens. Evening trips are trip ends between 20:00 and 24:00. Lines marked * are weak lines from the first working paper (under 4 passengers on board on average). The table lists the settlements with at least 250 residents without a class, except Neuchâtel (840 of 51,040 residents). Smaller places where no resident has a class include Montalchez (230 residents), Thielle (220), La Côte-aux-Fées (210) and Enges (190). With the classes computed from the model timetable, the list is the same except for Rochefort, where the model finds a class for almost every home.

Most of these places are not without buses; their buses run less than hourly. The stops of Lignières are served every 67 to 140 minutes in each direction between 06:00 and 20:00 (line 131 runs 29 times a day in both directions together), those of Fresens every 129 minutes. In Le Landeron, Cressier and Cornaux the model has 23 trains per direction between 06:00 and 20:00, one every 37 minutes. That makes the stations category IV, which gives a class only within 500 m; the outer parts of the villages are farther away.

## No connection in the evening

![Bar chart of the share of trips without a public transport connection by departure hour: 1 to 6 percent from 06:00 to 18:00, 15 percent at 19:00, 24 percent at 20:00, 29 percent at 22:00, 48 percent at 23:00 and 87 percent after midnight.](figures/no_connection_by_hour.png)

Between 06:00 and 20:00, 4% of trips have no connection. Between 20:00 and 24:00, 28% have none: 5,700 of 20,600 trips. Most of them start or end in the towns:

| Settlement | Residents | Evening trips (20 to 24 h) | Without a connection | Bus lines nearby |
| --- | --- | --- | --- | --- |
| Neuchâtel | 51,040 | 16,180 | 14% | 101 to 155, 380, 421, 422, 450, 612; weak: 106, 108, 110, 111, 121, 613 |
| La Chaux-de-Fonds | 29,380 | 6,270 | 28% | 301 to 311, 352 to 354, 360, 361, 371, 450; weak: 312 |
| Le Locle | 7,510 | 1,690 | 49% | 360, 361, 380, 381, 450; weak: EV, 341, 342 |
| Boudry Littorail | 8,770 | 2,290 | 26% | 152, 155, 612; weak: 613 |
| Le Landeron | 3,750 | 830 | 64% | 131, 133, 151, 527; weak: 526 |
| Gorgier-St-Aubin | 3,080 | 930 | 30% | 152, 612, 640; weak: 630 |
| Fleurier | 3,000 | 610 | 46% | 154, 383, 590, 591 |
| Cressier | 1,640 | 410 | 49% | 133, 151 |

The timetable shows why. In Le Locle, the town lines 341 and 342 run 155 and 163 times a day with 1.4 and 3.3 passengers on board on average; their last runs start at 20:30 and 20:44. The last runs of lines 360 and 361 between Le Locle and La Chaux-de-Fonds start at 20:54 and 19:13. La Chaux-de-Fonds replaces its daytime town lines with three evening lines (352 to 354, from 20:30 to 23:45), which carry 7 to 12 passengers on board on average, more than most of its daytime lines.

## Slow everywhere compared with the car

For trips with a connection, public transport takes 3.5 times as long as the car for the median trip, and 2.6 times without the wait for the first departure. This holds across the canton and for every mode: the trips that people make by public transport today have a median ratio of 3.1, and 85% of them take more than twice as long as by car. Places differ in degree (the median ratio is about 3 in Neuchâtel and 7 to 8 in Lignières, Montalchez and Wavre), but no threshold separates well-served from badly served places.

The work plan defined badly served trips as those taking more than twice as long as by car. Because this applies to 88% of trips, the definition was replaced by the two measures above: no quality class at home, and no connection at the time of the trip.

## What this means for the problem definition

The first paper found frequent but nearly empty town lines. This paper finds two kinds of gap that such lines could help pay for:

1. **Rural places with less than hourly service.** About 16,500 residents have no quality class, most of them in villages where a bus runs every 1 to 2 hours. An on-demand service could be available at any time within its operating hours without running empty buses on a fixed timetable.
2. **Evenings without service.** After 20:00 more than a quarter of trips have no connection, most of them in and around the towns. Le Locle is the clearest case: frequent empty buses during the day, no town bus after 20:45.

Both problems can be put to the decision-makers in the same form: move part of the operating hours of the empty town runs to a service where people currently have none, without anyone losing more than a fixed amount of travel time. Which of the two the project should address is the next decision.

## Limits

- **The classes are official, the homes are simulated.** The homes are those of the model's residents; the population grid of the Federal Statistical Office (residents per hectare) would replace them with real counts.
- **The classes use straight-line distance and ignore slopes**, as the ARE method does. In the hillside parts of Neuchâtel and Le Locle the real walk to a stop is longer.
- **The trip view depends on the model's demand.** The model under-represents short public transport trips (Task 2), and only an average weekday is simulated, so weekend and holiday gaps are not covered.
- **"No connection" includes some short trips where the router prefers walking** to any public transport. This affects mainly daytime trips of a few kilometres; the evening pattern is far too strong to come from it.
- **Small places rest on few simulated people.** One simulated resident stands for 10 real ones, so values for settlements of a few hundred residents are uncertain; the tables do not show trip shares below 100 trip ends.

## References

- ARE, Bundesamt für Raumentwicklung (2022). *ÖV-Güteklassen: Berechnungsmethodik ARE.* Grundlagenbericht, update of January 2022. Bern.
- ARE, Bundesamt für Raumentwicklung (2026). *ÖV-Güteklassen ARE*, edition 2026 (classes and stops for the 2026 timetable), data.geo.admin.ch, collection ch.are.gueteklassen_oev, item gueteklassen_oev_2026.
- The baseline scenario is the eqasim model of the canton of Neuchâtel provided by the course (Dib, Sallard & Balac, 2026).
