"""Calibration of the shuttle constant: shuttle demand against the constant, from the 10% runs of
jobs/piora/calibration.sh (one run per constant, plus one with the main runs' setting).

Question: which shuttle constant (ShuttleConfigGroup.alpha_u) brings shuttle demand to a target rate?

Definitions:
- Demand = requests to the shuttle per day (rides + rejections, drt_customer_stats_shuttle.csv), the trips the
  agents chose. In the 10% runs the fleet of 6 vehicles serves a tenth of the main runs' demand, so hardly any
  request is rejected and requests = rides. In a cloned run, rides = requests minus rejections.
- Scale: x 1 / eqasim sampleSize (10 for the 10% runs), as in shuttle_results.py.
- Averaging: mean over the last LAST_ITERATIONS iterations (default 41-60). Only 5% or fewer of the agents
  re-choose per iteration by then, and demand hardly moves (requests_sd), so this spread says nothing about
  how certain a run's demand is.
- Counting noise (requests_noise, the bars in the figure): which agents end up choosing the shuttle is random,
  so a run's count is treated as a Poisson count of the sample: sd = sqrt(unscaled count), scaled back. At 10%
  this matters: a run at constant -3 has about 6 requests a day before scaling (+/- 40%).
- Shuttle-only and shuttle + train trips per day: the modes' shares in modestats.csv (per iteration) x the
  number of trips in output_trips.csv (last iteration, only the main_mode column is read). modestats counts
  the trips in the plans, so these are the trips chosen, including later trips of travellers aborted after a
  rejection (main run f6: about 1,030 chosen against 1,001 requests).
- Per 1,000 residents: requests per day / RESIDENTS x 1,000. RESIDENTS = model residents of the study area
  (10% sample x 10, shuttle_progress.md); the same basis as the Kelheim comparison in shuttle_main_runs.md.
- Settings of a run: alpha_u, valueStationWait and valueTransfer of its shuttle config group
  (output_config.xml). Runs before commit 2ade887 (main runs f2-f8) have neither term: read as off.
- Fit: ln(requests per day) = a + b x constant, by least squares weighted by the counting noise (sqrt of the
  unscaled count), over the runs with the same settings (default: station wait and transfer on). While the
  shuttle's share of a traveller's options is small, a logit model gives b close to 1 (demand x
  exp(constant)); travellers for whom the shuttle is by far the best option react less, so b below 1 and a
  curve that flattens at very negative constants are plausible. Constant for a target T: (ln T - a) / b,
  with a 90% range from refitting to counts drawn again (Poisson) from each run's count.
- Interpolated constant: log-linear between the two runs whose demand lies on either side of the target;
  closer to the data where the points curve, but it uses only two runs.

Inputs: one folder per run, as gathered by jobs/piora/collect_outputs.sh, e.g. ../../scenario_inputs/runs/cal_c0.

Usage, from this folder:

  python calibration_results.py --runs ../../scenario_inputs/runs \
      --calibration cal_c0 cal_c-0.5 cal_c-1 cal_c-2 cal_c-3 cal_c0_asmain --compare f6 \
      --out results/calibration

  --compare: runs shown for comparison only (e.g. the cloned main run f6), never fitted.
  --target-per-1000: targets in requests per day per 1,000 residents (default: 5, Kelheim's 9.4, 20, 40).

Outputs in --out: calibration_runs.csv, calibration_iterations.csv, calibration_fit.csv,
calibration_targets.csv, calibration_fit.png, calibration_iterations.png.
"""

import argparse
import os
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import shuttle_results as sr

RESIDENTS = 8390                     # model residents of the study area (10% sample x 10)
KELHEIM_PER_1000 = 159 / 17000 * 1000  # 159 passengers a day, about 17,000 residents (Schlenther & Nagel 2025)
LAST_ITERATIONS = 20
DEFAULT_TARGETS = (5.0, KELHEIM_PER_1000, 20.0, 40.0)
TEXT, GRID = "#333333", "#DDDDDD"


def shuttle_settings(run_dir):
    """Constant and the two feeder terms of the run's shuttle config group."""
    root = ET.parse(os.path.join(run_dir, "output_config.xml")).getroot()
    values = {}
    for module in root.iter("module"):
        if module.get("name") == "shuttle":
            values = {p.get("name"): p.get("value") for p in module.iter("param")}
    if not values:
        raise SystemExit(f"{run_dir}: no shuttle config group (a reference run?)")
    return dict(constant=float(values.get("alpha_u", 0.0)),
                station_wait=values.get("valueStationWait", "false") == "true",
                transfer=values.get("valueTransfer", "false") == "true")


def setting_label(row):
    terms = [name for name, on in (("station wait", row.station_wait), ("transfer", row.transfer)) if on]
    return " + ".join(terms) if terms else "neither term (main runs' setting)"


