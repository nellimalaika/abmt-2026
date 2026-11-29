"""Step16: scheduled PT supply and simulated on-board occupancy per line, time window and stop pair.

Uses existing simulation outputs only (transit schedule, transit vehicles,
network, pt_passenger_counts, pt_link_volumes, config). No person records are
read. Results are simulated demand of the supplied 10% run, not observed
passenger counts. See _abmt_pt_occupancy.py for the exact definitions.
"""
import argparse
import os
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
import numpy as np

import _abmt_counts_io as io
import _abmt_pt as core
import _abmt_pt_occupancy as occ
from abmt_common import data_root, boundary, output, write_method

SPECIAL_MAX_DEPARTURES = 5      # fewer scheduled departures per day: special/school/night service
DETOUR_FLAG_RATIO = 1.5         # line-level network/crow-fly length ratio above which mapping is flagged
MATSIM = '#ff7f0e'


def file_in(candidates):
    found = [Path(p) for p in candidates if Path(p).is_file()]
    if not found:
        raise FileNotFoundError('A required existing simulation file is missing; inspect the paths in README.md.')
    return found[0]


def flag_lines(table):
    t = table.copy()
    t['flag_special_service'] = t.departures < SPECIAL_MAX_DEPARTURES
    t['flag_rail_replacement'] = t.line_name.astype(str).str.upper().eq('EV')
    t['flag_network_detour'] = t.network_to_crow_length_ratio > DETOUR_FLAG_RATIO
    return t


# ------------------------------------------------------------------ figures

