"""Screening: which bus line and time window in Le Locle could an on-demand shuttle replace?

Follows Nelli's question of 13 December (docs/nelli_aenderungsvorschlaege.md, item 3): line 342 from
09:00 to 15:00 was chosen by hand, and the combined runs show a cost saving but no improvement for its
riders. This script ranks all (bus line, time window) candidates in Le Locle from the reference run
alone, without a new simulation. It is a pre-selection; only a run shows what travellers do.

Inputs (agreed files only): the reference run's output_trips.csv.gz, output_legs.csv.gz and
output_transitSchedule.xml.gz, and the input network for the route lengths. With --run, the trips of a
shuttle run are matched to the reference by person and trip number to check the indicators on the case
that was simulated. Person and trip ids stay inside the script; it writes counts, shares and means only,
and no mean for a group of fewer than 3 trips.

Definitions
- Run of a line: one departure of the timetable. A leg rides the run of its transit vehicle (every
  departure has its own vehicle). A run belongs to the hour (or window) of its first departure, as in
  combined/common.py (removed_departures).
- Candidate lines: bus lines with at least --min-share (0.9) of their stops in Le Locle (stop name
  starts with "Le Locle"): the town lines. The other bus lines that serve Le Locle are listed once, for
  context; a town shuttle cannot replace a line that runs on to other places. With --all-bus-lines the
  candidates are all bus lines of the schedule with at least --min-runs runs a day (the whole canton);
  the tables then show the windows 09-15 and all day only, sorted by the net saving per trip.
- Area of a line: the most frequent place in its stop names (the part before the comma), with its share
  of the line's stops. On board = passenger-km / bus-km (legs' distance over the runs' route length).
- Affected trips of a window: reference trips with a leg on one of the window's runs.
- Bus cost saved: bus-km of the window's runs (length of each run's network route) x CHF per bus-km
  (combined/bus_cost_rate.json: central and low rate).
- Shuttle cost: --vehicles x (window hours + 0.25 h) x CHF 60 per vehicle-hour (professional drivers),
  the rule of combined/costs.py for Le Locle (2 vehicles, 6.25 h for the 6-hour window).
- Net saving per affected trip: (bus cost saved - shuttle cost) / affected trips. The higher, the more
  money a window frees per traveller who loses a bus.
- Indicators per affected trip:
  - only this line: the trip has no leg on another PT line;
  - with train / with another bus line: the trip also has such a leg (a chain);
  - both ends near the line: origin and destination within --radius-m (500 m, straight line) of a stop
    the line serves, so a shuttle on these stops could carry the whole trip;
  - short ride: the stops of the leg are at most --walk-m (750 m, straight line) apart;
  - other line within N min: another line (bus or train, any run) leaves a stop within --near-m
    (300 m) of the boarding stop for a stop within --near-m of the alighting stop, at most N minutes
    after the reference boarding (and not more than 2 minutes before it). A trip with two legs on the
    line takes the worse leg.
"""
import argparse
import collections
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "combined"))
import common as cm  # noqa: E402

BLOCKS = [("05-07", 5, 7), ("07-09", 7, 9), ("09-12", 9, 12), ("12-15", 12, 15), ("09-15", 9, 15),
          ("15-19", 15, 19), ("19-end", 19, 30), ("all day", 0, 30)]
MIN_GROUP = 3
BAND_S = 120.0


def read_schedule(path):
    """Stops (id -> name, x, y) and every route with its stop sequence, links and departures."""
    stops, routes = {}, []
    with gzip.open(path, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag == "stopFacility":
                stops[el.get("id")] = (el.get("name") or "", float(el.get("x")), float(el.get("y")))
            elif el.tag == "transitLine":
                for rt in el.iter("transitRoute"):
                    seq = [(s.get("refId"), float(cm.to_seconds([s.get("departureOffset") or s.get("arrivalOffset")])[0]))
                           for s in rt.find("routeProfile").iter("stop")]
                    deps = [(d.get("id"), float(cm.to_seconds([d.get("departureTime")])[0]), d.get("vehicleRefId"))
                            for d in rt.find("departures").iter("departure")]
                    routes.append(dict(line=el.get("id"), name=el.get("name") or el.get("id"), route=rt.get("id"),
                                       mode=rt.findtext("transportMode"), stops=seq,
                                       links=[l.get("refId") for l in rt.find("route").iter("link")],
                                       departures=deps))
                el.clear()
    return stops, routes


def table(df, digits=1):
    """A DataFrame as a markdown table."""
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else f"{v:.{digits}f}"
        return str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False))


