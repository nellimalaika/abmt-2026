# Consolidation: Nelli's Le Locle shuttle and Hatim's Entre-deux-Lacs shuttle

ABMT 2026, group 1, 11 December 2026. One picture of both Task 3 shuttles before they go into one
presentation (15 December) and one report (about 15 January).

**Sources.**
- Nelli's side:
  - the chat "Remote chat for Nelli", which Nelli used through Remote Control from 10 December
    (16:06) to 11 December (about 15:30), read in full and not answered;
  - the files that chat wrote on this machine: [le_locle_review.md](le_locle_review.md) (German, sections
    1–6.9), [le_locle_piora.md](le_locle_piora.md) (German), [../le_locle/README.md](../le_locle/README.md)
    and the result folders under `../le_locle/`.
- Hatim's side: [shuttle_progress.md](shuttle_progress.md), [shuttle_code_guide.md](shuttle_code_guide.md),
  [shuttle_main_runs.md](shuttle_main_runs.md), [shuttle_calibration.md](shuttle_calibration.md),
  [shuttle_fleet_runs.md](shuttle_fleet_runs.md), [shuttle_variants.md](shuttle_variants.md) and
  [shuttle_reference_services.md](shuttle_reference_services.md).

**Checked against files:**
- the full-size shuttle figures (rides, rejections, waits) in `drt_customer_stats_le_locle_shuttle.csv` of
  all four fleets;
- the run settings in `output_config.xml` of `lelocle_b0regel`, `lelocle_f8`, `reference` and `c-2.4_f2`
  (`scenario_inputs/runs/`);
- the shuttle's mode-choice code in `../le_locle/le_locle_drt_integration.py`.

The chat's numbers match these files. Nothing else was re-computed.

## In short

- **Two different cases.** Nelli removes 72 runs of bus line 342 in Le Locle (09:00–15:00) and replaces
  them with an on-demand shuttle: the "replace a weak line" case. Hatim adds a shuttle to the
  Entre-deux-Lacs, where no line is removed: the "fill a gap" case. Together they cover both halves of
  the task.
- **Same base model.** Both use the population cloned 10 times from the baseline outputs, the input
  network, 60 iterations, the same random seed and 8-seat vehicles. Both ran on Piora.
- **Different shuttle models.**
  - Nelli's shuttle has no shuttle constant and is valued with the maximum promised times.
  - Hatim's has a constant of −2.4, calibrated to Swiss services, and expected times.
  - Nelli's runs have a rule that drops PT connections with more than 60 minutes' wait before the first
    vehicle. Hatim's runs do not, and the two cases have different reference runs.
- **Results.**
  - Le Locle needs 8 vehicles for about 435 requests in 6 hours (3% rejected).
  - Entre-deux-Lacs needs 2 vehicles for about 83 requests a day (4% rejected).
  - Le Locle's demand per vehicle-hour is four times Hatim's and has not been calibrated.
- **Must be settled before one report:**
  - the shuttle constant;
  - the reference run with or without the waiting rule;
  - the service promise (10 or 15 minutes' maximum wait, travel-time slack, stop time);
  - the fleet rule;
  - costs for Le Locle;
  - one set of measures and one definition of winners and losers.

## Decisions (Hatim, 11 December)

Taken one question at a time after this document was written. Nelli still has to agree where her case
is affected.

1. **One code base.** Both shuttles go into one program. The final runs simulate Le Locle and
   Entre-deux-Lacs together in one run, each as its own mode, and each mode can have its own constant.
   The consolidation is planned first and implemented afterwards.
2. **Shuttle constant −2.4 for both shuttles.** Le Locle uses Hatim's calibrated constant too.
   Mokumflex (Coutinho et al. 2020) serves as a check: the one real replacement case in our literature,
   where the on-demand service kept about 20% of the bus riders (15.9 of 78.1 passengers a day).
   Nelli's existing runs at 0 remain the "treated like a bus" upper case.
3. **Waiting rule on everywhere, 60 minutes.** It applies in the combined run and in its reference.
   Whether it also covers transfer waits is decided after counting the affected trips in the baseline:
   include it if the share is about 1%, like the first-wait rule; otherwise name it as a limitation.
   - **Count (12 December, `combined_setup/transfer_waits.py`, iteration 60, aggregates only).** In the
     cloned reference, 1,297 of 74,416 PT trips (1.74%) wait more than 60 min before the first vehicle and
     1,224 (1.64%) at a transfer; 1,205 of the latter have no long first wait. The two shares are alike, so
     by the criterion above **the rule covers transfer waits too** (implemented: `WaitRuleConfigGroup`,
     `maxTransferWait_min` 60). Long transfer waits peak at 07:00 and 18:00–20:00.
   - **The first-wait rule leaks.** With Nelli's rule on (`lelocle_b0regel`), 972 long first waits remain
     (1.31% of PT trips, down from 1.74%). Possible causes: simulated waits differ from routed ones (the rule
     checks the routed wait), agents not re-choosing in the last iterations, the mode choice keeping PT when
     every alternative is ruled out, the outside/border exemption, missed or full vehicles. Under
     investigation (`docs/long_waits_342.md`). The combined runs report the share again.
4. **Expected shuttle times in the mode choice, for both shuttles.** Hatim's `ShuttlePredictor` (half the
   slack, used first as waiting) with the station wait and the shuttle–train change valued. −2.4 was
   calibrated with this setup. The observed share of the slack is checked for each shuttle in the
   results.
5. **Service promise from cited values, with the maximum wait set per area.** Both shuttles must deliver
   the passenger at most 1.5 × the direct ride + 10 min after booking, and stop for 60 s (Bischoff et al.
   2018). Maximum wait: 15 min in Entre-deux-Lacs (Bern guideline, train connections) and 10 min in
   Le Locle (Cottbus; half the 20-min interval of line 342). This replaces Le Locle's "direct + 5 min
   from booking" and its 15 s stops, which were course defaults without a source (see the evidence
   section). Nelli still has to confirm.
