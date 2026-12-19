"""Speeds for the slow artificial bus links, from the timetable (decision 3 of 12 December, docs/combined_runs.md).

35 network links of mode "artificial,bus" have a free speed of 1 m/s (3.6 km/h). Buses drive on the network in
the runs (bus is not a deterministic service mode), so these links make some lines run late. For each of these
links this script derives the speed at which every route that uses it keeps its timetable:

- For every route of both schedules whose network route uses the link, take the segment between the stops
  around it: the links after the previous stop's link up to and including the next stop's link (a vehicle
  serves a stop at the end of the stop's link).
- Scheduled time T = arrival offset of the next stop - departure offset of the previous stop.
- F = free-flow time on the segment's other links: length / min(free speed, maximum velocity of the route's
  vehicle type; "Bus" has none).
- The segment's slow links need the speed (their total length) / (T - F).
- Per link the fastest requirement over all routes wins.

Problem cases are reported, not hidden: T - F <= 0 (the other links alone take the scheduled time; mostly two
stops in the same minute) or a speed above --max-speed-kmh (default 100). For them --rule decides (write-up:
docs/combined_inputs_vehicles_network.md):
- "widen" (default): extend the segment to the next stop, then the one after, ..., until the requirement is
  positive and at most --max-speed-kmh (if the route's last stop is reached first, extend backwards). The
  widened requirement applies to every slow link of the widened segment. Forward first because every stop has
  awaitDeparture="true": a bus that is early waits, so only slack after the problem segment can absorb its
  delay. The bus may then be late at the stops inside the widened segment, never at its end.
- "cap": the problem segment's slow links get --max-speed-kmh.

Only the free speed of those links changes; the file is edited as text, so the rest is byte for byte the same
(checked).

Static check, before and after, for every bus route of both schedules with departures:
- free-flow driving time from the first to the last stop versus the scheduled time first to last stop (which
  includes the dwell times); routes more than --slow-min slower are listed;
- the same run simulated stop by stop as the QSim does it, without traffic or boarding times: the bus leaves
  a stop at its scheduled departure or, if late, on arrival; reported are the delay at the last stop and the
  largest delay at any stop.
QSim adds up to one time step (1 s) per link; both checks are also given with that allowance ("_qsim").

Outputs next to --out (default results/combined_inputs/network_artificial_fixed.xml.gz): <name>_links.csv (one
row per slow link with its new speed and the route segment that set it) and <name>_check.json (problem
requirements, static check).

Usage, from assignment3_analysis/ (about a minute):

  python combined_setup/network_artificial_fixed.py
"""

import argparse
import csv
import gzip
import json
import math
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent
PROJECT = ANALYSIS.parent.parent
SCENARIO = PROJECT / "scenario_inputs"
OUT = ANALYSIS / "results" / "combined_inputs"
REPORT_LINES = ("101", "342")


def seconds(text):
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def read_network(path):
    links = {}
    with gzip.open(path) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "link":
                links[el.get("id")] = {"length": float(el.get("length")), "speed": float(el.get("freespeed")),
                                       "modes": el.get("modes") or ""}
                el.clear()
    return links


def read_vehicle_speeds(path):
    """vehicle id -> maximum velocity of its type (inf if the type has none)."""
    root = ET.parse(gzip.open(path)).getroot()
    ns = root.tag[:root.tag.index("}") + 1] if root.tag.startswith("{") else ""
    vmax = {}
    for vt in root.findall(ns + "vehicleType"):
        el = vt.find(ns + "maximumVelocity")
        vmax[vt.get("id")] = float(el.get("meterPerSecond")) if el is not None else math.inf
    return {v.get("id"): vmax[v.get("type")] for v in root.findall(ns + "vehicle")}


