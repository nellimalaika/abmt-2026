#!/bin/bash
# Combined runs on Piora: both shuttles in one run (decisions 1-16 of docs/consolidation_nelli_hatim.md,
# 11-12 December 2026). Writes the configs into $SCENARIO and submits one job per run with
# run_simulation.sbatch, or with DRY_RUN=1 only writes and shows them.
#
#   bash combined_runs.sh [last iteration, default 60] [runs, default see RUNS below]
#   DRY_RUN=1 bash combined_runs.sh                   configs and the sbatch lines, nothing submitted; the
#                                                     configs go to $SCENARIO/dry_run to be read, so the real
#                                                     call afterwards can write them again
#   bash combined_runs.sh 60 "ref c-2.4:2:4"          only the reference and one combined run
#   NAME_SUFFIX=_w bash combined_runs.sh 60 "c-2.25:3:2"   the same run again under a new name
#                                                     (comb_c-2.25_e3_l2_w), e.g. after a code fix; the
#                                                     earlier run's config and outputs stay as they are
#
# Runs, each "c<constant>:<Entre-deux-Lacs vehicles>:<Le Locle vehicles>" or "ref":
#   ref                  reference: original timetable (line 342 runs all day), no shuttle, waiting rule
#   c-2.4:E:L            fleet series at the common constant -2.4 (decision 2): one fleet per area in each run.
#                        The mode choice does not see the fleet, so demand is the same in every run of the
#                        series; the fleet per area is the smallest that rejects at most about 4% (decision 8).
#   c-1.7:3:6, c-3.2:3:6 flank constants for the recalibration in the combined model (decision 7), with
#                        generous fleets so that rejections do not cut the demand being measured.
# Default series, from the earlier runs: Entre-deux-Lacs needed 2 vehicles at -2.4 (83 requests a day);
# Le Locle needed 8 at constant 0 with Nelli's stricter promise (436 requests in 6 hours). With -2.4, the
# wider promise (1.5 x direct + 10 min, 10 min maximum wait) and zone fares, Le Locle's demand should drop
# well below that, hence 2-6 vehicles.
#
# Every combined run (RunAdaptConfigForShuttle --services edl,lelocle):
#   edl      shuttle_edl / shuttle_edl_feeder: stops, feeder platforms and fleets of results/shuttle_inputs,
#            hub rule, 15 min maximum wait, 550 m walk
#   lelocle  shuttle_lelocle / shuttle_lelocle_feeder: Nelli's stops (drt_halte.xml), the 4 Le Locle rail
#            platforms, fleets of 8 seats at the station from 09:00 to 15:15, no hub rule, 10 min maximum
#            wait, 500 m walk; timetable without the 72 runs of line 342 from 09:00 to 15:00
#   both     1.5 x direct + 10 min, 60 s stops (decision 5), constant per run, expected times with station
#            wait and transfer (decision 4), zone-exact fares (decision 6), waiting rule 60 min for first and
#            transfer waits (decision 3), sample size $SAMPLE_SIZE, base config $BASE_CONFIG
#
# Inputs: the Entre-deux-Lacs files in $SCENARIO/shuttle (prepare.sbatch); Nelli's Le Locle stops, rail
# platforms and timetable from $LL_INPUTS (her package, results/le_locle_piora/inputs) and the Le Locle fleets
# from $COMBINED_INPUTS/lelocle (results/combined_inputs/lelocle: 1-6, 8 and 10 vehicles, written by
# combined_setup/lelocle_fleets.py; 4, 6, 8 and 10 are identical to Nelli's). All are copied into
# $SCENARIO/lelocle. The reference and every run use two inputs of 12 December from $COMBINED_INPUTS
# (results/combined_inputs, docs/combined_inputs_vehicles_network.md), copied into $SCENARIO/combined:
#   transit_vehicles_by_line.xml.gz   bus places by line class: trolleybus 140, transN city bus 85, other 78
#                                     (decision 2; trains unchanged)
#   network_artificial_fixed.xml.gz   timetable-based speeds on 34 bus-only artificial links that had 3.6 km/h
#                                     (decision 3)
# Existing configs are never overwritten. Needs a jar built from the fork with the combined code
# (ShuttleServices, ShuttleFares, WaitRule*, ShuttlePassengerEngine, WaitRuleLeakCheck).
#
# PIORA_ENV, BASE_CONFIG, LL_INPUTS, COMBINED_INPUTS and DRT_THREADS can be set from outside, for the local
# dry run.
set -euo pipefail
cd "$(dirname "$0")"
JOBS_DIR=$(pwd)
source "${PIORA_ENV:-./piora_env.sh}"

