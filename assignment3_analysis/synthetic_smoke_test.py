"""Builds a tiny made-up scenario to test the shuttle code end to end without personal data.

The real agents file holds personal data, so it stays on the cluster. To catch errors in our Java code
before a long run there, this script invents a few agents in the study area and writes everything a
short local simulation needs into --out:

  config_synthetic.xml      the course config, with
                              - agents, households and vehicles files replaced by the invented ones,
                              - all other input paths made absolute (they point into --scenario),
                              - 2 iterations, mode choice for half of the agents per iteration
                                (instead of 5%) so that the shuttle gets chosen quickly;
  synthetic_agents.xml.gz   --agents invented agents (ids 9001, 9002, ...; numeric like real ids,
                            because the mode choice reads ids as numbers): home near a shuttle stop,
                            one tour home - destination - home. Destinations: another shuttle stop
                            in the area (shuttle-only trips), Neuchatel station (feeder trips) or
                            the old town of Le Landeron. Some start with the shuttle, so that
                            iteration 0 already runs the vehicles;
  synthetic_homes.xml.gz    one household per agent, with the attributes the Swiss model reads;
  synthetic_vehicles.xml.gz the vehicle types of the course scenario plus a car, car passenger and
                            bike vehicle per agent;
  shuttle_stops.xml, fleet_2.xml, feeder_station_ids.txt   copied from --shuttle-inputs.

With --baseline-output it also writes a stand-in for the baseline's output files, which the real runs
start from (course team, 8 December 2026), into --out/baseline_output/:

  synthetic_agents.xml.gz   the same agents, as the baseline's output plans hold them: each agent with
                            a calibrated car constant (carASC) and two plans, an old one (all legs walk,
                            score -20) listed first and the selected one (the plan described above,
                            score 1.5) second. In the real output plans only agents that replanned in the
                            last iteration have two plans (plan memory 1); here all do, to test the
                            cloning tool's "keep only the selected plan";
  synthetic_homes.xml.gz, synthetic_vehicles.xml.gz   copies of the files above.

For the combined runs (both shuttles in one run, 12 December 2026): --shuttle-mode names the
Entre-deux-Lacs shuttle mode in the initial plans (e.g. shuttle_edl), and --lelocle-stops with
--lelocle-agents adds agents around the Le Locle shuttle stops (MATSim stops file, e.g.
results/le_locle_piora/inputs/drt_halte.xml), leaving and returning within the Le Locle service hours
(09:00-15:15): to another Le Locle stop (shuttle or walk), or to La Chaux-de-Fonds station by public
transport (feeder trips). Their ids follow the Entre-deux-Lacs agents.

--check-cloned <file> --expected-persons <n> checks a file written by the cloning tool from that
stand-in: n agents, each with exactly one plan, the selected one (score 1.5), and a carASC.

The attributes and their types are taken from the Java code that reads them
(SwissPredictorUtils, SwissDetailedModeAvailability, SwitzerlandConfigurator); the values are
invented. Run the test with run_synthetic_smoke_test.sh.

Usage, from this folder:

  python synthetic_smoke_test.py --scenario ../../scenario_inputs \
      --shuttle-inputs results/shuttle_inputs --out <empty folder> [--baseline-output]
  python synthetic_smoke_test.py --check-cloned <cloned agents file> --expected-persons 200
"""

import argparse
import gzip
import os
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

NEUCHATEL_STATION = (2561370.0, 1205240.0)    # approximate, a destination for feeder trips
CHAUX_DE_FONDS_STATION = (2553870.0, 1217150.0)  # approximate, a destination for Le Locle feeder trips
LANDERON_OLD_TOWN = (2572330.0, 1212000.0)    # approximate, a leisure destination
SYNTHETIC_ID_START = 9001
HOME_OFFSET_M = 250.0                         # homes within this distance of a stop (walk limit is 550 m)
FILES = {"plans": ("inputPlansFile", "synthetic_agents.xml.gz"),
         "households": ("inputFile", "synthetic_homes.xml.gz"),
         "vehicles": ("vehiclesFile", "synthetic_vehicles.xml.gz")}
VEHICLE_MODES = {"car": "default_car", "car_passenger": "default_car_passenger", "bike": "default_bike"}