def read_routes(path, vehicle_vmax):
    root = ET.parse(gzip.open(path)).getroot()
    stops = {s.get("id"): (s.get("name"), s.get("linkRefId")) for s in root.iter("stopFacility")}
    routes = []
    for line in root.iter("transitLine"):
        for route in line.findall("transitRoute"):
            profile = []
            for stop in route.find("routeProfile").findall("stop"):
                arr = seconds(stop.get("arrivalOffset")) if stop.get("arrivalOffset") else None
                dep = seconds(stop.get("departureOffset")) if stop.get("departureOffset") else None
                profile.append((stop.get("refId"), arr if arr is not None else dep, dep if dep is not None else arr,
                                stop.get("awaitDeparture") == "true"))
            vehicles = [d.get("vehicleRefId") for d in route.iter("departure")]
            routes.append({"line": line.get("id"), "name": line.get("name") or line.get("id"),
                           "variant": ".".join(route.get("id").split(".")[-2:]),
                           "mode": route.findtext("transportMode"),
                           "links": [l.get("refId") for l in route.find("route").findall("link")],
                           "stops": profile, "departures": len(vehicles),
                           "vmax": min((vehicle_vmax.get(v, math.inf) for v in vehicles), default=math.inf)})
    return stops, routes


def stop_positions(route, stops):
    """Index in the route's link list of each stop's link, searching forward (loops); None if not found."""
    positions, j = [], 0
    for stop_id, _, _, _ in route["stops"]:
        link = stops[stop_id][1]
        try:
            j = route["links"].index(link, j)
        except ValueError:
            return None
        positions.append(j)
    return positions


def link_time(links, link, speed, vmax, step):
    return links[link]["length"] / min(speed.get(link, links[link]["speed"]), vmax) + step


