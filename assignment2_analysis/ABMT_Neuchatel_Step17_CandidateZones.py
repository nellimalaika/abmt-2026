"""Step17: candidate on-demand feeder zones around weakly used rural bus lines.

Stage 2 of the candidate screening. For each proposed zone (a set of bus lines
named in ZONES) this step reports

1. the scheduled supply that a replacement would remove (from Step16),
2. coverage: stop areas served by no other PT line, and the connecting hubs
   (rail stations within HUB_DISTANCE_M of a zone stop, other bus lines),
3. if output_trips.csv.gz is available locally: the simulated trip potential
   touching the zone, by main mode and time window (aggregates only),
4. a schematic map.

The zone definitions are explicit project assumptions, not model outputs.
Run Step16 first. No person-level record is written.
"""
import argparse
import collections
import csv
import gzip
import math
import os
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
import pandas as pd
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.prepared import prep

import _abmt_counts_io as io
import _abmt_pt as core
import _abmt_pt_occupancy as occ
from abmt_common import data_root, boundary, output, write_method, OUT

# Project assumption: candidate zones = bus lines proposed for replacement.
ZONES = {
    'beroche': {'label': 'Béroche (630)', 'lines': ['630']},
    'cote_aux_fees': {'label': 'La Côte-aux-Fées–Buttes (392)', 'lines': ['392']},
    'la_brevine': {'label': 'Les Bayards–La Brévine (382)', 'lines': ['382']},
    'les_brenets': {'label': 'Les Brenets (385)', 'lines': ['385']},
    'le_landeron': {'label': 'Le Landeron (526)', 'lines': ['526']},
}
CATCHMENT_M = 1000      # zone = union of circles around the stops of the zone's lines
HUB_DISTANCE_M = 400    # rail station counts as hub if within this distance of a zone stop
REGULAR_MIN_DEPARTURES = 5  # other line counts as regular service at a stop from this many departures/day
COLOURS = ['#d62728', '#9467bd', '#17becf', '#2ca02c', '#8c564b']


def line_ids_by_name(routes, deps):
    """Line name -> line id with most departures (names are not unique)."""
    counts = deps.groupby(['line_name', 'line_id', 'mode']).size().reset_index(name='n')
    counts = counts[counts['mode'] == 'bus'].sort_values('n')
    return {r.line_name: r.line_id for r in counts.itertuples()}


def build_zones(routes, stops, deps):
    ids = line_ids_by_name(routes, deps)
    zones = {}
    for key, spec in ZONES.items():
        missing = [n for n in spec['lines'] if n not in ids]
        if missing:
            raise ValueError(f'Zone {key}: bus line(s) {missing} not in the schedule.')
        line_ids = {ids[n] for n in spec['lines']}
        zone_stops = {s for r in routes.values() if r['line_id'] in line_ids for s, _, _ in r['stops']}
        polygon = unary_union([Point(stops[s]['x'], stops[s]['y']).buffer(CATCHMENT_M) for s in zone_stops])
        zones[key] = {**spec, 'line_ids': line_ids, 'stops': zone_stops, 'polygon': polygon}
    return zones


