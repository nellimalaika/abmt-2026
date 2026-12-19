#!/bin/bash
# Local end-to-end test of the combined run (both shuttles in one run, 12 December 2026) with invented agents
# (no personal data). Same chain as on Piora (jobs/piora/combined/), only local and with 3 iterations:
#   invented agents around the Entre-deux-Lacs and the Le Locle stops, and a stand-in for the baseline outputs
#   -> clone x2 -> reference config with the waiting rule -> combined config (services edl and lelocle, Le
#   Locle schedule without line 342 from 09:00 to 15:00, zone fares, constant -2.4) -> 3 iterations of each
#   -> checks: all iterations ran, no invalid utilities, both shuttles carried passengers, fares built for
#   both services, event summary written, rejected travellers continue with a substitute trip, plans
#   bypassing the waiting rule counted (and fixed from iteration 1) in both runs.
# Takes about 10-15 minutes.
#
# Usage: bash jobs/run_combined_smoke_test.sh <empty output folder> [path to switzerland-2.0.0.jar]
#        SKIP_REFERENCE=1 to run only the combined run.
set -euo pipefail

HERE=$(cd "$(dirname "$0")/.." && pwd)                  # assignment3_analysis
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
JAR=${2:-$HERE/../../abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar}
PYTHON=${PYTHON:-$HERE/../../.venv/bin/python}
JAVA_OPTS=${JAVA_OPTS:--Xmx5g}   # WSL here has 7 GB
PKG=org.eqasim.switzerland.ch_cmdp
LL_INPUTS=$HERE/results/le_locle_piora/inputs
LAST=2
[ -z "$(ls -A "$OUT")" ] || { echo "not empty: $OUT"; exit 1; }

echo "== 1. invent agents (Entre-deux-Lacs and Le Locle) and the stand-in for the baseline outputs"
$PYTHON "$HERE/synthetic_smoke_test.py" --scenario "$HERE/../../scenario_inputs" \
  --shuttle-inputs "$HERE/results/shuttle_inputs" --out "$OUT" --baseline-output \
  --shuttle-mode shuttle_edl --lelocle-stops "$LL_INPUTS/drt_halte.xml" --lelocle-agents 60

cd "$OUT"
cp "$LL_INPUTS/drt_halte.xml" stops_lelocle.xml
cp "$LL_INPUTS/fleet_4.xml" fleet_lelocle_4.xml
cp "$LL_INPUTS/bahnhof_ids.txt" feeder_station_ids_lelocle.txt

echo "== 2. clone x2 from the baseline stand-in"
java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunCloneAgents \
  --input-config-path config_synthetic.xml --output-config-path config_x2.xml \
  --factor 2 --prefix cloned_ --max-shift-min 10 --seed 1 \
  --plans-path baseline_output/synthetic_agents.xml.gz \
  --households-path baseline_output/synthetic_homes.xml.gz \
  --vehicles-path baseline_output/synthetic_vehicles.xml.gz > clone.log 2>&1

# Both runs use the vehicles by line class and the fixed artificial links (decisions 2, 3 of 12 December), as on Piora
COMBINED_INPUTS=$HERE/results/combined_inputs
adapt() { java $JAVA_OPTS -cp "$JAR" $PKG.shuttle.RunAdaptConfigForShuttle "$@" \
  --config:transit.vehiclesFile "$COMBINED_INPUTS/transit_vehicles_by_line.xml.gz" \
  --config:network.inputNetworkFile "$COMBINED_INPUTS/network_artificial_fixed.xml.gz" >> adapt.log 2>&1; }

echo "== 3. reference and combined configs"
adapt --input-config-path config_x2.xml --output-config-path config_reference.xml --shuttle false \
  --sample-size 1.0 --wait-rule-min 60
