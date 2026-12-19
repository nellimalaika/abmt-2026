"""Decision 9: winners and losers, only for the groups the shuttle affects, the same way in both areas.

Usage, from this folder in WSL (python = ~/projects/AgentBased/.venv/bin/python):

  python winners_losers.py --reference <reference run> --runs <run> [...] --out results/winners_losers
  python winners_losers.py --preset old --services lelocle --reference ../../../scenario_inputs/runs/lelocle_b0regel \
      --runs ../../../scenario_inputs/runs/lelocle_f8 --out results/old_lelocle_wl

Every trip is matched to the same trip in the reference (same person, same trip number; person ids stay
internal) and its door-to-door travel time (trav_time of output_trips.csv.gz, last iteration: walks and
waits included) is compared:
  faster: change <= -2 min;  same: a change of less than 2 min;  slower: change >= +2 min;
  not completed: the trip is missing in the run (its agent was aborted earlier that day).
2 min is our definition of a perceptible change (decision 7 of 12 December; a convention, not a literature
value; --band-min changes it).

Groups (decision 9):
- lost their bus (services with a removed line, i.e. Le Locle; decision 6 of 12 December): reference trips
  with a leg on one of the removed runs of line 92-342-j26-1, i.e. the 72 departures whose first departure
  lies between 09:00 and 15:00 (common.removed_departures, the runs of costs.py / removed_bus_runs.csv). A
  leg's run is its transit vehicle (every departure has its own vehicle). By the mode they use in the run.
  Losers are the slower and the not completed. The schedule comes from --reference-schedule (default: the
  reference's output_transitSchedule.xml.gz, else the scenario's input schedule). The trips that the earlier
  definition (boarding between 09:00 and 15:00) would add or leave out are counted in the table.
  Former riders whose shuttle request is rejected in the run appear as "rejected, substitute trip".
- gained an option (both): trips that use the shuttle in the run (main mode = the service's DRT or feeder
  mode), are not in the first group and are not substitute trips, by the mode they used in the reference.
- rejected, substitute trip (both; decisions 1b/1c of 12 December): trips whose shuttle request is rejected
  and whose rest is routed again from the pickup stop with the PT router (walking where nothing is better).
  Found by the rule of common.substitute_trips (a DRT-mode leg of distance 0). They are completed trips and
  are labelled faster / same / slower against the reference like the others; by substitute (PT or on foot)
  and by the mode used in the reference. trips_in_lost_bus_group gives the overlap with the first group.
  Runs before 12 December have none (a rejection aborted the agent).
- forced losers (both): agents aborted near the shuttle, i.e. persons with fewer completed trips than in the
  reference whose first missing trip has an end within the service's access radius and departs in its
  service window. All their missing trips are "not completed". Given next to it: the DRT module's
  rejections (last iteration) and, where the run has shuttle_substitutes.csv, the rejections that still
  aborted their agent because no route was found. In runs before 12 December every rejection aborted its
  agent. Agents can also be aborted near the shuttle for other reasons (stuck), which only the run's events
  can tell (event_summary.csv).
- shown for context, not a decision-9 group: agents cut short near the shuttle in the reference who finish
  their day in the run.
Other trips are not classified.

Robustness (decision 7): the counts are also given at the noise band and at 5 min
(winners_losers_robustness.csv; --robustness-min). The noise band is how much the trips of unaffected agents
change between the two runs: the 95th percentile (--band-percentile) of the absolute change of their matched
trips. Unaffected agents have no trip end within 5 km of any shuttle stop of the map, no trip on the removed
line and no freight or outside trip. noise_band.csv reports the percentiles for all unaffected trips and by
main mode. If the noise band is far below 2 min, every change counted is real, not chance.

Means and medians are given only for groups of at least 3 trips. Outputs in --out: winners_losers.csv,
winners_losers_robustness.csv, winners_losers.md, noise_band.csv. No person or trip id is written.
"""

import argparse
import os

import numpy as np
import pandas as pd

import common as cm

