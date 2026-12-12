"""Shared definitions and readers for the analysis of the combined shuttle runs.

Used by measures.py, winners_losers.py and costs.py (decisions 9, 10, 11 and 16 in
docs/consolidation_nelli_hatim.md). Nothing here writes files.

Service map. Each shuttle service is described once: its DRT mode, its feeder mode (shuttle + train),
the promised maximum wait, its stops file, the walking limit to a stop and how its study area is
defined. Two presets:
- "combined": the combined runs (services edl and lelocle, modes shuttle_edl, shuttle_edl_feeder,
  shuttle_lelocle, shuttle_lelocle_feeder);
- "old": the separate runs of 10 and 11 December (Entre-deux-Lacs: shuttle, shuttle_feeder;
  Le Locle: le_locle_shuttle, le_locle_shuttle_pt).
Any field can be changed on the command line, e.g. --set lelocle.stops=/path/to/stops.xml, or the whole
map can come from a JSON file (--service-map).

Person ids. The trips and legs files carry person and trip ids. Hatim approved (11 December) using them
inside the analysis to match trips between runs. They are only used as join keys here and never
written to any output.
"""

import argparse
import dataclasses
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.dirname(HERE)                        # abmt-2026/assignment3_analysis
PROJECT = os.path.dirname(os.path.dirname(ANALYSIS))    # ~/projects/AgentBased
SCENARIO = os.path.join(PROJECT, "scenario_inputs")
if ANALYSIS not in sys.path:
    sys.path.insert(0, ANALYSIS)

LINE_342 = "92-342-j26-1"
WINDOW_342 = (9 * 3600.0, 15 * 3600.0)     # removed runs: first departure 09:00 <= t < 15:00
SETTLED = (41, 60)                         # iterations averaged for the shuttle statistics (decision 11)
EDL_SETTLEMENTS = ["Le Landeron", "Cressier NE", "Cornaux", "Lignières", "Wavre", "Thielle", "Enges"]
EDL_STOPS = os.path.join(ANALYSIS, "results", "shuttle_inputs", "shuttle_stops.csv")
LELOCLE_STOPS = os.path.join(ANALYSIS, "results", "le_locle_piora", "inputs", "drt_halte.xml")
UNAFFECTED_M = 5000.0      # persons with no trip end within this distance of any shuttle stop are "unaffected"
NOT_TRAVEL = {"truck", "outside"}   # main modes that are freight or leave the model area; never classified
TRIP_COLUMNS = ["person", "trip_number", "trip_id", "dep_time", "trav_time", "wait_time", "traveled_distance",
                "main_mode", "modes", "start_activity_type", "end_activity_type",
                "start_x", "start_y", "end_x", "end_y"]


@dataclass(frozen=True)
class Service:
    key: str                 # edl, lelocle
    label: str               # name in tables
    drt_mode: str            # DRT mode: shuttle-only trips and the shuttle legs of feeder trips
    feeder_mode: str         # main mode of shuttle + train trips
    max_wait_min: float      # promised maximum wait (DRT maxWaitTime)
    stops: str               # stops file: shuttle_stops.csv (x, y columns) or a DRT stops XML
    access_radius_m: float   # straight-line walking limit to a stop
    area: str                # "settlements": EDL study area of stop_coverage.py; "stops": homes within the radius
    service_window: tuple    # (first, last) time a request can be made, seconds after midnight
    removed_line: Optional[str] = None       # PT line whose runs the shuttle replaces
    removed_window: Optional[tuple] = None   # (start, end) in seconds after midnight

    @property
    def modes(self):
        return (self.drt_mode, self.feeder_mode)


def _services(edl_modes, lelocle_modes):
    return {
        "edl": Service("edl", "Entre-deux-Lacs", edl_modes[0], edl_modes[1], 15.0, EDL_STOPS, 550.0, "settlements",
                       (5 * 3600.0, 24.5 * 3600.0)),
        "lelocle": Service("lelocle", "Le Locle", lelocle_modes[0], lelocle_modes[1], 10.0, LELOCLE_STOPS, 500.0,
                           "stops", (9 * 3600.0, 15 * 3600.0), LINE_342, WINDOW_342),
    }


PRESETS = {
    "combined": _services(("shuttle_edl", "shuttle_edl_feeder"), ("shuttle_lelocle", "shuttle_lelocle_feeder")),
    "old": _services(("shuttle", "shuttle_feeder"), ("le_locle_shuttle", "le_locle_shuttle_pt")),
}


