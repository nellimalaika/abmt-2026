# Shuttle constant: calibration runs

ABMT 2026, group 1, 10 December. This document asks which shuttle constant (`alpha_u`) brings shuttle
demand down to a chosen target rate. It also measures what the station wait and the shuttle–train
change, both newly valued, do to demand. Background: [shuttle_main_runs.md](shuttle_main_runs.md),
section 7. The main runs had about 12 times Kelheim's demand per resident.

## 1. In short

- **The two new terms cut demand by 28%.** At constant 0, valuing the station wait and the shuttle–train
  change lowers requests from 1,200 to 860 a day. The loss falls on shuttle + train trips (−43%).
- **Demand falls by a factor of e (2.7) for every −1.07 of constant.** The fitted slope is 0.93, close to
  the 1 a logit model gives when the shuttle's share is small. A straight line on a log scale fits the
  five runs as well as the counting noise allows.
- **Constant for each target** (requests a day per 1,000 residents):

  | Target | Requests a day | Constant (fit) | 90% range | Interpolated between two runs |
  |---|---|---|---|---|
  | 5 | 42 | −3.2 | −3.8 to −2.7 | (below the lowest run) |
  | **Kelheim, 9.4** | **78** | **−2.5** | **−3.0 to −2.1** | **−2.7** |
  | 20 | 168 | −1.7 | −2.0 to −1.4 | −1.6 |
  | 40 | 336 | −0.9 | −1.1 to −0.8 | −0.75 |

- **The 10% runs are noisy, and may read high.** Near Kelheim's rate a 10% run sees about 8 requests a
  day before scaling. With the main runs' setting, the 10% run had 20% more requests than the cloned
  run f6 (1,200 against 1,000), which is 1.8 times their combined counting noise. Whatever constant is
  chosen therefore needs one cloned run to confirm it, as planned.
