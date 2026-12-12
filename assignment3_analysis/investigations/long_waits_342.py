"""Long waits for bus line 342 in the Le Locle shuttle runs (decisions 9 and 14 of
docs/consolidation_nelli_hatim.md). Findings and recommendations: docs/long_waits_342.md.

Questions (iteration 60 of the cloned runs, local agreed files only):
1. How many sampled persons and sampled trips lie behind the trips that, in a shuttle run, still use line 342?
2. Each trip chain in aggregate form: departure, lines and vehicle modes, where the wait happens, the wait at
   each step, distance to the destination, activity before and after, time lost at the activity after.
3. Could these trips use the shuttle (Nelli's access rule and service window) or walk?
4. Do the same trips exist in lelocle_b0regel (reference with the 60-min rule) and in Hatim's reference (no
   rule), and what did they do there?
5. Trips whose first wait is above the 60-min rule: how did they get past it?
6. Shuttle legs that start before the service begins, and the longest shuttle waits per iteration.
Context, in every run: PT trips with a wait of 60 min or more (first versus transfer, exempt or not, after a late
leg); lateness of PT legs against the timetable; bus routes that drive over the network's artificial links.
The router itself is run by RaptorCheck.java in this folder, fed by --router-requests.

Definitions:
- Former line-342 trips: trips that in lelocle_b0regel board line 342 (LINE) with a boarding time (leg
  departure + wait) in [09:00, 15:00), as in le_locle/le_locle_gewinner_verlierer.py. In the shuttle runs the
  timetable lacks the 72 runs whose first stop departure lies in [09:00, 15:00).
- 342 group of a shuttle run: former line-342 trips that in that run are PT trips with a line-342 leg (Nelli's
  group "OeV mit einem 342-Kurs nach 15 Uhr").
- Waits: the wait_time of each pt leg in output_legs (arrival at the stop until boarding). The first wait is
  the wait of the first pt leg; transfer waits are those of later pt legs. A long wait is >= LONG_WAIT_S.
- Kinds in the 342 group: "long first wait" (first wait >= 60 min); "long transfer wait" (a transfer wait
  >= 60 min); "delayed start" (no long wait, but the trip leaves >= LATE_START_S later than the same trip in
  lelocle_b0regel, because an earlier trip of the day arrived late); "no long wait" (the rest).
- Sampled person: the cloned runs copy each person of the 10% sample (AgentCloner.java in the course-code fork):
  copy k of numeric id i is k * 10^d + i, with d the number of digits of the largest original id. The script
  finds d from the largest id in lelocle_b0regel and maps every id to id mod 10^d. A sampled trip is a sampled
  person plus trip number. Each household copy is shifted in time by up to +-10 min.
- Shuttle access (LeLocleShuttle.Scope): an activity is "near" if it lies within accessRadius_m (straight line,
  read from output_config.xml) of one of the 33 shuttle stops; outside and border activities never are.
  Shuttle only: both ends near. Shuttle + PT: exactly one end near, and the PT part must use one of the four
  Le Locle rail stop ids. Service window (LeLocleShuttle.BEGIN, BOOK_END, END): the shuttle leg must start in
  [09:00, 15:00) and its latest arrival (start + maximum wait + alpha x direct ride + beta) must be <= 15:15;
  the script checks the start only and reports the direct ride limit as approximate (see below).
- Walking: model walk time = straight-line distance x beeline factor / walk speed (routing module of the run).
- Router check (question 5), a quick estimate: the PT router (SwissRailRaptor, MATSim 2026.0-2025w33)
  replaces a PT route by a direct walk when directWalkFactor x walk cost < route cost, and then returns no PT
  route (intermodalLegOnlyHandling=forbid). Costs use the eqasim:raptor parameters of the run: every wait (also
  the first) x waitTime_u_h, in-vehicle time per vehicle mode, walking x walkTime_u_h, plus the mode-to-mode
  transfer penalties of swissRailRaptor. If the executed route costs more than the direct walk times the factor,
  the router cannot have produced it at the executed departure time. RaptorCheck.java runs the router itself.
- Lateness of a PT leg: the boarded run is the timetable departure whose vehicle is the leg's vehicle_id;
  arrival lateness = alighting time minus that run's timetable arrival at the egress stop (board lateness
  likewise at the access stop). The references ran with the full timetable, the shuttle runs without the 72
  runs. Buses drive on the road network in these runs (SBBTransit deterministicServiceModes has no bus); the
  router plans with the timetable.
- Long waits after a late leg: transfer waits >= 60 min whose previous leg arrived >= 5 min late. Long first
  waits after an activity under 1 min (not the first activity): the trip before arrived after the planned end of
  the activity, so the trip left later than planned (the planned end is only in the plans, which are not read).
- Exempt trips: an outside or border activity at either end; their mode is fixed and the first-wait rule
  does not apply to them.
- Why long waits remain although the rule is on (first_wait_leak): each long first wait, and the first long
  transfer wait of a trip, is put into a class from the timetable of its planned line and route and from the
  boardings of all other passengers (missed a run of the planned route, refused or not; boarded run late; or no
  run of the planned route within 60 min). See the function's docstring.
- Refused boardings (left_behind): PT legs whose passenger let a run of the planned route leave the stop
  while other passengers boarded it there; the load of that vehicle is compared with the capacity of its
  vehicle type in the transit vehicles file.
- Time lost at the activity after: duration of the activity after the trip in lelocle_b0regel minus the same in
  the shuttle run (output_activities; open-ended last activities are skipped).
- Indicative mode-choice terms (question 3): PT waiting term = pt.betaWaitingTime_u_min x (wait / timeScale_min)
  for transfer waits (the first wait is not valued, PtPredictor); walk = walk.alpha_u + walk.betaTravelTime_u_min
  x (walk time / timeScale_min) ^ walk.travelTimeExponent, without the person-specific terms. Both from the
  calibrated parameter file of the run (modeParametersPath).

Privacy: person ids are read to match clones and to match trips between runs (approved by Hatim on
11 December 2026). No person id, trip id or coordinate is written; the output holds counts, times, stop names
and distances only. Exception: --router-requests prints trip coordinates for RaptorCheck.java; pipe them, never
save them.

Inputs: the run folders gathered in scenario_inputs/runs (output_trips, output_legs, output_activities,
output_config.xml, DRT statistics), the Le Locle package in results/le_locle_piora/inputs (timetable without the
72 runs, shuttle stops, rail stop ids), and in scenario_inputs the full timetable, the network and the
calibrated parameter file.

Usage, from assignment3_analysis/ (about 2 minutes, under 2 GB of memory):

  python investigations/long_waits_342.py --out /path/outside/the/repo/long_waits_342.json

Router check, from the project root (see RaptorCheck.java):

  python abmt-2026/assignment3_analysis/investigations/long_waits_342.py --router-requests | java ... RaptorCheck.java ...

Router check of the long first waits whose planned route has no run within 60 min (RUN = lelocle_b0regel or
reference; RaptorCheck with that run's output_config.xml and the full timetable only):

  python .../long_waits_342.py --leak-requests RUN | java ... RaptorCheck.java ... \
    | python .../long_waits_342.py --summarize-leak-router

Output: one JSON document (stdout if --out is not given).
"""

import argparse
import bisect
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent
PROJECT = ANALYSIS.parent.parent
DEFAULT_RUNS = PROJECT / "scenario_inputs" / "runs"
DEFAULT_PACKAGE = ANALYSIS / "results" / "le_locle_piora" / "inputs"
DEFAULT_PARAMETERS = PROJECT / "scenario_inputs" / "calibrated_dmc_parameters.yml"
DEFAULT_FULL_SCHEDULE = PROJECT / "scenario_inputs" / "neuchatel_transit_schedule.xml.gz"
DEFAULT_NETWORK = PROJECT / "scenario_inputs" / "neuchatel_network.xml.gz"
DEFAULT_TRANSIT_VEHICLES = PROJECT / "scenario_inputs" / "neuchatel_transit_vehicles.xml.gz"

LINE = "92-342-j26-1"
WINDOW = (9 * 3600, 15 * 3600)
SERVICE_BEGIN, BOOKING_END, SERVICE_END = 32400.0, 54000.0, 54900.0  # LeLocleShuttle.BEGIN, BOOK_END, END
STATION_BUFFER_S = 300.0  # LeLocleShuttle.BUFFER_S
LONG_WAIT_S = 3600.0
LATE_START_S = 600.0
SHUTTLE, FEEDER = "le_locle_shuttle", "le_locle_shuttle_pt"
WALK_MODES = {"walk", "non_network_walk", "transit_walk"}
FIXED_MODE_ACTIVITIES = {"outside", "border"}
DRT_SPEED_MS = 30 / 3.6  # only for the approximate direct-ride limit in the window check

LEG_COLUMNS = ["person", "trip_id", "dep_time", "trav_time", "wait_time", "distance", "mode", "start_link",
               "end_link", "access_stop_id", "egress_stop_id", "transit_line", "transit_route", "vehicle_id"]
TRIP_COLUMNS = ["person", "trip_number", "trip_id", "dep_time", "trav_time", "wait_time", "euclidean_distance",
                "main_mode", "modes", "start_activity_type", "end_activity_type", "start_x", "start_y", "end_x",
                "end_y"]
ACTIVITY_COLUMNS = ["person", "activity_number", "activity_type", "start_time", "end_time"]


# ---------------------------------------------------------------- small helpers

def seconds(text):
    if not isinstance(text, str) or not text:
        return math.nan
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def clock(value):
    if value is None or not math.isfinite(value):
        return None
    value = int(round(value))
    return "%02d:%02d" % (value // 3600, (value % 3600) // 60)


def minutes(value, digits=1):
    return None if value is None or not math.isfinite(value) else round(value / 60.0, digits)


def stats_min(values):
    values = [v for v in values if v is not None and math.isfinite(v)]
    if not values:
        return None
    s = pd.Series(values) / 60.0
    return {"n": len(values), "mean": round(s.mean(), 1), "median": round(s.median(), 1),
            "min": round(s.min(), 1), "max": round(s.max(), 1)}


def time_range(values):
    values = [v for v in values if v is not None and math.isfinite(v)]
    return None if not values else [clock(min(values)), clock(max(values))]


def short_line(line_id):
    return line_id[:-len("-j26-1")] if line_id.endswith("-j26-1") else line_id


def route_variant(route_id):
    parts = route_id.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else route_id


def read_csv(path, columns, keep=None, chunksize=400_000):
    """Reads a ';' table in chunks and keeps only the rows for which keep(chunk) is true."""
    parts = []
    for chunk in pd.read_csv(path, sep=";", usecols=columns, dtype=str, keep_default_na=False,
                             chunksize=chunksize):
        if keep is not None:
            chunk = chunk[keep(chunk)]
        if len(chunk):
            parts.append(chunk)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=columns)


