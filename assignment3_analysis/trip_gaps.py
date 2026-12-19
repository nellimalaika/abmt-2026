"""Step 2b: which trips does public transport serve badly or not at all?

For every simulated trip inside the canton, this script asks the eqasim batch routers two
questions: how long would the trip take door to door by public transport, and how long by
car? The trips come from the baseline run, so the mix of origins, destinations and
departure times is the model's travel demand. The routers use the model's own network,
timetable and routing settings.

Definitions:

- Trips: main mode car, car passenger, public transport, walk or bike; both ends inside
  the canton boundary; straight-line distance at least 1 km (shorter trips are walking
  distance). Trips to or from outside the canton (including the part of such a trip
  between home and the canton border), freight, and loop trips are left out.
- Public transport time: walk to the first stop + wait for the first departure + in-vehicle
  time + transfer walks and waits + walk from the last stop, for the simulated departure
  time.
- Car time: driving time on the calibrated network at free-flow speed, plus the walk to
  and from the road. The model itself adds no parking or access time for car.
- No connection (main measure): the public transport router finds no connection at the
  trip's departure time, or the first departure is more than 60 minutes away. The router
  returns nothing in the first case; such trips are kept and counted, not dropped.
- PT/car time ratio, for trips with a connection. The work plan defined "badly served" as
  a ratio above 2 (sensitivity 1.5 and 2.5). In the model this applies to about 9 in 10
  trips, also to those made by public transport today, so it does not separate places.
  The ratio is therefore reported as context, not used to select places.

Check: for the trips that were made by car or public transport in the simulation, the
script compares the router times with the simulated travel times (validation.csv).

Results are aggregated to trip ends (origin and destination) per 1 km grid cell, scaled
from the 10% sample to full size. Cells with fewer than 10 simulated trip ends are not
reported. Trip-level tables stay in the results folder, which Git ignores.

Usage, from this folder (Java 21 or newer and the built eqasim jar are needed):

  python trip_gaps.py --scenario ../../scenario_inputs \
      --jar ../../abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar \
      --out results/trip_gaps

Only the columns listed in TRIP_COLUMNS are read from the trips file; the person column
is never read.
"""

import argparse
import os
import re
import subprocess

import numpy as np
import pandas as pd
import shapefile  # pyshp
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep

SAMPLE_SHARE = 0.1
SCALE = 1.0 / SAMPLE_SHARE
CELL_M = 1000.0
MIN_CELL_ENDS = 10          # simulated trip ends; below this a cell is not reported
MIN_DISTANCE_M = 1000.0
RATIOS = (1.5, 2.0, 2.5)
NO_SERVICE_WAIT_MIN = 60.0
DAY = (6 * 3600, 20 * 3600)  # the daytime window of the ARE quality classes
MODES = {"car", "car_passenger", "pt", "walk", "bike"}
TRIP_COLUMNS = ["dep_time", "trav_time", "main_mode", "start_activity_type", "end_activity_type",
                "start_x", "start_y", "end_x", "end_y"]
CONFIGURATOR = "org.eqasim.switzerland.ch_cmdp.SwitzerlandConfigurator"
PT_ROUTER = "org.eqasim.core.tools.routing.RunBatchPublicTransportRouter"
ROAD_ROUTER = "org.eqasim.core.tools.routing.RunBatchRoadRouter"


def read_boundary(path):
    reader = shapefile.Reader(path)
    return prep(unary_union([shape(s.__geo_interface__) for s in reader.shapes()]))


def to_seconds(value):
    if isinstance(value, str) and ":" in value:
        h, m, s = value.split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    return float(value)


