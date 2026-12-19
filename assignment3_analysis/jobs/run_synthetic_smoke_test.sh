#!/bin/bash
# Local end-to-end test of the shuttle code with invented agents (no personal data), see
# synthetic_smoke_test.py. Runs the chain of prepare.sbatch and one run, as on Piora: invent agents and a
# stand-in for the baseline outputs (two plans per agent, one selected, a carASC) -> clone x2 and x1 from
# that stand-in, check the clones -> reference and shuttle configs -> 3 iterations (0-2) of the shuttle run.
# Takes a few minutes.
#
# Usage: bash jobs/run_synthetic_smoke_test.sh <empty output folder> [path to switzerland-2.0.0.jar]
set -euo pipefail

HERE=$(cd "$(dirname "$0")/.." && pwd)                  # assignment3_analysis
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
JAR=${2:-$HERE/../../abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar}
PYTHON=${PYTHON:-$HERE/../../.venv/bin/python}
JAVA_OPTS=${JAVA_OPTS:--Xmx5g}   # WSL here has 7 GB; with 8 GB the run was killed (9 December)
PKG=org.eqasim.switzerland.ch_cmdp
LAST=2

echo "== 1. invent agents and the stand-in for the baseline outputs"
$PYTHON "$HERE/synthetic_smoke_test.py" --scenario "$HERE/../../scenario_inputs" \
  --shuttle-inputs "$HERE/results/shuttle_inputs" --out "$OUT" --baseline-output

cd "$OUT"
# As prepare.sbatch: the agents come from the baseline outputs, not from the files the config names
START_FILES=(
  --plans-path baseline_output/synthetic_agents.xml.gz
  --households-path baseline_output/synthetic_homes.xml.gz
  --vehicles-path baseline_output/synthetic_vehicles.xml.gz
)
clone() { # factor, prefix, output config
  java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunCloneAgents \
    --input-config-path config_synthetic.xml --output-config-path "$3" \
    --factor "$1" --prefix "$2" --max-shift-min 10 --seed 1 "${START_FILES[@]}"
}

echo "== 2. clone x2 and x1 from the baseline stand-in"
clone 2 cloned_ config_x2.xml
clone 1 uncloned_ config_x1.xml
$PYTHON "$HERE/synthetic_smoke_test.py" --check-cloned cloned_synthetic_agents.xml.gz --expected-persons 200
$PYTHON "$HERE/synthetic_smoke_test.py" --check-cloned uncloned_synthetic_agents.xml.gz --expected-persons 100

adapt() { java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle "$@"; }

echo "== 3. reference and shuttle configs"
adapt --input-config-path config_x1.xml --output-config-path config_reference_x1.xml --shuttle false
adapt --input-config-path config_x2.xml --output-config-path config_reference.xml --shuttle false --sample-size 1.0
adapt --input-config-path config_x2.xml --output-config-path config_shuttle.xml \
  --fleet-path fleet_2.xml --stops-path shuttle_stops.xml \
  --feeder-station-ids-path feeder_station_ids.txt --sample-size 1.0
grep -H -E 'name="(inputNetworkFile|inputPlansFile)"' config_reference_x1.xml config_reference.xml config_shuttle.xml

echo "== 4. simulation (iterations 0-$LAST)"
java $JAVA_OPTS -cp "$JAR" $PKG.RunSimulation --config-path config_shuttle.xml \
  --config:controller.lastIteration "$LAST" --config:global.numberOfThreads 6 --config:qsim.numberOfThreads 4 \
  > simulation.log 2>&1 \
  || { echo "simulation failed, see $OUT/simulation.log"; grep -nE 'Exception|Error' simulation.log | head -20; exit 1; }

RAN=$(tail -n 1 output/modestats.csv | cut -d ';' -f 1)
[ "$RAN" = "$LAST" ] || { echo "simulation stopped after iteration $RAN, not $LAST"; exit 1; }

# Invalid utilities: with these single-tour agents they only cause warnings, but on real plans (several
# tours per day) the mode choice library crashes on them (Piora, 9 December). See ShuttleDiagnostics.
ILLEGAL=$(grep -c 'Received illegal utility' simulation.log || true)
INVALID=$(grep -c 'ShuttleDiagnostics\] invalid utility' simulation.log || true)
[ "$ILLEGAL" = 0 ] && [ "$INVALID" = 0 ] \
  || { echo "invalid utilities: $ILLEGAL warnings of the mode choice, $INVALID shuttle cases (see simulation.log)"; exit 1; }
echo "== done: $OUT/output (last iteration $RAN)"
ls output | grep -iE 'shuttle|drt|modestats' || true
