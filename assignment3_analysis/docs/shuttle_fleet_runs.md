# Shuttle: fleet runs at the calibrated constants

10 December 2026. 11 cloned runs (100% of the agents, 60 iterations), three shuttle constants, 1 to 6
vehicles. Constants from [shuttle_calibration.md](shuttle_calibration.md); Swiss reference figures from
[shuttle_reference_services.md](shuttle_reference_services.md).

## 1. In short

- **The calibration holds on the cloned population.** The cloned runs give the demand the 10% fit
  predicted, within 3% for the main and middle cases and 10% for the low case. The worry that 10% runs
  read 20% high (calibration doc, section 6) does not apply at these constants. Averaged over iterations
  41–60 and all fleets, the main case gives 10.0 requests a day per 1,000 residents, the target (the
  table below shows the last iteration).
- **Demand does not depend on the fleet.** In each case requests vary by at most 5% between 1 and 6
  vehicles, because the mode choice uses the predicted wait, not the service the run delivers.
- **Fleet per case** (smallest fleet that rejects at most about 4% of requests):

  | Case | Constant | Requests a day | Per 1,000 residents | Fleet | Rejected | Mean wait | Rides per vehicle-day |
  |---|---|---|---|---|---|---|---|
  | **Main** | **−2.4** | **83** | **9.9** | **2** | **4%** | **5.5 min** | **40** |
  | Middle | −1.7 | 161 | 19.2 | 3 | 2% | 4.9 min | 53 |
  | Low | −3.2 | 44 | 5.2 | 2 | 2% | 6.2 min | 22 |

- **The 1–3 vehicle range is confirmed by simulation.** One vehicle rejects 22–29% of requests. Fleets
  larger than those above shorten the mean wait by 1.2–2.3 minutes but add vehicle-km and serve the same
  riders.
- **The main case matches the Swiss references.** Two vehicles carry 40 rides per vehicle-day: EBuxi
  carries 40–50 with 2 vehicles for an area of our size, and the canton of Bern requires at least 32.
  No request waits longer than 15 minutes; the mean ride takes 5 minutes (Bern's success factors: wait
  and ride ≤ 15 min each).

## 2. The runs

- **Script:** `jobs/piora/fleet_runs.sh` (jar `switzerland-c2dbac9.jar`), jobs 102100–102110 on piora7
  and piora8, all 11 at once, 20 CPUs each, 2 h 57 min to 3 h 22 min per run.
- **Setting:** as the main runs f2–f8 (`config_cloned.xml`, same stops, hub rule, 15 min maximum wait,
  8-seat vehicles, service 05:00–00:30), except:
  - the shuttle constant (`alpha_u`) of the case;
  - the wait at the station and the change between shuttle and train are valued (calibration doc,
    section 4).
- **Comparison:** the main runs' `reference` run (no shuttle), so the constant and the two terms do not
  affect it.
- **Settled:** requests vary by about 1 a day over iterations 41–60 (standard deviation 0.4–1.1). With
  one vehicle the rejected share still rose until about iteration 40, then stayed between 25% and 31%
  (`c-2.4/convergence.png`).
- **Measures:**
  - *Requests:* rides + rejections per day (`drt_customer_stats_shuttle.csv`); in the
    demand check (section 3) averaged over iterations 41–60, elsewhere the last iteration.
  - *Rides:* requests served. Both kinds of trip count: shuttle only, and shuttle + train.
  - *Rejected:* requests the dispatcher could not serve within the maximum wait. In MATSim the agent is
    then aborted and makes no further trips that day, so rejections also remove trips (section 4).
  - *Rides per vehicle-day:* rides / vehicles; each vehicle is in service for 19.5 hours.

## 3. Demand against the 10% fit

Requests a day, averaged over iterations 41–60. Fit: ln(requests) = 6.684 + 0.934 × constant (five 10%
runs, calibration doc, section 5).

| Case | Constant | Fit predicts | Cloned runs (all fleets) | Per 1,000 residents | Target per 1,000 |
|---|---|---|---|---|---|
| Main | −2.4 | 85 | 82.5–86.2 | 9.8–10.3 | 10 |
| Middle | −1.7 | 163 | 159.4–163.5 | 19.0–19.5 | 20 |
| Low | −3.2 | 40 | 44.0–44.3 | 5.2–5.3 | 4.6 |

- **Main and middle:** within 3% of the prediction, well inside the counting noise (±9 and ±13
  requests a day).
- **Low:** 10% above the prediction, 0.6 times the counting noise (±7). The constant lies below the
  lowest calibration run (−3), so the fit extrapolates here. The run gives Appenzell's order of
  magnitude (5.2 against 4.6 per 1,000); it is a sensitivity case, so no correction is needed.
- **No separate confirmation run is needed:** this check replaces it.

## 4. Fleet size per case

Last iteration (60). Wait = from the request to the pick-up. Area trips lost = change in trips per day by
residents' trips within the study area against the reference. Differences of up to about 20 also appear
without rejections (main case, 2 vehicles: +11; trips outside the area: up to +21), so only larger values
are clear.

**Main case, constant −2.4**