def select_trips(trips_path, boundary):
    trips = pd.read_csv(trips_path, sep=";", usecols=TRIP_COLUMNS)
    counts = {"all trips in the sample": len(trips)}
    trips = trips[trips.main_mode.isin(MODES)].copy()
    counts["resident modes"] = len(trips)
    # Trips to or from the canton border points stand for travel outside the canton
    trips = trips[(trips.start_activity_type != "outside") & (trips.end_activity_type != "outside")].copy()
    counts["no border point at either end"] = len(trips)
    inside = [boundary.contains(Point(a, b)) and boundary.contains(Point(c, d))
              for a, b, c, d in zip(trips.start_x, trips.start_y, trips.end_x, trips.end_y)]
    trips = trips[np.array(inside)].copy()
    counts["both ends in the canton"] = len(trips)
    trips["distance_m"] = np.hypot(trips.end_x - trips.start_x, trips.end_y - trips.start_y)
    trips = trips[trips.distance_m >= MIN_DISTANCE_M].copy()
    counts["at least 1 km"] = len(trips)
    trips["departure_time"] = trips.dep_time.map(to_seconds)
    trips["simulated_time_min"] = trips.trav_time.map(to_seconds) / 60.0
    trips = trips.drop(columns=["dep_time", "trav_time", "start_activity_type", "end_activity_type"])
    trips = trips.reset_index(drop=True)
    trips.insert(0, "identifier", np.arange(len(trips)))
    return trips, counts


def write_routing_config(scenario, path):
    """Copy the scenario config, keeping only input files that exist in the scenario copy.

    Network, timetable and transit vehicles point to the baseline outputs (the calibrated
    network). Facility and vehicle files are not needed for routing and are set to null
    (no file). Any other file that is not in the scenario copy is set to null as well, so
    the routers never load travellers' plans.
    """
    scenario = os.path.abspath(scenario)
    output = os.path.join(scenario, "simulation_output")
    overrides = {
        ("network", "inputNetworkFile"): os.path.join(output, "output_network.xml.gz"),
        ("transit", "transitScheduleFile"): os.path.join(output, "output_transitSchedule.xml.gz"),
        ("transit", "vehiclesFile"): os.path.join(output, "output_transitVehicles.xml.gz"),
        ("facilities", "inputFacilitiesFile"): "null",
        ("vehicles", "vehiclesFile"): "null",
    }
    file_param = re.compile(r"(file|path)$", re.IGNORECASE)
    file_name = re.compile(r"\.[A-Za-z]{2,4}(\.gz)?$")  # switches such as ...AttributeFile=false are kept
    module, lines = None, []
    with open(os.path.join(scenario, "neuchatel_config.xml"), encoding="utf-8") as f:
        for line in f:
            m = re.search(r'<module name="([^"]+)"', line)
            if m:
                module = m.group(1)
            p = re.search(r'<param name="([^"]+)" value="([^"]*)"', line)
            if p:
                name, value = p.groups()
                new = value
                if (module, name) in overrides:
                    new = overrides[(module, name)]
                elif file_param.search(name) and all(file_name.search(v) for v in value.split(";")):
                    parts = [os.path.join(scenario, v) for v in value.split(";")]
                    new = ";".join(parts) if all(os.path.isfile(v) for v in parts) else "null"
                if new != value:
                    line = line.replace(f'value="{value}"', f'value="{new}"', 1)
            lines.append(line)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def walk_parameters(config_path):
    """Beeline factor and speed of walking, from the routing module of the config."""
    text = open(config_path, encoding="utf-8").read()
    for block in re.findall(r'<parameterset type="teleportedModeParameters"\s*>(.*?)</parameterset>', text, re.S):
        values = dict(re.findall(r'<param name="([^"]+)" value="([^"]*)"', block))
        if values.get("mode") == "walk":
            return float(values["beelineDistanceFactor"]), float(values["teleportedModeSpeed"])
    raise ValueError("No walk routing parameters in the config.")


def run_routers(java, jar, config, tasks, out, threads, memory):
    base = [java, f"-Xmx{memory}", "-cp", jar]
    pt_out, road_out = os.path.join(out, "pt_routes.csv"), os.path.join(out, "car_routes.csv")
    subprocess.run(base + [PT_ROUTER, "--config-path", config, "--input-path", tasks,
                           "--output-trips-path", pt_out, "--threads", str(threads),
                           "--eqasim-configurator", CONFIGURATOR], check=True)
    subprocess.run(base + [ROAD_ROUTER, "--config-path", config, "--input-path", tasks,
                           "--output-path", road_out, "--threads", str(threads),
                           "--eqasim-configurator", CONFIGURATOR], check=True)
    return pt_out, road_out