def numeric_ids(series):
    return pd.to_numeric(series.where(series.str.fullmatch(r"\d{1,14}")), errors="coerce")


# ---------------------------------------------------------------- settings of the run

class Settings:
    """The settings of a run that the analysis depends on, read from its output_config.xml."""

    def __init__(self, config_path, parameters_path):
        root = ET.parse(config_path).getroot()
        modules = {m.get("name"): m for m in root.findall("module")}

        def params(module):
            return {p.get("name"): p.get("value") for p in module.findall("param")}

        router = params(modules["transitRouter"])
        self.search_radius = float(router["searchRadius"])
        self.extension_radius = float(router["extensionRadius"])
        self.direct_walk_factor = float(router["directWalkFactor"])
        self.raptor = {k: float(v) for k, v in params(modules["eqasim:raptor"]).items()}
        self.transfer_penalties = {}
        for ps in modules["swissRailRaptor"].findall("parameterset"):
            if ps.get("type") == "modeToModeTransferPenalty":
                p = params(ps)
                self.transfer_penalties[(p["fromMode"], p["toMode"])] = float(p["transferPenalty"])
        self.walk_speed, self.walk_beeline = 1.3, 1.3
        for ps in modules["routing"].findall("parameterset"):
            p = params(ps)
            if ps.get("type") == "teleportedModeParameters" and p.get("mode") == "walk":
                self.walk_speed = float(p["teleportedModeSpeed"])
                self.walk_beeline = float(p["beelineDistanceFactor"])
        dmc = params(modules["DiscreteModeChoice"])
        self.dmc = {k: dmc.get(k) for k in ("modelType", "tourEstimator", "cachedModes", "tripConstraints",
                                             "tourFilters", "accumulateEstimationDelays")}
        self.access_radius = None
        self.max_first_wait = None
        self.drt = {}
        if "leLocleShuttle" in modules:
            self.access_radius = float(params(modules["leLocleShuttle"])["accessRadius_m"])
        if "leLocleFirstWait" in modules:
            self.max_first_wait = 60.0 * float(params(modules["leLocleFirstWait"])["maxFirstWait_min"])
        if "multiModeDrt" in modules:
            for ps in modules["multiModeDrt"].iter("parameterset"):
                p = params(ps)
                if ps.get("type") == "drt":
                    self.drt["stopDuration"] = float(p["stopDuration"])
                if ps.get("type") == "drtOptimizationConstraintsSet":
                    for key in ("maxWaitTime", "maxTravelTimeAlpha", "maxTravelTimeBeta"):
                        self.drt[key] = float(p[key])
        self.choice = {}
        with open(parameters_path, encoding="utf-8") as f:
            for line in f:
                if ":" in line and not line.startswith(" "):
                    key, value = line.split(":", 1)
                    try:
                        self.choice[key.strip()] = float(value)
                    except ValueError:
                        pass

    def walk_time(self, distance_m):
        return distance_m * self.walk_beeline / self.walk_speed

    def pt_wait_term(self, wait_s):
        return self.choice["pt.betaWaitingTime_u_min"] * (wait_s / 60.0 / self.choice["timeScale_min"])

    def walk_term(self, walk_s):
        return self.choice["walk.alpha_u"] + self.choice["walk.betaTravelTime_u_min"] * \
            (walk_s / 60.0 / self.choice["timeScale_min"]) ** self.choice["walk.travelTimeExponent"]

    def travel_cost_per_h(self, vehicle_mode):
        key = {"rail": "travelTimeRail_u_h", "bus": "travelTimeBus_u_h", "tram": "travelTimeTram_u_h",
               "subway": "travelTimeSubway_u_h"}.get(vehicle_mode, "travelTimeOther_u_h")
        return -self.raptor[key]


# ---------------------------------------------------------------- timetable and stops

def read_schedule(path):
    """Stops (id -> name, x, y) and routes ((line, route) -> vehicle mode, stops with offsets, departures)."""
    root = ET.parse(gzip.open(path)).getroot()
    stops = {}
    for s in root.iter("stopFacility"):
        stops[s.get("id")] = {"name": s.get("name"), "x": float(s.get("x")), "y": float(s.get("y")),
                              "link": s.get("linkRefId")}
    routes = {}
    for line in root.iter("transitLine"):
        for route in line.findall("transitRoute"):
            profile = []
            for stop in route.find("routeProfile").findall("stop"):
                arrival = stop.get("arrivalOffset") or stop.get("departureOffset")
                departure = stop.get("departureOffset") or stop.get("arrivalOffset")
                profile.append((stop.get("refId"), seconds(arrival), seconds(departure)))
            departures = sorted(seconds(d.get("departureTime")) for d in route.iter("departure"))
            vehicles = {d.get("vehicleRefId"): seconds(d.get("departureTime")) for d in route.iter("departure")}
            routes[(line.get("id"), route.get("id"))] = {"mode": route.findtext("transportMode"),
                                                         "stops": profile, "departures": departures,
                                                         "vehicles": vehicles}
    return stops, routes


def read_shuttle_stops(path):
    root = ET.parse(path).getroot()
    return [{"name": s.get("name"), "x": float(s.get("x")), "y": float(s.get("y")), "link": s.get("linkRefId")}
            for s in root.iter("stopFacility")]


def nearest(stops, x, y):
    best = min(stops, key=lambda s: (s["x"] - x) ** 2 + (s["y"] - y) ** 2)
    return best, math.hypot(best["x"] - x, best["y"] - y)


def add_lateness(pt, routes):
    """Adds to each PT leg its lateness against the timetable of the run it boarded.

    The boarded run is the timetable departure whose vehicle is the leg's vehicle_id. Columns added: board_late
    (boarding minus the timetable departure at the access stop) and arrive_late (alighting minus the timetable
    arrival at the egress stop), in seconds; NaN where the vehicle, route or stop is not in the timetable."""
    board_late, arrive_late = [], []
    for line, route, access, egress, dep, wait, tt, vehicle in zip(
            pt["transit_line"], pt["transit_route"], pt["access_stop_id"], pt["egress_stop_id"], pt["dep_time"],
            pt["wait_time"], pt["trav_time"], pt["vehicle_id"]):
        r = routes.get((line, route))
        late_b = late_a = math.nan
        if r is not None and vehicle in r["vehicles"]:
            # A route can serve a stop twice (loops): take the access call whose timetable departure is the
            # latest one not after boarding (vehicles do not leave early), then the next call at the egress stop.
            start = r["vehicles"][vehicle]
            board = dep + wait
            calls = [i for i, s in enumerate(r["stops"]) if s[0] == access]
            before = [i for i in calls if start + r["stops"][i][2] <= board + 60]
            i = before[-1] if before else (calls[0] if calls else None)
            j = next((k for k in range(i + 1, len(r["stops"])) if r["stops"][k][0] == egress), None) \
                if i is not None else None
            if j is not None:
                late_b = board - (start + r["stops"][i][2])
                late_a = dep + tt - (start + r["stops"][j][1])
        board_late.append(late_b)
        arrive_late.append(late_a)
    pt = pt.copy()
    pt["board_late"] = board_late
    pt["arrive_late"] = arrive_late
    return pt


def artificial_links(network_path, schedule_path):
    """Network links of mode 'artificial' (gaps in the map-matching of transit routes) and the transit routes
    that drive over them. Buses drive on the network in these runs, so an artificial link costs its free-flow
    time (length / freespeed) whatever the timetable says."""
    links = {}
    with gzip.open(network_path) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "link":
                modes = el.get("modes") or ""
                if "artificial" in modes:
                    links[el.get("id")] = (float(el.get("length")), float(el.get("freespeed")), modes)
                el.clear()
    root = ET.parse(gzip.open(schedule_path)).getroot()
    routes = []
    for line in root.iter("transitLine"):
        for route in line.findall("transitRoute"):
            ids = [l.get("refId") for l in route.find("route").findall("link")][1:]
            used = [l for l in ids if l in links]
            if used:
                routes.append({"line": short_line(line.get("id")), "variant": route_variant(route.get("id")),
                               "mode": route.findtext("transportMode"), "artificial_links": len(used),
                               "free_flow_min": round(sum(links[l][0] / links[l][1] for l in used) / 60, 1),
                               "runs": len(route.findall(".//departure"))})
    bus = [r for r in routes if r["mode"] == "bus"]
    slow = [l for l in links.values() if l[1] <= 1.0 + 1e-9]
    return {"artificial_links": len(links), "of_which_at_3_6_km_h": len(slow),
            "length_km_at_3_6_km_h": round(sum(l[0] for l in slow) / 1000, 1),
            "transit_routes_using_them": len(routes), "bus_routes_using_them": len(bus),
            "bus_routes_with_5_min_or_more_free_flow_on_them": sum(1 for r in bus if r["free_flow_min"] >= 5),
            "runs_of_those_bus_routes": sum(r["runs"] for r in bus if r["free_flow_min"] >= 5),
            "bus_routes_with_most_runs_affected": sorted([r for r in bus if r["free_flow_min"] >= 5],
                                                         key=lambda r: -r["runs"])[:8]}


def stop_lateness(pt, routes, line, variant):
    """Median boarding lateness by stop along one route variant (stops with at least 5 boardings)."""
    route = next(((k, r) for k, r in routes.items() if k[0] == line and route_variant(k[1]) == variant), None)
    if route is None:
        return None
    (_, route_id), r = route
    legs = pt[(pt["transit_line"] == line) & (pt["transit_route"].map(route_variant) == variant)]
    by_stop = legs.groupby("access_stop_id")["board_late"].agg(["size", "median"])
    rows = []
    for i, (stop, arrival, departure) in enumerate(r["stops"]):
        if stop in by_stop.index and by_stop.loc[stop, "size"] >= 5:
            rows.append({"stop": i + 1, "timetable_min": round(departure / 60), "boardings": int(by_stop.loc[stop, "size"]),
                         "board_late_median_min": round(by_stop.loc[stop, "median"] / 60, 1)})
    return rows


