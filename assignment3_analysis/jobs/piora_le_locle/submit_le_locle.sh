#!/bin/bash
# Step 2 on Piora: submit the Le Locle runs (cloned population, 60 iterations).
#
#   DRY_RUN=1 bash submit_le_locle.sh     shows the jobs, submits nothing
#   bash submit_le_locle.sh               submits the reference with the waiting-time rule and all fleets
#   bash submit_le_locle.sh b0 6 8        only the reference and the fleets 6 and 8
#
# The jobs alternate between piora7 and piora8. Five runs at 20 CPUs each fit on the two nodes at once if
# they are free; each takes about 2 to 4 hours (Entre-deux-Lacs runs: 2:00 to 3:40).
# The simulation reads the cloned agents (personal data), so a person starts this, not an assistant.
set -euo pipefail
cd "$(dirname "$0")"
source ./le_locle_env.sh

DRY_RUN=${DRY_RUN:-0}
WHAT=("$@")
[ ${#WHAT[@]} -gt 0 ] || WHAT=(b0 $FLEETS)
NODES=(piora7 piora8)

KINDS=()
CONFIGS=()
NAMES=()
for w in "${WHAT[@]}"; do
  if [ "$w" = "b0" ]; then
    KINDS+=(b0); CONFIGS+=("config_${B0_NAME}.xml"); NAMES+=("$B0_NAME")
  else
    KINDS+=(shuttle); CONFIGS+=("config_lelocle_f$w.xml"); NAMES+=("lelocle_f$w")
  fi
done

# Check everything before anything is submitted
[ -d "$LL_CLASSES" ] || { echo "missing: $LL_CLASSES (run prepare_le_locle.sh first)"; exit 1; }
for i in "${!NAMES[@]}"; do
  [ -f "$SCENARIO/${CONFIGS[$i]}" ] || { echo "missing: $SCENARIO/${CONFIGS[$i]} (run prepare_le_locle.sh first)"; exit 1; }
  [ ! -e "$RUNS/${NAMES[$i]}" ] || { echo "exists already, not overwritten: $RUNS/${NAMES[$i]}"; exit 1; }
done
echo "${#NAMES[@]} runs: ${NAMES[*]}"

for i in "${!NAMES[@]}"; do
  node=${NODES[$((i % 2))]}
  if [ "$DRY_RUN" = "1" ]; then
    echo "dry run, would submit: sbatch --nodelist=$node --job-name=${NAMES[$i]} run_le_locle.sbatch" \
      "${KINDS[$i]} ${CONFIGS[$i]} ${NAMES[$i]}"
  else
    sbatch --nodelist="$node" --job-name="${NAMES[$i]}" run_le_locle.sbatch \
      "${KINDS[$i]}" "${CONFIGS[$i]}" "${NAMES[$i]}"
  fi
done

[ "$DRY_RUN" = "1" ] || squeue -u "$USER"
echo "Progress: tail -n 3 <name>_<job>.log ; afterwards: bash collect_le_locle.sh ${NAMES[*]}"
