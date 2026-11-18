from copy import deepcopy
import json
import unittest
from .model_states_v5 import apply, differences, compact, materialize


class ModelStateEncoding(unittest.TestCase):
    def test_preserves_signed_zero_numeric_types_and_key_order(self):
        base = {'loads': [{'wz': 0., 'start': 0}], 'axes': [1, 0, 0]}
        target = {'loads': [{'wz': -0., 'start': 0.}], 'axes': [0, 1, 0]}
        before = deepcopy(base)
        restored = apply(base, differences(base, target))
        self.assertEqual(json.dumps(restored), json.dumps(target))
        self.assertEqual(base, before)

    def test_optional_fields_and_array_shape_are_preserved(self):
        base = {'nodes': [{'id': 'a'}], 'load_cases': []}
        target = {'nodes': [{'id': 'a', 'mass': .12}], 'load_cases': [{'id': 'D'}]}
        self.assertEqual(apply(base, differences(base, target)), target)

    def test_shared_states_round_trip_without_modifying_the_base(self):
        first = {'primary': {'sections': [{'A': .1}], 'loads': [{'wz': -2.}]}}
        second = {'primary': {'sections': [{'A': .2}], 'loads': [{'wz': -3.}]}}
        ref = {'truths': [{'id': 'A', 'models': first}, {'id': 'B', 'models': second}]}
        compact(ref)
        self.assertNotIn('models', ref['truths'][0])
        self.assertEqual(materialize(ref, ref['truths'][0]), first)
        self.assertEqual(materialize(ref, ref['truths'][1]), second)
        materialize(ref, ref['truths'][0])['primary']['loads'][0]['wz'] = 500.
        self.assertEqual(materialize(ref, ref['truths'][0]), first)


if __name__ == '__main__':
    unittest.main()