LAST=${1:-$LAST_ITERATION}
RUNS_SPEC=${2:-"ref c-2.4:1:2 c-2.4:2:3 c-2.4:3:4 c-2.4:4:6 c-1.7:3:6 c-3.2:3:6"}
DRY_RUN=${DRY_RUN:-0}
NAME_SUFFIX=${NAME_SUFFIX:-}
[[ "$NAME_SUFFIX" =~ ^[A-Za-z0-9_.-]*$ ]] || { echo "bad NAME_SUFFIX: $NAME_SUFFIX"; exit 1; }
BASE_CONFIG=${BASE_CONFIG:-config_cloned.xml}
LL_INPUTS=${LL_INPUTS:-/home/hatim1709/abmt/le_locle/inputs}
COMBINED_INPUTS=${COMBINED_INPUTS:-/home/hatim1709/abmt/combined_inputs}
DRT_THREADS=${DRT_THREADS:-8}
WAIT_RULE_MIN=60
NODES=(piora7 piora8)

# --- check every input before anything is written
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
for f in shuttle_stops.xml feeder_station_ids.txt; do
  [ -f "$SCENARIO/shuttle/$f" ] || { echo "missing: $SCENARIO/shuttle/$f (prepare.sbatch)"; exit 1; }
done
for f in drt_halte.xml bahnhof_ids.txt fahrplan_ohne_342_09_15.xml.gz; do
  [ -f "$LL_INPUTS/$f" ] || { echo "missing: $LL_INPUTS/$f"; exit 1; }
done
for f in transit_vehicles_by_line.xml.gz network_artificial_fixed.xml.gz; do
  [ -f "$COMBINED_INPUTS/$f" ] || { echo "missing: $COMBINED_INPUTS/$f (combined_setup/*.py)"; exit 1; }
done

NAMES=(); KINDS=(); CONSTANTS=(); EDL=(); LL=()
for spec in $RUNS_SPEC; do
  if [ "$spec" = ref ]; then
    NAMES+=("comb_ref$NAME_SUFFIX"); KINDS+=(ref); CONSTANTS+=(""); EDL+=(""); LL+=("")
    continue
  fi
  IFS=: read -r c e l <<< "$spec"
  [ -n "$e" ] && [ -n "$l" ] && [ "${c:0:1}" = c ] || { echo "bad run: $spec (c<constant>:<edl>:<lelocle>)"; exit 1; }
  [ -f "$SCENARIO/shuttle/fleet_$e.xml" ] || { echo "missing: $SCENARIO/shuttle/fleet_$e.xml"; exit 1; }
  [ -f "$COMBINED_INPUTS/lelocle/fleet_$l.xml" ] || { echo "missing: $COMBINED_INPUTS/lelocle/fleet_$l.xml"; exit 1; }
  NAMES+=("comb_${c}_e${e}_l${l}$NAME_SUFFIX"); KINDS+=(combined); CONSTANTS+=("${c#c}"); EDL+=("$e"); LL+=("$l")