| Vehicles | Requests | Rides | Rejected | Mean wait | 95th pct. wait | Vehicle-km | Empty km | Rides per vehicle-day | Area trips lost |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 82 | 58 | 29% | 6.7 min | 12.6 min | 331 | 57% | 58 | −62 |
| **2** | **83** | **80** | **4%** | **5.5 min** | **12.0 min** | **505** | **56%** | **40** | **+11** |
| 3 | 86 | 85 | 1% | 4.4 min | 10.6 min | 531 | 56% | 28 | −2 |
| 4 | 85 | 84 | 1% | 3.5 min | 9.9 min | 540 | 56% | 21 | −2 |
| 6 | 84 | 83 | 1% | 3.2 min | 8.4 min | 585 | 61% | 14 | −1 |

**Middle case, constant −1.7**

| Vehicles | Requests | Rides | Rejected | Mean wait | 95th pct. wait | Vehicle-km | Empty km | Rides per vehicle-day | Area trips lost |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 158 | 137 | 13% | 6.3 min | 12.7 min | 653 | 53% | 68 | −52 |
| **3** | **161** | **158** | **2%** | **4.9 min** | **10.8 min** | **763** | **55%** | **53** | **−18** |
| 4 | 162 | 161 | 1% | 4.2 min | 10.0 min | 873 | 58% | 40 | −19 |
| 6 | 163 | 162 | 1% | 3.7 min | 9.5 min | 850 | 59% | 27 | −22 |

**Low case, constant −3.2**

| Vehicles | Requests | Rides | Rejected | Mean wait | 95th pct. wait | Vehicle-km | Empty km | Rides per vehicle-day | Area trips lost |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 45 | 35 | 22% | 6.7 min | 11.6 min | 229 | 54% | 35 | −6 |
| **2** | **44** | **43** | **2%** | **6.2 min** | **12.7 min** | **301** | **54%** | **22** | **+6** |

- **One vehicle is not enough in any case.** It rejects 22–29% of requests even at 44 a day, because
  requests bunch at the peaks and the 15-minute maximum wait leaves no room to queue them. In the main
  case the 24 rejected agents a day also lose 62 trips in the area: they are aborted after the rejection.
- **One request a day stays rejected even with 4 or 6 vehicles.** It falls in the same hour in every
  run of a case (main case 18:00, middle case 07:00), so it is one particular request, not a lack of
  vehicles (`rejections_by_time.csv`).
- **The middle case loses about 20 area trips a day** even with 3–6 vehicles, where only 1–3 requests are
  rejected. Rejections explain at most 3 of them; the cause is not yet traced.
- **Larger fleets buy shorter waits, not riders.** From the chosen fleet to 6 vehicles the mean wait
  falls by 1.2–2.3 minutes; rides do not change.
- **Pooling stays low.** 23–33% of the main case's rides share the vehicle with another passenger
  (46–48% in the middle case). Passenger-km per vehicle-km: 0.46–0.57 (main case), 0.55–0.64 (middle).

Figures per case in `results/fleet_runs/<case>/`: `fleet_tradeoff.png` (shuttle-only trips, mean wait,
rejected share, vehicle-km against the fleet), `convergence.png`, `shuttle_by_hour.png`,
`mode_shift.png`.

## 5. Against the Swiss references

| | Main, 2 vehicles | Middle, 3 vehicles | Low, 2 vehicles | Reference |
|---|---|---|---|---|
| Rides per vehicle-day | 40 | 53 | 22 | Bern: at least 32; EBuxi: 40–50 |
| Rides per vehicle-hour | 2.1 | 2.7 | 1.1 | Bern: at least 1 |
| Longest wait | under 15 min | 1.3% over 15 min | under 15 min | Bern success factor: ≤ 15 min |
| Mean ride | 5.1 min | 4.9 min | 6.4 min | Bern success factor: ≤ 15 min |

- **Main case:** meets every Bern requirement, and its productivity is EBuxi's.
- **Middle case:** meets them with 3 or 4 vehicles (53 and 40 rides per vehicle-day).
- **Low case:** 2 vehicles fall short of Bern's 32 rides per vehicle-day; 1 vehicle would meet it (35)
  but rejects 22% of requests. At this demand, no fleet meets both Bern's minimum and few rejections with
  our service hours (05:00–00:30).

### Costs

**Rates (set 11 December 2026).** These are all-in costs per vehicle-hour in service: vehicle, staff,
administration and IT. There is no separate rate per km. Sources are in
[shuttle_reference_services.md](shuttle_reference_services.md), section 5.

| Case | Rate | Source |
|---|---|---|
| Professional drivers | CHF 60 per vehicle-hour | PostAuto/RBS estimates for planned Bern services: 52–68 |
| Volunteer drivers | CHF 35 per vehicle-hour | mybuxi, measured |

**How cost is counted.** Each vehicle counts for the full 19.5 service hours, busy or idle. The cost per
ride is the daily cost divided by the rides served in the last iteration.

