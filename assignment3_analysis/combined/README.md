# Analysis of the combined shuttle runs

Scripts for the runs in which both shuttles run together (decisions 9, 10, 11 and 16 of
`../docs/consolidation_nelli_hatim.md`, and decisions 6, 7 and 8 of 12 December in
`../docs/combined_runs.md`). They also work on the single-service runs of 10–11 December
(`--preset old`). Tests on those runs: `test_old_runs.md`.

| Service | Key | DRT mode | Feeder mode (shuttle + train) | Promised maximum wait | Service window |
|---|---|---|---|---|---|
| Entre-deux-Lacs | `edl` | `shuttle_edl` | `shuttle_edl_feeder` | 15 min | 05:00–24:30 |
| Le Locle | `lelocle` | `shuttle_lelocle` | `shuttle_lelocle_feeder` | 10 min | 09:00–15:00 |

Le Locle replaces the 72 runs of bus line 342 (`92-342-j26-1`) that start between 09:00 and 15:00.

## How to run

From this folder in WSL, with the shared environment:

```bash
cd ~/projects/AgentBased/abmt-2026/assignment3_analysis/combined
PY=~/projects/AgentBased/.venv/bin/python
RUNS=~/projects/AgentBased/scenario_inputs/runs

$PY measures.py       --reference $RUNS/<reference> --runs $RUNS/<run> [...] --out results/measures
$PY winners_losers.py --reference $RUNS/<reference> --runs $RUNS/<run> [...] --out results/winners_losers
$PY costs.py          --reference $RUNS/<reference> --runs $RUNS/<run> [...] --out results/costs
```

A run folder is the folder the job scripts copy back (`output_trips.csv.gz`, `output_legs.csv.gz`,
`drt_*_<mode>.csv` per iteration, ...). Several runs can be given at once; each is compared with the
one reference. The three scripts together take under a minute per run and about 1 GB of memory, so a
full set of combined runs is done in a few minutes.

Options shared by the three scripts:

- `--preset combined` (default) or `--preset old` (old mode names `shuttle` / `shuttle_feeder` and
  `le_locle_shuttle` / `le_locle_shuttle_pt`).
- `--services edl lelocle`: services to evaluate (default: all of the map). The noise band always leaves
  out persons near any shuttle of the map.
- `--set SERVICE.FIELD=VALUE` changes one field of the map, e.g. `--set lelocle.max_wait_min=15`,
  `--set edl.stops=path/stops.csv`, `--set lelocle.service_window=32400,54000` (seconds).
- `--service-map map.json`: the whole map as a JSON list of objects with the fields of `common.Service`
  (`key, label, drt_mode, feeder_mode, max_wait_min, stops, access_radius_m, area, service_window,
  removed_line, removed_window`).

Further options:

- `winners_losers.py --band-min` sets the "same" threshold (default 2 min). `--robustness-min` sets the
  extra thresholds of the robustness line (default 5 min); the noise band is always added.
- `--reference-schedule` (all three scripts) and `costs.py --policy-schedule` choose the schedules. The
  default is the runs' `output_transitSchedule.xml.gz`, else the scenario's input schedule.

Old runs (the tests of `test_old_runs.md`):

```bash
$PY measures.py --preset old --services edl --reference $RUNS/reference --runs $RUNS/c-2.4_f2 --out results/old_edl
$PY measures.py --preset old --services lelocle --reference $RUNS/lelocle_b0regel --runs $RUNS/lelocle_f8 --out results/old_lelocle
```

`results/` is not committed. No output contains a person or trip id.

## What the job scripts must collect

Besides the files of the old runs, for the reference and every combined run:

1. `event_summary.csv`: count of `stuckAndAbort` events by leg mode and hour of the last iteration,
   one row per (type, leg mode, hour), e.g. columns `event_type,leg_mode,hour,count`. Column names are
   matched loosely (`type`/`event_type`, `leg_mode`/`mode`, `hour`, `count`/`n`); rows of other types are
   dropped. Without it, the scripts cannot say whether an aborted agent was the shuttle's, and print so.
2. `output_transitSchedule.xml.gz`: gives the removed runs of line 342 and their transit vehicles (the
   "lost their bus" group, `costs.py`) and the lines' modes (`le_locle/le_locle_342_causes.py`). Without
   it, the scripts take the scenario's input schedule for the reference, and `costs.py` reports the
   removed runs as "not checked". If the legs' vehicles are not in the schedule, the scripts stop.
3. The DRT files per iteration under the new mode names, for both services: `drt_customer_stats_<mode>.csv`,
   `drt_vehicle_stats_<mode>.csv`, `drt_sharing_metrics_<mode>.csv` for `shuttle_edl` and
   `shuttle_lelocle`.
4. `shuttle_substitutes.csv` and `wait_rule_check.csv` (the combined runs write them; `collect_outputs.sh`
   copies them). `measures.py` reads them when present; runs without them are handled as before.
