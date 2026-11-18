"""Repair selection follows the whole public delta, never candidate outcomes."""
from copy import deepcopy
import unittest
from .run_codex_repair_v35 import derive_changes, active_pwl_aliases

class RepairSelection(unittest.TestCase):
    def test_pwl_scoring_scope_follows_actual_selection_not_results(self):
        model = {'load_cases': [{'id': 'D', 'loads': []}, {'id': 'W', 'loads': [{'type': 'distributed', 'distribution': 'piecewise_linear', 'points': [{}, {}], 'wz_start': 0, 'wz_end': 1}]}],
                 'load_combinations': [{'id': 'SERVICE', 'factors': {'D': 1}}, {'id': 'WIND', 'factors': {'D': 1, 'W': 1}}]}
        self.assertEqual(active_pwl_aliases(model, [{'kind': 'combination', 'id': 'SERVICE'}]), [])
        self.assertEqual(active_pwl_aliases(model, [{'kind': 'combination', 'id': 'WIND'}])[0]['fields'], ['wz_start', 'wz_end'])

    def test_unexecuted_aliases_are_not_a_scoring_repair_case(self):
        model = {'load_cases': [{'id': 'W', 'loads': [{'type': 'distributed', 'distribution': 'piecewise_linear', 'points': [{}, {}], 'wz_end': 1}]}]}
        self.assertEqual(active_pwl_aliases(model, []), [])

    def test_only_the_native_explicit_piecewise_mode_is_normalized(self):
        load = {'type': 'distributed', 'distribution': 'uniform', 'points': [{}, {}], 'wz_end': 1}
        model = {'load_cases': [{'id': 'W', 'loads': [load]}]}
        self.assertEqual(active_pwl_aliases(model, [{'kind': 'case', 'id': 'W'}]), [])
        load['distribution'] = 'piecewise_linear'; load['points'] = [{}]
        self.assertEqual(active_pwl_aliases(model, [{'kind': 'case', 'id': 'W'}]), [])

    def fixture(self):
        cases=[{'id':'L','level':'L1','turns':[{'id':'t1','private':'cases/L/private/t1.json'}]},
               {'id':'A','level':'L3','turns':[{'id':'t'+str(i),'private':'cases/A/private/t'+str(i)+'.json'} for i in range(1,5)]},
               {'id':'B','level':'L4','turns':[{'id':'t1','private':'cases/B/private/t1.json'}]}]
        files=[]
        for c in cases:
            for t in c['turns']:
                files.extend([{'path':t['private'],'sha256':'a'}, {'path':'cases/'+c['id']+'/public/'+t['id']+'/engineering-brief.md','sha256':'a'},
                              {'path':'cases/'+c['id']+'/public/'+t['id']+'/tool-contract.md','sha256':'a'},
                              {'path':'cases/'+c['id']+'/public/'+t['id']+'/nodes.csv','sha256':'a'}])
        old={'cases':cases,'files':files};new=deepcopy(old)
        self.change(new,'cases/B/public/t1/tool-contract.md')
        return old,new
    def change(self,manifest,path):
        next(f for f in manifest['files'] if f['path']==path)['sha256']='b'
    def test_one_changed_int_turn_selects_its_whole_case(self):
        old,new=self.fixture();self.change(new,'cases/A/public/t1/engineering-brief.md')
        ids,changes=derive_changes(old,new)
        self.assertEqual(ids,['A','B'])
        self.assertEqual(sum(len(c['turns']) for c in new['cases'] if c['id'] in ids),5)
        self.assertEqual(len(changes),2)
    def test_low_public_change_is_rejected(self):
        old,new=self.fixture();self.change(new,'cases/L/public/t1/tool-contract.md')
        self.assertRaisesRegex(AssertionError,'Low levels',derive_changes,old,new)
    def test_private_change_is_rejected(self):
        old,new=self.fixture();self.change(new,'cases/A/private/t1.json')
        self.assertRaisesRegex(AssertionError,'private mechanics',derive_changes,old,new)
    def test_geometry_carrier_change_is_rejected(self):
        old,new=self.fixture();self.change(new,'cases/A/public/t1/nodes.csv')
        self.assertRaisesRegex(AssertionError,'declared prompt',derive_changes,old,new)
    def test_partial_l4_contract_repair_is_rejected(self):
        old,new=self.fixture();new['files']=deepcopy(old['files'])
        self.change(new,'cases/A/public/t1/engineering-brief.md')
        self.assertRaisesRegex(AssertionError,'complete L4',derive_changes,old,new)
    def test_case_or_sequence_change_is_rejected(self):
        old,new=self.fixture();new['cases'][1]['turns'].pop()
        self.assertRaisesRegex(AssertionError,'state sequence',derive_changes,old,new)

if __name__=='__main__':unittest.main()