def lateness_summary(pt, routes):
    """Lateness of PT legs against the timetable, by vehicle mode and for the lines of the 342 group."""
    mode = [routes.get((l, r), {}).get("mode", "unknown") for l, r in zip(pt["transit_line"], pt["transit_route"])]
    late = pt.assign(vehicle_mode=mode).dropna(subset=["arrive_late"])
    out = {}
    for name, g in late.groupby("vehicle_mode"):
        if len(g) < 100:
            continue
        a = g["arrive_late"] / 60.0
        out[name] = {"legs": int(len(g)), "arrival_late_median_min": round(a.median(), 1),
                     "arrival_late_p90_min": round(a.quantile(0.9), 1),
                     "share_arriving_5_min_late": round((a >= 5).mean(), 3),
                     "share_arriving_15_min_late": round((a >= 15).mean(), 3)}
    lines = {}
    for line in ("96-110-6-j26-1", LINE, "92-341-j26-1", "92-360-j26-1", "92-361-j26-1", "91-20-J-j26-1"):
        g = late[late["transit_line"] == line]
        if len(g):
            a = g["arrive_late"] / 60.0
            lines[short_line(line)] = {"legs": int(len(g)), "arrival_late_median_min": round(a.median(), 1),
                                       "arrival_late_p90_min": round(a.quantile(0.9), 1),
                                       "arrival_late_max_min": round(a.max(), 1)}
    buses = late[late["vehicle_mode"] == "bus"]
    bus = buses.groupby("transit_line")["arrive_late"].agg(["size", "median"])
    worst = bus[bus["size"] >= 200].sort_values("median", ascending=False).head(8)
    very_late = buses[buses["arrive_late"] >= 900].groupby("transit_line").size().sort_values(ascending=False)
    return {"by_vehicle_mode": out, "lines_of_the_342_group": lines,
            "bus_lines_with_largest_median_lateness": {short_line(l): {"legs": int(r["size"]),
                                                                       "arrival_late_median_min":
                                                                           round(r["median"] / 60, 1)}
                                                       for l, r in worst.iterrows()},
            "bus_legs_15_min_late": int((buses["arrive_late"] >= 900).sum()),
            "bus_lines_with_most_legs_15_min_late": {short_line(l): {"legs_15_min_late": int(n),
                                                                     "of_legs": int(bus.loc[l, "size"])}
                                                     for l, n in very_late.head(6).items()}}


def line_342_gap(routes, stops):
    """Per route variant of line 342: last run before the gap and first run after it (first-stop times)."""
    result = {}
    for (line, route), r in routes.items():
        if line != LINE or not r["departures"]:
            continue
        before = [t for t in r["departures"] if t < WINDOW[0]]
        after = [t for t in r["departures"] if t >= WINDOW[0]]
        first_stop = stops.get(r["stops"][0][0], {}).get("name")
        result[route_variant(route)] = {"first_stop": first_stop, "runs": len(r["departures"]),
                                        "last_run_before_09": clock(max(before)) if before else None,
                                        "first_run_from_09": clock(min(after)) if after else None}
    return dict(sorted(result.items()))


def passes_at_stop(routes, stop_id, line):
    """Times at which runs of a line call at a stop (all route variants)."""
    times = []
    for (l, route), r in routes.items():
        if l != line:
            continue
        for ref, arrival, departure in r["stops"]:
            if ref == stop_id:
                times += [t + departure for t in r["departures"]]
    return sorted(times)


def lines_calling(routes, start, end):
    """Stop id -> set of lines with at least one call at that stop in [start, end)."""
    result = defaultdict(set)
    for (line, route), r in routes.items():
        for ref, arrival, departure in r["stops"]:
            if any(start <= t + departure < end for t in r["departures"]):
                result[ref].add(line)
    return result


def rail_arrivals(routes, stops, rail_ids, start, end):
    """Rail arrivals at the Le Locle rail stops in [start, end)."""
    result = []
    for (line, route), r in routes.items():
        if r["mode"] not in ("rail", "train"):
            continue
        for index, (ref, arrival, departure) in enumerate(r["stops"]):
            if ref in rail_ids and index > 0:
                origin = stops.get(r["stops"][0][0], {}).get("name")
                for t in r["departures"]:
                    if start <= t + arrival < end:
                        result.append((t + arrival, short_line(line), origin))
    return [{"arrival": clock(t), "line": l, "from": o} for t, l, o in sorted(set(result))]


# ---------------------------------------------------------------- reading the runs

class Run:
    """The agreed output files of one run, reduced to what the analysis needs."""

    def __init__(self, folder, step, bases, extra_trip_ids=()):
        self.name = folder.name
        self.folder = folder
        base_of = lambda chunk: numeric_ids(chunk["person"]) % step
        legs = read_csv(folder / "output_legs.csv.gz", LEG_COLUMNS,
                        lambda c: c["mode"].isin(["pt", SHUTTLE]) | base_of(c).isin(bases))
        for column in ("dep_time", "trav_time", "wait_time"):
            legs[column] = legs[column].map(seconds)
        legs["distance"] = pd.to_numeric(legs["distance"], errors="coerce")
        legs["order"] = range(len(legs))
        self.legs = legs
        self.pt = legs[legs["mode"] == "pt"]
        self.shuttle = legs[legs["mode"] == SHUTTLE]
        wanted = set(self.shuttle["trip_id"]) | set(extra_trip_ids)
        trips = read_csv(folder / "output_trips.csv.gz", TRIP_COLUMNS,
                         lambda c: base_of(c).isin(bases) | c["trip_id"].isin(wanted))
        for column in ("dep_time", "trav_time", "wait_time"):
            trips[column] = trips[column].map(seconds)
        for column in ("euclidean_distance", "start_x", "start_y", "end_x", "end_y"):
            trips[column] = pd.to_numeric(trips[column], errors="coerce")
        trips["trip_number"] = trips["trip_number"].astype(int)
        self.trips = trips.set_index("trip_id", drop=False)
        acts = read_csv(folder / "output_activities.csv.gz", ACTIVITY_COLUMNS, lambda c: base_of(c).isin(bases))
        acts["activity_number"] = acts["activity_number"].astype(int)
        for column in ("start_time", "end_time"):
            acts[column] = pd.to_numeric(acts[column], errors="coerce")
        self.activities = acts.set_index(["person", "activity_number"])
        self._chains = {}
        self._legs_by_trip = None

    def legs_of(self, trip_id):
        if self._legs_by_trip is None:
            self._legs_by_trip = self.legs.groupby("trip_id").indices
        positions = self._legs_by_trip.get(trip_id)
        if positions is None:
            return None
        return self.legs.iloc[positions].sort_values(["dep_time", "order"], kind="stable")

    def chain(self, trip_id):
        if trip_id not in self._chains:
            legs = self.legs_of(trip_id)
            self._chains[trip_id] = None if legs is None else Chain(legs)
        return self._chains[trip_id]

    def trip(self, trip_id):
        return self.trips.loc[trip_id] if trip_id in self.trips.index else None

    def activity(self, person, number):
        key = (person, number)
        return self.activities.loc[key] if key in self.activities.index else None


class Chain:
    """The legs of one trip in order, with the waits of the PT legs."""

    def __init__(self, legs):
        self.legs = []
        for r in legs.itertuples(index=False):
            leg = {"mode": r.mode, "dep": r.dep_time, "tt": r.trav_time, "dist": r.distance}
            if r.mode == "pt":
                leg.update({"line": r.transit_line, "route": r.transit_route, "wait": r.wait_time,
                            "board": r.dep_time + r.wait_time, "ride": r.trav_time - r.wait_time,
                            "access": r.access_stop_id, "egress": r.egress_stop_id,
                            "board_late": getattr(r, "board_late", math.nan),
                            "arrive_late": getattr(r, "arrive_late", math.nan)})
            elif r.mode == SHUTTLE:
                leg.update({"wait": r.wait_time, "from_link": r.start_link, "to_link": r.end_link,
                            "vehicle": r.vehicle_id})
            self.legs.append(leg)
        self.pt = [l for l in self.legs if l["mode"] == "pt"]
        self.first_wait = self.pt[0]["wait"] if self.pt else math.nan
        self.transfer_waits = [l["wait"] for l in self.pt[1:]]
        self.lines = [l["line"] for l in self.pt]

    def longest_wait_leg(self):
        return max(self.pt, key=lambda l: l["wait"]) if self.pt else None

    def boards_342(self):
        return [l["board"] for l in self.pt if l["line"] == LINE]


def outcome(run, trip_id):
    """Category of a trip in a run, for clone outcomes and run comparisons."""
    trip = run.trip(trip_id)
    if trip is None:
        return "not completed"
    modes = set(trip["modes"].split("-"))
    if SHUTTLE in modes:
        return "shuttle + PT" if "pt" in modes else "shuttle only"
    if "pt" in modes:
        chain = run.chain(trip_id)
        if chain is not None and LINE in chain.lines:
            boards = chain.boards_342()
            long_wait = max([l["wait"] for l in chain.pt], default=0) >= LONG_WAIT_S
            if any(WINDOW[0] <= b < WINDOW[1] for b in boards):
                return "PT, line 342 boarded 09-15"
            return "PT, line 342 outside 09-15, wait >= 60 min" if long_wait else \
                "PT, line 342 outside 09-15, no wait >= 60 min"
        return "PT, other lines"
    for mode, name in (("car", "car"), ("car_passenger", "car passenger"), ("bike", "bike")):
        if mode in modes:
            return name
    if modes <= WALK_MODES | {"walk_loop", "remote_walk"}:
        return "walk"
    return "other"


# ---------------------------------------------------------------- analysis

def former_342_trips(b0_pt):
    boards = b0_pt[b0_pt["transit_line"] == LINE]
    boarding = boards["dep_time"] + boards["wait_time"]
    return set(boards[(boarding >= WINDOW[0]) & (boarding < WINDOW[1])]["trip_id"])