6. **Zone-exact fares for both shuttles (Nelli's method).** The Swiss PT fare calculator prices the whole
   trip as one ticket, shuttle and train together, passes valid, no surcharge. Unlike Nelli's version,
   it also counts the zones the shuttle passes through, not only those of the first and last stop.
   In our two areas no road path passes an extra zone (checked 12 December, see
   [combined_runs.md](combined_runs.md)), so the prices equal Nelli's end-stop method there.
   With decisions 4 and 6, the shuttle is priced and valued like PT. Only its constant, its predicted
   times, possible rejections and its access rules differ.
7. **Recalibration in the combined model.** Once the code is consolidated, the shared constant is
   recalibrated: Entre-deux-Lacs against about 10 requests a day per 1,000 residents, Le Locle checked
   against Mokumflex.
8. **Fleet: in each area, the smallest fleet that rejects at most about 4% of requests** (Colditz: below
   5%). Both areas are sized in one shared series of runs, since the two services do not interact. Order:
   recalibration, fleet series, main run. Bern's 32 passengers per vehicle-day is reported as an
   outcome. Nelli's fleets of 4–10 were run at constant 0 with the old promise and no longer apply, so
   her question "8 or 10" falls away.
9. **Winners and losers only for the groups the shuttle affects, defined the same way in both areas:**
   lost their option (line-342 trips in the window, Le Locle only), gained an option (shuttle trips, both
   areas) and forced losers (rejected agents, both areas). Each trip is compared with the same trip in the
   reference and labelled faster, same or slower. "Same" is a band set from the noise: how much the trips
   of unaffected agents change between runs. Other trips are not classified; the noise band is reported
   as context. One script covers both areas.
   **The 27 trips that wait about 3 hours for line 342 after 15:00 are a model artefact and must be
   investigated** (Hatim). What is known so far (review, section 6.9; code):
   - Waiting costs almost nothing in the mode choice: −0.02 per 10 min (`betaWaitingTime_u_min` −0.02,
     time scale 10 min). Three hours of waiting cost −0.36, less than one transfer (−0.44) and about as
     much as 16 minutes in a vehicle.
   - The mode choice values each trip on its own, so it does not see that a 3-hour wait wrecks the rest of
     the day. Departure times are not re-chosen either.
   - 18 of the 27 wait at a transfer, which the 60-min rule does not cover. 2 have a first wait above 60
     min, which the rule should exclude; perhaps those trips were only rerouted, never re-chosen
     (unchecked).
   - Every person is cloned 10 times, so the 27 trips probably come from only 3–4 sampled trips (in the
     10% runs there were 4).

   Still to check: how many sampled persons lie behind the 27 trips; each trip's chain (first line,
   where the transfer happens, distance to the destination); why neither the shuttle nor walking is
   chosen; whether the trips were ever re-chosen; and how often the baseline has transfer waits above
   60 min (decision 3). **Person ids approved (Hatim, 11 December):** person ids in the agreed trip and leg
   files of the agreed runs may be used to match trips between runs. They stay inside the analysis and
   never appear in tables, outputs or the report.
10. **Costs: a Swiss full-cost bus rate for the replaced line-342 runs.** The shuttle keeps CHF 60 per
    vehicle-hour (professional drivers) and CHF 35 (volunteers), all-in (`shuttle_reference_services.md`,
    section 5). The bus rate must be all-in as well (vehicle, driver, overhead), per bus-km and per
    bus-hour, with production hours that include turnaround time, not just timetable hours. Sources in
    this order: transN's own figures (operating cost divided by bus-km or bus-hours, from cantonal or
    annual reports), then official BAV indicators. The example lines in the BAV benchmarking report
    (CHF 5.24 and 7.16 per bus-km, Rapp Trans 2021) are illustrations, not a rate. The research is done
    in the implementation phase. Reported: for Le Locle, the bus cost saved, the shuttle cost, and the net
    cost per day and per passenger; for Entre-deux-Lacs, the cost per ride, in the same table layout.
    The driverless case stays open until Bösch et al. (2018) is read. Reason: with −2.4, Le Locle
    probably needs 1–3 vehicles (about CHF 750 a day for 2 vehicles over 6.25 h) against roughly
    CHF 1,000–1,600 for the 72 bus runs at CHF 5–8 per km, so whether the shuttle saves money depends on
    the bus rate.
11. **One common set of measures for both cases.**
    - *Time base:* per day, with each shuttle's service hours stated (Le Locle about 6.25 h,
      Entre-deux-Lacs 19.5 h). In Le Locle the shuttle figures are the same per day and per window; trip
      effects after the window (e.g. later trips of aborted agents) count too.
    - *Iterations:* shuttle statistics (requests, rides, rejected share, waits, vehicle-km, empty share)
      are means over iterations 41–60 with their standard deviation. Trip-level comparisons (lost trips,
      winners and losers) use iteration 60 and are read against the noise band of decision 9. The
      combined run's convergence plot checks that 41–60 is still settled with the new promise and the
      waiting rule.
    - *Lost trips:* one definition, the change in completed trips a day by residents of the study area
      against the reference, with the noise band. Trips lost because a rejected agent is aborted are
      shown separately.
    - *Demand:* requests a day per 1,000 residents in both areas. Le Locle also gets the share of former
      line-342 riders the shuttle keeps (the Mokumflex check of decision 7).
    - *Efficiency:* rides per vehicle-hour in both areas. Bern's 32 passengers per vehicle-day is given
      with the service hours next to it, since a vehicle-day is 6.25 h in Le Locle and 19.5 h in
      Entre-deux-Lacs.
12. **The five Le Locle runs on Piora are accepted and kept until hand-in.** Jobs 102136–102140 (submitted
    on 11 December by the Claude in Nelli's chat after Nelli's three confirmations) stand. Their outputs in
    `/scratch/hatim1709/abmt_shuttle/lelocle_*` (about 15.4 GB) stay until the report is handed in
    (about 15 January): the events are needed for the 27-trip investigation (decision 9) and the
    stuck-agent count, and these runs are the only place those trips exist. After hand-in, all project
    outputs on `/scratch` are cleaned up in one step, by Hatim or with his explicit OK. From now on every
    job under Hatim's Piora account needs Hatim's own three confirmations, also when Nelli works in a
    session. Whether Piora purges `/scratch` automatically is unchecked; the agreed files in
    `scenario_inputs/runs/lelocle_*` are the durable copy.
13. **Java in the fork, analysis in the team repository.**
    - *Java:* one generalised shuttle package on the `shuttle` branch of the fork
      `Hatim1709/abmt2026-projectcode`, configured once per service (Le Locle, Entre-deux-Lacs), each
      with its own mode names, constant, stops, service promise and fleet. The Java written into
      `le_locle_drt_integration.py` is retired. Piora builds only from a pushed commit, and every run
      records the commit hash.
    - *Analysis, job scripts and documents* for both areas: team repository `nellimalaika/abmt-2026`,
      folder `assignment3_analysis/`. First the local clone pulls the 7 commits it is behind (state on
      12 December; it also has an uncommitted change to the top-level `README.md` that is not from this
      consolidation). Before the first commit every file is checked for person ids (decision 9) and for
      large or personal-data outputs; a `.gitignore` keeps run outputs out.
    - *Commits:* Hatim's sessions commit and push with Hatim's OK each time; Nelli commits her own
      changes or reviews ours. The report cites both commit hashes.
    - *Condition:* Nelli confirms that the `le_locle/` copy on this machine is her current version before
      it is moved, so nothing from her Mac is lost.
    - Found while checking: the team repository has Nelli's `ABMT_Neuchatel_Step16_PTOccupancy.py` and
      `ABMT_Neuchatel_Step17_CandidateZones.py` (29 November), probably her line-selection analysis
      (question 13).
