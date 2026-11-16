"""Regressions for pilot P01–P07 and inclined-beam terminology, on final carriers."""
import argparse
from collections import Counter,defaultdict
from copy import deepcopy
import csv
import json
from pathlib import Path
import re

from .drawing_reader import loads,zones
from .languages import recover_text
from .packet_audit import compare,decode_support
from .rewrite import models
from .scope_audit import check_scope,internal_names,scoped_text

CHECKS=('P01_density','P02_support_dofs','P03_load_sentences','P04_width_boundary','P05_gridline_range','P06_member_types','P07_wind_nodes','P08_inclined_beams')
UNIT_GLUE=r'(?:kg/m³|kN/m²|kN/m|kN·m|MPa|m/s²|kN|(?<=\d )m(?!m)|(?<=\d )s)(?=[A-Za-z])'


def load_sentences(text,english=False):
    """Each listed line/point load must carry a complete, unit-checked component."""
    count_words={'mode','modes','member','members','story','stories','span','spans','segment','segments','support','supports','static','schema','significant','steel','share'}
    glued=[m[0] for m in re.finditer(UNIT_GLUE,text) if m[0] not in ['m','s'] or re.match(r'[A-Za-z]+',text[m.start():])[0] not in count_words]
    assert not glued,('Unit joined to a letter',glued)
    if english:
        for p in re.split(r'\n\n|(?<=\.) (?=Apply )',text):
            if re.match(r'Apply (?:a uniform line load|uniform line loads|the following .*?(?:load|loads)|identical .*?point loads)',p):
                assert re.search(r'\b(?:global|local)\b',p),('Missing coordinate frame',p)
                natural=re.fullmatch(r'Apply a uniform line load (.*?) in (?:global|local) coordinates to (.+?)\.?',p.strip())
                parts=[natural[2]+': '+natural[1]] if natural else p.split('as follows: ',1)[1].split('; ') if 'as follows: ' in p else [p]
                for part in parts:
                    target,values=part.rsplit(': ',1)
                    assert target.strip() and not re.search(r'\b[FMw][xyz] = |kN',target),('Damaged target',part)
                    components=re.findall(r'([FMw][xyz]) = ([+\-0-9.eE]+) (kN/m|kN·m|kN)(?=[,.;]|$)',values)
                    assert components,('Missing load component',part)
                    assert len(components)==len(re.findall(r'[FMw][xyz] = ',values)),('Unparsed component',part)
                    for key,_,unit in components:assert unit==('kN/m' if key[0]=='w' else 'kN·m' if key[0]=='M' else 'kN'),part
    return True


def wind_nodes(model):
    # Expand the printed predicate directly. A Y line with just one roof point
    # has no strip and contributes no endpoint, even if that point is highest.
    top={}
    for n in model['nodes']:
        key=(n['x'],n['y'])
        if key not in top or n['z']>top[key]['z']:top[key]=n
    rows=defaultdict(list)
    for n in top.values():rows[n['y']].append(n)
    endpoints={n['id']:n for row in rows.values() if len(row)>=2 for n in row}
    high=max(n['z'] for n in endpoints.values())
    return sorted(nid for nid,n in endpoints.items() if abs(n['z']-high)<1e-9)


def gridline_ranges(text,model):
    """Interpret axis indices as coordinate bounds, independently of aliases."""
    from .presentation import grid,floor_levels
    from .drawing_reader import member_selector,resolve_locations
    axes=grid(model);ns={n['id']:n for n in model['nodes']};checked=0
    for match in re.finditer(r'(\d+) 层(?: ([0-9A-Z]+) 轴)? ([0-9A-Z]+)~([0-9A-Z]+) 轴之间的梁(中点)?',text):
        level,fixed,a,b,mid=match.groups();axis='x' if a.isdigit() else 'y';other='y' if axis=='x' else 'x'
        index=lambda v:int(v)-1 if v.isdigit() else ord(v)-65
        lo,hi=axes[axis][index(a)],axes[axis][index(b)];z=floor_levels(model)[int(level)]
        constant=axes[other][index(fixed)] if fixed else axes[other][0]
        if mid:
            expected={n['id'] for n in ns.values() if n[axis]==(lo+hi)/2 and n[other]==constant and n['z']==z}
            actual=set(resolve_locations(match[0],model))
        else:
            expected={e['id'] for e in model['elements'] if e['type']=='beam' and {ns[n][axis] for n in e['nodes']}=={lo,hi} and all(ns[n][other]==constant and ns[n]['z']==z for n in e['nodes'])}
            actual=member_selector(model)(match[0])
        assert expected and actual==expected,(match[0],actual,expected)
        checked+=1
    return checked