def classify(trips, pt, car, walk_factor, walk_speed):
    t = trips.set_index("identifier")
    t = t.join(pt.set_index("identifier"), how="left").join(car.set_index("identifier"), how="inner")
    t["pt_found"] = t.in_vehicle_time_total_min.notna()
    t["pt_wait_min"] = t.initial_waiting_time_min
    t["pt_time_min"] = (t.access_travel_time_min + t.egress_travel_time_min + t.transfer_travel_time_min
                        + t.in_vehicle_time_total_min + t.pt_wait_min + t.transfer_waiting_time_min)
    walk_km = t.access_euclidean_distance_km + t.egress_euclidean_distance_km
    t["car_time_min"] = t.in_vehicle_time_min + walk_km * 1000.0 * walk_factor / walk_speed / 60.0
    t["ratio"] = t.pt_time_min / t.car_time_min              # NaN without a connection
    t["no_connection"] = ~t.pt_found | (t.pt_wait_min > NO_SERVICE_WAIT_MIN)
    t["daytime"] = (t.departure_time >= DAY[0]) & (t.departure_time < DAY[1])
    t["no_connection_day"] = t.no_connection & t.daytime
    for r in RATIOS:
        t[f"ratio_above_{r}"] = t.pt_found & (t.ratio > r)
    return t.reset_index()


def cell_of(x, y):
    return (np.floor(x / CELL_M) * CELL_M).astype(int), (np.floor(y / CELL_M) * CELL_M).astype(int)


def aggregate_cells(t):
    """Trip ends per 1 km cell: each trip counts at its origin and at its destination."""
    ends = []
    for x, y in (("start_x", "start_y"), ("end_x", "end_y")):
        cx, cy = cell_of(t[x].values, t[y].values)
        ends.append(pd.DataFrame({
            "cell_x": cx, "cell_y": cy, "pt": (t.main_mode == "pt").values, "daytime": t.daytime.values,
            "no_connection": t.no_connection.values, "no_connection_day": t.no_connection_day.values,
            "ratio_above_2": t["ratio_above_2.0"].values, "ratio": t.ratio.values}))
    ends = pd.concat(ends, ignore_index=True)
    g = ends.groupby(["cell_x", "cell_y"])
    cells = pd.DataFrame({
        "sim_trip_ends": g.size(),
        "trip_ends": g.size() * SCALE,
        "daytime_ends": g.daytime.sum() * SCALE,
        "pt_ends": g.pt.sum() * SCALE,
        "no_connection_ends": g.no_connection.sum() * SCALE,
        "no_connection_day_ends": g.no_connection_day.sum() * SCALE,
        "ratio_above_2_ends": g.ratio_above_2.sum() * SCALE,
        "median_ratio": g.ratio.median(),
    })
    cells["no_connection_share"] = cells.no_connection_ends / cells.trip_ends
    cells["no_connection_day_share"] = cells.no_connection_day_ends / cells.daytime_ends
    cells["pt_share"] = cells.pt_ends / cells.trip_ends
    cells = cells[cells.sim_trip_ends >= MIN_CELL_ENDS].drop(columns="sim_trip_ends")
    return cells.reset_index()


def group_table(t, by):
    g = t.groupby(by, observed=True)
    out = pd.DataFrame({
        "trips": g.size() * SCALE,
        "no_connection_share": g.no_connection.mean(),
        "median_ratio": g.ratio.median(),
        "ratio_above_2_share_of_connected": g.apply(lambda s: s["ratio_above_2.0"][s.pt_found].mean()),
    })
    return out