14. **Remaining Le Locle checks are folded into the plan.**
    - *On the old runs, as part of the 27-trip investigation (decision 9; events kept, decision 12):*
      count the stuck agents and trace the 771 s wait (above the 600 s limit, the same in every fleet).
      Both causes could carry over to the combined model, which uses the same MATSim DRT module. No new
      simulations are needed for this step.
    - *On the combined runs:* the causes script (`le_locle_ursachen_342.py`) runs on the Le Locle part,
      and the output transit schedule is added to the files collected from every run. Stuck agents and
      waits above the promised maximum are counted in every run, in both areas. Line 342's bus figures
      (wait, ride, passenger-km) are recomputed from the combined reference, in the measures of
      decision 11.
    - *Transfer waits:* decided with decision 3.
    - Not repeated on the old runs: the causes script and the bus figures, since they would describe a
      setup that decisions 2–5 replace.
15. **Nelli's line screening goes into the report as Le Locle's selection method; her routing model does
    not.** The screening (82 PT lines, 566 route variants, 1,378 time windows, 103 candidates, then line
    342 from 09:00 to 15:00) stands next to Hatim's gap analysis for Entre-deux-Lacs (`gap_analysis.md`),
    so the report's storyline is "fill a gap" and "replace a weak line", each with its own selection
    step. Condition: Nelli pushes the version that gives these numbers and Le Locle, and they reproduce
    from agreed files. The version on GitHub (`ABMT_Neuchatel_Step16_PTOccupancy.py`,
    `ABMT_Neuchatel_Step17_CandidateZones.py`, 29 November) names five other zones (Béroche 630,
    Côte-aux-Fées 392, La Brévine 382, Les Brenets 385, Le Landeron 526). The separate routing model
    (16,310 links, 231 turn restrictions, nine stops, 81 stop pairs) is left out: the simulation does not
    use it, and its nine stops would contradict the 33 stop IDs in the results. If the 103 candidates
    include lines in Entre-deux-Lacs, both cases can share one selection map.
16. **English for everything that stays in use; the record of the old runs stays German.**
    - Le Locle scripts that carry over into the combined analysis (timetable cut, vehicles and stops,
      line-342 count, causes script) are translated as they move: names, comments, printed and plotted
      labels, output names. Scripts that are replaced (winners and losers by the common script of
      decision 9; packaging and Java by the fork, decision 13) are not translated.
    - Everything new is written in English: common scripts, the 27-trip investigation, the log of the
      combined runs.
    - `le_locle_review.md`, `le_locle_piora.md` and the old result files (`ergebnisse_*`,
      `gewinner_verlierer_*.json`, `ursachen_*.json`, `stehen_geblieben.txt`) stay German as the record of
      the old runs; this document's section (a) is their English summary and index.
    - Claude translates during implementation; Nelli reviews the translated scripts, since they carry her
      logic.

## Implementation plan (draft, 12 December, 01:15)

**Target (Hatim):** reconcile the code and finish the combined runs by the end of "tomorrow". Read here
as Sunday 13 December; the plan aims at Saturday evening so that Sunday is the buffer for one
correction cycle.

| When | Stage | Needs Hatim |
|---|---|---|
| Night | 0a. Baseline count of transfer waits above 60 min (decision 3), local files | no |
| Night | 1. Java in the fork, local only: services generalised, Le Locle ported, expected times, zone-exact fares with zones passed through, waiting rule; unit tests and the local smoke test with both services; configs and job scripts dry-run | no (no commit) |
| Night, in parallel | 0b. 27-trip investigation, local part (decisions 9, 14); 2. analysis scripts for measures, winners and losers, costs, tested on the old runs' files; 3. bus cost rate | no (no commit) |
| Saturday morning | Review; commit and push the fork; build the JAR on Piora; sync and dry-run the jobs; Nelli's agreement to decisions 2, 5, 6 | yes: OK per commit, Piora |
| Saturday about noon | One batch of cloned runs: combined reference, fleet series at −2.4 (one fleet per area in each run), two flank constants for the recalibration | yes: submission (own three confirmations) |
| Saturday evening | Demand against 10 per 1,000 and Mokumflex, fleet choice per area, main run = the chosen pair from the series, results | no |
| Sunday | Buffer: one more batch if −2.4 misses the target or the chosen pair was not run; events part of the 27-trip investigation | yes: submission |

**Status of stage 1 (12 December, night):** code, tests, smoke test and job scripts are done locally,
nothing committed; see [combined_runs.md](combined_runs.md). Stage 0a is recorded under decision 3.
**Update (12 December, afternoon):** Hatim's second question round is built and tested locally too
(substitute trip after a rejection, vehicles by line class, timetable-based speeds on the slow artificial
links, DMC cache by departure time, waiting-rule check for plans that bypass mode choice). Still nothing
committed; the next steps (commit, jar, Piora) need Hatim's OK. See "Decisions of 12 December" in
[combined_runs.md](combined_runs.md).

Recalibration and fleet series run in one batch, since the mode choice does not see the fleet: the
series shows directly whether −2.4 still meets the target, and the flank runs give the correction if
not. The team repository's 7 new commits on `main` (Nelli) are now the base of branch `assignment3`
(12 December), which holds `assignment3_analysis/` and a short Assignment 3 section in Nelli's new
`README.md`; merging it into `main` is still open.

## Evidence for Le Locle's service promise (research, 11 December)

Nelli describes her values as heuristics that sounded plausible. All three turn out to be the
course's default DRT settings: eqasim's `AdaptConfigForDrt` sets a 600 s maximum wait, α 1.5, β 300 s
and a 15 s stop time (`core/.../drt/utils/AdaptConfigForDrt.java`, line 82 onwards). Nelli lowered
α to 1.

| Value as run in Le Locle | Evidence | Verdict |
|---|---|---|
| Maximum wait 10 min | Cottbus, where DRT replaces all PT (buses every 20 min to 2 h): 10 min, chosen so DRT clearly beats the long bus intervals (Bischoff et al. 2018). Berlin-Heiligensee, where DRT replaces bus lines running every 20–30 min: 10 min gave 5% rejections, 12 min was chosen (Leich & Bischoff 2018). Lusatia: expected wait 5 min inside the town of Hoyerswerda, 10 min around it, 15 min the highest acceptable (Meinhardt et al. 2026). Line 342 served each branch every 20 min, so a passenger arriving at random waited 10 min on average. | Justified |
| Arrival at most direct ride + 5 min after booking (α 1, β 300 s) | β 5 min occurs in Colditz and in Lu & Kühnel's strict reference case, both with α 1.5. No source uses α 1. Cottbus and Heiligensee use 1.5 × direct + 10 min. MATSim counts this limit from the booking (Lu & Kühnel 2024, eq. 2), so wait and detour together get 5 min. That is stricter than Lu & Kühnel's reference, which they call "relatively strict": 5 min wait with 1.5 × + 5 min. | Not justified as implemented |
| Stop time 15 s | Cottbus: 60 s per stop, whatever the number of passengers (Bischoff et al. 2018). A CASPT 2025 paper reportedly uses 30 s per pickup (search summary only, not read). No source found for 15 s. | Not justified; 60 s now has a citation |

