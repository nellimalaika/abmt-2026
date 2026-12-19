# Status on 13 December: changes, where we stand, what is left

> **Update 13 December, 18:45:** the rerun with the fix and the main run with 2 + 2 vehicles
> (`comb_c-2.25_e2_l2_w`) ran and are analysed; the numbers below are the main run's. Three runs with line 108
> as a third shuttle (Nelli's request) are running; Nelli's session analyses them.

ABMT 2026, group 1 (Hatim and Nelli). Presentation 15 December, report about 15 January. Details:
[combined_runs.md](combined_runs.md), [../combined/results_second_batch.md](../combined/results_second_batch.md),
[consolidation_nelli_hatim.md](consolidation_nelli_hatim.md).

## In short

- **Both cases run in one model and one code base:** Le Locle replaces line 342 from 09:00 to 15:00 with
  a shuttle ("replace"); Entre-deux-Lacs gets a shuttle where public transport is thin ("fill a gap").
- **The model work for the presentation is done:** the time-window bug is fixed, both areas need 2
  vehicles by the 4% rule, and one main run with exactly that fleet gives one consistent set of numbers.
- **Before the 15th:** Nelli's agreement, the storyline, figures and slides; line 108 as an optional extra.

## What changed since 12 December

| Change | Effect | State |
|---|---|---|
| Second batch at −2.25 (3 runs) analysed | Demand on target: 9.6–9.8 (EDL) and 10.3–10.7 (LL) requests a day per 1,000 residents | results_second_batch.md, pushed `ac5bbab` |
| Pooled share per shuttle | Each shuttle's pooling file now counts only its own rides: EDL 18–25%, LL 57–60% | in the runs, `438f7c3` |
| **Time-window bug found and fixed** | DRT counted the pick-up window from the planned departure. Travellers who reached the shuttle late (30 min to 3 h) found it closed and were rejected by any fleet: with 3 vehicles, all 4 EDL rejections of the last iteration. Now the window starts at the request | fork `fdffb57`, pushed; 77 unit tests and smoke test pass; jar built on Piora |
| Line 96-736 (CarPostal 133) is full all day | About 770 PT travellers stranded at its EDL stops, the same in the reference and every run; caused 3 of the 4 late arrivals above | documented; proposed as a model limit |

## Where we stand against the course goals

| Course goal | Status |
|---|---|
| Find underused lines and missing connections | Done: Nelli's line screening (line 342, Le Locle); Hatim's gap analysis (Entre-deux-Lacs, ARE quality classes) |
| Remove or adjust lines | Done: 72 runs of line 342 removed (09:00–15:00) |
| Propose on-demand service (fleet, price) | Done: LL 2 vehicles; EDL 2 vehicles (after the rerun); zone-exact PT fares; promise 15 min (EDL) / 10 min (LL) wait, 1.5 × direct ride + 10 min |
| Evaluate (travel time, cost) | Done: faster / same / slower per group, costs per day (rerun with the fix) |
| Recommendations | Draft only |

**Main numbers** (main run `comb_c-2.25_e2_l2_w` with 2 + 2 vehicles, iterations 41–60; trips from iteration 60):

- **Le Locle, 2 vehicles:** 66 requests a day, 0% rejected, mean wait 3.7 min. Of 263 trips that lost
  their bus, 132 are faster, 47 the same, 84 slower, none lost. Shuttle CHF 750 a day against CHF 2,493
  of bus saved: **net saving CHF 1,743 a day**.
- **Entre-deux-Lacs, 2 vehicles:** 84 requests a day, 3.2% rejected, mean wait 4.5 min (longest 12.7),
  25% of rides pooled. Cost CHF 2,340 a day (CHF 29 per ride), CHF 1,365 with volunteer drivers.
- **Both together:** Le Locle's saving covers 74% of Entre-deux-Lacs; net CHF 597 a day with professional
  drivers, a saving of CHF 690 a day with volunteer drivers (central bus rate; at the low rate CHF 1,648
  and CHF 360 net cost).

## Left until 15 December

1. ~~Rerun the three combined runs with the fix~~ **done** (jobs 103990–103992, analysed).
2. ~~Main run with 2 + 2~~ **done**: `comb_c-2.25_e2_l2_w` confirms the numbers above and is the main case.
3. **Nelli's agreement** to the shared constant, the service promise and the fares, and her current
   `le_locle/` version (her chat "Remote chat for Nelli" has the full briefing).
4. **Storyline** (decide together): "replace in Le Locle, fill a gap in Entre-deux-Lacs, the saving
   pays for the new service". Suggested slides: problem and study areas (map); the two services; demand
   and calibration; fleet and rejections; waits; who gets faster or slower; costs and the combined
   balance; limitations; recommendation and next steps.
5. **Line 108 (optional), analysed by Nelli's session** (`../combined/results_line108.md`): 2 vehicles
   (1.2% rejected); of 267 trips on the removed runs only 2 take the shuttle, 232 other bus lines (mainly
   101), little time lost (median under 1 min); the shuttle's 66 rides come from walkers and car
   passengers. Net saving CHF 1,530 a day, almost all from cutting the bus. Caveat (Nelli's session): 142 of
   the 267 trips combine line 108 with another bus line, and the model has no shuttle + bus, so they could
   not use the shuttle at all; only 135 trips have both ends within 500 m of a shuttle stop. "Riders move
   to line 101" therefore partly reflects the model, not only a parallel line. One slide at most, with that
   caveat.
   **City potential run (Nelli's request, `city_potential_run.md`):** one run with an add-on shuttle in
   Neuchatel and in La Chaux-de-Fonds (12 vehicles each, no bus line removed) to test the take-up carried
   over to all localities in `shuttle_potential.md`. Outlook material, not part of the core story.
   **Result** (`../combined/results_cities.md`, Nelli's session, 14 December): about ten times the demand of
   our cases (Neuchatel 698, La Chaux-de-Fonds 623 requests a day; 24 and 21 per 1,000 residents), CHF 7–8
   per ride, but no bus is saved (CHF 4,500 a day per city), 12 vehicles reject 7–10%, almost nine in ten
   users come from PT or a car passenger seat and most are slower. Fits an outlook slide.
6. **Limitations to show:** the model has shuttle + train but no shuttle + bus: of the trips that lost
   line 342, 150 of 263 also used another line (line 108: 142 of 267), so the shares kept by the shuttle
   are lower bounds; PT routing and mode choice do not see bus capacity (line 96-736); mode choice
   does not see the fleet; no new trips (only mode and route change); new riders from car passenger are
   a utility gain but 35–40 min slower; model population about 20% below official counts.

## Left for the report (about 15 January)

- Results, discussion and conclusion for both cases, written for Neuchâtel decision-makers.
- Open analyses: EDL residents complete 12–18 fewer trips a day (unexplained); 47 plans break the
  waiting rule and none is fixed; Nelli's objection (modes the traveller already had are no gains) in
  `winners_losers.py`.
- Merge `assignment3` into `main`; Nelli's review sections 6.7 and 6.9; translate German parts; sources
  and provenance throughout.
