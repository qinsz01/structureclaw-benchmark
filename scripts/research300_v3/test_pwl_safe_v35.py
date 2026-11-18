import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from .run_pwl_safe_v35 import isolated, authorize
from .continue_codex_unissued_v35 import digest


def read_tmp():
    with subprocess.Popen(['/usr/bin/python3','-c','import os;print(os.environ["TMPDIR"])'], stdout=subprocess.PIPE, text=True) as proc:
        return proc.communicate()[0].strip()


def run_tmp():
    return subprocess.run(['/usr/bin/python3','-c','import os;print(os.environ["TMPDIR"])'], capture_output=True, text=True).stdout.strip()


class SafeTests(unittest.TestCase):
    def test_unique_tmp_for_concurrent_invokes_and_probes(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, TMPDIR=directory):
            calls=[isolated(read_tmp,'Popen'),isolated(run_tmp,'run')]*4
            with concurrent.futures.ThreadPoolExecutor(4) as pool: paths=list(pool.map(lambda f:f(),calls))
            self.assertEqual(len(set(paths)),8)
            self.assertTrue(all(Path(x).parent==Path(directory) for x in paths))
            self.assertEqual(os.environ['TMPDIR'],directory)

    def test_authorize_only_sealed_unissued_whole_case(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'capture';root.mkdir()
            def write(name,data):
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data));return {'path':name,'sha256':digest(p)}
            manifest={'cases':[{'id':'C','turns':[{'id':'t1'}]}]};write('edition/manifest.json',manifest)
            reg={'edition':str(root/'edition'),'manifestSha256':digest(root/'edition/manifest.json')};write('preregistration.json',reg)
            auth=write('authority.json',{'model':'gpt-6.1-sol','caseIds':['C'],'registrationSha256':digest(root/'preregistration.json')})
            binding=write('binding.json',{'sutCommit':'fixed'})
            spec=write('spec.json',{'scope':'v5-pwl-weak','model':'gpt-6.1-sol','sourceBinding':binding,'sutCommit':'fixed','pilotAuthority':auth,'modelConcurrency':4,'workers':4,'reasoningEffort':'high','budget':dict(zip(('wallTimeSecondsPerTurn','nativeAttemptsPerTurn','toolCallsPerTurn'),(1800,128,200))),'cases':['C']})
            index=write('index.json',{'turns':[{'caseId':'C','turnId':'t1','candidateStatus':'interrupted','currentJobIds':[]}],'entries':[]})
            error=write('case-errors/C.json',{'error':"TimeoutExpired(['codex', 'sandbox'], 30)"})
            summary=write('execution-summary.json',{'sourceUnchangedAfterRun':True,'harnessErrors':[{'caseId':'C'}]})
            inventory=write('inventory.json',{'files':[error,summary]})
            pin=Path(directory)/'pin.json';pin.write_text(json.dumps(dict(specification=spec,index=index,inventory=inventory,sourceBinding=binding)))
            proof=authorize(root,pin,digest(pin));self.assertEqual(proof['caseIds'],['C']);self.assertEqual(proof['turns'],1)
            p=root/'runs/C/t1/attempts/a01';p.mkdir(parents=True)
            with self.assertRaises(AssertionError):authorize(root,pin,digest(pin))
            p.rmdir();(p.parent.parent/'dispatch.json').write_text('{}')
            with self.assertRaises(AssertionError):authorize(root,pin,digest(pin))


if __name__=='__main__':unittest.main()