Further findings:

- Hatim's own rule gains a citation: Cottbus uses exactly 1.5 × direct + 10 min.
- In Lu & Kühnel's Kelheim scenario, raising the maximum wait from 5 to 10 min cuts the fleet needed by
  about 20%. In rural Vulkaneifel, the maximum wait matters more than the detour limit.
- Lu & Kühnel add a separate limit on ride time, counted from pickup, plus a limit on how late the
  pickup may slip. That would implement Nelli's original intent exactly: 10 min wait, ride at most
  direct + 5 min. Whether the course's MATSim version (2026.0-2025w33) offers it has not been checked.
- Other replacement cases worth citing, not yet read in full:
  - Gronau: the whole town bus service was switched to on-demand, and the data were later used to plan
    a new line network.
  - Schorndorf: an on-demand bus replaced two lines in 2018.
  - Mühldorf am Inn: an ioki study compares the town bus with on-demand service.

Sources:
- Bischoff, J., Führer, K., Maciejewski, M. (2018). Impact assessment of autonomous DRT systems.
  Transportation Research Procedia (mobil.TUM 2018).
  https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2018/18-04/BischoffFuehrerMaciejewski2018DRTCottbus.pdf
- Leich, G., Bischoff, J. (2018). Should autonomous shared taxis replace buses? A simulation study.
  Transportation Research Procedia (mobil.TUM 2018).
  https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2018/18-05/LeichBischoff2018DRTLastMileHeiligensee.pdf
- Lu, C., Kühnel, N. (2024). To wait or to cruise: the trade-off between waiting time and detours for
  service efficiency in ride-pooling systems. Preprint. https://doi.org/10.14279/depositonce-21472
- Meinhardt, S., Lu, C., Nagel, K. (2026). Reconnecting rural communities: the potential of demand
  responsive transport in Lusatia, Germany. VSP working paper 26-05.
  https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2026/26-05/MeinhardtEtAl2026ReconnectionRuralCommunities.pdf
