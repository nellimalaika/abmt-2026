#!/bin/bash
# Runs with a third shuttle: line 108 in Neuchatel (Place Pury - Temple des Valangines) replaced from 09:00 to
# 15:00 (item 7 of docs/nelli_aenderungsvorschlaege.md, 13 December 2026; docs/line108_run.md). Same conditions
# as the combined runs (combined_runs.sh); only the third service, its timetable and the run names are new.
# Writes the configs into $SCENARIO and submits one job per run with run_simulation.sbatch, or with DRY_RUN=1
# only writes and shows them. The Java code needs no change: RunAdaptConfigForShuttle takes any number of
# services.
#
#   DRY_RUN=1 bash line108_runs.sh                    configs and the sbatch lines, nothing submitted; the
#                                                     configs go to $SCENARIO/dry_run
#   bash line108_runs.sh [last iteration, default 60] [runs, default see RUNS_SPEC below]
#   bash line108_runs.sh 60 "c-2.25:0:0:2"            line 108 alone: the other two shuttles are left out and
#                                                     line 342 runs all day
#   VARIANT=station bash line108_runs.sh              the shuttle also serves the station forecourt (gare nord,
#                                                     gare sud) and has the mode shuttle + train
#
# Runs, each "c<constant>:<Entre-deux-Lacs vehicles>:<Le Locle vehicles>:<line 108 vehicles>"; 0 vehicles = that
# shuttle is not in the run. Default: the fleets of the two areas by the 4% rule (2 and 2, rerun of 13
# December) with 1, 2 and 3 vehicles for line 108. The mode choice does not see the fleet, so the three runs
# have the same demand; the fleet for line 108 is the smallest that rejects at most about 4% (decision 8).
# The reference stays comb_ref (full timetable, no shuttle).
#
# Service ntl108 (modes shuttle_ntl108, shuttle_ntl108_feeder), written by combined_setup/town_line_inputs.py:
#   VARIANT=line     (default) the 17 stops of the 72 removed runs (13 stop names); no shuttle + train, because
#                    line 108 does not serve the station (nearest stop 514 m away). The strict replacement.
#   VARIANT=station  the same stops plus "gare nord" and "gare sud" (23 stops, 15 names) and the 9 platforms
#                    of Neuchatel station for shuttle + train. An offer the bus line never had.
#   both             fleets of 8 seats starting at Place Pury, in service 09:00-15:15; no hub rule, 10 min
#                    maximum wait, 500 m walk (as Le Locle); 1.5 x direct + 10 min, 60 s stops, the run's
#                    constant, zone fares (all stops in zone 10), waiting rule 60 min
#   timetable        with Le Locle in the run: without the 72 runs of line 342 and the 72 runs of line 108;
#                    without Le Locle: only line 108 cut
#
# Inputs: $TOWN_INPUTS (results/town_line_inputs of the team repo, both folders), copied into
# $SCENARIO/ntl108_line and $SCENARIO/ntl108_station. Everything else must be in $SCENARIO from the combined
# runs: shuttle/, lelocle/, combined/. Existing configs and run folders are never overwritten.
#
# PIORA_ENV, BASE_CONFIG, TOWN_INPUTS and DRT_THREADS can be set from outside, for the local dry run.
set -euo pipefail
cd "$(dirname "$0")"
JOBS_DIR=$(pwd)
source "${PIORA_ENV:-./piora_env.sh}"

LAST=${1:-$LAST_ITERATION}
RUNS_SPEC=${2:-"c-2.25:2:2:1 c-2.25:2:2:2 c-2.25:2:2:3"}
DRY_RUN=${DRY_RUN:-0}
VARIANT=${VARIANT:-line}
NAME_SUFFIX=${NAME_SUFFIX:-}
[[ "$NAME_SUFFIX" =~ ^[A-Za-z0-9_.-]*$ ]] || { echo "bad NAME_SUFFIX: $NAME_SUFFIX"; exit 1; }
BASE_CONFIG=${BASE_CONFIG:-config_cloned.xml}
TOWN_INPUTS=${TOWN_INPUTS:-/home/hatim1709/abmt/town_line_inputs}
DRT_THREADS=${DRT_THREADS:-8}
WAIT_RULE_MIN=60
NODES=(piora7 piora8)