def pt_wait_overview(run):
    """PT trips (main mode pt) with a wait >= 60 min: first versus transfer, with line 342, how many are exempt
    from the first-wait rule (an outside or border activity at either end), and two execution checks:
    - long transfer waits after a leg that arrived >= 5 min later than its timetable (planned connection likely
      missed: the router plans with the timetable, buses run on the road network);
    - long first waits on trips whose activity before lasted under 1 min (not the first activity of the day):
      the trip before arrived after the activity's planned end, so the trip left later than planned. The
      planned end itself is only in the plans, which are not read; output_activities holds simulated times.
    Feeder trips are not counted."""
    pt = run.pt.sort_values(["trip_id", "dep_time", "order"], kind="stable").copy()
    pt["previous_arrive_late"] = pt.groupby("trip_id")["arrive_late"].shift(1)
    rank = pt.groupby("trip_id").cumcount()
    first = pt[rank == 0].set_index("trip_id")["wait_time"]
    later = pt[rank > 0]
    transfer = later.groupby("trip_id")["wait_time"].max()
    long_transfer_legs = later[later["wait_time"] >= LONG_WAIT_S]
    after_late_leg = set(long_transfer_legs[long_transfer_legs["previous_arrive_late"] >= 300]["trip_id"])
    has_342 = (pt["transit_line"] == LINE).groupby(pt["trip_id"]).any()
    ids = set(first.index)
    kinds = read_csv(run.folder / "output_trips.csv.gz",
                     ["person", "trip_number", "trip_id", "dep_time", "main_mode", "start_activity_type",
                      "end_activity_type"], lambda c: c["trip_id"].isin(ids))
    kinds = kinds[kinds["main_mode"] == "pt"]
    exempt = set(kinds[kinds["start_activity_type"].isin(FIXED_MODE_ACTIVITIES) |
                       kinds["end_activity_type"].isin(FIXED_MODE_ACTIVITIES)]["trip_id"])
    main_pt = set(kinds["trip_id"])
    first_long = set(first[first >= LONG_WAIT_S].index) & main_pt
    transfer_long = set(transfer[transfer >= LONG_WAIT_S].index) & main_pt
    with_342 = set(has_342[has_342].index)
    # duration of the activity before each long-first-wait trip (activity number = trip number)
    lf = kinds[kinds["trip_id"].isin(first_long)]
    persons = set(lf["person"])
    acts = read_csv(run.folder / "output_activities.csv.gz", ["person", "activity_number", "start_time", "end_time"],
                    lambda c: c["person"].isin(persons))
    span = {(p, int(n)): (float(s), float(e)) for p, n, s, e in
            zip(acts["person"], acts["activity_number"], acts["start_time"], acts["end_time"]) if s and e}
    late_start = {t for t, p, n in zip(lf["trip_id"], lf["person"], lf["trip_number"])
                  if (p, int(n)) in span and span[(p, int(n))][1] - span[(p, int(n))][0] < 60}
    return {"pt_trips": len(main_pt), "of_which_exempt_outside_or_border": len(main_pt & exempt),
            "first_wait_ge_60": len(first_long), "first_wait_ge_60_not_exempt": len(first_long - exempt),
            "first_wait_ge_60_not_exempt_after_activity_under_1_min": len((first_long - exempt) & late_start),
            "first_wait_ge_60_with_line_342": len(first_long & with_342),
            "transfer_wait_ge_60": len(transfer_long), "transfer_wait_ge_60_not_exempt": len(transfer_long - exempt),
            "transfer_wait_ge_60_after_a_leg_arriving_5_min_late": len(transfer_long & after_late_leg),
            "transfer_wait_ge_60_with_line_342": len(transfer_long & with_342),
            "first_or_transfer_wait_ge_60": len(first_long | transfer_long),
            "first_or_transfer_wait_ge_60_not_exempt": len((first_long | transfer_long) - exempt)}


LEAK_CLASSES = ("exempt: outside or border activity", "missed a run due within 60 min: vehicle full",
                "missed a run due within 60 min: vehicle left before the agent arrived",
                "missed a run due within 60 min: no other boarding observed",
                "boarded run due within 60 min, long only because it was late",
                "no run of the planned route within 60 min: first trip of the day",
                "no run of the planned route within 60 min: later trip, activity before under 1 min",
                "no run of the planned route within 60 min: later trip", "boarded run not in the timetable",
                "no run of the planned route within 60 min: previous leg arrived >= 5 min late",
                "no run of the planned route within 60 min: previous leg on time")


def first_wait_leak(run, vehicle_capacity=None):
    """Why PT trips (main mode pt) keep a wait >= 60 min: the first wait, and separately the first transfer wait
    >= 60 min of a trip. The rule checks the routed first wait in mode choice; a long wait in the simulation
    therefore comes from an exempt trip, from execution (full, early or late vehicles), or from a route that
    was not checked at the time the trip left. Each wait gets the first class that applies:
    - exempt: an outside or border activity at either end (the rule does not apply); these are also classified
      by the classes below;
    - missed a run due within 60 min: a run of the planned line and route was scheduled to leave the stop after
      the agent arrived, within 60 min and before the run it boarded. The agent boards any vehicle of its planned
      route, so it missed that run: "vehicle full" if other passengers boarded that run at that stop after the
      agent arrived; "left before the agent arrived" if they all boarded before; else not observed. For these,
      the load of the missed vehicle when it left (time of the last boarding there, else timetable plus the
      vehicle's median lateness) is compared with its capacity;
    - boarded run due within 60 min: the boarded run was scheduled within 60 min of arrival; the wait is long
      only because that vehicle came late;
    - no run of the planned route within 60 min: the planned route has no run in the first 60 min after the
      agent's arrival at the stop, so the route itself breaks the rule at the executed time. First waits: split
      into the first trip of the day (it leaves at the planned end of the first activity, the time mode choice
      uses too) and later trips (with the activity before shorter than 1 min: the trip left later than planned).
      Transfer waits: split by whether the previous leg arrived >= 5 min late (planned connection missed).
    Returns the counts and the trip ids of the first-wait route classes (for the router check; never written)."""
    pt = run.pt.sort_values(["trip_id", "dep_time", "order"], kind="stable").copy()
    pt["rank"] = pt.groupby("trip_id").cumcount()
    pt["previous_arrive_late"] = pt.groupby("trip_id")["arrive_late"].shift(1)
    long_legs = pt[pt["wait_time"] >= LONG_WAIT_S]
    first = long_legs[long_legs["rank"] == 0]
    transfer = long_legs[long_legs["rank"] > 0].drop_duplicates("trip_id")
    ids = set(first["trip_id"]) | set(transfer["trip_id"])
    trips = read_csv(run.folder / "output_trips.csv.gz", ["person", "trip_number", "trip_id", "main_mode",
                                                          "start_activity_type", "end_activity_type"],
                     lambda c: c["trip_id"].isin(ids))
    trips = trips[trips["main_mode"] == "pt"].set_index("trip_id")
    first = first[first["trip_id"].isin(trips.index)]
    transfer = transfer[transfer["trip_id"].isin(trips.index)]
    boards, on_board, lateness = {}, {}, defaultdict(list)
    for vehicle, stop, dep, wait, tt, late in zip(run.pt["vehicle_id"], run.pt["access_stop_id"], run.pt["dep_time"],
                                                  run.pt["wait_time"], run.pt["trav_time"], run.pt["board_late"]):
        boards.setdefault((vehicle, stop), []).append(dep + wait)
        on_board.setdefault(vehicle, ([], []))
        on_board[vehicle][0].append(dep + wait)
        on_board[vehicle][1].append(dep + tt)
        if math.isfinite(late):
            lateness[vehicle].append(late)
    for b, e in on_board.values():
        b.sort()
        e.sort()
    median_late = {v: float(pd.Series(x).median()) for v, x in lateness.items()}
    persons = set(trips["person"])
    acts = read_csv(run.folder / "output_activities.csv.gz", ["person", "activity_number", "start_time", "end_time"],
                    lambda c: c["person"].isin(persons))
    short_before = {(p, int(n)) for p, n, s, e in zip(acts["person"], acts["activity_number"], acts["start_time"],
                                                      acts["end_time"]) if s and e and float(e) - float(s) < 60}
    early_by = []

    def at_capacity(vehicle, t):
        cap = (vehicle_capacity or {}).get(vehicle)
        if cap is None or vehicle not in on_board:
            return "unknown"
        b, e = on_board[vehicle]
        return "at capacity" if bisect.bisect_right(b, t) - bisect.bisect_right(e, t) >= cap else "below capacity"

    def classify(leg):
        """Returns (class index, capacity check of the missed vehicle or None)."""
        r = run.routes.get((leg.transit_line, leg.transit_route))
        if r is None or not math.isfinite(leg.board_late):
            return 8, None
        arrival, board = leg.dep_time, leg.dep_time + leg.wait_time
        boarded_due = board - leg.board_late
        offsets = [s[2] for s in r["stops"] if s[0] == leg.access_stop_id]
        vehicle_of = {start: v for v, start in r["vehicles"].items()}
        due = sorted(((start + off, vehicle_of.get(start)) for start in r["departures"] for off in offsets
                      if arrival <= start + off < min(boarded_due - 30, arrival + LONG_WAIT_S)), key=lambda x: x[0])
        if due:
            vehicle = due[0][1]
            times = boards.get((vehicle, leg.access_stop_id), [])
            after = [t for t in times if t >= arrival]
            if after:
                return 1, at_capacity(vehicle, max(after))
            if times:
                early_by.append(due[0][0] - max(times))
                return 2, None
            return 3, at_capacity(vehicle, due[0][0] + median_late.get(vehicle, 0.0))
        if boarded_due - arrival < LONG_WAIT_S:
            return 4, None
        return None, None

    def summarize(legs, route_class):
        counts, exempt_counts, capacity, cases = Counter(), Counter(), defaultdict(Counter), {}
        for leg in legs.itertuples(index=False):
            trip = trips.loc[leg.trip_id]
            index, check = classify(leg)
            if index is None:
                index = route_class(leg, trip)
            cls = LEAK_CLASSES[index]
            if check is not None:
                capacity[cls][check] += 1
            if trip["start_activity_type"] in FIXED_MODE_ACTIVITIES or \
                    trip["end_activity_type"] in FIXED_MODE_ACTIVITIES:
                counts[LEAK_CLASSES[0]] += 1
                exempt_counts[cls] += 1
                continue
            counts[cls] += 1
            if index in (5, 6, 7):
                cases[leg.trip_id] = cls
        return {"trips": int(len(legs)), "by_class": {c: counts[c] for c in LEAK_CLASSES if counts[c]},
                "exempt_trips_by_the_same_classes": {c: exempt_counts[c] for c in LEAK_CLASSES if exempt_counts[c]},
                "load_of_the_missed_vehicle_all_trips": {c: dict(v) for c, v in capacity.items()}}, cases

    def first_route_class(leg, trip):
        number = int(trip["trip_number"])
        if number == 1:
            return 5
        return 6 if (trip["person"], number) in short_before else 7

    def transfer_route_class(leg, trip):
        return 9 if leg.previous_arrive_late >= 300 else 10

    first_summary, route_cases = summarize(first, first_route_class)
    transfer_summary, _ = summarize(transfer, transfer_route_class)
    summary = {"first_wait_ge_60": first_summary, "transfer_wait_ge_60": transfer_summary,
               "vehicle_left_before_arrival_min_before_its_timetable": stats_min(early_by)}
    return summary, route_cases


