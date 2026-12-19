#!/bin/bash
# Combined runs with a shuttle constant of its own for each area (item 12 of docs/nelli_aenderungsvorschlaege.md,
# 14 December 2026; docs/lelocle_constant_run.md). Nelli's idea: a shuttle that replaces a bus line gets a
# higher constant than an add-on shuttle. The config tool already takes one constant per service
# (--shuttle-constant a,b); combined_runs.sh passes one for both. This script is combined_runs.sh with that
# one difference; everything else is the main run's setting. The Java code needs no change.
#
#   DRY_RUN=1 bash lelocle_constant_runs.sh           configs and the sbatch lines, nothing submitted; the
#                                                     configs go to $SCENARIO/dry_run
#   bash lelocle_constant_runs.sh [last iteration, default 60] [runs, default see RUNS_SPEC below]
#   bash lelocle_constant_runs.sh 60 "c-2.25:2:c-1.7:4"
#
# Runs, each "c<Entre-deux-Lacs constant>:<its vehicles>:c<Le Locle constant>:<its vehicles>".
# Default: Entre-deux-Lacs as in the main run (-2.25, 2 vehicles); Le Locle at -1.3 with 4, 5 and 6 vehicles.
#   -1.3   the constant at which about 20% of the former line-342 riders should use the shuttle (7-9% at
#          -2.25, 14% at -1.7; log-linear in between). 20% is Mokumflex's ratio read as a share of the
#          former riders (Coutinho et al. 2020). An assumption, not a measurement.
#   4-6    expected demand at -1.3: about 164 requests a day (fit of the first batch, ln requests =
#          6.304 + 0.925 x constant); 2 vehicles carry 66 without a rejection. The mode choice does not see
#          the fleet; the fleet is the smallest that rejects at most about 4%.
# Run names: comb_e<vehicles>c<constant>_l<vehicles>c<constant>_w, e.g. comb_e2c-2.25_l4c-1.3_w ("_w": with
# the service-window fix, as the main run comb_c-2.25_e2_l2_w). The reference stays comb_ref.
#
# Needs in $SCENARIO what combined_runs.sh copied there: shuttle/, lelocle/ (stops, platforms, timetable
# without the 72 runs of line 342, fleets 1-6, 8, 10), combined/. Existing configs and run folders are never
# overwritten.
#
# PIORA_ENV, BASE_CONFIG and DRT_THREADS can be set from outside, for the local dry run.
set -euo pipefail
cd "$(dirname "$0")"
JOBS_DIR=$(pwd)
source "${PIORA_ENV:-./piora_env.sh}"

LAST=${1:-$LAST_ITERATION}
RUNS_SPEC=${2:-"c-2.25:2:c-1.3:4 c-2.25:2:c-1.3:5 c-2.25:2:c-1.3:6"}
DRY_RUN=${DRY_RUN:-0}
BASE_CONFIG=${BASE_CONFIG:-config_cloned.xml}
DRT_THREADS=${DRT_THREADS:-8}
WAIT_RULE_MIN=60
NODES=(piora7 piora8)
NUMBER='^-?[0-9]+(\.[0-9]+)?$'

# --- check every input before anything is written
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
for f in shuttle/shuttle_stops.xml shuttle/feeder_station_ids.txt lelocle/drt_halte.xml lelocle/bahnhof_ids.txt \
         lelocle/fahrplan_ohne_342_09_15.xml.gz combined/transit_vehicles_by_line.xml.gz \
         combined/network_artificial_fixed.xml.gz; do
  [ -f "$SCENARIO/$f" ] || { echo "missing: $SCENARIO/$f (combined_runs.sh copies it)"; exit 1; }
done

