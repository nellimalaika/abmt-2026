#!/bin/bash
# Local end-to-end test of the Le Locle full-size chain with invented agents (no personal data).
# Runs the same scripts as on Piora (jobs/piora_le_locle), only with local paths and 3 iterations:
#   invented agents and a stand-in for the baseline outputs -> clone x2 -> config_reference.xml exactly as
#   prepare.sbatch of the Entre-deux-Lacs runs writes it (input network, calibrated values applied at the
#   start, sample size 1.0) -> package (le_locle_piora_paket.py) -> prepare_le_locle.sh ->
#   submit_le_locle.sh as a dry run -> run_le_locle.sbatch for the reference with the waiting-time rule and
#   for one shuttle run -> collect_le_locle.sh.
# Takes about 10 minutes.
#
# Usage: bash jobs/run_le_locle_smoke_test.sh <empty output folder> <shuttle stop file> [switzerland jar]
set -euo pipefail

HERE=$(cd "$(dirname "$0")/.." && pwd)                  # assignment3_analysis
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
STOPS=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
JAR=${3:-$HERE/../../abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar}
PYTHON=${PYTHON:-$HERE/../../.venv/bin/python}
JAVA_OPTS=${JAVA_OPTS:--Xmx5g}   # WSL here has 7 GB
PKG=org.eqasim.switzerland.ch_cmdp
LAST=2
FLEET=2
[ -z "$(ls -A "$OUT")" ] || { echo "not empty: $OUT"; exit 1; }

echo "== 1. invent agents and the stand-in for the baseline outputs"
$PYTHON "$HERE/le_locle/le_locle_smoke_agents.py" --scenario "$HERE/../../scenario_inputs" \
  --stops-file "$STOPS" --out "$OUT"

cd "$OUT"
echo "== 2. clone x2 and write config_reference.xml (as prepare.sbatch)"
java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunCloneAgents \
  --input-config-path config_synthetic.xml --output-config-path config_x2.xml \
  --factor 2 --prefix cloned_ --max-shift-min 10 --seed 1 \
  --plans-path baseline_output/synthetic_agents.xml.gz \
  --households-path baseline_output/synthetic_homes.xml.gz \
  --vehicles-path baseline_output/synthetic_vehicles.xml.gz > clone.log 2>&1
java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle --input-config-path config_x2.xml \
  --output-config-path config_reference.xml --shuttle false --sample-size 1.0 > adapt.log 2>&1
grep -E 'name="(inputNetworkFile|sampleSize|activate|calibrate)"' config_reference.xml | sed 's/^[ \t]*//'

echo "== 3. package"
$PYTHON "$HERE/le_locle/le_locle_piora_paket.py" --stops-file "$STOPS" --fleets "$FLEET" --output-dir "$OUT/le_locle"

# Stand-in for ~/abmt/jobs/piora_env.sh: local paths, 3 iterations
cat > "$OUT/piora_env_local.sh" <<EOF
JAR=$JAR
SCENARIO=$OUT
RUNS=$OUT/runs
LAST_ITERATION=$LAST
PKG=$PKG
EOF
export PIORA_ENV=$OUT/piora_env_local.sh LL=$OUT/le_locle FLEETS=$FLEET DRT_THREADS=2
JOBS=$OUT/le_locle/jobs

echo "== 4. prepare_le_locle.sh"
bash "$JOBS/prepare_le_locle.sh" 2>&1 | grep -v -e '^SLF4J' -e ' INFO ' -e ' WARN '
echo "-- a second call must refuse to overwrite"
bash "$JOBS/prepare_le_locle.sh" 2>&1 | tail -n 1 || true

echo "== 5. submit_le_locle.sh as a dry run"
DRY_RUN=1 bash "$JOBS/submit_le_locle.sh"

run() { # kind, config, name: what Slurm does on Piora
  (cd "$JOBS" && SLURM_SUBMIT_DIR=$JOBS JAVA_MEM=${JAVA_OPTS#-Xmx} bash run_le_locle.sbatch "$1" "$2" "$3" \
     --config:global.numberOfThreads 6 --config:qsim.numberOfThreads 4 > "$OUT/$3.log" 2>&1) \
    || { echo "$3 failed, see $OUT/$3.log"; grep -nE 'Exception|Error' "$OUT/$3.log" | head -20; exit 1; }
  tail -n 1 "$OUT/$3.log"
  local ran
  ran=$(tail -n 1 "$OUT/runs/$3/modestats.csv" | cut -d ';' -f 1)
  [ "$ran" = "$LAST" ] || { echo "$3 stopped after iteration $ran, not $LAST"; exit 1; }
  local illegal
  illegal=$(grep -c 'Received illegal utility' "$OUT/$3.log" || true)
  [ "$illegal" = 0 ] || { echo "$3: $illegal warnings 'Received illegal utility'"; exit 1; }
}

echo "== 6. reference with the waiting-time rule (iterations 0-$LAST)"
run b0 config_lelocle_b0regel.xml lelocle_b0regel
echo "== 7. shuttle run with $FLEET vehicles (iterations 0-$LAST)"
run shuttle "config_lelocle_f$FLEET.xml" "lelocle_f$FLEET"
grep -h -e 'NETZKALIBRIERUNG' -e 'WARTEZEITREGEL' -e 'SHUTTLE-SZENARIO' "$OUT/lelocle_f$FLEET.log" | cut -c1-200
echo "-- shuttle rides per iteration"
cut -d ';' -f 2,3,6,7,18 "$OUT/runs/lelocle_f$FLEET/drt_customer_stats_le_locle_shuttle.csv"
echo "-- a second start of the same run must refuse to overwrite"
(cd "$JOBS" && SLURM_SUBMIT_DIR=$JOBS bash run_le_locle.sbatch shuttle "config_lelocle_f$FLEET.xml" "lelocle_f$FLEET" 2>&1 | tail -n 1) || true

echo "== 8. collect_le_locle.sh"
bash "$JOBS/collect_le_locle.sh" lelocle_b0regel "lelocle_f$FLEET"
ls "$OUT/runs/collect/lelocle_f$FLEET"
echo "== done: $OUT/runs"
