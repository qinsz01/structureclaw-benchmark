"""Pre-register a metadata-only, fixed-seed stratified L4 human-reading pilot."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import random


def sample(source,previous,output):
    source,previous,output=map(Path,(source,previous,output))
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    prior=json.loads(previous.read_bytes())
    catalogue=json.loads((source/'catalogue.json').read_bytes())
    cases=[c for c in catalogue['cases'] if c['level']=='L4']
    assert len(cases)==90
    inventory=json.loads((previous.parent/'future90-readonly-inventory-r1.json').read_bytes())
    metadata={c['caseId']:c for c in inventory['rows']}
    mandatory={'V3-INT-097','V3-STD-096'}
    cells=[(f,l) for f in ('STD','MM','INT') for l in ('zh','en')]
    rng=random.Random(20261120)
    for attempt in range(1,1000001):
        chosen=[];strata=[]
        for family,language in cells:
            pool=sorted(c['id'] for c in cases if c['family']==family and c['language']==language)
            fixed=sorted(mandatory&set(pool))
            selected=fixed+rng.sample([c for c in pool if c not in mandatory],3-len(fixed))
            chosen+=selected;strata.append(dict(family=family,language=language,pool=pool,selected=selected))
        selected=[c for c in cases if c['id'] in chosen]
        counts=Counter(c['topologyFingerprint'] for c in selected)
        duplicates=[key for key,n in counts.items() if n>1]
        exception=next(c['topologyFingerprint'] for c in selected if c['id']=='V3-INT-097')
        if duplicates!=[exception] or counts[exception]!=2:continue
        if set(chosen)&set(prior['caseIds']):continue
        if sum(metadata[c]['dimensions']['primary']=='3d' for c in chosen)<4:continue
        if sum([m['type'] for m in metadata[c]['primaryMaterials']]==['concrete'] for c in chosen)<2:continue
        # The inherited concrete scope covers moment frames, without RC truss
        # reinforcement design. Eligibility is fixed from metadata, not scores.
        if any([m['type'] for m in metadata[c]['primaryMaterials']]==['concrete'] and
               not set(metadata[c]['primaryElementTypes'])<=set(('beam','column')) for c in chosen):continue
        break
    else:raise ValueError('No admissible stratified sample')
    inputs={}
    for c in selected:
        for turn in c['turns']:
            for p in [source/turn['private'],*sorted((source/turn['public']).rglob('*'))]:
                if p.is_file():inputs[p.relative_to(source).as_posix()]=sha(p)
    result=dict(createdAt=datetime.now(timezone.utc).isoformat(),seed=20261120,
        algorithm='Python Random(20261120), lexically sorted pools, cells STD/MM/INT x zh/en; mandatory mixed pair; first rejection-sample satisfying metadata constraints',
        acceptedDraw=attempt,source=str(source),sourceManifestSha256=sha(source/'manifest.json'),
        sourceCatalogueSha256=sha(source/'catalogue.json'),previousSampleSha256=sha(previous),
        cells=strata,caseIds=sorted(chosen),sourceInputs=inputs,
        duplicateMandatoryPair=sorted(mandatory),duplicateExceptionAuthorization='pending user answer; no candidate or independent-reader invocation permitted',
        overlapWithPrevious=[],cases=18,plannedTurns=sum(len(c['turns']) for c in selected),
        primary3d=[c for c in sorted(chosen) if metadata[c]['dimensions']['primary']=='3d'],
        primaryConcrete=[c for c in sorted(chosen) if [m['type'] for m in metadata[c]['primaryMaterials']]==['concrete']],
        model='gpt-6.1-sol',reasoningEffort='high',workers=4,
        budget=dict(wallTimeSecondsPerTurn=1800,nativeAttemptsPerTurn=128,toolCallsPerTurn=200),
        sutCommit='807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',candidateCalls=0,
        inspectOnlyAfterAllTurnsSealed=True,feedback=False,reanswer=False,formalRun=False,
        geometryToleranceM=.001,propertyRelativeTolerance=.001,loadRelativeTolerance=.001,
        costAcceptanceFactor=1.03,minimumDesignSpace=1000000)
    with output.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source','previous','output'):p.add_argument('--'+key,required=True)
    a=p.parse_args();r=sample(a.source,a.previous,a.output)
    print(json.dumps({k:v for k,v in r.items() if k not in ('sourceInputs','cells')},ensure_ascii=False))
