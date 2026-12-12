#!/usr/bin/env python3
"""Le Locle: erfundene Agenten fuer den lokalen Probelauf der Piora-Kette (keine Personendaten).

Nutzt die Schreibfunktionen von synthetic_smoke_test.py (Entre-deux-Lacs) und erfindet nur die
Agenten anders: Wohnort bei einer Shuttle-Haltestelle in Le Locle, eine Tour Wohnen - Ziel -
Wohnen innerhalb der Shuttle-Betriebszeit (Abfahrt 09:15-11:00, Rueckfahrt 12:30-14:30).
Ziele: eine andere Shuttle-Haltestelle (lokale Fahrten) oder der Bahnhof Neuchatel
(Zubringer zur Bahn). Startmodi: pt oder walk.

Schreibt in --out dieselben Dateien wie synthetic_smoke_test.py (config_synthetic.xml,
synthetic_agents.xml.gz, synthetic_homes.xml.gz, synthetic_vehicles.xml.gz) und den Ersatz
fuer die Baseline-Ausgaben in --out/baseline_output. Aufruf: jobs/run_le_locle_smoke_test.sh.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import synthetic_smoke_test as base  # noqa: E402


def invent_agents(stops, n, rng):
    agents = []
    for i in range(n):
        home_stop = stops.iloc[rng.integers(len(stops))]
        r = rng.uniform(0, base.HOME_OFFSET_M)
        a = rng.uniform(0, 2 * np.pi)
        home = (home_stop.x + r * np.cos(a), home_stop.y + r * np.sin(a))
        if rng.random() < 0.6:
            other = stops[stops.id != home_stop.id]
            dest_stop = other.iloc[rng.integers(len(other))]
            dest = (dest_stop.x + rng.uniform(-100, 100), dest_stop.y + rng.uniform(-100, 100))
            act, mode = "work", ("pt" if rng.random() < 0.5 else "walk")
        else:
            dest, act, mode = base.NEUCHATEL_STATION, "work", "pt"
        car = rng.random() < 0.3
        agents.append(dict(
            id=str(base.SYNTHETIC_ID_START + i), home=home, dest=dest, act=act, mode=mode,
            leave=rng.uniform(9.25, 11.0) * 3600, back=rng.uniform(12.5, 14.5) * 3600,
            age=int(rng.integers(18, 75)), sex=rng.choice(["m", "f"]), car=car,
            subscriptions=rng.choice(["none", "HT", "GA", "VA"], p=[0.4, 0.4, 0.1, 0.1])))
    return agents


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--stops-file", required=True, help="Shuttle-Halte (drt_halte.xml)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--agents", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    stops = pd.DataFrame([dict(id=s.get("id"), x=float(s.get("x")), y=float(s.get("y")))
                          for s in ET.parse(args.stops_file).getroot().iter("stopFacility")])
    agents = invent_agents(stops, args.agents, np.random.default_rng(args.seed))
    files = base.FILES
    base.write_agents(agents, os.path.join(args.out, files["plans"][1]))
    base.write_homes(agents, os.path.join(args.out, files["households"][1]))
    base.write_vehicles(agents, os.path.join(args.scenario, "neuchatel_vehicles.xml.gz"),
                        os.path.join(args.out, files["vehicles"][1]))
    base.write_config(args.scenario, args.out)
    baseline = os.path.join(args.out, "baseline_output")
    os.makedirs(baseline, exist_ok=True)
    base.write_agents(agents, os.path.join(baseline, files["plans"][1]), np.random.default_rng(args.seed + 1))
    for key in ("households", "vehicles"):
        shutil.copy(os.path.join(args.out, files[key][1]), baseline)
    kinds = pd.Series([("Bahnhof Neuchatel " if g["dest"] == base.NEUCHATEL_STATION else "Le Locle ") + g["mode"]
                       for g in agents])
    print(f"{len(agents)} erfundene Agenten in {args.out}")
    print(kinds.value_counts().to_string())


if __name__ == "__main__":
    main()
