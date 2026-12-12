#!/usr/bin/env python3
"""Per-line performance of the public transport supply in the Neuchatel baseline.

ABMT 2026, Task 3, step 1: find underused lines.

Supply comes from the transit schedule (departures, route length, scheduled
running time) and the transit vehicles (capacity). Demand comes from the
simulated pt legs (line, route, vehicle, access and egress stop, distance).
Every departure has its own vehicle id, so a leg's vehicle identifies the
departure it rode on.

The model simulates a 10% sample of the population. Demand figures are scaled
to full size (x10); capacities are left as they are. Per-departure numbers are
therefore coarse (one simulated passenger = ten people), and daily line totals
are the more reliable unit.

Inputs (all from the baseline run's output folder, plus the boundary):
    output_transitSchedule.xml.gz, output_transitVehicles.xml.gz,
    output_network.xml.gz, output_legs.csv.gz, Boundary/neuchatel.shp
The person column of the legs file is never read.

Outputs (CSV) in --out:
    line_summary.csv      one row per line, whole day
    line_by_period.csv    one row per line and time-of-day period
    segment_loads.csv     daily passengers on each stop-to-stop section
    route_geometry.csv    link coordinates of each route, for maps

Usage:
    python line_evaluation.py --scenario <scenario_inputs> --out <folder>
"""
import argparse
import collections
import gzip
import os
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import shapefile  # pyshp
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep

SAMPLE_SHARE = 0.1  # the scenario simulates 10% of the population
SCALE = 1.0 / SAMPLE_SHARE

# Time-of-day periods (hours since midnight); departures after 24:00 fall into the last one.
PERIODS = [(0, 6, "00-06"), (6, 9, "06-09"), (9, 16, "09-16"), (16, 19, "16-19"), (19, 99, "19-end")]


def period_of(seconds):
    hour = seconds / 3600.0
    for start, end, label in PERIODS:
        if start <= hour < end:
            return label
    return PERIODS[-1][2]


def to_seconds(text):
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def read_network(path):
    nodes, links = {}, {}
    for _, el in ET.iterparse(gzip.open(path)):
        tag = local(el.tag)
        if tag == "node":
            nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
            el.clear()
        elif tag == "link":
            links[el.get("id")] = (el.get("from"), el.get("to"), float(el.get("length")))
            el.clear()
    return nodes, links


def read_schedule(path):
    root = ET.parse(gzip.open(path)).getroot()
    stops = {}
    for sf in root.iter("stopFacility"):
        stops[sf.get("id")] = dict(
            x=float(sf.get("x")), y=float(sf.get("y")), link=sf.get("linkRefId"),
            name=sf.get("name") or sf.get("id"), area=sf.get("stopAreaId") or sf.get("id"))
    routes = []
    for line in root.iter("transitLine"):
        for rt in line.iter("transitRoute"):
            profile = [(s.get("refId"),
                        to_seconds(s.get("arrivalOffset") or s.get("departureOffset")),
                        to_seconds(s.get("departureOffset") or s.get("arrivalOffset")))
                       for s in rt.find("routeProfile").iter("stop")]
            route_links = [l.get("refId") for l in rt.find("route").iter("link")]
            deps = [(d.get("id"), to_seconds(d.get("departureTime")), d.get("vehicleRefId"))
                    for d in rt.find("departures").iter("departure")]
            routes.append(dict(line_id=line.get("id"), line_name=line.get("name") or line.get("id"),
                               route_id=rt.get("id"), mode=rt.findtext("transportMode"),
                               profile=profile, links=route_links, departures=deps))
    return stops, routes


