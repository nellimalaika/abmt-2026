#!/bin/bash
# Control run for the Le Locle replacement (Hatim, 14 December 2026, for the presentation's question "why not
# just cut the buses?"): line 342 cut from 09:00 to 15:00 as in the main run, but no Le Locle shuttle.
# Everything else is the main run comb_c-2.25_e2_l2_w: Entre-deux-Lacs shuttle at -2.25 with 2 vehicles, the
# timetable without the 72 runs of line 342, vehicles by line class, fixed artificial links, zone fares,
# waiting rule 60 min, 1.5 x direct + 10 min, 60 s stops.
#   Against the main run, the only difference is the missing Le Locle service, so the trips that lost their bus
#   show what the shuttle adds to the cut. Against comb_ref, they show what the cut alone does.
#
#   DRY_RUN=1 bash lelocle_cut_only_run.sh     the config and the sbatch line, nothing submitted; the config
#                                              goes to $SCENARIO/dry_run
#   bash lelocle_cut_only_run.sh [last iteration, default 60]
#
# Run name: comb_c-2.25_e2_l0_w (Le Locle: 0 vehicles, line 342 still cut; "_w" as the main run: with the
# service-window fix). Reference: comb_ref. Needs in $SCENARIO what combined_runs.sh copied there: shuttle/,
# lelocle/fahrplan_ohne_342_09_15.xml.gz, combined/. An existing config or run folder is never overwritten.
#
# PIORA_ENV, BASE_CONFIG, DRT_THREADS and NODE can be set from outside.
set -euo pipefail
cd "$(dirname "$0")"
JOBS_DIR=$(pwd)
source "${PIORA_ENV:-./piora_env.sh}"

LAST=${1:-$LAST_ITERATION}
DRY_RUN=${DRY_RUN:-0}
BASE_CONFIG=${BASE_CONFIG:-config_cloned.xml}
DRT_THREADS=${DRT_THREADS:-8}
NODE=${NODE:-piora7}
WAIT_RULE_MIN=60
CONSTANT=-2.25
EDL_VEHICLES=2
name="comb_c${CONSTANT}_e${EDL_VEHICLES}_l0_w"
config="config_$name.xml"

# --- check every input before anything is written
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
for f in shuttle/shuttle_stops.xml shuttle/feeder_station_ids.txt "shuttle/fleet_$EDL_VEHICLES.xml" \
         lelocle/fahrplan_ohne_342_09_15.xml.gz combined/transit_vehicles_by_line.xml.gz \
         combined/network_artificial_fixed.xml.gz; do
  [ -f "$SCENARIO/$f" ] || { echo "missing: $SCENARIO/$f (combined_runs.sh copies it)"; exit 1; }
done
[ ! -e "$SCENARIO/$config" ] || { echo "exists already, not overwritten: $SCENARIO/$config"; exit 1; }
[ ! -e "$RUNS/$name" ] || { echo "exists already, not overwritten: $RUNS/$name"; exit 1; }
echo "1 run: $name"

(cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
  --input-config-path "$BASE_CONFIG" --output-config-path "$config" \
  --services edl \
  --fleet-path "shuttle/fleet_${EDL_VEHICLES}.xml" \
  --stops-path shuttle/shuttle_stops.xml \
  --feeder-station-ids-path shuttle/feeder_station_ids.txt \
  --use-hub-rule true --max-wait-min 15 --max-walk-m 550 \
  --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant="$CONSTANT" \
  --zone-fares true --wait-rule-min "$WAIT_RULE_MIN" --sample-size "$SAMPLE_SIZE" --drt-threads "$DRT_THREADS" \
  --config:transit.transitScheduleFile lelocle/fahrplan_ohne_342_09_15.xml.gz \
  --config:transit.vehiclesFile combined/transit_vehicles_by_line.xml.gz \
  --config:network.inputNetworkFile combined/network_artificial_fixed.xml.gz > /dev/null)
echo "$name: $(grep -oE 'name="(alpha_u|maxFirstWait_min|maxTransferWait_min|transitScheduleFile|vehiclesFile|inputNetworkFile|sampleSize)" value="[^"]*"' \
  "$SCENARIO/$config" | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | sort -u | tr '\n' ' ')$(grep -oE '(shuttle|lelocle)/fleet_[0-9]+\.xml' \
  "$SCENARIO/$config" | tr '\n' ' ')"

submit=(sbatch --nodelist="$NODE" --cpus-per-task=20 --mem=100G --job-name="$name"
        run_simulation.sbatch "$config" "$name" "$LAST" 1.0)
if [ "$DRY_RUN" = 1 ]; then
  echo "  dry run, would submit: JAVA_MEM=90g ${submit[*]}"
  mkdir -p "$SCENARIO/dry_run" && mv -f "$SCENARIO/$config" "$SCENARIO/dry_run/$config"
  echo "Dry run: config in $SCENARIO/dry_run, nothing submitted; the real call writes it again"
else
  JAVA_MEM=90g "${submit[@]}"
  squeue -u "$USER"
fi
cd "$JOBS_DIR"
echo "Afterwards: bash collect_outputs.sh $name"
