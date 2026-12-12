#!/bin/bash
# Step 3 on Piora: a short shuttle run (4 vehicles, iterations 0-5) before the long runs.
# Check in $RUNS/shuttle_test: the run finished, drt_customer_stats_shuttle.csv shows riders, the rejection
# rate is plausible, and the mode shares of the last iteration look sane.
#
#   bash shuttle_test.sh
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

sbatch --nodelist=piora7 --job-name=shuttle_test run_simulation.sbatch config_shuttle_f4.xml shuttle_test 5 1.0
squeue -u "$USER"
