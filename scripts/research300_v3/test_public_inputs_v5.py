"""Literal engineering choices and contradictions, without authoring inputs."""
from copy import deepcopy
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from .public_inputs_v5 import clauses, reporting_contract
from .public_model_v5 import action_checks
from .audit_public_v5 import mechanical_fields, difference
from .sentence_inventory_v5 import inventory


class PublicConditions(unittest.TestCase):
    def test_public_reporting_example_has_unambiguous_wire_keys(self):
        import json
        prose = 'G0 G1 G2 G3 pair.ends[1] governingJoint scopeId array of returned jobId strings'
        example = {'transfers': [{'selection': {'kind': 'case', 'id': 'D'}, 'values': [{'upperSupport': 'S0', 'primaryJoint': 'J1', 'fx': 0, 'fz': 0}]}]}
        text = prose + '\n```json\n' + json.dumps(example) + '\n```'
        self.assertEqual(reporting_contract(text)['driftGovernor'], 'pair.ends[1]')
        with self.assertRaisesRegex(ValueError, 'values'):
            reporting_contract(text.replace('"values"', '"rows"'))
        with self.assertRaisesRegex(ValueError, 'upper-joint'):
            reporting_contract(text.replace('pair.ends[1]', 'pair.ends[0]'))

    def test_partial_prose_cannot_stand_in_for_a_complete_reporting_contract(self):
        with self.assertRaisesRegex(ValueError, 'array example'):
            reporting_contract('L4 answers have transfers, four interface rows, metrics and jobIdsByModel.')

    def test_nonpanel_wind_cannot_infer_unwritten_bearing_exclusion(self):
        for text in ('The highest joint at each X/Y location is a strip bearing. All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 13 kN, Fy = 5 kN.',
                     '每个 X/Y 位置的最高节点为条带支点。原条带支点中 Z 最高的全部节点均分 W 水平合力 Fx = 13 kN、Fy = 5 kN。'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'explicit'):
                clauses(text)

    def test_bilingual_explicit_strip_bearing_scope_is_sealed(self):
        for text in ('The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints. All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 13 kN, Fy = 5 kN.',
                     '原条带支点指每个 X/Y 位置的最高原节点，仅包括同一 Y 线上至少有两个这类节点的线。原条带支点中 Z 最高的全部节点均分 W 水平合力 Fx = 13 kN、Fy = 5 kN。'):
            parsed = clauses(text)
            self.assertEqual(parsed['stripBearingScope'], 'highest-per-XY-on-nontrivial-Y-lines')
            self.assertEqual(parsed['horizontal'], {'Fx': 13., 'Fy': 5.})

    def test_private_and_nas_manifest_reads_are_denied_before_opening(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/'private').mkdir()
            private = root/'private'/'reference.json'; private.write_text('{}')
            manifest = root/'manifest.json'; manifest.write_text('{}')
            code = '''from pathlib import Path
import sys
from scripts.research300_v3.public_inputs_v5 import guard_public_reads
guard_public_reads()
for name in sys.argv[1:]:
 try: Path(name).read_bytes()
 except PermissionError: pass
 else: raise AssertionError('Forbidden read was allowed')
'''
            subprocess.run([sys.executable, '-c', code, str(private), str(manifest)], check=True)

    def test_unrecognized_engineering_sentence_is_rejected(self):
        self.assertEqual(inventory('Global Z is upward.')['unrecognized'], 0)
        with self.assertRaisesRegex(ValueError, 'Unrecognized'):
            inventory('Global Z is downward.')
        with self.assertRaisesRegex(ValueError, 'Unrecognized'):
            inventory('Additionally use an unspecified rigid diaphragm.')

    def test_objective_and_rigid_interface_conditions_are_explicit(self):
        parsed = clauses('Minimize total volume subject to all constraints. If infeasible, minimize maximum constraint utilization. Any tied optimum is accepted. Interfaces are not ground supports. The upper support schedule describes its detached bearing arrangement. In a rigid assembly, upper internal out-of-plane restraints apply only to a planar assembly. In a planar assembly, ry is free at axial-only primary interface joints.')
        for key in ('minimumFeasibleVolume', 'minimaxInfeasible', 'tiedOptimaAccepted', 'detachedUpperSupports', 'upperOutOfPlanePlanarOnly', 'axialInterfaceRyFree'):
            self.assertIs(parsed[key], True)
            self.assertNotIn(key, clauses('Use any design and ground the interface.'))
        self.assertIs(parsed['interfaceGroundSupport'], False)
        self.assertNotIn('interfaceGroundSupport', clauses('Interfaces are ground supports.'))

    def test_spatial_axis_default_threshold_is_not_hidden_in_the_parser(self):
        for value in (.9, .8):
            self.assertEqual(clauses(f'absolute vertical direction cosine exceeds {value}')['verticalCosineThreshold'], value)
        self.assertEqual(clauses('Width and depth follow the rotated local axes 2 and 3')['sectionAxisDimensions'], [2, 3])
        self.assertNotIn('sectionAxisDimensions', clauses('Width and depth use global axes.'))

    def test_bilingual_combinations_and_signed_wind(self):
        for text in ('The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W.',
                     '组合为 SERVICE = D + Q、WIND = D + 0.5Q + W、REVERSE = D + 0.25Q − W。'):
            self.assertEqual(clauses(text)['combinations'], [
                {'id': 'SERVICE', 'factors': {'D': 1., 'Q': 1.}},
                {'id': 'WIND', 'factors': {'D': 1., 'Q': .5, 'W': 1.}},
                {'id': 'REVERSE', 'factors': {'D': 1., 'Q': .25, 'W': -1.}}])
        with self.assertRaises(ValueError):
            clauses('SERVICE = D + Q. WIND = D + W.')

    def test_planar_scope_cannot_become_all_nodes(self):
        for text in ('Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.',
                     '平面子结构的局部轴为右手系，杆轴沿 i 至 j，局部 2 轴沿全局 Y。'):
            r = clauses(text)
            self.assertTrue(r['planarAxis2Y'])
            self.assertNotIn('globalRestraints', r)
        self.assertNotIn('planarAxis2Y', clauses('Local axis 2 is global X.'))

    def test_ratio_limits_and_restoration_are_literal(self):
        self.assertAlmostEqual(clauses('相对挠度限值为 L/400，层间位移角限值为 1/550。')['deflectionLimit'], 1/400)
        self.assertNotIn('deflectionLimit', clauses('相对挠度限值为 L/600。'))
        self.assertEqual(clauses('Restore only Q to its initial pressure zoning.')['restoreLive'], True)
        self.assertNotIn('restoreLive', clauses('Retain the current Q.'))

    def test_mass_and_gravity_choices_not_inferred(self):
        r = clauses('Automatic gravity is disabled; gravity actions are external loads within their assigned cases. '
                    'Only X inertia participates. preserving resultant and first moment, without end moments. '
                    'live-load combination value coefficient of 0.5.')
        self.assertEqual(r['externalGravity'], True)
        self.assertEqual(r['massDirections'], ['x'])
        self.assertEqual(r['massCoefficient'], .5)
        self.assertNotIn('externalGravity', clauses('Member self-weight belongs to D.'))
        with self.assertRaisesRegex(ValueError, 'public engineering choice'):
            action_checks({'clauses': {}, 'task': {'kind': 'analysis'}}, {}, 'primary')

    def test_live_revision_requires_both_numbers(self):
        r = clauses('仅调整 Q：西、东区分界改为 X = 6.2 m，西、东面压比为 2，原总活荷载仍为 100 kN。')
        self.assertEqual(r['liveRevision'], {'splitX': 6.2, 'ratio': 2., 'total': 100.})
        with self.assertRaises(ValueError):
            clauses('Change Q only. The west/east pressure ratio is 2.')

    def test_equivalent_tributary_splits_and_changed_pressure(self):
        m = {'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0.}, {'id': 'b', 'x': 4., 'y': 0., 'z': 0.}],
             'elements': [{'id': 'e', 'nodes': ['a', 'b']}], 'sections': [], 'materials': [],
             'load_combinations': [], 'load_cases': [{'id': 'Q', 'loads': [
                 {'id': 'q', 'type': 'distributed', 'element': 'e', 'wz': -3.}]}]}
        split = deepcopy(m)
        split['load_cases'][0]['loads'] = [
            {'type': 'distributed', 'element': 'e', 'start': 0., 'end': 1.72, 'wz': -3.},
            {'type': 'distributed', 'element': 'e', 'start': 1.72, 'end': 4., 'wz': -3.}]
        self.assertFalse(difference(mechanical_fields(m), mechanical_fields(split)))
        split['load_cases'][0]['loads'][1]['wz'] = -3.001
        self.assertTrue(difference(mechanical_fields(m), mechanical_fields(split)))


if __name__ == '__main__':
    unittest.main()
