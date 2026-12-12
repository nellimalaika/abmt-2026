"""Decision 3 evidence: how many PT trips have a first wait or a transfer wait above 60 minutes.

Reads only the agreed output_legs / output_trips files of the given run folders and prints
aggregates (no person ids). Usage: python transfer_waits.py RUN_DIR [RUN_DIR ...]
"""
import sys

import pandas as pd

THRESH = 3600.0


def to_sec(s):
    if pd.isna(s):
        return float("nan")
    if isinstance(s, (int, float)):
        return float(s)
    h, m, sec = str(s).split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


for run in sys.argv[1:]:
    legs = pd.read_csv(f"{run}/output_legs.csv.gz", sep=";",
                       usecols=["trip_id", "dep_time", "wait_time", "mode", "transit_line"])
    trips = pd.read_csv(f"{run}/output_trips.csv.gz", sep=";", usecols=["trip_id", "dep_time"])
    pt = legs[legs["transit_line"].notna()].copy()
    pt["wait_s"] = pt["wait_time"].map(to_sec)
    pt["dep_s"] = pt["dep_time"].map(to_sec)
    pt = pt.sort_values(["trip_id", "dep_s"])
    pt["k"] = pt.groupby("trip_id").cumcount()
    first = pt[pt.k == 0].set_index("trip_id")["wait_s"]
    later = pt[pt.k > 0].groupby("trip_id")["wait_s"].max()
    n_pt = pt["trip_id"].nunique()
    n_trips = len(trips)
    n_first = int((first > THRESH).sum())
    n_transfer = int((later > THRESH).sum())
    only_transfer = int(((later > THRESH) & ~(first.reindex(later.index) > THRESH)).sum())
    n_with_transfer = int((pt.groupby("trip_id").k.max() > 0).sum())
    trips["dep_s"] = trips["dep_time"].map(to_sec)
    hit = later[later > THRESH].index
    hours = (trips.set_index("trip_id").loc[hit, "dep_s"] // 3600).astype(int).value_counts().sort_index()
    lines = pt[(pt.k > 0) & (pt.wait_s > THRESH)]["transit_line"].value_counts().head(8)
    print(f"== {run.rstrip('/').split('/')[-1]} ==")
    print(f"trips {n_trips}; with a PT leg {n_pt} ({n_pt / n_trips:.2%}); with a transfer {n_with_transfer}")
    print(f"first wait > 60 min: {n_first} ({n_first / n_pt:.2%} of PT trips)")
    print(f"a transfer wait > 60 min: {n_transfer} ({n_transfer / n_pt:.2%} of PT trips, "
          f"{n_transfer / max(n_with_transfer, 1):.2%} of trips with a transfer); "
          f"without a long first wait: {only_transfer}")
    print("  by departure hour:", dict(hours))
    print("  line boarded after the long wait:", dict(lines))