done
for name in "${NAMES[@]}"; do
  [ ! -e "$SCENARIO/config_$name.xml" ] || { echo "exists already, not overwritten: $SCENARIO/config_$name.xml"; exit 1; }
  [ ! -e "$RUNS/$name" ] || { echo "exists already, not overwritten: $RUNS/$name"; exit 1; }
done
echo "${#NAMES[@]} runs: ${NAMES[*]}"

mkdir -p "$SCENARIO/lelocle"
cp -n "$LL_INPUTS"/drt_halte.xml "$LL_INPUTS"/bahnhof_ids.txt "$LL_INPUTS"/fahrplan_ohne_342_09_15.xml.gz \
  "$COMBINED_INPUTS"/lelocle/fleet_*.xml "$SCENARIO/lelocle/"
mkdir -p "$SCENARIO/combined"
cp -n "$COMBINED_INPUTS"/transit_vehicles_by_line.xml.gz "$COMBINED_INPUTS"/network_artificial_fixed.xml.gz \
  "$SCENARIO/combined/"

# Every config, the reference included: vehicles by line class and the fixed artificial links
adapt() { (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle "$@" \
  --config:transit.vehiclesFile combined/transit_vehicles_by_line.xml.gz \
  --config:network.inputNetworkFile combined/network_artificial_fixed.xml.gz > /dev/null); }

for i in "${!NAMES[@]}"; do
  name=${NAMES[$i]}
  config="config_$name.xml"
  if [ "${KINDS[$i]}" = ref ]; then
    adapt --input-config-path "$BASE_CONFIG" --output-config-path "$config" --shuttle false \
      --sample-size "$SAMPLE_SIZE" --wait-rule-min "$WAIT_RULE_MIN"
  else
    adapt --input-config-path "$BASE_CONFIG" --output-config-path "$config" \
      --services edl,lelocle \
      --fleet-path "shuttle/fleet_${EDL[$i]}.xml,lelocle/fleet_${LL[$i]}.xml" \
      --stops-path shuttle/shuttle_stops.xml,lelocle/drt_halte.xml \
      --feeder-station-ids-path shuttle/feeder_station_ids.txt,lelocle/bahnhof_ids.txt \
      --use-hub-rule true,false --max-wait-min 15,10 --max-walk-m 550,500 \
      --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant "${CONSTANTS[$i]}" \
      --zone-fares true --wait-rule-min "$WAIT_RULE_MIN" --sample-size "$SAMPLE_SIZE" --drt-threads "$DRT_THREADS" \
      --config:transit.transitScheduleFile lelocle/fahrplan_ohne_342_09_15.xml.gz
  fi
  echo "$name: $(grep -oE 'name="(alpha_u|maxFirstWait_min|maxTransferWait_min|fixBypassingPlans|transitScheduleFile|vehiclesFile|inputNetworkFile|sampleSize)" value="[^"]*"' \
    "$SCENARIO/$config" | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | sort -u | tr '\n' ' ')$(grep -oE '(shuttle|lelocle)/fleet_[0-9]+\.xml' \
    "$SCENARIO/$config" | tr '\n' ' ')"

  node=${NODES[$((i % 2))]}
  submit=(sbatch --nodelist="$node" --cpus-per-task=20 --mem=100G --job-name="$name"
          run_simulation.sbatch "$config" "$name" "$LAST" 1.0)
  if [ "$DRY_RUN" = 1 ]; then
    echo "  dry run, would submit: JAVA_MEM=90g ${submit[*]}"
    # Keep it to read, out of the way of the real call (which never overwrites a config)
    mkdir -p "$SCENARIO/dry_run" && mv -f "$SCENARIO/$config" "$SCENARIO/dry_run/$config"
  else
    JAVA_MEM=90g "${submit[@]}"
  fi
done

cd "$JOBS_DIR"
[ "$DRY_RUN" = 1 ] && echo "Dry run: configs in $SCENARIO/dry_run, nothing submitted; the real call writes them again"
[ "$DRY_RUN" = 1 ] || squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh ${NAMES[*]}"