case "$VARIANT" in
  line)    SOURCE="$TOWN_INPUTS/line108_09_15";         TAG="";    STATIONS=none ;;
  station) SOURCE="$TOWN_INPUTS/line108_09_15_station"; TAG="st";  STATIONS=ntl108_station/station_ids.txt ;;
  *) echo "bad VARIANT: $VARIANT (line or station)"; exit 1 ;;
esac
N_DIR="ntl108_$VARIANT"

# --- check every input before anything is written
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
for f in drt_stops.xml schedule_without_108_09_15.xml.gz schedule_without_342_and_108_09_15.xml.gz; do
  [ -f "$SOURCE/$f" ] || { echo "missing: $SOURCE/$f (combined_setup/town_line_inputs.py)"; exit 1; }
done
[ "$VARIANT" = line ] || [ -f "$SOURCE/station_ids.txt" ] || { echo "missing: $SOURCE/station_ids.txt"; exit 1; }
for f in combined/transit_vehicles_by_line.xml.gz combined/network_artificial_fixed.xml.gz; do
  [ -f "$SCENARIO/$f" ] || { echo "missing: $SCENARIO/$f (combined_runs.sh copies it)"; exit 1; }
done

NAMES=(); CONSTANTS=(); EDL=(); LL=(); N108=()
for spec in $RUNS_SPEC; do
  IFS=: read -r c e l n <<< "$spec"
  [ -n "$e" ] && [ -n "$l" ] && [ -n "$n" ] && [ "${c:0:1}" = c ] || {
    echo "bad run: $spec (c<constant>:<edl>:<lelocle>:<line 108>)"; exit 1; }
  [ "$n" -gt 0 ] || { echo "$spec: line 108 needs at least one vehicle"; exit 1; }
  [ -f "$SOURCE/fleet_$n.xml" ] || { echo "missing: $SOURCE/fleet_$n.xml"; exit 1; }
  if [ "$e" -gt 0 ]; then
    for f in shuttle_stops.xml feeder_station_ids.txt "fleet_$e.xml"; do
      [ -f "$SCENARIO/shuttle/$f" ] || { echo "missing: $SCENARIO/shuttle/$f"; exit 1; }
    done
  fi
  if [ "$l" -gt 0 ]; then
    for f in drt_halte.xml bahnhof_ids.txt "fleet_$l.xml"; do
      [ -f "$SCENARIO/lelocle/$f" ] || { echo "missing: $SCENARIO/lelocle/$f (combined_runs.sh copies it)"; exit 1; }
    done
  fi
  NAMES+=("comb_${c}_e${e}_l${l}_n${n}${TAG}$NAME_SUFFIX"); CONSTANTS+=("${c#c}"); EDL+=("$e"); LL+=("$l"); N108+=("$n")
done
for name in "${NAMES[@]}"; do
  [ ! -e "$SCENARIO/config_$name.xml" ] || { echo "exists already, not overwritten: $SCENARIO/config_$name.xml"; exit 1; }
  [ ! -e "$RUNS/$name" ] || { echo "exists already, not overwritten: $RUNS/$name"; exit 1; }
done
echo "${#NAMES[@]} runs: ${NAMES[*]}"

mkdir -p "$SCENARIO/$N_DIR"
cp -n "$SOURCE"/drt_stops.xml "$SOURCE"/fleet_*.xml "$SOURCE"/schedule_without_*.xml.gz "$SCENARIO/$N_DIR/"
[ "$VARIANT" = line ] || cp -n "$SOURCE"/station_ids.txt "$SCENARIO/$N_DIR/"
STATIONS=${STATIONS/ntl108_station/$N_DIR}