NAMES=(); CE=(); EDL=(); CL=(); LL=()
for spec in $RUNS_SPEC; do
  IFS=: read -r ce e cl l <<< "$spec"
  [ "${ce:0:1}" = c ] && [ "${cl:0:1}" = c ] && [[ "${ce#c}" =~ $NUMBER ]] && [[ "${cl#c}" =~ $NUMBER ]] \
    && [[ "$e" =~ ^[0-9]+$ ]] && [[ "$l" =~ ^[0-9]+$ ]] || {
    echo "bad run: $spec (c<edl constant>:<edl vehicles>:c<lelocle constant>:<lelocle vehicles>)"; exit 1; }
  [ -f "$SCENARIO/shuttle/fleet_$e.xml" ] || { echo "missing: $SCENARIO/shuttle/fleet_$e.xml"; exit 1; }
  [ -f "$SCENARIO/lelocle/fleet_$l.xml" ] || { echo "missing: $SCENARIO/lelocle/fleet_$l.xml"; exit 1; }
  NAMES+=("comb_e${e}${ce}_l${l}${cl}_w"); CE+=("${ce#c}"); EDL+=("$e"); CL+=("${cl#c}"); LL+=("$l")
done
for name in "${NAMES[@]}"; do
  [ ! -e "$SCENARIO/config_$name.xml" ] || { echo "exists already, not overwritten: $SCENARIO/config_$name.xml"; exit 1; }
  [ ! -e "$RUNS/$name" ] || { echo "exists already, not overwritten: $RUNS/$name"; exit 1; }
done
echo "${#NAMES[@]} runs: ${NAMES[*]}"

for i in "${!NAMES[@]}"; do
  name=${NAMES[$i]}
  config="config_$name.xml"
  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path "$BASE_CONFIG" --output-config-path "$config" \
    --services edl,lelocle \
    --fleet-path "shuttle/fleet_${EDL[$i]}.xml,lelocle/fleet_${LL[$i]}.xml" \
    --stops-path shuttle/shuttle_stops.xml,lelocle/drt_halte.xml \
    --feeder-station-ids-path shuttle/feeder_station_ids.txt,lelocle/bahnhof_ids.txt \
    --use-hub-rule true,false --max-wait-min 15,10 --max-walk-m 550,500 \
    --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant="${CE[$i]},${CL[$i]}" \
    --zone-fares true --wait-rule-min "$WAIT_RULE_MIN" --sample-size "$SAMPLE_SIZE" --drt-threads "$DRT_THREADS" \
    --config:transit.transitScheduleFile lelocle/fahrplan_ohne_342_09_15.xml.gz \
    --config:transit.vehiclesFile combined/transit_vehicles_by_line.xml.gz \
    --config:network.inputNetworkFile combined/network_artificial_fixed.xml.gz > /dev/null)
  echo "$name: constants in service order (edl, lelocle): $(grep -oE 'name="alpha_u" value="[^"]*"' "$SCENARIO/$config" \
    | sed -E 's/.*value="([^"]*)"/\1/' | tr '\n' ' ')$(grep -oE 'name="(maxFirstWait_min|transitScheduleFile|inputNetworkFile|sampleSize)" value="[^"]*"' \
    "$SCENARIO/$config" | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | sort -u | tr '\n' ' ')$(grep -oE '(shuttle|lelocle)/fleet_[0-9]+\.xml' \
    "$SCENARIO/$config" | tr '\n' ' ')"

  node=${NODES[$((i % 2))]}
  submit=(sbatch --nodelist="$node" --cpus-per-task=20 --mem=100G --job-name="$name"
          run_simulation.sbatch "$config" "$name" "$LAST" 1.0)
  if [ "$DRY_RUN" = 1 ]; then
    echo "  dry run, would submit: JAVA_MEM=90g ${submit[*]}"
    mkdir -p "$SCENARIO/dry_run" && mv -f "$SCENARIO/$config" "$SCENARIO/dry_run/$config"
  else
    JAVA_MEM=90g "${submit[@]}"
  fi
done

cd "$JOBS_DIR"
[ "$DRY_RUN" = 1 ] && echo "Dry run: configs in $SCENARIO/dry_run, nothing submitted; the real call writes them again"
[ "$DRY_RUN" = 1 ] || squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh ${NAMES[*]}"