MIN_GROUP = 3
PERCENTILES = [50, 75, 90, 95, 97.5, 99]
LOST = "lost their bus"
SUBSTITUTE = "rejected, substitute trip"
FORCED = "forced losers (aborted near the shuttle)"
SUBSTITUTE_LABEL = {"pt": "rejected, substitute trip by PT", "walk": "rejected, substitute trip on foot"}


def noise(ref, run, control):
    """Changes in travel time (s) of the unaffected agents' trips, completed in both runs."""
    r = ref[ref.person.isin(control) & ~ref.main_mode.isin(cm.NOT_TRAVEL)]
    m = r[["trip_id", "trav_time", "main_mode"]].merge(run[["trip_id", "trav_time", "main_mode"]], on="trip_id",
                                                     suffixes=("_ref", "_run"))
    m["change"] = m.trav_time_run - m.trav_time_ref
    return m


def noise_rows(m, name):
    rows = []
    for mode, g in [("all", m)] + [(str(k), g) for k, g in m.groupby(m.main_mode_ref.astype(str), observed=True)
                                   if len(g) >= 100]:
        a = g.change.abs() / 60.0
        row = dict(run=name, main_mode_reference=mode, trips=len(g), share_unchanged=float((g.change == 0).mean()),
                   share_mode_changed=float((g.main_mode_ref.astype(str) != g.main_mode_run.astype(str)).mean()),
                   central95_low_min=float(np.percentile(g.change / 60.0, 2.5)),
                   central95_high_min=float(np.percentile(g.change / 60.0, 97.5)))
        row.update({f"abs_p{p:g}_min": float(np.percentile(a, p)) for p in PERCENTILES})
        rows.append(row)
    return rows


def label(change, band):
    """faster / same / slower / not completed, from the change in seconds (NaN = not completed)."""
    return np.select([np.isnan(change), change <= -band, change >= band], ["not completed", "faster", "slower"], "same")


def counts(change, band):
    lab = label(change, band)
    return dict(faster=int((lab == "faster").sum()), same=int((lab == "same").sum()),
                slower=int((lab == "slower").sum()), not_completed=int((lab == "not completed").sum()))


def group_row(name, service, group, subgroup, trips, bands):
    """One table row: counts per label at the definition band (the first of bands), mean / median change for
    trips completed in both runs, and under 'robust' the counts at every band."""
    change = trips.change.to_numpy(dtype=float)
    done = trips[~np.isnan(change)]
    first = next(iter(bands.values()))
    row = dict(run=name, service=service, group=group, subgroup=subgroup, trips=len(trips),
               persons=trips.person.nunique(), **counts(change, first))
    if len(done) >= MIN_GROUP:
        row.update(mean_change_min=done.change.mean() / 60.0, median_change_min=done.change.median() / 60.0,
                   mean_time_reference_min=done.trav_time_ref.mean() / 60.0,
                   mean_time_run_min=done.trav_time_run.mean() / 60.0)
    row["robust"] = [dict(run=name, service=service, group=group, subgroup=subgroup, band=b, band_min=s / 60.0,
                          trips=len(trips), **counts(change, s)) for b, s in bands.items()]
    return row


def mode_label(mode, service, later_on_line=False):
    m = str(mode)
    if m == service.drt_mode:
        return "shuttle only"
    if m == service.feeder_mode:
        return "shuttle + train"
    if m == "pt" and service.removed_line:
        return "PT, still on line 342 (a run not removed)" if later_on_line else "PT, other lines"
    return m