5. Only for `le_locle/le_locle_342_count.py`: the events of the last iteration (`output_events.xml.gz`).

## Files

| File | Content |
|---|---|
| `common.py` | Service map and presets, readers, residents, matching of trips, noise band |
| `measures.py` | Decision 11: the common measures per run and service |
| `winners_losers.py` | Decision 9: winners and losers of the groups the shuttle affects, with the robustness line |
| `costs.py` | Decision 10: costs per day, per ride and per passenger |
| `bus_cost_rate.json` | Bus cost rates for Le Locle (written by the bus cost rate work, `../docs/bus_cost_rate.md`) |
| `le_locle/` | English ports of Nelli's four Le Locle scripts (decision 16), see below |

Each script's docstring holds its full definitions; the main ones follow.

## Definitions

**Shuttle statistics** (`measures.py`) come from the DRT module's files per iteration. They are the mean
over iterations 41–60 with the standard deviation over those iterations, and the value of iteration 60.

- Requests = rides + rejections. Rejected share = rejections / requests.
- **Rejections by outcome** (decisions 1b/1c of 12 December, from `shuttle_substitutes.csv`). A rejected
  request no longer aborts the agent: the rest of the trip is routed again from the pickup stop with the
  PT router, walking where nothing is better, and the agent continues its day. Outcomes:
  - substitute trip by PT;
  - substitute trip on foot;
  - aborted: no route was found, and the agent is aborted as before.

  In the runs before 12 December every rejection aborted its agent.
- Wait = from request to pick-up: mean, median, 95th percentile, longest. Share above the promised
  maximum = 1 − `percentage_WT_below_<10|15>`.
- Vehicle-hours in service = the fleet's `totalServiceDuration`: every vehicle for its full service hours,
  busy or idle. Rides per vehicle-hour = rides / vehicle-hours. Rides per vehicle-day = rides / vehicles,
  with the service hours per vehicle beside it (19.5 h in Entre-deux-Lacs, 6.25 h in Le Locle).
- Empty share = empty km / vehicle-km. Pooled share = rides that share the vehicle with another passenger.
  In the combined runs of 12 December both `drt_sharing_metrics_*.csv` files are identical and count the
  rides of both shuttles; `measures.py` detects this, leaves the per-service pooled share empty and gives
  it for all shuttles together (row "pooled share of rides, all shuttles together").
- **Requests a day per 1,000 residents** (decision 8 of 12 December). One rule for both areas: model
  residents (the baseline 10% sample × 10, first activity of the day at home inside the canton) whose
  home is within the service's walking distance of a stop, in a straight line.
  - Entre-deux-Lacs: 550 m, 8,650 residents.
  - Le Locle: 500 m, 6,460 residents.
  - The calibration used the Entre-deux-Lacs study area of `stop_coverage.py` (8,390 residents,
    `../docs/shuttle_calibration.md`). It is no longer the basis; `residents.csv` and `measures.md` give
    it once as a note.
- **Waiting rule on planned routes** (decision 5, from `wait_rule_check.csv`). Per iteration, the plans
  checked before the mobsim, the plans and trips breaking the rule, and the plans sent to mode choice,
  fixed, still breaking and with no feasible choice; the shares are per checked plan. The last iteration
  gives the rule's compliance on planned routes. `measures.md` shows it in a table of its own, one column
  per run.

**Trip measures** use `output_trips.csv.gz` of iteration 60, matched to the reference by person and trip
number.

- **Substitute trips** (runs from 12 December) = trips with a leg in the DRT mode of distance 0. That leg
  ends at the rejection and is followed by walk or pt legs. Such trips are complete and keep the shuttle as
  main mode, so the scripts take them out of the shuttle-only and shuttle + train counts. A substitute is
  "by PT" if a pt leg follows the rejected leg, otherwise "on foot". (The kind comes from the legs, not
  from `longest_distance_mode`, because real shuttle trips can have walk as their longest mode.)
- **Lost trips** = completed trips a day by the residents (as above) in the run − in the reference.
  Activity chains are fixed, so every change comes from aborted agents (`stuckAndAbort`). Since 12
  December a rejection aborts its agent only if no substitute route is found.
- **Noise band (95%)** = the change a group of the residents' size shows by chance. It is drawn 4,000 times
  from the per-person changes of unaffected persons: persons with no trip end within 5 km of any shuttle
  stop, no trip on line 342 and no freight or outside trip.
- **Agents aborted near the shuttle** = persons cut short whose first missing trip has an end within the
  access radius and departs in the service window. Two counts are given beside them:
  - the DRT module's rejections;
  - since 12 December, the rejections that still abort their agent (outcome "aborted": no substitute
    route).

  In the runs before 12 December every rejection aborted its agent. Since then, an agent aborted near the
  shuttle was mostly aborted for another reason (stuck). `event_summary.csv` tells the shuttle's own aborts
  (leg mode = DRT mode, now only outcome "aborted") apart from the rest.
