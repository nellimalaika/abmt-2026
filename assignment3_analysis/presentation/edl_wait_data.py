"""Wait for the next departure at the Entre-deux-Lacs stops, minute by minute (slide 4, presentation of 15 December).

For each of the 28 existing shuttle stops, all departures (bus and train, any direction) of the scenario's
transit schedule at the stop points with the same name within 400 m. A departure is a call where boarding is
possible (not the last stop of a route). Output `edl_wait.json`: per stop the minutes until the next departure
for every minute from 05:00 to 24:30, the 5 new stops, and per minute the number of stops in each class.

  python edl_wait_data.py --schedule <scenario_inputs>/neuchatel_transit_schedule.xml.gz \
      --stops results/shuttle_inputs/shuttle_stops.csv --anim results/presentation/edl_anim.json \
      --out results/presentation/edl_wait.json
"""
import argparse, bisect, csv, gzip, json, math
import xml.etree.ElementTree as ET

T0, T1 = 5 * 60, 24 * 60 + 30  # minutes after midnight, the shuttle's service hours
CLASSES = [15, 60]  # up to 15 min, 15-60 min, over 60 min (or none left)


def minutes(s):
    h, m, x = s.split(":")
    return int(h) * 60 + int(m) + float(x) / 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schedule", required=True)
    ap.add_argument("--stops", required=True)
    ap.add_argument("--anim", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    root = ET.parse(gzip.open(a.schedule)).getroot()
    fac = {f.get("id"): (f.get("name"), float(f.get("x")), float(f.get("y"))) for f in root.iter("stopFacility")}
    deps = {}  # facility id -> departure minutes
    for route in root.iter("transitRoute"):
        mode = route.findtext("transportMode")
        prof = list(route.find("routeProfile").iter("stop"))
        starts = [minutes(d.get("departureTime")) for d in route.iter("departure")]
        for st in prof[:-1]:
            off = st.get("departureOffset") or st.get("arrivalOffset")
            o = minutes(off)
            deps.setdefault(st.get("refId"), []).extend((t + o, mode) for t in starts)

    stops = list(csv.DictReader(open(a.stops, newline="", encoding="utf-8")))
    out_stops, report = [], []
    minutes_grid = list(range(T0, T1 + 1))
    for s in stops:
        x, y = float(s["x"]), float(s["y"])
        rec = {"name": s["name"], "x": round(x, 1), "y": round(y, 1), "kind": s["kind"],
               "station": s["rail"] == "True", "village": s["village"]}
        if s["kind"] == "existing":
            xo, yo = float(s["x_original"]), float(s["y_original"])
            ids = [i for i, (n, fx, fy) in fac.items() if n == s["name"] and math.hypot(fx - xo, fy - yo) < 400]
            times = sorted(t for i in ids for t, _ in deps.get(i, []))
            modes = sorted({m for i in ids for _, m in deps.get(i, [])})
            waits = []
            for m in minutes_grid:
                k = bisect.bisect_left(times, m)
                waits.append(round(times[k] - m, 1) if k < len(times) else None)
            rec["wait"] = waits
            n_day = sum(1 for t in times if 6 * 60 <= t < 20 * 60)
            gaps = [b - a_ for a_, b in zip(times, times[1:]) if 6 * 60 <= a_ < 20 * 60]
            report.append((s["name"], len(ids), modes, n_day, max(gaps) if gaps else None))
        out_stops.append(rec)

    def cls(w):
        if w is None:
            return 2
        return 0 if w <= CLASSES[0] else (1 if w <= CLASSES[1] else 2)

    ex = [r for r in out_stops if r["kind"] == "existing"]
    counts = [[sum(1 for r in ex if cls(r["wait"][i]) == c) for c in range(3)] for i in range(len(minutes_grid))]
    anim = json.load(open(a.anim))
    data = {"t0": T0, "t1": T1, "classes": CLASSES, "stops": out_stops, "counts": counts,
            "panel_frame": anim["panel_frame"],
            "note": "scenario transit schedule; next departure in any direction, bus or train; boarding calls only"}
    json.dump(data, open(a.out, "w"), indent=0)

    print(f"{'stop':34s} facilities modes  departures 06-20  longest gap 06-20 (min)")
    for name, n, modes, nd, gap in report:
        print(f"{name:34s} {n:3d}  {','.join(modes):10s} {nd:4d}  {gap if gap is None else round(gap)}")
    hourly = sum(1 for *_, gap in report if gap is not None and gap <= 60)
    print(f"existing stops {len(report)}, with no gap over 60 min between 06:00 and 20:00 (any direction): {hourly}")
    for h in (6, 9, 12, 15, 18, 21, 23):
        print(h, counts[h * 60 - T0])


if __name__ == "__main__":
    main()