def read_vehicle_capacity(path):
    root = ET.parse(gzip.open(path)).getroot()
    type_cap, veh_type = {}, {}
    for el in root.iter():
        tag = local(el.tag)
        if tag == "vehicleType":
            cap = next((c for c in el if local(c.tag) == "capacity"), None)
            seats = float(cap.get("seats", 0)) if cap is not None else 0.0
            standing = float(cap.get("standingRoomInPersons", 0)) if cap is not None else 0.0
            type_cap[el.get("id")] = seats + standing
        elif tag == "vehicle":
            veh_type[el.get("id")] = el.get("type")
    return {v: type_cap.get(t, np.nan) for v, t in veh_type.items()}


def read_boundary(path):
    reader = shapefile.Reader(path)
    return prep(unary_union([shape(s.__geo_interface__) for s in reader.shapes()]))


def stop_positions(route, links, stops):
    """Distance along the route (m) at each stop of the route profile."""
    cum, total = {}, 0.0
    starts = []  # distance at the start of each route link
    for lid in route["links"]:
        starts.append(total)
        total += links[lid][2] if lid in links else 0.0
    positions, search_from = [], 0
    for stop_id, _, _ in route["profile"]:
        link = stops[stop_id]["link"]
        idx = next((i for i in range(search_from, len(route["links"])) if route["links"][i] == link), None)
        if idx is None:  # stop link not on the route path: fall back to the previous position
            positions.append(positions[-1] if positions else 0.0)
            continue
        # a vehicle serves a stop at the end of the stop's link
        positions.append(starts[idx] + (links[link][2] if link in links else 0.0))
        search_from = idx
    return positions, total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scenario", required=True, help="folder with Boundary/ and simulation_output/")
    ap.add_argument("--out", required=True, help="output folder for the CSV tables")
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    sim = os.path.join(args.scenario, "simulation_output")

    nodes, links = read_network(os.path.join(sim, "output_network.xml.gz"))
    stops, routes = read_schedule(os.path.join(sim, "output_transitSchedule.xml.gz"))
    capacity = read_vehicle_capacity(os.path.join(sim, "output_transitVehicles.xml.gz"))
    boundary = read_boundary(os.path.join(args.scenario, "Boundary", "neuchatel.shp"))

    # ---- supply: one row per departure ---------------------------------------------------
    dep_rows, route_info, geometry_rows = [], {}, []
    vehicle_to_route = {}
    for r in routes:
        positions, length = stop_positions(r, links, stops)
        inside_len = 0.0
        for lid in r["links"]:
            if lid not in links:
                continue
            f, t, ln = links[lid]
            mx = (nodes[f][0] + nodes[t][0]) / 2
            my = (nodes[f][1] + nodes[t][1]) / 2
            if boundary.contains(Point(mx, my)):
                inside_len += ln
        run_time = r["profile"][-1][1] - r["profile"][0][2] if len(r["profile"]) > 1 else 0.0
        route_info[r["route_id"]] = dict(line_id=r["line_id"], positions=positions,
                                         stop_ids=[s[0] for s in r["profile"]], length=length)
        for d_id, t0, veh in r["departures"]:
            vehicle_to_route[veh] = (r["route_id"], d_id, t0)
            dep_rows.append(dict(
                line_id=r["line_id"], line_name=r["line_name"], mode=r["mode"], route_id=r["route_id"],
                departure_id=d_id, vehicle_id=veh, dep_time_s=t0, period=period_of(t0),
                length_km=length / 1000.0, inside_km=inside_len / 1000.0, run_time_h=run_time / 3600.0,
                capacity=capacity.get(veh, np.nan),
                first_stop=stops[r["profile"][0][0]]["name"], last_stop=stops[r["profile"][-1][0]]["name"]))
        pts = []
        for lid in r["links"]:
            if lid in links:
                f, t, _ = links[lid]
                if not pts:
                    pts.append(nodes[f])
                pts.append(nodes[t])
        for i, (x, y) in enumerate(pts):
            geometry_rows.append(dict(line_id=r["line_id"], route_id=r["route_id"], seq=i, x=x, y=y))
    deps = pd.DataFrame(dep_rows)
    deps["vkm"] = deps["length_km"]
    deps["vehicle_h"] = deps["run_time_h"]
    deps["seat_km"] = deps["capacity"] * deps["length_km"]

    # ---- demand: pt legs ------------------------------------------------------------------
    cols = ["dep_time", "distance", "mode", "access_stop_id", "egress_stop_id",
            "transit_line", "transit_route", "vehicle_id"]
    legs = pd.read_csv(os.path.join(sim, "output_legs.csv.gz"), sep=";", usecols=cols,
                       dtype=str, keep_default_na=False)
    legs = legs[legs["mode"] == "pt"].copy()
    n_pt_legs = len(legs)
    legs["distance_km"] = pd.to_numeric(legs["distance"], errors="coerce") / 1000.0
    legs["dep_time_s"] = legs["dep_time"].map(to_seconds)
    legs["period"] = legs["dep_time_s"].map(period_of)
    known = legs["vehicle_id"].isin(vehicle_to_route.keys())
    legs = legs[known].copy()
    legs["route_id"] = legs["vehicle_id"].map(lambda v: vehicle_to_route[v][0])
    legs["departure_id"] = legs["vehicle_id"].map(lambda v: vehicle_to_route[v][1])
    route_mismatch = int((legs["route_id"] != legs["transit_route"]).sum())

    # segment loads and on-board profile per departure
    seg_load = collections.defaultdict(float)  # (route_id, i) -> sampled passengers on section i -> i+1
    dep_peak = collections.defaultdict(lambda: collections.Counter())
    unmatched_stops = 0
    for row in legs[["route_id", "departure_id", "access_stop_id", "egress_stop_id"]].itertuples(index=False):
        info = route_info[row.route_id]
        ids = info["stop_ids"]
        try:
            a = ids.index(row.access_stop_id)
            e = ids.index(row.egress_stop_id, a + 1)
        except ValueError:
            unmatched_stops += 1
            continue
        for i in range(a, e):
            seg_load[(row.route_id, i)] += 1
            dep_peak[row.departure_id][i] += 1

    deps["boardings"] = deps["departure_id"].map(legs.groupby("departure_id").size()).fillna(0) * SCALE
    deps["pkm"] = deps["departure_id"].map(legs.groupby("departure_id")["distance_km"].sum()).fillna(0) * SCALE
    deps["peak_load"] = deps["departure_id"].map(
        {d: max(c.values()) for d, c in dep_peak.items()}).fillna(0) * SCALE
    deps["empty_in_sample"] = deps["boardings"] == 0

    # ---- daily section loads (physical stop pairs, both directions combined) --------------
    # Every section of every route is listed, so sections nobody rode count as zero.
    seg_rows = []
    for r in routes:
        n_deps = len(r["departures"])
        for i in range(len(r["profile"]) - 1):
            s0, s1 = stops[r["profile"][i][0]], stops[r["profile"][i + 1][0]]
            seg_rows.append(dict(line_id=r["line_id"], from_area=s0["area"], to_area=s1["area"],
                                 from_name=s0["name"], to_name=s1["name"], x0=s0["x"], y0=s0["y"],
                                 x1=s1["x"], y1=s1["y"], departures=n_deps,
                                 passengers=seg_load.get((r["route_id"], i), 0.0) * SCALE))
    segs = pd.DataFrame(seg_rows)
    pair = segs[["from_area", "to_area"]].apply(lambda r: tuple(sorted(r)), axis=1)
    segs["section"] = pair.map(lambda p: f"{p[0]}|{p[1]}")
    segs = segs[segs["from_area"] != segs["to_area"]]
    sections = (segs.groupby(["line_id", "section"])
                .agg(passengers=("passengers", "sum"), departures=("departures", "sum"),
                     from_name=("from_name", "first"), to_name=("to_name", "first"),
                     x0=("x0", "first"), y0=("y0", "first"), x1=("x1", "first"), y1=("y1", "first"))
                .reset_index())
    # Core sections: served by at least half as many departures as the line's most-served
    # section. Rare variants (depot runs, school extras) would otherwise set the minimum.
    most_served = sections.groupby("line_id")["departures"].transform("max")
    sections["core"] = sections["departures"] >= 0.5 * most_served

    # ---- per line, whole day --------------------------------------------------------------
    g = deps.groupby("line_id")
    main_route = deps.groupby(["line_id", "route_id"]).size().reset_index(name="n").sort_values("n")
    main_route = main_route.drop_duplicates("line_id", keep="last").set_index("line_id")["route_id"]
    ends = deps.drop_duplicates("route_id").set_index("route_id")[["first_stop", "last_stop"]]
    summary = pd.DataFrame({
        "line_name": g["line_name"].first(),
        "mode": g["mode"].agg(lambda s: s.mode().iat[0]),
        "n_routes": g["route_id"].nunique(),
        "departures": g.size(),
        "vehicle_km": g["vkm"].sum(),
        "vehicle_h": g["vehicle_h"].sum(),
        "route_km_inside_share": g["inside_km"].sum() / g["length_km"].sum(),
        "capacity_median": g["capacity"].median(),
        "boardings": g["boardings"].sum(),
        "passenger_km": g["pkm"].sum(),
        "empty_departure_share_sample": g["empty_in_sample"].mean(),
        "peak_load_p90": g["peak_load"].quantile(0.9),
        "first_departure": g["dep_time_s"].min() / 3600.0,
        "last_departure": g["dep_time_s"].max() / 3600.0,
    })
    summary["main_route_ends"] = [
        f"{ends.loc[main_route[l], 'first_stop']} - {ends.loc[main_route[l], 'last_stop']}" for l in summary.index]
    summary["boardings_per_departure"] = summary["boardings"] / summary["departures"]
    summary["boardings_per_vehicle_h"] = summary["boardings"] / summary["vehicle_h"].replace(0, np.nan)
    summary["avg_occupancy"] = summary["passenger_km"] / summary["vehicle_km"]
    summary["load_factor"] = summary["passenger_km"] / g["seat_km"].sum()
    sec = sections[sections["core"]].groupby("line_id")["passengers"]
    summary["weakest_core_section_pax_day"] = sec.min()
    summary["busiest_section_pax_day"] = sections.groupby("line_id")["passengers"].max()
    summary = summary.reset_index().sort_values(["mode", "avg_occupancy"])

    # ---- per line and period ---------------------------------------------------------------
    by_period = (deps.groupby(["line_id", "period"])
                 .agg(line_name=("line_name", "first"), mode=("mode", "first"), departures=("departure_id", "size"),
                      vehicle_km=("vkm", "sum"), vehicle_h=("vehicle_h", "sum"),
                      boardings=("boardings", "sum"), passenger_km=("pkm", "sum"))
                 .reset_index())
    by_period["avg_occupancy"] = by_period["passenger_km"] / by_period["vehicle_km"]
    by_period["boardings_per_departure"] = by_period["boardings"] / by_period["departures"]

    summary.to_csv(os.path.join(out_dir, "line_summary.csv"), index=False)
    by_period.to_csv(os.path.join(out_dir, "line_by_period.csv"), index=False)
    sections.to_csv(os.path.join(out_dir, "segment_loads.csv"), index=False)
    pd.DataFrame(geometry_rows).to_csv(os.path.join(out_dir, "route_geometry.csv"), index=False)

    print(f"lines {len(summary)}, routes {len(routes)}, departures {len(deps)}")
    print(f"pt legs {n_pt_legs}, matched to a scheduled vehicle {len(legs)}, "
          f"route mismatches {route_mismatch}, legs with unmatched stops {unmatched_stops}")
    print(f"tables written to {out_dir}")


if __name__ == "__main__":
    main()
