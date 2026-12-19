# Le Locle with a shuttle constant of its own

Written 14 December 2026 in Nelli's session for item 12 of `nelli_aenderungsvorschlaege.md`.

**State (14 December, evening): run and analysed.** Hatim submitted the three runs at 12:02 (jobs
104077–104079, all exit 0); his session collected them. Results:
[../combined/results_lelocle_constant.md](../combined/results_lelocle_constant.md). In short: 18% of the
former riders are kept (target 20%), demand is 2.5 times the main run's, 4 vehicles are enough, the former
riders hardly gain, and Le Locle's net saving falls from CHF 1,743 to CHF 993 a day.

## Why

Nelli's objection (items 11 and 12): the constant −2.25 makes the shuttle much less attractive than a bus,
and it was calibrated on add-on feeder services (about 10 requests a day per 1,000 residents, EBuxi and
Kelheim). In Le Locle the shuttle replaces line 342. People who lose their bus know the route and have a
reason to try the shuttle, so a replacement may be used more than an add-on. Her idea: a parameter that
raises the constant where the shuttle replaces a bus line.

## What the evidence says

Mokumflex (Coutinho et al. 2020) is the one real replacement case in our literature: 15.9 passengers a
day where the bus had 78.1, a ratio of 0.20. It can be read in two ways:

| Reading | Measure in our runs | At −2.25 | Constant that gives 0.20 |
|---|---|---|---|
| All shuttle rides against the former boardings | rides / boardings of the 72 removed runs | 0.24 | about −2.45 |
| Former riders who now use the shuttle | share of the 263 trips of the removed runs | 7–9% | about −1.3 |

The first reading was the check of 12 December (decision 7) and −2.25 passes it. The second assumes that
Mokumflex's passengers were mostly its former bus riders; the paper does not say. In our runs most shuttle
riders are new to the line, so the two readings differ.

Share of the former riders kept, from the runs we have: 3.8% at −3.2, 7.2% at −2.4 (first batch), 7.6–8.7%
at −2.25, 14.1% at −1.7. Log-linear from −1.7 with the fitted slope of 0.93, 20% is reached at about −1.3.

## The case

- **Le Locle at −1.3, Entre-deux-Lacs unchanged at −2.25.** Everything else as the main run
  `comb_c-2.25_e2_l2_w`: timetable without the 72 runs of line 342, 10 min maximum wait, 500 m walk,
  1.5 × direct + 10 min, zone fares, waiting rule.
- **Three runs, Le Locle with 4, 5 and 6 vehicles.** Expected demand at −1.3 is about 164 requests a day
  (fit of the first batch: ln requests = 6.304 + 0.925 × constant), against 66 at −2.25, which 2 vehicles
  carry without a rejection. The fleet is the smallest that rejects at most about 4%.
- **Run names:** `comb_e2c-2.25_l4c-1.3_w`, `comb_e2c-2.25_l5c-1.3_w`, `comb_e2c-2.25_l6c-1.3_w`.
- **Shown as a second reading next to the main case, not instead of it.** The higher constant is an
  assumption, not a measurement.

No Java change: `RunAdaptConfigForShuttle --shuttle-constant` takes one value per service.

## Files

| File | Content |
|---|---|
| `jobs/piora/lelocle_constant_runs.sh` | `combined_runs.sh` with one constant per area; run spec `c<edl constant>:<edl vehicles>:c<lelocle constant>:<lelocle vehicles>`; `DRY_RUN=1` only writes and shows the configs |

No new inputs: stops, platforms, timetable and the Le Locle fleets 1–6 are in `$SCENARIO` from the
combined runs. `collect_outputs.sh` and the analysis scripts work as they are (services `edl` and
`lelocle`).

## Check done (14 December, local)

`DRY_RUN=1` with a stand-in scenario: three configs; `alpha_u` is −2.25 in the service block `edl` and
−1.3 in `lelocle`; the three configs differ only in the Le Locle fleet file; a run spec without the `c`
or with a fleet that does not exist is refused. Not checked: anything that needs a simulation.

## On Piora (Hatim)

1. Copy `jobs/piora/lelocle_constant_runs.sh` to `~/abmt/jobs/`.
2. Dry run: `cd ~/abmt/jobs && DRY_RUN=1 bash lelocle_constant_runs.sh`. A diff of one config against
   `config_comb_c-2.25_e2_l2_w.xml` should show only Le Locle's `alpha_u` and fleet file.
3. Run: `bash lelocle_constant_runs.sh` (3 jobs, 20 CPUs and 100 GB each, piora7 and piora8).
4. Collect: `bash collect_outputs.sh comb_e2c-2.25_l4c-1.3_w comb_e2c-2.25_l5c-1.3_w comb_e2c-2.25_l6c-1.3_w`,
   then copy to `scenario_inputs/runs/`.

## After the runs

`combined/measures.py`, `winners_losers.py` and `costs.py` on the three runs next to the main run:
requests, rejections and the fleet; the share of the 263 former trips kept by the shuttle (the target of
this run is about 20%); who is faster and slower; the net saving with the larger fleet.

## Limits

- The constant raises the shuttle's appeal for everyone in Le Locle, not only for the former riders. And
  150 of the 263 former trips also use another line; they can reach the shuttle only with the train (no
  shuttle + bus), so the kept share has a ceiling well below 100% (note from Hatim's session).
- −1.3 is an estimate from three runs and one fitted slope; the kept share may come out between about 15%
  and 25%.
- The larger fleet lowers the saving: 4 vehicles cost CHF 1,500 a day against CHF 750 for 2 (professional
  drivers); line 342 saves CHF 2,493 (central rate).
- Two constants in one model need a justification in the report: the evidence for it is one reading of
  one case.