def audit(edition,opposite):
    edition,opposite=map(Path,[edition,opposite]);manifest=json.loads((edition/'manifest.json').read_text());counts=Counter({k:0 for k in CHECKS});hits=[];records=[]
    def check(name,fn,where):
        try:return fn()
        except (AssertionError,ValueError,KeyError,StopIteration,IndexError) as error:
            counts[name]+=1;hits.append({'check':name,**where,'error':repr(error)})
    for c in manifest['cases']:
        zh,en=(edition,opposite) if c['language']=='zh' else (opposite,edition)
        first=c['turns'][0];initial=(zh/first['public']/'engineering-brief.md').read_text();ref0=json.loads((edition/first['private']).read_text());ms=models(ref0)
        for t in c['turns']:
            ref=json.loads((edition/t['private']).read_text());texts={};where={'caseId':c['id'],'turn':t['id']};row={**where,'fields':[]}
            for p in sorted((zh/t['public']).rglob('*')):
                if p.suffix not in ['.md','.csv']:continue
                rel=p.relative_to(zh/t['public']);a=p.read_text();b=(en/t['public']/rel).read_text()
                # Read English leaves from the released sentence, never from the private input.
                check('P03_load_sentences',lambda a=a,b=b,p=p: (load_sentences(a),load_sentences(b,True),compare(recover_text(a,b,p.suffix),a) if p.name!='tool-contract.md' else True),{**where,'file':str(rel)})
                texts[str(rel)]=a
            combined=initial+'\n\n'+texts.get('engineering-revision.md','')
            for role,m in models(ref).items():
                base=internal_names(scoped_text(initial,role),m)
                row.setdefault('gridlineRangeChecks',{})[role]=check('P05_gridline_range',lambda:gridline_ranges(base,ms[role]),{**where,'role':role})
                for material in m['materials']:
                    if material['id'] not in {e['material'] for e in m['elements']}:continue
                    if 'rho' in material:
                        def density():
                            p=re.search(r'材料 '+re.escape(material['id'])+r' 为[^。]*。',base);assert p,material['id']
                            v=re.search(r'ρ = ([+\-0-9.eE]+) kg/m³',p[0]);assert v,material['id'];compare(float(v[1]),material['rho'])
                        check('P01_density',density,{**where,'role':role,'material':material['id']})
                        row['fields'].append({'field':role+'/materials/'+material['id']+'/rho','carrier':'t1/engineering-brief.md','value':material['rho']})
                scope=check_scope(initial,ms)
                for hit in scope['hits']:
                    if hit['check'].startswith('member_type'):counts['P06_member_types']+=1;hits.append({'check':'P06_member_types',**where,**hit})
                # Named drawing supports are checked against the complete private masks.
                for desc in re.findall(r'(?:图示)?((?:固定支座|铰支座|竖向支承、水平可滑动支座)（[^。]*?）)',base):
                    def support():
                        mask=decode_support(desc,m['coordinate_system']['dimension']=='3d')
                        assert mask in [n['restraints'] for n in m['nodes']],desc
                    check('P02_support_dofs',support,{**where,'role':role})
                # CSV node masks are individually expanded and compared, including free nodes.
                schedule=zh/first['public']/'nodes.csv'
                if schedule.exists():
                    for n in csv.DictReader(schedule.open()):
                        if '所属' in n and n['所属']!={'primary':'主体','upper':'上部','structure':'主体'}[role]:continue
                        if n['编号'] not in {v['id'] for v in m['nodes']}:continue
                        check('P02_support_dofs',lambda n=n:compare(decode_support(n['支座'],m['coordinate_system']['dimension']=='3d'),next(v['restraints'] for v in m['nodes'] if v['id']==n['编号'])),{**where,'role':role,'node':n['编号']})
                if re.search(r'竖向滑动|vertical roller',base):counts['P02_support_dofs']+=1;hits.append({'check':'P02_support_dofs',**where})
                ns={n['id']:n for n in m['nodes']};diagonals=[e for e in m['elements'] if ns[e['nodes'][0]]['z']!=ns[e['nodes'][1]]['z'] and any(ns[e['nodes'][0]][k]!=ns[e['nodes'][1]][k] for k in 'xy')]
                if diagonals and all(e['type']=='beam' for e in diagonals):
                    check('P08_inclined_beams',lambda:compare(bool(re.search(r'斜杆|diagonals',base)),False),{**where,'role':role})
            check('P05_gridline_range',lambda:compare(bool(re.search(r'[0-9A-Z]+[~–][0-9A-Z]+ 跨梁',combined)),False),where)
            if c['level'] in ['L1','L2']:
                # Complete load state is checked by packet_audit; check every published clause here too.
                check('P03_load_sentences',lambda:loads(internal_names(initial,ref0['model']),ref0['model']),where)
                if t['id']!='t1':check('P03_load_sentences',lambda:loads(internal_names(texts.get('engineering-revision.md',''),ref['model']),ref['model']),where)
            elif ref['kind']=='project':
                def width():
                    r=zones(initial,True);compare(r['zones'],ref['loadRules']['zones'])
                    task=json.loads((edition/t['public']/'task.json').read_text())
                    compare(task['constraints'],ref['constraints'])
                    compare(task['integration'],ref['integration'])
                    assert '受荷宽度分界与 Q 面压分界相互独立' in initial
                    assert not re.search(r'(?:西区|东区)（[^。]+Y 向受荷宽度',initial)
                    if t['id'] in ['t2','t3']:
                        assert '受荷宽度分界及各区宽度' in combined
                        compare(ref['loadRules']['zones'],ref0['loadRules']['zones'])
                    row['widthIntervals']=[{k:z[k] for k in ['startX','endX','widthM']} for z in r['zones']]
                    row['QPressureBoundary']=ref['loadRules'].get('liveRevision',{}).get('splitX',r['zones'][0]['endX'])
                check('P04_width_boundary',width,where)
            else:
                def wind():
                    assert '在作为屋面条带端点的节点中，取 Z 最高的全部节点' in initial
                    from .analyses import load_model
                    scenarios=ref.get('scenarios',[{'model':ref.get('model'),'loadRules':ref.get('loadRules')}])
                    for scenario in scenarios:
                        m=scenario['model'];rules=scenario['loadRules'];targets=wind_nodes(m);zero=deepcopy(rules);zero['horizontalAction'].update(fxKN=0.,fyKN=0.)
                        base=load_model(m,zero)
                        def horizontal(mm):
                            out=defaultdict(lambda:[0.,0.])
                            for case in mm['load_cases']:
                                if case['id']=='W':
                                    for l in case['loads']:
                                        if l['type']=='nodal':
                                            out[l['node']][0]+=l.get('fx',0);out[l['node']][1]+=l.get('fy',0)
                            return out
                        a,b=horizontal(m),horizontal(base);loaded=[]
                        for nid in a.keys()|b.keys():
                            delta=[a[nid][i]-b[nid][i] for i in range(2)];want=[rules['horizontalAction'][k]/len(targets) if nid in targets else 0. for k in ['fxKN','fyKN']]
                            for x,y in zip(delta,want):assert abs(x-y)<=1e-10*max(1,abs(y)),(nid,delta,want)
                            if any(abs(v)>1e-10 for v in delta):loaded.append(nid)
                        assert sorted(loaded)==targets
                        row.setdefault('windNodes',[]).append(targets)
                check('P07_wind_nodes',wind,where)
            records.append(row)
    return {'counts':dict(counts),'hits':hits,'passed':not hits,'cases':len(manifest['cases']),'turns':len(records),'rows':records}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',required=True);p.add_argument('--opposite',required=True);p.add_argument('--output',required=True);a=p.parse_args();r=audit(a.edition,a.opposite);Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['counts']);raise SystemExit(not r['passed'])
