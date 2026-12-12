#!/bin/bash
#SBATCH --partition=defq
#SBATCH --cpus-per-task=20
#SBATCH --mem=100G
#SBATCH --output=%x_%j.log
#
# One Le Locle run in full size. Submit from this folder (submit_le_locle.sh does it for you):
#   sbatch --nodelist=piora7 --job-name=<name> run_le_locle.sbatch <kind> <config> <name>
#
#   <kind>    b0       reference with the waiting-time rule (no shuttle)
#             shuttle  run with the on-demand shuttle
#   <config>  config file in $SCENARIO written by prepare_le_locle.sh
#   <name>    output folder $RUNS/<name>; it must not exist yet (the config refuses to overwrite a run)
#
# Resources as in the Entre-deux-Lacs fleet runs: 20 CPUs and a 90 GB heap (those runs peaked at 57-76 GB).
# The number of iterations, the output folder and the write intervals are fixed in the config.
set -euo pipefail
source "$SLURM_SUBMIT_DIR/le_locle_env.sh"

KIND=$1
CONFIG=$2
NAME=$3
shift 3          # anything after <name> is passed on as "--config:module.param value" pairs (normally nothing)
OUT="$RUNS/$NAME"
case "$KIND" in
  b0) COMMAND=run-b0 ;;
  shuttle) COMMAND=run-check ;;
  *) echo "kind must be b0 or shuttle"; exit 1 ;;
esac
[ -f "$SCENARIO/$CONFIG" ] || { echo "missing: $SCENARIO/$CONFIG"; exit 1; }
[ ! -e "$OUT" ] || { echo "exists already, not overwritten: $OUT"; exit 1; }

# The run writes run_config.xml into the working folder; the output folder itself must not exist yet.
START="$RUNS/${NAME}_start"
mkdir -p "$START"
cd "$START"
echo "$(date) $NAME: $KIND, $CONFIG, node $(hostname)"

java -Xmx"${JAVA_MEM:-90g}" -cp "$LL_CLASSES:$JAR" "$LL_MAIN" "$COMMAND" "$SCENARIO/$CONFIG" "$@"

# modestats.csv has one row per iteration, the iteration in the first column
RAN=$(tail -n 1 "$OUT/modestats.csv" 2>/dev/null | cut -d ';' -f 1 || true)
if [ "$RAN" != "$LAST_ITERATION" ]; then
  echo "WARNING: $NAME stopped after iteration $RAN, not $LAST_ITERATION"
fi
echo "$(date) $NAME done, last iteration $RAN"