def summarize_leak_router(lines):
    """Counts, per class, what RaptorCheck.java returns at the executed departure for the --leak-requests
    trips: the executed long first wait again (same first line, route variant and stop, wait >= 60 min),
    another first wait >= 60 min, a first wait under 60 min, or no PT route."""
    out = defaultdict(Counter)
    for text in lines:
        parts = [p.strip() for p in text.split(" | ")]
        if len(parts) < 5:
            continue
        cls, executed, routed = parts[1], parts[2], parts[4]
        executed_key = executed[len("executed "):].rsplit(", wait", 1)[0]
        if routed.startswith("no PT route"):
            out[cls]["router: no PT route (direct walk)"] += 1
            continue
        first = routed[routed.index("[") + 1:routed.index("]")] if "[" in routed else ""
        fields = [f.strip() for f in first.split(",")]
        wait = float(fields[-1].split()[1]) if fields and fields[-1].startswith("wait") else math.nan
        line_variant = fields[0] if fields else ""
        from_stop = first.split(", ", 1)[1].split(" -> ")[0] if ", " in first else ""
        same = executed_key == "%s, %s" % (line_variant, from_stop)
        if wait >= 60:
            out[cls]["router: the same long first wait" if same else "router: another first wait >= 60 min"] += 1
        else:
            out[cls]["router: first wait under 60 min"] += 1
    return {c: dict(v) for c, v in out.items()}


def read_transit_capacity(path):
    """Transit vehicle id -> capacity (seats + standing room) from the transit vehicles file of the runs."""
    root = ET.parse(gzip.open(path)).getroot()
    capacity = {}
    for vt in root.iter():
        if vt.tag.endswith("vehicleType"):
            cap = next((c for c in vt.iter() if c.tag.endswith("capacity")), None)
            if cap is not None:
                capacity[vt.get("id")] = int(cap.get("seats", 0)) + int(cap.get("standingRoomInPersons", 0))
    return {v.get("id"): capacity.get(v.get("type")) for v in root.iter() if v.tag.endswith("}vehicle")
            or v.tag == "vehicle"}, capacity


def left_behind(run, vehicle_capacity):
    """PT legs whose passenger let a run of the planned line and route leave the stop: the run was scheduled
    after the passenger reached the stop and before the run it boarded, and other passengers boarded it at that
    stop after the passenger arrived (so the vehicle was there). The passenger boards any vehicle of its planned
    route, so it was refused, i.e. the vehicle was full. Load = passengers on board when the run left the stop
    (legs on that vehicle boarded before and alighting after that time)."""
    pt = run.pt
    board = (pt["dep_time"] + pt["wait_time"]).to_numpy()
    alight = (pt["dep_time"] + pt["trav_time"]).to_numpy()
    by_vehicle, at_stop = {}, {}
    for vehicle, stop, b, e in zip(pt["vehicle_id"], pt["access_stop_id"], board, alight):
        by_vehicle.setdefault(vehicle, ([], []))
        by_vehicle[vehicle][0].append(b)
        by_vehicle[vehicle][1].append(e)
        at_stop.setdefault((vehicle, stop), []).append(b)
    for v in by_vehicle.values():
        v[0].sort()
        v[1].sort()
    due_at = {}
    for (line, route), r in run.routes.items():
        vehicle_of = {start: v for v, start in r["vehicles"].items()}
        for stop, _, off in r["stops"]:
            due_at.setdefault((line, route, stop), []).extend((start + off, vehicle_of.get(start))
                                                             for start in r["departures"])
    for value in due_at.values():
        value.sort(key=lambda x: x[0])
    refused, loads, full, modes, lines = 0, [], 0, Counter(), Counter()
    first_leg = ~pt.duplicated("trip_id")
    refused_first_long = 0
    for line, route, stop, dep, wait, late, is_first in zip(pt["transit_line"], pt["transit_route"],
                                                            pt["access_stop_id"], pt["dep_time"], pt["wait_time"],
                                                            pt["board_late"], first_leg):
        due = due_at.get((line, route, stop))
        if not due:
            continue
        boarded_due = dep + wait - (late if math.isfinite(late) else 0.0)
        i = bisect.bisect_left(due, dep, key=lambda x: x[0])
        hit = None
        while i < len(due) and due[i][0] < boarded_due - 30:
            others = [t for t in at_stop.get((due[i][1], stop), []) if t >= dep]
            if others:
                hit = (due[i][1], max(others))
                break
            i += 1
        if hit is None:
            continue
        refused += 1
        vehicle, t = hit
        b, e = by_vehicle[vehicle]
        load = bisect.bisect_right(b, t) - bisect.bisect_right(e, t)
        cap = vehicle_capacity.get(vehicle)
        loads.append(load)
        if cap is not None and load >= cap:
            full += 1
        modes[run.routes[(line, route)]["mode"]] += 1
        lines[short_line(line)] += 1
        if is_first and wait >= LONG_WAIT_S:
            refused_first_long += 1
    return {"pt_legs": int(len(pt)), "legs_refused_by_a_vehicle_of_their_route": refused,
            "of_which_vehicle_load_at_capacity_when_leaving": full,
            "load_of_the_refusing_vehicle": None if not loads else {
                "median": float(pd.Series(loads).median()), "min": int(min(loads)), "max": int(max(loads))},
            "by_vehicle_mode": dict(modes), "lines_with_most_refusals": dict(lines.most_common(8)),
            "of_which_first_leg_with_wait_ge_60": refused_first_long}