def per_iteration(run_dir, run, scale):
    """Per iteration: requests, rides, rejections, shuttle-only and shuttle + train trips per day (scaled)."""
    stats = sr.iteration_stats(run_dir, run)
    if "rides" not in stats:
        raise SystemExit(f"{run_dir}: no drt_customer_stats_shuttle.csv")
    trips = pd.read_csv(os.path.join(run_dir, "output_trips.csv.gz"), sep=";", usecols=["main_mode"])
    total = len(trips) * scale
    out = pd.DataFrame(dict(run=run, iteration=stats.iteration,
                            requests=(stats.rides + stats.rejections) * scale, rides=stats.rides * scale,
                            rejections=stats.rejections * scale,
                            shuttle_trips=stats.get("share_shuttle", 0.0) * total,
                            feeder_trips=stats.get("share_shuttle_feeder", 0.0) * total))
    out["requests_per_1000"] = out.requests / RESIDENTS * 1000.0
    return out


def summarise(iterations, settings, scale, last):
    """Mean (and sd) over the last iterations of each run."""
    rows = []
    for run, it in iterations.groupby("run", sort=False):
        window = it[it.iteration > it.iteration.max() - last]
        rows.append(dict(run=run, **settings[run], sample_size=1.0 / scale[run],
                         iterations=f"{window.iteration.min()}-{window.iteration.max()}",
                         requests_per_day=window.requests.mean(), requests_sd=window.requests.std(),
                         # counting noise of the sample: sqrt(n) of the unscaled count, scaled back
                         requests_noise=np.sqrt(window.requests.mean() / scale[run]) * scale[run],
                         requests_per_1000=window.requests_per_1000.mean(),
                         rejection_rate=window.rejections.sum() / window.requests.sum()
                         if window.requests.sum() > 0 else np.nan,
                         shuttle_trips_per_day=window.shuttle_trips.mean(),
                         feeder_trips_per_day=window.feeder_trips.mean()))
    runs = pd.DataFrame(rows)
    runs["setting"] = runs.apply(setting_label, axis=1)
    return runs


def fit_groups(runs):
    """Runs per setting that can be fitted: requests above 0 and at least two different constants."""
    for setting, group in runs.groupby("setting"):
        group = group[group.requests_per_day > 0].sort_values("constant")
        if group.constant.nunique() >= 2:
            yield setting, group


def weighted_fit(x, counts, scale):
    """ln(counts x scale) = a + b x, weighted by sqrt(counts) (counts = unscaled, Poisson: sd of ln = 1/sqrt)."""
    b, a = np.polyfit(x, np.log(counts * scale), 1, w=np.sqrt(counts))
    return a, b


def fit(runs):
    """ln(requests per day) = a + b x constant, per setting with at least two different constants. Weighted by
    the counting noise of the sample (see weighted_fit)."""
    rows = []
    for setting, group in fit_groups(runs):
        x, scale = group.constant.values, 1.0 / group.sample_size.values
        counts = group.requests_per_day.values / scale
        a, b = weighted_fit(x, counts, scale)
        residuals = np.log(group.requests_per_day.values) - (a + b * x)
        # chi-square of the residuals against the counting noise: about the degrees of freedom if the straight
        # line fits as well as the noise allows, much larger if the points curve
        chi2 = float(np.sum(counts * residuals ** 2))
        rows.append(dict(setting=setting, runs=len(group), a=a, b=b,
                         residual_sd=float(np.std(residuals, ddof=2)) if len(group) > 2 else np.nan,
                         chi2=chi2, dof=len(group) - 2, requests_at_0=float(np.exp(a))))
    return pd.DataFrame(rows)


def interpolate(group, per_day):
    """Constant for the target by log-linear interpolation between the two neighbouring runs around it."""
    x, y = group.constant.values, np.log(group.requests_per_day.values)
    for i in range(len(x) - 1):
        lo, hi = sorted((y[i], y[i + 1]))
        if lo <= np.log(per_day) <= hi and y[i] != y[i + 1]:
            return x[i] + (np.log(per_day) - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i])
    return np.nan


def constants_for_targets(runs, fits, targets, draws=2000, seed=1):
    """Per target: the constant from the fit and from interpolation, and a 90% range for the fitted constant
    from the counting noise (each run's count drawn again from a Poisson distribution, then refitted)."""
    rng = np.random.default_rng(seed)
    rows = []
    for setting, group in fit_groups(runs):
        f = fits[fits.setting == setting].iloc[0]
        x, scale = group.constant.values, 1.0 / group.sample_size.values
        counts = group.requests_per_day.values / scale
        refits = []
        for _ in range(draws):
            drawn = rng.poisson(counts)
            if (drawn > 0).all():
                refits.append(weighted_fit(x, drawn, scale))
        for t in targets:
            per_day = t * RESIDENTS / 1000.0
            spread = [(np.log(per_day) - a) / b for a, b in refits if b > 0]
            rows.append(dict(setting=setting, target_per_1000=t, target_requests_per_day=per_day,
                             constant_fit=(np.log(per_day) - f.a) / f.b,
                             constant_fit_p05=np.percentile(spread, 5), constant_fit_p95=np.percentile(spread, 95),
                             constant_interpolated=interpolate(group, per_day)))
    return pd.DataFrame(rows)


