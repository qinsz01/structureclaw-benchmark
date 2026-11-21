"""Assemble a NAS staging edition; this does not grant acceptance or publish it."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import os
from pathlib import Path
import shutil

from .author import read,write
from .preflight import digest


def certified(draft,folders,case,turn):
    key=case['id']+'-'+turn['id'];matches=[]
    for folder in folders:
        status=folder/(key+'.status.json');reference=folder/(key+'.json')
        if not status.exists() or not reference.exists():continue
        record=read(status)
        if not record['passed']:continue
        assert digest(reference)==record['sha256'],'Certificate bytes changed'
        proof=read(reference)
        assert all(proof.get(k)==v for k,v in draft.items()),'Certificate does not describe the issued problem'
        assert proof['designSpaceSize']>=1_000_000
        assert proof['minimumSectionWitness']['feasible'] is False
        assert proof['optimumCost']>=proof['costLowerBound']>0 and proof['costAcceptanceFactor']==1.03
        assert proof['truths'] and proof['optimizationProof']
        matches.append((proof,dict(path=str(reference),sha256=record['sha256'],statusSha256=digest(status))))
    assert len(matches)<=1,'Ambiguous certificate provenance'
    return matches[0] if matches else None


def assemble(staging,packet,drafts,certificates,output,report,levels,ready_only):
    catalogue=read(staging/'catalogue.json');public_index=read(packet/'PUBLIC-INDEX.json')
    public={c['caseId']:c for c in public_index['packets']};complete={}
    assert len(public)==len(public_index['packets']),'Duplicate public case'
    eligible={c['id'] for c in catalogue['cases'] if c['level'] in levels and c['id'] in public}
    assert {c['id'] for c in catalogue['cases']} >= set(public),'Unknown public case'
    for draft in drafts:
        for path in (draft/'completed').glob('*.json'):
            c=read(path);assert c['caseId'] not in complete
            complete[c['caseId']]=draft
    chosen=[];private={};bindings=[];pending=[]
    for original in catalogue['cases']:
        if original['level'] not in levels or original['id'] not in public:continue
        case=deepcopy(original);refs=[];sources=[]
        for turn in case['turns']:
            path=complete[case['id']]/turn['private'];ref=read(path)
            if case['level']=='L4':
                result=certified(ref,certificates,case,turn)
                if result is None:pending.append(dict(caseId=case['id'],turnId=turn['id']));break
                ref,source=result;sources.append(dict(caseId=case['id'],turnId=turn['id'],**source))
            refs.append((turn['private'],ref))
        if len(refs)!=len(case['turns']):
            assert ready_only,'All selected whole cases require certified references'
            continue
        if case['id'].startswith('R150-'):
            case.setdefault('templateSeed',case['seed']);case['seed']=20261121
        chosen.append(case);private.update(refs);bindings.extend(sources)
    assert chosen
    if not ready_only:
        assert {c['id'] for c in chosen}==eligible,'All selected whole cases must be assembled'
    output.mkdir(parents=True,exist_ok=False)
    for case in chosen:
        for turn in case['turns']:
            source=packet/case['family']/case['id']/turn['id']
            target=output/turn['public'];shutil.copytree(source,target,copy_function=os.link)
            write(target/'task.json',{})
            write(output/turn['private'],private[turn['private']])
    catalogue['cases']=chosen;write(output/'catalogue.json',catalogue)
    paths=sorted(p for p in output.rglob('*') if p.is_file())
    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes=list(pool.map(digest,paths))
    files=[dict(path=p.relative_to(output).as_posix(),sha256=h,bytes=p.stat().st_size) for p,h in zip(paths,hashes)]
    manifest=dict(schemaVersion=3,edition='research150-staging',publishable=False,
                  sutCommit='807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',cases=chosen,files=files)
    write(output/'manifest.json',manifest)
    result=dict(cases=len(chosen),turns=sum(len(c['turns']) for c in chosen),candidateCalls=0,
                manifestSha256=digest(output/'manifest.json'),publicIndexSha256=digest(packet/'PUBLIC-INDEX.json'),
                certificateBindings=bindings,pendingCertificates=pending,accepted=False,published=False)
    write(report,result);return {k:v for k,v in result.items() if k not in ('certificateBindings','pendingCertificates')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('staging','packet','output','report'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('draft','certificate'):p.add_argument('--'+name,type=Path,action='append',required=True)
    p.add_argument('--levels',default='L1,L2,L3,L4');p.add_argument('--ready-only',action='store_true')
    a=p.parse_args();print(assemble(a.staging,a.packet,a.draft,a.certificate,a.output,a.report,set(a.levels.split(',')),a.ready_only))
