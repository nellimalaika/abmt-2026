#!/usr/bin/env python3
"""Supply and on-board occupancy of scheduled PT departures (helper for Step16).

Definitions
-----------
departure   One scheduled run (transitRoute departure). In this scenario each
            departure has its own vehicle, which is checked, not assumed.
segment     The section between two consecutive stops of a departure's route.
load        Simulated passengers on board after departing the segment's first
            stop. Built from pt_passenger_counts.csv.gz (boardings/alightings
            per vehicle and stop call). Stop calls without passenger change are
            absent from that file and count as zero change. Departures absent
            from the file are kept as empty departures from the schedule.
length      Two variants per segment. PRIMARY: straight-line (crow-fly) LV95
            distance between the two stop facilities, the same convention as
            the distance analyses of Steps6-9. SENSITIVITY: network length of
            the links travelled between the stops (the vehicle starts at the
            end of the first stop's link, MATSim stop convention). Some bus
            routes are mapped onto the road network with long detours, so
            network lengths can be strongly inflated for individual segments.
            If a stop link cannot be located in the route, the network variant
            falls back to the straight line and is flagged.
sample      Raw counts are sample counts. Scaled values divide by eqasim
            sampleSize. Both are stored.

All outputs are aggregates over scheduled departures. No person records are
read by this module.
"""
from collections import defaultdict
import math

import numpy as np
import pandas as pd
from shapely.geometry import Point

import _abmt_pt as core


class OccupancyError(ValueError):
    """Schema or consistency problem that must be inspected locally."""


def direction_of(route_id):
    tail = str(route_id).rsplit('.', 1)[-1]
    return tail if tail in {'H', 'R'} else 'unknown'


# ---------------------------------------------------------------- readers

def read_network_links(path):
    """Link length and from/to node coordinates (LV95) for every link."""
    root = core.xml_root(path)
    nodes = {}
    links = {}
    for item in root.iter():
        tag = core.name(item)
        if tag == 'node':
            nodes[item.get('id')] = (float(item.get('x')), float(item.get('y')))
        elif tag == 'link':
            links[item.get('id')] = (item.get('from'), item.get('to'), float(item.get('length')))
    out = {}
    for lid, (a, b, length) in links.items():
        out[lid] = {'length_m': length, 'from_xy': nodes.get(a), 'to_xy': nodes.get(b)}
    return out


def read_vehicle_capacity(path):
    """vehicle id -> (vehicle type, seats, seats + standing)."""
    root = core.xml_root(path)
    types = {}
    for item in root.iter():
        if core.name(item) == 'vehicleType':
            cap = next((c for c in item if core.name(c) == 'capacity'), None)
            seats = float(cap.get('seats', 'nan')) if cap is not None else math.nan
            standing = float(cap.get('standingRoomInPersons', '0')) if cap is not None else 0.
            types[item.get('id')] = (seats, seats + standing)
    vehicles = {}
    for item in root.iter():
        if core.name(item) == 'vehicle':
            t = item.get('type')
            seats, total = types.get(t, (math.nan, math.nan))
            vehicles[item.get('id')] = (t, seats, total)
    return vehicles