# ---------------------------------------------------------------------------------------------- command line

def add_common_args(ap, runs=True):
    """Arguments shared by the three scripts: runs, services and output folder."""
    if runs:
        ap.add_argument("--reference", required=True, help="run folder of the reference run (no shuttle)")
        ap.add_argument("--runs", nargs="+", required=True, help="run folders of the shuttle runs")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="combined",
                    help="service map: 'combined' (default) or 'old' (mode names of the runs of 10-11 December)")
    ap.add_argument("--services", nargs="+", help="services to evaluate (default: all of the map)")
    ap.add_argument("--service-map", help="JSON file with the whole service map instead of a preset "
                                          "(a list of objects with the fields of common.Service)")
    ap.add_argument("--set", action="append", default=[], metavar="SERVICE.FIELD=VALUE",
                    help="change one field of the service map, e.g. --set lelocle.stops=path/stops.xml")
    ap.add_argument("--scenario", default=SCENARIO, help="scenario copy (baseline activities, schedule, network)")
    ap.add_argument("--out", required=True, help="output folder")


def service_map(args):
    """(services to evaluate, whole map), from the preset or --service-map, with --set applied.

    The whole map is used for the control group of the noise band: persons near any shuttle are excluded
    from it, also when only one service is evaluated."""
    if args.service_map:
        with open(args.service_map, encoding="utf-8") as f:
            services = {}
            for s in json.load(f):
                for name in ("removed_window", "service_window"):
                    if s.get(name) is not None:
                        s[name] = tuple(s[name])
                services[s["key"]] = Service(**s)
    else:
        services = dict(PRESETS[args.preset])
    for item in args.set:
        target, value = item.split("=", 1)
        key, name = target.split(".", 1)
        field = {f.name: f for f in dataclasses.fields(Service)}[name]
        if field.type in (float, "float"):
            value = float(value)
        elif name in ("removed_window", "service_window"):
            value = tuple(float(v) for v in value.split(","))
        services[key] = dataclasses.replace(services[key], **{name: value})
    selected = services
    if args.services:
        missing = set(args.services) - set(services)
        if missing:
            raise SystemExit(f"services not in the map: {sorted(missing)}")
        selected = {k: services[k] for k in args.services}
    return selected, services


def run_name(path):
    return os.path.basename(os.path.normpath(path))


# ---------------------------------------------------------------------------------------------- readers

def to_seconds(values):
    """'HH:MM:SS' strings (hours may exceed 24) to seconds, vectorised."""
    parts = pd.Series(values, copy=False).astype(str).str.split(":", expand=True).astype(float)
    return (parts[0] * 3600.0 + parts[1] * 60.0 + parts[2]).to_numpy()


def config_value(run_dir, module, param):
    """A parameter of output_config.xml, or None."""
    path = os.path.join(run_dir, "output_config.xml")
    if not os.path.exists(path):
        return None
    root = ET.parse(path).getroot()
    for m in root.iter("module"):
        if m.get("name") == module:
            for p in m.iter("param"):
                if p.get("name") == param:
                    return p.get("value")
    return None


def sample_scale(run_dir):
    """1 / eqasim sampleSize (1 for cloned runs, 10 for 10% runs)."""
    value = config_value(run_dir, "eqasim", "sampleSize")
    return 1.0 / float(value) if value else 1.0


def read_trips(run_dir, columns=TRIP_COLUMNS):
    """output_trips.csv.gz with times in seconds. 'person' and 'trip_id' stay internal (join keys only)."""
    t = pd.read_csv(os.path.join(run_dir, "output_trips.csv.gz"), sep=";", usecols=columns,
                    dtype={"person": str, "trip_id": str})
    for c in ("dep_time", "trav_time", "wait_time"):
        if c in t:
            t[c] = to_seconds(t[c])
    for c in ("main_mode", "modes", "start_activity_type", "end_activity_type"):
        if c in t:
            t[c] = t[c].astype("category")
    return t


