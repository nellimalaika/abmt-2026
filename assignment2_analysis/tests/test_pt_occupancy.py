"""Artificial-data regressions for the Step16 occupancy helpers (no files, no network)."""
import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _abmt_pt_occupancy as occ  # noqa: E402


def fixture():
    # Loop route A-B-C-A; second route X-Y. Both have one departure each,
    # plus one departure on route 2 that never appears in the count file.
    stops = {k: {'x': 2_600_000 + i * 1000., 'y': 1_200_000., 'name': k, 'link': 'l' + k, 'inside': True}
             for i, k in enumerate(['A', 'B', 'C', 'X', 'Y'])}
    routes = {
        'r1.H': {'line_id': 'L1', 'line_name': '1', 'mode': 'bus',
                 'stops': [('A', 0., 0.), ('B', 60., 60.), ('C', 120., 120.), ('A', 300., 0.)],
                 'links': ['lA', 'lB', 'lC', 'lA']},
        'r2.R': {'line_id': 'L2', 'line_name': '2', 'mode': 'bus',
                 'stops': [('X', 0., 0.), ('Y', 600., 0.)], 'links': ['lX', 'lY']},
    }
    deps = pd.DataFrame([
        {'departure_id': 'd1', 'route_id': 'r1.H', 'line_id': 'L1', 'line_name': '1', 'mode': 'bus',
         'direction': 'H', 'dep_time_s': 7 * 3600., 'vehicle_id': 'v1'},
        {'departure_id': 'd2', 'route_id': 'r2.R', 'line_id': 'L2', 'line_name': '2', 'mode': 'bus',
         'direction': 'R', 'dep_time_s': 8 * 3600., 'vehicle_id': 'v2'},
        {'departure_id': 'd3', 'route_id': 'r2.R', 'line_id': 'L2', 'line_name': '2', 'mode': 'bus',
         'direction': 'R', 'dep_time_s': 9 * 3600., 'vehicle_id': 'v3'},
    ])
    network = {'l' + k: {'length_m': 1000., 'from_xy': (0., 0.), 'to_xy': (1000., 0.)} for k in 'ABCXY'}
    counts = pd.DataFrame([
        # file order = event order; stop A appears at start and end of the loop
        {'stop_id': 'A', 'route_id': 'r1.H', 'vehicle_id': 'v1', 'boardings': 2., 'alightings': 0., 'time_bin': '07:00'},
        {'stop_id': 'B', 'route_id': 'r1.H', 'vehicle_id': 'v1', 'boardings': 1., 'alightings': 1., 'time_bin': '07:00'},
        {'stop_id': 'A', 'route_id': 'r1.H', 'vehicle_id': 'v1', 'boardings': 0., 'alightings': 2., 'time_bin': '07:00'},
        {'stop_id': 'X', 'route_id': 'r2.R', 'vehicle_id': 'v2', 'boardings': 1., 'alightings': 0., 'time_bin': '08:00'},
        {'stop_id': 'Y', 'route_id': 'r2.R', 'vehicle_id': 'v2', 'boardings': 0., 'alightings': 1., 'time_bin': '08:00'},
    ])
    counts['row_order'] = np.arange(len(counts))
    return stops, routes, deps, network, counts


class OccupancyTests(unittest.TestCase):
    def setUp(self):
        self.stops, self.routes, self.deps, self.network, self.counts = fixture()
        self.geo, _ = occ.segment_geometry(self.routes, self.stops, self.network)
        self.changes, self.audit = occ.stop_call_changes(self.counts, self.deps, self.routes)
        vehicles = {v: ('Bus', 70., 70.) for v in ['v1', 'v2', 'v3']}
        self.dep, self.seg = occ.departure_tables(self.deps, self.routes, self.stops, self.geo,
                                                  self.changes, vehicles, 0.1)

    def test_loop_stop_assigned_to_second_visit(self):
        b, a = self.changes['v1']
        self.assertEqual(list(b), [2., 1., 0., 0.])
        self.assertEqual(list(a), [0., 1., 0., 2.])
        self.assertEqual(self.audit['count_rows_matched'], 5)

    def test_loads_balanced_and_segment_loads(self):
        d1 = self.seg[self.seg.route_id == 'r1.H'].sort_values('seg_index')
        self.assertEqual(list(d1.load_sample), [2., 2., 2.])
        self.assertTrue((self.dep.min_load_sample >= 0).all())
        self.assertTrue((self.dep.final_load_sample == 0).all())

    def test_departure_absent_from_counts_is_kept_empty(self):
        d3 = self.dep.set_index('departure_id').loc['d3']
        self.assertEqual(d3.boardings_sample, 0.)
        self.assertFalse(d3.in_count_file)
        self.assertEqual(len(self.dep), 3)

    def test_crow_and_network_lengths(self):
        d1 = self.dep.set_index('departure_id').loc['d1']
        self.assertAlmostEqual(d1.vkm_crow, 1 + 1 + 2)       # A-B, B-C, C-A straight line
        self.assertAlmostEqual(d1.vkm_net, 3.)               # three links after the first stop link
        self.assertAlmostEqual(d1.pkm_crow_sample, 2 * 4.)

    def test_summary_ratios_from_sums(self):
        s = occ.summarise(self.dep, ['line_name'], 0.1).set_index('line_name')
        # line 2: two departures, one sampled boarding over 2 x 1 km
        self.assertAlmostEqual(s.loc['2', 'mean_load_crow_scaled'], (1 * 1.) / 0.1 / 2.)
        self.assertAlmostEqual(s.loc['2', 'zero_boarding_share_observed'], .5)
        self.assertAlmostEqual(s.loc['2', 'zero_boarding_share_poisson'], np.exp(-.5))

    def test_first_stop_offset_excluded_from_run_time(self):
        routes = dict(self.routes)
        routes['r2.R'] = {**routes['r2.R'], 'stops': [('X', 0., 900.), ('Y', 1500., 0.)]}
        dep, _ = occ.departure_tables(self.deps, routes, self.stops, self.geo, self.changes, {}, 0.1)
        d2 = dep.set_index('departure_id').loc['d2']
        self.assertAlmostEqual(d2.run_time_h, 600 / 3600.)
        self.assertAlmostEqual(d2.first_stop_departure_s, 8 * 3600. + 900.)

    def test_peak_section_support_rule(self):
        pairs, peak = occ.peak_section(self.seg, ['line_name'], 0.1, min_departures=2)
        self.assertEqual(list(peak.line_name), ['2'])
        self.assertAlmostEqual(peak.peak_section_mean_load_scaled.iloc[0], 5.)


if __name__ == '__main__':
    unittest.main()
