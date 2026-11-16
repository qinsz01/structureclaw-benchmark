"""Public predicates for exceptions, floor areas, deletions and member ends."""
from pathlib import Path
import re
from .explicit_targets_v4 import public_graph,select,address
from .point_targets_v4 import choose
from .public_selection_v4 import NUM,xyz,spans,cum,public_nodes

def parse(case,edition,optical):
    first=Path(edition)/case['turns'][0]['public'];text=(first/'engineering-brief.md').read_text();role='primary' if '### 主体' in text or '### Primary structure' in text else 'structure';g=None;records=[]
    for turn in case['turns']:
        for p in sorted((Path(edition)/turn['public']).glob('*.md')):
            if p.name=='tool-contract.md':continue
            for raw in re.split(r'\n\n|。|(?<=\.) (?=[A-Z])',p.read_text()):
                kind=None
                if re.search(r'floor area loads|楼面面荷载',raw):kind='floor-area'
                if re.search(r'Delete the following nodes',raw):kind='deleted-nodes'
                if re.search(r'Delete the following members',raw):kind='deleted-members'
                if re.search(r'半段梁|half of the beam',raw) and re.search(r'释放|Release',raw):kind='released-end'
                if re.search(r'除.*外的所有节点|At all nodes except',raw) and not re.search(r'J\d',raw):kind='except-support'
                if re.search(r'除.*外.*全部梁|all beams excluding',raw) and re.search(r'w[xyz] = ',raw):kind='except-load'
                if re.search(r'floor|层',raw,re.I) and re.search(r'diagonal positions',raw):kind='diagonals'
                if re.search(r'exclude nodes restrained in X|X 向固定节点不计入参与质量',raw):kind='mass-targets'
                if re.search(r'outer X-direction beams',raw) and 'wz = ' in raw:kind='outer-x-load'
                if re.search(r'除节点 J\d+|nodes except J\d+|every node except J\d+',raw):kind='named-support'
                if re.search(r'接口处开放 ry|release ry at interfaces',raw):kind='rigid-interface-open'
                if re.search(r'除构件.*外的上端 Z.*采用',raw):kind='except-section'
                if re.search(r'Retain a node at (?:midspan|[0-9.]+ times).*Level|第 \d+ 层左起第 \d+ 跨梁在.*保留.*节点',raw):kind='retained-node'
                if re.search(r'各分点保留节点|Retain a node at every division point|retain a node at every division point',raw):kind='division-nodes'
                if re.search(r'仅与轴力杆相连且未标支座|unsupported nodes connected only to axial members',raw):kind='axial-only-nodes'
                if re.search(r'In span \d+ from the left at Level \d+, retain a node',raw):kind='retained-node'
                if not kind:continue
                if kind=='division-nodes' and role=='primary':
                    drawings=sorted((first/'upper').glob('drawing-*.png'))
                    if drawings:
                        import json
                        from .raster_selection_v4 import decode
                        upper=[]
                        for png in drawings:
                            fact=Path(optical)/('--'.join(png.relative_to(edition).parts)+'.json');upper+=decode(json.loads(fact.read_bytes()),png,horizontal_only=True)['nodes']
                    else:upper=public_nodes(first,text,'upper')
                    records.append({'turnId':turn['id'],'kind':kind,'role':'upper','path':str(p.relative_to(edition)),'text':raw.strip(),'targets':sorted({(round(n['x'],8),) for n in upper})});continue
                desired_role='upper' if kind=='division-nodes' and role=='primary' else role
                if g is None or g['role']!=desired_role:g=public_graph(case,edition,optical,desired_role)
                ns=g['nodes'];zs=sorted({n['z'] for n in ns});xs=sorted({n['x'] for n in ns if n['z']==zs[0]});ys=sorted({n['y'] for n in ns if n['z']==zs[0]});edges=g['elements']
                row={'turnId':turn['id'],'kind':kind,'role':g['role'],'path':str(p.relative_to(edition)),'text':raw.strip()}
                if kind=='axial-only-nodes':
                    assert re.search(r'Vertical members starting at the lowest elevation are columns|从最低标高起的竖杆为柱',text),'Unparsed public axial-only classification'
                    column_points={xyz(n) for n in ns if n['z']==zs[0]}
                    for base in [n for n in ns if n['z']==zs[0]]:
                        above=[n for n in ns if n['x']==base['x'] and n['y']==base['y'] and n['z']>base['z']];assert above;column_points.add(xyz(min(above,key=lambda n:n['z'])))
                    row['targets']=sorted({xyz(n) for n in ns}-column_points)
                if kind=='division-nodes':
                    selected=ns
                    if re.search(r'Beyond the rightmost support',raw):
                        minimum=cum(min(n['x'] for n in ns),spans(g['text'],'X'))[-1];selected=[n for n in ns if n['x']>=minimum];row['minimumX']=minimum
                    row['targets']=sorted({(round(n['x'],8),) for n in selected})
                if kind=='retained-node':
                    zh=re.search(r'第 (\d+) 层左起第 (\d+) 跨梁在(?:跨中|距左柱 ('+NUM+r') 倍跨长处)',raw)
                    en=re.search(r'Retain a node at (midspan|'+NUM+r' times the span from the left column) (?:of |in )span (\d+) (?:from the left )?at Level (\d+)',raw)
                    if zh:lev,bay=map(int,zh.groups()[:2]);fraction=float(zh[3]) if zh[3] else .5
                    else:
                        alternate=re.search(r'In span (\d+) from the left at Level (\d+), retain a node at ('+NUM+r') times',raw)
                        assert en or alternate,('Unparsed retained point',raw)
                        if alternate:bay,lev=int(alternate[1]),int(alternate[2]);fraction=float(alternate[3])
                        else:lev,bay=int(en[3]),int(en[2]);fraction=.5 if en[1]=='midspan' else float(en[1].split()[0])
                    row['targets']=[(round(xs[bay-1]+fraction*(xs[bay]-xs[bay-1]),8),ys[0],zs[lev])]
                if kind=='mass-targets':
                    assert re.search(r'所有底层节点采用固定|At all base nodes, restrain ux|图示固定支座|drawing symbol denotes a fixed support',text),'Public X-fixed support definition missing';row['targets']=sorted({xyz(n) for n in ns if n['z']>zs[0]})
                if kind=='outer-x-load':
                    row['targets']=select(g,raw);row['components']={k:float(v) for k,v in re.findall(r'(w[xyz]) = ('+NUM+r') kN/m',raw)};row['loadCase']='D'
                if kind=='named-support':
                    # The complete public node count and printed contiguous ID
                    # convention determine this namespace, independent of order.
                    assert re.search(r'J001.*(?:increment|加 1|位数)|starting at J001',text,re.S),'Missing public ID convention'
                    universe={f'J{i:03}' for i in range(1,len(ns)+1)};exception=re.search(r'除节点 (.*?) 外|nodes except (.*?), restrain|every node except (J\d+)',raw)
                    assert exception,row;excluded=set(re.findall(r'J\d+',next(v for v in exception.groups() if v)));row['excludedIds']=sorted(excluded);row['targets']=[(v,) for v in sorted(universe-excluded)]
                    if re.search(r'另约束 ry|also restrain ry',raw):row['dof']='ry';row['additionalOnly']=True
                    else:
                        m=re.search(r'(?:restrain|约束) (.*?)(?:[;；（，]|\(|$)',raw,re.I);assert m,row;row['restraints']=[d in re.findall(r'\b(?:u[xyz]|r[xyz])\b',m[1]) for d in ['ux','uy','uz','rx','ry','rz']]
                if kind=='rigid-interface-open':row['targets']=[(v,) for v in re.findall(r'S[0-3] (?:对应|corresponds to) (J\d+)',text)]
                if kind=='except-section':
                    z=float(re.search(r'Z = ('+NUM+r') m',raw)[1]);excluded=set(re.findall(r'\b[xcy]\d+-\d+-\d+\b',raw));assert all(e.get('id') for e in edges),'Exception IDs must be printed in members.csv';row['targets']=sorted({address(e) for e in edges if e['type']=='beam' and e['id'] not in excluded and max(n['z'] for n in e['points'])==z});row['section']=re.search(r'截面 ([^。\s]+)',raw)[1];row['material']=re.search(r'材料 ([^、]+)',raw)[1]
                if kind=='floor-area':row['targets']=sorted({address(e) for e in edges if e['type']=='beam' and e['points'][0]['y']==e['points'][1]['y'] and max(n['z'] for n in e['points'])>zs[0]})
                if kind=='deleted-nodes':
                    row['targets']=sorted({xyz(n) for x,y,lev in re.findall(r'intersection of gridlines (\d+)/([A-Z]) at Level (\d+)',raw) for n in ns if n['x']==xs[int(x)-1] and n['y']==ys[ord(y)-65] and n['z']==zs[int(lev)]})
                if kind=='deleted-members':
                    targets=[]
                    for lev,x,y in re.findall(r'Level (\d+) column at gridlines (\d+)/([A-Z])',raw):targets += [address(e) for e in edges if e['type']=='column' and all(n['x']==xs[int(x)-1] and n['y']==ys[ord(y)-65] for n in e['points']) and max(n['z'] for n in e['points'])==zs[int(lev)]]
                    targets+=select(g,raw)
                    for lev,x,a,b in re.findall(r'Level (\d+) beam on gridline (\d+), between gridlines ([A-Z])[–~]([A-Z])',raw):
                        targets += [address(e) for e in edges if e['type']=='beam' and all(n['z']==zs[int(lev)] and n['x']==xs[int(x)-1] and ys[ord(a)-65]<=n['y']<=ys[ord(b)-65] for n in e['points'])]
                    row['targets']=sorted(set(targets))
                if kind=='released-end':
                    beam=sorted((e for e in edges if e['type']=='beam'),key=lambda e:min(n['x'] for n in e['points']));left=bool(re.search(r'左|left',raw));chosen=beam[0] if left else beam[-1];row['targets']=[address(chosen)];row['end']='i' if left else 'j';row['dof']='ry'
                if kind=='except-support':
                    if re.search(r'left support|左端支座',raw):excluded=[min(ns,key=lambda n:n['x'])]
                    elif re.search(r'第 1 跨跨中|midspan of span 1',raw):
                        ends=cum(min(n['x'] for n in ns),spans(g['text'],'X'));excluded=[n for n in ns if abs(n['x']-(ends[0]+ends[1])/2)<1e-8]
                    else:excluded=[n for n in ns if n['z']==zs[0] and n['x'] in [min(v['x'] for v in ns),max(v['x'] for v in ns)]]
                    row['targets']=sorted({xyz(n) for n in ns}-{xyz(n) for n in excluded});m=re.search(r'(?:restrain|约束) (.*?)(?:[;；（，]|\(|$)',raw,re.I);assert m,row;row['restraints']=[d in re.findall(r'\b(?:u[xyz]|r[xyz])\b',m[1]) for d in ['ux','uy','uz','rx','ry','rz']]
                if kind=='except-load':
                    if re.search(r'左跨跨中至中间支座|beam segment between midspan',raw):
                        beam=sorted((e for e in edges if e['type']=='beam'),key=lambda e:min(n['x'] for n in e['points']));row['targets']=[address(e) for i,e in enumerate(beam) if i not in [1,len(beam)-1]]
                    elif re.search(r'上端 Z',raw):
                        z=float(re.search(r'Z = ('+NUM+r') m',raw)[1]);excluded=set(re.findall(r'\b[xcy]\d+-\d+-\d+\b',raw));assert all(e.get('id') for e in edges),'Exception IDs must be printed in members.csv';row['targets']=sorted({address(e) for e in edges if e['type']=='beam' and e['id'] not in excluded and max(n['z'] for n in e['points'])==z})
                    else:row['targets']=select(g,raw)
                    row['components']={k:float(v) for k,v in re.findall(r'(w[xyz]) = ('+NUM+r') kN/m',raw)};row['loadCase']='Q' # resolved below from public preceding case heading
                    before=p.read_text().split(raw,1)[0];cases=re.findall(r'工况 (\w+) 为|Load case (\w+) is',before)
                    if cases:row['loadCase']=next(v for v in cases[-1] if v)
                if kind=='diagonals':
                    targets=[]
                    for lev,span in re.findall(r'[Ll]evel (\d+), span (\d+), truss member rising toward the upper right',raw):
                        lo,hi=zs[int(lev)-1],zs[int(lev)];a,b=xs[int(span)-1],xs[int(span)];targets.append(tuple(sorted([(a,ys[0],lo),(b,ys[0],hi)])))
                    row['targets']=targets
                assert row['targets'],('Empty public conditional target',row);records.append(row)
    return {'caseId':case['id'],'role':role,'records':records}
