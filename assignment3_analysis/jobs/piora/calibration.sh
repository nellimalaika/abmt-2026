#!/bin/bash
# Calibration of the shuttle constant on the 10% sample: one shuttle run per constant, plus one run with the
# settings of the main runs f2-f8 (to measure what the two terms added on 10 December change).
#
#   bash calibration.sh [fleet, default 6] [last iteration, default 60] [constants, default "0 -0.5 -1 -2 -3"]
#   e.g. bash calibration.sh 6 60 "0 -0.5 -1 -2 -3"
#
# Needs a jar built from the commit that added --shuttle-constant, --value-station-wait and --value-transfer
# (set JAR in piora_env.sh); with an older jar the config tool stops at the first unknown option, before
# anything is submitted.
#
# Why the 10% sample: in our model the number of shuttle trips chosen does not depend on the fleet (the mode
# choice predicts the shuttle's wait and ride from the service promise, not from the simulated fleet), and a
# 10% run takes about 45 min instead of about 4.5 h. Runs:
#   cal_c<constant>       shuttle constant <constant> (ShuttleConfigGroup.alpha_u, once per shuttle ride, also on
#                         the shuttle part of a shuttle + train trip); in shuttle + train trips the wait at the
#                         station and the change between shuttle and train (a PT transfer) are valued
#   cal_c0_asmain         constant 0, neither station wait nor transfer valued: the setting of the main runs
#                         f2-f8 (the station wait alone changes little, -0.02 per 10 min, so the difference to
#                         cal_c0 is mostly the transfer)
# All from config_uncloned.xml (the baseline's agents as they are, 10% sample), sample size 0.1 (road
# capacities), PT sampling 0.1, fleet <fleet>. At 10% the fleet serves ten times the vehicles per traveller of
# the main runs, so hardly any request is rejected: the shuttle trips counted are the trips chosen.
#
# Reading the result: the trips chosen fall about by the factor exp(constant) while the shuttle's share is
# small. At 10% the counts are small (about 100 shuttle trips a day at constant 0, about 10 near a target
# twelve times lower), so one run is noisy (+/- 30% near the target). Fit log(trips) against the constant over
# all runs and the last 20 iterations instead of reading one run, then confirm the chosen constant with one
# cloned run (variants.sh/submit_runs.sh with --shuttle-constant).
#
# Jobs ask for 12 CPUs and 40 GB (the 10% timing test peaked at 14.6 GB and used about 3 CPUs) and alternate
# between piora7 and piora8; all fit on the two nodes at once.
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

FLEET=${1:-6}
LAST=${2:-$LAST_ITERATION}
CONSTANTS=${3:-"0 -0.5 -1 -2 -3"}

JOBS_DIR=$(pwd)
NODES=(piora7 piora8)
i=0

run() { # name, then options for RunAdaptConfigForShuttle
  local name=$1
  shift
  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path config_uncloned.xml --output-config-path "config_${name}.xml" \
    --sample-size 0.1 --fleet-path shuttle/fleet_$FLEET.xml --stops-path shuttle/shuttle_stops.xml \
    --feeder-station-ids-path shuttle/feeder_station_ids.txt "$@")
  JAVA_MEM=30g sbatch --nodelist=${NODES[$((i % 2))]} --cpus-per-task=12 --mem=40G --job-name="$name" \
    run_simulation.sbatch "config_${name}.xml" "$name" "$LAST" 0.1
  i=$((i + 1))
}

for c in $CONSTANTS; do
  run "cal_c$c" --shuttle-constant "$c"
done
run cal_c0_asmain --shuttle-constant 0 --value-station-wait false --value-transfer false

cd "$JOBS_DIR"
squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh $(for c in $CONSTANTS; do printf 'cal_c%s ' "$c"; done)cal_c0_asmain"