- **Lost their bus** (Le Locle, decision 6 of 12 December). The reference trips with a leg on one of the
  72 removed runs of line 342. These are the departures whose first departure lies between 09:00 and
  15:00, the same runs as `costs.py` (`removed_bus_runs.csv`).
  - A leg's run is its transit vehicle (`vehicle_id` of the legs file; every departure has its own
    vehicle).
  - The tables also count the trips the earlier definition (boarding between 09:00 and 15:00) would add
    or leave out. Example: a trip that boards at 09:06 a run that started at 08:57 is no longer in the
    group.
  - Kept share = the share of the group's trips that use the shuttle in the run; substitute trips do not
    count as kept. Mokumflex ratio =
    shuttle rides / boardings of the removed runs. Mokumflex kept about 20% of its line's passengers; its
    rides also included new riders.

**Winners and losers** (`winners_losers.py`). Travel time is door to door (`trav_time` of the trips file:
walks and waits included). Each trip is labelled:

| Label | Change in travel time against the reference |
|---|---|
| faster | 2 min or more shorter |
| same | less than 2 min |
| slower | 2 min or more longer |
| not completed | the trip is missing in the run |

2 min is our definition of a perceptible change (decision 7 of 12 December): a convention, not a
literature value. The groups are:

- Lost their bus (Le Locle): the trips on the removed runs, by mode in the run. Losers are the slower and
  the not completed. A former rider whose shuttle request is rejected shows as "rejected, substitute trip by
  PT / on foot".
- Gained an option (both): shuttle trips in the run that are not in the first group and are not substitute
  trips, by mode in the reference.
- Rejected, substitute trip (both; runs from 12 December): the substitute trips. They are completed trips,
  labelled faster / same / slower against the reference like the others, by substitute (PT or on foot) and
  by mode in the reference. A column gives how many of them are also in "lost their bus".
- Forced losers (both): agents aborted near the shuttle; all their missing trips are "not completed".

Other trips are not classified. Means and medians are given only for groups of at least 3 trips.

Robustness line (`winners_losers_robustness.csv`, end of `winners_losers.md`): the counts at the noise band
and at 5 min. The noise band is the 95th percentile of the absolute change of unaffected persons' trips:
0.13–0.15 min in the old runs, far below 2 min, so every change counted is real, not chance. The script
writes this sentence with the run's own value, or a warning if the noise band is not far below the
threshold (not below a quarter of it).

**Costs** (`costs.py`):

- Shuttle cost = vehicle-hours × CHF 60 (professional drivers) or CHF 35 (volunteers). The rates are
  all-in per vehicle-hour in service (`../docs/shuttle_reference_services.md`, section 5).
- Bus cost saved (Le Locle) = the bus-km of the removed runs × CHF per bus-km (central and low rate), or
  production hours × CHF per production hour. Bus-km = length of each run's network route. Production
  hours = timetable hours × 1.3. The rates come from `bus_cost_rate.json`; without it the bus columns stay
  empty.
- Net cost a day = shuttle cost − bus cost saved. Net cost per passenger = net cost / shuttle rides. For
  Entre-deux-Lacs nothing is removed, so the net cost per passenger is the cost per ride.

## Le Locle ports (`le_locle/`)

English ports of Nelli's scripts in `../le_locle/` (decision 16). The logic is the same; names, comments,
labels and output keys are in English. Nelli's originals are unchanged.

| Port | Original | Changes |
|---|---|---|
| `le_locle_timetable_cut.py` | `le_locle_szenario_fahrplan.py` | English output names (`S_schedule_<ts>/schedule_without_342_09_15.xml.gz`, ...) |
| `le_locle_vehicles_and_stops.py` | `le_locle_fahrzeuge_und_halte.py` | Reads the English outputs and, for older folders, the German ones |
| `le_locle_342_count.py` | `le_locle_342_zaehlung.py` | `--shuttle-mode` (default `shuttle_lelocle`); `--reference-output`, `--shuttle-output` |
| `le_locle_342_causes.py` | `le_locle_ursachen_342.py` | `--shuttle-mode`; `--schedule` takes the run's `output_transitSchedule.xml.gz`; helpers of `le_locle_gewinner_verlierer.py` included; keeps Nelli's group (boarding 09:00–15:00), which differs from "lost their bus" by 2 trips in the old runs; labels trips by their leg modes, so in runs from 12 December a substitute trip counts as a shuttle trip |

Example for the combined run (the output folders given directly):

```bash
$PY le_locle/le_locle_342_causes.py --reference-output $RUNS/<reference> --shuttle-output $RUNS/<run> \
    --schedule $RUNS/<run>/output_transitSchedule.xml.gz \
    --stops-file ../results/le_locle_piora/inputs/drt_halte.xml --radius-m 500
```

Each port gave the same results as its original (`test_old_runs.md`, section 5).
