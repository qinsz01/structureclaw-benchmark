import unittest
from .metrics_v5 import response


class EngineeringMetrics(unittest.TestCase):
    def model(self):
        return {'coordinate_system': {'dimension': '2d'},
                'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0.},
                          {'id': 'm', 'x': 3., 'y': 0., 'z': 0.},
                          {'id': 'b', 'x': 6., 'y': 0., 'z': 0.},
                          {'id': 'top', 'x': 0., 'y': 0., 'z': 3.}],
                'elements': [], 'sections': []}

    def test_relative_deflection_removes_support_translation_and_rotation(self):
        model = self.model()
        spec = {'kind': 'relative-deflection', 'spans': [{'id': 'span', 'ends': ['a', 'b'], 'points': ['m']}]}
        read = lambda loc, c: {'a': .1, 'm': .2-.015, 'b': .3}[loc['id']]
        row = response(model, read, spec)[0]
        self.assertAlmostEqual(row['value'], -.015/6)
        self.assertEqual(row['scopeId'], 'span')
        self.assertEqual(row['governingJoint'], 'm')
        # A rigidly sloping support line is not beam deflection.
        self.assertAlmostEqual(response(model, lambda loc, c: {'a': .1, 'm': .2, 'b': .3}[loc['id']], spec)[0]['value'], 0.)

    def test_drift_uses_relative_floor_displacement(self):
        model = self.model()
        spec = {'kind': 'interstory-drift', 'pairs': [{'id': 'c', 'ends': ['a', 'top']}]}
        self.assertAlmostEqual(response(model, lambda loc, c: {'a': .03, 'top': .042}[loc['id']], spec)[0]['value'], .004)
        model['coordinate_system']['dimension'] = '3d'
        read = lambda loc, c: {'a': 0., 'top': .009 if c == 'ux' else .012}[loc['id']]
        self.assertAlmostEqual(response(model, read, spec)[0]['value'], .005)

    def test_drift_pair_geometry_is_not_inferred(self):
        spec = {'kind': 'interstory-drift', 'pairs': [{'id': 'c', 'ends': ['a', 'b']}]}
        with self.assertRaises(ValueError):
            response(self.model(), lambda loc, c: 0., spec)

    def test_reference_displacement_uses_issued_chord_and_length(self):
        spec = {'kind': 'reference-displacement', 'component': 'uz', 'referenceLengthM': 6., 'nodes': ['m'], 'referenceNodes': ['a', 'b']}
        row = response(self.model(), lambda loc, c: {'a': .1, 'm': .185, 'b': .3}[loc['id']], spec)[0]
        self.assertAlmostEqual(row['value'], -.0025)
        spec['referenceLengthM'] = 3.
        self.assertAlmostEqual(response(self.model(), lambda loc, c: {'a': .1, 'm': .185, 'b': .3}[loc['id']], spec)[0]['value'], -.005)
        spec['referenceLengthM'] = 0.
        with self.assertRaises(ValueError): response(self.model(), lambda loc, c: 0., spec)

    def test_biaxial_stress_includes_axial_force_and_both_bending_axes(self):
        model = self.model()
        model['coordinate_system']['dimension'] = '3d'
        model['sections'] = [{'id': 's', 'shape': {'B': 200., 'H': 400.},
                              'properties': {'A': .08, 'Iy': .2*.4**3/12, 'Iz': .4*.2**3/12}}]
        model['elements'] = [{'id': 'e', 'nodes': ['a', 'b'], 'section': 's', 'type': 'beam'}]
        row = response(model, lambda loc, c: {'N': -80., 'M2': -20., 'M3': 10.}[c],
                       {'kind': 'elastic-normal-stress', 'members': ['e']})[0]
        self.assertAlmostEqual(row['value'], 1.+3.75+3.75)
        # Removing a physical component must change the value.
        other = response(model, lambda loc, c: {'N': -80., 'M2': -20., 'M3': 0.}[c],
                         {'kind': 'elastic-normal-stress', 'members': ['e']})[0]
        self.assertGreater(row['value'], other['value'])


if __name__ == '__main__':
    unittest.main()