adapt --input-config-path config_x2.xml --output-config-path config_combined.xml \
  --services edl,lelocle \
  --fleet-path fleet_2.xml,fleet_lelocle_4.xml \
  --stops-path shuttle_stops.xml,stops_lelocle.xml \
  --feeder-station-ids-path feeder_station_ids.txt,feeder_station_ids_lelocle.txt \
  --use-hub-rule true,false --max-wait-min 15,10 --max-walk-m 550,500 \
  --alpha 1.5 --beta-min 10 --stop-duration-s 60 --shuttle-constant -2.4 \
  --wait-rule-min 60 --sample-size 1.0 --drt-threads 2 \
  --config:transit.transitScheduleFile "$LL_INPUTS/fahrplan_ohne_342_09_15.xml.gz"
grep -E 'name="(transitScheduleFile|vehiclesFile|inputNetworkFile|fixBypassingPlans|mode|feederMode|maxWaitTime|maxWalkDistance|alpha_u|maxFirstWait_min|maxTransferWait_min|useHubRule|zoneFares)"' \
  config_combined.xml | sed 's/^[ \t]*//' | sort | uniq -c

run() { # config, name, further --config: options
  java $JAVA_OPTS -cp "$JAR" $PKG.RunSimulation --config-path "$1" \
    --config:controller.lastIteration "$LAST" --config:controller.outputDirectory "output_$2" \
    --config:global.numberOfThreads 6 --config:qsim.numberOfThreads 4 "${@:3}" > "$2.log" 2>&1 \
    || { echo "$2 failed, see $OUT/$2.log"; grep -nE 'Exception|Error' "$2.log" | head -20; exit 1; }
  local ran illegal invalid
  ran=$(tail -n 1 "output_$2/modestats.csv" | cut -d ';' -f 1)
  [ "$ran" = "$LAST" ] || { echo "$2 stopped after iteration $ran, not $LAST"; exit 1; }
  illegal=$(grep -c 'Received illegal utility' "$2.log" || true)
  invalid=$(grep -c 'ShuttleDiagnostics\] invalid utility' "$2.log" || true)
  [ "$illegal" = 0 ] && [ "$invalid" = 0 ] \
    || { echo "$2: invalid utilities: $illegal warnings of the mode choice, $invalid shuttle cases"; exit 1; }
  python3 "$HERE/jobs/piora/event_summary.py" "output_$2"
  # Plans bypassing the waiting rule (decision 5): checked before every mobsim, fixed from iteration 1 on
  [ -f "output_$2/wait_rule_check.csv" ] || { echo "$2: wait_rule_check.csv missing"; exit 1; }
  echo "$2 waiting-rule check:"; sed 's/^/  /' "output_$2/wait_rule_check.csv"
  # Vehicles by line class and fixed artificial links in use (decisions 2, 3)
  grep -q 'transit_vehicles_by_line' "output_$2/output_config.xml" && grep -q 'network_artificial_fixed' "output_$2/output_config.xml" \
    || { echo "$2: new vehicles or network not in the output config"; exit 1; }
  echo "$2 bus vehicle types in use: $(zcat "output_$2/output_transitVehicles.xml.gz" | grep -oE 'type="Bus[^"]*"' | sort | uniq -c | tr -s ' ' | tr '\n' ' ')"
  echo "-- $2: iterations 0-$ran, no invalid utilities"
}

echo "== 4. combined run (iterations 0-$LAST)"
run config_combined.xml combined
grep -h 'Shuttle fares for' combined.log | sed 's/.*ShuttleFares[^ ]* //' | cut -c1-160
for mode in shuttle_edl shuttle_lelocle shuttle_edl_feeder shuttle_lelocle_feeder; do
  # legs file: count only, nothing printed from its rows
  n=$(zcat output_combined/output_legs.csv.gz | cut -d ';' -f 1-12 | grep -c ";$mode;" || true)
  echo "legs with mode or routing mode $mode: $n"
done
for mode in shuttle_edl shuttle_lelocle; do
  f=output_combined/drt_customer_stats_$mode.csv
  [ -f "$f" ] && echo "$mode customer stats, last line: $(tail -n 1 "$f" | cut -c1-200)"
done
grep -q 'Shuttle fares for edl' combined.log && grep -q 'Shuttle fares for lelocle' combined.log \
  || { echo "fares not built for both services"; exit 1; }
# Pooled share per shuttle (12 December): each shuttle's sharing file counts its own rides only (DRT's tracker
# counted both shuttles in each file). Last iteration: nTotal (sharing file) = rides (customer stats).
for mode in shuttle_edl shuttle_lelocle; do
  total=$(tail -n 1 "output_combined/drt_sharing_metrics_$mode.csv" | awk -F';' '{printf "%d", $6}')
  rides=$(tail -n 1 "output_combined/drt_customer_stats_$mode.csv" | awk -F';' '{print $3}')
  echo "$mode pooling file, last iteration: $(tail -n 1 "output_combined/drt_sharing_metrics_$mode.csv") (rides $rides)"
  [ "$total" = "$rides" ] || { echo "$mode: sharing file counts $total rides, customer stats $rides"; exit 1; }
done
# Time window from the request (13 December): every request's latest pick-up is the maximum wait after the
# request, the same for all requests of one shuttle (before, it was counted from the planned departure).
$PYTHON - output_combined/output_events.xml.gz <<'PY' || { echo "request windows not counted from the request"; exit 1; }
import gzip, re, sys
from collections import defaultdict
waits = defaultdict(list)
for line in gzip.open(sys.argv[1], "rt"):
    if 'type="DrtRequest submitted"' in line:
        a = dict(re.findall(r'(\w+)="([^"]*)"', line))
        waits[a["mode"]].append(round(float(a["latestPickupTime"]) - float(a["time"]), 3))
ok = bool(waits)
for mode, w in sorted(waits.items()):
    print(f"{mode}: {len(w)} requests, latest pick-up - request time from {min(w)} to {max(w)} s")
    ok = ok and min(w) == max(w) > 0
sys.exit(0 if ok else 1)
PY
# Rejected travellers go on with a substitute trip (decisions 1b, 1c): in the last iteration every rejection is
# a substitute trip, or an abort counted as "aborted" (no route); no other shuttle abort before the end of the day
echo "substitute trips per iteration (shuttle_substitutes.csv):"; cat output_combined/shuttle_substitutes.csv
rejected=$(awk -F, '$1=="PassengerRequest rejected" {s+=$4} END {print s+0}' output_combined/event_summary.csv)
aborts=$(awk -F, '$1=="stuckAndAbort" && $2 ~ /^shuttle_/ && $3 < 30 {s+=$4} END {print s+0}' output_combined/event_summary.csv)
substituted=$(awk -F';' -v it=$LAST '$1==it && $4!="aborted" {s+=$5} END {print s+0}' output_combined/shuttle_substitutes.csv)
noroute=$(awk -F';' -v it=$LAST '$1==it && $4=="aborted" {s+=$5} END {print s+0}' output_combined/shuttle_substitutes.csv)
echo "iteration $LAST: $rejected rejections, $substituted substitute trips, $noroute without route, $aborts shuttle aborts before 30:00"
[ "$aborts" = "$noroute" ] && [ "$rejected" = $((substituted + noroute)) ] \
  || { echo "rejected requests not all turned into substitute trips"; exit 1; }
grep -h 'Whole-trip ticket in use' combined.log | sed 's/.*ShuttleFeederUtilityEstimator[^ ]* //' \
  || echo "no shuttle + train trip was estimated (whole-trip ticket not exercised)"

if [ "${SKIP_REFERENCE:-0}" != 1 ]; then
  echo "== 5. reference with the waiting rule (iterations 0-$LAST)"
  # The reference has no shuttle modes; on Piora it starts from the baseline plans, which have none. Here the
  # invented agents' shuttle legs become walks (invented data, no personal data).
  zcat cloned_synthetic_agents.xml.gz | sed -e 's/shuttle_edl/walk/g' -e 's/shuttle_lelocle/walk/g' \
    | gzip > reference_agents.xml.gz
  run config_reference.xml reference --config:plans.inputPlansFile reference_agents.xml.gz
  grep -q 'WaitRuleConstraint' output_reference/output_config.xml \
    || { echo "waiting rule missing in the reference's output config"; exit 1; }
fi
echo "== done: $OUT"
