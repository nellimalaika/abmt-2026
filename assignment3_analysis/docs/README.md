# Task 3 write-ups: what to read, in which order

ABMT 2026, Group 1. The documents fall into two groups. First came the problem analysis (6 December),
which led to our choice of an on-demand shuttle for the Entre-deux-Lacs area. Then came the shuttle
itself (7–9 December). How to recreate the results is in the [analysis README](../README.md).

## Where to start

1. **[findings_so_far.md](findings_so_far.md)**: why a shuttle. It sets out what public transport in
   the canton does badly and ends with the options for the problem definition.
2. **[shuttle_progress.md](shuttle_progress.md)**: the shuttle, kept up to date. It records what we
   decided and why, the stops and hubs, where the agents come from, test results, Piora, open points
   and next steps.
3. **[shuttle_main_runs.md](shuttle_main_runs.md)**: results of the main runs (reference and 2–8
   vehicles): use, service, fleet choice, mode shift, model limits, plausibility.
4. **[shuttle_calibration.md](shuttle_calibration.md)**: the shuttle constant. Demand against the
   constant from six 10% runs, the constant for each target rate, and what the station wait and the
   shuttle–train change do.
5. **[shuttle_fleet_runs.md](shuttle_fleet_runs.md)**: the fleet at the calibrated constants (11 cloned
   runs, 1–6 vehicles): confirms the constant and chooses 2 vehicles for the main case.
6. **[shuttle_variants.md](shuttle_variants.md)**: open service, surcharge and maximum wait on the main
   case (2 vehicles, −2.4).
7. **[shuttle_code_guide.md](shuttle_code_guide.md)**: only when you need the code, explained file by
   file.

[Task 3 program map](https://claude.ai/artifact/Cc2jMHmt5D1NJN1c9trcVp) (claude.ai page, private until shared): an interactive mindmap of the whole program, from MATSim and eqasim through the course scenario to our shuttle code and Piora jobs, with each part marked by where it comes from.

## All documents, in the order they were written

| Date | Document | What it is | Still needed? |
|---|---|---|---|
| 6 Dec | [preliminary_findings.md](preliminary_findings.md) | Working paper 1: bus lines that carry too few passengers | Source of `findings_so_far.md` |
| 6 Dec | [gap_analysis.md](gap_analysis.md) | Working paper 2: homes and trips that public transport serves badly | Source of `findings_so_far.md` |
| 6 Dec | [findings_so_far.md](findings_so_far.md) | Working papers 1 and 2 combined, with the options for the problem definition | Yes: the "why" |
| 7–9 Dec | [shuttle_progress.md](shuttle_progress.md) | Shuttle: decisions, findings, Piora, open points, next steps | Yes: the current state |
| 7–9 Dec | [shuttle_code_guide.md](shuttle_code_guide.md) | Shuttle: the code (Java, Python, job scripts) | Yes: reference |
| 10 Dec | [shuttle_main_runs.md](shuttle_main_runs.md) | Shuttle: results of the five main runs | Yes: the results |
| 10 Dec | [shuttle_calibration.md](shuttle_calibration.md) | Shuttle: calibration of the shuttle constant (six 10% runs) | Yes: the constant |
| 10 Dec | [shuttle_reference_services.md](shuttle_reference_services.md) | Swiss on-demand services: demand per resident, passengers per vehicle, costs per vehicle-hour (canton of Bern report, MyShuttle) | Yes: target, fleet check, cost rates |
| 10 Dec | [shuttle_fleet_runs.md](shuttle_fleet_runs.md) | Shuttle: 11 cloned runs at constants −2.4, −1.7 and −3.2 with 1–6 vehicles; demand check, fleet per case, Swiss comparison, mode shift | Yes: the fleet |
| 11 Dec | [shuttle_variants.md](shuttle_variants.md) | Shuttle: 4 variants of the main case (open service, surcharge CHF 2.50, maximum wait 10 and 20 min) | Yes: the design |
| 10 Dec | [le_locle_review.md](le_locle_review.md) | Review (in German) of Nelli's Le Locle shuttle for line 342: checked numbers, open points, the change to 8 seats | Yes: until the two study areas are reconciled |
| 11 Dec | [consolidation_nelli_hatim.md](consolidation_nelli_hatim.md) | Nelli's Le Locle work in full, side by side with Entre-deux-Lacs; what must be harmonised before one report; open questions for each side | Yes: until the two cases are merged |
| 12 Dec | [combined_runs.md](combined_runs.md) | Both shuttles in one code base and one run: Java changes (services, zone-exact fares, waiting rule), tests, Piora job scripts, the run batch | Yes: until the combined runs are done |
| 14 Dec | [uebergabe_chatgpt.md](uebergabe_chatgpt.md) | Handover (in German) of the whole state for a new ChatGPT chat: cases, results, limits, open decisions, slide corrections | Yes: until the report |
| 14 Dec | [presentation_recap.md](presentation_recap.md) | Presentation of 15 December: recap of all work, the agreed storyline, slide draft (8 min), figures | Yes: for the talk |
| 8–9 Dec | [task_start_from_baseline_outputs.md](task_start_from_baseline_outputs.md) | Brief for the chat that switched the runs to start from the baseline outputs; section 7 records what it changed | History: its results are in `shuttle_progress.md` (sections 5, 8 and 10) |

`figures/` holds the figures of the three problem-analysis papers, made by `line_evaluation_plots.py`
and `gap_plots.py`.