def read_legs(run_dir, columns, keep=None, chunksize=500_000):
    """output_legs.csv.gz, only the given columns, filtered chunk by chunk by keep(chunk) -> bool mask."""
    parts = []
    for chunk in pd.read_csv(os.path.join(run_dir, "output_legs.csv.gz"), sep=";", usecols=columns,
                             dtype={"person": str, "trip_id": str, "transit_line": str}, chunksize=chunksize):
        parts.append(chunk[keep(chunk)] if keep else chunk)
    legs = pd.concat(parts, ignore_index=True)
    for c in ("dep_time", "trav_time", "wait_time"):
        if c in legs:
            legs[c] = to_seconds(legs[c])
    return legs


def line_legs(run_dir, line):
    """Legs of one PT line, with the boarding time (departure + wait) and the transit vehicle (= the run)."""
    legs = read_legs(run_dir, ["trip_id", "dep_time", "trav_time", "wait_time", "distance", "transit_line",
                               "vehicle_id"], keep=lambda c: c.transit_line == line)
    legs["boarding"] = legs.dep_time + legs.wait_time
    return legs


# ---------------------------------------------------------------------------------------------- schedules

def reference_schedule(ref_dir, scenario):
    """The reference run's output_transitSchedule.xml.gz, else the scenario's input schedule."""
    for path in (os.path.join(ref_dir, "output_transitSchedule.xml.gz"),
                 os.path.join(scenario, "neuchatel_transit_schedule.xml.gz")):
        if os.path.exists(path):
            return path
    raise SystemExit(f"no transit schedule for {ref_dir}")


