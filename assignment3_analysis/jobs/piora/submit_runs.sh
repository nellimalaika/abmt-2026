#!/bin/bash
# Step 4 on Piora: the main runs, all with the same number of iterations.
#   reference   no shuttle (the comparison for every shuttle run, same settings otherwise)
#   f2 ... f8   shuttle with 2, 4, 6, 8 vehicles
# All start from the same agents (the baseline's output plans, cloned x10) and the same input network, as
# prepared by prepare.sbatch.
#
#   bash submit_runs.sh [last iteration]        default $LAST_ITERATION = 60 (course team, 8 December 2026)
#
# The jobs alternate between piora7 and piora8. Each node has 128 CPUs and 512 GB, so several runs fit on one
# node at the same time if the timing test showed that memory allows it.
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

LAST=${1:-$LAST_ITERATION}
NODES=(piora7 piora8)
i=0

submit() { # config name
  sbatch --nodelist=${NODES[$((i % 2))]} --job-name="$2" run_simulation.sbatch "$1" "$2" "$LAST" 1.0
  i=$((i + 1))
}

submit config_reference.xml reference
for N in 2 4 6 8; do
  submit config_shuttle_f$N.xml f$N
done
squeue -u "$USER"
