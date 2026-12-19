#!/bin/bash
#SBATCH --partition=defq
#SBATCH --cpus-per-task=24
#SBATCH --mem=150G
#SBATCH --output=%x_%j.log
#
# One simulation run. Submit from this folder (the scripts below do it for you):
#   sbatch --nodelist=piora7 --job-name=<name> run_simulation.sbatch <config> <name> <last iteration> <pt sampling>
#
#   <config>          config file in $SCENARIO, e.g. config_shuttle_f4.xml
#   <name>            output folder $RUNS/<name>
#   <last iteration>  iterations 0..N: $LAST_ITERATION (60, as the baseline) for every reference and shuttle
#                     run; fewer only for the tests (timing_test.sh, shuttle_test.sh)
#   <pt sampling>     scales the road space of buses to the sample (RunSimulation --samplingRateForPT):
#                     0.1 for the 10% sample, 1.0 for the cloned population
#
# The run depends on N in one way: RunSimulation's StrategyWeightDecay sets the share of agents that re-choose
# modes per iteration (17%, 14%, 10% in iterations 1-15, then 5%, lowered step by step over the last 30
# iterations). With N = 60 this is the baseline's schedule. eqasim's termination criterion could in principle
# stop a run before N, but only if the share of every mode changed by less than 1e-7 (the baseline's car
# share still moved by 3e-4 at iteration 59); the check at the end reports the last iteration actually run.
#
# Events and agents are written only in the first and the last iteration (the cloned events file has
# several GB). Memory: JAVA_MEM (default 135g) must stay below --mem; check MaxRSS of the timing test
# (sacct -j <job> -o JobName,Elapsed,MaxRSS) and lower both if possible.
set -euo pipefail
source "$SLURM_SUBMIT_DIR/piora_env.sh"

CONFIG=$1
NAME=$2
LAST=$3
PT_SAMPLING=$4
OUT="$RUNS/$NAME"

mkdir -p "$OUT"
cd "$OUT"   # RunSimulation writes run_config.xml into the working folder
echo "$(date) $NAME: $CONFIG, iterations 0-$LAST, PT sampling $PT_SAMPLING, node $(hostname)"

java -Xmx"${JAVA_MEM:-135g}" -cp "$JAR" $PKG.RunSimulation \
  --config-path "$SCENARIO/$CONFIG" \
  --config:controller.outputDirectory "$OUT" \
  --config:controller.lastIteration "$LAST" \
  --config:controller.writeEventsInterval "$LAST" \
  --config:controller.writePlansInterval "$LAST" \
  --samplingRateForPT "$PT_SAMPLING"

# modestats.csv has one row per iteration, the iteration in the first column
RAN=$(tail -n 1 "$OUT/modestats.csv" 2>/dev/null | cut -d ';' -f 1 || true)
if [ "$RAN" != "$LAST" ]; then
  echo "WARNING: $NAME stopped after iteration $RAN, not $LAST"
fi

# Aborted agents and rejected shuttle requests of the last iteration by mode and hour (counts only, no IDs),
# for the combined analysis (combined/common.py). Added 12 December 2026.
python3 "$SLURM_SUBMIT_DIR/event_summary.py" "$OUT" || echo "WARNING: $NAME: event_summary.csv not written"
echo "$(date) $NAME done, last iteration $RAN"
