#!/bin/bash
# Step 1 on Piora (login node, about a minute): compile the Le Locle extension and write the run configs.
# Reads config files only; no agents are opened and no simulation is started.
#
#   bash prepare_le_locle.sh
#
# Writes into $SCENARIO (next to the base config, so that its relative paths keep working):
#   config_lelocle_b0regel.xml   reference: original timetable, no shuttle, waiting-time rule
#   config_lelocle_f<N>.xml      timetable without the 72 courses of line 342, shuttle with N vehicles, same rule
# Existing files are never overwritten: remove them yourself first if you want to rebuild.
set -euo pipefail
cd "$(dirname "$0")"
source ./le_locle_env.sh

for f in LeLocleShuttle.java fahrplan_ohne_342_09_15.xml.gz drt_halte.xml bahnhof_ids.txt; do
  [ -f "$LL_INPUTS/$f" ] || { echo "missing: $LL_INPUTS/$f"; exit 1; }
done
for N in $FLEETS; do
  [ -f "$LL_INPUTS/fleet_$N.xml" ] || { echo "missing: $LL_INPUTS/fleet_$N.xml"; exit 1; }
done
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
TARGETS=("config_${B0_NAME}.xml")
for N in $FLEETS; do TARGETS+=("config_lelocle_f$N.xml"); done
for t in "${TARGETS[@]}"; do
  [ ! -e "$SCENARIO/$t" ] || { echo "exists already, not overwritten: $SCENARIO/$t"; exit 1; }
done
[ ! -e "$LL_CLASSES" ] || { echo "exists already, not overwritten: $LL_CLASSES"; exit 1; }

echo "== compile the Le Locle extension against $JAR"
mkdir "$LL_CLASSES"
javac -encoding UTF-8 -cp "$JAR" -d "$LL_CLASSES" "$LL_INPUTS/LeLocleShuttle.java"

RAIL_IDS=$(tr -d '\n' < "$LL_INPUTS/bahnhof_ids.txt")
LAUNCH=(java -Xmx2g -cp "$LL_CLASSES:$JAR" "$LL_MAIN")
# Events and agents only in the first and the last iteration, as in the Entre-deux-Lacs runs
# (a cloned events file has several GB).
INTERVALS=(--config:controller.writeEventsInterval "$LAST_ITERATION"
           --config:controller.writePlansInterval "$LAST_ITERATION")

cd "$SCENARIO"
echo "== reference with the waiting-time rule"
"${LAUNCH[@]}" prepare-b0 "$BASE_CONFIG" "config_${B0_NAME}.xml" "$MAX_FIRST_WAIT_MIN" \
  "$RUNS/$B0_NAME" "$LAST_ITERATION" "${INTERVALS[@]}"

echo "== shuttle runs"
for N in $FLEETS; do
  "${LAUNCH[@]}" prepare "$BASE_CONFIG" "$LL_INPUTS/fleet_$N.xml" "$LL_INPUTS/drt_halte.xml" \
    "config_lelocle_f$N.xml" "$RAIL_IDS" "$ACCESS_RADIUS_M" "$RUNS/lelocle_f$N" "$LAST_ITERATION" \
    "$MAX_FIRST_WAIT_MIN" --drt-threads "$DRT_THREADS" \
    --config:transit.transitScheduleFile "$LL_INPUTS/fahrplan_ohne_342_09_15.xml.gz" "${INTERVALS[@]}"
done

echo "== what the configs say"
for t in "${TARGETS[@]}"; do
  echo "$t: $(grep -oE 'name="(sampleSize|lastIteration|maxFirstWait_min|transitScheduleFile|inputNetworkFile)" value="[^"]*"' "$t" \
    | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | tr '\n' ' ')$(grep -oE 'fleet_[0-9]+\.xml' "$t" | head -n 1)"
done
echo "Next: DRY_RUN=1 bash submit_le_locle.sh    (shows the jobs, submits nothing)"