def coverage(zones, routes, stops, deps):
    departures = deps.groupby('route_id').size()
    stop_service = collections.defaultdict(collections.Counter)   # stop name -> {(line_id, name, mode): departures}
    rail_stops = collections.defaultdict(int)
    for rid, r in routes.items():
        n = int(departures.get(rid, 0))
        for s in {s for s, _, _ in r['stops']}:
            stop_service[stops[s]['name']][(r['line_id'], r['line_name'], r['mode'])] += n
            if r['mode'] == 'rail':
                rail_stops[s] += n
    rail_by_name = collections.defaultdict(lambda: [0, None])
    for s, n in rail_stops.items():
        rail_by_name[stops[s]['name']][0] += n
        rail_by_name[stops[s]['name']][1] = (stops[s]['x'], stops[s]['y'])
    rows = []
    for key, z in zones.items():
        names = {stops[s]['name'] for s in z['stops']}
        hubs = {}
        for s in z['stops']:
            for name, (n, xy) in rail_by_name.items():
                if math.dist((stops[s]['x'], stops[s]['y']), xy) <= HUB_DISTANCE_M:
                    hubs[name] = n
        # A stop keeps fixed-route service if another line serves it regularly,
        # or if it lies within HUB_DISTANCE_M of a rail station.
        hub_xy = [rail_by_name[h][1] for h in hubs]
        lost = []
        for name in sorted(names):
            other = sum(n for (l, _, _), n in stop_service[name].items() if l not in z['line_ids'])
            s = next(s for s in z['stops'] if stops[s]['name'] == name)
            near_rail = any(math.dist((stops[s]['x'], stops[s]['y']), xy) <= HUB_DISTANCE_M for xy in hub_xy)
            if other < REGULAR_MIN_DEPARTURES and not near_rail:
                lost.append(name)
        other_bus = sorted({nm for n in names for (l, nm, m), k in stop_service[n].items()
                            if m == 'bus' and l not in z['line_ids'] and k >= REGULAR_MIN_DEPARTURES})
        rows.append({'zone': key, 'label': z['label'], 'lines': ', '.join(z['lines']),
                     'stop_names': len(names), 'stop_names_losing_regular_pt': len(lost),
                     'stops_losing_regular_pt': '; '.join(lost),
                     'rail_hubs': '; '.join(f'{k} ({v} rail departures/day)' for k, v in sorted(hubs.items())),
                     'connecting_regular_bus_lines': ', '.join(other_bus),
                     'zone_area_km2': z['polygon'].area / 1e6})
    return pd.DataFrame(rows), rail_by_name


def supply(zones, step16_lines):
    rows = []
    cols = ['departures', 'vehicle_hours', 'vkm_crow', 'boardings_sample']
    for key, z in zones.items():
        part = step16_lines[step16_lines.line_id.isin(z['line_ids'])]
        row = {'zone': key, **{c: float(part[c].sum()) for c in cols}}
        row['boardings_scaled'] = float(part.boardings_scaled.sum())
        row['boardings_per_vehicle_hour_scaled'] = row['boardings_scaled'] / row['vehicle_hours'] if row['vehicle_hours'] else np.nan
        # rough uncertainty band for small sampled counts: n +/- 2 sqrt(n), floored at 0
        n = row['boardings_sample']
        row['boardings_scaled_rough_low'] = max(0., n - 2 * math.sqrt(n)) * row['boardings_scaled'] / n if n else 0.
        row['boardings_scaled_rough_high'] = (n + 2 * math.sqrt(n)) * row['boardings_scaled'] / n if n else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


POTENTIAL_MODES = {'car', 'car_passenger', 'pt', 'bike', 'walk'}   # same five groups as Steps6-9


def is_real_activity(kind):
    kind = (kind or '').strip().casefold()
    return bool(kind) and kind not in {'outside', 'border'} and not kind.endswith('interaction')


