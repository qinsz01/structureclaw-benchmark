"""The joint gate must detect changed sealed bytes before inspecting answers."""
import json
from pathlib import Path
import tempfile
import unittest

from .author import write
from scripts.research300_v3.seal_research150_v37 import seal,sha


class JointSealTests(unittest.TestCase):
    def test_binary_answer_is_hashed_and_tampering_blocks_inspection(self):
        with tempfile.TemporaryDirectory() as temporary:
            b=Path(temporary);edition=b/'edition'
            write(edition/'manifest.json',dict(cases=[dict(id='C',turns=[dict(id='t1')])]))
            registration=b/'registration.json'
            write(registration,dict(kind='research150-human-preregistration',edition=str(edition),
                  manifestSha256=sha(edition/'manifest.json'),caseIds=['C'],taskAuthenticationCopies=[]))
            collections=[]
            for ordinal,model in enumerate(('gpt-6.1-sol','gpt-6-luna')):
                root=b/str(ordinal);root.mkdir()
                def put(name,value):
                    p=root/name;write(p,value);return dict(path=name,sha256=sha(p))
                turn=dict(caseId='C',turnId='t1',captureComplete=True,candidateStatus='completed')
                authority=put('authority.json',dict(registrationSha256=sha(registration)))
                binding=put('binding.json',dict(sutCommit='fixed'))
                spec=put('specification.json',dict(pilotAuthority=authority,
                    editionManifestSha256=sha(edition/'manifest.json'),scope='research150-human',
                    model=model,plannedTurns=1,sourceBinding=binding,sutCommit='fixed'))
                index=put('index.json',dict(turns=[turn]))
                summary=put('execution-summary.json',dict(candidateCalls=1,turns=[turn],
                    sourceUnchangedAfterRun=True,harnessErrors=[],completedTurns=1))
                # Invalid UTF-8 proves the gate does not parse answer content.
                answer=root/'answer.bin';answer.write_bytes(b'\xff\x00sealed answer')
                inventory=put('inventory.json',dict(files=[summary,
                    dict(path=answer.name,sha256=sha(answer))]))
                pin=b/f'pin-{ordinal}.json'
                write(pin,dict(kind='research300-v32-codex-full-operator-pin',formalComparisonScore=False,
                    index=index,specification=spec,sourceBinding=binding,inventory=inventory))
                put('completed-cases/C.json',dict(completed=True))
                put('exit.json',dict(exitCode=0))
                collections.append(dict(model=model,controlRoot=str(root),operatorPinPath=str(pin),
                                        exitRecordPath=str(root/'exit.json')))
            result=seal(registration,collections,b/'gate.json')
            self.assertEqual(result['turns'],2)
            (b/'1/answer.bin').write_bytes(b'changed after sealing')
            with self.assertRaisesRegex(AssertionError,'Sealed file changed'):
                seal(registration,collections,b/'invalid-gate.json')
            self.assertFalse((b/'invalid-gate.json').exists())


if __name__=='__main__':unittest.main()