def line_routes(path, line):
    """Routes of one line: links, offset of the last stop (s) and departures (id, time in s, transit vehicle)."""
    routes = []
    with gzip.open(path, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != "transitLine":
                continue
            if el.get("id") == line:
                for rt in el.iter("transitRoute"):
                    stops = list(rt.find("routeProfile").iter("stop"))
                    end = stops[-1].get("arrivalOffset") or stops[-1].get("departureOffset")
                    routes.append(dict(route=rt.get("id"), mode=rt.findtext("transportMode"),
                                       links=[l.get("refId") for l in rt.find("route").iter("link")],
                                       duration_s=float(to_seconds([end])[0]),
                                       departures=[(d.get("id"), float(to_seconds([d.get("departureTime")])[0]),
                                                    d.get("vehicleRefId"))
                                                   for d in rt.find("departures").iter("departure")]))
            el.clear()
    if not routes:
        raise SystemExit(f"line {line} not in {path}")
    return routes


def link_lengths(path, wanted):
    lengths = {}
    with gzip.open(path, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag == "link":
                if el.get("id") in wanted:
                    lengths[el.get("id")] = float(el.get("length"))
                el.clear()
    missing = wanted - set(lengths)
    if missing:
        raise SystemExit(f"{len(missing)} route links not in the network {path}")
    return lengths


def removed_departures(service, schedule, routes=None):
    """The removed runs (decision 10, used by costs.py and for 'lost their bus'): departures of the removed line
    whose first departure lies in the window (start <= t < end). One row per run: route, departure, time_s,
    vehicle (each departure has its own transit vehicle)."""
    routes = routes or line_routes(schedule, service.removed_line)
    start, end = service.removed_window
    rows = [dict(route=r["route"], departure=d, time_s=t, vehicle=v)
            for r in routes for d, t, v in r["departures"] if start <= t < end]
    return pd.DataFrame(rows, columns=["route", "departure", "time_s", "vehicle"])


def drt_file(run_dir, pattern, mode):
    path = os.path.join(run_dir, pattern.format(mode=mode))
    return pd.read_csv(path, sep=";") if os.path.exists(path) else None


def read_stops(path):
    """Stops as a DataFrame with id, x, y: shuttle_stops.csv or a MATSim stops XML (stopFacility)."""
    if path.endswith(".csv"):
        s = pd.read_csv(path)
        return s[["id", "x", "y"]].copy()
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        rows = [dict(id=e.get("id"), x=float(e.get("x")), y=float(e.get("y")))
                for e in ET.parse(f).getroot().iter("stopFacility")]
    if not rows:
        raise SystemExit(f"no stops in {path}")
    return pd.DataFrame(rows)


def min_distance(px, py, qx, qy):
    """Straight-line distance from each point p to the nearest point q (chunked, no scipy)."""
    px, py, qx, qy = map(np.asarray, (px, py, qx, qy))
    out = np.full(len(px), np.inf)
    if len(qx) == 0:
        return out
    for start in range(0, len(px), 20_000):
        d = np.hypot(px[start:start + 20_000, None] - qx[None, :], py[start:start + 20_000, None] - qy[None, :])
        out[start:start + 20_000] = d.min(axis=1)
    return out


# ---------------------------------------------------------------------------------------------- study areas

_STUDY = {}


def baseline_study_area(scenario):
    """Homes of the baseline 10% sample (first activity, type home, inside the canton) with their settlement,
    and the Entre-deux-Lacs study area, exactly as stop_coverage.load_study_area builds them."""
    if scenario not in _STUDY:
        import stop_coverage as sc
        _STUDY[scenario] = sc.load_study_area(scenario, EDL_SETTLEMENTS)
    return _STUDY[scenario]


def residents(service, scenario):
    """Model residents of a service (decision 8 of 12 December, one rule for both areas): baseline homes x 10
    (the 10% sample) within the service's walking distance (access radius, straight line) of one of its
    stops: 550 m in Entre-deux-Lacs, 500 m in Le Locle.

    For Entre-deux-Lacs the study area of the calibration (seven villages plus smaller settlements within 1 km,
    stop_coverage.py: 8,390 residents, docs/shuttle_calibration.md) is given once as a note; it is no longer
    the basis.
    Returns a dict with the counts and the residents' home coordinates (for matching run persons).
    """
    import service_quality as sq
    st = baseline_study_area(scenario)
    stops = read_stops(service.stops)
    homes = st["homes"]
    near = min_distance(homes.x.values, homes.y.values, stops.x.values, stops.y.values) <= service.access_radius_m
    area = homes[near]
    out = dict(service=service.key, residents=len(area) * sq.SCALE, access_radius_m=service.access_radius_m,
               stops=len(stops),
               definition=f"homes within {service.access_radius_m:.0f} m (straight line) of a shuttle stop")
    if service.area == "settlements":
        out["note_calibration_study_area_residents"] = len(st["area_homes"]) * sq.SCALE
    out["homes"] = pd.DataFrame({"x": area.x.values, "y": area.y.values})
    return out


def home_keys(x, y):
    """Coordinates rounded to 0.1 m, as one hashable key per point."""
    return pd.Index(np.round(np.asarray(x) * 10).astype(np.int64) * 100_000_000 + np.round(np.asarray(y) * 10)
                    .astype(np.int64))


def person_homes(trips):
    """Per person: home coordinates, from the first trip if it starts at home (activity 1, as for residents)."""
    first = trips[(trips.trip_number == 1) & (trips.start_activity_type == "home")]
    return first[["person", "start_x", "start_y"]].rename(columns={"start_x": "x", "start_y": "y"})


def resident_persons(trips, area):
    """Persons of a run whose home is one of the area's homes (same coordinates as in the baseline)."""
    homes = person_homes(trips)
    inside = home_keys(homes.x, homes.y).isin(home_keys(area["homes"].x, area["homes"].y))
    return set(homes.person[inside])


def unaffected_persons(trips, services, removed_trip_ids=()):
    """Persons none of whose trip ends lies within UNAFFECTED_M of a stop of any service, who make no trip on
    a removed line and no freight / outside trip: the control group for the noise band."""
    stops = pd.concat([read_stops(s.stops) for s in services.values()], ignore_index=True)
    d = np.minimum(min_distance(trips.start_x.values, trips.start_y.values, stops.x.values, stops.y.values),
                   min_distance(trips.end_x.values, trips.end_y.values, stops.x.values, stops.y.values))
    near = pd.Series(d < UNAFFECTED_M, index=trips.index)
    bad = near | trips.main_mode.isin(NOT_TRAVEL).to_numpy() | trips.trip_id.isin(set(removed_trip_ids)).to_numpy()
    excluded = set(trips.person[bad.to_numpy()])
    return set(trips.person) - excluded


def removed_line_legs(ref_dir, service, schedule):
    """All legs of the removed line in the reference, flagged (decision 6 of 12 December):
    removed_run: the leg rides one of the removed runs (its transit vehicle is one of theirs): the
        'lost their bus' group is the trips with such a leg;
    in_window: boarding between the window's start and end (the earlier definition, for comparison)."""
    legs = line_legs(ref_dir, service.removed_line)
    runs = removed_departures(service, schedule)
    if runs.vehicle.isna().any() or runs.vehicle.duplicated().any():
        raise SystemExit(f"{schedule}: removed runs without a vehicle of their own; cannot match legs to runs")
    known = legs.vehicle_id.isin(set(v for r in line_routes(schedule, service.removed_line)
                                     for _, _, v in r["departures"]))
    if not known.all():
        raise SystemExit(f"{int((~known).sum())} of {len(legs)} legs of line {service.removed_line} in {ref_dir} ride a "
                         f"vehicle that is not in {schedule}: not the reference's schedule? Pass the right one with "
                         "--reference-schedule.")
    start, end = service.removed_window
    legs["removed_run"] = legs.vehicle_id.isin(set(runs.vehicle))
    legs["in_window"] = (legs.boarding >= start) & (legs.boarding < end)
    return legs


def group_definitions(legs):
    """Trips of the 'lost their bus' group by removed run against the earlier boarding-time definition."""
    by_run, by_time = set(legs.trip_id[legs.removed_run]), set(legs.trip_id[legs.in_window])
    return dict(trips_by_removed_run=len(by_run), trips_by_boarding_time=len(by_time), trips_in_both=len(by_run & by_time),
                trips_only_by_removed_run=len(by_run - by_time), trips_only_by_boarding_time=len(by_time - by_run))


# ---------------------------------------------------------------------------------------------- completed trips

def trip_counts(ref, run):
    """Completed trips per person in the reference and the run (all persons of either run).

    Activity chains are fixed in these runs (the mode choice changes modes only), so a person completes fewer
    trips only if the agent is aborted (stuckAndAbort): stuck in traffic or at a stop until the end of the
    simulation, or after a rejected shuttle request. In the runs before 12 December every rejection aborted its
    agent; since decisions 1b/1c a rejection gets a substitute trip and aborts the agent only if no route is
    found (outcome 'aborted' in shuttle_substitutes.csv)."""
    persons = pd.Index(sorted(set(ref.person) | set(run.person)))
    return pd.DataFrame({"ref": ref.groupby("person").size().reindex(persons, fill_value=0),
                         "run": run.groupby("person").size().reindex(persons, fill_value=0)})


def first_missing(complete, done):
    """For persons cut short in one run: their first trip not completed there, looked up in the run where it
    was completed. complete: trips of that other run; done: completed trips per cut-short person."""
    t = complete[complete.person.isin(done.index)]
    return t[t.trip_number == t.person.map(done) + 1]


def near_service(trips, service, stops=None):
    """Trips with an end within the service's access radius that depart within its service window: the trips
    that could have been shuttle trips."""
    stops = read_stops(service.stops) if stops is None else stops
    d = np.minimum(min_distance(trips.start_x, trips.start_y, stops.x, stops.y),
                   min_distance(trips.end_x, trips.end_y, stops.x, stops.y))
    start, end = service.service_window
    return (d <= service.access_radius_m) & (trips.dep_time.to_numpy() >= start) & (trips.dep_time.to_numpy() <= end)


def read_event_summary(run_dir):
    """event_summary.csv of a run (written by the job scripts): stuckAndAbort events by leg mode and hour.

    Accepted layout: one row per (leg mode, hour) with a count; column names are matched loosely
    (event type: type/event_type/event; leg mode: leg_mode/legmode/mode; hour: hour; count: count/events/n).
    Rows of other event types are dropped if a type column exists. Returns columns leg_mode, hour, count, or
    None if the file is missing."""
    path = os.path.join(run_dir, "event_summary.csv")
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, sep=None, engine="python")
    cols = {c.lower().replace(" ", "_"): c for c in df.columns}
    pick = lambda *names: next((cols[n] for n in names if n in cols), None)
    type_col, mode_col = pick("type", "event_type", "event"), pick("leg_mode", "legmode", "mode")
    hour_col, count_col = pick("hour", "hour_of_day"), pick("count", "events", "n", "number")
    if mode_col is None or count_col is None:
        raise SystemExit(f"{path}: need a leg-mode and a count column, found {list(df.columns)}")
    if type_col is not None:
        df = df[df[type_col].astype(str).str.lower().str.contains("stuck")]
    out = pd.DataFrame({"leg_mode": df[mode_col].astype(str),
                        "hour": df[hour_col].astype(float) if hour_col else np.nan,
                        "count": df[count_col].astype(float)})
    return out


# ---------------------------------------------------------------------------------------------- substitute trips

def substitute_trips(run_dir, services):
    """Substitute trips after a rejected shuttle request (decisions 1b/1c of 12 December), from the run's legs.

    At a rejection the rest of the trip is routed again from the pickup stop with the PT router (walking where
    nothing is better), and the agent continues its day. Such a trip keeps the shuttle as its main mode and has
    exactly one leg with the DRT mode of distance 0 (start link = end link, travel time = time until the
    rejection), followed by walk / pt legs. Rule: substitute trip = a trip with a DRT-mode leg of distance 0.
    Real shuttle rides always have a distance (old runs: at least 36 m).

    Returns one row per substitute trip: trip_id (internal), service (key), substitute ('pt' if a pt leg follows
    the rejected leg, else 'walk'). Empty in runs without substitutes (all runs before 12 December)."""
    drt = {s.drt_mode: k for k, s in services.items()}
    cols = ["trip_id", "mode", "distance"]
    zero = read_legs(run_dir, cols, keep=lambda c: c["mode"].isin(list(drt)) & (c.distance == 0))
    if zero.empty:
        return pd.DataFrame(columns=["trip_id", "service", "substitute"])
    ids = set(zero.trip_id)
    legs = read_legs(run_dir, cols, keep=lambda c: c.trip_id.isin(ids))   # file order = leg order within a trip
    rows = []
    for trip, g in legs.groupby("trip_id", sort=False):
        modes, dist = g["mode"].tolist(), g.distance.tolist()
        at = next(i for i, (m, d) in enumerate(zip(modes, dist)) if m in drt and d == 0)
        rows.append(dict(trip_id=trip, service=drt[modes[at]],
                         substitute="pt" if "pt" in modes[at + 1:] else "walk"))
    return pd.DataFrame(rows)


def _read_counts(run_dir, name):
    path = os.path.join(run_dir, name)
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, sep=None, engine="python")
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def read_shuttle_substitutes(run_dir):
    """shuttle_substitutes.csv of a run (decisions 1b/1c): per iteration, rejected requests by DRT mode, trip
    mode and outcome (pt | walk | aborted) with the number of travellers. None if the file is missing (runs
    before 12 December)."""
    df = _read_counts(run_dir, "shuttle_substitutes.csv")
    if df is None:
        return None
    need = {"iteration", "drt_mode", "trip_mode", "outcome", "travellers"}
    if not need <= set(df.columns):
        raise SystemExit(f"{run_dir}/shuttle_substitutes.csv: need columns {sorted(need)}, found {list(df.columns)}")
    df["outcome"] = df.outcome.astype(str).str.strip().str.lower()
    return df


