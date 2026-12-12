#!/bin/bash
# Step 3 on Piora: gather the output files we may analyse into $RUNS/collect/<run>, ready to copy home.
#
#   bash collect_le_locle.sh [--events] <run> [<run> ...]
#   e.g. bash collect_le_locle.sh lelocle_b0regel lelocle_f4 lelocle_f6 lelocle_f8 lelocle_f10
#
# Same rule as collect_outputs.sh of the Entre-deux-Lacs runs: files are copied by exact name only, never by
# pattern, so the agents, plans and households files of a run (personal data) are never picked up.
#   BASELINE  the files we already use from the baseline run, without the events file
#   SHUTTLE   the shuttle's statistics files and stopwatch.csv: totals per iteration, per hour, per stop or
#             per vehicle, no person column (the same file types as agreed on 8 December 2026, here with the
#             mode name le_locle_shuttle)
#   --events  also output_events.xml.gz (several GB for cloned runs; only needed for le_locle_342_zaehlung.py)
#   never     output_drt_legs_*, output_drt_rejections_* (not perTimeBin), output_drt_detours_* and
#             eqasim_feeder_drt_trips.csv have one row per person and request; they are on no list here.
#
# Then, on your own computer (WSL):
#   rsync -av Piora:/scratch/hatim1709/abmt_shuttle/collect/ ~/projects/AgentBased/scenario_inputs/runs/
set -euo pipefail
cd "$(dirname "$0")"
source ./le_locle_env.sh

BASELINE=(
  output_trips.csv.gz output_legs.csv.gz output_activities.csv.gz
  modestats.csv ph_modestats.csv pkm_modestats.csv scorestats.csv traveldistancestats.csv
  eqasim_termination.csv output_config.xml output_config_reduced.xml
  output_traffic_flow.csv output_traffic_flow_daily_counts.csv output_detailed_link_statistics.csv.gz
  pt_link_volumes.csv.gz pt_passenger_counts.csv.gz output_counts.xml.gz
)
M=le_locle_shuttle
SHUTTLE=(
  stopwatch.csv
  drt_customer_stats_$M.csv drt_vehicle_stats_$M.csv drt_sharing_metrics_$M.csv
  drt_detailed_distanceStats_$M.csv output_vehicleDistanceStats_$M.csv
  output_waitStats_$M.csv output_drt_rejections_perTimeBin_$M.csv
  output_drt_boardings_$M.csv output_drt_alightments_$M.csv
  output_occupancy_time_profiles_$M.txt output_task_time_profiles_$M.txt
)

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
  [ -d "$src" ] || { echo "$run: no folder $src"; continue; }
  mkdir -p "$dst"
  for f in "${FILES[@]}"; do
    if [ -f "$src/$f" ]; then cp "$src/$f" "$dst/"; else echo "$run: no $f"; fi
  done
  for f in "${SHUTTLE[@]}"; do
    if [ -f "$src/$f" ]; then cp "$src/$f" "$dst/"; fi
  done
  echo "$run: $(ls "$dst" | wc -l) files in $dst"
done
