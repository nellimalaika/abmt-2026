"""Map data for the slides: canton outline, the two shuttles' stops and line 342's path. Reads only the
boundary, the transit schedule copy and our own stop files; writes deck/geo.json (coordinates in LV95 m)."""
import gzip
import json
import os
import xml.etree.ElementTree as ET

import shapefile  # pyshp

HOME = os.path.expanduser("~/projects/AgentBased")
A = HOME + "/abmt-2026/assignment3_analysis"
OUT = "/mnt/c/Users/hatim/AppData/Local/Temp/claude/s/561309636075/scratchpad/deck/geo.json"


def simplify(points, tol):
    """Douglas-Peucker on a list of (x, y)."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1.0
    best, idx = 0.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [points[0], points[-1]]
    return simplify(points[: idx + 1], tol)[:-1] + simplify(points[idx:], tol)


sf = shapefile.Reader(HOME + "/scenario_inputs/Boundary/neuchatel.shp")
rings = []
for shp in sf.shapes():
    parts = list(shp.parts) + [len(shp.points)]
    for a, b in zip(parts[:-1], parts[1:]):
        ring = [tuple(p) for p in shp.points[a:b]]
        if len(ring) > 20:
            mid = len(ring) // 2  # a closed ring has equal ends: simplify the two halves
            pts = simplify(ring[: mid + 1], 150)[:-1] + simplify(ring[mid:], 150)
            rings.append([[round(x), round(y)] for x, y in pts])
rings.sort(key=len, reverse=True)

# Entre-deux-Lacs shuttle stops
import csv
edl = []
for r in csv.DictReader(open(A + "/results/shuttle_inputs/shuttle_stops.csv", encoding="utf-8")):
    edl.append(dict(name=r["name"], kind=r["kind"], rail=r["rail"] == "True", hub=r["hub"] == "True",
                    village=r["village"], x=round(float(r["x"])), y=round(float(r["y"]))))

# Le Locle shuttle stops (one point per stop name)
ll = {}
for s in ET.parse(A + "/results/le_locle_piora/inputs/drt_halte.xml").getroot().iter("stopFacility"):
    ll.setdefault(s.get("name"), []).append((float(s.get("x")), float(s.get("y"))))
ll = [dict(name=n, x=round(sum(p[0] for p in v) / len(v)), y=round(sum(p[1] for p in v) / len(v))) for n, v in ll.items()]

# Line 342: the longest route's stop sequence; all stops of lines 341/342 for context; main rail stations
root = ET.parse(gzip.open(HOME + "/scenario_inputs/neuchatel_transit_schedule.xml.gz")).getroot()
fac = {s.get("id"): s for s in root.iter("stopFacility")}
best = []
for line in root.iter("transitLine"):
    if line.get("id") != "92-342-j26-1":
        continue
    for route in line.iter("transitRoute"):
        seq = [fac[s.get("refId")] for s in route.findall("./routeProfile/stop")]
        if len(seq) > len(best):
            best = seq
line342 = [dict(name=s.get("name"), x=round(float(s.get("x"))), y=round(float(s.get("y")))) for s in best]
stations = {}
for name in ("Neuchâtel", "La Chaux-de-Fonds", "Le Locle", "Le Landeron", "Cressier NE", "Cornaux NE", "St-Blaise CFF"):
    pts = [(float(s.get("x")), float(s.get("y"))) for s in fac.values() if s.get("name") == name]
    if pts:
        stations[name] = [round(sum(p[0] for p in pts) / len(pts)), round(sum(p[1] for p in pts) / len(pts))]

json.dump(dict(canton=rings[:3], edl=edl, ll=ll, line342=line342, stations=stations), open(OUT, "w"), ensure_ascii=False)
print("rings", [len(r) for r in rings[:3]], "edl", len(edl), "ll", len(ll), "line342 stops", len(line342), "stations", stations)
xs = [p[0] for p in rings[0]]; ys = [p[1] for p in rings[0]]
print("canton bbox", min(xs), max(xs), min(ys), max(ys))
for k in ("edl", "ll", "line342"):
    d = locals()[k] if k != "line342" else line342
    print(k, "bbox", min(p["x"] for p in d), max(p["x"] for p in d), min(p["y"] for p in d), max(p["y"] for p in d))
print("edl kinds", sorted({(p["kind"], p["rail"], p["hub"]) for p in edl}))