def summarise(t, counts):
    rows = [{"measure": f"trips: {k}", "value": v * SCALE} for k, v in counts.items()]
    day = t[t.daytime]
    rows += [
        {"measure": "share with no connection (no route, or first departure > 60 min)", "value": t.no_connection.mean()},
        {"measure": "  of which: router found no route", "value": (~t.pt_found).mean()},
        {"measure": "share with no connection, departures 06-20 h", "value": day.no_connection.mean()},
        {"measure": "share with no connection, departures before 06 h or after 20 h",
         "value": t[~t.daytime].no_connection.mean()},
        {"measure": "median PT time / car time (trips with a connection)", "value": t.ratio.median()},
        {"measure": "median PT time / car time without the first wait",
         "value": ((t.pt_time_min - t.pt_wait_min) / t.car_time_min).median()},
    ]
    connected = t[t.pt_found]
    for r in RATIOS:
        rows.append({"measure": f"share of connected trips with PT time > {r} x car time",
                     "value": connected[f"ratio_above_{r}"].mean()})
    summary = pd.DataFrame(rows)

    bands = pd.cut(t.distance_m / 1000.0, [1, 3, 5, 10, 20, 100], right=False,
                   labels=["1-3 km", "3-5 km", "5-10 km", "10-20 km", "20+ km"])
    hours = (t.departure_time // 3600).clip(upper=24).astype(int).rename("departure_hour")
    return summary, group_table(t, "main_mode"), group_table(t, bands.rename("distance")), group_table(t, hours)


def validation(t):
    """Router times against the simulated travel times of the same trips."""
    rows = []
    for mode, column in (("car", "car_time_min"), ("pt", "pt_time_min")):
        s = t[(t.main_mode == mode) & t[column].notna()]
        rows.append({"simulated_mode": mode, "trips": len(s) * SCALE,
                     "median_simulated_min": s.simulated_time_min.median(),
                     "median_router_min": s[column].median(),
                     "median_simulated_over_router": (s.simulated_time_min / s[column]).median()})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True, help="scenario copy with Boundary/ and simulation_output/")
    ap.add_argument("--jar", help="eqasim switzerland jar (not needed with --skip-routing)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--java", default="java")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--memory", default="4g")
    ap.add_argument("--skip-routing", action="store_true", help="reuse router outputs already in --out")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    boundary = read_boundary(os.path.join(args.scenario, "Boundary", "neuchatel.shp"))
    trips, counts = select_trips(os.path.join(args.scenario, "simulation_output", "output_trips.csv.gz"), boundary)
    tasks = os.path.join(args.out, "tasks.csv")
    trips[["identifier", "start_x", "start_y", "end_x", "end_y", "departure_time"]].rename(columns={
        "start_x": "origin_x", "start_y": "origin_y", "end_x": "destination_x", "end_y": "destination_y"}
    ).to_csv(tasks, index=False)
    config = os.path.join(args.out, "routing_config.xml")
    write_routing_config(args.scenario, config)
    print(f"{len(trips)} trips to route")

    if args.skip_routing:
        pt_out, road_out = os.path.join(args.out, "pt_routes.csv"), os.path.join(args.out, "car_routes.csv")
    else:
        if not args.jar:
            ap.error("--jar is required unless --skip-routing is given")
        pt_out, road_out = run_routers(args.java, os.path.abspath(args.jar), config, tasks, args.out,
                                       args.threads, args.memory)

    walk_factor, walk_speed = walk_parameters(config)
    t = classify(trips, pd.read_csv(pt_out), pd.read_csv(road_out), walk_factor, walk_speed)
    if len(t) != len(trips):
        raise AssertionError("Trips were lost when joining the router results.")
    t.to_csv(os.path.join(args.out, "trips_classified.csv.gz"), index=False)
    aggregate_cells(t).to_csv(os.path.join(args.out, "cells.csv"), index=False)
    summary, by_mode, by_distance, by_hour = summarise(t, counts)
    check = validation(t)
    summary.to_csv(os.path.join(args.out, "summary.csv"), index=False)
    by_mode.to_csv(os.path.join(args.out, "by_mode.csv"))
    by_distance.to_csv(os.path.join(args.out, "by_distance.csv"))
    by_hour.to_csv(os.path.join(args.out, "by_hour.csv"))
    check.to_csv(os.path.join(args.out, "validation.csv"), index=False)
    pd.set_option("display.width", 160)
    for frame in (summary, check, by_mode, by_distance, by_hour):
        print(frame.round(3).to_string())


if __name__ == "__main__":
    main()