def evaluate(name, ref, run, ref_dir, run_dir, service, bands, line_legs, subs, substitutes_file):
    """Rows of one run and service. subs: substitute trips of the run (common.substitute_trips);
    substitutes_file: the run's shuttle_substitutes.csv or None."""
    rows = []
    pairs = ref[["person", "trip_id", "trav_time", "main_mode"]].merge(
        run[["trip_id", "trav_time", "main_mode"]], on="trip_id", how="left", suffixes=("_ref", "_run"))
    pairs["change"] = pairs.trav_time_run - pairs.trav_time_ref
    in_a = set()
    kind = dict(zip(subs.trip_id[subs.service == service.key], subs.substitute[subs.service == service.key]))

    # Lost their bus: trips on the removed runs
    if service.removed_line:
        trips = set(line_legs.trip_id[line_legs.removed_run])
        in_a = trips
        a = pairs[pairs.trip_id.isin(trips)].copy()
        run_legs = cm.line_legs(run_dir, service.removed_line)
        later = set(run_legs.trip_id[run_legs.trip_id.isin(trips)])
        a["sub"] = [("not completed" if pd.isna(m) else SUBSTITUTE_LABEL[kind[t]] if t in kind
                     else mode_label(m, service, t in later))
                    for t, m in zip(a.trip_id, a.main_mode_run)]
        rows.append(group_row(name, service.key, LOST, "all", a, bands))
        for sub, g in sorted(a.groupby("sub"), key=lambda kv: -len(kv[1])):
            rows.append(group_row(name, service.key, LOST, sub, g, bands))
        # Against the earlier definition (boarding between 09:00 and 15:00)
        defs = cm.group_definitions(line_legs)
        by_time = set(line_legs.trip_id[line_legs.in_window])
        for sub, ids in (("by boarding time 09-15 as well", trips & by_time),
                         ("only by removed run (boarding at 15:00 or later)", trips - by_time),
                         ("not in the group: boarding 09-15 on a run not removed", by_time - trips)):
            row = group_row(name, service.key, LOST + " (definition check)", sub, pairs[pairs.trip_id.isin(ids)], bands)
            row.pop("robust")
            rows.append(row)
        assert defs["trips_by_removed_run"] == len(trips)

    def against_reference(selected):
        """Run trips merged with the reference; change NaN = the trip was not completed in the reference."""
        t = selected[["trip_id", "person", "trav_time", "main_mode"]].merge(
            ref[["trip_id", "trav_time", "main_mode"]], on="trip_id", how="left", suffixes=("_run", "_ref"))
        t["change"] = t.trav_time_run - t.trav_time_ref
        t["from"] = ["not completed in the reference" if pd.isna(m) else f"from {mode_label(m, service)}"
                     for m in t.main_mode_ref]
        return t

    def group_rows(group, t, subgroups):
        # A trip completed only in the run is not 'not completed': it gets its own row
        done = t[~t.trav_time_ref.isna()]
        out = [group_row(name, service.key, group, "all (completed in both runs)", done, bands)]
        for column in subgroups:
            for sub, g in sorted(done.groupby(column), key=lambda kv: -len(kv[1])):
                out.append(group_row(name, service.key, group, sub, g, bands))
        out.append(dict(run=name, service=service.key, group=group, subgroup="not completed in the reference",
                        trips=int(t.trav_time_ref.isna().sum()), persons=t[t.trav_time_ref.isna()].person.nunique()))
        return out

    # Gained an option: shuttle trips that are not substitutes and not in the first group
    b = against_reference(run[run.main_mode.isin(service.modes) & ~run.trip_id.isin(in_a)
                              & ~run.trip_id.isin(set(kind))])
    rows += group_rows("gained an option", b, ["from"])

    # Rejected, substitute trip (decisions 1b/1c): completed trips, labelled like the others. Left out for runs
    # before 12 December, which have neither substitute trips nor shuttle_substitutes.csv.
    if kind or substitutes_file is not None:
        c = against_reference(run[run.trip_id.isin(set(kind))])
        c["substitute"] = [SUBSTITUTE_LABEL[kind[t]].replace("rejected, substitute trip", "substitute")
                           for t in c.trip_id]
        c_rows = group_rows(SUBSTITUTE, c, ["substitute", "from"])
        c_rows[0]["trips_in_lost_bus_group"] = int(c.trip_id.isin(in_a).sum())
        rows += c_rows

    # Forced losers: agents aborted near the shuttle
    n = cm.trip_counts(ref, run)
    stops = cm.read_stops(service.stops)
    d = n.run - n.ref
    for side, done, complete, group in (("run", n.run[d < 0], ref, FORCED),
                                        ("reference", n.ref[d > 0], run,
                                         "context: cut short near the shuttle in the reference, finish in the run")):
        fm = cm.first_missing(complete, done)
        persons = set(fm.person[cm.near_service(fm, service, stops)])
        if side == "run":
            lost = pairs[pairs.person.isin(persons) & pairs.trav_time_run.isna()]
            row = group_row(name, service.key, group, "all trips not completed", lost, bands)
            row["persons"] = len(persons)
            row["trips_in_lost_bus_group"] = int(lost.trip_id.isin(in_a).sum())
        else:
            back = run[run.person.isin(persons) & ~run.trip_id.isin(set(ref.trip_id))]
            row = dict(run=name, service=service.key, group=group, subgroup="trips completed only in the run",
                       trips=len(back), persons=len(persons))
        rows.append(row)
    cust = cm.drt_file(run_dir, "drt_customer_stats_{mode}.csv", service.drt_mode)
    rows.append(dict(run=name, service=service.key, group=FORCED,
                     subgroup="DRT rejections, last iteration (for comparison)",
                     persons=float(cust.iloc[-1].rejections) if cust is not None else np.nan))
    if substitutes_file is not None:
        f = substitutes_file[(substitutes_file.drt_mode == service.drt_mode)
                             & (substitutes_file.iteration == substitutes_file.iteration.max())]
        rows.append(dict(run=name, service=service.key, group=FORCED,
                         subgroup="rejections aborted, no substitute route (shuttle_substitutes.csv, last iteration)",
                         persons=float(f.travellers[f.outcome == "aborted"].sum())))
    events = cm.read_event_summary(run_dir)
    rows.append(dict(run=name, service=service.key, group=FORCED,
                     subgroup="shuttle aborts in event_summary.csv (leg mode = DRT mode)",
                     persons=float(events[events.leg_mode == service.drt_mode]["count"].sum())
                     if events is not None else np.nan))
    return rows