def trip_potential(path, zones, sample_size):
    """Aggregate simulated trips with at least one REAL activity endpoint in a zone.

    Artificial outside/border activities of the cut-out scenario are placed at
    the study-area edge, which lies inside several candidate zones. A zone
    endpoint therefore counts only if its activity is a real activity. The
    other endpoint may be outside the study area; this is reported as
    other_end='outside_activity'. Only the five modal-split groups are kept;
    loops, remote_walk, truck/freight and other modes are counted as exclusions.
    """
    prepared = {k: prep(z['polygon']) for k, z in zones.items()}
    needed = {'person', 'trip_number', 'main_mode', 'start_x', 'start_y', 'end_x', 'end_y', 'dep_time',
              'start_activity_type', 'end_activity_type'}
    counts = collections.Counter()
    excluded = collections.Counter()
    persons = collections.defaultdict(set)
    residents = collections.defaultdict(set)
    with gzip.open(path, 'rt', encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, delimiter=';')
        if not needed.issubset(reader.fieldnames or []):
            raise ValueError('output_trips schema differs from the inspected schema; zone potential not computed.')
        for row in reader:
            try:
                a = Point(float(row['start_x']), float(row['start_y']))
                b = Point(float(row['end_x']), float(row['end_y']))
            except ValueError:
                excluded[('all', 'invalid_coordinates')] += 1
                continue
            mode = (row['main_mode'] or 'unknown').strip()
            real_a, real_b = is_real_activity(row['start_activity_type']), is_real_activity(row['end_activity_type'])
            window = core.window(core.seconds(row['dep_time']))
            first = row['trip_number'].strip() == '1'
            for key, poly in prepared.items():
                ina, inb = poly.covers(a) and real_a, poly.covers(b) and real_b
                if not (ina or inb):
                    if poly.covers(a) or poly.covers(b):
                        excluded[(key, 'zone_endpoint_is_outside_or_interaction_activity')] += 1
                    continue
                if mode not in POTENTIAL_MODES:
                    excluded[(key, 'mode_' + mode)] += 1
                    continue
                relation = 'internal' if ina and inb else 'outbound' if ina else 'inbound'
                other_real = real_b if ina and not inb else real_a if inb and not ina else True
                counts[(key, relation, 'inside_activity' if other_real else 'outside_activity', mode, window)] += 1
                persons[key].add(row['person'])
                if first and ina and row['start_activity_type'].strip().casefold() == 'home':
                    residents[key].add(row['person'])
    rows = [{'zone': k, 'relation': r, 'other_end': o, 'main_mode': m, 'time_window': w, 'trips_sample': n,
             'trips_scaled': n / sample_size} for (k, r, o, m, w), n in counts.items()]
    excl = pd.DataFrame([{'zone': k, 'reason': r, 'trips_sample': n} for (k, r), n in excluded.items()])
    people = pd.DataFrame([{'zone': k, 'persons_with_zone_trip_sample': len(persons[k]),
                            'residents_home_in_zone_sample': len(residents[k])} for k in zones])
    return pd.DataFrame(rows), people, excl