def read_schedule(path, region):
    """Stops, route stop sequences, route link sequences and departures."""
    root = core.xml_root(path)
    stops = {}
    for item in root.iter():
        if core.name(item) == 'stopFacility':
            x, y = float(item.get('x')), float(item.get('y'))
            stops[item.get('id')] = {'x': x, 'y': y, 'name': item.get('name'),
                                     'link': item.get('linkRefId'),
                                     'inside': bool(region.covers(Point(x, y)))}
    routes, departures = {}, []
    for line in root:
        if core.name(line) != 'transitLine':
            continue
        for route in line:
            if core.name(route) != 'transitRoute':
                continue
            rid = route.get('id')
            if rid in routes:
                raise OccupancyError('Route ids are not unique across lines.')
            mode = next((c.text for c in route if core.name(c) == 'transportMode'), None)
            seq, links = [], []
            for child in route:
                if core.name(child) == 'routeProfile':
                    for s in child:
                        if core.name(s) == 'stop':
                            seq.append((s.get('refId'), core.seconds(s.get('arrivalOffset')),
                                        core.seconds(s.get('departureOffset'))))
                elif core.name(child) == 'route':
                    links = [l.get('refId') for l in child if core.name(l) == 'link']
            routes[rid] = {'line_id': line.get('id'), 'line_name': line.get('name'),
                           'mode': mode, 'stops': seq, 'links': links}
            for child in route:
                if core.name(child) != 'departures':
                    continue
                for dep in child:
                    if core.name(dep) == 'departure':
                        departures.append({'departure_id': dep.get('id'), 'route_id': rid,
                                           'line_id': line.get('id'), 'line_name': line.get('name'),
                                           'mode': mode, 'direction': direction_of(rid),
                                           'dep_time_s': core.seconds(dep.get('departureTime')),
                                           'vehicle_id': dep.get('vehicleRefId')})
    deps = pd.DataFrame(departures)
    if deps.departure_id.duplicated().any():
        raise OccupancyError('Departure ids are not unique.')
    shared = deps.vehicle_id.duplicated(keep=False)
    if shared.any():
        raise OccupancyError('Some vehicles serve several departures; per-vehicle load reconstruction '
                             'would need departure-level separation.')
    return stops, routes, deps


# ---------------------------------------------------------------- geometry

