"""Check that final bilingual wording names real objects and explicit scopes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from .scope_audit import paragraphs
from .rewrite import models
from .language_audit import visible_task

CHECKS=('transfer_joint_wording','numbering_categories','load_case_order','colon_lowercase','upper_beam_restraint_object')
TRANSFER='按线性距离权重分配给设备力位置两侧最近的两个传力节点（即上部支座对应的主体节点）'


def check_wording(text,ms,ref=None,english_text=''):
    hits=[]
    def fail(check,paragraph):hits.append({'check':check,'text':paragraph})
    if ref and ref['kind']=='project':
        if TRANSFER not in text:fail('transfer_joint_wording','Missing explicit transfer-node rule')
        ns={n['id']:n for n in ref['primaryTemplate']['nodes']}
        xs=sorted(ns[r['primaryJoint']]['x'] for r in ref['interface'])
        x=ref['loadRules']['equipmentAction']['positionX']
        if not xs[0]<=x<=xs[-1]:fail('transfer_joint_wording','Equipment outside the transfer-node range; no private extrapolation rule')
    for _,scope,p in paragraphs(text):
        if scope=='upper' and ms.get('primary',{}).get('coordinate_system',{}).get('dimension')=='3d' and re.search(r'(?:所有节点均约束|各节点约束平面外自由度) uy、rx、rz',p):fail('upper_beam_restraint_object',p)
        if '编号' not in p and '编入' not in p:continue
        for role,m in ms.items():
            if scope and scope!=role:continue
            ns={n['id']:n for n in m['nodes']};es=m['elements'];types={e['type'] for e in es}
            columns={n for e in es if e['type']=='column' for n in e['nodes']}
            beams={n:[e for e in es if e['type']=='beam' and n in e['nodes']] for n in ns}
            tips={n for n in ns if n not in columns and len(beams[n])==1 and not any(ns[n]['restraints'][i] for i in [0,2,4])}
            ridges={n for n in ns if n not in columns and len(beams[n])==2 and all(ns[v]['z']<ns[n]['z'] for e in beams[n] for v in e['nodes'] if v!=n)}
            divisions={n for n in ns if n not in columns and n not in ridges and len(beams[n])==2}
            axial={n for e in es if e['type'] in ['truss','brace'] for n in e['nodes']}
            bottom=min(ns[n]['z'] for n in (axial if '先编轴力杆' in p else ns))
            horizontal=[e for e in es if ns[e['nodes'][0]]['z']==ns[e['nodes'][1]]['z']]
            categories={r'下弦':any(ns[e['nodes'][0]]['z']==bottom for e in horizontal),r'上弦':any(ns[e['nodes'][0]]['z']>bottom for e in horizontal),r'竖杆':any(ns[a]['x']==ns[b]['x'] and ns[a]['y']==ns[b]['y'] and ns[a]['z']!=ns[b]['z'] for e in es for a,b in [e['nodes']]),r'梁(?:内|上)分点':bool(divisions),r'悬挑端':bool(tips),r'屋脊节点':bool(ridges),r'柱线|先柱|再柱|最后柱|下方柱':'column' in types,r'再梁|编梁|梁段|通向 [XY] 正向的梁':'beam' in types,r'桁架杆':'truss' in types,r'斜撑':'brace' in types}
            for pattern,exists in categories.items():
                if not exists and re.search(pattern,p):fail('numbering_categories',p+' ['+role+': '+pattern+']')
            if '斜杆' in p and not any(ns[a]['z']!=ns[b]['z'] and any(ns[a][k]!=ns[b][k] for k in 'xy') for e in es for a,b in [e['nodes']]):fail('numbering_categories',p+' ['+role+': diagonal]')
    order=re.findall(r'(?m)^工况 ([DQW]) 为',text)
    if order!=sorted(order,key='DQW'.index):fail('load_case_order',' / '.join(order))
    # SI components and proper tool names retain their spelling after a colon.
    for word in re.findall(r':[ \t]+([A-Z][a-z]+)\b',re.sub(r'```[\s\S]*?```|`[^`]*`','',english_text)):
        if word not in {'Fx','Fy','Fz','Mx','My','Mz','Python','Luoyang'}:fail('colon_lowercase',word)
    return {'counts':{k:sum(h['check']==k for h in hits) for k in CHECKS},'hits':hits,'passed':not hits}


def audit(edition,opposite):
    edition=Path(edition);opposite=Path(opposite);manifest=json.loads((edition/'manifest.json').read_text());counts=Counter({k:0 for k in CHECKS});hits=[]
    for c in manifest['cases']:
        zh,en=(edition,opposite) if c['language']=='zh' else (opposite,edition)
        ref=json.loads((edition/c['turns'][0]['private']).read_text());ms=models(ref)
        for t in c['turns']:
            for p in sorted((zh/t['public']).rglob('*')):
                if p.suffix not in ['.md','.csv','.json']:continue
                other=en/t['public']/p.relative_to(zh/t['public'])
                text=p.read_text();eng=other.read_text()
                if p.name=='task.json':text=visible_task(json.loads(text));eng=visible_task(json.loads(eng))
                result=check_wording(text if p.suffix!='.csv' else '',ms,ref if p.name=='engineering-brief.md' else None,eng)
                counts.update(result['counts']);hits += [dict(caseId=c['id'],turn=t['id'],file=str(p.relative_to(zh/t['public'])),**h) for h in result['hits']]
    return {'counts':dict(counts),'hits':hits,'passed':not hits}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',type=Path,required=True);p.add_argument('--opposite',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=audit(a.edition,a.opposite);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['counts']);raise SystemExit(not r['passed'])
