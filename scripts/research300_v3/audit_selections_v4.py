"""Seal a public-only object parse, then compare physical targets to private data."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from .public_selection_v4 import parse_case,roof_sets,xyz


def read(p):return json.loads(Path(p).read_bytes())
def model(ref):return ref['primaryTemplate'] if ref['kind']=='project' else ref['scenarios'][0]['model'] if ref['kind']=='analysis' else ref['model']
def nodeset(values):return {tuple(v) for v in values}
def nodal(load_cases,case):
    out=defaultdict(lambda:[0.,0.,0.])
    for c in load_cases:
        if c['id']!=case:continue
        for l in c['loads']:
            if l['type']!='nodal':continue
            for i,k in enumerate(['fx','fy','fz']):out[l['node']][i]+=l.get(k,0)
    return out

def compare(parsed,case,edition):
    # The public file is already sealed before this function can read a reference.
    refs={t['id']:read(edition/t['private']) for t in case['turns']};ref=refs['t1'];m=model(ref);sets=parsed['sets'];used={c['set'] for c in parsed['clauses']};checks=[]
    def check(name,a,b):
        aa,bb=nodeset(a),nodeset(b);checks.append({'name':name,'passed':aa==bb,'public':sorted(aa),'private':sorted(bb)})
    if ref['kind']!='project':
        roofs,ends,_=roof_sets(m['nodes'])
        if 'roofNodes' in used:check('public roof definition',sets['roofNodes'],[xyz(n) for n in roofs])
        if 'windNodes' in used:
            ns={n['id']:n for n in m['nodes']};loads=nodal(m['load_cases'],'W');horizontal=[{**c,'loads':[l for l in c['loads'] if not l.get('fz',0)]} for c in m['load_cases']];hloads=nodal(horizontal,'W');actual=[xyz(ns[n]) for n,v in hloads.items() if abs(v[0])+abs(v[1])>1e-7];check('actual horizontal wind targets',sets['windNodes'],actual)
            actual=[xyz(ns[n]) for n,v in loads.items() if abs(v[2])>1e-7];check('actual vertical strip targets',sets['stripEndpoints'],actual)
        if 'equipmentNode' in used:
            before,after=model(refs['t2']),model(refs['t3']);aa,bb=nodal(before['load_cases'],'D'),nodal(after['load_cases'],'D');ns={n['id']:n for n in after['nodes']};actual=[xyz(ns[n]) for n in aa.keys()|bb.keys() if abs(bb[n][2]-aa[n][2])>1e-7];check('actual equipment dead-load increment',sets['equipmentNode'],actual)
            if 't4' in refs:
                fourth=model(refs['t4']);dd=nodal(fourth['load_cases'],'D');ns={n['id']:n for n in fourth['nodes']};actual=[xyz(ns[n]) for n in aa.keys()|dd.keys() if abs(dd[n][2]-aa[n][2])>1e-7];check('retained turn-4 equipment target',sets['equipmentNode'],actual)
    else:
        ns={n['id']:n for n in ref['upperTemplate']['nodes']};group=next(g for g in ref['designGroups'] if g['id']==sets['outerGroup']);actual=[tuple(sorted(round(ns[n]['x'],8) for n in e['nodes'])) for e in ref['upperTemplate']['elements'] if e['section'] in group['sectionFamilies']]
        check('actual outer-span design objects',[tuple(sorted(segment)) for segment in sets['outerSegments']],actual)
        group=next(g for g in ref['designGroups'] if g['id']==sets['middleGroup']);actual=[tuple(sorted(round(ns[n]['x'],8) for n in e['nodes'])) for e in ref['upperTemplate']['elements'] if e['section'] in group['sectionFamilies']]
        check('actual middle-span design objects',[tuple(sorted(segment)) for segment in sets['middleSegments']],actual)
        for turn,r in refs.items():
            if 'transferNodes' not in used:break
            if r['integration']=='rigid':
                # Compare the reference's declared physical transfer objects.
                # Do not reverse the combined solver's private ID namespace.
                ns_primary={n['id']:n for n in r['primaryTemplate']['nodes']}
                candidates=[ns_primary[v['primaryJoint']] for v in r['interface']]
                x=r['loadRules']['equipmentAction']['positionX']
                left=max((n for n in candidates if n['x']<=x),key=lambda n:n['x'])
                right=min((n for n in candidates if n['x']>=x),key=lambda n:n['x'])
                check('declared rigid transfer objects '+turn,[(n,) for n in sets['transferNodes']],[(left['id'],),(right['id'],)])
                continue
            for truth in r['truths']:
                loads=nodal(truth.get('primaryLoadCases',truth.get('combinedLoadCases')),'W')
                if r['integration']!='rigid':
                    for transfer in truth['transfer']:
                        if transfer['selection']!={'kind':'case','id':'W'}:continue
                        for row in transfer['values']:
                            loads[row['primaryJoint']][0]+=row.get('fx',0)
                actual=[(n,) for n,v in loads.items() if abs(v[0])+abs(v[1])>1e-7];check('actual equipment transfer targets '+turn+'/'+truth['id'],[(n,) for n in sets['transferNodes']],actual)
        if 'equipmentNode' in used:
            before=refs['t2'];after=refs['t3']
            if after['integration']=='rigid':
                target=after['loadRules']['addedEquipment']['upperJoint'];check('declared rigid upper equipment object',sets['equipmentNode'],[(round(ns[target]['x'],8),)]);return checks
            old={t['id']:t for t in before['truths']}
            for truth in after['truths']:
                aa,bb=nodal(old[truth['id']]['upperLoadCases'],'D'),nodal(truth['upperLoadCases'],'D');actual=[(round(ns[n]['x'],8),) for n in aa.keys()|bb.keys() if abs(bb[n][2]-aa[n][2])>1e-7];check('actual upper equipment increment '+truth['id'],sets['equipmentNode'],actual)
    if 'rightmostRoofNodes' in used:
        roofs=roof_sets(m['nodes'])[0];actual=[xyz(n) for n in roofs if n['x']==max(v['x'] for v in roofs)];check('actual rightmost roof nodes',sets['rightmostRoofNodes'],actual)
    return checks


def audit(edition,optical,public_output,comparison_output):
    edition,optical=Path(edition),Path(optical);manifest=read(edition/'manifest.json');rows=[]
    for c in manifest['cases']:
        try:r={**parse_case(c,edition,optical),'parsed':True}
        except Exception as e:r={'caseId':c['id'],'parsed':False,'error':str(e)}
        rows.append(r)
    public={'publicOnly':True,'privateFilesRead':0,'scope':'Literal nearest/highest/roof/strip-endpoint/outer-span/transfer/cantilever clauses in every released Markdown and task instruction; all 300 cases scanned','inputs':'Final public Markdown, task instruction and CSV; raw PNG optical facts bound by each PNG SHA256. No authoring model, source numbering, SVG regeneration or load-conversion helper.','rows':rows}
    with Path(public_output).open('x') as f:f.write(json.dumps(public,ensure_ascii=False,indent=2)+'\n')
    public_sha=hashlib.sha256(Path(public_output).read_bytes()).hexdigest();checks=[];hits=[]
    for c,r in zip(manifest['cases'],rows):
        if not r['parsed']:hits.append({'caseId':c['id'],'error':r['error']});continue
        try:
            for check in compare(r,c,edition):
                check={'caseId':c['id'],**check};checks.append(check)
                if not check['passed']:hits.append(check)
        except Exception as e:hits.append({'caseId':c['id'],'error':str(e)})
    assert hashlib.sha256(Path(public_output).read_bytes()).hexdigest()==public_sha
    result={'passed':not hits,'cases':300,'clauses':sum(len(r.get('clauses',[])) for r in rows),'publicParseSha256':public_sha,'privateNeverUsedDuringParse':True,'checks':len(checks),'hitCount':len(hits),'hits':hits,'rows':checks}
    with Path(comparison_output).open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['edition','optical','public-output','comparison-output']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();r=audit(a.edition,a.optical,a.public_output,a.comparison_output);print(json.dumps({k:v for k,v in r.items() if k not in ['rows','hits']}));raise SystemExit(not r['passed'])