def segment_geometry(routes, stops, network):
    """Per route: list of (length_m, inside, method, polyline) for each stop-to-stop segment."""
    result, audit = {}, defaultdict(int)
    for rid, r in routes.items():
        links = r['links']
        positions, cursor = [], 0
        for stop_id, _, _ in r['stops']:
            link = stops[stop_id]['link']
            try:
                pos = links.index(link, cursor)
            except ValueError:
                pos = None
            positions.append(pos)
            if pos is not None:
                cursor = pos
        segs = []
        for k in range(len(r['stops']) - 1):
            a, b = r['stops'][k][0], r['stops'][k + 1][0]
            pa, pb = positions[k], positions[k + 1]
            inside = stops[a]['inside'] and stops[b]['inside']
            used = links[pa + 1:pb + 1] if pa is not None and pb is not None and pb > pa else None
            if used and all(l in network for l in used):
                length = sum(network[l]['length_m'] for l in used)
                line = [network[used[0]]['from_xy']] + [network[l]['to_xy'] for l in used]
                method = 'network'
            else:
                length = math.dist((stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y']))
                line = [(stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y'])]
                method = 'euclidean_fallback'
            audit[method] += 1
            crow = math.dist((stops[a]['x'], stops[a]['y']), (stops[b]['x'], stops[b]['y']))
            segs.append({'from_stop': a, 'to_stop': b, 'length_m': length, 'crow_m': crow,
                         'inside': inside, 'length_method': method, 'polyline': line})
        result[rid] = segs
    return result, dict(audit)


# ---------------------------------------------------------------- occupancy

def read_passenger_counts(path):
    frame = pd.read_csv(path, sep=';', dtype=str, compression='infer')
    needed = {'stop_id', 'route_id', 'vehicle_id', 'boardings', 'alightings', 'time_bin'}
    if not needed.issubset(frame.columns):
        raise OccupancyError('pt_passenger_counts schema differs from the documented writer.')
    for col in ['boardings', 'alightings']:
        frame[col] = pd.to_numeric(frame[col], errors='coerce')
    if frame[['boardings', 'alightings']].isna().any().any() or (frame[['boardings', 'alightings']] < 0).any().any():
        raise OccupancyError('Invalid boarding/alighting values.')
    frame['row_order'] = np.arange(len(frame))
    return frame


def stop_call_changes(counts, deps, routes):
    """Assign every count row to a stop position of its departure's route.

    Rows are walked in file order (the writer sorts by exact event time), and
    each row is matched to the next occurrence of its stop in the route at or
    after the current position. This handles routes that visit a stop twice.
    Returns {vehicle_id: (boardings array, alightings array)} and an audit.
    """
    by_vehicle = deps.set_index('vehicle_id')
    changes, audit = {}, defaultdict(int)
    for vid, rows in counts.sort_values('row_order').groupby('vehicle_id', sort=False):
        if vid not in by_vehicle.index:
            audit['count_rows_vehicle_not_in_schedule'] += len(rows)
            continue
        rid = by_vehicle.at[vid, 'route_id']
        if (rows.route_id != rid).any():
            audit['count_rows_route_mismatch'] += int((rows.route_id != rid).sum())
        seq = [s for s, _, _ in routes[rid]['stops']]
        b = np.zeros(len(seq)); a = np.zeros(len(seq))
        cursor = 0
        for stop, nb, na in zip(rows.stop_id, rows.boardings, rows.alightings):
            try:
                pos = seq.index(stop, cursor)
            except ValueError:
                audit['count_rows_stop_not_on_route_after_cursor'] += 1
                continue
            b[pos] += nb; a[pos] += na
            cursor = pos
            audit['count_rows_matched'] += 1
        changes[vid] = (b, a)
    return changes, dict(audit)


def departure_tables(deps, routes, stops, geometry, changes, vehicles, sample_size):
    """Per-departure metrics and per-departure-segment loads (sample units + scaled)."""
    dep_rows, seg_rows = [], []
    for d in deps.itertuples(index=False):
        r = routes[d.route_id]
        segs = geometry[d.route_id]
        n = len(r['stops'])
        b, a = changes.get(d.vehicle_id, (np.zeros(n), np.zeros(n)))
        load = np.cumsum(b - a)          # on board after departing stop k
        seg_load = load[:-1] if n > 1 else np.array([])
        vtype, seats, total_cap = vehicles.get(d.vehicle_id, (None, math.nan, math.nan))
        crow = np.array([s['crow_m'] for s in segs]) / 1000.
        net = np.array([s['length_m'] for s in segs]) / 1000.
        inside = np.array([s['inside'] for s in segs], dtype=bool)
        # Some routes start with a non-zero offset at their first stop: run time
        # and time window refer to the actual first-stop departure.
        first_offset = r['stops'][0][2] or 0.
        run_s = max(0., (r['stops'][-1][1] or 0.) - first_offset) if n > 1 else 0.
        start_s = d.dep_time_s + first_offset if d.dep_time_s is not None else None
        window = core.window(start_s)
        dep_rows.append({
            'departure_id': d.departure_id, 'route_id': d.route_id, 'line_id': d.line_id,
            'line_name': d.line_name, 'mode': d.mode, 'direction': d.direction,
            'dep_time_s': d.dep_time_s, 'first_stop_departure_s': start_s, 'time_window': window,
            'vehicle_type': vtype, 'seats': seats, 'capacity_total': total_cap,
            'n_stops': n, 'stops_inside': sum(1 for s, _, _ in r['stops'] if stops[s]['inside']),
            'run_time_h': run_s / 3600.,  # last arrival minus first departure offset
            'vkm_crow': float(crow.sum()), 'vkm_net': float(net.sum()),
            'vkm_crow_inside': float(crow[inside].sum()),
            'boardings_sample': float(b.sum()), 'alightings_sample': float(a.sum()),
            'pkm_crow_sample': float((seg_load * crow).sum()),
            'pkm_net_sample': float((seg_load * net).sum()),
            'max_load_sample': float(seg_load.max()) if len(seg_load) else 0.,
            'min_load_sample': float(load.min()) if n else 0.,
            'final_load_sample': float(load[-1]) if n else 0.,
            'in_count_file': d.vehicle_id in changes,
        })
        for k, s in enumerate(segs):
            seg_rows.append({'route_id': d.route_id, 'line_name': d.line_name, 'mode': d.mode,
                             'direction': d.direction, 'time_window': window, 'seg_index': k,
                             'from_stop': s['from_stop'], 'to_stop': s['to_stop'],
                             'crow_km': s['crow_m'] / 1000., 'net_km': s['length_m'] / 1000.,
                             'inside': s['inside'], 'load_sample': float(seg_load[k])})
    return pd.DataFrame(dep_rows), pd.DataFrame(seg_rows)


# ---------------------------------------------------------------- aggregation

def summarise(dep, keys, sample_size):
    """Indicators per group. Ratios are formed from sums, never as means of ratios."""
    g = dep.groupby(keys, dropna=False)
    out = g.agg(departures=('departure_id', 'size'),
                vehicle_hours=('run_time_h', 'sum'),
                vkm_crow=('vkm_crow', 'sum'), vkm_net=('vkm_net', 'sum'),
                vkm_crow_inside=('vkm_crow_inside', 'sum'),
                boardings_sample=('boardings_sample', 'sum'),
                pkm_crow_sample=('pkm_crow_sample', 'sum'),
                pkm_net_sample=('pkm_net_sample', 'sum'),
                zero_boarding_departures=('boardings_sample', lambda s: int((s == 0).sum())),
                capacity_total=('capacity_total', 'median')).reset_index()
    out['boardings_scaled'] = out.boardings_sample / sample_size
    out['boardings_per_departure_scaled'] = out.boardings_scaled / out.departures
    out['boardings_per_vehicle_hour_scaled'] = np.where(out.vehicle_hours > 0,
                                                        out.boardings_scaled / out.vehicle_hours, np.nan)
    out['mean_load_crow_scaled'] = np.where(out.vkm_crow > 0, out.pkm_crow_sample / sample_size / out.vkm_crow, np.nan)
    out['mean_load_net_scaled'] = np.where(out.vkm_net > 0, out.pkm_net_sample / sample_size / out.vkm_net, np.nan)
    out['load_factor_crow_total_capacity'] = out.mean_load_crow_scaled / out.capacity_total
    out['network_to_crow_length_ratio'] = np.where(out.vkm_crow > 0, out.vkm_net / out.vkm_crow, np.nan)
    out['inside_vkm_share'] = np.where(out.vkm_crow > 0, out.vkm_crow_inside / out.vkm_crow, np.nan)
    # Sampling diagnostic: share of departures without any sampled boarding,
    # observed vs. expected under a Poisson model with the group mean.
    out['zero_boarding_share_observed'] = out.zero_boarding_departures / out.departures
    out['zero_boarding_share_poisson'] = np.exp(-out.boardings_sample / out.departures)
    out['boardings_relative_se'] = np.where(out.boardings_sample > 0, 1 / np.sqrt(out.boardings_sample), np.nan)
    return out


def peak_section(seg, keys, sample_size, min_departures=5):
    """Mean on-board load per departure for each stop pair; maximum over pairs.

    A stop pair enters the maximum only if at least min_departures scheduled
    departures pass it in the group (support rule against single-run noise).
    """
    pair = seg.groupby(keys + ['from_stop', 'to_stop']).agg(
        departures=('load_sample', 'size'), load_sum=('load_sample', 'sum')).reset_index()
    pair['mean_load_scaled'] = pair.load_sum / pair.departures / sample_size
    supported = pair[pair.departures >= min_departures]
    idx = supported.groupby(keys).mean_load_scaled.idxmax()
    peak = supported.loc[idx, keys + ['from_stop', 'to_stop', 'departures', 'mean_load_scaled']]
    return pair, peak.rename(columns={'from_stop': 'peak_from_stop', 'to_stop': 'peak_to_stop',
                                      'departures': 'peak_pair_departures',
                                      'mean_load_scaled': 'peak_section_mean_load_scaled'})


def link_volume_pkm(path, network):
    """pkm per route from pt_link_volumes (sample units): passengers x link length."""
    frame = pd.read_csv(path, sep=';', dtype={'linkId': str, 'routeId': str}, compression='infer')
    if not {'linkId', 'routeId', 'passengers'}.issubset(frame.columns):
        raise OccupancyError('pt_link_volumes schema differs from the documented writer.')
    frame['length_km'] = frame.linkId.map(lambda l: network.get(l, {}).get('length_m', np.nan)) / 1000.
    missing = int(frame.length_km.isna().sum())
    frame['pkm'] = frame.passengers.astype(float) * frame.length_km
    return frame.groupby('routeId').pkm.sum(), missing
