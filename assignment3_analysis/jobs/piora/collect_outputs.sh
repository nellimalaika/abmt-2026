#!/bin/bash
# Step 6 on Piora: gather the output files we may analyse into $RUNS/collect/<run>, ready to copy home.
#
#   bash collect_outputs.sh [--events] <run> [<run> ...]
#   e.g. bash collect_outputs.sh reference f2 f4 f6 f8
#
# Copies files by exact name only, never by pattern, so the agents, plans and households files of a run
# (personal data) are never picked up.
#   BASELINE  the files we already use from the baseline run (same names as scenario_inputs/simulation_output),
#             without the events file
#   SHUTTLE   the shuttle module's statistics files and stopwatch.csv: totals per iteration, per hour, per stop or
#             per vehicle, no person column (checked on the synthetic test run; agreed on 8 December 2026).
#             The reference run has none of them. One set per shuttle mode: "shuttle" (Entre-deux-Lacs runs
#             until 11 December), "shuttle_edl" and "shuttle_lelocle" (combined runs from 12 December),
#             "shuttle_ntl108" (line 108 runs, line108_runs.sh, 13 December) and "shuttle_ntl" and
#             "shuttle_cdf" (city potential run, city_runs.sh, 13 December).
#             Also event_summary.csv (counts of aborted agents and rejected requests, run_simulation.sbatch)
#             and the output transit schedule (decision 14: Le Locle's causes script needs it); no person data.
#             From the combined runs on also shuttle_substitutes.csv (rejected travellers by outcome) and
#             wait_rule_check.csv (plans bypassing the waiting rule): counts per iteration, no ids.
#   --events  also output_events.xml.gz (several GB for cloned runs; only needed for checks the CSV files
#             cannot answer)
#   never     output_drt_legs_<mode>.csv, output_drt_rejections_<mode>.csv and output_drt_detours_<mode>.csv
#             have one row per person and request, with the person id; they are not on any list here.
#
# Then, on your own computer (WSL), for example:
#   rsync -av hatim1709@<piora login host>:/scratch/hatim1709/abmt_shuttle/collect/ \
#     ~/projects/AgentBased/scenario_inputs/runs/
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

BASELINE=(
  output_trips.csv.gz output_legs.csv.gz output_activities.csv.gz
  modestats.csv ph_modestats.csv pkm_modestats.csv scorestats.csv traveldistancestats.csv
  eqasim_termination.csv output_config.xml output_config_reduced.xml
  output_traffic_flow.csv output_traffic_flow_daily_counts.csv output_detailed_link_statistics.csv.gz
  pt_link_volumes.csv.gz pt_passenger_counts.csv.gz output_counts.xml.gz
)
SHUTTLE=(stopwatch.csv event_summary.csv output_transitSchedule.xml.gz shuttle_substitutes.csv wait_rule_check.csv)
for mode in shuttle shuttle_edl shuttle_lelocle shuttle_ntl108 shuttle_ntl shuttle_cdf; do
  SHUTTLE+=(
    drt_customer_stats_$mode.csv drt_vehicle_stats_$mode.csv drt_sharing_metrics_$mode.csv
    drt_detailed_distanceStats_$mode.csv output_vehicleDistanceStats_$mode.csv
    output_waitStats_$mode.csv output_drt_rejections_perTimeBin_$mode.csv
    output_drt_boardings_$mode.csv output_drt_alightments_$mode.csv
    output_occupancy_time_profiles_$mode.txt output_task_time_profiles_$mode.txt
  )
done

FILES=("${BASELINE[@]}")
RUNS_TO_COLLECT=()
for arg in "$@"; do
  case "$arg" in
    --events) FILES+=(output_events.xml.gz) ;;
    *) RUNS_TO_COLLECT+=("$arg") ;;
  esac
done
[ ${#RUNS_TO_COLLECT[@]} -gt 0 ] || { echo "name at least one run"; exit 1; }

for run in "${RUNS_TO_COLLECT[@]}"; do
  src="$RUNS/$run"
  dst="$RUNS/collect/$run"
  mkdir -p "$dst"
  for f in "${FILES[@]}"; do
    if [ -f "$src/$f" ]; then cp "$src/$f" "$dst/"; else echo "$run: no $f"; fi
  done
  for f in "${SHUTTLE[@]}"; do
    if [ -f "$src/$f" ]; then cp "$src/$f" "$dst/"; fi
  done
  echo "$run: $(ls "$dst" | wc -l) files in $dst"
done