def share(mask):
    return 100.0 * float(np.mean(mask)) if len(mask) else np.nan


def mean_or_nan(values):
    return float(np.mean(values)) if len(values) >= MIN_GROUP else np.nan


class Alternatives:
    """Departures of other lines between two stop neighbourhoods."""

    def __init__(self, stops, routes, near_m):
        self.routes = routes
        ids = list(stops)
        xy = np.array([[stops[s][1], stops[s][2]] for s in ids])
        self.ids, self.xy, self.pos, self.near_m = ids, xy, {s: i for i, s in enumerate(ids)}, near_m
        self.by_stop = collections.defaultdict(list)      # stop -> [(route index, position)]
        for r, rt in enumerate(routes):
            for p, (s, _) in enumerate(rt["stops"]):
                self.by_stop[s].append((r, p))
        self.cache = {}

    def near(self, stop):
        d = np.hypot(*(self.xy - self.xy[self.pos[stop]]).T)
        return [self.ids[i] for i in np.flatnonzero(d <= self.near_m)]

    def times(self, a, e, line):
        """Sorted departure times (s) at a stop near a of runs of other lines that later serve a stop near e,
        and the name of each run's line."""
        key = (a, e, line)
        if key not in self.cache:
            ends = set(self.near(e))
            out = []
            first = {}                                       # route -> first position near a
            for s in self.near(a):
                for r, p in self.by_stop[s]:
                    if self.routes[r]["line"] != line:
                        first[r] = min(p, first.get(r, p))
            for r, p in first.items():
                rt = self.routes[r]
                if any(s in ends for s, _ in rt["stops"][p + 1:]):
                    out += [(t + rt["stops"][p][1], rt["name"]) for _, t, _ in rt["departures"]]
            out.sort()
            self.cache[key] = (np.array([t for t, _ in out]), [n for _, n in out])
        return self.cache[key]

    def wait(self, a, e, line, boarding):
        """Seconds from the reference boarding to the next such departure (not more than 2 min earlier) and its
        line; (inf, "") if none."""
        t, names = self.times(a, e, line)
        i = np.searchsorted(t, boarding - 120.0)
        return (float(max(t[i] - boarding, 0.0)), names[i]) if i < len(t) else (np.inf, "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reference", required=True, help="run folder of the reference run")
    ap.add_argument("--run", help="a shuttle run folder, to check the indicators on the simulated case")
    ap.add_argument("--check-line", default="342", help="line name of the simulated case (default 342)")
    ap.add_argument("--check-window", default="9,15", help="window of the simulated case in hours (default 9,15)")
    ap.add_argument("--scenario", default=cm.SCENARIO)
    ap.add_argument("--place", default="Le Locle", help="stop names of the town start with this")
    ap.add_argument("--min-share", type=float, default=0.9, help="candidate lines: share of stops in the town")
    ap.add_argument("--all-bus-lines", action="store_true", help="screen every bus line, not only the town's")
    ap.add_argument("--min-runs", type=int, default=10, help="with --all-bus-lines: runs a day at least")
    ap.add_argument("--radius-m", type=float, default=500.0)
    ap.add_argument("--walk-m", type=float, default=750.0)
    ap.add_argument("--near-m", type=float, default=300.0)
    ap.add_argument("--vehicles", type=int, default=2, help="shuttle vehicles for the cost comparison")
    ap.add_argument("--chf-per-vehicle-hour", type=float, default=60.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    with open(os.path.join(cm.HERE, "bus_cost_rate.json"), encoding="utf-8") as f:
        rate = json.load(f)
    chf_km, chf_km_low = float(rate["chf_per_bus_km"]), float(rate["range_chf_per_bus_km"][0])

    stops, routes = read_schedule(cm.reference_schedule(args.reference, args.scenario))
    town = {s for s, (n, _, _) in stops.items() if n.startswith(args.place)}
    line_mode, line_name, line_stops = {}, {}, collections.defaultdict(set)
    for rt in routes:
        line_mode[rt["line"]], line_name[rt["line"]] = rt["mode"], rt["name"]
        line_stops[rt["line"]] |= {s for s, _ in rt["stops"]}
    n_runs = collections.Counter()
    for rt in routes:
        n_runs[rt["line"]] += len(rt["departures"])
    name_count = collections.Counter(line_name.values())
    for l in line_name:                                    # two lines of one name: add the id
        if name_count[line_name[l]] > 1:
            line_name[l] = f"{line_name[l]} ({l})"
    if args.all_bus_lines:
        serving = [l for l in line_stops if line_mode[l] == "bus" and n_runs[l] >= args.min_runs]
        candidates = sorted(serving)
    else:
        serving = [l for l in line_stops if line_mode[l] == "bus" and line_stops[l] & town]
        candidates = sorted(l for l in serving if len(line_stops[l] & town) / len(line_stops[l]) >= args.min_share)

    def area(l):
        places = collections.Counter(stops[s][0].split(",")[0].strip() for s in line_stops[l])
        place, n = places.most_common(1)[0]
        return f"{place} ({100.0 * n / len(line_stops[l]):.0f}%)"

    lengths = cm.link_lengths(os.path.join(args.scenario, "neuchatel_network.xml.gz"),
                              {l for rt in routes if rt["line"] in serving for l in rt["links"]})
    runs = pd.DataFrame([dict(line=rt["line"], vehicle=v, time_s=t, km=sum(lengths[l] for l in rt["links"]) / 1000.0,
                              hours=rt["stops"][-1][1] / 3600.0)
                         for rt in routes if rt["line"] in serving for _, t, v in rt["departures"]])
    if runs.vehicle.duplicated().any():
        raise SystemExit("runs without a transit vehicle of their own; cannot match legs to runs")
    runs["hour"] = (runs.time_s // 3600).astype(int)

    # legs on the bus lines that serve the town, then every leg of their trips
    legs = cm.read_legs(args.reference, ["trip_id", "dep_time", "trav_time", "wait_time", "distance", "access_stop_id",
                                         "egress_stop_id", "transit_line", "vehicle_id"],
                        keep=lambda c: c.transit_line.isin(serving))
    legs = legs.merge(runs[["vehicle", "time_s", "hour"]], left_on="vehicle_id", right_on="vehicle", how="left")
    if legs.hour.isna().any():
        raise SystemExit("legs on a vehicle that is not in the schedule: not the reference's schedule?")
    legs["boarding"] = legs.dep_time + legs.wait_time
    wanted = set(legs.trip_id[legs.transit_line.isin(candidates)])
    chain = cm.read_legs(args.reference, ["trip_id", "transit_line"],
                         keep=lambda c: c.trip_id.isin(wanted) & c.transit_line.notna())
    chain["mode"] = chain.transit_line.map(line_mode)
    trips = cm.read_trips(args.reference, ["person", "trip_number", "trip_id", "trav_time", "main_mode",
                                           "start_x", "start_y", "end_x", "end_y"])
    trips = trips[trips.trip_id.isin(wanted)].set_index("trip_id")

    # ------------------------------------------------------------------ context: all bus lines in the town
    rows = []
    for l in sorted(serving, key=lambda l: line_name[l]):
        lg, rn = legs[legs.transit_line == l], runs[runs.line == l]
        inside = lg.access_stop_id.isin(town) & lg.egress_stop_id.isin(town)
        rows.append({"Line": line_name[l], "Area": area(l),
                     "Stops (in Le Locle)": f"{len(line_stops[l])} ({len(line_stops[l] & town)})",
                     "Runs a day": len(rn), "Bus-km a day": rn.km.sum(), "Boardings a day": len(lg),
                     "Boardings per run": len(lg) / max(len(rn), 1),
                     "On board": lg.distance.sum() / 1000.0 / rn.km.sum() if rn.km.sum() else np.nan,
                     "Boardings with both stops in Le Locle": int(inside.sum()),
                     "Candidate": "yes" if l in candidates else "no"})
    context = pd.DataFrame(rows)

    # ------------------------------------------------------------------ indicators per affected trip and line
    alt = Alternatives(stops, routes, args.near_m)
    sx = {s: v[1] for s, v in stops.items()}
    sy = {s: v[2] for s, v in stops.items()}
    per_line = {}
    for l in candidates:
        lg = legs[legs.transit_line == l].copy()
        found = [alt.wait(a, e, l, b) for a, e, b in zip(lg.access_stop_id, lg.egress_stop_id, lg.boarding)]
        lg["alt_s"], lg["alt_line"] = [w for w, _ in found], [n for _, n in found]
        lg["ride_m"] = np.hypot(lg.access_stop_id.map(sx) - lg.egress_stop_id.map(sx),
                                lg.access_stop_id.map(sy) - lg.egress_stop_id.map(sy))
        own = chain[chain.trip_id.isin(set(lg.trip_id))]
        other = own[own.transit_line != l]
        t = trips.loc[sorted(set(lg.trip_id))].copy()
        ls = np.array([[sx[s], sy[s]] for s in line_stops[l]])
        d0 = cm.min_distance(t.start_x, t.start_y, ls[:, 0], ls[:, 1])
        d1 = cm.min_distance(t.end_x, t.end_y, ls[:, 0], ls[:, 1])
        t["both_ends"] = (d0 <= args.radius_m) & (d1 <= args.radius_m)
        t["with_train"] = t.index.isin(set(other.trip_id[other["mode"] == "rail"]))
        t["with_bus"] = t.index.isin(set(other.trip_id[other["mode"] != "rail"]))
        t["only_line"] = ~(t.with_train | t.with_bus)
        g = lg.groupby("trip_id")
        t["alt_s"] = g.alt_s.max().reindex(t.index)
        t["short"] = (g.ride_m.max().reindex(t.index) <= args.walk_m)
        per_line[l] = (lg, t)

    def indicators(l, lo, hi):
        """One row of the screening table: runs with first departure in [lo, hi) hours."""
        lg, t = per_line[l]
        rn = runs[(runs.line == l) & (runs.hour >= lo) & (runs.hour < hi)]
        sel = lg[(lg.hour >= lo) & (lg.hour < hi)]
        tt = t.loc[sorted(set(sel.trip_id))]
        start, end = float(lo), float(hi)
        if len(rn):                                   # open-ended windows: from the first run to the end of the last
            start = max(start, np.floor(rn.time_s.min() / 3600.0))
            end = min(end, np.ceil((rn.time_s + rn.hours * 3600.0).max() / 3600.0))
        span = max(end - start, 0.0)
        shuttle = args.vehicles * (span + 0.25) * args.chf_per_vehicle_hour
        saved = rn.km.sum() * chf_km
        return {"runs": len(rn), "bus_km": rn.km.sum(), "boardings": len(sel), "trips": len(tt),
                "on_board": sel.distance.sum() / 1000.0 / rn.km.sum() if rn.km.sum() else np.nan,
                "persons": tt.person.nunique(), "boardings_per_run": len(sel) / len(rn) if len(rn) else np.nan,
                "saved_chf": saved, "saved_chf_low": rn.km.sum() * chf_km_low, "shuttle_chf": shuttle,
                "net_saving_chf": saved - shuttle,
                "net_per_trip_chf": (saved - shuttle) / len(tt) if len(tt) >= MIN_GROUP else np.nan,
                "only_line_pct": share(tt.only_line), "with_train_pct": share(tt.with_train),
                "with_bus_pct": share(tt.with_bus), "both_ends_pct": share(tt.both_ends),
                "short_pct": share(tt.short), "alt10_pct": share(tt.alt_s <= 600), "alt20_pct": share(tt.alt_s <= 1200),
                "no_alt60_pct": share(tt.alt_s > 3600),
                "wait_min": mean_or_nan(sel.wait_time / 60.0), "ride_min": mean_or_nan(sel.trav_time / 60.0 - sel.wait_time / 60.0),
                "_trips": tt}

    hourly, blocks = [], []
    for l in candidates:
        for h in sorted(runs.hour[runs.line == l].unique()):
            r = indicators(l, h, h + 1)
            r.pop("_trips")
            hourly.append(dict(line=line_name[l], area=area(l), hour=f"{h:02d}", **r))
        for name, lo, hi in BLOCKS:
            r = indicators(l, lo, hi)
            r.pop("_trips")
            if r["runs"]:
                blocks.append(dict(line=line_name[l], area=area(l), window=name, **r))
    hourly, blocks = pd.DataFrame(hourly), pd.DataFrame(blocks)
    rows = []
    for l in candidates:
        lg = per_line[l][0]
        for (name, lo, hi) in (("09-15", 9, 15), ("all day", 0, 30)):
            sel = lg[(lg.hour >= lo) & (lg.hour < hi)]
            within = sel[sel.alt_s <= 1200]
            row = {"Line": line_name[l], "Window": name, "Boardings": len(sel), "Other line within 20 min": len(within)}
            for n, c in within.alt_line.value_counts().items():
                row[f"by {n}"] = int(c)
            rows.append(row)
    which = pd.DataFrame(rows).fillna(0)
    for c in which.columns[2:]:
        which[c] = which[c].astype(int)
    which.to_csv(os.path.join(args.out, "screening_other_lines.csv"), index=False)
    hourly.to_csv(os.path.join(args.out, "screening_hourly.csv"), index=False)
    blocks.to_csv(os.path.join(args.out, "screening_windows.csv"), index=False)

    # ------------------------------------------------------------------ check on the simulated case
    check_md = ""
    if args.run:
        l = next(k for k in candidates if line_name[k] == args.check_line)
        lo, hi = (int(v) for v in args.check_window.split(","))
        tt = indicators(l, lo, hi)["_trips"].copy()
        run = cm.read_trips(args.run, ["person", "trip_number", "trav_time", "main_mode"])
        tt = tt.reset_index().merge(run, on=["person", "trip_number"], how="left", suffixes=("", "_run"))
        change = tt.trav_time_run - tt.trav_time
        tt["label"] = np.select([tt.trav_time_run.isna(), change <= -BAND_S, change >= BAND_S],
                                ["not completed", "faster", "slower"], "same")
        tt["change_min"] = change / 60.0
        mode = tt.main_mode_run.astype(str)
        tt["mode_run"] = np.select([mode.str.contains("shuttle"), mode == "pt", mode == "car_passenger", mode == "car",
                                    mode == "walk"], ["shuttle", "other PT", "car passenger", "car", "walk"], "other")
        tt["alt"] = pd.cut(tt.alt_s / 60.0, [-1, 10, 20, 60, np.inf], labels=["<=10 min", "10-20 min", "20-60 min", "none in 60 min"])
        tt["chain"] = np.where(tt.only_line, "only this line", np.where(tt.with_train, "with train", "with another bus"))
        tt["ends"] = np.where(tt.both_ends, "both ends near the line", "an end farther away")
        parts = []
        for col, title in (("alt", "Other line from stop to stop"), ("chain", "Chain"), ("ends", "Trip ends"),
                           ("short", f"Ride of at most {args.walk_m:.0f} m")):
            rows = []
            for key, g in tt.groupby(col, observed=True):
                row = {title: key, "Trips": len(g)}
                for lab in ("faster", "same", "slower", "not completed"):
                    row[lab] = int((g.label == lab).sum())
                row["Slower (%)"] = share(g.label.isin(["slower", "not completed"]))
                for m in ("shuttle", "other PT", "car passenger", "car", "walk"):
                    row[m] = int((g.mode_run == m).sum())
                row["Mean change (min)"] = mean_or_nan(g.change_min.dropna())
                rows.append(row)
            d = pd.DataFrame(rows)
            d.to_csv(os.path.join(args.out, f"check_{col}.csv"), index=False)
            parts.append(f"**{title}**\n\n" + table(d))
        both = tt.groupby(["alt", "chain"], observed=True).agg(
            Trips=("label", "size"), Slower=("label", lambda s: int(s.isin(["slower", "not completed"]).sum())),
            Shuttle=("mode_run", lambda s: int((s == "shuttle").sum()))).reset_index()
        both.to_csv(os.path.join(args.out, "check_alt_chain.csv"), index=False)
        parts.append("**Other line x chain**\n\n" + table(both))
        check_md = (f"\n## Check on the simulated case: line {args.check_line}, {lo:02d}:00-{hi:02d}:00, "
                    f"run `{cm.run_name(args.run)}`\n\n{len(tt)} affected trips by {tt.person.nunique()} persons. "
                    "Faster or slower: 2 min or more.\n\n" + "\n\n".join(parts) + "\n")

    def show(df, cols, names):
        d = df[cols].copy()
        d.columns = names
        return table(d)

    cols = ["line", "area", "{}", "runs", "boardings", "boardings_per_run", "on_board", "trips", "persons", "saved_chf", "net_saving_chf",
            "net_per_trip_chf", "only_line_pct", "with_train_pct", "both_ends_pct", "short_pct", "alt10_pct", "alt20_pct", "no_alt60_pct"]
    names = ["Line", "Area", "{}", "Runs", "Boardings", "Boardings per run", "On board", "Trips", "Persons", "Bus cost saved (CHF)",
             f"Net saving with {args.vehicles} shuttles (CHF)", "Net saving per trip (CHF)", "Only this line (%)", "With train (%)",
             "Both ends near the line (%)", "Short ride (%)", "Other line within 10 min (%)",
             "Other line within 20 min (%)", "No other line within 60 min (%)"]
    drop = {"net_saving_chf", "net_per_trip_chf"}
    hcols = [c for c in cols if c not in drop]
    hnames = [n for c, n in zip(cols, names) if c not in drop]
    if args.all_bus_lines:
        parts = []
        for w in ("09-15", "all day"):
            b = blocks[blocks.window == w].sort_values("net_per_trip_chf", ascending=False)
            parts.append(f"## All bus lines, window {w}, by net saving per trip\n\n"
                         + show(b, [c.format("window") for c in cols], [n.format("Window") for n in names]))
        md = ("# Bus line screening, all lines with at least " + str(args.min_runs) + " runs a day\n\nReference: `"
              + cm.run_name(args.reference) + "`. Counts, shares and means only.\n\n" + "\n\n".join(parts) + "\n")
        with open(os.path.join(args.out, "screening.md"), "w", encoding="utf-8") as f:
            f.write(md)
        print(md)
        return
    md = ("# Le Locle line screening\n\nReference: `" + cm.run_name(args.reference) + "`. Counts, shares and means only.\n\n"
          "## Bus lines that serve Le Locle\n\n" + table(context) + "\n\n## Candidate lines by window\n\n"
          + show(blocks, [c.format("window") for c in cols], [n.format("Window") for n in names])
          + "\n\n## Candidate lines by hour of the run's first departure\n\n"
          + show(hourly, [c.format("hour") for c in hcols], [n.format("Hour") for n in hnames])
          + "\n\n## Which other line connects the same stops within 20 min\n\n" + table(which) + "\n" + check_md)
    with open(os.path.join(args.out, "screening.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(md)


if __name__ == "__main__":
    main()
