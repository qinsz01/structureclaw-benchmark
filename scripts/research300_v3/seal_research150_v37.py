"""Open the inspection gate only after both complete collections are sealed.

Reads controller metadata and hashes, never candidate answers, conversations,
native responses or scores. Collections are supplied as a JSON list containing
model, controlRoot, operatorPinPath and exitRecordPath for each of the two models.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())


def seal(registration,collections,output):
    reg=read(registration);edition=Path(reg['edition']);manifest=read(edition/'manifest.json')
    assert reg['kind']=='research150-human-preregistration'
    assert sha(edition/'manifest.json')==reg['manifestSha256']
    selected=set(reg.get('rerunCaseIds',reg['caseIds']))
    cases=[c for c in manifest['cases'] if c['id'] in selected]
    expected={(c['id'],t['id']) for c in cases for t in c['turns']}
    assert {c['id'] for c in cases}==selected
    assert len(collections)==2 and sorted(c['model'] for c in collections)==sorted(['gpt-6.1-sol','gpt-6-luna'])
    assert len({Path(c['controlRoot']).resolve() for c in collections})==2
    assert len({Path(c['operatorPinPath']).resolve() for c in collections})==2
    scopes=[];calls=0;completed=0
    for collection in collections:
        root=Path(collection['controlRoot']).resolve();pinpath=Path(collection['operatorPinPath']).resolve()
        assert not pinpath.is_relative_to(root)
        assert read(Path(collection['exitRecordPath']))['exitCode']==0
        assert {p.stem for p in (root/'completed-cases').glob('*.json')}==selected
        pin=read(pinpath);assert pin['kind']=='research300-v32-codex-full-operator-pin' and pin['formalComparisonScore'] is False
        def bound(descriptor):
            relative=Path(descriptor['path'])
            assert not relative.is_absolute() and '..' not in relative.parts
            path=root/relative
            assert path.resolve().is_relative_to(root) and not path.is_symlink() and sha(path)==descriptor['sha256']
            return read(path)
        index=bound(pin['index']);spec=bound(pin['specification']);binding=bound(pin['sourceBinding']);inventory=bound(pin['inventory'])
        # Byte verification does not interpret answers. Verify their sealed
        # inventory before the gate permits any semantic answer inspection.
        def verify_file(descriptor):
            relative=Path(descriptor['path'])
            assert not relative.is_absolute() and '..' not in relative.parts
            path=root/relative
            assert path.resolve().is_relative_to(root) and not path.is_symlink()
            assert sha(path)==descriptor['sha256'],'Sealed file changed: '+str(relative)
        assert len({f['path'] for f in inventory['files']})==len(inventory['files'])
        with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(verify_file,inventory['files']))
        authority=bound(spec['pilotAuthority'])
        assert authority['registrationSha256']==sha(registration)
        assert spec['editionManifestSha256']==reg['manifestSha256'] and spec['scope']=='research150-human'
        assert spec['model']==collection['model'] and spec['plannedTurns']==len(expected)
        assert spec['sourceBinding']==pin['sourceBinding'] and binding['sutCommit']==spec['sutCommit']
        assert {(t['caseId'],t['turnId']) for t in index['turns']}==expected and len(index['turns'])==len(expected)
        assert all(t['captureComplete'] for t in index['turns'])
        descriptor=next(f for f in inventory['files'] if f['path']=='execution-summary.json');summary=bound(descriptor)
        assert summary['candidateCalls']>=len(expected) and summary['turns']==index['turns']
        assert summary['sourceUnchangedAfterRun'] and not summary['harnessErrors']
        assert summary['completedTurns']==sum(t['candidateStatus']=='completed' for t in index['turns'])
        calls+=summary['candidateCalls'];completed+=summary['completedTurns']
        scopes.append(dict(model=collection['model'],controlRoot=str(root),operatorPinPath=str(pinpath),
                           operatorPinSha256=sha(pinpath),manifestSha256=reg['manifestSha256'],
                           caseIds=sorted(selected),turns=len(expected)))
    for path in reg['taskAuthenticationCopies']:assert not Path(path).exists(),'Task authentication copy must be removed'
    gate=dict(at=time.time(),allNewTurnsSealed=True,answersReadBeforeSeal=False,registrationSha256=sha(registration),
              scopes=scopes,summary=dict(candidateCalls=calls,completedTurns=completed,sealedTurns=2*len(expected),sourceUnchangedAfterRun=True),
              noCandidateAnswersConversationsNativeResponsesOrScoresInspected=True)
    if reg.get('repair'):gate['repairOriginalInspectionGateSha256']=reg['repair']['originalInspectionGate']['sha256']
    assert all(not output.resolve().is_relative_to(Path(c['controlRoot']).resolve()) for c in collections)
    with output.open('x') as f:json.dump(gate,f,indent=2);f.write('\n')
    return dict(gate=str(output),gateSha256=sha(output),turns=2*len(expected))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('registration','collections','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(seal(a.registration,read(a.collections),a.output)))
