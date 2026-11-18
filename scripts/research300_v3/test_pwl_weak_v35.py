import unittest
from .run_pwl_weak_v35 import selected, replace_once


class PilotAuthorityTests(unittest.TestCase):
    def test_models_use_distinct_preregistered_scopes(self):
        reg={'rerunCaseIds':['PWL','ENV'], 'sampleCaseIds':['LOW','HIGH']}
        self.assertEqual(selected(reg,'gpt-6.1-sol'),['PWL','ENV'])
        for model in ('gpt-6-luna','gpt-5.6-luna'):
            self.assertEqual(selected(reg,model),['LOW','HIGH'])
        with self.assertRaises(AssertionError): selected(reg,'unregistered-model')
        with self.assertRaises(AssertionError): selected(reg,'gpt-6-luna','smoke')

    def test_smoke_is_a_disjoint_whole_case_partition(self):
        from .run_pwl_weak_v35 import SMOKE
        reg={'rerunCaseIds':sorted(SMOKE|{'OTHER'})}
        self.assertEqual(set(selected(reg,'gpt-6.1-sol','smoke')),SMOKE)
        self.assertEqual(selected(reg,'gpt-6.1-sol','remaining'),['OTHER'])

    def test_adapter_stops_when_frozen_guard_is_missing_or_ambiguous(self):
        self.assertEqual(replace_once('a guard b','guard','replacement'),'a replacement b')
        for source in ('guard guard','changed'):
            with self.assertRaises(AssertionError): replace_once(source,'guard','replacement')


if __name__ == '__main__': unittest.main()