join() { local IFS=,; echo "$*"; }

for i in "${!NAMES[@]}"; do
  name=${NAMES[$i]}
  config="config_$name.xml"
  services=(); fleets=(); stops=(); stations=(); hub=(); wait=(); walk=()
  if [ "${EDL[$i]}" -gt 0 ]; then
    services+=(edl); fleets+=("shuttle/fleet_${EDL[$i]}.xml"); stops+=(shuttle/shuttle_stops.xml)
    stations+=(shuttle/feeder_station_ids.txt); hub+=(true); wait+=(15); walk+=(550)
  fi
  if [ "${LL[$i]}" -gt 0 ]; then
    services+=(lelocle); fleets+=("lelocle/fleet_${LL[$i]}.xml"); stops+=(lelocle/drt_halte.xml)
    stations+=(lelocle/bahnhof_ids.txt); hub+=(false); wait+=(10); walk+=(500)
    schedule="$N_DIR/schedule_without_342_and_108_09_15.xml.gz"
  else
    schedule="$N_DIR/schedule_without_108_09_15.xml.gz"
  fi
  services+=(ntl108); fleets+=("$N_DIR/fleet_${N108[$i]}.xml"); stops+=("$N_DIR/drt_stops.xml")
  stations+=("$STATIONS"); hub+=(false); wait+=(10); walk+=(500)

  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path "$BASE_CONFIG" --output-config-path "$config" \
    --services "$(join "${services[@]}")" --fleet-path "$(join "${fleets[@]}")" \
    --stops-path "$(join "${stops[@]}")" --feeder-station-ids-path "$(join "${stations[@]}")" \
    --use-hub-rule "$(join "${hub[@]}")" --max-wait-min "$(join "${wait[@]}")" --max-walk-m "$(join "${walk[@]}")" \
    --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant "${CONSTANTS[$i]}" \
    --zone-fares true --wait-rule-min "$WAIT_RULE_MIN" --sample-size "$SAMPLE_SIZE" --drt-threads "$DRT_THREADS" \
    --config:transit.transitScheduleFile "$schedule" \
    --config:transit.vehiclesFile combined/transit_vehicles_by_line.xml.gz \
    --config:network.inputNetworkFile combined/network_artificial_fixed.xml.gz > /dev/null)
  echo "$name: $(grep -oE 'name="(alpha_u|maxFirstWait_min|maxTransferWait_min|transitScheduleFile|inputNetworkFile|sampleSize)" value="[^"]*"' \
    "$SCENARIO/$config" | sed -E 's/name="([^"]*)" value="([^"]*)"/\1=\2/' | sort -u | tr '\n' ' ')$(grep -oE '[a-z0-9_]+/fleet_[0-9]+\.xml' \
    "$SCENARIO/$config" | tr '\n' ' ')$(grep -oE 'name="feederMode" value="[^"]*"' "$SCENARIO/$config" | tr '\n' ' ')"

  node=${NODES[$((i % 2))]}
  submit=(sbatch --nodelist="$node" --cpus-per-task=20 --mem=100G --job-name="$name"
          run_simulation.sbatch "$config" "$name" "$LAST" 1.0)
  if [ "$DRY_RUN" = 1 ]; then
    echo "  dry run, would submit: JAVA_MEM=90g ${submit[*]}"
    mkdir -p "$SCENARIO/dry_run" && mv -f "$SCENARIO/$config" "$SCENARIO/dry_run/$config"
  else
    JAVA_MEM=90g "${submit[@]}"
  fi
done

cd "$JOBS_DIR"
[ "$DRY_RUN" = 1 ] && echo "Dry run: configs in $SCENARIO/dry_run, nothing submitted; the real call writes them again"
[ "$DRY_RUN" = 1 ] || squeue -u "$USER"
echo "Afterwards: bash collect_outputs.sh ${NAMES[*]}"