| Run | Cost a day, professional / volunteers | Cost per ride, professional / volunteers |
|---|---|---|
| **Main, 2 vehicles** | **CHF 2,340 / 1,365** | **CHF 29 / 17** |
| Main, 1 vehicle (29% rejected) | CHF 1,170 / 683 | CHF 20 / 12 |
| Main, 3 vehicles | CHF 3,510 / 2,048 | CHF 41 / 24 |
| Main, 6 vehicles | CHF 7,020 / 4,095 | CHF 85 / 49 |
| Middle, 3 vehicles | CHF 3,510 / 2,048 | CHF 22 / 13 |
| Low, 2 vehicles | CHF 2,340 / 1,365 | CHF 54 / 32 |
| Constant 0 (main runs), 6 vehicles | CHF 7,020 / 4,095 | CHF 7 / 4 |

- **The main case costs about what Swiss services cost.**
  - It costs CHF 29 per ride with professional drivers. mybuxi Andermatt costs about CHF 27 per
    passenger (canton of Bern report).
  - A year comes to about CHF 0.85 million with professional drivers and CHF 0.5 million with volunteers.
  - Per vehicle and year, the volunteer rate gives CHF 249,000, close to mybuxi's measured CHF 230,000
    (at 18 hours a day).
- **Every vehicle beyond the second adds CHF 1,170 a day and no riders**, so the cost per ride rises
  steeply: CHF 41 with 3 vehicles, CHF 85 with 6.
- **The constant-0 runs look cheap (CHF 7 per ride)** only because their demand is 12 times that of
  comparable services.
- **Cost recovery is not computed.** Riders pay the normal public transport fare, and that revenue goes
  to the fare network, so the model gives no shuttle revenue. The canton of Bern requires at least 15%.
  The surcharge variant's CHF 160 a day would cover about 7% of the professional-driver cost
  ([shuttle_variants.md](shuttle_variants.md)).
- **Automated vehicles:** no rate is set yet (Bösch et al. 2018). The script skips that case.

All cost tables are in `results/fleet_runs/<case>/costs.csv`, `results/variants/c-2.4_f2/costs.csv` and
`results/shuttle_results/costs.csv`.

## 6. Mode shift, main case

Change in trips per day by residents' trips within the study area against the reference, fleets 2 to 6
(last iteration; differences under about 10 are noise):

| Mode | Change |
|---|---|
| Shuttle only | +43 to +47 |
| Shuttle + train | +32 to +34 |
| Car (driver) | −31 to −39 |
| Public transport (bus, train) | −15 to −21 |
| Bike | −17 to −19 |
| Car passenger | −5 to −11 |
| Walk | +2 to +9 |

About half of the shuttle's riders come from the car (as driver or passenger, 45–57%), and about a
quarter each from public transport (19–26%) and the bike (21–25%). Tables: `results/fleet_runs/c-2.4/mode_shift.csv`.

## 7. Choice and next steps

1. **Fleet for the main case: 2 vehicles.** This is the smallest fleet with few rejections (4%, 3 a
   day), it meets the canton of Bern's requirements, and it matches EBuxi. The variants (open service,
   surcharge, waiting time) run on it.
   - **Prepared 10 December:** `variants.sh` now takes the constant, so the 4 variant runs are
     `c-2.4_open_f2`, `c-2.4_surcharge2.5_f2`, `c-2.4_wait10_f2` and `c-2.4_wait20_f2`.
   - **Checked:** a dry run on the login node showed each config differs from the base run `c-2.4_f2`'s
     only in its one setting.
   - **Base run:** `c-2.4_f2` is the comparison for each variant.
   - **Run 10–11 December:** results in [shuttle_variants.md](shuttle_variants.md).
   - **What the wait variants test:** the mode choice predicts the wait as the smaller of the maximum
     wait and half the slack (`ShuttlePredictor`). Half the slack is about 6 minutes on average, below
     10, so the maximum wait barely changes the predicted wait. The wait variants therefore mainly test
     the service (rejections, waits actually experienced), not the demand.
   - **Surcharge:** the constant was calibrated to services that partly charge their own fare (EBuxi CHF
     3–5, PubliCar ticket + CHF 5). The surcharge variant therefore shows how sensitive demand is to the
     price. It does not model a different fare from the one behind the calibration.
2. **Sensitivity cases:** middle case with 3 vehicles, low case with 2, and the main runs at constant 0
   (6 vehicles) as the "treated like a bus" case.
3. **Costs (set 11 December):** CHF 2,340 a day, CHF 29 per ride with professional drivers (CHF 17 with
   volunteers); see section 5, Costs. The automated rate is still open.

## 8. Files

- **Run outputs (agreed files only):** `scenario_inputs/runs/c<constant>_f<fleet>/`.
- **Analysis:**
  - `results/fleet_runs/c-2.4/`, `c-1.7/`, `c-3.2/`: `shuttle_results.py` per constant against
    `reference` (`summary.csv`, `drt_stats.csv`, `mode_shift.csv`, figures; logs `<case>.log`).
  - `results/fleet_runs/calibration_check/`: `calibration_results.py` with the 11 runs as comparison
    runs (`calibration_runs.csv`, `calibration_fit.png`; log `calibration_check.log`).
