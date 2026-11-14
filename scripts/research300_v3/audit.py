"""Source-guided edition audit with public-only geometry transcription.

This is not an external blind review. Load-conversion conservation and model
physics are tested separately; this audit does not call copied authoring loads
an independent reconstruction of the complete engineering decision.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
from .support import V2,load
from .public_geometry import reconstruct,legacy_raster_transcription

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def close(a,b):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-9)
def geometry_equal(actual,expected):
    assert actual['coordinate_system']==expected['coordinate_system'],'Coordinate convention'
    an={n['id']:n for n in actual['nodes']};en={n['id']:n for n in expected['nodes']};assert an.keys()==en.keys(),'Joint identities'
    for nid,n in en.items():
        assert all(close(an[nid][k],n[k]) for k in 'xyz'),('Joint location',nid)
        assert an[nid]['restraints']==n['restraints'],('Joint supports',nid)
    ae={e['id']:e for e in actual['elements']};ee={e['id']:e for e in expected['elements']};assert ae.keys()==ee.keys(),'Member marks'
    for eid,e in ee.items():
        assert all(ae[eid][k]==e[k] for k in ['nodes','type','material','section']),('Construction connectivity/properties',eid)
        assert close(ae[eid].get('rotation_angle',0),e.get('rotation_angle',0)),('Section orientation',eid)
    assert actual['materials']==expected['materials'] and actual['sections']==expected['sections'],'Issued properties'
    return {'joints':len(en),'members':len(ee)}

def revision_check(public,expected,base):
    task=read(public/'task.json');ordinal=int(task['turnId'][1:]);text=task['instruction']
    if ordinal in [2,3]:
        if ordinal==2:
            match=re.search(r'X=([\d.e+\-]+) m 分界，西/东面压比 ([\d.e+\-]+)，总活荷载仍为 ([\d.e+\-]+) kN',text);assert match,'Unspecified Q revision'
            for k,v in zip(['splitX','westEastPressureRatio','totalLiveKN'],map(float,match.groups())):assert close(expected['liveRevision'][k],v),(k,v)
        else:assert '保留上一轮 Q 重分布' in text and expected.get('liveRevision'),'Lost Q revision'
    else:assert not expected.get('liveRevision'),'Unexpected live revision'
    if ordinal in [3,4]:
        assert expected.get('addedEquipment'),'Lost equipment'
        if ordinal==3:
            match=re.search(r'增加设备恒载 ([\d.e+\-]+) kN',text);assert match and close(float(match[1]),expected['addedEquipment']['weightKN'])
        else:assert '保留第3轮设备恒载' in text and '恢复为第1轮' in text
    else:assert not expected.get('addedEquipment'),'Unexpected equipment'
    for key in base:
        if key not in ['liveRevision','addedEquipment']:assert expected[key]==base[key],('Unissued input change',key)

def audit(edition,output):
    edition=Path(edition).resolve();manifest=read(edition/'manifest.json');old=load('v3_frozen_public_auditor',V2/'audit.py');records=[];transcriptions={}
    for row in manifest['files']:assert sha(edition/row['path'])==row['sha256'],row['path']
    assert Counter(c['level'] for c in manifest['cases'])=={'L1':30,'L2':60,'L3':120,'L4':90}
    for c in manifest['cases']:
        first=c['turns'][0];public=edition/first['public'];ref=read(edition/first['private']);row={'caseId':c['id'],'level':c['level'],'family':c['family'],'kind':ref['kind']}
        try:
            if c['level'] in ['L1','L2']:
                manual=legacy_raster_transcription(public) if c['family']=='MM' else None
                if manual:transcriptions[c['id']]=manual
                rebuilt=old.reconstruct_initial(public,manual);row['geometry']=geometry_equal(rebuilt,ref['model'])
                assert rebuilt['load_cases']==ref['model']['load_cases'],'Low-level issued loads'
                assert rebuilt['load_combinations']==ref['model']['load_combinations'],'Low-level combinations'
                row['geometryCarrier']='raster-font-template' if manual else 'tables'
            else:
                for path in public.rglob('*.json'):assert not old.full_models(read(path)),('Full model leaked in high-level input',path.name)
                assert not any(p.name in ['nodes.csv','members.csv','loads.json'] for p in public.rglob('*'))
                row['geometry']={}
                if ref['kind']=='project':
                    assert len(ref['truths'])==27 and len(ref['designGroups'])==3 and len(ref['constraints'])==4
                    assert ref['difficultyEvidence']['reactionDesignCouplingRelative']>.01
                    if ref['optimalDesigns']:assert len(ref['difficultyEvidence']['essentialConstraintFamilies'])>=2
                    for role in ['primary','upper']:
                        expected=deepcopy(ref[role+'Template'])
                        if role=='upper' and ref['integration']=='rigid':
                            for n in expected['nodes']:n['restraints']=[False,True,False,True,False,True]
                        row['geometry'][role]=geometry_equal(reconstruct(public/role),expected)
                    base=read(public/'load-zones.json');assert base==ref['loadRules']
                    row['designEvidence']=ref['difficultyEvidence'];row['integration']=ref['integration']
                else:
                    expected=ref['scenarios'][0]['model'] if ref['kind']=='analysis' else ref['model'];row['geometry']['structure']=geometry_equal(reconstruct(public/'structure'),expected)
                    base=read(public/'load-zones.json');assert base==(ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules'])
                    if ref['kind']=='analysis' and len(ref['scenarios'])==2:assert read(public/'proposed-revision.json')==ref['scenarios'][1]['loadRules']['liveRevision']
                for t in c['turns'][1:]:
                    r=read(edition/t['private']);p=edition/t['public'];rules=r['scenarios'][0]['loadRules'] if r['kind']=='analysis' else r['loadRules'];revision_check(p,rules,base)
                    assert not any(x.is_dir() for x in p.iterdir()),'Future revision supplies full geometry'
                row['geometryCarrier']='grid-raster-font-template' if c['family']=='MM' else 'construction-documents'
            row['passed']=True
        except Exception as error:row.update(passed=False,error=repr(error))
        records.append(row);print(json.dumps({k:v for k,v in row.items() if k!='geometry'},ensure_ascii=False),flush=True)
    result={'schemaVersion':3,'manifestSha256':sha(edition/'manifest.json'),'cases':len(records),'passed':sum(r['passed'] for r in records),'failed':sum(not r['passed'] for r in records),'scope':'Public-only construction/table/raster geometry reconstruction and load/revision specification completeness. Native qualification independently checks executed physics. Font-template transcription is not external blind review.','candidateCalls':0,'rows':records}
    output=Path(output);output.mkdir(parents=True,exist_ok=False);(output/'input-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(output/'low-level-visual-transcriptions.json').write_text(json.dumps(transcriptions,indent=2)+'\n');return result

def public_drawing_check(edition):
    """MM allows prose/specifications and pixels, never geometric source files."""
    allowed={'task.json','engineering-brief.md','engineering-revision.md','tool-contract.md','analysis-parameters.json','design-catalog.json','excitation.csv'}
    forbidden={'nodes','elements','coordinates','nodeCoordinates','restraints','jointPath','jointLocations','grid','coordinate_system','dimensionChains'}
    files=0;images=0
    def inspect(value):
        if isinstance(value,dict):
            assert not forbidden.intersection(value),('Geometric data leaked',forbidden.intersection(value))
            for v in value.values():inspect(v)
        elif isinstance(value,list):
            for v in value:inspect(v)
    from PIL import Image
    for folder in sorted((edition/'cases').glob('V3-MM-*/public')):
        for p in folder.rglob('*'):
            if not p.is_file():continue
            files+=1
            if p.suffix=='.png':
                with Image.open(p) as im:
                    assert max(im.size)<=2000,(p,im.size)
                    assert not im.info,('PNG metadata',p)
                images+=1
            else:
                assert p.name in allowed,('Unexpected public carrier',p)
                text=p.read_text()
                assert '<svg' not in text and 'data:image/svg' not in text,('Vector data leaked',p)
                if p.suffix=='.json':inspect(json.loads(text))
                if p.name=='task.json':text=json.loads(text).get('instruction','')
                if p.name!='tool-contract.md':assert not re.search(r'裸框架|签发|下发|作业证据|见证设计',text),('Unrevised prose',p)
                if p.name=='engineering-brief.md':
                    assert not re.search(r'实心点|空心圆|引线指向|节点编号对应|构件编号对应|→|Explicit elastic',text),('Legend or correspondence table',p)
                    assert not re.search(r'构件 [^\n。]*?(?:、[^\n。]*?){2,}采用材料',text),('Member property table',p)
                    assert not re.search(r'= [-+0-9.e]+ / [0-9]+',text),('Fractional numeric value',p)
    return {'files':files,'pngs':images,'passed':True,'scope':'MM public packets: carrier allowlist, recursive geometric-key rejection, vector-text rejection, PNG dimensions and empty metadata; load positions and section dimensions remain intentional specifications.'}

def audit_revision(source,edition,output):
    from .drawing_reader import specifications,zones,loads,reconstruct as drawing
    from .rewrite import models
    from .analyses import load_model,mass_model
    from .mechanics import project,rigid_project
    source=Path(source);edition=Path(edition);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    public_checks=public_drawing_check(edition)
    manifest=read(edition/'manifest.json');old_manifest=read(source/'manifest.json');records=[];proof={};checks=Counter()
    for f in manifest['files']:assert sha(edition/f['path'])==f['sha256'],f['path']
    def compare(a,b,path='',archived=False):
        if isinstance(b,dict):
            for k,v in b.items():assert k in a,(path,k);compare(a[k],v,path+'/'+k,archived)
        elif isinstance(b,list):
            assert len(a)==len(b),(path,len(a),len(b))
            for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+'/'+str(i),archived)
        elif isinstance(b,(int,float)) and not isinstance(b,bool):assert (close(a,b) if archived else math.isclose(a,b,rel_tol=1e-12,abs_tol=0)),(path,a,b)
        else:assert a==b,(path,a,b)
    def physical(actual,expected,key):
        for field in ['nodes','elements','materials','sections']:
            aa={x['id']:x for x in actual[field]};ee={x['id']:x for x in expected[field]}
            if field in ['materials','sections']:
                used={e['material' if field=='materials' else 'section'] for e in expected['elements']};ee={k:v for k,v in ee.items() if k in used}
            assert aa.keys()==ee.keys(),(key,field)
            fields={'nodes':['x','y','z','restraints'],'elements':['nodes','type','material','section'],'materials':['E','G','nu','rho'],'sections':['shape','properties']}[field]
            for ident,e in ee.items():
                for k in fields:
                    if k in e:compare(aa[ident].get(k),e[k],key+'/'+ident+'/'+k)
                if field=='elements':
                    compare(aa[ident].get('rotation_angle',0),e.get('rotation_angle',0));compare(aa[ident].get('releases',{}),e.get('releases',{}))
        compare(actual['analysis_control'],expected['analysis_control'],key+'/analysis_control')
        compare(actual['metadata'].get('elementReferenceVectors',{}),expected.get('metadata',{}).get('elementReferenceVectors',{}),key+'/referenceVectors')
    def model_for_solver(got,spatial):
        m={k:deepcopy(v) for k,v in got.items() if k!='dimensionChains'}
        m.update(schema_version='2.2.0',unit_system='SI',coordinate_system={'dimension':'3d' if spatial else '2d','plane':None if spatial else 'xz','semantics':'global-z-up','version':1,'dof_order':['ux','uy','uz','rx','ry','rz']},load_cases=[],load_combinations=[],stories=[])
        # Identity order is not geometry. Use the marks' natural order when
        # evaluating the deterministic independent stiffness arithmetic.
        for key in ['nodes','elements']:m[key].sort(key=lambda x:x['id'])
        return m
    for c in manifest['cases']:
        for t in c['turns']:
            assert (edition/t['private']).read_bytes()==(source/t['private']).read_bytes();checks['privateFiles']+=1
            before=read(source/t['public']/'task.json');after=read(edition/t['public']/'task.json')
            for k,v in before.items():
                if k not in ['instruction','interactionRule','loadInput','attachments']+(['authoringBasis'] if c['family']=='MM' else []):assert after[k]==v,(c['id'],t['id'],k)
            checks['taskContracts']+=1
            if c['family']!='MM':
                for f in (source/t['public']).rglob('*'):
                    if f.is_file() and f.name!='task.json' and f.suffix!='.md':assert f.read_bytes()==(edition/t['public']/f.relative_to(source/t['public'])).read_bytes();checks['unchangedDataFiles']+=1
        if c['family']!='MM':continue
        row={'caseId':c['id'],'passed':False};records.append(row)
        try:
            t=c['turns'][0];public=edition/t['public'];ref=read(edition/t['private']);low=c['level'] in ['L1','L2'];rebuilt={}
            text=(public/'engineering-brief.md').read_text()
            for role,expected in models(ref).items():
                folder=public if low else public/role
                from .drawings import geometry_pages
                title=c['id'] if low else c['id']+' '+{'primary':'主体','upper':'上部梁','structure':'结构'}[role]
                aliases={r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if role=='upper' else None
                with tempfile.TemporaryDirectory() as temp:
                    geometry_pages(expected,temp,title,aliases,audit=True)
                    assert {p.name for p in Path(temp).glob('*.png')}=={p.name for p in folder.glob('drawing-*.png')},('Unexpected PNG sheets',folder)
                    for png in Path(temp).glob('*.png'):assert png.read_bytes()==(folder/png.name).read_bytes(),('PNG rendering differs',folder,png.name)
                    got=specifications(temp,expected['coordinate_system']['dimension']=='3d',folder)
                    if role=='upper':interface_aliases=drawing(temp,folder)['interfaces']
                physical(got,expected,c['id']+'/'+role)
                proof[c['id']+'/'+role]=got.pop('dimensionChains')
                for nid,sheets in proof[c['id']+'/'+role].items():assert set().union(*(set(v) for v in sheets.values()))>=set('xyz' if expected['coordinate_system']['dimension']=='3d' else 'xz'),(c['id'],nid,'Dimension coverage')
                rebuilt[role]=model_for_solver(got,expected['coordinate_system']['dimension']=='3d');checks['models']+=1
            if low:
                for node in rebuilt['structure']['nodes']:
                    expected_node=next(n for n in ref['model']['nodes'] if n['id']==node['id'])
                    compare(node.get('mass',0),expected_node.get('mass',0),c['id']+'/'+node['id']+'/mass')
                actual=loads(text);expected=ref['model']['load_cases'];compare(actual,expected,c['id']+'/loads');checks['loadStates']+=1
                combinations=[{'id':cid,'factors':{k:float(v) for v,k in re.findall(r'([+\-0-9.eE]+)([A-Za-z]\w*)',terms.replace(' − ',' -').replace(' + ',' +'))}} for cid,terms in re.findall(r'荷载组合 (.*?)：(.*?)。',text)]
                compare(combinations,ref['model']['load_combinations'],c['id']+'/combinations')
            else:
                rules=zones(text,ref['kind']=='project');expected_rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules'];compare(expected_rules,rules,c['id']+'/zoneInputs')
                if ref['kind']=='project':
                    aliases=interface_aliases;interface=[{'upperSupport':k,'primaryJoint':v} for k,v in aliases.items()];compare(interface,ref['interface'])
                    catalog=read(public/'design-catalog.json');compare(catalog['catalog'],ref['catalog']);compare(catalog['groups'],ref['designGroups'])
                    calc=rigid_project if ref['integration']=='rigid' else project
                    originals={role:model_for_solver(model,model['coordinate_system']['dimension']=='3d') for role,model in models(ref).items()}
                    for truth in ref['truths']:
                        actual=calc(rebuilt['primary'],rebuilt['upper'],interface,rules,truth['choice'])
                        original=calc(originals['primary'],originals['upper'],interface,ref['loadRules'],truth['choice'])
                        for key in ['primarySections','upperSections','combinedSections','primaryLoadCases','upperLoadCases','combinedLoadCases']:
                            if key in truth:
                                # Names and display types have no mechanical
                                # effect; section shape/properties do.
                                if key.endswith('Sections'):
                                    expected_sections={s['id']:s for s in truth[key]}
                                    for section in actual[key]:
                                        expected_section=expected_sections[section['id']];compare(section['shape'],expected_section['shape']);compare(section['properties'],expected_section['properties'])
                                else:
                                    compare(actual[key],original[key],c['id']+'/'+truth['id']+'/'+key)
                                    # Repeating the untouched archived input can differ in
                                    # last-bit stiffness arithmetic. Preserve the original
                                    # archive check separately from the 1e-12 roundtrip.
                                    compare(original[key],truth[key],c['id']+'/'+truth['id']+'/archive/'+key,archived=True)
                        checks['designLoadStates']+=1
                elif ref['kind']=='analysis':
                    for scenario in ref['scenarios']:
                        current=deepcopy(rules)
                        if scenario['id']=='relocated':
                            match=re.search(r'relocated 方案只调整 Q：以 X = (.*?) m 为界，西、东面压之比为 (.*?)，活荷载总量仍为 (.*?) kN',text);assert match
                            current['liveRevision']=dict(zip(['splitX','westEastPressureRatio','totalLiveKN'],map(float,match.groups())))
                        actual=load_model(rebuilt['structure'],current);compare(actual['load_cases'],scenario['model']['load_cases'],c['id']+'/'+scenario['id']+'/loads');checks['loadStates']+=1
                else:
                    match=re.search(r'质量由 D \+ (.*?)×Q',text);assert match
                    actual,_=mass_model(rebuilt['structure'],rules,float(match[1]));expected={n['id']:n for n in ref['model']['nodes']}
                    for n in actual['nodes']:compare(n.get('mass',0),expected[n['id']].get('mass',0),c['id']+'/'+n['id']+'/mass')
                    compare(actual['load_cases'],ref['model']['load_cases'],c['id']+'/loads');checks['massStates']+=1
                    params=read(public/'analysis-parameters.json');expected=deepcopy(ref['parameters'])
                    if 'groundMotion' in expected:
                        import csv
                        values=[float(r['acceleration']) for r in csv.DictReader((public/'excitation.csv').open())];compare(values,expected.pop('groundMotion'));params.pop('groundMotionFile')
                    compare(params,expected,c['id']+'/parameters')
            row['passed']=True
        except Exception as error:
            import traceback
            traceback.print_exc();row['error']=repr(error)
        print(json.dumps(row,ensure_ascii=False),flush=True)
    result={'publicChecks':public_checks,'cases':len(records),'passed':sum(r['passed'] for r in records),'checks':dict(checks),'rows':records,'scope':'Regenerated drawing primitives bound byte-for-byte to public PNGs; dimensions, joint/member leaders, direction arrows, support and release symbols; printed property/load sentences; independent local stiffness arithmetic for design transfer loads. Public specifications and reconstructed inputs/loads use 1e-12 relative tolerance; repeated stiffness loads are also checked against archived values with the original arithmetic tolerance (1e-10 relative, 1e-9 absolute). No evaluated system or model calls.'}
    (output/'roundtrip.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(output/'dimension-chains.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path);a=p.parse_args();r=audit_revision(a.source,a.edition,a.output) if a.source else audit(a.edition,a.output);print(json.dumps({k:v for k,v in r.items() if k!='rows'}));raise SystemExit(r['passed']!=r['cases'])
