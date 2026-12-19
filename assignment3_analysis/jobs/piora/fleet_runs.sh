#!/bin/bash
# Step 4b on Piora: fleet runs at the calibrated shuttle constants (cloned population, 60 iterations).
#
# Cases (docs/shuttle_calibration.md, decided 10 December 2026; constants from calibration_results.py):
#   main    constant -2.4   about 10 shuttle requests a day per 1,000 residents (EBuxi, Kelheim)  fleets 1 2 3 4 6
#   middle  constant -1.7   about 20 per 1,000 (cheaper fare, mature service; an assumption)      fleets 2 3 4 6
#   low     constant -3.2   about 4.6 per 1,000 (PubliCar Appenzell; extrapolated below -3)       fleets 1 2
# The fleets are deliberately wider than the 1-3 vehicles the reference services suggest, so that the
# simulation, not the choice of runs, decides the fleet. Runs with few rejections also confirm the constant
# on the cloned population (the 10% calibration runs may read about 20% high, see shuttle_calibration.md).
#
# Every run values the wait at the station and the change between shuttle and train (on by default since
# commit 2ade887). Everything else is as in the main runs f2-f8: config_cloned.xml (same agents and input
# network), sample size $SAMPLE_SIZE, the same stops, hub rule and 15 min maximum wait. The main runs'
# reference run stays the comparison: it has no shuttle, so neither the constant nor the two terms affect it.
#
#   bash fleet_runs.sh [last iteration, default 60] [cases, default "-2.4:1,2,3,4,6 -1.7:2,3,4,6 -3.2:1,2"]
#   e.g. bash fleet_runs.sh 60 "-2.4:2,3"           only two runs
#   DRY_RUN=1 bash fleet_runs.sh                    writes and shows the configs, submits nothing
#
# Run names c<constant>_f<fleet>, e.g. c-2.4_f2; configs config_c<constant>_f<fleet>.xml in $SCENARIO.
# Needs the jar of commit c2dbac9 or later (--shuttle-constant; DRT threads fixed at 8) and the fleet files in
# $SCENARIO/shuttle (fleet_1.xml and fleet_3.xml added on 10 December).
#
# Resources: 20 CPUs each (the main runs had 24; 11 runs x 20 = 220 of the 256 CPUs of piora7 and piora8, so
# all can start at once if the nodes are free) and a 90 GB heap (the main runs peaked at 57-76 GB with 135 GB
# allowed; at a tenth of the demand the shuttle's part is smaller). Slurm on Piora does not count memory when
# it places jobs: 6 runs on one node at 60-80 GB each is 360-480 GB of the node's 512 GB.
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

LAST=${1:-$LAST_ITERATION}
CASES=${2:-"-2.4:1,2,3,4,6 -1.7:2,3,4,6 -3.2:1,2"}
DRY_RUN=${DRY_RUN:-0}

JOBS_DIR=$(pwd)
NODES=(piora7 piora8)

# All runs first, then check every fleet file before anything is written or submitted
RUN_NAMES=()
RUN_CONSTANTS=()
RUN_FLEETS=()
for case in $CASES; do
  constant=${case%%:*}
  fleets=${case#*:}
  for n in ${fleets//,/ }; do
    [ -f "$SCENARIO/shuttle/fleet_$n.xml" ] || { echo "missing: $SCENARIO/shuttle/fleet_$n.xml"; exit 1; }
    RUN_NAMES+=("c${constant}_f${n}")
    RUN_CONSTANTS+=("$constant")
    RUN_FLEETS+=("$n")
  done
done
echo "${#RUN_NAMES[@]} runs: ${RUN_NAMES[*]}"

for i in "${!RUN_NAMES[@]}"; do
  name=${RUN_NAMES[$i]}
  config="config_${name}.xml"
  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path config_cloned.xml --output-config-path "$config" \
    --sample-size "$SAMPLE_SIZE" --fleet-path "shuttle/fleet_${RUN_FLEETS[$i]}.xml" \
    --stops-path shuttle/shuttle_stops.xml --feeder-station-ids-path shuttle/feeder_station_ids.txt \
    --shuttle-constant "${RUN_CONSTANTS[$i]}")
  # what the config says: constant, the two terms, fleet file
  echo "$name: $(grep -oE 'name="(alpha_u|valueStationWait|valueTransfer)" value="[^"]*"' "$SCENARIO/$config" \
    | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | tr '\n' ' ')$(grep -oE 'fleet_[0-9]+\.xml' "$SCENARIO/$config" | head -n 1)"
  node=${NODES[$((i % 2))]}
  if [ "$DRY_RUN" = "1" ]; then
    echo "  dry run, would submit: JAVA_MEM=90g sbatch --nodelist=$node --cpus-per-task=20 --mem=100G" \
      "--job-name=$name run_simulation.sbatch $config $name $LAST 1.0"
  else
    JAVA_MEM=90g sbatch --nodelist="$node" --cpus-per-task=20 --mem=100G --job-name="$name" \
      run_simulation.sbatch "$config" "$name" "$LAST" 1.0
  fi
done

cd "$JOBS_DIR"
[ "$DRY_RUN" = "1" ] || squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh ${RUN_NAMES[*]}"
