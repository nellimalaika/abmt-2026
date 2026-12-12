"""Counts of aborted agents and rejected shuttle requests in a run's events, for the combined analysis.

Reads output_events.xml.gz (the last iteration) and writes event_summary.csv next to it, or to --out:

  type,leg_mode,hour,count
  stuckAndAbort,shuttle_edl,9,2
  PassengerRequest rejected,shuttle_lelocle,11,1

- stuckAndAbort: an agent that could not continue its day (MATSim removes it). Leg mode from the event's
  legMode attribute.
- PassengerRequest rejected: a shuttle request the dispatcher could not serve within the promise. Until the
  combined runs every rejection aborted its agent; since then (12 December) the traveller goes on with a
  substitute trip and only stays aborted where no route is found (shuttle_substitutes.csv in the run's output
  counts both). Leg mode = the event's mode attribute.

Only counts are written, no person, vehicle or link IDs (the events hold person IDs; they are read and
dropped). Standard library only, so it runs on Piora without the analysis environment. Read by
combined/common.py (read_event_summary).

Usage: python3 event_summary.py <run output folder> [--out <file>]
"""

import argparse
import collections
import csv
import gzip
import os
import xml.etree.ElementTree as ET

TYPES = {"stuckAndAbort": "legMode", "PassengerRequest rejected": "mode"}


def summarise(events_path):
    counts = collections.Counter()
    with gzip.open(events_path, "rb") as f:
        for _, element in ET.iterparse(f, events=("end",)):
            if element.tag == "event":
                kind = element.get("type")
                if kind in TYPES:
                    mode = element.get(TYPES[kind]) or "unknown"
                    hour = int(float(element.get("time", "0")) // 3600)
                    counts[(kind, mode, hour)] += 1
            element.clear()
    return counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--out")
    args = ap.parse_args()

    events = os.path.join(args.run_dir, "output_events.xml.gz")
    counts = summarise(events)
    out = args.out or os.path.join(args.run_dir, "event_summary.csv")
    with open(out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["type", "leg_mode", "hour", "count"])
        for (kind, mode, hour), n in sorted(counts.items()):
            writer.writerow([kind, mode, hour, n])

    totals = collections.Counter()
    for (kind, mode, _), n in counts.items():
        totals[(kind, mode)] += n
    print(f"{out}: " + (", ".join(f"{k} {m} {n}" for (k, m), n in sorted(totals.items())) or "no aborts, no rejections"))


if __name__ == "__main__":
    main()