def read_wait_rule_check(run_dir):
    """wait_rule_check.csv of a run (decision 5): per iteration, plans checked against the waiting rule before
    the mobsim, plans and trips breaking it, sent to mode choice, fixed, still breaking, no feasible choice.
    None if the file is missing (runs before 12 December)."""
    df = _read_counts(run_dir, "wait_rule_check.csv")
    if df is not None and "iteration" not in df.columns:
        raise SystemExit(f"{run_dir}/wait_rule_check.csv: no iteration column, found {list(df.columns)}")
    return df


# ---------------------------------------------------------------------------------------------- noise

def sum_noise_band(changes, n, draws=4000, seed=518745, level=0.95):
    """Band of the sum of n per-person changes drawn from the unaffected persons (bootstrap with replacement)."""
    changes = np.asarray(changes, dtype=float)
    rng = np.random.default_rng(seed)
    nonzero = changes[changes != 0]
    p_nonzero = len(nonzero) / len(changes)
    # Draw the number of persons with a change, then their changes: same result as drawing n persons, faster.
    k = rng.binomial(n, p_nonzero, size=draws)
    sums = np.array([rng.choice(nonzero, size=i).sum() if i else 0.0 for i in k]) if len(nonzero) else np.zeros(draws)
    lo, hi = np.percentile(sums, [50 * (1 - level), 100 - 50 * (1 - level)])
    return float(lo), float(hi)


def mean_sd(values):
    values = pd.Series(values, dtype=float)
    return float(values.mean()), float(values.std(ddof=1)) if len(values) > 1 else float("nan")


def fmt(x, digits=1):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    return f"{x:,.{digits}f}"
