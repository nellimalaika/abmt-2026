#!/bin/bash
# Potential run: a shuttle at every bus stop of Neuchatel and of La Chaux-de-Fonds, no bus line removed there
# (item 9 of docs/nelli_aenderungsvorschlaege.md, 13 December 2026; docs/city_potential_run.md). Same
# conditions as the combined runs (combined_runs.sh); only the two city services and the run names are new.
# Writes the configs into $SCENARIO and submits one job per run with run_simulation.sbatch, or with DRY_RUN=1
# only writes and shows them. The Java code needs no change.
#
#   DRY_RUN=1 bash city_runs.sh                       config and the sbatch line, nothing submitted; the config
#                                                     goes to $SCENARIO/dry_run
#   bash city_runs.sh [last iteration, default 60] [runs, default see RUNS_SPEC below]
#   bash city_runs.sh 60 "c-2.25:2:2:12:0"            Neuchatel only
#
# Runs, each "c<constant>:<Entre-deux-Lacs>:<Le Locle>:<Neuchatel>:<La Chaux-de-Fonds>" vehicles; 0 = that
# shuttle is not in the run. Default: the main case (2 and 2) plus 12 vehicles in each city. The mode choice
# does not see the fleet, so the requests measure the demand also if some are rejected; 12 vehicles are meant
# to keep rejections low (fleets of 6, 8, 12 and 16 exist). The comparison run is the main run
# comb_c-2.25_e2_l2_w (same config without the two cities); the reference stays comb_ref.
#
# Services ntl and cdf (modes shuttle_ntl, shuttle_ntl_feeder, shuttle_cdf, shuttle_cdf_feeder), written by
# combined_setup/town_line_inputs.py --place:
#   ntl   197 stop facilities (81 stop names) of Neuchatel, 9 platforms of Neuchatel station for shuttle + train,
#         vehicles start at "gare nord"
#   cdf   234 stop facilities (105 names) of La Chaux-de-Fonds, 7 platforms of its station, vehicles start
#         at "gare"
#   both  8 seats, service 09:00-15:15, no hub rule, 10 min maximum wait, 500 m walk (as Le Locle);
#         1.5 x direct + 10 min, 60 s stops, the run's constant, zone fares, waiting rule 60 min
#   timetable  with Le Locle in the run: the Le Locle timetable (without the 72 runs of line 342), as in the
#         main run; without Le Locle: the base config's timetable. No line is removed in the two cities.
#
# Inputs: $TOWN_INPUTS (results/town_line_inputs of the team repo: city_ntl_09_15, city_cdf_09_15), copied
# into $SCENARIO/city_ntl and $SCENARIO/city_cdf. Everything else must be in $SCENARIO from the combined runs:
# shuttle/, lelocle/, combined/. Existing configs and run folders are never overwritten.
#
# PIORA_ENV, BASE_CONFIG, TOWN_INPUTS and DRT_THREADS can be set from outside, for the local dry run.
set -euo pipefail
cd "$(dirname "$0")"
JOBS_DIR=$(pwd)
source "${PIORA_ENV:-./piora_env.sh}"

LAST=${1:-$LAST_ITERATION}
RUNS_SPEC=${2:-"c-2.25:2:2:12:12"}
DRY_RUN=${DRY_RUN:-0}
NAME_SUFFIX=${NAME_SUFFIX:-}
[[ "$NAME_SUFFIX" =~ ^[A-Za-z0-9_.-]*$ ]] || { echo "bad NAME_SUFFIX: $NAME_SUFFIX"; exit 1; }
BASE_CONFIG=${BASE_CONFIG:-config_cloned.xml}
TOWN_INPUTS=${TOWN_INPUTS:-/home/hatim1709/abmt/town_line_inputs}
DRT_THREADS=${DRT_THREADS:-8}
WAIT_RULE_MIN=60
NODES=(piora7 piora8)

# --- check every input before anything is written
[ -f "$JAR" ] || { echo "missing: $JAR"; exit 1; }
[ -f "$SCENARIO/$BASE_CONFIG" ] || { echo "missing: $SCENARIO/$BASE_CONFIG"; exit 1; }
for f in combined/transit_vehicles_by_line.xml.gz combined/network_artificial_fixed.xml.gz; do
  [ -f "$SCENARIO/$f" ] || { echo "missing: $SCENARIO/$f (combined_runs.sh copies it)"; exit 1; }
done

