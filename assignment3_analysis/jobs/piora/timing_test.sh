#!/bin/bash
# Step 2 on Piora: how long does one iteration take, and how much memory does it need?
# Runs the reference (no shuttle) for iterations 0-2, once with the 10% sample and once cloned, one per node.
# Both start from the baseline outputs like the main runs (config_reference_10pct.xml: the baseline's agents
# as they are; config_reference.xml: cloned x10; see prepare.sbatch).
#
#   bash timing_test.sh
#
# Afterwards:  sacct -j <job ids> -o JobName,Elapsed,MaxRSS,State
# and in $RUNS/timing_*/stopwatch.csv the time per iteration. Multiply by the planned iterations (61: 0-60) to
# plan the main runs; set JAVA_MEM and --mem in run_simulation.sbatch from MaxRSS (+20%). Iterations 1-2
# replan more agents than the average iteration (17% re-choose modes in iterations 1-5, 5% later; see
# run_simulation.sbatch), so the estimate errs on the long side.
set -euo pipefail
cd "$(dirname "$0")"
source ./piora_env.sh

sbatch --nodelist=piora7 --job-name=timing_10pct run_simulation.sbatch config_reference_10pct.xml timing_10pct 2 0.1
sbatch --nodelist=piora8 --job-name=timing_cloned run_simulation.sbatch config_reference.xml timing_cloned 2 1.0
squeue -u "$USER"
