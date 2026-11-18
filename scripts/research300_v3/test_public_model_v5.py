from copy import deepcopy
import unittest
from .public_inputs_v5 import analysis_parameters, nominal_sections
from .public_model_v5 import action_checks, mass_checks, panel_value


class PublicMechanics(unittest.TestCase):
    def test_wave_time_column_and_units_remain_public_givens(self):
        params = {'timeStep': .1, 'groundMotionFile': 'excitation.csv', 'groundMotionUnit': 'g'}
        motion = [{'time_s': str(t), 'acceleration_g': str(v)} for t, v in [(0., 0.), (.1, .2), (.2, -.1)]]
        self.assertEqual(analysis_parameters(params, motion)['groundMotion'], [0., .2, -.1])
        motion[1]['time_s'] = '.125'
        with self.assertRaisesRegex(ValueError, 'time column'): analysis_parameters(params, motion)

    def test_panel_profile_uses_45_degree_boundaries_and_declared_bearings(self):
        p = dict(x0_m='0', x1_m='4', y0_m='0', y1_m='2.6', system='two-way-45', external_edges='3')
        self.assertAlmostEqual(panel_value(p, 2., 3.), 3.9)
        self.assertAlmostEqual(panel_value(p, 1., 3.), 3.)
        self.assertEqual(panel_value(p, 0., 3.), 0.)
        with self.assertRaises(ValueError): panel_value({**p, 'y1_m': '1'}, 1., 3.)
        with self.assertRaises(ValueError): panel_value({**p, 'external_edges': '2'}, 1., 3.)

    def test_dimensioned_nominal_sections_are_read_in_both_languages(self):
        texts = [('## 材料与截面\n\n截面 B 为矩形，宽 × 高为 200 × 400 mm。\n\n', 'B'),
                 ('## Materials and sections\n\nSection B is rectangular, with width × depth = 200 × 400 mm.\n\n', 'B')]
        for text, name in texts:
            self.assertEqual(nominal_sections(text)['primary'], [{'section': name, 'width_mm': 200., 'depth_mm': 400.}])

    def test_mass_uses_force_and_first_moment_and_omits_fixed_x_mass(self):
        actual = {'analysis_control': {'mass_source': 'nodal', 'mass_directions': ['x']}, 'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0., 'restraints': [True]*6},
                            {'id': 'b', 'x': 4., 'y': 0., 'z': 0., 'restraints': [False]*6, 'mass': 10/3}],
                  'elements': [{'id': 'e', 'nodes': ['a', 'b']}],
                  'load_cases': [{'id': 'D', 'loads': [{'type': 'distributed', 'element': 'e', 'wz': -9.80665}]},
                                 {'id': 'Q', 'loads': [{'type': 'distributed', 'element': 'e', 'distribution': 'piecewise_linear', 'points': [{'position': 0., 'wz': 0.}, {'position': 1., 'wz': -19.6133}]}]}]}
        facts = {'clauses': {'massLumping': 'force-first-moment', 'massDirections': ['x'], 'gravity': 9.80665, 'massCoefficient': .5}}
        self.assertFalse(mass_checks(facts, actual)['hits'])
        wrong = deepcopy(actual); wrong['nodes'][1]['mass'] += .001
        self.assertTrue(mass_checks(facts, wrong)['hits'])
        wrong = deepcopy(actual); wrong['nodes'][0]['mass'] = 1.
        self.assertTrue(mass_checks(facts, wrong)['hits'])

    def test_actual_primitive_loads_are_checked_without_authoring_templates(self):
        combos = [{'id': 'SERVICE', 'factors': {'D': 1., 'Q': 1.}}]
        facts = {'task': {'kind': 'analysis'}, 'panels': [],
                 'zones': [{'start_X_m': '0', 'end_X_m': '4', 'D_kN_m2': '1', 'Q_kN_m2': '2', 'W_kN_m2': '.5'}],
                 'clauses': dict(linearElastic=True, globalZUp=True, noPanelStiffness=True, externalGravity=True,
                                 memberGravity='D', planarAxis2Y=True, gravity=9.80665, stripWidth=2.,
                                 loadKind='lumped-strips', horizontal={'Fx': 4., 'Fy': 0.}, combinations=combos)}
        actual = {'coordinate_system': {'dimension': '2d'}, 'analysis_control': {}, 'load_combinations': combos,
                  'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0.}, {'id': 'b', 'x': 4., 'y': 0., 'z': 0.}],
                  'elements': [{'id': 'e', 'nodes': ['a', 'b'], 'type': 'beam', 'section': 's', 'material': 'm'}],
                  'materials': [{'id': 'm', 'rho': 1000.}], 'sections': [{'id': 's', 'properties': {'A': .01}}],
                  'load_cases': [{'id': 'D', 'loads': [{'type': 'distributed', 'element': 'e', 'wz': -.0980665}]+[{'type': 'nodal', 'node': n, 'fz': -4.} for n in ('a', 'b')]},
                                 {'id': 'Q', 'loads': [{'type': 'nodal', 'node': n, 'fz': -8.} for n in ('a', 'b')]},
                                 {'id': 'W', 'loads': [{'type': 'nodal', 'node': n, 'fz': 2., 'fx': 2.} for n in ('a', 'b')]}]}
        self.assertFalse(action_checks(facts, actual, 'primary')['hits'])
        wrong = deepcopy(actual); wrong['load_cases'][1]['loads'][1]['fz'] = -8.5
        self.assertTrue(action_checks(facts, wrong, 'primary')['hits'])
        wrong = deepcopy(actual); wrong['load_combinations'][0]['factors']['Q'] = .5
        with self.assertRaisesRegex(ValueError, 'combinations'): action_checks(facts, wrong, 'primary')


if __name__ == '__main__': unittest.main()