def plot_map(zones, routes, stops, rail_by_name, region_polygon, path):
    fig, ax = plt.subplots(figsize=(9, 7.5))
    for poly in getattr(region_polygon, 'geoms', [region_polygon]):
        ax.plot(*poly.exterior.xy, color='.35', lw=.8)
    base = [[(stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y'])]
            for r in routes.values() if r['mode'] == 'bus'
            for (a, _, _), (b, _, _) in zip(r['stops'][:-1], r['stops'][1:])]
    ax.add_collection(LineCollection(base, colors='.8', linewidths=.5))
    for (key, z), colour in zip(zones.items(), COLOURS):
        for poly in getattr(z['polygon'], 'geoms', [z['polygon']]):
            ax.fill(*poly.exterior.xy, color=colour, alpha=.18, lw=0)
        segs = [[(stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y'])]
                for r in routes.values() if r['line_id'] in z['line_ids']
                for (a, _, _), (b, _, _) in zip(r['stops'][:-1], r['stops'][1:])]
        ax.add_collection(LineCollection(segs, colors=colour, linewidths=1.8, label=z['label']))
    xy = np.array([v[1] for v in rail_by_name.values()])
    ax.scatter(xy[:, 0], xy[:, 1], marker='s', s=10, color='black', zorder=4, label='Rail station')
    ax.set_aspect('equal'); ax.autoscale_view(); ax.set_xticks([]); ax.set_yticks([])
    ax.legend(loc='lower right', fontsize=8, frameon=False)
    ax.set_title('Candidate on-demand feeder zones')
    ax.text(.5, -.02, f'Zones: {CATCHMENT_M} m around the stops of the candidate lines · grey: other bus lines (schematic)',
            ha='center', va='top', fontsize=7, transform=ax.transAxes)
    fig.savefig(path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=None)
    parser.add_argument('--simulation-directory', type=Path)
    parser.add_argument('--sample-size', type=float)
    args = parser.parse_args()
    base = (args.base or data_root()).expanduser().resolve()
    os.environ['ABMT_DATA_DIR'] = str(base)
    sim = args.simulation_directory or io.get_sim(base)
    folder = output('pt_candidate_zones')
    region = boundary()
    step16 = OUT / 'pt_occupancy' / 'pt_occupancy_lines_allday.csv'
    if not step16.is_file():
        raise FileNotFoundError('Run Step16 first (results/pt_occupancy/pt_occupancy_lines_allday.csv).')
    lines = pd.read_csv(step16, dtype={'line_name': str, 'line_id': str})

    _, mods = io.read_config_modules(sim)
    sample = args.sample_size if args.sample_size is not None else core.number(mods.get('eqasim', {}).get('sampleSize'))
    if sample is None or not 0 < sample <= 1:
        raise ValueError('Sample size missing or invalid; pass --sample-size.')

    stops, routes, deps = occ.read_schedule(sim/'output_transitSchedule.xml.gz', region)
    zones = build_zones(routes, stops, deps)
    cov, rail_by_name = coverage(zones, routes, stops, deps)
    sup = supply(zones, lines)
    profile = cov.merge(sup, on='zone')
    profile.to_csv(folder/'candidate_zone_profile.csv', index=False, float_format='%.4f')

    trips_file = sim/'output_trips.csv.gz'
    potential_status = 'output_trips.csv.gz not found; trip potential not computed'
    if trips_file.is_file():
        print('Reading output_trips for zone trip potential...', flush=True)
        pot, people, excl = trip_potential(trips_file, zones, sample)
        pot.to_csv(folder/'candidate_zone_trip_potential.csv', index=False, float_format='%.4f')
        people.to_csv(folder/'candidate_zone_persons.csv', index=False)
        excl.to_csv(folder/'candidate_zone_trip_exclusions.csv', index=False)
        summary = (pot.pivot_table(index='zone', columns='main_mode', values='trips_scaled', aggfunc='sum')
                   .fillna(0).reset_index())
        summary.to_csv(folder/'candidate_zone_trips_by_mode.csv', index=False, float_format='%.1f')
        relation = (pot.groupby(['zone', 'relation', 'other_end'])[['trips_sample', 'trips_scaled']].sum()
                    .reset_index())
        relation.to_csv(folder/'candidate_zone_trips_by_relation.csv', index=False, float_format='%.1f')
        potential_status = 'computed'
    plot_map(zones, routes, stops, rail_by_name, region.context, folder/'candidate_zones_map.png')
    write_method(folder, {'candidate_zones': {
        'zones': {k: {'label': v['label'], 'lines': v['lines']} for k, v in ZONES.items()},
        'catchment_m': CATCHMENT_M, 'hub_distance_m': HUB_DISTANCE_M, 'sample_size': sample,
        'zone_definition': 'Union of circles around all stops of the zone lines. Project assumption for screening, not an operating area.',
        'coverage': f'A stop name loses regular fixed-route PT if other lines serve it with fewer than {REGULAR_MIN_DEPARTURES} departures/day and no rail station lies within {HUB_DISTANCE_M} m.',
        'boardings_band': 'Rough +/- 2 sqrt(n) band on sampled boardings; small sampled counts are highly uncertain.',
        'trip_potential': potential_status + '. Trips with at least one real-activity endpoint in the zone '
                          '(artificial outside/border activities excluded as zone endpoints), five modal-split groups only; '
                          'residents = persons whose first trip starts at home inside the zone.'}})
    print('Saved candidate zone aggregates to', folder, flush=True)


if __name__ == '__main__':
    main()
