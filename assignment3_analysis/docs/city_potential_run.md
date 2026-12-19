# Potential run: a shuttle in Neuchâtel and in La Chaux-de-Fonds

Written 13 December 2026 in Nelli's session for item 9 of `nelli_aenderungsvorschlaege.md`.

**State (14 December): run, collected and analysed.** Job 104057 on piora7 (submitted by Hatim), 13 December
22:02 to 14 December 03:15, 5 h 14 min, 60 iterations. Results: `../combined/results_cities.md`.

## Why

`shuttle_potential.md` carried the take-up of the three simulated shuttles over to every locality. The two
cities came out far ahead: about 320–350 shuttle trips each between 09:00 and 15:00, about 12 per 1,000
residents. The carry-over is rough (off by a factor of up to 7 between the simulated cases). This run tests
it: the model's mode choice decides, with a shuttle available at every stop of the two cities.

## The case

- **No bus line is removed in the two cities.** The shuttle is an added offer. The run shows where and by
  whom it is chosen, not what replaces a bus.
- **One run:** `comb_c-2.25_e2_l2_ntl12_cdf12`. It is the main run (`comb_c-2.25_e2_l2_w`: Entre-deux-Lacs 2
  vehicles, Le Locle 2, line 342 cut) plus the two city shuttles with 12 vehicles each. The difference to the
  main run isolates the two cities; the reference stays `comb_ref`.
- **Fleet of 12 per city** to keep rejections low. The mode choice does not see the fleet, so the number of
  requests measures the demand in any case. Fleets of 6, 8 and 16 are prepared as well.

| | Neuchâtel (`ntl`) | La Chaux-de-Fonds (`cdf`) |
|---|---|---|
| Stops | 197 stop facilities, 81 names | 234 stop facilities, 105 names |
| Which | every bus stop named "Neuchâtel, …" | every bus stop named "La Chaux-de-Fonds, …" |
| Left out | none | "Brenetets" (460 m from any road) |
| Shuttle + train | 9 platforms of Neuchâtel station | 7 platforms of La Chaux-de-Fonds station |
| Vehicles start at | gare nord | gare |
| Farthest stop from the start, free flow | 7.4 min | 13.1 min |
| Fare zones | 10 | 20 and 21 |

Both: 8 seats, service 09:00–15:15, 10 min maximum wait, 500 m walk, no hub rule, 1.5 × direct + 10 min,
60 s stops, constant −2.25, zone fares, waiting rule 60 min. These are Le Locle's settings, so the result
can be set next to Le Locle and line 108.

## Files

| File | Content |
|---|---|
| `combined_setup/town_line_inputs.py` | new option `--place`: the stops of whole localities, no timetable cut; `--max-move-m` leaves out stops far from a road |
| `results/town_line_inputs/city_ntl_09_15/`, `city_cdf_09_15/` | `drt_stops.xml`, `station_ids.txt`, `fleet_6/8/12/16.xml`, `stops.csv`, `MANIFEST.json` |
| `jobs/piora/city_runs.sh` | writes the config and submits the run; `DRY_RUN=1` only writes and shows it |
| `jobs/piora/collect_outputs.sh` | `shuttle_ntl` and `shuttle_cdf` added to the list of statistics files |
| `combined/service_map_cities.json` | the four services for `measures.py`, `winners_losers.py`, `costs.py` (`--service-map`) |

## Checks done (13 December, local)

- **Stops:** all are stop facilities of the main run's timetable; 32 (Neuchâtel) and 31 (La
  Chaux-de-Fonds) sit on bus-only links and are attached to the nearest road link, at most 144 m and 89 m
  away. 8 and 18 stops have no entry in the fare-zone table (among them the station stops of La
  Chaux-de-Fonds); the fare code then takes the nearest stop with zones, as for the Entre-deux-Lacs stops.
- **Network:** every stop link exists in the fixed network of the combined runs and can be reached from the
  start link and back.
- **Config tool and job script:** `DRY_RUN=1` locally with a stand-in scenario wrote the config with eight
  shuttle modes (four services, each with shuttle + train), the Le Locle timetable and the four fleets. A
  call without a city is refused.

Not checked, because it needs a run: demand, rejections, run time. Two more services with about 430 stops
make the mode choice heavier; the run may take longer than the 2 h 20 min of the earlier ones.

## On Piora (Hatim)

1. Copy `results/town_line_inputs/city_ntl_09_15/` and `city_cdf_09_15/` to `~/abmt/town_line_inputs/`, and
   `jobs/piora/city_runs.sh` and `jobs/piora/collect_outputs.sh` to `~/abmt/jobs/`.
2. Dry run: `cd ~/abmt/jobs && DRY_RUN=1 bash city_runs.sh`
3. Run: `bash city_runs.sh` (1 job, 20 CPUs, 100 GB, piora7, jar `fdffb57`).
4. Collect: `bash collect_outputs.sh comb_c-2.25_e2_l2_ntl12_cdf12`, then copy to `scenario_inputs/runs/`.

## After the run

- `combined/measures.py` and `winners_losers.py` with `--service-map service_map_cities.json`: requests,
  rejections, waits, and who the users were before.
- `investigations/shuttle_potential.py` with this run: take-up by mode and distance in the two cities, next
  to the three earlier cases, and the comparison with the carry-over (347 and 319 trips, ranges 74–490 and
  64–356, shuttle-only trips).
- Requests by stop (`output_drt_boardings_*.csv`) show where in each city the demand arises.

## Limits

- The constant −2.25 was calibrated for the Entre-deux-Lacs shuttle.
- Walking times ignore slopes; both cities are hilly.
- A shuttle added to a full bus network costs money and saves none. The run measures use, not a business
  case.