def run_check(r, pos, links, speed, step):
    """Free-flow time first to last stop, and the run simulated stop by stop (delays in s)."""
    t, drive, delays = r["stops"][0][2], 0.0, []
    for k in range(1, len(pos)):
        seg = sum(link_time(links, l, speed, r["vmax"], step) for l in r["links"][pos[k - 1] + 1:pos[k] + 1])
        drive += seg
        _, arr, dep, await_dep = r["stops"][k]
        t += seg
        delays.append(t - arr)
        if await_dep:
            t = max(t, dep)
    return drive, delays[-1], max(delays)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--network", type=Path, default=SCENARIO / "neuchatel_network.xml.gz")
    parser.add_argument("--vehicles", type=Path, default=SCENARIO / "neuchatel_transit_vehicles.xml.gz")
    parser.add_argument("--schedules", type=Path, nargs="+", default=[
        SCENARIO / "neuchatel_transit_schedule.xml.gz",
        ANALYSIS / "results" / "le_locle_piora" / "inputs" / "fahrplan_ohne_342_09_15.xml.gz"])
    parser.add_argument("--slow-speed", type=float, default=1.0, help="free speed (m/s) of the links to fix")
    parser.add_argument("--max-speed-kmh", type=float, default=100.0, help="plausible maximum (km/h)")
    parser.add_argument("--rule", choices=["widen", "cap"], default="widen", help="rule for problem cases")
    parser.add_argument("--slow-min", type=float, default=2.0, help="static check threshold (min)")
    parser.add_argument("--out", type=Path, default=OUT / "network_artificial_fixed.xml.gz")
    args = parser.parse_args()
    max_speed = args.max_speed_kmh / 3.6
    stem = args.out.name.split(".xml")[0]
    out_csv, out_json = args.out.with_name(stem + "_links.csv"), args.out.with_name(stem + "_check.json")

    links = read_network(args.network)
    targets = {l for l, a in links.items() if {"artificial", "bus"} <= set(a["modes"].split(",")) and
               a["speed"] <= args.slow_speed + 1e-9}
    vehicle_vmax = read_vehicle_speeds(args.vehicles)
    schedules = {p.name: read_routes(p, vehicle_vmax) for p in args.schedules}

    def requirement(r, pos, sched, stops, a, b):
        seg = r["links"][pos[a] + 1:pos[b] + 1]
        slow = [l for l in seg if l in targets]
        T = r["stops"][b][1] - r["stops"][a][2]
        F = sum(link_time(links, l, {}, r["vmax"], 0) for l in seg if l not in targets)
        A = sum(links[l]["length"] for l in slow)
        R = T - F
        v = A / R if R > 0 else math.inf
        return {"schedule": sched, "line": r["name"], "variant": r["variant"], "departures": r["departures"],
                "from": stops[r["stops"][a][0]][0], "to": stops[r["stops"][b][0]][0], "stops_spanned": b - a,
                "scheduled_s": round(T), "other_links_s": round(F, 1), "slow_length_m": round(A),
                "remaining_s": round(R, 1), "speed_kmh": round(v * 3.6, 1) if math.isfinite(v) else None,
                "ok": R > 0 and v <= max_speed, "links": slow}

    # Requirements, per link: (speed m/s, requirement it comes from, how).
    requirements = defaultdict(list)
    problems, unmapped = [], []
    for sched, (stops, routes) in schedules.items():
        for r in routes:
            if not targets.intersection(r["links"]):
                continue
            pos = stop_positions(r, stops)
            if pos is None:
                unmapped.append("%s %s %s" % (sched, r["name"], r["variant"]))
                continue
            n = len(pos)
            for i in range(n - 1):
                plain = requirement(r, pos, sched, stops, i, i + 1)
                if not plain["links"]:
                    continue
                if plain["ok"]:
                    for l in plain["links"]:
                        requirements[l].append((plain["speed_kmh"] / 3.6, plain, "plain"))
                    continue
                if args.rule == "cap":
                    problems.append(dict(plain, resolved_by="cap"))
                    for l in plain["links"]:
                        requirements[l].append((max_speed, plain, "capped"))
                    continue
                a, b, wide = i, i + 1, plain
                while not wide["ok"] and (a > 0 or b < n - 1):
                    if b < n - 1:
                        b += 1
                    else:
                        a -= 1
                    wide = requirement(r, pos, sched, stops, a, b)
                if wide["ok"]:
                    problems.append(dict(plain, resolved_by={k: wide[k] for k in (
                        "from", "to", "stops_spanned", "scheduled_s", "other_links_s", "slow_length_m",
                        "speed_kmh")}))
                    for l in wide["links"]:
                        requirements[l].append((wide["speed_kmh"] / 3.6, wide,
                                                "widened" if l in plain["links"] else "in a widened segment"))
                else:
                    problems.append(dict(plain, resolved_by="no segment works; capped"))
                    for l in plain["links"]:
                        requirements[l].append((max_speed, plain, "capped"))

    speed, rows = {}, []
    for l in sorted(targets):
        reqs = requirements.get(l, [])
        if not reqs:
            rows.append({"link": l, "length_m": round(links[l]["length"]), "decided_by": "no route uses it"})
            continue
        v, item, how = max(reqs, key=lambda q: q[0])
        speed[l] = v
        rows.append({"link": l, "length_m": round(links[l]["length"]), "new_speed_kmh": round(v * 3.6, 1),
                     "decided_by": how, "requirements": len(reqs),
                     "lines": " ".join(sorted({q[1]["line"] for q in reqs}, key=lambda s: (len(s), s))),
                     "line": item["line"], "variant": item["variant"], "from_stop": item["from"],
                     "to_stop": item["to"], "stops_spanned": item["stops_spanned"],
                     "scheduled_s": item["scheduled_s"], "other_links_s": item["other_links_s"]})

    # Network: only the freespeed attribute of the changed links.
    text = gzip.open(args.network).read().decode("utf-8")
    out = text
    for l, v in speed.items():
        pattern = re.compile(r'(<link id="%s" [^>]*?freespeed=")([^"]*)(")' % re.escape(l))
        out, n = pattern.subn(lambda m: m.group(1) + ("%.4f" % v) + m.group(3), out)
        assert n == 1, l
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.out, "wb") as f:
        f.write(out.encode("utf-8"))
    before_lines, after_lines = text.split("\n"), gzip.open(args.out).read().decode("utf-8").split("\n")
    changed = [i for i, (x, y) in enumerate(zip(before_lines, after_lines)) if x != y]
    only_freespeed = len(before_lines) == len(after_lines) and all(
        re.sub(r'freespeed="[^"]*"', "", before_lines[i]) == re.sub(r'freespeed="[^"]*"', "", after_lines[i])
        for i in changed)
    after_links = read_network(args.out)
    assert all(abs(after_links[l]["speed"] - v) < 1e-3 for l, v in speed.items())

    # Static check.
    check = {"slow_links": len(targets), "slow_links_km": round(sum(links[l]["length"] for l in targets) / 1000, 1),
             "slow_links_unused": [r["link"] for r in rows if "new_speed_kmh" not in r],
             "changed_links": len(speed), "file_lines_changed": len(changed),
             "only_freespeed_changed": only_freespeed, "routes_unmapped": unmapped, "rule": args.rule,
             "max_speed_kmh": args.max_speed_kmh,
             "new_speed_kmh_range": [round(min(speed.values()) * 3.6, 1), round(max(speed.values()) * 3.6, 1)],
             "problem_requirements": problems, "static_check": {}}
    m = lambda s: round(s / 60, 1)
    for sched, (stops, routes) in schedules.items():
        table = []
        for r in routes:
            if r["mode"] != "bus" or not r["departures"]:
                continue
            pos = stop_positions(r, stops)
            if pos is None:
                continue
            row = {"line": r["name"], "variant": r["variant"], "departures": r["departures"],
                   "uses_slow_links": bool(targets.intersection(r["links"][pos[0] + 1:pos[-1] + 1])),
                   "scheduled_min": m(r["stops"][-1][1] - r["stops"][0][2])}
            for tag, sp in (("before", {}), ("after", speed)):
                for q, step in (("", 0.0), ("_qsim", 1.0)):
                    drive, last, worst = run_check(r, pos, links, sp, step)
                    row["free_flow_%s%s_min" % (tag, q)] = m(drive)
                    row["delay_last_stop_%s%s_min" % (tag, q)] = m(last)
                    row["max_delay_%s%s_min" % (tag, q)] = m(worst)
            table.append(row)
        lim = args.slow_min
        c = {"bus_routes_with_departures": len(table),
             "departures": sum(r["departures"] for r in table)}
        for tag in ("before", "after", "after_qsim"):
            slow = [r for r in table if r["free_flow_%s_min" % tag] - r["scheduled_min"] > lim]
            late = [r for r in table if r["max_delay_%s_min" % tag] > lim]
            c["free_flow_slower_than_timetable_%s" % tag] = {
                "routes": len(slow), "departures": sum(r["departures"] for r in slow),
                "of_which_using_slow_links": sum(r["uses_slow_links"] for r in slow)}
            c["simulated_late_at_some_stop_%s" % tag] = {
                "routes": len(late), "departures": sum(r["departures"] for r in late),
                "of_which_using_slow_links": sum(r["uses_slow_links"] for r in late)}
        c["routes_late_or_slow"] = [r for r in table if max(
            r["free_flow_before_min"] - r["scheduled_min"], r["max_delay_before_min"],
            r["free_flow_after_qsim_min"] - r["scheduled_min"], r["max_delay_after_qsim_min"]) > lim]
        c["lines_101_and_342"] = [r for r in table if r["line"] in REPORT_LINES]
        check["static_check"][sched] = c
    out_json.write_text(json.dumps(check, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        fields = ["link", "length_m", "new_speed_kmh", "decided_by", "requirements", "lines", "line", "variant",
                  "from_stop", "to_stop", "stops_spanned", "scheduled_s", "other_links_s"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    summary = {k: v for k, v in check.items() if k not in ("problem_requirements", "static_check")}
    summary["problem_requirements"] = len(problems)
    summary["static_check"] = {s: {k: v for k, v in c.items() if k not in ("routes_late_or_slow",
                                                                            "lines_101_and_342")}
                               for s, c in check["static_check"].items()}
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    print("written: %s, %s, %s" % (args.out, out_csv, out_json))


if __name__ == "__main__":
    main()