- Leads only: CASPT 2025 paper 88 (https://orbilu.uni.lu/bitstream/10993/67443/1/CASPT2025_paper_88.pdf);
  Gronau (https://kommunal.de/on-demand-verkehr-kommunen-aus-finanzierung); Schorndorf
  (https://www.dlr.de/en/fk/research-and-transfer/projects/vehicle-systems-and-technology-assessment/reallabor-schorndorf-flexible-and-demand-responsive-local-transport-with-on-demand-buses);
  Mühldorf (https://muehldorf.de/files/ioki-mobilitaetsanalyse.pdf).

## (a) Nelli's work

### a.1 Problem and study area

- **Choice of line.** Before the chat, Nelli analysed 82 PT lines, 566 route variants and 1,378 time
  windows in the canton, and found 103 candidates for replacement. She chose Le Locle, bus line 342
  (`92-342-j26-1`), from 09:00 to 15:00. Source: her hand-over text in the chat (10 Dec).
- **The line in the window.**
  - 72 runs on four route variants (28.H, 30.H, 32.R, 35.R), 18 each, one every 20 minutes per variant.
  - 612 stop calls, about 200 bus-km and 9.9 timetable hours (about 2 buses in service).
  - 26 stop locations (33 stop IDs) on two branches, Communal and Chemin des Dolines.
  - Source: review, sections 2, 3.4 and 6.1; chat, 10 Dec.
- **Riders.**
  - 10% sample: 25 boardings (23 trips of 21 agents).
  - Cloned run `lelocle_b0regel`: 288 boardings (276 trips of 254 agents).
  - The line mainly serves trips to the centre and to the station. The day's busiest hours lie
    outside the window (17:00: 16 boardings in the sample).
  - Source: review, sections 3.4, 3.7 and 6.9.
- **Idea.** On-demand shuttles as part of the PT network, mainly as a feeder to Le Locle station.

### a.2 Design

| Topic | Le Locle shuttle | Source |
|---|---|---|
| Intervention | The 72 runs of line 342 that leave their first stop between 09:00 and 14:59 are removed. Runs starting before 09:00 still run, runs starting at 14:xx are gone after 15:00 too | review 3.4; `le_locle_szenario_fahrplan.py` |
| Stops | The 33 stop IDs (26 locations) of the removed runs. The "nine stops" of the earlier routing model are not used in MATSim | review 2, 3.4; `drt_halte_2561823.xml` (SHA-256 in `le_locle_piora.md`) |
| Who may use it | Shuttle only: both trip ends within 500 m straight line of a stop. Shuttle + train: exactly one end within 500 m, and the trip contains a rail leg via one of the 4 Le Locle rail stop IDs. Shuttle + bus is not allowed. Outside/border activities and freight are excluded | review 3.4; Java in `le_locle_drt_integration.py` |
| Hub rule | None | as above |
| Hours | Service 09:00–15:15, bookings until 15:00 | review 3.5 |
| Service promise | Wait at most 10 min (600 s); arrival at most direct ride time + 5 min (α 1, β 300 s); requests that cannot meet it are rejected | `output_config.xml` of `lelocle_f8` |
| Stop time | 15 s | as above |
| Transfer buffer at the station | 5 min, no guaranteed connection | review 3.5 |
| Vehicles | 8 seats (decided by Nelli on 10 Dec: typical vans), all starting at Le Locle station (link 1781816) | chat 10 Dec; `le_locle_piora.md` |
| Fleet | 1 and 2 (10% runs); 4, 6, 8 and 10 (full size). No final choice written down yet | review 6.1, 6.8 |
| Fare | Normal PT fare over the zones of the shuttle stops, priced together with the train ticket; no surcharge | review 3.5; Java (pricing proxy) |
| Mode choice | PT utility with the maximum promised times: 10 min wait, direct ride + 5 min, plus 5 min buffer counted as wait for shuttle + train. A shuttle + train trip is valued as one PT trip with one line switch. No shuttle constant | review 3.5; `ShuttlePredictor`, lines 380–411 |
| Waiting rule | PT connections whose first vehicle leaves more than 60 min after arrival at the stop are not available in mode choice (`--max-first-wait-min 60`). Applies to `pt` and to shuttle + train with a PT vehicle first, in the reference run as well. Trips with border or outside activities are exempt | review 6.6 |

### a.3 Code and where it lives

- **Scripts.** 14 Python scripts and a README in
  [`../le_locle/`](../le_locle/README.md) on Hatim's machine.
  - 9 came in Nelli's hand-over ZIP (10 Dec).
  - 5 were added in the chat: `le_locle_gewinner_verlierer.py`, `le_locle_ursachen_342.py`,
    `le_locle_abbildung_nachfrage.py`, `le_locle_piora_paket.py` and `le_locle_smoke_agents.py`.
  - The chat changed several of the 9 (8 seats, 60 iterations, waiting rule, Piora options).
  - Nelli's working copy is on her Mac: scripts in `~/Downloads/assignment3_analysis/le_locle/`, runs in
    `~/Desktop/ETH/Agentbased/le_locle_shuttle/`.
- **Java.**
  - Class `LeLocleShuttle` (package `org.eqasim.switzerland.ch_cmdp`), stored as a text block inside
    `le_locle_drt_integration.py` and compiled by it. It is an extension of its own; the course code is
    unchanged.
  - The waiting rule (`FirstWaitConstraint`) is part of it.
  - On the Mac it is compiled against the course JAR `switzerland-2.0.0.jar`. On Piora it is compiled
    against Hatim's `switzerland-c2dbac9.jar` (fork Hatim1709/abmt2026-projectcode, branch `shuttle`).
  - Source: review 3.8; `le_locle_piora.md`, Tests.
- **Piora.**
  - The package was built in [`../results/le_locle_piora/`](../results/le_locle_piora/) (Java source,
    timetable without the 72 runs, stops, fleets, `MANIFEST.json`).
  - Job scripts: [`../jobs/piora_le_locle/`](../jobs/piora_le_locle/); local smoke test:
    `../jobs/run_le_locle_smoke_test.sh`.
  - On Piora the package is in `~/abmt/le_locle/`, the five configs `config_lelocle_*.xml` are in the
    scenario folder, and the outputs are in `/scratch/hatim1709/abmt_shuttle/lelocle_*`.
- **Repository.**
  - The chat gave Nelli `git` commands to push `assignment3_analysis/le_locle/` to the team repository
    abmt-2026 (10 Dec). Whether she pushed is not known.
  - On this machine `assignment3_analysis/` is untracked, and the local `origin/main` has no Le Locle
    files (not fetched since).
  - Nothing was committed or pushed from the chat.

### a.4 Runs

| When | Where | Runs | Sample, iterations | Setting | Status |
|---|---|---|---|---|---|
| 7 Dec | Mac | `B0_referenz_20261207_142709_329830` | 10%, 60 | Reference, calibration off, baseline output network | done; source of the 10% comparisons |
| 8 Dec | Mac | `S_integration_20261208_211720_806013`: 1 or 2 vehicles × 6 or 18 seats | 10%, 2 | First integration | done; superseded (2 iterations only) |
| 10 Dec | Mac | `S_integration_20261210_173456_258361`: `S1_8plaetze`, `S2_8plaetze` | 10%, 60 | 8 seats, 1 or 2 vehicles | done; review 6.1–6.5 |
| 10 Dec, evening | Mac | `S_integration_20261210_222057_383113`: `B0_wartezeitregel`, `S1_8plaetze`, `S2_8plaetze` | 10%, 60 | Waiting rule 60 min, new reference | done; review 6.7 |
| 11 Dec, 01:15–03:35 | Piora, Slurm jobs 102136–102140 | `lelocle_b0regel`, `lelocle_f4`, `lelocle_f6`, `lelocle_f8`, `lelocle_f10` | cloned ×10, 60 | Waiting rule 60 min; 4–10 vehicles; base config `config_reference.xml` of Hatim's cloned runs; 20 cores, 8 DRT threads | done (1:56–2:20 h, at most 52 GB); review 6.8–6.9 |

- **Who submitted the Piora runs.** The Claude in Nelli's chat, under Hatim's Piora account, after three
  separate confirmations from Nelli that the runs read personal data (chat, 11 Dec). Source:
  `le_locle_piora.md`, header.
- **What is still on Piora.** The events files (several GB per run) and the plan and person files stay
  in `/scratch`. The agreed output files were collected to `scenario_inputs/runs/lelocle_*`.
- **10% and full-size runs are not the same setup.** The 10% runs used the baseline output network
  with calibration off. The full-size runs use the input network, with the network calibration
  applied once at start, as in Hatim's runs.

### a.5 Results

**10% sample, iteration 60** (review 6.1, 6.4 and 6.7; ×10 for a day):

| | Bus 342 (09–15) | 1 vehicle, no rule | 2 vehicles, no rule | 1 vehicle, rule | 2 vehicles, rule |
|---|---|---|---|---|---|
| Requests | – | 40 | 40 | 42 | 42 |
| Rides | 25 boardings | 28 | 37 | 29 | 41 |
| Rejected | – | 30% | 7.5% | 31% | 2.4% |
| Mean wait | 7.4 min | 2.8 min | 2.6 min | 3.1 min | 2.4 min |
| Vehicle-km | 200 | 57 | 70 | 58 | 74 |

- **Former bus trips with 2 vehicles and the rule:** 24 trips.
  - 12 use the shuttle, 6 of them alone and 6 with the train. 4 walk, 6 take other PT lines, 2 ride as
    passengers.
  - Mean change −2.4 min (median −0.5). 11 trips faster, 6 the same, 7 slower.
  - Without the rule the mean change was +28.0 min, driven by 4 trips waiting about 3 hours for the
    first run after 15:00. The rule removed them.
- **Causes** (review 6.5, 6.7).
  - The service area is not the problem: all trips that leave the area go more than 5 km.
  - The losers are trips that could have used the shuttle + train but kept other PT lines. Two pieces
    of code act together:
    - eqasim's PT utility gives no weight to the wait before the first vehicle;
    - the shuttle is valued with its maximum times.

**Full size (cloned ×10), iteration 60, against `lelocle_b0regel`** (review 6.8, 6.9; checked against
`drt_customer_stats_le_locle_shuttle.csv`):

| | 4 vehicles | 6 vehicles | 8 vehicles | 10 vehicles |
|---|---|---|---|---|
| Requests (rides + rejections) | 434 | 433 | 436 | 437 |
| Rides | 377 | 404 | 422 | 431 |
| Rejected | 57 (13%) | 29 (7%) | 14 (3%) | 6 (1%) |
| Rejected, mean of iterations 51–60 | 16% | 7% | 3% | 1% |
| Mean / median / 95th pct. wait | 2.6 / 2.5 / 4.8 min | 2.4 / 2.4 / 4.8 min | 2.2 / 2.1 / 4.6 min | 2.0 / 1.9 / 4.5 min |
| Longest wait | 771 s | 771 s | 771 s | 771 s |
| Mean ride | 2.9 min, 1.3 km | 2.9 min, 1.3 km | 3.0 min, 1.3 km | 3.0 min, 1.3 km |
| Vehicle-km (empty share) | 414 (29%) | 433 (26%) | 439 (23%) | 447 (21%) |
| Vehicle-hours in service | 25 | 37.5 | 50 | 62.5 |
| Rides sharing the vehicle | 77% | 76% | 76% | 74% |
| Completed trips lost against the reference | 149 | 66 | 29 | 4 |

- **Demand.**
  - About 435 requests in every fleet: the mode choice does not see the fleet.
  - 267–269 of the shuttle trips continue by train.
  - The bus had 288 boardings in the same window. The shuttle carries 1.3–1.5 times as many rides and
    drives about twice the bus-km.
- **Former bus trips, 8 vehicles** (276 trips).
  - 67 use the shuttle alone (−8.9 min).
  - 33 use the shuttle with the train (+1.7 min).
  - 85 take other PT lines (+16.5 min; 61 of them slower).
  - 31 ride as car passengers, 24 walk and 8 drive.
  - 27 take a line-342 run after 15:00 (+170 min). For 18 of them the long wait is at a transfer,
    which the rule does not cover.
  - Mean +15.2 min, median −0.1 min. Without the 27 trips: −1.7 min.
- **Where the 422 shuttle trips come from** (8 vehicles).
  - 148 other PT, 125 car passenger, 100 line 342, 34 car, 15 walk.
  - The former car-passenger and car trips get 37 and 31 min longer. The review calls this the
    strongest sign that the model values the shuttle too favourably for them.
- **Mode balance** against the reference. PT without shuttle loses about 190 trips; car and car
  passenger together lose 225–265, in all four fleets.
- **Proposed in the chat, not yet in the review (11 Dec, waiting on Nelli).** Nelli pointed out that a
  faster walk, car or car-passenger trip is not a gain: those options existed before, and the person
  chose the bus anyway. With that reading, of the 276 former bus trips:
  - 100 use the new service (61 faster, 29 the same, 10 slower);
  - 175 fall back to an option they had before, so they are worse off or at best equal (89 of them
    also slower);
  - 1 is not completed.

  The chat asked Nelli whether to rewrite review sections 6.7 and 6.9 this way. She has not answered
  yet.
- **Figure.** `../le_locle/ergebnisse_8plaetze_60it/abb_nachfrage_1_vs_2_fahrzeuge.png` (requests and
  rides per iteration, 10% runs, English labels). There is no figure for the full-size runs yet.

### a.6 Decisions Nelli took in the chat

1. 8 seats instead of 6 and 18 (10 Dec).
2. 60 iterations, first on the 10% sample on her Mac (10 Dec).
3. Not to extend the service to all of Le Locle with 4 vehicles. She first had the causes checked,
   which showed the area is not the problem (10 Dec).
4. To correct the model with the waiting rule, not only to describe the limit ("Weg 2", 10 Dec). The
   limit is 60 minutes, as the chat recommended against 30.
5. To continue the 2-vehicle case with the rule at full scale "as Hatim did" (11 Dec).
6. To run it on Piora under Hatim's account, confirmed three times (11 Dec, about 01:10).

No fleet size was chosen. The chat suggested answering the fleet question with the rejection rates
(8 vehicles: 3%, 10 vehicles: 1%) and naming the two model problems as limitations.

### a.7 Open points on Nelli's side (from the review and the chat)

- Shuttle valued too favourably for former car and car-passenger trips (159 of 422 shuttle trips, +31
  to +37 min).
- 27 trips wait about 3 hours for a line-342 run after 15:00, mostly at a transfer. Ideas: extend the
  rule to transfer waits; check whether these trips were never re-chosen in 60 iterations.
- Why 85 former bus trips use other lines at full size. `le_locle_ursachen_342.py` needs the run's
  output transit schedule, which was not collected.
- Longest wait of 771 s, above the 600 s limit, in every fleet and independent of the fleet.
- Number of stuck agents per full-size run. It needs the events on Piora. The lost completed trips are
  only an approximation.
- The bus figures in review 6.1 (wait, ride, passenger-km of line 342) come from the course baseline,
  not from a reference with the rule.
- About 140 trips leave car and car passenger without using the shuttle. They are not traced.
- All vehicles start at one link at the station.
- The winners/losers wording (a.5, last point).

### a.8 Files Nelli's work produced

| Where | What |
|---|---|
| `docs/le_locle_review.md` | Review and all results, German, sections 1–6.9 |
| `docs/le_locle_piora.md` | Piora setup, tests and run log, German |
| `le_locle/README.md`, `le_locle/*.py` | Scripts (14) and how to run them, German |
| `le_locle/ergebnisse_8plaetze_60it/` | 10% runs without the rule: aggregate statistics, figure |
| `le_locle/ergebnisse_8plaetze_60it_wartezeitregel/` | 10% runs with the rule: statistics, winners/losers and causes JSON |
| `le_locle/ergebnisse_piora_voll_60it_wartezeitregel/` | Full-size runs: statistics, `gewinner_verlierer_f4/f6/f8/f10.json` |
| `results/le_locle_piora/`, `jobs/piora_le_locle/`, `jobs/run_le_locle_smoke_test.sh` | Piora package, job scripts, smoke test |
| `scenario_inputs/runs/lelocle_*` (project root) | Collected output files of the five full-size runs (agreed files only) |
| Piora `~/abmt/le_locle/`, `/scratch/hatim1709/abmt_shuttle/lelocle_*` | Package, configs, full outputs incl. events |
| Nelli's Mac | Working copies of runs and scripts |

## (b) Side by side

### Study area and problem

| | Le Locle (Nelli) | Entre-deux-Lacs (Hatim) |
|---|---|---|
| Problem | Weakly used bus line: too much supply | Rural area with infrequent PT: too little supply |
| Intervention | Line 342 removed 09:00–15:00, shuttle replaces it | Shuttle added, no line removed |
| Task point "remove/adjust lines" | covered | not covered |
| Area | Small town area along line 342 (26 stop locations) | 7 villages, 8,390 model residents |
| Role of the train | Feeder to Le Locle station | Feeder to 3 stations |

### Design

| | Le Locle | Entre-deux-Lacs |
|---|---|---|
| Stops | 33 IDs at 26 locations, those of the removed runs | 33: 28 existing + 5 new, every home within 550 m |
| Access | 500 m straight line to any stop | 550 m to a stop |
| Hub rule | none | shuttle-only trips start or end at one of 13 hubs (open variant: no change in demand) |
| Shuttle + train | via 4 rail stop IDs at Le Locle | via 5 platforms at 3 stations |
| Hours | 09:00–15:15 | 05:00–00:30 |
| Maximum wait | 10 min | 15 min |
| Travel-time promise | direct + 5 min (α 1, β 300 s) | 1.5 × direct + 10 min |
| Stop time | 15 s | 60 s |
| Seats | 8 | 8 |
| Fleet chosen | not yet (4–10 tested; 8 gives 3% rejected) | 2 |
| Fare | PT fare over the shuttle stops' zones, with the train ticket | CHF 4.40 / 2.30 for shuttle only; shuttle part free with a train ticket; no surcharge (CHF 2.50 tested) |

### Model settings

| | Le Locle | Entre-deux-Lacs |
|---|---|---|
| Population | cloned ×10 from baseline outputs (Hatim's `prepare.sbatch`, 9 Dec) | same |
| Network | input network, network calibration applied once at start | same |
| Iterations | 60 | 60 |
| Random seed | 518745 | 518745 |
| Reference run | `lelocle_b0regel` (with waiting rule) | `reference` (no rule) |
| Shuttle constant | none (PT constant only) | −2.4, calibrated to about 10 requests a day per 1,000 residents (six 10% runs, confirmed by 11 cloned runs) |
| Shuttle times in mode choice | maximum promised times: wait 10 min, ride direct + 5 min | expected: half the slack, first as wait (about 6 min), rest as detour |
| Wait at the station (shuttle + train) | valued: 5 min buffer plus the routed wait after the shuttle | valued (`valueStationWait`, added 10 Dec) |
| Change shuttle ↔ train | valued: the whole trip is one PT trip with one line switch | valued (`valueTransfer`, PT line-switch term −0.438, added 10 Dec) |
| Wait before the first PT vehicle | not valued (eqasim), but connections over 60 min excluded by the rule | not valued (eqasim), no rule |
| Rejected requests | agent aborted for the day | same |

### Runs

| | Le Locle | Entre-deux-Lacs |
|---|---|---|
| 10% runs | 6 (1 and 2 vehicles, with and without rule) + 2 references | 6 calibration runs + timing run |
| Cloned runs | 5 (reference + 4 fleets) | 5 main runs (constant 0), 11 fleet runs (constants −2.4, −1.7, −3.2), 4 variants |
| Code version on Piora | `LeLocleShuttle`, compiled against `switzerland-c2dbac9.jar` | fork branch `shuttle`, `c2dbac9` |

### Results (main case of each)

| | Le Locle, 8 vehicles | Entre-deux-Lacs, 2 vehicles, −2.4 |
|---|---|---|
| Requests | 436 in 6 hours | 83 a day (19.5 hours) |
| Rejected | 3% | 4% |
| Mean wait | 2.2 min | 5.5 min |
| Mean ride | 3.0 min, 1.3 km | 5.1 min |
| Vehicle-km (empty share) | 439 (23%) | 505 (56%) |
| Rides per vehicle-hour | 8.4 (422 / 50 h) | 2.1 (80 / 39 h) |
| Rides sharing the vehicle | 76% | 23–33% |
| Shuttle + train share of shuttle trips | 61% (258 of 422 trips) | about 40% (32–34 of 77–80 trips) |
| Where riders come from | 59% PT (incl. line 342), 38% car or car passenger | 45–57% car, 19–26% PT, 21–25% bike |
| Winners and losers | done for former line-342 trips | not done and not planned: the shuttle only adds a service, so nobody loses an option; the only forced losers are rejected agents, about 3 a day |

**Costs.** Hatim's cost rates (CHF 60 per vehicle-hour with professional drivers, CHF 35 with volunteers;
every vehicle counted for its full service hours) applied to Le Locle. These are this document's
calculation, not Nelli's.

| | Vehicle-hours | Cost a day, professional / volunteers | Cost per ride, professional / volunteers |
|---|---|---|---|
| Le Locle, 4 vehicles | 25 | CHF 1,500 / 875 | CHF 4.0 / 2.3 |
| Le Locle, 6 vehicles | 37.5 | CHF 2,250 / 1,313 | CHF 5.6 / 3.2 |
| Le Locle, 8 vehicles | 50 | CHF 3,000 / 1,750 | CHF 7.1 / 4.1 |
| Le Locle, 10 vehicles | 62.5 | CHF 3,750 / 2,188 | CHF 8.7 / 5.1 |
| Entre-deux-Lacs, main case (2 vehicles) | 39 | CHF 2,340 / 1,365 | CHF 29 / 17 |
| Entre-deux-Lacs, constant 0, 6 vehicles | 117 | CHF 7,020 / 4,095 | CHF 7 / 4 |

- Le Locle's cost per ride is close to Hatim's uncalibrated constant-0 case. Hatim's documents treat
  that case as an upper bound for demand (shuttle_fleet_runs.md, Costs).
- The bus it replaces runs about 10 timetable hours and 200 km in the window. Neither side has a cost
  rate for the bus yet, so the saving is not computed.

## (c) What conflicts or must be harmonised

Ordered by weight. Each point says what differs and what has to be decided before one report and one
presentation can use both cases.

1. **Shuttle constant.**
   - **What differs.** Hatim calibrated −2.4 (Swiss references: about 10 requests a day per 1,000
     residents). Nelli has none, which makes her shuttle a "treated like a bus" case.
   - **How strong the constant is.** In Entre-deux-Lacs, −2.4 cut demand from about 800 to about 85 a
     day.
   - **What points to over-valuation in Le Locle.** 159 shuttle trips come from car and car passenger
     and get 31–37 minutes longer. The demand per vehicle-hour is four times Entre-deux-Lacs'.
   - **Why it is not a simple copy.**
     - A constant for the booking hurdle would also apply to the former bus riders, who today need no
       booking.
     - Hatim's target (residents per 1,000) is not defined for a replacement service.
   - **Options:**
     - (a) run Le Locle at −2.4 as well (new full-size runs);
     - (b) keep Le Locle at 0 and present it as the upper case, with the reason;
     - (c) run −2.4 as a Le Locle sensitivity case.

   The choice changes Le Locle's demand, fleet and costs, so it comes first.
2. **Shuttle times in the mode choice.**
   - **What differs.** Maximum promised times (Nelli) against expected times (Hatim).
   - **Double counting.** Nelli's predictor adds the maximum wait (10 min) on top of the maximum travel
     time. By the reading in Hatim's code guide, that travel time already contains the wait, and the
     guide calls this double counting in eqasim's default predictor.
   - **Size of the effect.** Waiting weighs little in the calibrated utility (−0.02 per 10 min), so the
     main effect is the extra 5 minutes of ride (about −0.12). It is small next to a constant, but the
     report must describe one method or explain two.
3. **Reference run and the waiting rule.**
   - **What differs.** Le Locle is compared with `lelocle_b0regel` (rule on), Entre-deux-Lacs with
     `reference` (rule off). Population, network and seed are the same.
   - **Effect of the rule.** It lowers the canton's PT share at iteration 60 from 7.98% to 7.93% (about
     −0.5% of PT trips).
   - **Why only Le Locle has it.** Removing a line for six hours makes the free first wait visible.
     Entre-deux-Lacs removes nothing.
   - **Options:**
     - (a) keep two references and describe the rule as a Le Locle correction;
     - (b) rerun Hatim's reference and main case with the rule, for one model.
   - **Also note:** the rule does not cover transfer waits (27 trips in Le Locle).
4. **Service promise.**
   - **What differs.** Maximum wait 10 against 15 minutes, travel-time slack direct + 5 min against
     1.5 × direct + 10 min, stop time 15 against 60 seconds.
   - **Which limit binds in Le Locle.** If the travel-time limit counts from the request, as in Hatim's
     code guide, Le Locle's binding limit is wait plus detour of 5 minutes, not the 10-minute wait. The
     observed 95th-percentile waits of 4.5–4.8 minutes fit this; to confirm.
   - **What Hatim's variants showed.** 10 minutes tripled rejections with 2 vehicles.
   - **What to decide.** Either harmonise (at least the stop time, which has no reason to differ) or
     give a reason per case: short urban trips against rural trips.
5. **Fleet rule.**
   - Hatim's rule is the smallest fleet with at most about 4% rejected that meets the canton of Bern's
     requirements. Applied to Le Locle it gives 8 vehicles (3%).
   - Nelli has not chosen; the chat named 8 or 10.
   - One rule for both, stated once in the report.
6. **Costs.**
   - Le Locle has no cost figures. Section (b) applies Hatim's rates.
   - For a replacement case the report also needs the bus cost of the 72 runs, and no source or rate
     is set yet.
   - The automated-vehicle rate is open on both sides.
7. **Measures and wording.**
   - **Time base.** Per day (Hatim) against per 6-hour window (Nelli).
   - **Iterations.** Last iteration and mean of 41–60 (Hatim) against iteration 60 and mean of 51–60
     (Nelli).
   - **Lost trips.** "Area trips lost" (Hatim) against "completed trips lost" (Nelli).
   - **Per resident.** Demand per 1,000 residents exists only for Entre-deux-Lacs.
   - **Winners and losers.** Done only for Le Locle and defined by travel time only (review). Nelli's
     own objection to that definition is pending (a.5).
     - Entre-deux-Lacs has none, and none is planned, for a structural reason. The shuttle only adds a
       service, so in the model an agent switches only if the shuttle scores better. The only forced
       losers are agents whose request is rejected, about 3 a day in the main case.
     - The report should state this difference in the evaluation.
     - A comparable trip-level analysis for Entre-deux-Lacs would match trips across runs by person id
       from the trips files. Under `CLAUDE.md` Hatim approves that first.
   - **Decision needed.** One set of measures for both cases.
8. **Stop counts and names.**
   - **The numbers.** Nelli's hand-over said nine stops (routing model); MATSim uses 33 stop IDs at
     26 locations. Entre-deux-Lacs also has 33 stops.
   - **Variant names.** Nelli's names (S1/S2, f4–f10) and Hatim's (f2–f8, c-2.4_f2) overlap.
   - **What is needed.** The report needs one naming scheme.
9. **Language and provenance.**
   - **Language.** Nelli's documents and scripts are in German; the report is English.
   - **Repository.** Neither side's analysis folder is in the team repository. `assignment3_analysis/`
     is untracked here; whether Nelli pushed her copy is not known.
   - **Code version.** Le Locle's Java lives inside a Python script and is compiled against Hatim's
     `c2dbac9` JAR on Piora.
   - **What the report needs.** One place and one commit for each piece of code (instructor feedback on
     provenance).
10. **Use of Hatim's Piora account.**
    - The five Le Locle runs were submitted by Claude in Nelli's chat under Hatim's account, after
      Nelli's confirmations.
    - Their events, plan and person files are still on `/scratch`.
      - The "Assignment 3 course work" session checked on 11 Dec (accounting and folder sizes only):
        all 5 jobs completed (exit 0, 1:56–2:20 h).
      - The `lelocle_*` folders hold about 3.0–3.1 GB each, about 15.4 GB in total, of the 90 GB under
        `/scratch/hatim1709/abmt_shuttle`.
      - `/scratch` itself is 94% full (487 GB free).
    - The "Assignment 3 course work" session had no record of these jobs: its last look at the queue was
      at about 00:13, before they were submitted at 01:15.
    - Hatim decides whether that is fine and whether those outputs stay. Nobody else should touch
      `/scratch`.
11. **Storyline for 15 December.**
    - Agree whether both cases are shown as "replace" and "fill a gap".
    - Agree which limitations are shown for both: rejected agents aborted, demand blind to the fleet,
      free first wait.

## (d) Open questions

**Status on 12 December.** Hatim answered all questions below; the answers are decisions 1–16 at the top
of this document. Mapping:

- *Hatim's side:* 1 → decision 2; 2 → 3; 3 → 5; 4 → 9; 5 → 10; 6 → 12; 7 → 13.
- *Nelli's side:* 1 falls away (decision 8); 2 → the old review stays as written (decision 16), and new
  analyses use "faster / same / slower" (decision 9); 3 → 2; 4 → `le_locle/` was not on GitHub on
  12 December, and her Mac copy is the condition in decision 13; 5 → 15; 6 and 7 → 14; 8 → 16.
- *Still needed from Nelli:* agreement to the decisions that change her case, above all the constant
  (2), the service promise (5) and the fares (6); confirmation that the `le_locle/` copy on this machine
  is her current version (13); the pushed screening version behind the 103 candidates (15).

### For Hatim's side

1. Shuttle constant for Le Locle: (a), (b) or (c) in (c) 1?
2. Waiting rule: keep two references, or rerun the Entre-deux-Lacs reference and main case with the
   rule?
3. Should the stop time be harmonised (60 s), and is the 10-minute Le Locle maximum wait acceptable
   next to Entre-deux-Lacs' 15?
4. Add a trip-level analysis for Entre-deux-Lacs comparable to Le Locle's winners/losers, or only
   state the difference? (None is done or planned; see (c) 7.) It would match trips across runs by
   person id from the trips files, which needs Hatim's approval first.
5. Bus cost rate for the replaced line-342 runs: which source?
6. The five Le Locle runs in Hatim's Piora account (jobs 102136–102140): fine? Their outputs in
   `/scratch/hatim1709/abmt_shuttle/lelocle_*` hold about 15.4 GB, and `/scratch` is 94% full.
   Keep or delete? The "Assignment 3 course work" session is asking Hatim (11 Dec).
7. Where the combined code and analysis will live: team repository abmt-2026, the fork, or both? Who
   commits what?

### For Nelli

1. Fleet for Le Locle: 8 vehicles (3% rejected) by the same rule as Entre-deux-Lacs, or 10?
2. The question her chat is waiting on: rewrite review sections 6.7 and 6.9 from "winners/losers" to
   "faster / same / slower", counting only shuttle users as possible winners?
3. Shuttle constant: is she fine with a Le Locle run at −2.4 (or a sensitivity case), given that 159
   shuttle trips come from car and car passenger at 31–37 minutes' longer travel time?
4. Did she push `assignment3_analysis/le_locle/` to abmt-2026, and is her Mac copy the same as the one
   here (the chat changed several scripts after the 10 Dec ZIP)?
5. Where do the "82 lines, 566 route variants, 1,378 time windows, 103 candidates" and the separate
   routing model (16,310 links, 231 turn restrictions, nine stops, 81 stop pairs) live? Are they meant
   for the report? They are not on this machine.
6. Should the remaining Le Locle checks run before 15 December?
   - collect the output schedule and run the causes script at full size;
   - extend the rule to transfer waits;
   - count stuck agents from the events;
   - trace the 771 s wait.
7. Are the bus figures for line 342 (wait, ride, passenger-km) to be recomputed from `lelocle_b0regel`,
   as the review asks?
8. Should German review text be translated for the report, and who does it?