- **Confirmed on the cloned population (10 December):** at the calibrated constants the cloned fleet
  runs give the demand the fit predicts, within 3% at −2.4 and −1.7 (main case: 10.0 per 1,000) and 10%
  above at −3.2. See [shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 3.
- **The target has Swiss support** (section 8). EBuxi in Herzogenbuchsee and Niederönz is a train
  feeder for 8,200–9,000 residents, the size of our area. It carried 9–12 passengers a day per 1,000
  residents, the same as Kelheim's 9.4. PubliCar Appenzell, a door-to-door service for a whole rural
  canton, carried 4.6 (2022). More Swiss figures, including fleet and cost figures, are in
  [shuttle_reference_services.md](shuttle_reference_services.md).
- **Decided (10 December):** about 10 per 1,000 for the main case (constant −2.4). Sensitivity cases:
  - constant 0 (the main runs) as the upper case;
  - 20 per 1,000 (constant −1.7) as a middle case;
  - possibly Appenzell's 4.6 (constant −3.2) as a low case.

  The setup stays flexible: the constant is a run option, and any target maps to a constant.

## 2. The runs

Six 10% runs, all with 6 vehicles and 60 iterations, from `jobs/piora/calibration.sh` (jar
`switzerland-c2dbac9.jar`). They ran as jobs 102081–102086, all at once on piora7 and piora8, with 12
cores each, and took 61–64 minutes each. Every iteration of every run reported no invalid shuttle
utilities.

| Run | Constant | Station wait and change valued? | Requests a day | Counting noise | Per 1,000 residents | Shuttle only | Shuttle + train |
|---|---|---|---|---|---|---|---|
| cal_c0 | 0 | yes | 863 | ±93 | 103 | 329 | 470 |
| cal_c-0.5 | −0.5 | yes | 470 | ±69 | 56 | 209 | 249 |
| cal_c-1 | −1 | yes | 238 | ±49 | 28 | 110 | 137 |
| cal_c-2 | −2 | yes | 136 | ±37 | 16 | 69 | 66 |
| cal_c-3 | −3 | yes | 65 | ±25 | 7.7 | 10 | 54 |
| cal_c0_asmain | 0 | no (main runs' setting) | 1,202 | ±110 | 143 | 294 | 822 |
| f6 (main run, cloned) | 0 | no | 1,001 | ±32 | 119 | 349 | 681 |

**Definitions** (all in the docstring of `calibration_results.py`):
- **Requests:** rides plus rejected requests, from the DRT customer statistics. They are the trips the
  agents chose.
- **Averaging and scaling:** the mean over iterations 41–60, multiplied by 10 for the 10% runs.
- **Per 1,000 residents:** divided by the 8,390 model residents of the study area, the same basis as
  the Kelheim comparison.
- **Shuttle only and shuttle + train:** from the mode statistics. A shuttle + train trip can have two
  shuttle rides, so the two columns need not add up to the requests.
- **Counting noise:** which agents end up choosing the shuttle is partly random. A run's count is
  therefore treated as a Poisson count of the sample: ± the square root of the count before scaling,
  then scaled. This is the uncertainty that matters here.
- **Rejections:** 0–4% in these runs, at most 2 a day before scaling. These are requests no vehicle
  could serve within the time limits. The fit counts requests, so they do not affect it.
- **Missing file in cal_c-2 and cal_c-3:** MATSim logged an error that it did not write the
  rejections-per-hour file. Both runs had no rejections in the last iteration, so the file had nothing
  to hold. This is not a problem with the runs.

## 3. Has demand settled?

![Requests per iteration, one line per run; iterations 41–60 shaded](../results/calibration/calibration_iterations.png)

Every run levels off by about iteration 40. Over iterations 41–60, the standard deviation of the requests
is at most 8 a day, scaled. In cal_c-0.5 they do not move at all. The averaging window therefore holds settled demand. This
small movement says nothing about how far a run would land from another run with different random
draws; that is what the counting noise is for.

## 4. What the station wait and the shuttle–train change do

Compare cal_c0 and cal_c0_asmain. Both have constant 0; only the two terms differ.

- **Requests:** 863 against 1,202 a day, −28%. The difference of 339 is 2.4 times the combined counting
  noise (±144), so it is real.
- **Shuttle + train trips:** 470 against 822, −43%. These are the trips the terms apply to.
- **Shuttle-only trips:** 329 against 294, about the same (within the noise). The terms do not touch
  them.
- **Why this size:** the change costs −0.44, as much as about 19 minutes in the vehicle. The station
  wait adds little (−0.02 per 10 minutes). The main runs' report named the missing change penalty as a
  reason for the high demand (`shuttle_main_runs.md`, section 7, reason 2). The two terms remove about a
  quarter of the demand; most of the factor of 12 remains.

## 5. Demand against the constant

![Requests per 1,000 residents against the constant, log scale, with the fit and the targets](../results/calibration/calibration_fit.png)

- **Fit:** ln(requests a day) = 6.68 + 0.934 × constant, by least squares weighted by the counting noise,
  over the five runs with both terms valued.
  - At constant 0 the line gives 800 requests a day; the run had 863.
  - A slope of 0.93 means each −0.5 of constant removes about 37% of the remaining demand.
- **How well the line fits:** the chi-square of the residuals against the counting noise is 3.2 on 3
  degrees of freedom. The points scatter around the straight line as much as the noise leads one to
  expect, and no more. The low point at −1 (28 against 37 on the line) is 1.4 times its noise.
- **Constant for a target:** (ln target − 6.68) / 0.934. This gives the table in section 1.
  - **90% range:** each run's count was drawn again 2,000 times from its Poisson distribution and the
    line refitted. The range holds the middle 90% of the resulting constants.
  - **Interpolated column:** log-linear between the two runs on either side of the target. It lies
    within the 90% range for 9.4 and 20 per 1,000. At 40 it is just outside (−0.75 against −0.78),
    because cal_c0 lies above the line.
- **Target 5 per 1,000** lies below the lowest run (7.7 at −3), so its constant is an extrapolation.

## 6. Are 10% runs a fair stand-in for the cloned runs?

- **Comparison:** cal_c0_asmain (10%) and f6 (cloned) have the same setting, constant and fleet.
  - cal_c0_asmain: 1,202 requests a day.
  - f6: 1,001.
  - Difference: +20%, which is 1.8 times their combined counting noise (±114).
- **Service quality does not explain it.** The mode choice uses the predicted shuttle wait and ride (the
  delay share of the slack, `ShuttlePredictor`), not the service the run delivers. A fleet that is large
  for a tenth of the demand therefore draws no extra riders. Rejections differ only slightly (2% against
  4%).
- **What is left is chance or a sample effect.** One pair of runs cannot tell the two apart.
  - If the 10% runs read 20% high in general, every constant in the table is about 0.2 too high; for
    Kelheim, −2.7 instead of −2.5.
  - The interpolated −2.7 lies in the same range, so the difference does not change the order of
    magnitude.
- **Confirmation:** a cloned run at the chosen constant settles both questions. At Kelheim's rate it
  sees about 78 requests a day, with noise of about ±11%, which pins the constant to about ±0.12 (one
  standard deviation). That is half the uncertainty of the 10% fit (about ±0.27; the 90% range above is
  ±0.44).
- **Result (10 December):** the cloned runs at −2.4 gave 82.5–86.2 requests a day against the fit's 85,
  so with the two terms the 10% runs do not read high
  ([shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 3). The 20% gap above was measured without
  the terms and remains unexplained.

## 7. Shuttle only against shuttle + train

From 0 to −2 the shuttle + train share of the shuttle trips stays between 49% and 59%. At −3 it reads
84%, but that rests on about 1 shuttle-only and 5 shuttle + train trips a day before scaling. The mix
near Kelheim's rate is therefore not known from these runs. The cloned confirmation run will show it.

## 8. Reference rates: Kelheim and Swiss services

A new service has no ridership of its own, so the target has to come from services that exist. These
figures were searched on 10 December 2026. "Per 1,000" means passengers a day per 1,000 residents of the
service area. The constants come from the fit in section 5. Rates below 7.7 per 1,000 lie below the
lowest run, so their constants are extrapolated.

| Service | Passengers a day | Residents | Per 1,000 | Constant (fit) | 90% range |
|---|---|---|---|---|---|
| **EBuxi, Herzogenbuchsee and Niederönz (BE)** | 80–100 | 8,200–9,000 | **8.9–12.2** | −2.5 to −2.2 | −3.1 to −1.9 |
| Kelheim (Bavaria) | 159 | about 17,000 | 9.4 | −2.5 | −3.0 to −2.1 |
| PubliCar Appenzell (AI) | 60–77 | 16,578–16,585 | 3.6–4.6 | −3.5 to −3.2 | −4.3 to −2.8 |
| Kollibri, Brugg region (AG) | about 25 | not published | below 2.5 if the area had 10,000 or more | – | – |

**EBuxi (mybuxi) in Herzogenbuchsee and Niederönz** is the closest match to our shuttle:
- **Same size:** 8,200 residents served (mobilservice case study, 2021) or about 9,000 in the two
  municipalities (EBuxi annual report 2019/20). Our study area has 8,390 model residents.
- **Same role:** a first- and last-mile feeder to train and bus, explicitly "not a commuter service".
- **Similar service:** about 18 hours a day, 365 days a year. Trips start and end at virtual stops (996
  of them for about 3,500 addresses), much like our stops within walking distance.
- **Ridership:**
  - About 80 passengers a day in early 2020, after ten months (annual report; 2,400 a month).
  - About 100 a day before the pandemic (mobilservice).
  - The two sources disagree slightly, so the table gives the range.
- **Two differences, both pointing to more demand for our shuttle:**
  - **Fare:** EBuxi charges its own fare (CHF 3, later CHF 5 a ride; 10-trip and annual cards), and
    travel passes are not valid. Our shuttle uses the normal public transport fare, free with passes.
    EBuxi resembles our surcharge variant more than our base case.
  - **Maturity:** EBuxi was still growing, from 800 passengers a month in May 2019 to 2,400 in early
    2020.

**PubliCar Appenzell** is the low end:
- **Figures:** 28,000 passengers in 2022 (canton of Bern's report). The PostAuto page gives
  22,000–25,500 a year, with no year. Both cover the whole canton of Appenzell Innerrhoden, which had
  16,578 residents at the end of 2022 and 16,585 at the end of 2023.
- **Different setting and service:**
  - scattered rural settlements, door to door;
  - 3 vehicles, Monday to Thursday 06:00–19:00, Friday and Saturday until 23:30, Sunday 07:00–19:00;
  - public transport ticket plus a CHF 5 surcharge.

  Besides the last mile it also runs to the stations of Teufen, Stein and Gais.

**Kollibri in the Brugg region** (PostAuto pilot, October 2018 to October 2019):
- **Figures:** 8,521 rides, just under 25 a day, 1,230 users.
- **Rate unknown:** the service area and its residents were not published, so there is no rate.
- **Service:** door to door, most rides to or from Brugg station, busiest in the evenings, own fare
  (reduced for pass holders in a trial).
- **Outcome:** it ended for lack of funding.

**PubliCar Vaud** (Nord Vaudois and Gros-de-Vaud, night and weekend service, CHF 5 surcharge) ends on
13 December 2026 "with very low demand", in PostAuto's words. No figures are published. It is the nearest
case to Neuchâtel, but a night and weekend service is not comparable to ours.

**What this means for the target:**
- **The anchor holds.** A Swiss feeder service of our area's size reached 9–12 passengers a day per
  1,000 residents. That matches Kelheim's 9.4. Kelheim is therefore not an outlier from another country:
  two services in different countries agree.
- **Our design would sit somewhat higher,** because of the public transport fare and a mature service.
  How much is not measured; that is what the upper case (constant 0) and a middle case cover.
- **Rural door-to-door services over a whole region sit lower** (Appenzell, 4.6, with a surcharge).

**Two reports, read in full:** the canton of Bern's interim report on on-demand services (February 2024)
and the SBB MyShuttle final report (2020). Their figures are in
[shuttle_reference_services.md](shuttle_reference_services.md):
- the canton's minimum of 32 passengers a day per vehicle;
- measured use and planned services;
- costs per vehicle-hour.

**Sources:**
- EBuxi annual report 2019/20: https://www.ebuxi.ch/jahresbericht-2019/20
- mobilservice case study on mybuxi (2021):
  https://www.mobilservice.ch/de/praxis/kurzbeispiel-on-demand-shuttle-mybuxi-im-kanton-bern-2490.html
- PubliCar Appenzell (PostAuto):
  https://www.postauto.ch/de/ueber-uns-und-aktuelles/innovation/on-demand/publicar-appenzell
- Population of Appenzell Innerrhoden, 2023: https://citypopulation.de/en/switzerland/appenzellinnerrhoden
  (16,585). The canton's "AI in Zahlen" gives the same figure, after BFS.
- Kollibri (PostAuto press release, 2019):
  https://www.postauto.ch/de/ueber-uns-und-aktuelles/medien/medienmitteilungen/2019/das-mobilitaetsprojekt-kollibri-war-ein-erfolg
  and https://www.mobilservice.ch/de/praxis/kollibri-2387.html
- PubliCar Vaud (PostAuto): https://www.postauto.ch/de/fahrplan-und-netz/publicar/waadt
- Kelheim: Schlenther & Nagel (2025), as in `shuttle_main_runs.md`, section 7.

## 9. Next steps

1. **Target, decided 10 December** (Hatim: use it, but stay flexible): about 10 per 1,000 for the main
   case (constant −2.4; 90% range −2.9 to −2.1).
   - **Why:** this is both EBuxi's rate (8.9–12.2) and Kelheim's (9.4), see section 8.
   - **Sensitivity cases:**
     - The main runs at constant 0 as the upper case: the shuttle treated like a bus.
     - A middle case for the public transport fare and a mature service, 20 per 1,000 (constant −1.7).
       That value is an assumption, and the report should say so.
     - Possibly a low case at Appenzell's 4.6 per 1,000 (constant −3.2, extrapolated).
   - **Flexibility:** the constant is a run option, so any other target is one more run.
2. **Fleet runs at the calibrated constants: prepared 10 December** (`jobs/piora/fleet_runs.sh`, 11
   cloned runs).
   - **Runs:**
     - −2.4 with 1, 2, 3, 4 and 6 vehicles;
     - −1.7 with 2, 3, 4 and 6;
     - −3.2 with 1 and 2.
   - **Why this range:** the references point to 2 vehicles. EBuxi runs 2 for an area of our size, and
     the canton of Bern requires 32 passengers per vehicle and day (84 requests over 3 vehicles is 28).
     The range is wider so that the simulation decides.
   - **Confirmation of the constant:** the runs with few rejections also serve as the cloned check, so
     no separate confirmation run is needed.
   - **Done 10 December:** results in [shuttle_fleet_runs.md](shuttle_fleet_runs.md). The constant is
     confirmed; the fleet is 2 vehicles for the main case, 3 for the middle case and 2 for the low case.
     The variants (open, surcharge, waits) follow on 2 vehicles at −2.4.
3. (merged into 2)
4. **Report:** the main runs then become the "uncalibrated" sensitivity case: what the shuttle would do
   if people treated it like a bus.

## 10. Files

- Runs: `scenario_inputs/runs/cal_*`, about 16 MB each, only the files on the `collect_outputs.sh` list.
- Script: `calibration_results.py`, run as in its docstring with `--compare f6`.
- Results: `results/calibration/` holds `calibration_runs.csv`, `calibration_iterations.csv`,
  `calibration_fit.csv`, `calibration_targets.csv` and the two figures. The console output is in
  `results/calibration.log`.