def plot_supply_vs_load(lines, path):
    data = lines[(lines['mode'] == 'bus') & ~lines.flag_special_service & ~lines.flag_rail_replacement]
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    ax.scatter(data.vehicle_hours, data.mean_load_crow_scaled, s=28, color=MATSIM, zorder=3)
    for r in data.itertuples():
        ax.annotate(str(r.line_name), (r.vehicle_hours, r.mean_load_crow_scaled), xytext=(3, 3),
                    textcoords='offset points', fontsize=8)
    ax.set_xscale('log')
    ax.set(xlabel='Scheduled vehicle-hours per weekday (log scale)', ylabel='Mean passengers on board (scaled)',
           title='Bus lines: supply vs. simulated mean load')
    ax.grid(alpha=.2)
    fig.text(.5, .01, 'Simulated 10% sample scaled ×10 · load weighted by straight-line stop distance',
             ha='center', fontsize=8)
    fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_window_heatmap(windows, lines, path):
    keep = lines[(lines['mode'] == 'bus') & ~lines.flag_special_service & ~lines.flag_rail_replacement]
    order = keep.sort_values('mean_load_crow_scaled').line_name.astype(str).tolist()
    cols = [w for w in core.WINDOWS if w not in {'unknown_time'}]
    grid = (windows[windows['mode'] == 'bus'].assign(line_name=lambda d: d.line_name.astype(str))
            .pivot_table(index='line_name', columns='time_window', values='mean_load_crow_scaled')
            .reindex(index=order, columns=cols))
    deps = (windows[windows['mode'] == 'bus'].assign(line_name=lambda d: d.line_name.astype(str))
            .pivot_table(index='line_name', columns='time_window', values='departures')
            .reindex(index=order, columns=cols))
    fig, ax = plt.subplots(figsize=(7.2, max(4, .24 * len(order) + 1.2)))
    im = ax.imshow(grid.values, aspect='auto', cmap='YlOrRd', vmin=0, vmax=np.nanpercentile(grid.values, 95))
    ax.set_xticks(range(len(cols)), core.WINDOW_LABELS[:len(cols)])
    ax.set_yticks(range(len(order)), order, fontsize=7)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            if np.isnan(grid.values[i, j]):
                continue
            ax.text(j, i, f'{grid.values[i, j]:.0f}', ha='center', va='center', fontsize=6,
                    color='black' if grid.values[i, j] < np.nanpercentile(grid.values, 70) else 'white')
            if deps.values[i, j] < 3:
                ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, hatch='///', lw=0, alpha=.4))
    ax.set(xlabel='Departure time window', ylabel='Bus line (sorted by all-day mean load)',
           title='Mean passengers on board by time window')
    fig.colorbar(im, ax=ax, fraction=.04, pad=.02, label='Passengers (scaled)')
    fig.text(.5, .005, 'Hatched: fewer than 3 departures in the window · empty: no service', ha='center', fontsize=7)
    fig.tight_layout(rect=(0, .02, 1, 1))
    fig.savefig(path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def draw_map(agg, stops, region_polygon, sample_size, path):
    agg = agg.copy()
    agg['daily_passengers_scaled'] = agg.load_sum / sample_size
    agg = agg.sort_values('daily_passengers_scaled')
    segs = [[(stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y'])]
            for a, b in zip(agg.from_stop, agg.to_stop)]
    values = agg.daily_passengers_scaled.to_numpy()
    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    polys = getattr(region_polygon, 'geoms', [region_polygon])
    for poly in polys:
        x, y = poly.exterior.xy
        ax.plot(x, y, color='.35', lw=.8)
    vmax = np.nanpercentile(values, 98) if len(values) else 1
    lc = LineCollection(segs, cmap='YlOrRd', norm=Normalize(0, vmax),
                        linewidths=.6 + 3.0 * np.clip(values / vmax, 0, 1))
    lc.set_array(values)
    ax.add_collection(lc)
    ax.set_aspect('equal'); ax.autoscale_view()
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title('Bus: simulated passengers per weekday between consecutive stops')
    fig.colorbar(lc, ax=ax, fraction=.035, pad=.02, label='Passengers per day (scaled)')
    ax.text(.5, -.02, 'Schematic straight lines between consecutive stops; each direction drawn separately · '
            'simulated 10% sample scaled ×10', ha='center', va='top', fontsize=7, transform=ax.transAxes)
    fig.savefig(path, dpi=180, bbox_inches='tight')
    plt.close(fig)
    return agg


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=None)
    parser.add_argument('--simulation-directory', type=Path)
    parser.add_argument('--sample-size', type=float)
    parser.add_argument('--min-pair-departures', type=int, default=5)
    args = parser.parse_args()
    base = (args.base or data_root()).expanduser().resolve()
    os.environ['ABMT_DATA_DIR'] = str(base)
    sim = args.simulation_directory or io.get_sim(base)
    folder = output('pt_occupancy')
    region = boundary()

    cfg, mods = io.read_config_modules(sim)
    sample = args.sample_size if args.sample_size is not None else core.number(mods.get('eqasim', {}).get('sampleSize'))
    if sample is None or not 0 < sample <= 1:
        raise ValueError('Sample size missing or invalid; pass --sample-size.')

    schedule = file_in([sim/'output_transitSchedule.xml.gz', sim/'output_transitSchedule.xml'])
    vehicles_file = file_in([sim/'output_transitVehicles.xml.gz', sim/'output_transitVehicles.xml'])
    network = file_in(io.network_candidates(sim))
    counts_file = file_in([sim/'pt_passenger_counts.csv.gz', sim/'pt_passenger_counts.csv'])
    volumes_file = next((p for p in [sim/'pt_link_volumes.csv.gz', sim/'pt_link_volumes.csv'] if p.is_file()), None)

    print('Reading schedule, vehicles and network...', flush=True)
    net = occ.read_network_links(network)
    vehicles = occ.read_vehicle_capacity(vehicles_file)
    stops, routes, deps = occ.read_schedule(schedule, region)
    geometry, geometry_audit = occ.segment_geometry(routes, stops, net)

    print('Reconstructing on-board loads from pt_passenger_counts...', flush=True)
    counts = occ.read_passenger_counts(counts_file)
    changes, count_audit = occ.stop_call_changes(counts, deps, routes)
    dep, seg = occ.departure_tables(deps, routes, stops, geometry, changes, vehicles, sample)

    checks = {
        'sample_size': sample,
        'departures': int(len(dep)),
        'departures_with_count_rows': int(dep.in_count_file.sum()),
        'count_file_rows': int(len(counts)),
        'count_rows_audit': count_audit,
        'boardings_sample_total': float(dep.boardings_sample.sum()),
        'alightings_sample_total': float(dep.alightings_sample.sum()),
        'departures_with_negative_load': int((dep.min_load_sample < 0).sum()),
        'departures_with_nonzero_final_load': int((dep.final_load_sample != 0).sum()),
        'segment_geometry': geometry_audit,
        'stops_total': len(stops), 'stops_inside': int(sum(v['inside'] for v in stops.values())),
    }
    if checks['departures_with_negative_load'] or checks['departures_with_nonzero_final_load']:
        print('WARNING: load reconstruction is not balanced for some departures; inspect pt_occupancy_checks.', flush=True)
    if volumes_file is not None:
        lv, missing = occ.link_volume_pkm(volumes_file, net)
        cmp = (dep.groupby('route_id').pkm_net_sample.sum().to_frame('from_counts')
               .join(lv.rename('from_link_volumes'), how='outer').fillna(0))
        checks['link_volume_crosscheck'] = {
            'basis': 'network-length pkm per route, sample units',
            'total_from_counts': float(cmp.from_counts.sum()),
            'total_from_link_volumes': float(cmp.from_link_volumes.sum()),
            'pearson_r_routes': float(cmp.corr().iloc[0, 1]),
            'max_abs_route_difference': float((cmp.from_counts - cmp.from_link_volumes).abs().max()),
            'link_rows_without_network_length': missing}
    else:
        checks['link_volume_crosscheck'] = 'pt_link_volumes not supplied'

    keys_line = ['line_id', 'line_name', 'mode']
    lines = flag_lines(occ.summarise(dep, keys_line, sample))
    line_dir = occ.summarise(dep, keys_line + ['direction'], sample)
    windows = occ.summarise(dep, keys_line + ['time_window'], sample)
    pairs_dir, peak_dir = occ.peak_section(seg, ['line_name', 'mode', 'direction'], sample, args.min_pair_departures)
    _, peak_win = occ.peak_section(seg, ['line_name', 'mode', 'direction', 'time_window'], sample, args.min_pair_departures)
    names = {k: v['name'] for k, v in stops.items()}
    for frame in (peak_dir, peak_win):
        frame['peak_from_name'] = frame.peak_from_stop.map(names)
        frame['peak_to_name'] = frame.peak_to_stop.map(names)
    line_dir = line_dir.merge(peak_dir, on=['line_name', 'mode', 'direction'], how='left')
    windows_dir = occ.summarise(dep, keys_line + ['direction', 'time_window'], sample).merge(
        peak_win, on=['line_name', 'mode', 'direction', 'time_window'], how='left')
    pairs_dir['from_name'] = pairs_dir.from_stop.map(names)
    pairs_dir['to_name'] = pairs_dir.to_stop.map(names)

    lines.sort_values(['mode', 'mean_load_crow_scaled']).to_csv(folder/'pt_occupancy_lines_allday.csv', index=False, float_format='%.4f')
    line_dir.to_csv(folder/'pt_occupancy_lines_direction.csv', index=False, float_format='%.4f')
    windows_dir.to_csv(folder/'pt_occupancy_lines_direction_window.csv', index=False, float_format='%.4f')
    pairs_dir.to_csv(folder/'pt_occupancy_stop_pairs.csv', index=False, float_format='%.4f')
    dep.drop(columns=['in_count_file']).to_csv(folder/'pt_occupancy_departures.csv', index=False, float_format='%.4f')

    print('Drawing figures...', flush=True)
    plot_supply_vs_load(lines, folder/'pt_bus_supply_vs_load.png')
    plot_window_heatmap(windows, lines, folder/'pt_bus_load_by_window.png')
    bus_pairs = (pairs_dir[pairs_dir['mode'] == 'bus'].groupby(['from_stop', 'to_stop'])
                 .agg(departures=('departures', 'sum'), load_sum=('load_sum', 'sum')).reset_index())
    draw_map(bus_pairs, stops, region.context, sample, folder/'pt_bus_stop_pair_map.png')

    write_method(folder, {
        'pt_occupancy': {
            'unit': 'Scheduled departure; segment = consecutive stops of its route.',
            'load': 'Cumulative boardings minus alightings per vehicle from pt_passenger_counts; stop calls without '
                    'passenger change and departures absent from the file contribute zero.',
            'length_primary': 'Straight-line LV95 distance between consecutive stop facilities.',
            'length_sensitivity': 'Network link lengths of the route; inflated where bus routes are mapped with detours.',
            'mean_load': 'Sum(load x length) / sum(length) over departures of the group, divided by sampleSize.',
            'productivity': 'Boardings (scaled) per scheduled vehicle-hour (first departure to last arrival offset).',
            'peak_section': f'Max over stop pairs of mean load per departure; pairs need >= {args.min_pair_departures} departures.',
            'capacity': 'Scenario vehicle types; all buses are generic (70 seats, 0 standing). Load factors are therefore not line-specific.',
            'sampling': 'Departure-level values are dominated by 10% sampling noise. Zero-boarding shares are compared with a Poisson expectation as a diagnostic.',
            'flags': {'special_service_lt_departures': SPECIAL_MAX_DEPARTURES, 'rail_replacement': 'line name EV',
                      'network_detour_ratio_gt': DETOUR_FLAG_RATIO},
            'interpretation': 'Simulated demand of one weekday; not observed passenger counts.'},
        'pt_occupancy_checks': checks})
    print('Saved PT occupancy aggregates to', folder, flush=True)


if __name__ == '__main__':
    main()