COUNTS = {"trips", "persons", "faster", "same", "slower", "not_completed", "trips_in_lost_bus_group"}


def markdown(table):
    cols = list(table.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]

    def cell(c, v):
        if isinstance(v, float) and np.isnan(v):
            return ""
        if isinstance(v, float):
            return f"{v:.0f}" if c in COUNTS else f"{v:.1f}"
        return str(v)
    for r in table.itertuples(index=False):
        lines.append("| " + " | ".join(cell(c, v) for c, v in zip(cols, r)) + " |")
    return "\n".join(lines) + "\n"


def robustness_table(robust):
    """Faster / same / slower / not completed of each group's 'all' row, one column block per band."""
    r = pd.DataFrame(robust)
    r = r[r.subgroup.str.startswith("all")]
    r["cell"] = [f"{a} / {b} / {c} / {d}" for a, b, c, d in zip(r.faster, r.same, r.slower, r.not_completed)]
    return r.pivot_table(index=["run", "service", "group", "trips"], columns="band", values="cell", aggfunc="first",
                         sort=False).reset_index()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cm.add_common_args(ap)
    ap.add_argument("--band-min", type=float, default=2.0,
                    help="'same' = a change of less than this many minutes (default 2, decision 7)")
    ap.add_argument("--robustness-min", type=float, nargs="*", default=[5.0],
                    help="further fixed bands for the robustness line, in minutes (default 5)")
    ap.add_argument("--band-percentile", type=float, default=95.0,
                    help="percentile of the unaffected trips' absolute change that sets the noise band (default 95)")
    ap.add_argument("--reference-schedule", help="schedule with the removed runs (default: the reference's "
                                                 "output_transitSchedule.xml.gz, else the scenario's input schedule)")
    args = ap.parse_args()
    services, everything = cm.service_map(args)
    os.makedirs(args.out, exist_ok=True)

    print(f"reading the reference {cm.run_name(args.reference)}", flush=True)
    ref = cm.read_trips(args.reference)
    schedule = args.reference_schedule or cm.reference_schedule(args.reference, args.scenario)
    line_legs = {k: cm.removed_line_legs(args.reference, s, schedule) for k, s in services.items() if s.removed_line}
    on_line = set().union(*[set(l.trip_id) for l in line_legs.values()]) if line_legs else set()
    control = cm.unaffected_persons(ref, everything, on_line)

    rows, robust, noise_table, sentences = [], [], [], []
    for run_dir in args.runs:
        name = cm.run_name(run_dir)
        print(f"reading {name}", flush=True)
        run = cm.read_trips(run_dir)
        subs = cm.substitute_trips(run_dir, services)
        substitutes_file = cm.read_shuttle_substitutes(run_dir)
        print(f"{name}: {len(subs)} substitute trips after a rejection"
              + ("" if substitutes_file is not None else " (no shuttle_substitutes.csv)"), flush=True)
        m = noise(ref, run, control)
        noise_s = float(np.percentile(m.change.abs(), args.band_percentile))
        bands = {f"{args.band_min:g} min (definition)": args.band_min * 60.0,
                 f"noise band, ±{noise_s / 60.0:.2f} min": noise_s}
        bands.update({f"{b:g} min": b * 60.0 for b in args.robustness_min})
        noise_table += [dict(r, noise_band_min=noise_s / 60.0, band_used_min=args.band_min) for r in noise_rows(m, name)]
        for k, s in services.items():
            for row in evaluate(name, ref, run, args.reference, run_dir, s, bands, line_legs.get(k), subs,
                                substitutes_file):
                robust += row.pop("robust", [])
                row["band_min"] = args.band_min
                rows.append(row)
        if noise_s < args.band_min * 60.0 / 4:
            sentences.append(f"{name}: the noise band (±{noise_s / 60.0:.2f} min, the change {args.band_percentile:g}% "
                             f"of unaffected trips stay within) is far below {args.band_min:g} min, so every change "
                             "counted is real, not chance.")
        else:
            sentences.append(f"{name}: WARNING: the noise band (±{noise_s / 60.0:.2f} min) is not far below "
                             f"{args.band_min:g} min; changes near the threshold may be chance.")
        print(sentences[-1])
        del run

    table = pd.DataFrame(rows)
    order = ["run", "service", "group", "subgroup", "trips", "persons", "faster", "same", "slower", "not_completed",
             "mean_change_min", "median_change_min", "mean_time_reference_min", "mean_time_run_min", "band_min",
             "trips_in_lost_bus_group"]
    table = table[[c for c in order if c in table]]
    table.to_csv(os.path.join(args.out, "winners_losers.csv"), index=False)
    pd.DataFrame(robust).to_csv(os.path.join(args.out, "winners_losers_robustness.csv"), index=False)
    pd.DataFrame(noise_table).to_csv(os.path.join(args.out, "noise_band.csv"), index=False)
    rob = robustness_table(robust)
    with open(os.path.join(args.out, "winners_losers.md"), "w", encoding="utf-8") as f:
        f.write(f"Trips compared with the same trip in the reference (last iteration). Faster or slower: a change "
                f"in door-to-door time of {args.band_min:g} min or more (our definition of a perceptible change, a "
                "convention, not a literature value); same: less. Definitions in the docstring of winners_losers.py."
                "\n\n" + markdown(table.drop(columns=["band_min"])))
        f.write("\nRobustness: faster / same / slower / not completed of each group at other thresholds.\n\n"
                + markdown(rob) + "\n" + "\n".join(sentences) + "\n")
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 60)
    print(table.drop(columns=["run"] if len(args.runs) == 1 else []).round(1).to_string(index=False))
    print("\n== robustness: faster / same / slower / not completed")
    print(rob.to_string(index=False))
    print("\n== noise band: absolute change of unaffected trips (min)")
    print(pd.DataFrame(noise_table).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
