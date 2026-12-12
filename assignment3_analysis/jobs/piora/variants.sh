#!/bin/bash
# Step 5 on Piora, once the fleet size is chosen: the comparison variants at one shuttle constant.
#   open           no hub rule: the shuttle may serve any pair of its stops
#   surcharge<x>   CHF <x> on top of the PT fare (also on the shuttle part of a feeder trip)
#   wait10/20      maximum waiting time 10 or 20 min instead of 15 (pass "waits")
# Each variant changes one setting of the base run c<constant>_f<fleet> (fleet_runs.sh), which is its
# comparison; the reference run (no shuttle) stays the comparison for the mode shift.
#
#   bash variants.sh <fleet> <constant> [last iteration, default 60] [surcharge CHF, default 2.5] [waits]
#   e.g. bash variants.sh 2 -2.4 60 2.5 waits        main case (decided 10 December 2026): 4 runs
#   DRY_RUN=1 bash variants.sh 2 -2.4 60 2.5 waits   writes and shows the configs, submits nothing
# Use the same last iteration as the base and reference runs (60, course team, 8 December 2026).
#
# Run names c<constant>_<variant>_f<fleet>, e.g. c-2.4_open_f2; configs config_<name>.xml in $SCENARIO, from
# config_cloned.xml (the same agents and input network as the main runs). Like the base runs, every variant
# values the wait at the station and the change between shuttle and train (the defaults).
# Resources as fleet_runs.sh: 20 CPUs and a 90 GB heap each (the fleet runs needed 3-3.4 h).
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

FLEET=${1:?"fleet size, e.g. 2"}
CONSTANT=${2:?"shuttle constant, e.g. -2.4 (0 = the shuttle valued like public transport)"}
LAST=${3:-$LAST_ITERATION}
SURCHARGE=${4:-2.5}
WAITS=${5:-}
DRY_RUN=${DRY_RUN:-0}

[ -f "$SCENARIO/shuttle/fleet_$FLEET.xml" ] || { echo "missing: $SCENARIO/shuttle/fleet_$FLEET.xml"; exit 1; }
JOBS_DIR=$(pwd)
NODES=(piora7 piora8)
i=0

variant() { # variant name, then options for RunAdaptConfigForShuttle
  local name="c${CONSTANT}_$1_f${FLEET}"
  shift
  local config="config_${name}.xml"
  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path config_cloned.xml --output-config-path "$config" \
    --sample-size "$SAMPLE_SIZE" --fleet-path "shuttle/fleet_$FLEET.xml" --stops-path shuttle/shuttle_stops.xml \
    --feeder-station-ids-path shuttle/feeder_station_ids.txt --shuttle-constant "$CONSTANT" "$@")
  # what the config says: constant, the two terms, hub rule, surcharge, maximum wait, fleet file
  echo "$name: $(grep -oE 'name="(alpha_u|valueStationWait|valueTransfer|useHubRule|surcharge_CHF|maxWaitTime)" value="[^"]*"' \
    "$SCENARIO/$config" | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | tr '\n' ' ')$(grep -oE 'fleet_[0-9]+\.xml' \
    "$SCENARIO/$config" | head -n 1)"
  local node=${NODES[$((i % 2))]}
  if [ "$DRY_RUN" = "1" ]; then
    echo "  dry run, would submit: JAVA_MEM=90g sbatch --nodelist=$node --cpus-per-task=20 --mem=100G" \
      "--job-name=$name run_simulation.sbatch $config $name $LAST 1.0"
  else
    JAVA_MEM=90g sbatch --nodelist="$node" --cpus-per-task=20 --mem=100G --job-name="$name" \
      run_simulation.sbatch "$config" "$name" "$LAST" 1.0
  fi
  NAMES+=("$name")
  i=$((i + 1))
}

NAMES=()
variant open --use-hub-rule false
variant "surcharge${SURCHARGE}" --surcharge-chf "$SURCHARGE"
if [ "$WAITS" = "waits" ]; then
  variant wait10 --max-wait-min 10
  variant wait20 --max-wait-min 20
fi
cd "$JOBS_DIR"
[ "$DRY_RUN" = "1" ] || squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh ${NAMES[*]}"
