"""Analytical conservation and the metre/fraction boundary for floor loads."""
from copy import deepcopy
import math
import unittest

from .floor_loads_v5 import (G, gravity_masses, independent_model, integrals,
                            panel_profile, schema_load)


class FloorLoads(unittest.TestCase):
    def test_two_way_rectangular_panel_conserves_complete_area(self):
        # A 6x4 panel: long-edge trapezoids carry 8 m² each, short-edge
        # triangles carry 4 m² each. All four edges recover 24 m², centroid x=3.
        long = panel_profile(6., 4., 1., 'two-way-45')
        self.assertEqual(long, [(0, 0), (2, 2), (4, 2), (6, 0)])
        force, moment = integrals(long)
        self.assertEqual(force, 8)
        self.assertEqual(moment, 24)
        self.assertEqual(2*force+2*(4*2/2), 24)

    def test_square_panel_triangle(self):
        p = panel_profile(4., 4., 2., 'two-way-45')
        self.assertEqual(p, [(0, 0), (2, 4), (4, 0)])
        self.assertEqual(integrals(p), (8, 16))

    def test_partition_preserves_force_and_first_moment(self):
        full = integrals(panel_profile(6., 4., 3., 'two-way-45'))
        pieces = [integrals(panel_profile(6., 4., 3., 'two-way-45', a, b))
                  for a, b in [(0., 1.3), (1.3, 4.7), (4.7, 6.)]]
        for i in (0, 1):
            self.assertAlmostEqual(sum(p[i] for p in pieces), full[i])

    def test_one_way_half_panel(self):
        self.assertEqual(integrals(panel_profile(6., 3., 2., 'one-way')), (18, 54))

    def test_ambiguous_or_invalid_panel_rejected(self):
        for args in [(6., 2.5, 1., 'two-way-45'), (6., 4., 1., 'unknown'),
                     (6., 4., float('nan'), 'one-way')]:
            with self.assertRaises(ValueError):
                panel_profile(*args)

    def test_schema_fractions_and_reference_metres_do_not_mutate_native_input(self):
        load = schema_load('e', 6., panel_profile(6., 4., 3., 'two-way-45', 1., 5.))
        m = self.model(load)
        before = deepcopy(m)
        converted = independent_model(m)
        self.assertEqual(m, before)
        self.assertEqual([p['position'] for p in load['points']], [1/6, 2/6, 4/6, 5/6])
        self.assertEqual([p['position'] for p in converted['load_cases'][0]['loads'][0]['points']], [1, 2, 4, 5])

    def test_fraction_roundoff_retains_declared_kernel_endpoints(self):
        load = schema_load('e', 6., [(1., 2.), (5., 4.)])
        load['points'][-1]['position'] = math.nextafter(load['points'][-1]['position'], math.inf)
        model = self.model(load)
        result = independent_model(model)['load_cases'][0]['loads'][0]
        self.assertEqual(result['points'][0]['position'], result['start'])
        self.assertEqual(result['points'][-1]['position'], result['end'])
        load['points'][-1]['position'] = .9
        with self.assertRaises(ValueError):
            independent_model(self.model(load))

    @staticmethod
    def model(load):
        return {'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0., 'restraints': [False]*6},
                          {'id': 'b', 'x': 6., 'y': 0., 'z': 0., 'restraints': [False]*6}],
                'elements': [{'id': 'e', 'nodes': ['a', 'b']}],
                'load_cases': [{'id': 'D', 'loads': [load]}]}

    def test_asymmetric_gravity_mass_conserves_moment(self):
        # Increasing triangular line load: resultant 18 kN at x=4 m.
        m = self.model(schema_load('e', 6., [(0., 0.), (6., 6.)]))
        masses = gravity_masses(m)
        self.assertAlmostEqual(masses['a']*G, 6.)
        self.assertAlmostEqual(masses['b']*G, 12.)
        self.assertAlmostEqual((masses['a']+masses['b'])*G, 18.)
        self.assertAlmostEqual(masses['b']*G*6., 72.)

    def test_live_coefficient_and_fixed_support_policy(self):
        m = self.model(schema_load('e', 6., [(0., 2.), (6., 2.)]))
        m['load_cases'][0]['id'] = 'Q'
        m['nodes'][0]['restraints'][0] = True
        self.assertAlmostEqual(gravity_masses(m, .5)['b']*G, 3.)
        self.assertNotIn('a', gravity_masses(m))
        with self.assertRaises(ValueError):
            gravity_masses(m, 1.5)


if __name__ == '__main__':
    unittest.main()
