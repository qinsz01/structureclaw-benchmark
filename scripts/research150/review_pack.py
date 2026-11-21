"""Build maintainer-only question and answer notes outside the repository."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path

from .author import read,write
from .assemble import certified
from .preflight import digest


def answer_notes(ref):
    if ref['kind']=='project':
        if not ref.get('truths'):
            return dict(status='pending-exact-certificate',codeConditions=ref['codeConditions'],
                        constraints=ref['constraints'],designSpaceSize=ref['designSpaceSize'])
        truth=next(t for t in ref['truths'] if t['id']==ref['optimalDesigns'][0])
        return dict(status='certified-reference; native acceptance tracked separately',
                    optimumCost=ref['optimumCost'],costLowerBound=ref['costLowerBound'],
                    maximumAcceptedCost=1.03*ref['optimumCost'],designSpaceSize=ref['designSpaceSize'],
                    minimumSectionWitness=ref['minimumSectionWitness'],
                    design={ref['humanGroupNames'][k]:v for k,v in truth['choice'].items()},
                    metrics=truth['metrics'],utilizations=truth['utilizations'],
                    codeConditions=ref['codeConditions'],codeValues=ref['codeValues'])
    if ref.get('scenarios'):
        return dict(status='authored-reference; native acceptance tracked separately',
                    scenarios=[{k:v for k,v in s.items() if k!='model'} for s in ref['scenarios']])
    return dict(status='authored-reference; native acceptance tracked separately',
                **{k:v for k,v in ref.items() if k in ('kind','engine','requests','derived','modalTruth',
                    'parameters','referenceChecks','clarificationFields','massRule')})


def build(staging,packet,drafts,certificates,output):
    index=read(packet/'PUBLIC-INDEX.json');public={c['caseId']:c for c in index['packets']}
    providers={}
    for draft in drafts:
        for path in (draft/'completed').glob('*.json'):
            cid=read(path)['caseId'];assert cid not in providers;providers[cid]=draft
    cases=[c for c in read(staging/'catalogue.json')['cases'] if c['id'] in public]
    assert {c['id'] for c in cases}==set(public)
    output.mkdir(parents=True,exist_ok=False)

    def one(case):
        folder=output/case['id'];folder.mkdir();notes=[];pending=[]
        for t in case['turns']:
            turn=next(ti for ti in public[case['id']]['turns'] if ti['id']==t['id'])
            question=folder/t['id']/'question';question.mkdir(parents=True)
            for f in turn['files']:
                source=packet/f['path'];os.link(source,question/source.name)
            source=providers[case['id']]/t['private'];ref=read(source)
            binding=dict(path=str(source),sha256=digest(source))
            if case['level']=='L4':
                proof=certified(ref,certificates,case,t)
                if proof:ref,binding=proof
                else:pending.append(t['id'])
            answer=answer_notes(ref)
            write(folder/t['id']/'answer-notes.json',dict(caseId=case['id'],turnId=t['id'],
                  privateReference=binding,notes=answer))
            notes.extend([f"### {t['id']}",f"题面：[{t['id']}/question]({t['id']}/question)",
                          f"答案要点：[{t['id']}/answer-notes.json]({t['id']}/answer-notes.json)",
                          '```json',json.dumps(answer,ensure_ascii=False,indent=2),'```',''])
        (folder/'REVIEW.md').write_text('\n\n'.join([f"# {case['id']}",
            f"{case['level']} / {case['family']} / {case['language']} / {case['engine']}",
            '仅供维护者：问题和答案要点。不得投递候选或作为题库公开材料。',*notes])+'\n')
        return dict(caseId=case['id'],pendingCertificateTurns=pending,
                    notesSha256=digest(folder/'REVIEW.md'),turns=len(case['turns']))

    with ThreadPoolExecutor(max_workers=8) as pool:rows=list(pool.map(one,cases))
    result=dict(cases=len(rows),turns=sum(r['turns'] for r in rows),candidateCalls=0,
                publicIndexSha256=digest(packet/'PUBLIC-INDEX.json'),maintainerOnly=True,
                allAnswerCertificatesReady=not any(r['pendingCertificateTurns'] for r in rows),rows=rows)
    write(output/'INDEX.json',result)
    (output/'README.md').write_text('# 维护者逐题审阅包\n\n仅供维护者，不发布。每题目录含全部轮次题面及答案要点；验收状态以独立证据为准。\n\n'+
        '\n'.join(f"- [{r['caseId']}]({r['caseId']}/REVIEW.md)" for r in rows)+'\n')
    return {k:v for k,v in result.items() if k!='rows'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('staging','packet','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('draft','certificate'):p.add_argument('--'+name,type=Path,action='append',required=True)
    a=p.parse_args();print(build(a.staging,a.packet,a.draft,a.certificate,a.output))