class Analysis:
    def __init__(self, args):
        self.args = args
        self.settings = Settings(args.runs / args.main / "output_config.xml", args.parameters)
        self.stops, self.routes = read_schedule(args.package / "fahrplan_ohne_342_09_15.xml.gz")
        self.shuttle_stops = read_shuttle_stops(args.package / "drt_halte.xml")
        self.stop_by_link = {s["link"]: s["name"] for s in self.shuttle_stops}
        self.rail_ids = set((args.package / "bahnhof_ids.txt").read_text().strip().split(","))
        self.calls_09_15 = lines_calling(self.routes, WINDOW[0], WINDOW[1])
        self.calls_15_16 = lines_calling(self.routes, WINDOW[1], WINDOW[1] + 3600)

        # Clone id step from the reference with the rule (every run uses the same cloned population).
        ids = numeric_ids(read_csv(args.runs / args.b0 / "output_trips.csv.gz", ["person"])["person"]).dropna()
        digits = len(str(int(ids.max()))) - 1
        self.step = 10 ** digits
        self.clone_check = {"digits_d": digits, "persons_with_trips": int(ids.nunique()),
                            "originals_below_10_d": int((ids.drop_duplicates() < self.step).sum()),
                            "copies_per_original_max": int((ids.drop_duplicates() // self.step).max()) + 1}

        b0_pt = read_csv(args.runs / args.b0 / "output_legs.csv.gz",
                         ["person", "trip_id", "dep_time", "wait_time", "transit_line"],
                         lambda c: c["transit_line"] == LINE)
        for column in ("dep_time", "wait_time"):
            b0_pt[column] = b0_pt[column].map(seconds)
        self.former = former_342_trips(b0_pt)
        self.bases = {int(t.rsplit("_", 1)[0]) % self.step for t in self.former if t.split("_")[0].isdigit()}
        print("former line-342 trips: %d, sampled persons behind them: %d" % (len(self.former), len(self.bases)),
              file=sys.stderr)
        # Sampled persons behind shuttle legs that start before the service begins (main run), so that all their
        # copies are read in every run (question 6).
        early = read_csv(args.runs / args.main / "output_legs.csv.gz", ["person", "dep_time", "mode"],
                         lambda c: c["mode"] == SHUTTLE)
        early = early[early["dep_time"].map(seconds) < SERVICE_BEGIN]
        self.early_bases = {int(p) % self.step for p in early["person"] if p.isdigit()}

        # The references ran with the full timetable, the shuttle runs without the 72 runs of line 342.
        _, self.full_routes = read_schedule(args.full_schedule)
        self.runs = {}
        for name in [args.b0, args.reference] + args.shuttle_runs:
            print("reading " + name, file=sys.stderr)
            run = Run(args.runs / name, self.step, self.bases | self.early_bases, self.former)
            run.routes = self.full_routes if name in (args.b0, args.reference) else self.routes
            pt = add_lateness(run.legs[run.legs["mode"] == "pt"], run.routes)
            run.legs["board_late"] = pt["board_late"]
            run.legs["arrive_late"] = pt["arrive_late"]
            run.pt = run.legs[run.legs["mode"] == "pt"]
            self.runs[name] = run

    # -- helpers on one trip

    def base(self, person):
        return int(person) % self.step

    def sampled_trip(self, trip_id):
        person, number = trip_id.rsplit("_", 1)
        return self.base(person), int(number)

    def clone_trip_ids(self, trip_id):
        base, number = self.sampled_trip(trip_id)
        return ["%d_%d" % (k * self.step + base, number) for k in range(10)]

    def stop_name(self, stop_id):
        return self.stops.get(stop_id, {}).get("name", stop_id)

    def distance_to(self, stop_id, x, y):
        s = self.stops.get(stop_id)
        return None if s is None else math.hypot(s["x"] - x, s["y"] - y)

    def stops_near(self, x, y):
        """Lines reachable from stops within the router's search radius (+ one extension) of a point."""
        out = {}
        for radius in (self.settings.search_radius, self.settings.search_radius + self.settings.extension_radius):
            ids = [i for i, st in self.stops.items() if math.hypot(st["x"] - x, st["y"] - y) <= radius]
            lines = set().union(*(self.calls_09_15.get(i, set()) for i in ids)) if ids else set()
            out["%d_m" % radius] = {"stops": len(ids),
                                   "lines_calling_09_15": sorted(short_line(l) for l in lines),
                                   "lines_calling_15_16_not_09_15": sorted(short_line(l) for l in set().union(
                                       *(self.calls_15_16.get(i, set()) for i in ids)) - lines) if ids else []}
        return out

    def kind(self, run, trip_id):
        chain = run.chain(trip_id)
        if chain.first_wait >= LONG_WAIT_S:
            return "long first wait"
        if any(w >= LONG_WAIT_S for w in chain.transfer_waits):
            return "long transfer wait"
        b0_trip = self.runs[self.args.b0].trip(trip_id)
        if b0_trip is not None and run.trip(trip_id)["dep_time"] - b0_trip["dep_time"] >= LATE_START_S:
            return "delayed start"
        return "no long wait"

    def router_check(self, run, trip_id):
        """Executed route cost versus the router's direct-walk test, at the executed departure time."""
        s = self.settings
        chain, trip = run.chain(trip_id), run.trip(trip_id)
        cost, previous = 0.0, None
        for leg in chain.legs:
            if leg["mode"] == "pt":
                vehicle_mode = self.routes.get((leg["line"], leg["route"]), {}).get("mode", "other")
                cost += leg["wait"] / 3600 * -s.raptor["waitTime_u_h"]
                cost += leg["ride"] / 3600 * s.travel_cost_per_h(vehicle_mode)
                if previous is not None:
                    cost += s.transfer_penalties.get((previous, vehicle_mode), 0.0) - s.raptor["perTransfer_u"]
                previous = vehicle_mode
            elif leg["mode"] in WALK_MODES:
                cost += leg["tt"] / 3600 * -s.raptor["walkTime_u_h"]
        direct = trip["euclidean_distance"] / (s.walk_speed / s.walk_beeline) / 3600 * -s.raptor["walkTime_u_h"]
        return {"route_cost": round(cost, 2), "direct_walk_cost_x_factor": round(direct * s.direct_walk_factor, 2),
                "router_returns_this_route_at_executed_departure": bool(cost <= direct * s.direct_walk_factor)}

    def shuttle_access(self, run, trip_id):
        s = self.settings
        trip, chain = run.trip(trip_id), run.chain(trip_id)
        fixed = trip["start_activity_type"] in FIXED_MODE_ACTIVITIES or \
            trip["end_activity_type"] in FIXED_MODE_ACTIVITIES
        o_stop, o_dist = nearest(self.shuttle_stops, trip["start_x"], trip["start_y"])
        d_stop, d_dist = nearest(self.shuttle_stops, trip["end_x"], trip["end_y"])
        o_near = not trip["start_activity_type"] in FIXED_MODE_ACTIVITIES and o_dist <= s.access_radius
        d_near = not trip["end_activity_type"] in FIXED_MODE_ACTIVITIES and d_dist <= s.access_radius
        result = {"fixed_mode_trip": fixed, "origin_to_shuttle_stop_m": round(o_dist),
                  "destination_to_shuttle_stop_m": round(d_dist), "origin_near": o_near, "destination_near": d_near}
        max_wait = s.drt.get("maxWaitTime", 600.0)

        def in_window(start, ride_m):
            direct = ride_m * 1.3 / DRT_SPEED_MS
            latest = start + max_wait + s.drt.get("maxTravelTimeAlpha", 1.0) * direct + \
                s.drt.get("maxTravelTimeBeta", 300.0)
            return {"shuttle_leg_start": clock(start),
                    "start_in_booking_window": bool(SERVICE_BEGIN <= start < BOOKING_END),
                    "latest_arrival_within_service_approx": bool(latest <= SERVICE_END)}

        if fixed:
            result["shuttle"] = "excluded: outside or border activity (mode fixed for this trip)"
        elif o_near and d_near:
            start = trip["dep_time"] + s.walk_time(o_dist)
            ride = math.hypot(o_stop["x"] - d_stop["x"], o_stop["y"] - d_stop["y"])
            result["shuttle"] = "shuttle only allowed"
            result.update(in_window(start, ride))
        elif o_near or d_near:
            rail = [l for l in chain.pt if (l["egress"] if d_near else l["access"]) in self.rail_ids]
            if not rail:
                result["shuttle"] = ("shuttle + PT allowed only with a rail leg via Le Locle station; the executed "
                                     "chain has none (feasibility of another chain not checked)")
            else:
                station = self.stops[(rail[-1]["egress"] if d_near else rail[0]["access"])]
                to_stop, walk = nearest(self.shuttle_stops, station["x"], station["y"])
                if d_near:
                    start = rail[-1]["board"] + rail[-1]["ride"] + STATION_BUFFER_S + s.walk_time(walk)
                    ride = math.hypot(to_stop["x"] - d_stop["x"], to_stop["y"] - d_stop["y"])
                else:
                    start = trip["dep_time"] + s.walk_time(o_dist)
                    ride = math.hypot(to_stop["x"] - o_stop["x"], to_stop["y"] - o_stop["y"])
                result["shuttle"] = "shuttle + PT allowed (executed chain has a rail leg via Le Locle station)"
                result.update(in_window(start, ride))
        else:
            result["shuttle"] = "not allowed: no trip end within the access radius"
        return result

    def describe(self, run, trip_id):
        """One trip of the 342 group, without ids or coordinates (aggregated before output)."""
        s = self.settings
        trip, chain = run.trip(trip_id), run.chain(trip_id)
        longest = chain.longest_wait_leg()
        index = chain.pt.index(longest)
        wait_stop = self.stops.get(longest["access"])
        d_wait = None if wait_stop is None else math.hypot(wait_stop["x"] - trip["end_x"],
                                                           wait_stop["y"] - trip["end_y"])
        previous_stop = chain.pt[index - 1]["egress"] if index > 0 else None
        d_previous = None if previous_stop is None else self.distance_to(previous_stop, trip["end_x"], trip["end_y"])
        steps = []
        for leg in chain.pt:
            steps.append({"line": short_line(leg["line"]),
                          "vehicle_mode": self.routes.get((leg["line"], leg["route"]), {}).get("mode"),
                          "variant": route_variant(leg["route"]) if leg["line"] == LINE else None,
                          "from": self.stop_name(leg["access"]), "to": self.stop_name(leg["egress"]),
                          "at_stop": clock(leg["dep"]), "boards": clock(leg["board"]),
                          "wait_min": minutes(leg["wait"], 0), "ride_min": minutes(leg["ride"], 0)})
        person, number = trip["person"], int(trip["trip_number"])
        before, after = run.activity(person, number), run.activity(person, number + 1)
        b0 = self.runs[self.args.b0]
        after_b0 = b0.activity(person, number + 1)
        lost = None
        if after is not None and after_b0 is not None and math.isfinite(after["end_time"]) and \
                math.isfinite(after_b0["end_time"]):
            lost = (after_b0["end_time"] - after_b0["start_time"]) - (after["end_time"] - after["start_time"])
        walk_from_wait = None if d_wait is None else s.walk_time(d_wait)
        return {
            "kind": self.kind(run, trip_id),
            "departure": trip["dep_time"], "arrival": trip["dep_time"] + trip["trav_time"],
            "travel_time": trip["trav_time"], "total_wait": trip["wait_time"],
            "first_wait": chain.first_wait, "max_transfer_wait": max(chain.transfer_waits, default=0.0),
            "longest_wait_at": "first" if index == 0 else "transfer",
            "longest_wait_stop": self.stop_name(longest["access"]),
            "longest_wait_line": short_line(longest["line"]),
            "arrives_at_wait_stop": longest["dep"], "boards_after_wait": longest["board"],
            "pattern": " > ".join("%s (%s)" % (st["line"], st["vehicle_mode"]) for st in steps),
            "steps": steps,
            "euclidean_distance_m": trip["euclidean_distance"],
            "walk_whole_trip": s.walk_time(trip["euclidean_distance"]),
            "wait_stop_to_destination_m": d_wait, "walk_from_wait_stop": walk_from_wait,
            "previous_stop": None if previous_stop is None else self.stop_name(previous_stop),
            "previous_stop_to_destination_m": d_previous,
            "arrival_if_walking_from_wait_stop": None if walk_from_wait is None else longest["dep"] + walk_from_wait,
            "activity_before": trip["start_activity_type"], "activity_after": trip["end_activity_type"],
            "activity_before_ends": None if before is None else before["end_time"],
            "time_lost_at_activity_after": lost,
            "pt_wait_term_of_transfer_waits": sum(s.pt_wait_term(w) for w in chain.transfer_waits),
            "walk_term_whole_trip": s.walk_term(s.walk_time(trip["euclidean_distance"])),
            "previous_leg_arrival_late": chain.pt[index - 1]["arrive_late"] if index > 0 else math.nan,
            "waited_for_vehicle_board_late": longest["board_late"],
            "shuttle": self.shuttle_access(run, trip_id),
            "destination_stops": self.stops_near(trip["end_x"], trip["end_y"]),
            "origin_stops": self.stops_near(trip["start_x"], trip["start_y"]),
        }

    # -- sections of the report

    def group_342(self, run):
        trips = []
        for trip_id in self.former:
            if run.trip(trip_id) is None:
                continue
            chain = run.chain(trip_id)
            if chain is not None and LINE in chain.lines:
                trips.append(trip_id)
        return sorted(trips)

    def aggregate(self, run, trip_ids):
        """Trips grouped by kind and chain pattern; times as ranges, waits as statistics."""
        described = [(t, self.describe(run, t)) for t in trip_ids]
        groups = defaultdict(list)
        for t, d in described:
            groups[(d["kind"], d["pattern"], d["longest_wait_stop"], d["activity_before"], d["activity_after"])]\
                .append((t, d))
        out = []
        for (kind, pattern, stop, before, after), items in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
            ds = [d for _, d in items]
            shuttle = Counter(d["shuttle"]["shuttle"] for d in ds)
            window = Counter(str(d["shuttle"].get("start_in_booking_window")) for d in ds)
            out.append({
                "kind": kind, "trips": len(items),
                "sampled_persons": len({self.sampled_trip(t)[0] for t, _ in items}),
                "sampled_trips": len({self.sampled_trip(t) for t, _ in items}),
                "pattern": pattern, "activity_before": before, "activity_after": after,
                "departure_range": time_range([d["departure"] for d in ds]),
                "arrival_range": time_range([d["arrival"] for d in ds]),
                "travel_time_min": stats_min([d["travel_time"] for d in ds]),
                "first_wait_min": stats_min([d["first_wait"] for d in ds]),
                "max_transfer_wait_min": stats_min([d["max_transfer_wait"] for d in ds]),
                "longest_wait": {"at": Counter(d["longest_wait_at"] for d in ds), "stop": stop,
                                 "line": Counter(d["longest_wait_line"] for d in ds),
                                 "arrive_at_stop_range": time_range([d["arrives_at_wait_stop"] for d in ds]),
                                 "board_range": time_range([d["boards_after_wait"] for d in ds])},
                "steps_first_trip": ds[0]["steps"],
                "euclidean_distance_m": [round(min(d["euclidean_distance_m"] for d in ds)),
                                         round(max(d["euclidean_distance_m"] for d in ds))],
                "walk_whole_trip_min": stats_min([d["walk_whole_trip"] for d in ds]),
                "wait_stop_to_destination_m": None if ds[0]["wait_stop_to_destination_m"] is None else
                [round(min(d["wait_stop_to_destination_m"] for d in ds)),
                 round(max(d["wait_stop_to_destination_m"] for d in ds))],
                "walk_from_wait_stop_min": stats_min([d["walk_from_wait_stop"] for d in ds]),
                "arrival_if_walking_from_wait_stop": time_range([d["arrival_if_walking_from_wait_stop"] for d in ds]),
                "previous_stop": Counter(d["previous_stop"] for d in ds),
                "previous_stop_to_destination_m": None if ds[0]["previous_stop_to_destination_m"] is None else
                [round(min(d["previous_stop_to_destination_m"] for d in ds)),
                 round(max(d["previous_stop_to_destination_m"] for d in ds))],
                "time_lost_at_activity_after_min": stats_min([d["time_lost_at_activity_after"] for d in ds]),
                "previous_leg_arrival_late_min": stats_min([d["previous_leg_arrival_late"] for d in ds]),
                "waited_for_vehicle_board_late_min": stats_min([d["waited_for_vehicle_board_late"] for d in ds]),
                "pt_wait_term_of_transfer_waits": [round(min(d["pt_wait_term_of_transfer_waits"] for d in ds), 2),
                                                   round(max(d["pt_wait_term_of_transfer_waits"] for d in ds), 2)],
                "walk_term_whole_trip": [round(min(d["walk_term_whole_trip"] for d in ds), 2),
                                         round(max(d["walk_term_whole_trip"] for d in ds), 2)],
                "shuttle": dict(shuttle), "shuttle_leg_start_in_booking_window": dict(window),
                "shuttle_detail_first_trip": {k: v for k, v in ds[0]["shuttle"].items()},
                "destination_stops": dict(Counter(json.dumps(d["destination_stops"], sort_keys=True) for d in ds)),
                "origin_stops": dict(Counter(json.dumps(d["origin_stops"], sort_keys=True) for d in ds)),
            })
        return out

    def clone_outcomes(self, run, trip_ids):
        """For each sampled trip behind the group: what all ten copies do in this run and in the reference."""
        result = []
        for sampled in sorted({self.sampled_trip(t) for t in trip_ids}):
            example = next(t for t in trip_ids if self.sampled_trip(t) == sampled)
            clones = self.clone_trip_ids(example)
            in_group = sum(1 for t in trip_ids if self.sampled_trip(t) == sampled)
            trip = run.trip(example)
            result.append({
                "trip": "%s -> %s" % (trip["start_activity_type"], trip["end_activity_type"]),
                "kind": self.kind(run, example), "copies_in_group": in_group,
                "copies_in_runs": sum(1 for t in clones if self.runs[self.args.b0].trip(t) is not None),
                "outcomes_" + run.name: dict(Counter(outcome(run, t) for t in clones)),
                "outcomes_" + self.args.b0: dict(Counter(outcome(self.runs[self.args.b0], t) for t in clones)),
                "outcomes_" + self.args.reference: dict(Counter(outcome(self.runs[self.args.reference], t)
                                                                for t in clones)),
            })
        return result

    def other_runs(self, run, trip_ids):
        """Question 4: the same trips in the reference with the rule and in Hatim's reference."""
        out = {}
        for name in (self.args.b0, self.args.reference):
            other = self.runs[name]
            present = [t for t in trip_ids if other.trip(t) is not None]
            same_departure = sum(1 for t in present
                                 if abs(other.trip(t)["dep_time"] - run.trip(t)["dep_time"]) < 60)
            out[name] = {
                "trips_present": len(present), "same_departure_within_1_min": same_departure,
                "outcome": dict(Counter(outcome(other, t) for t in trip_ids)),
                "travel_time_min": stats_min([other.trip(t)["trav_time"] for t in present]),
                "longest_single_wait_min": stats_min([max([l["wait"] for l in other.chain(t).pt], default=0.0)
                                                      for t in present if other.chain(t) is not None]),
            }
        out[run.name] = {"travel_time_min": stats_min([run.trip(t)["trav_time"] for t in trip_ids]),
                         "longest_single_wait_min": stats_min([max(l["wait"] for l in run.chain(t).pt)
                                                               for t in trip_ids])}
        return out

    def first_wait_cases(self, run, trip_ids):
        """Question 5: trips whose first wait exceeds the rule."""
        limit = self.settings.max_first_wait or LONG_WAIT_S
        cases = []
        b0, ref = self.runs[self.args.b0], self.runs[self.args.reference]
        for t in trip_ids:
            chain, trip = run.chain(t), run.trip(t)
            if not chain.first_wait > limit:
                continue
            first = chain.pt[0]
            same_route = {}
            for other in (b0, ref):
                oc = other.chain(t)
                op = None if oc is None or not oc.pt else oc.pt[0]
                same_route[other.name] = None if op is None else {
                    "same_line_variant_and_stop": bool(op["line"] == first["line"] and op["route"] == first["route"]
                                                       and op["access"] == first["access"]),
                    "first_wait_min": minutes(op["wait"], 0), "boards": clock(op["board"]),
                    "same_departure": bool(abs(other.trip(t)["dep_time"] - trip["dep_time"]) < 60)}
            person = trip["person"]
            day = run.trips[run.trips["person"] == person].sort_values("trip_number")
            earlier = day[day["trip_number"] < trip["trip_number"]]
            tour_start = trip["start_activity_type"] == "home" or earlier.empty
            cases.append({
                "trip": "%s -> %s" % (trip["start_activity_type"], trip["end_activity_type"]),
                "departure": clock(trip["dep_time"]), "first_wait_min": minutes(chain.first_wait, 0),
                "first_line": short_line(first["line"]), "variant": route_variant(first["route"]),
                "from": self.stop_name(first["access"]), "boards": clock(first["board"]),
                "euclidean_distance_m": round(trip["euclidean_distance"]),
                "first_trip_of_its_tour": bool(tour_start),
                "earlier_trips_that_day": [{"modes": r.modes, "departure": clock(r.dep_time),
                                            "arrival": clock(r.dep_time + r.trav_time)}
                                           for r in earlier.itertuples()],
                "same_trip_elsewhere": same_route,
                "router_check": self.router_check(run, t),
                "shuttle": self.shuttle_access(run, t),
                "walk_whole_trip_min": minutes(self.settings.walk_time(trip["euclidean_distance"]), 0),
            })
        return cases

    def early_shuttle_legs(self, run):
        """Question 6: shuttle legs that start before the service begins, and waits above the maximum."""
        max_wait = self.settings.drt.get("maxWaitTime", 600.0)
        legs = run.shuttle
        early = legs[legs["dep_time"] < SERVICE_BEGIN]
        over = legs[legs["wait_time"] > max_wait]
        details = []
        for r in early.itertuples(index=False):
            trip = run.trip(r.trip_id)
            chain = run.chain(r.trip_id)
            rail = [l for l in chain.pt if l["egress"] in self.rail_ids] if chain else []
            details.append({"departure": clock(r.dep_time), "wait_s": round(r.wait_time),
                            "pickup": clock(r.dep_time + r.wait_time),
                            "pickup_s_after_service_begin": round(r.dep_time + r.wait_time - SERVICE_BEGIN),
                            "from": self.stop_by_link.get(r.start_link, "link not a shuttle stop"),
                            "to": self.stop_by_link.get(r.end_link, "link not a shuttle stop"),
                            "vehicle": r.vehicle_id,
                            "trip_main_mode": None if trip is None else trip["main_mode"],
                            "trip": None if trip is None else "%s -> %s" % (trip["start_activity_type"],
                                                                             trip["end_activity_type"]),
                            "trip_departure": None if trip is None else clock(trip["dep_time"]),
                            "rail_arrival_le_locle": clock(rail[-1]["board"] + rail[-1]["ride"]) if rail else None})
        persons = {self.base(p) for p in early["person"]}
        copies = []
        b0 = self.runs[self.args.b0]
        for sampled in sorted({self.sampled_trip(t) for t in early["trip_id"]}):
            example = next(t for t in early["trip_id"] if self.sampled_trip(t) == sampled)
            clones = self.clone_trip_ids(example)
            trip = run.trip(example)
            copies.append({"trip": "%s -> %s" % (trip["start_activity_type"], trip["end_activity_type"]),
                           "copies_with_shuttle_leg_before_09": sum(1 for t in early["trip_id"]
                                                                    if self.sampled_trip(t) == sampled),
                           "outcomes_" + run.name: dict(Counter(outcome(run, t) for t in clones)),
                           "departures_" + run.name: time_range([run.trip(t)["dep_time"] for t in clones
                                                                 if run.trip(t) is not None]),
                           "outcomes_" + b0.name: dict(Counter(outcome(b0, t) for t in clones))})
        return {"shuttle_legs": int(len(legs)), "legs_before_service_begin": int(len(early)),
                "sampled_persons_behind_them": len(persons), "persons_behind_them": int(early["person"].nunique()),
                "legs_with_wait_above_max": int(len(over)),
                "legs_with_wait_above_max_that_start_before_service": int((over["dep_time"] < SERVICE_BEGIN).sum()),
                "details": details, "all_copies_of_these_trips": copies}

    def drt_iterations(self, run):
        path = run.folder / ("drt_customer_stats_%s.csv" % SHUTTLE)
        if not path.is_file():
            return None
        stats = pd.read_csv(path, sep=";")
        max_wait = self.settings.drt.get("maxWaitTime", 600.0)
        above = stats[stats["wait_max"] > max_wait]
        runs_of = []
        for value, group in above.groupby((above["wait_max"] != above["wait_max"].shift()).cumsum()):
            runs_of.append({"iterations": [int(group["iteration"].min()), int(group["iteration"].max())],
                            "wait_max_s": int(group["wait_max"].iloc[0])})
        rejections = run.folder / ("output_drt_rejections_perTimeBin_%s.csv" % SHUTTLE)
        early_rejections = None
        if rejections.is_file():
            r = pd.read_csv(rejections, sep=";")
            early_rejections = int(r[r["timebin"].map(seconds) < SERVICE_BEGIN]["rejections"].sum())
        return {"iterations_with_wait_max_above_limit": int(len(above)), "of": int(stats["iteration"].max()),
                "wait_max_by_iteration_block": runs_of,
                "rejections_in_bins_before_09_last_iteration": early_rejections}

    def run(self):
        a, s = self.args, self.settings
        main = self.runs[a.main]
        group = self.group_342(main)
        result = {
            "sources": {"runs": str(a.runs), "main_run": a.main, "reference_with_rule": a.b0,
                        "reference_without_rule": a.reference, "shuttle_runs": a.shuttle_runs,
                        "timetable": "fahrplan_ohne_342_09_15.xml.gz", "line": LINE,
                        "former_342_definition": "boarding in lelocle_b0regel in [09:00, 15:00)"},
            "settings": {"access_radius_m": s.access_radius, "max_first_wait_min": None if s.max_first_wait is None
                         else s.max_first_wait / 60, "drt": s.drt, "router": {
                             "searchRadius_m": s.search_radius, "extensionRadius_m": s.extension_radius,
                             "directWalkFactor": s.direct_walk_factor, "eqasim_raptor": s.raptor},
                         "walk_speed_ms": s.walk_speed, "walk_beeline_factor": s.walk_beeline,
                         "mode_choice": s.dmc,
                         "choice_parameters": {k: s.choice.get(k) for k in (
                             "timeScale_min", "pt.betaWaitingTime_u_min", "pt.betaLineSwitch_u",
                             "pt.betaInVehicleTime_u_min", "pt.betaAccessEgressTime_u_min", "walk.alpha_u",
                             "walk.betaTravelTime_u_min", "walk.travelTimeExponent")}},
            "clone_ids": self.clone_check,
            "line_342_timetable_without_the_72_runs": line_342_gap(self.routes, self.stops),
            "rail_arrivals_le_locle_0800_0930": rail_arrivals(self.routes, self.stops, self.rail_ids,
                                                             8 * 3600, 9.5 * 3600),
            "former_342_trips": {"trips": len(self.former), "sampled_persons": len(self.bases),
                                 "sampled_trips": len({self.sampled_trip(t) for t in self.former})},
            "main_run": {
                "group_342_trips": len(group),
                "persons": len({main.trip(t)["person"] for t in group}),
                "sampled_persons": len({self.sampled_trip(t)[0] for t in group}),
                "sampled_trips": len({self.sampled_trip(t) for t in group}),
                "kinds": dict(Counter(self.kind(main, t) for t in group)),
                "342_boarding": dict(Counter(
                    "after 15:00" if min(main.chain(t).boards_342()) >= WINDOW[1] else
                    "before 09:00" if max(main.chain(t).boards_342()) < WINDOW[0] else "09-15 (run starts before 09)"
                    for t in group)),
                "chains": self.aggregate(main, group),
                "clone_outcomes": self.clone_outcomes(main, group),
                "same_trips_in_other_runs": self.other_runs(main, group),
                "first_wait_above_rule": self.first_wait_cases(main, group),
            },
            "fleets": {},
            "wait_overview_pt_trips_with_wait_ge_60_min": {},
        }
        main_group = set(group)
        for name in a.shuttle_runs:
            run = self.runs[name]
            g = self.group_342(run)
            result["fleets"][name] = {
                "group_342_trips": len(g), "same_trips_as_main_run": len(set(g) & main_group),
                "sampled_persons": len({self.sampled_trip(t)[0] for t in g}),
                "sampled_trips": len({self.sampled_trip(t) for t in g}),
                "kinds": dict(Counter(self.kind(run, t) for t in g)),
                "first_wait_above_rule": len([t for t in g if run.chain(t).first_wait > (s.max_first_wait or 3600)]),
                "travel_time_min": stats_min([run.trip(t)["trav_time"] for t in g]),
                "early_shuttle_legs": self.early_shuttle_legs(run),
                "drt_max_wait_by_iteration": self.drt_iterations(run),
            }
        result["late_bus_routes"] = {
            "network": artificial_links(a.network, a.package / "fahrplan_ohne_342_09_15.xml.gz"),
            "board_lateness_by_stop_" + a.main: {
                "%s %s" % (short_line(l), v): stop_lateness(main.pt, self.routes, l, v)
                for l, v in (("96-110-6-j26-1", "4.R"), ("96-110-6-j26-1", "3.H"), ("92-101-j26-1", "4.H"))},
            "stop_names": {}}
        for key, rows in result["late_bus_routes"]["board_lateness_by_stop_" + a.main].items():
            line = next(k for k in self.routes if short_line(k[0]) == key.split()[0]
                        and route_variant(k[1]) == key.split()[1])
            names = [self.stops[s[0]]["name"] for s in self.routes[line]["stops"]]
            result["late_bus_routes"]["stop_names"][key] = {r["stop"]: names[r["stop"] - 1] for r in rows or []}
        result["pt_lateness_against_timetable"] = {}
        result["first_wait_leak"] = {}
        vehicle_capacity, type_capacity = read_transit_capacity(a.transit_vehicles)
        result["refused_boardings"] = {"capacity_by_vehicle_type": type_capacity}
        for name, run in self.runs.items():
            print("waits and lateness: " + name, file=sys.stderr)
            result["wait_overview_pt_trips_with_wait_ge_60_min"][name] = pt_wait_overview(run)
            result["pt_lateness_against_timetable"][name] = lateness_summary(run.pt, run.routes)
            result["first_wait_leak"][name] = first_wait_leak(run, vehicle_capacity)[0]
            result["refused_boardings"][name] = left_behind(run, vehicle_capacity)
        return result

    def leak_requests(self, name):
        """Routing requests for RaptorCheck.java: the trips of run `name` whose planned route has no run within
        60 min of the agent's arrival at the first stop (first_wait_leak), at the executed departure. The label
        holds the class and the executed first PT leg (line, route variant, stop, wait). Pipe only, never save."""
        run = self.runs[name]
        _, cases = first_wait_leak(run)
        trips = read_csv(run.folder / "output_trips.csv.gz", TRIP_COLUMNS, lambda c: c["trip_id"].isin(set(cases)))
        lines = []
        for t in trips.itertuples(index=False):
            leg = run.chain(t.trip_id).pt[0]
            label = "%s | executed %s %s, %s, wait %.0f min" % (
                cases[t.trip_id], short_line(leg["line"]), route_variant(leg["route"]), self.stop_name(leg["access"]),
                leg["wait"] / 60)
            lines.append("%s;%s;%s;%s;%s;%.0f" % (label, t.start_x, t.start_y, t.end_x, t.end_y, seconds(t.dep_time)))
        return lines

    def router_requests(self):
        """Routing requests for RaptorCheck.java: every trip of the 342 group at its executed departure, and for
        each sampled trip with a long wait a sweep of departures every 15 min up to 15:20. One line per request:
        label;origin x;origin y;destination x;destination y;departure_s. The lines hold coordinates: pipe them
        into RaptorCheck.java, never save them."""
        run = self.runs[self.args.main]
        lines, swept = [], set()
        for t in sorted(self.group_342(run), key=lambda t: (self.kind(run, t), run.trip(t)["dep_time"])):
            trip, chain = run.trip(t), run.chain(t)
            label = "%s | %s->%s %.1f km | executed: %s" % (
                self.kind(run, t), trip["start_activity_type"], trip["end_activity_type"],
                trip["euclidean_distance"] / 1000, " > ".join("%s wait %.0f" % (short_line(l["line"]), l["wait"] / 60)
                                                              for l in chain.pt))
            coords = "%.1f;%.1f;%.1f;%.1f" % (trip["start_x"], trip["start_y"], trip["end_x"], trip["end_y"])
            lines.append("%s;%s;%.0f" % (label, coords, trip["dep_time"]))
            sampled = self.sampled_trip(t)
            if sampled not in swept and self.kind(run, t) in ("long first wait", "long transfer wait"):
                swept.add(sampled)
                departure = trip["dep_time"]
                while departure <= 15 * 3600 + 20 * 60:
                    lines.append("sweep | %s->%s %.1f km;%s;%.0f" % (trip["start_activity_type"],
                                                                    trip["end_activity_type"],
                                                                    trip["euclidean_distance"] / 1000, coords,
                                                                    departure))
                    departure += 900
        return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
    parser.add_argument("--package", type=Path, default=DEFAULT_PACKAGE,
                        help="Le Locle inputs: fahrplan_ohne_342_09_15.xml.gz, drt_halte.xml, bahnhof_ids.txt")
    parser.add_argument("--network", type=Path, default=DEFAULT_NETWORK, help="network of the runs")
    parser.add_argument("--transit-vehicles", type=Path, default=DEFAULT_TRANSIT_VEHICLES,
                        help="transit vehicles file of the runs (capacities)")
    parser.add_argument("--full-schedule", type=Path, default=DEFAULT_FULL_SCHEDULE,
                        help="transit schedule of the reference runs (with all runs of line 342)")
    parser.add_argument("--parameters", type=Path, default=DEFAULT_PARAMETERS,
                        help="mode-choice parameter file of the runs (modeParametersPath)")
    parser.add_argument("--main", default="lelocle_f8")
    parser.add_argument("--shuttle-runs", nargs="+", default=["lelocle_f4", "lelocle_f6", "lelocle_f8", "lelocle_f10"])
    parser.add_argument("--b0", default="lelocle_b0regel")
    parser.add_argument("--reference", default="reference")
    parser.add_argument("--out", type=Path, help="JSON output file; stdout if not given")
    parser.add_argument("--router-requests", action="store_true",
                        help="print routing requests for RaptorCheck.java to stdout instead (pipe only, never save)")
    parser.add_argument("--leak-requests", metavar="RUN",
                        help="print routing requests for RaptorCheck.java for the long first waits of RUN whose "
                             "planned route has no run within 60 min (pipe only, never save)")
    parser.add_argument("--summarize-leak-router", action="store_true",
                        help="read RaptorCheck.java output for --leak-requests from stdin and print counts per class")
    args = parser.parse_args()
    if args.main not in args.shuttle_runs:
        parser.error("--main must be one of --shuttle-runs")
    if args.summarize_leak_router:
        print(json.dumps(summarize_leak_router(sys.stdin.read().splitlines()), indent=1, ensure_ascii=False))
        return
    if args.leak_requests:
        args.shuttle_runs = [args.main]
        print("\n".join(Analysis(args).leak_requests(args.leak_requests)))
        return
    if args.router_requests:
        args.shuttle_runs = [args.main]
        print("\n".join(Analysis(args).router_requests()))
        return
    result = Analysis(args).run()
    text = json.dumps(result, indent=1, ensure_ascii=False,
                      default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
        print("written: " + str(args.out), file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
