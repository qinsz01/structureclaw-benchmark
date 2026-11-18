import importlib.util, json, tempfile, unittest
from pathlib import Path
from . import continue_codex_unissued_v35 as m
class UnissuedGuard(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.case={'id':'V3-STD-099','turns':[{'id':'t1'}]};self.key=('V3-STD-099','t1');self.rows={self.key:{'candidateStatus':'interrupted','currentJobIds':[]}}
 def allowed(self,paths=()):return m.never_dispatched(self.case,self.rows,set(paths),self.root)
 def test_only_unissued_case_is_allowed(self):self.assertTrue(self.allowed())
 def test_any_recorded_dispatch_refuses_even_without_model_output(self):
  self.assertFalse(self.allowed(['runs/V3-STD-099/t1/attempts/a01/dispatch.json']))
 def test_native_job_answer_or_thread_refuses(self):
  for key,value in [('currentJobIds',['job']),('answer',{'path':'answer.json'}),('threadId','thread')]:
   with self.subTest(key=key):
    self.rows[self.key][key]=value;self.assertFalse(self.allowed());self.rows[self.key].pop(key)
 def test_completed_failed_or_service_blocked_is_not_replayed(self):
  for value in ('completed','candidate_failed','service_blocked'):
   self.rows[self.key]['candidateStatus']=value;self.assertFalse(self.allowed())
 def test_uninventoried_attempt_also_refuses(self):
  f=self.root/'runs/V3-STD-099/t1/attempts/a01';f.mkdir(parents=True);self.assertFalse(self.allowed())
 def test_partially_started_multiturn_case_refuses(self):
  self.case['turns'].append({'id':'t2'});self.rows[self.key]['candidateStatus']='completed';self.rows[('V3-STD-099','t2')]={'candidateStatus':'interrupted','currentJobIds':[]};self.assertFalse(self.allowed())
 def test_a_capture_can_be_claimed_only_once(self):
  a={'claimPath':str(self.root/'claims/a.json'),'caseIds':['V3-STD-099'],'originalPinSha256':'a'*64};m.claim_scope(a,self.root/'capture');self.assertRaises(FileExistsError,m.claim_scope,a,self.root/'other');self.assertEqual(m.read(a['claimPath'])['controlRoot'],str(self.root/'capture'))
 def test_metadata_seal_and_symlink_are_enforced(self):
  f=self.root/'small.json';f.write_text('{}');d={'path':'small.json','sha256':m.digest(f)};self.assertEqual(m.sealed(self.root,d),{});self.assertRaises(ValueError,m.sealed,self.root,{**d,'sha256':'0'*64});link=self.root/'alias.json';link.symlink_to(f);self.assertRaises(ValueError,m.raw,link)
if __name__=='__main__':unittest.main()
