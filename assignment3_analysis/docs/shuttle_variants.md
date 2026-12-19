# Shuttle: variants of the main case

11 December 2026. Four cloned runs (100% of the agents, 60 iterations), all with 2 vehicles at the
calibrated constant −2.4. Each changes one setting of the base run `c-2.4_f2`
([shuttle_fleet_runs.md](shuttle_fleet_runs.md)).

## 1. In short

- **Open service (no hub rule): no gain.** Demand is the same as in the base run (84 against 83 requests
  a day). The mix shifts slightly toward shuttle only (+4 trips a day, within the noise). The hub rule
  costs no riders at this demand.
- **Surcharge CHF 2.50: 15% fewer requests** (70 against 83 a day). Shuttle + train trips fall more (−27%)
  than shuttle-only trips (−11%). By the calibration's slope, the surcharge acts like a constant 0.18
  lower. It would bring in about CHF 160 a day (64 rides).
- **Maximum wait 10 minutes: three times the rejections.** Demand is unchanged, as expected (the mode
  choice predicts a wait of about 6 minutes either way). With 2 vehicles, 12% of requests (10 a day) are
  rejected, against 4%. The shorter promise would need more vehicles; that was not run.
- **Maximum wait 20 minutes: no change.** Demand, waits and rejections are those of the base run (3% and
  4% rejected). The few rejections left fall at the same hours as in the base run, so a longer maximum
  wait does not prevent them.
- **The base design stays** for the main case: hub rule, 15-minute maximum wait, public transport fare
  without surcharge.

## 2. The runs

- **Script:** `jobs/piora/variants.sh 2 -2.4 60 2.5 waits` (jar `switzerland-c2dbac9.jar`), jobs
  102113–102116, all at once on piora7 and piora8, 20 CPUs each, 2 h 57 min to 3 h 14 min per run.
- **Settings:** as the base run `c-2.4_f2` (station wait and shuttle–train change valued, 8 seats,
  service 05:00–00:30), except:

  | Run | Change | Config parameter |
  |---|---|---|
  | `c-2.4_open_f2` | No hub rule: the shuttle may serve any pair of its stops | `useHubRule` false |
  | `c-2.4_surcharge2.5_f2` | CHF 2.50 on top of the public transport fare, also on the shuttle part of shuttle + train trips | `surcharge_CHF` 2.5 |
  | `c-2.4_wait10_f2` | Maximum wait 10 minutes instead of 15 | `maxWaitTime` 600 s |
  | `c-2.4_wait20_f2` | Maximum wait 20 minutes | `maxWaitTime` 1,200 s |

  A dry run on the login node confirmed that each config differs from the base run's only there.
- **Settled:** demand and waits are flat over the last 20 iterations in every run
  (`results/variants/c-2.4_f2/convergence.png`). The surcharge run's demand is lower from the first
  iterations on.

## 3. Results

Requests, rides, rejected share and mean wait are means over iterations 41–60; the other columns are from
the last iteration (60).

| Run | Requests a day | Rides | Rejected | Mean wait | 95th pct. wait | Mean ride | Vehicle-km | Pooled rides |
|---|---|---|---|---|---|---|---|---|
| Base `c-2.4_f2` | 83.0 | 79.6 | 4.2% | 5.4 min | 12.0 min | 5.1 min | 505 | 28% |
| Open | 83.9 | 78.9 | 6.0% | 5.2 min | 11.1 min | 5.2 min | 479 | 34% |
| Surcharge CHF 2.50 | 70.5 | 64.0 | 9.2% | 4.8 min | 11.5 min | 5.3 min | 401 | 20% |
| Maximum wait 10 min | 84.5 | 74.1 | 12.4% | 4.5 min | 9.4 min | 4.4 min | 417 | 29% |
| Maximum wait 20 min | 84.3 | 81.6 | 3.1% | 5.5 min | 12.3 min | 5.1 min | 523 | 32% |

Trips choosing the shuttle a day, means over iterations 41–60 (they include rejected requests):

| Run | Shuttle only | Shuttle + train |
|---|---|---|
| Base | 50.2 | 40.2 |
| Open | 54.6 | 36.6 |
| Surcharge CHF 2.50 | 44.7 | 29.4 |
| Maximum wait 10 min | 52.1 | 41.6 |
| Maximum wait 20 min | 51.2 | 40.5 |