def hms(seconds):
    s = int(round(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def attribute(name, cls, value):
    return f'\t\t\t<attribute name="{name}" class="{cls}">{value}</attribute>'


def read_stops_xml(path):
    """Stops of a MATSim stops file (id, x, y), as the shuttle_stops.csv columns."""
    rows = [dict(id=e.get("id"), x=float(e.get("x")), y=float(e.get("y")))
            for e in ET.parse(path).getroot().iter("stopFacility")]
    return pd.DataFrame(rows)


def invent_lelocle_agents(stops, n, rng, first_id, shuttle_mode):
    """Agents around the Le Locle stops, travelling within the service hours (see the module docstring)."""
    agents = []
    for i in range(n):
        home_stop = stops.iloc[rng.integers(len(stops))]
        r = rng.uniform(0, 200.0)   # Le Locle walking limit is 500 m
        a = rng.uniform(0, 2 * np.pi)
        home = (home_stop.x + r * np.cos(a), home_stop.y + r * np.sin(a))

        if rng.random() < 0.6:
            other = stops[stops.id != home_stop.id]
            dest_stop = other.iloc[rng.integers(len(other))]
            dest = (dest_stop.x + rng.uniform(-80, 80), dest_stop.y + rng.uniform(-80, 80))
            act, mode = "shop", (shuttle_mode if rng.random() < 0.5 else "walk")
        else:
            dest, act, mode = CHAUX_DE_FONDS_STATION, "work", "pt"

        car = rng.random() < 0.5
        agents.append(dict(
            id=str(first_id + i), home=home, dest=dest, act=act, mode=mode,
            leave=rng.uniform(9.25, 11.0) * 3600, back=rng.uniform(12.5, 14.25) * 3600,
            age=int(rng.integers(18, 85)), sex=rng.choice(["m", "f"]), car=car,
            subscriptions=rng.choice(["none", "HT", "GA", "VA"], p=[0.4, 0.4, 0.1, 0.1])))
    return agents


def invent_agents(stops, n, rng, shuttle_mode="shuttle"):
    agents = []
    for i in range(n):
        home_stop = stops.iloc[rng.integers(len(stops))]
        r = rng.uniform(0, HOME_OFFSET_M)
        a = rng.uniform(0, 2 * np.pi)
        home = (home_stop.x + r * np.cos(a), home_stop.y + r * np.sin(a))

        kind = rng.choice(["area", "neuchatel", "old_town"], p=[0.5, 0.3, 0.2])
        if kind == "area":
            other = stops[stops.id != home_stop.id]
            dest_stop = other.iloc[rng.integers(len(other))]
            dest = (dest_stop.x + rng.uniform(-100, 100), dest_stop.y + rng.uniform(-100, 100))
            act, mode = "work", (shuttle_mode if rng.random() < 0.5 else "walk")
        elif kind == "neuchatel":
            dest, act, mode = NEUCHATEL_STATION, "work", "pt"
        else:
            dest, act, mode = LANDERON_OLD_TOWN, "leisure", "walk"

        car = rng.random() < 0.5
        agents.append(dict(
            id=str(SYNTHETIC_ID_START + i), home=home, dest=dest, act=act, mode=mode,
            leave=rng.uniform(6.5, 8.5) * 3600, back=rng.uniform(16.0, 18.5) * 3600,
            age=int(rng.integers(18, 75)), sex=rng.choice(["m", "f"]), car=car,
            subscriptions=rng.choice(["none", "HT", "GA", "VA"], p=[0.4, 0.4, 0.1, 0.1])))
    return agents


OLD_PLAN_SCORE = -20.0      # baseline stand-in: the non-selected plan
SELECTED_PLAN_SCORE = 1.5   # baseline stand-in: the selected plan


def plan_lines(g, mode, selected, score=None):
    """One plan home - destination - home with all legs in the given mode."""
    # Legs carry departure and travel time like legs in real plans (the router compares old travel
    # times when it re-routes); 15 min is a placeholder, the first routing replaces it
    def leg(departure):
        return (f'\t\t\t<leg mode="{mode}" dep_time="{hms(departure)}" trav_time="00:15:00">'
                f'<attributes><attribute name="routingMode" class="java.lang.String">{mode}'
                f'</attribute></attributes></leg>')
    hx, hy = g["home"]
    dx, dy = g["dest"]
    score_attr = "" if score is None else f' score="{score}"'
    return [f'\t\t<plan{score_attr} selected="{"yes" if selected else "no"}">',
            f'\t\t\t<activity type="home" x="{hx:.1f}" y="{hy:.1f}" end_time="{hms(g["leave"])}"/>',
            leg(g["leave"]),
            f'\t\t\t<activity type="{g["act"]}" x="{dx:.1f}" y="{dy:.1f}" end_time="{hms(g["back"])}"/>',
            leg(g["back"]), f'\t\t\t<activity type="home" x="{hx:.1f}" y="{hy:.1f}"/>', "\t\t</plan>"]


def write_agents(agents, path, baseline_rng=None):
    """The invented agents; with baseline_rng, as a stand-in for the baseline's output plans (see the
    module docstring): a carASC per agent and an old, non-selected walk plan before the selected one."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">', "<population>"]
    for g in agents:
        vehicles = ",".join(f'"{m}":"{g["id"]}:{m}"' for m in VEHICLE_MODES)
        lines += [f'\t<person id="{g["id"]}">', "\t\t<attributes>",
                  attribute("age", "java.lang.Integer", g["age"]),
                  attribute("sex", "java.lang.String", g["sex"]),
                  attribute("hasLicense", "java.lang.String", "yes" if g["car"] else "no"),
                  attribute("carAvail", "java.lang.String", "always" if g["car"] else "never"),
                  attribute("bikeAvail", "java.lang.String", "never"),
                  attribute("subscriptions", "java.lang.String", g["subscriptions"]),
                  attribute("home_x", "java.lang.Double", f'{g["home"][0]:.1f}'),
                  attribute("home_y", "java.lang.Double", f'{g["home"][1]:.1f}'),
                  attribute("vehicles", "org.matsim.vehicles.PersonVehicles", "{" + vehicles + "}")]
        if baseline_rng is None:
            lines += ["\t\t</attributes>"] + plan_lines(g, g["mode"], True)
        else:
            car_asc = round(float(baseline_rng.uniform(-1.5, 1.5)), 3)
            lines += [attribute("carASC", "java.lang.Double", car_asc), "\t\t</attributes>"]
            lines += plan_lines(g, "walk", False, OLD_PLAN_SCORE)
            lines += plan_lines(g, g["mode"], True, SELECTED_PLAN_SCORE)
        lines += ["\t</person>"]
    lines += ["</population>", ""]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\n".join(lines))


def check_cloned(path, expected_persons):
    """Checks an agents file the cloning tool wrote from the baseline stand-in (see the module docstring)."""
    persons, problems = 0, []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for _, el in ET.iterparse(f):
            if el.tag != "person":
                continue
            persons += 1
            pid = el.get("id")
            plans = el.findall("plan")
            if len(plans) != 1:
                problems.append(f"{pid}: {len(plans)} plans")
            elif plans[0].get("selected") != "yes" or float(plans[0].get("score", "nan")) != SELECTED_PLAN_SCORE:
                problems.append(f"{pid}: not the selected plan (score {plans[0].get('score')})")
            if not any(a.get("name") == "carASC" for a in el.iter("attribute")):
                problems.append(f"{pid}: no carASC")
            el.clear()
    if persons != expected_persons:
        problems.append(f"{persons} agents instead of {expected_persons}")
    print(f"{path}: {persons} agents, " + ("all with one plan, the selected one, and a carASC" if not problems
                                            else f"{len(problems)} problems: " + "; ".join(problems[:5])))
    return not problems


def write_homes(agents, path):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<households xmlns="http://www.matsim.org/files/dtd" '
             'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
             'xsi:schemaLocation="http://www.matsim.org/files/dtd '
             'http://www.matsim.org/files/dtd/households_v1.0.xsd">']
    for g in agents:
        lines += [f'\t<household id="home_{g["id"]}">', f'\t\t<members><personId refId="{g["id"]}"/></members>',
                  '\t\t<income currency="CHF" period="month">5000.0</income>', "\t\t<attributes>",
                  attribute("numberOfCars", "java.lang.String", "1" if g["car"] else "0"),
                  attribute("spRegion", "java.lang.Integer", 1),
                  attribute("cantonId", "java.lang.Double", 24.0),
                  attribute("cantonName", "java.lang.String", "Neuchatel"),
                  attribute("municipalityType", "java.lang.String", "rural"),
                  attribute("incomePerCapita", "java.lang.Double", 5000.0),
                  attribute("ovgk", "java.lang.String", "D"),
                  "\t\t</attributes>", "\t</household>"]
    lines += ["</households>", ""]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_vehicles(agents, scenario_vehicles, path):
    """Vehicle types copied from the course scenario (text before its first vehicle), then our vehicles."""
    head = []
    with gzip.open(scenario_vehicles, "rt", encoding="utf-8") as f:
        for line in f:
            if line.lstrip().startswith("<vehicle "):
                break
            head.append(line.rstrip("\n"))
    lines = head + [f'\t<vehicle id="{g["id"]}:{m}" type="{t}"/>' for g in agents for m, t in VEHICLE_MODES.items()]
    lines += ["</vehicleDefinitions>", ""]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_config(scenario, out):
    tree = ET.parse(os.path.join(scenario, "neuchatel_config.xml"))
    modules = {m.get("name"): m for m in tree.getroot().iter("module")}

    def param(module, name):
        return next(p for p in modules[module].iter("param") if p.get("name") == name)

    replaced = set()
    for module, (name, value) in FILES.items():
        p = param(module, name)
        p.set("value", value)
        replaced.add(id(p))

    # All other relative input paths point into the scenario folder
    for p in tree.getroot().iter("param"):
        value = p.get("value") or ""
        if id(p) in replaced or not value or value == "null":
            continue
        parts = value.split(";")
        full = [os.path.abspath(os.path.join(scenario, v)) for v in parts]
        if all(os.path.isfile(f) for f in full):
            p.set("value", ";".join(full))

    param("controller", "lastIteration").set("value", "2")
    param("controller", "outputDirectory").set("value", "output")
    param("controller", "writeEventsInterval").set("value", "1")
    for s in modules["replanning"].iter("parameterset"):
        values = {p.get("name"): p for p in s.iter("param")}
        if "subpopulation" in values and values["subpopulation"].get("value") not in (None, "null"):
            continue
        name = values["strategyName"].get("value")
        if name == "DiscreteModeChoice":
            values["weight"].set("value", "0.5")
        elif name == "KeepLastSelected":
            values["weight"].set("value", "0.45")
    # MATSim reads the config version from the DOCTYPE, which ElementTree drops
    with open(os.path.join(out, "config_synthetic.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">\n')
        f.write(ET.tostring(tree.getroot(), encoding="unicode"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario")
    ap.add_argument("--shuttle-inputs")
    ap.add_argument("--out")
    ap.add_argument("--agents", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--initial-mode", default="mixed",
                    help="mode of all legs in the initial plans; 'mixed' = shuttle, walk or pt as described above")
    ap.add_argument("--baseline-output", action="store_true",
                    help="also write the stand-in for the baseline outputs into --out/baseline_output")
    ap.add_argument("--shuttle-mode", default="shuttle",
                    help="mode of the Entre-deux-Lacs shuttle in the initial plans (shuttle_edl in combined runs)")
    ap.add_argument("--lelocle-stops", help="MATSim stops file of the Le Locle shuttle: also invent agents there")
    ap.add_argument("--lelocle-agents", type=int, default=0)
    ap.add_argument("--lelocle-mode", default="shuttle_lelocle", help="mode of the Le Locle shuttle")
    ap.add_argument("--check-cloned", help="check this cloned agents file instead of writing a scenario")
    ap.add_argument("--expected-persons", type=int)
    args = ap.parse_args()

    if args.check_cloned:
        sys.exit(0 if check_cloned(args.check_cloned, args.expected_persons) else 1)
    if not (args.scenario and args.shuttle_inputs and args.out):
        ap.error("--scenario, --shuttle-inputs and --out are required")
    os.makedirs(args.out, exist_ok=True)

    stops = pd.read_csv(os.path.join(args.shuttle_inputs, "shuttle_stops.csv"))
    rng = np.random.default_rng(args.seed)
    agents = invent_agents(stops, args.agents, rng, args.shuttle_mode)
    if args.lelocle_stops and args.lelocle_agents > 0:
        agents += invent_lelocle_agents(read_stops_xml(args.lelocle_stops), args.lelocle_agents, rng,
                                        SYNTHETIC_ID_START + args.agents, args.lelocle_mode)
    if args.initial_mode != "mixed":
        for g in agents:
            g["mode"] = args.initial_mode
    write_agents(agents, os.path.join(args.out, FILES["plans"][1]))
    write_homes(agents, os.path.join(args.out, FILES["households"][1]))
    write_vehicles(agents, os.path.join(args.scenario, "neuchatel_vehicles.xml.gz"),
                   os.path.join(args.out, FILES["vehicles"][1]))
    write_config(args.scenario, args.out)
    for name in ("shuttle_stops.xml", "fleet_2.xml", "feeder_station_ids.txt"):
        shutil.copy(os.path.join(args.shuttle_inputs, name), args.out)

    if args.baseline_output:
        baseline = os.path.join(args.out, "baseline_output")
        os.makedirs(baseline, exist_ok=True)
        write_agents(agents, os.path.join(baseline, FILES["plans"][1]), np.random.default_rng(args.seed + 1))
        for key in ("households", "vehicles"):
            shutil.copy(os.path.join(args.out, FILES[key][1]), baseline)
        print(f"stand-in for the baseline outputs written to {baseline}")

    kinds = pd.Series([(g["mode"] + " start" if g["mode"].startswith("shuttle") else g["act"] + " " + g["mode"])
                       for g in agents])
    print(f"{len(agents)} invented agents written to {args.out}")
    print(kinds.value_counts().to_string())


if __name__ == "__main__":
    main()
