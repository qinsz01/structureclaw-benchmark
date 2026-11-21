import unittest
from copy import deepcopy

from .preflight import geometry, models, quota_matching


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.model = {
            'nodes': [{'id': 'a', 'x': 0, 'y': 0, 'z': 0},
                      {'id': 'b', 'x': 2, 'y': 0, 'z': 0}],
            'elements': [{'id': 'e', 'nodes': ['a', 'b']}],
        }

    def test_renaming_order_and_endpoint_reversal_do_not_create_structure(self):
        renamed = {'nodes': [{'id': 'y', 'x': 2.0}, {'id': 'x', 'x': -0.0}],
                   'elements': [{'id': 'other', 'nodes': ['y', 'x']}]}
        self.assertEqual(geometry(self.model), geometry(renamed))

    def test_real_small_coordinate_change_remains_distinct(self):
        changed = deepcopy(self.model)
        changed['nodes'][1]['x'] += 1e-10
        self.assertNotEqual(geometry(self.model), geometry(changed))

    def test_member_multiplicity_is_topology(self):
        changed = deepcopy(self.model)
        changed['elements'].append({'id': 'parallel', 'nodes': ['a', 'b']})
        self.assertNotEqual(geometry(self.model), geometry(changed))

    def test_support_distinction_only_in_separate_count(self):
        changed = deepcopy(self.model)
        changed['nodes'][0]['restraints'] = [True] * 6
        self.assertEqual(geometry(self.model), geometry(changed))
        self.assertNotEqual(geometry(self.model, True), geometry(changed, True))

    def test_scenarios_must_have_same_structure(self):
        changed = deepcopy(self.model)
        changed['nodes'][1]['x'] = 3
        with self.assertRaises(ValueError):
            models({'scenarios': [{'model': self.model}, {'model': changed}]})

    def test_matching_reassigns_shared_geometry(self):
        rows = [{'family': f, 'language': l, 'geometry': f + l}
                for f in ('STD', 'MM', 'INT') for l in ('zh', 'en')]
        rows[1]['geometry'] = rows[0]['geometry']
        self.assertFalse(quota_matching(rows, 1)['feasible'])
        rows.append({'family': 'STD', 'language': 'zh', 'geometry': 'alternative'})
        self.assertTrue(quota_matching(rows, 1)['feasible'])
        self.assertFalse(quota_matching(rows, 1, ['alternative'])['feasible'])


if __name__ == '__main__':
    unittest.main()