- **Noise:** a run's request count has a counting noise of about ±9 a day, so between two runs
  differences of up to about 13 requests are chance. Rejections are a few a day (noise ±2–3), so 3 against
  6 a day is no difference.
- **No passenger waits longer than 15 minutes** in any run (`shuttle_results.py` checks against a fixed
  15 minutes, so for the 10-minute variant this does not show whether some waits exceed 10).

## 4. The variants one by one

- **Open.** Without the hub rule, a shuttle-only trip no longer has to start or end at a railway station.
  - **Demand:** no new demand (+0.9 requests a day, well within the noise).
  - **Mix:** shuttle-only trips +4.4 a day, shuttle + train −3.6. Both changes are within the noise.
  - **Service:** vehicle-km 5% lower; pooled rides 34% against 28%.
  - **Conclusion:** at the calibrated demand, trips between villages that skip the station draw too few
    riders to matter. The hub rule keeps the service a train feeder and costs nothing.
- **Surcharge CHF 2.50.**
  - **Demand:** 12.6 fewer requests a day (−15%). That is about the size of the noise between two runs.
    A higher price can only lower demand in the logit model, so the direction is certain, but the size
    is not.
  - **By kind of trip:** the loss falls more on shuttle + train trips (−27%) than on shuttle-only trips
    (−11%).
  - **In constant terms:** ln(70.5/83.0)/0.934 = −0.18, so the surcharge acts like a constant 0.18
    lower.
  - **Revenue:** about CHF 160 a day (64 rides × CHF 2.50). That covers about 7% of the daily cost
    with professional drivers (CHF 2,340) and 12% with volunteers (CHF 1,365). The canton of Bern requires
    at least 15% cost recovery; the normal fare's share is not modelled.
  - **Cost per ride:** CHF 36 against 29 (professional drivers), because the same 2 vehicles serve fewer
    rides.
  - **Rejections** look higher (6 against 3 a day), but that is within the noise.
- **Maximum wait 10 minutes.**
  - **Demand:** unchanged (84.5 requests), as the setup predicted. The mode choice expects the smaller
    of the maximum wait and half the slack, and half the slack is about 6 minutes on average.
  - **Service:** the dispatcher must now reach each passenger within 10 minutes. 2 vehicles cannot always
    do that, so rejections triple: 10 a day instead of 3.
  - **Rejected agents** are aborted in MATSim, so the area loses about 20 trips a day against the
    reference.
  - **Waits:** the waits of those served are shorter (mean 4.5 min, 95th percentile 9.4 min).
- **Maximum wait 20 minutes.**
  - **Everything as in the base run:** 3% rejected, mean wait 5.5 min.
  - **No long waits:** no passenger waits more than 15 minutes, so the longer limit is never used.
  - **Rejections:** the 3 rejections in the last iteration fall at 14:00, 18:00 and 22:00, the same
    hours as in the base run. Waiting longer does not fix them.

## 5. Mode shift

Against the reference, every variant draws its riders from the same modes as the base run (change in
trips a day within the study area, last iteration):
- car (driver and passenger): −27 to −51;
- public transport: −16 to −20;
- bike: −14 to −19.

These are counts from a single iteration. In the 10-minute variant they also include the trips that
rejected agents no longer make. They show where the riders come from, not differences between the
variants. Tables: `results/variants/c-2.4_f2/mode_shift.csv`.

## 6. For the report

- **Main case:** 2 vehicles, hub rule, 15-minute maximum wait, public transport fare. None of the variants
  improves on it:
  - the open service adds no riders;
  - a 20-minute limit is never used;
  - a 10-minute limit needs more vehicles;
  - the surcharge trades 15% of the riders for about CHF 160 a day.
- **Still open:**
  - which requests stay rejected at 14:00, 18:00 and 22:00. The file that lists them holds person ids,
    so it is not used.

## 7. Files

- **Run outputs (agreed files only):** `scenario_inputs/runs/c-2.4_<variant>_f2/`.
- **Analysis:**
  - `results/variants/c-2.4_f2/`: `shuttle_results.py` with the base run and the 4 variants against
    `reference` (`summary.csv`, `iteration_stats.csv`, `mode_shift.csv`, `rejections_by_time.csv`,
    figures; log `c-2.4_f2.log`).
  - `results/variants/requests_check/`: `calibration_results.py` with the same 5 runs as comparison
    runs (requests and trips over iterations 41–60; log `requests_check.log`).
