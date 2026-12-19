#!/bin/bash
#SBATCH --job-name=prepare
#SBATCH --partition=defq
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --output=prepare_%j.log
#
# Step 1 on Piora: prepare the agents and write the configs of all runs.
# Submit from this folder:  sbatch --nodelist=piora7 prepare.sbatch
#
# Every run starts from the baseline outputs (course team, 8 December 2026), all in the same way, so that the
# shuttle is the only difference between a reference and a shuttle run:
#   agents     the baseline's output plans in $BASELINE_OUTPUT (with its households and vehicles): each agent's
#              plan after the baseline's 60 iterations and its calibrated car constant (carASC). Only the
#              selected plan is kept (see AgentCloner.java). Cloned x$CLONE_FACTOR for the main runs; taken
#              as they are (factor 1) for the 10% timing run.
#   network    the INPUT network named in neuchatel_config.xml, not the baseline's output network: the network
#              calibration (kept active, nothing updated, see RunAdaptConfigForShuttle) applies the calibrated
#              speed factors when a run starts, as it did in the baseline. On the output network they would
#              count twice. Road capacities are corrected for the sample size of each run.
#   settings   neuchatel_config.xml (= the baseline's config without calibration updates), then
#              RunAdaptConfigForShuttle; the number of iterations is set per run (run_simulation.sbatch).
#
# Writes into $SCENARIO:
#   cloned_output_{plans,households,vehicles}.xml.gz    the agents x10 (see AgentCloner.java)
#   uncloned_output_{plans,households,vehicles}.xml.gz  the agents as they are, one plan each (10% sample)
#   config_cloned.xml           course config pointing to the cloned files
#   config_uncloned.xml         course config pointing to the uncloned files
#   config_reference_10pct.xml  reference without shuttle, 10% sample (timing test only)
#   config_reference.xml        reference without shuttle, cloned
#   config_shuttle_f<N>.xml     shuttle with N vehicles, cloned (N = 2, 4, 6, 8)
# Variants (open destinations, surcharge, waiting time) come later with variants.sh, once the fleet is chosen.
set -euo pipefail
source "$SLURM_SUBMIT_DIR/piora_env.sh"

# The baseline outputs, by exact name (the files hold personal data and stay in $BASELINE_OUTPUT)
START_FILES=(
  --plans-path "$BASELINE_OUTPUT/output_plans.xml.gz"
  --households-path "$BASELINE_OUTPUT/output_households.xml.gz"
  --vehicles-path "$BASELINE_OUTPUT/output_vehicles.xml.gz"
)
for f in output_plans.xml.gz output_households.xml.gz output_vehicles.xml.gz; do
  [ -f "$BASELINE_OUTPUT/$f" ] || { echo "missing: $BASELINE_OUTPUT/$f (see piora_env.sh)"; exit 1; }
done

cd "$SCENARIO"
mkdir -p shuttle
cp "$SHUTTLE_INPUTS"/shuttle_stops.xml "$SHUTTLE_INPUTS"/feeder_station_ids.txt "$SHUTTLE_INPUTS"/fleet_*.xml shuttle/

clone() { # factor, prefix, output config
  java -Xmx80g -cp "$JAR" $PKG.shuttle.RunCloneAgents \
    --input-config-path neuchatel_config.xml --output-config-path "$3" \
    --factor "$1" --prefix "$2" --max-shift-min 10 --seed 1 "${START_FILES[@]}"
}

echo "== agents from the baseline outputs: x$CLONE_FACTOR and x1"
clone "$CLONE_FACTOR" cloned_ config_cloned.xml
clone 1 uncloned_ config_uncloned.xml

adapt() { java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle "$@"; }

echo "== reference configs"
adapt --input-config-path config_uncloned.xml --output-config-path config_reference_10pct.xml --shuttle false
adapt --input-config-path config_cloned.xml --output-config-path config_reference.xml --shuttle false \
  --sample-size "$SAMPLE_SIZE"

echo "== shuttle configs"
for N in 2 4 6 8; do
  adapt --input-config-path config_cloned.xml --output-config-path config_shuttle_f$N.xml \
    --sample-size "$SAMPLE_SIZE" --fleet-path shuttle/fleet_$N.xml --stops-path shuttle/shuttle_stops.xml \
    --feeder-station-ids-path shuttle/feeder_station_ids.txt
done

echo "== network in the configs (must be the input network, not output_network.xml.gz)"
grep -H 'name="inputNetworkFile"' config_reference_10pct.xml config_reference.xml config_shuttle_f*.xml
ls -la config_*.xml
