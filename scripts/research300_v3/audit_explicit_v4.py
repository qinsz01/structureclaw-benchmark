"""Seal independent public condition targets before reading references."""
from pathlib import Path
import json,hashlib,math
from .explicit_targets_v4 import parse as explicit_parse,xyz
from .point_targets_v4 import parse as point_parse
from .special_targets_v4 import parse as special_parse
def parse(c,e,o):
 r=explicit_parse(c,e,o);r['records']+=point_parse(c,e,o)['records']+special_parse(c,e,o)['records'];return r
def audit(edition,optical,public,comparison):
 edition,optical,public,comparison=map(Path,[edition,optical,public,comparison]);m=json.loads((edition/'manifest.json').read_bytes());rows=[]
 for c in m['cases']:
  try:r={**parse(c,edition,optical),'parsed':True}
  except Exception as e:r={'caseId':c['id'],'parsed':False,'error':str(e)}
  rows.append(r)
 with public.open('x') as f:f.write(json.dumps({'publicOnly':True,'privateFilesRead':0,'inputs':'Released Markdown and CSV, PNG optical facts bound by SHA256; literal public ID convention only; no authoring mapping or load-conversion helper','rows':rows},ensure_ascii=False,indent=2)+'\n')
 public_hash=hashlib.sha256(public.read_bytes()).hexdigest();checks=[];hits=[]
 for c,r in zip(m['cases'],rows):
  if not r['parsed']:hits.append({'caseId':c['id'],'error':r['error']});continue
  refs={t['id']:json.loads((edition/t['private']).read_bytes()) for t in c['turns']}
  for row in r['records']:
   ref=refs[row['turnId']];model=ref['upperTemplate'] if row.get('role')=='upper' else ref['primaryTemplate'] if ref['kind']=='project' else ref['scenarios'][0]['model'] if ref['kind']=='analysis' else ref['model'];ns={n['id']:n for n in model['nodes']};edges={e['id']:e for e in model['elements']};actual=[]
   edgekey=lambda e:tuple(sorted(xyz(ns[n]) for n in e['nodes']))
   try:
    if row['kind']=='base-supports':actual=[xyz(n) for n in ns.values() if n['restraints']==row['restraints']]
    if row['kind']=='axial-only-nodes':actual=[xyz(n) for n in ns.values() if n['restraints'][4] and not all(n['restraints'])]
    if row['kind']=='division-nodes':actual=[(round(n['x'],8),) for n in ns.values() if n['x']>=row.get('minimumX',float('-inf'))]
    if row['kind']=='retained-node':actual=[xyz(n) for n in ns.values() if xyz(n) in {tuple(v) for v in row['targets']}]
    if row['kind']=='mass-targets':actual=[xyz(n) for n in ns.values() if n.get('mass',0)>0]
    if row['kind']=='named-support':actual=[(n['id'],) for n in ns.values() if n['id'] not in row['excludedIds'] and (n['restraints'][4] if row.get('additionalOnly') else n['restraints']==row['restraints'])]
    if row['kind']=='rigid-interface-open':actual=[(v['primaryJoint'],) for v in ref['interface'] if not next(n for n in ref['combinedTemplate']['nodes'] if n['id']=='P-'+v['primaryJoint'])['restraints'][4]]
    if row['kind']=='except-section':actual=[edgekey(e) for e in edges.values() if e['section']==row['section'] and e['material']==row['material']]
    if row['kind']=='outer-x-load':
     cs=next(cc for cc in model['load_cases'] if cc['id']==row['loadCase']);ids={l['element'] for l in cs['loads'] if l['type']=='distributed' and all(abs(l.get(k,0)-v)<1e-7 for k,v in row['components'].items())};actual=[edgekey(edges[e]) for e in ids]
    if row['kind']=='floor-area':
     cs=next(cc for cc in model['load_cases'] if cc['id']=='D');ids={l['element'] for l in cs['loads'] if l['type']=='distributed' and l.get('wz',0)!=0};actual=[edgekey(edges[e]) for e in ids]
    if row['kind'] in ['deleted-nodes','deleted-members']:
     prev=refs['t'+str(int(row['turnId'][1:])-1)];oldmodel=prev['model'];oldns={n['id']:n for n in oldmodel['nodes']}
     if row['kind']=='deleted-nodes':actual=[xyz(n) for n in oldns.values() if n['id'] not in ns]
     else:actual=[tuple(sorted(xyz(oldns[n]) for n in e['nodes'])) for e in oldmodel['elements'] if e['id'] not in edges]
    if row['kind']=='released-end':actual=[edgekey(e) for e in edges.values() if e.get('releases',{}).get(row['end'],{}).get(row['dof'])]
    if row['kind']=='except-support':actual=[xyz(n) for n in ns.values() if n['restraints']==row['restraints']]
    if row['kind']=='except-load':
     cs=next(cc for cc in model['load_cases'] if cc['id']==row['loadCase']);ids={l['element'] for l in cs['loads'] if l['type']=='distributed' and all(abs(l.get(k,0)-v)<1e-7 for k,v in row['components'].items())};actual=[edgekey(edges[e]) for e in ids]
    if row['kind']=='diagonals':actual=[edgekey(e) for e in edges.values() if edgekey(e) in {tuple(tuple(v) for v in t) for t in row['targets']}]
    if row['kind']=='point-support':actual=[xyz(n) for n in ns.values() if n['restraints']==row['restraints']]
    if row['kind']=='brace':actual=[edgekey(e) for e in edges.values() if edgekey(e)==tuple(sorted(tuple(v) for v in row['targets']))];actual=[v for pair in actual for v in pair]
    if row['kind']=='point-load':
     cs=next(cc for cc in model['load_cases'] if cc['id']==row['loadCase']);actual=[xyz(ns[l['node']]) for l in cs['loads'] if l['type']=='nodal' and all(abs(l.get(k,0)-row['components'].get(k,0))<1e-7 for k in ['fx','fy','fz','mx','my','mz'])]
    if row['kind']=='rotation':actual=[edgekey(e) for e in edges.values() if float(e.get('rotation_angle',0))%180==90]
    if row['kind']=='load':
     cs=next(cc for cc in model['load_cases'] if cc['id']==row['loadCase']);ids={l['element'] for l in cs['loads'] if l['type']=='distributed' and all(abs(l.get(k,0)-v)<1e-7 for k,v in row['components'].items())};actual=[edgekey(edges[e]) for e in ids]
    if row['kind']=='section':
     ids={s['id'] for s in model['sections'] if s['id']==row['section']}
     if not ids:
      b,h=[v/1000 for v in row['sectionDimensionsMM']];fac=row['inertiaFactor'];a=b*h;iy=b*h**3/12*fac;iz=h*b**3/12*fac
      ids={s['id'] for s in model['sections'] if all(math.isclose(s['properties'][k],v,rel_tol=1e-6,abs_tol=1e-12) for k,v in [('A',a),('Iy',iy),('Iz',iz)])}
     assert ids,('No physical section identity',row['section']);actual=[edgekey(e) for e in edges.values() if e['section'] in ids and (not row.get('material') or e['material']==row['material'])]
    # Selected declarations with identical physical fields are unioned in a
    # second pass below; keep each public target set visible here.
    key=(c['id'],row['turnId'],row['kind'],row.get('section'),row.get('material'),tuple(row.get('restraints',[])),row.get('dof'),row.get('end'),tuple(sorted(row.get('components',{}).items())),row.get('loadCase'))
    checks.append({'caseId':c['id'],'row':row,'key':key,'actual':actual})
   except Exception as e:hits.append({'caseId':c['id'],'error':str(e),'row':row})
 groups={}
 def freeze(x):return tuple(freeze(v) for v in x) if isinstance(x,(list,tuple)) else x
 for ch in checks:
  key=freeze(ch['key']);g=groups.setdefault(key,{'caseId':ch['caseId'],'kind':ch['row']['kind'],'public':set(),'private':set(),'texts':[]});g['public'].update(freeze(v) for v in ch['row']['targets']);g['private'].update(freeze(v) for v in ch['actual']);g['texts'].append(ch['row']['text'])
 for g in groups.values():
  if g['public']!=g['private']:hits.append({**g,'public':sorted(g['public']),'private':sorted(g['private'])})
 result={'cases':300,'parsed':sum(r['parsed'] for r in rows),'records':sum(len(r.get('records',[])) for r in rows),'checks':len(groups),'publicParseSha256':hashlib.sha256(public.read_bytes()).hexdigest(),'hitCount':len(hits),'hits':hits}
 result['passed']=not hits;result['privateNeverUsedDuringParse']=True
 assert hashlib.sha256(public.read_bytes()).hexdigest()==public_hash
 with comparison.open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 return result

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['edition','optical','public-output','comparison-output']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();r=audit(a.edition,a.optical,a.public_output,a.comparison_output);print(json.dumps({k:v for k,v in r.items() if k!='hits'}));raise SystemExit(not r['passed'])