NAMES=(); CONSTANTS=(); EDL=(); LL=(); NTL=(); CDF=()
for spec in $RUNS_SPEC; do
  IFS=: read -r c e l n d <<< "$spec"
  [ -n "$e" ] && [ -n "$l" ] && [ -n "$n" ] && [ -n "$d" ] && [ "${c:0:1}" = c ] || {
    echo "bad run: $spec (c<constant>:<edl>:<lelocle>:<neuchatel>:<la chaux-de-fonds>)"; exit 1; }
  [ "$((n + d))" -gt 0 ] || { echo "$spec: at least one city needs vehicles"; exit 1; }
  for pair in "ntl:$n" "cdf:$d"; do
    key=${pair%%:*}; size=${pair##*:}
    [ "$size" -eq 0 ] && continue
    for f in drt_stops.xml station_ids.txt "fleet_$size.xml"; do
      [ -f "$TOWN_INPUTS/city_${key}_09_15/$f" ] || { echo "missing: $TOWN_INPUTS/city_${key}_09_15/$f"; exit 1; }
    done
  done
  if [ "$e" -gt 0 ]; then
    for f in shuttle_stops.xml feeder_station_ids.txt "fleet_$e.xml"; do
      [ -f "$SCENARIO/shuttle/$f" ] || { echo "missing: $SCENARIO/shuttle/$f"; exit 1; }
    done
  fi
  if [ "$l" -gt 0 ]; then
    for f in drt_halte.xml bahnhof_ids.txt fahrplan_ohne_342_09_15.xml.gz "fleet_$l.xml"; do
      [ -f "$SCENARIO/lelocle/$f" ] || { echo "missing: $SCENARIO/lelocle/$f (combined_runs.sh copies it)"; exit 1; }
    done
  fi
  NAMES+=("comb_${c}_e${e}_l${l}_ntl${n}_cdf${d}$NAME_SUFFIX")
  CONSTANTS+=("${c#c}"); EDL+=("$e"); LL+=("$l"); NTL+=("$n"); CDF+=("$d")
done
for name in "${NAMES[@]}"; do
  [ ! -e "$SCENARIO/config_$name.xml" ] || { echo "exists already, not overwritten: $SCENARIO/config_$name.xml"; exit 1; }
  [ ! -e "$RUNS/$name" ] || { echo "exists already, not overwritten: $RUNS/$name"; exit 1; }
done
echo "${#NAMES[@]} runs: ${NAMES[*]}"

for key in ntl cdf; do
  mkdir -p "$SCENARIO/city_$key"
  cp -n "$TOWN_INPUTS/city_${key}_09_15"/drt_stops.xml "$TOWN_INPUTS/city_${key}_09_15"/station_ids.txt \
    "$TOWN_INPUTS/city_${key}_09_15"/fleet_*.xml "$SCENARIO/city_$key/"
done

join() { local IFS=,; echo "$*"; }

for i in "${!NAMES[@]}"; do
  name=${NAMES[$i]}
  config="config_$name.xml"
  services=(); fleets=(); stops=(); stations=(); hub=(); wait=(); walk=(); schedule=()
  if [ "${EDL[$i]}" -gt 0 ]; then
    services+=(edl); fleets+=("shuttle/fleet_${EDL[$i]}.xml"); stops+=(shuttle/shuttle_stops.xml)
    stations+=(shuttle/feeder_station_ids.txt); hub+=(true); wait+=(15); walk+=(550)
  fi
  if [ "${LL[$i]}" -gt 0 ]; then
    services+=(lelocle); fleets+=("lelocle/fleet_${LL[$i]}.xml"); stops+=(lelocle/drt_halte.xml)
    stations+=(lelocle/bahnhof_ids.txt); hub+=(false); wait+=(10); walk+=(500)
    schedule=(--config:transit.transitScheduleFile lelocle/fahrplan_ohne_342_09_15.xml.gz)
  fi
  for pair in "ntl:${NTL[$i]}" "cdf:${CDF[$i]}"; do
    key=${pair%%:*}; size=${pair##*:}
    [ "$size" -eq 0 ] && continue
    services+=("$key"); fleets+=("city_$key/fleet_$size.xml"); stops+=("city_$key/drt_stops.xml")
    stations+=("city_$key/station_ids.txt"); hub+=(false); wait+=(10); walk+=(500)
  done

  (cd "$SCENARIO" && java -Xmx8g -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle \
    --input-config-path "$BASE_CONFIG" --output-config-path "$config" \
    --services "$(join "${services[@]}")" --fleet-path "$(join "${fleets[@]}")" \
    --stops-path "$(join "${stops[@]}")" --feeder-station-ids-path "$(join "${stations[@]}")" \
    --use-hub-rule "$(join "${hub[@]}")" --max-wait-min "$(join "${wait[@]}")" --max-walk-m "$(join "${walk[@]}")" \
    --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant "${CONSTANTS[$i]}" \
    --zone-fares true --wait-rule-min "$WAIT_RULE_MIN" --sample-size "$SAMPLE_SIZE" --drt-threads "$DRT_THREADS" \
    "${schedule[@]}" \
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