def tidy(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=TEXT, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def fit_figure(runs, fits, targets, out):
    """Requests per 1,000 residents against the constant (log scale), the fit and the targets."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    colours = dict(zip(sorted(runs.setting.unique(), key=lambda s: s.startswith("neither")), sr.RUN_COLOURS))
    for setting, group in runs.groupby("setting"):
        # other settings sit at the same constants as the fitted runs: shift them a little to keep both visible
        shift = 0.0 if colours[setting] == sr.RUN_COLOURS[0] else 0.08
        ax.errorbar(group.constant + shift, group.requests_per_1000, yerr=group.requests_noise / RESIDENTS * 1000.0,
                    fmt="o", ms=8, color=colours[setting], ecolor=colours[setting], elinewidth=1, capsize=3,
                    markeredgecolor="white", markeredgewidth=2, label=f"runs: {setting}", zorder=3)
    lo, hi = runs.constant.min() - 0.25, runs.constant.max() + 0.25
    xs = np.linspace(lo, hi, 50)
    for _, f in fits.iterrows():
        ax.plot(xs, np.exp(f.a + f.b * xs) / RESIDENTS * 1000.0, color=colours[f.setting], linewidth=2,
                label=f"fit: {f.setting} (slope {f.b:.2f})", zorder=2)
    for t in targets:
        ax.axhline(t, color="#888888", linewidth=1, linestyle=(0, (4, 3)), zorder=1)
        name = "Kelheim" if abs(t - KELHEIM_PER_1000) < 1e-9 else "target"
        ax.text(hi, t, f" {name} {t:.1f}", va="center", ha="left", fontsize=8, color=TEXT)
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_xlabel("Shuttle constant (alpha_u)", color=TEXT)
    ax.set_ylabel("Shuttle requests per day per 1,000 residents", color=TEXT)
    ax.set_title("Shuttle demand against the constant (10% runs, mean of the last iterations;\n"
                 "bars: counting noise of the sample)", fontsize=10, color=TEXT, loc="left")
    tidy(ax)
    ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def iterations_figure(iterations, runs, last, out):
    """Requests per day per iteration, one line per run, with the averaging window shaded."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    order = runs.sort_values("constant", ascending=False).run
    for colour, run in zip(sr.RUN_COLOURS, order):
        it = iterations[iterations.run == run]
        ax.plot(it.iteration, it.requests, color=colour, linewidth=2, label=run)
    end = iterations.iteration.max()
    ax.axvspan(end - last + 0.5, end + 0.5, color="#F2F2F2", zorder=0)
    ax.text(end - last + 1, ax.get_ylim()[1], "averaged", va="top", fontsize=8, color=TEXT)
    ax.set_xlabel("Iteration", color=TEXT)
    ax.set_ylabel("Shuttle requests per day (scaled)", color=TEXT)
    ax.set_title("Has demand settled? Requests per iteration", fontsize=10, color=TEXT, loc="left")
    tidy(ax)
    ax.legend(frameon=False, fontsize=8, ncol=2, labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", required=True, help="folder with one subfolder per run")
    ap.add_argument("--calibration", nargs="+", required=True, help="the 10%% calibration runs")
    ap.add_argument("--compare", nargs="*", default=[], help="runs shown for comparison only, never fitted")
    ap.add_argument("--target-per-1000", nargs="*", type=float, default=list(DEFAULT_TARGETS))
    ap.add_argument("--last-iterations", type=int, default=LAST_ITERATIONS)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    names = args.calibration + args.compare
    settings, scale, frames = {}, {}, []
    for run in names:
        run_dir = os.path.join(args.runs, run)
        settings[run] = shuttle_settings(run_dir)
        scale[run] = 1.0 / sr.sample_size(run_dir)
        frames.append(per_iteration(run_dir, run, scale[run]))
    iterations = pd.concat(frames, ignore_index=True)
    runs = summarise(iterations, settings, scale, args.last_iterations)
    calibration = runs[runs.run.isin(args.calibration)]
    fits = fit(calibration)
    targets = constants_for_targets(calibration, fits, args.target_per_1000) if not fits.empty else pd.DataFrame()

    iterations.to_csv(os.path.join(args.out, "calibration_iterations.csv"), index=False)
    runs.to_csv(os.path.join(args.out, "calibration_runs.csv"), index=False)
    fits.to_csv(os.path.join(args.out, "calibration_fit.csv"), index=False)
    targets.to_csv(os.path.join(args.out, "calibration_targets.csv"), index=False)
    if not fits.empty:
        fit_figure(calibration, fits, args.target_per_1000, os.path.join(args.out, "calibration_fit.png"))
    iterations_figure(iterations[iterations.run.isin(args.calibration)], calibration, args.last_iterations,
                      os.path.join(args.out, "calibration_iterations.png"))

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    print(runs.drop(columns=["station_wait", "transfer"]).round(2).to_string(index=False))
    if fits.empty:
        print("\nno fit: no setting has runs with two different constants")
    else:
        print("\n" + fits.round(3).to_string(index=False))
        print("\n" + targets.round(2).to_string(index=False))
    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
