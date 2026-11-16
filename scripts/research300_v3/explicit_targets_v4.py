"""Public-only floor/grid/range target sets, independent of authoring helpers."""
import csv
from collections import defaultdict
from pathlib import Path
import re,json
from .public_selection_v4 import public_nodes,scoped,xyz,NUM,cum,values
from .raster_selection_v4 import decode,number

TRIGGER=r'beam members with upper ends|columns within|outer X-direction beams|\d+ 层 \d+/[A-Z] 轴柱.*采用|corner columns|edge columns|interior columns|角柱采用|边柱（不含角柱）采用|中柱采用|范围内的柱|层全部梁|层全部柱|Level \d+ X-direction beams|Level \d+ beam|Level \d+ column|columns excluding|beams excluding|除 .*轴柱|所有底层节点|At all base nodes|(?:beams|columns) at Level|beams within|members within|范围内的梁|\d+ 层(?: [0-9A-Z]+ 轴)?(?: [0-9A-Z]+[~–][0-9A-Z]+ 轴之间)?(?:的)?梁'

def public_graph(case,edition,optical,role='structure'):
    folder=Path(edition)/case['turns'][0]['public'];text=(folder/'engineering-brief.md').read_text();part=scoped(text,role) if role!='structure' else text
    drawings=folder if case['level'] in ['L1','L2'] else folder/role;pngs=sorted(drawings.glob('drawing-*.png'))
    if pngs:
        nodes=[];records=[];support_xs=set();grid_axes={k:set() for k in 'xy'}
        for png in pngs:
            r=json.loads((Path(optical)/('--'.join(png.relative_to(edition).parts)+'.json')).read_bytes());decoded=decode(r,png)['nodes'];nodes+=decoded;records.append(r)
            # Dimension strings also locate gridlines without member nodes.
            for axis in ('xy' if any(t['text']=='Z' and t['box'][1]<150 for t in r['brownTexts']) else []):
                vals=[]
                for t in r['brownTexts']:
                    value=number(t.get('pixelTranscription',t['text']))
                    if value is None or t['box'][3]-t['box'][1]<28:continue
                    if axis=='x' and t['box'][1]>max(v[1] for v in r['nodes'])+70:vals.append((t['box'][1],t['box'][0],value))
                    if axis=='y' and t['box'][2]<min(v[0] for v in r['nodes'])-40:vals.append((t['box'][0],-t['box'][1],value))
                if vals and decoded:
                    carrier=(max if axis=='x' else max)(v[0] for v in vals);chain=sorted((v for v in vals if abs(v[0]-carrier)<5),key=lambda v:v[1])
                    origin=min(n[axis] for n in decoded);grid_axes[axis].update(cum(origin,[v[2] for v in chain]))
            if re.search(r'所有杆件均为梁|All members are beams',part):
                from PIL import Image
                im=Image.open(png).convert('RGB')
                for i,n in enumerate(decoded):
                    px,py=map(round,r['nodes'][i%len(r['nodes'])])
                    if any(im.getpixel((px+dx,py+dy))==(0,0,0) for dx in [-1,0,1] for dy in range(6,13)):support_xs.add(n['x'])
        # A printed range denotes repeated parallel views, not two isolated
        # planes. Fill only the intermediate coordinates printed in other views.
        axes={k:sorted({n[k] for n in nodes}) for k in 'xyz'}
        for r in records:
            top=[t for t in r['brownTexts'] if t['box'][1]<150];axis=next((t['text'].lower() for t in top if t['text'] in ['X','Y','Z']),None)
            if not axis:continue
            val=next((t.get('pixelTranscription',t['text']).replace('m','').strip() for t in top if re.search(r'\d.*[~\-].*\d',t['text'])),None)
            if not val:continue
            bits=re.split(r'~|(?<=\d)-(?=\d)',val);bounds=[number(x) for x in bits]
            if len(bounds)!=2 or None in bounds:continue
            partnodes=decode(r,drawings/Path(r['path']).name)['nodes'];lo,hi=bounds
            for n in partnodes:
                for v in axes[axis]:
                    if lo<=v<=hi:nodes.append({**n,axis:v})
        nodes=list({xyz(n):n for n in nodes}.values())
    else:
        try:nodes=public_nodes(folder,text,role)
        except ValueError:
            col=re.search(r'base at X = ('+NUM+r') m, Y = ('+NUM+r') m and elevation ('+NUM+r') m.*?segments? of heights? ([^m]+) m|柱底 X = ('+NUM+r') m，Y = ('+NUM+r') m，标高 ('+NUM+r') m；.*?段高依次为 ([^m]+) m',part,re.S)
            assert col,'No independent public column geometry'
            data=[v for v in col.groups() if v is not None];x,y,z=map(float,data[:3]);nodes=[dict(x=x,y=y,z=v) for v in cum(z,values(data[3]))]
    # Explicitly retained floor footprints override a full Cartesian grid.
    levels=sorted({n['z'] for n in nodes});xs=sorted({n['x'] for n in nodes});ys=sorted({n['y'] for n in nodes})
    for lev,xa,xb,ya,yb in re.findall(r'At Level (\d+), retain gridlines (\d+)[–~](\d+)/([A-Z])[–~]([A-Z])',part)+re.findall(r'(\d+) 层的轴网范围为 (\d+)[~–](\d+)/([A-Z])[~–]([A-Z]) 轴',part):
        nodes=[n for n in nodes if n['z']!=levels[int(lev)] or xs[int(xa)-1]<=n['x']<=xs[int(xb)-1] and ys[ord(ya)-65]<=n['y']<=ys[ord(yb)-65]]
    ns={n.get('id',str(i)):n for i,n in enumerate(nodes)};elements=[];schedule=folder/'members.csv'
    if schedule.exists():
        for row in csv.DictReader(schedule.read_text().splitlines()):
            group=row.get('所属',row.get('Substructure'))
            if group and group not in {'structure':['主体','Primary structure'],'primary':['主体','Primary structure'],'upper':['上部','Upper structure','Upper beam']}[role]:continue
            a=row.get('i 节点',row.get('i node',row.get('i-node')));b=row.get('j 节点',row.get('j node',row.get('j-node')))
            if not a or not b or a not in ns or b not in ns:continue
            kind=row.get('类型',row.get('Type'));kind={'梁':'beam','柱':'column','桁架杆':'truss','斜撑':'brace'}.get(kind,str(kind).lower())
            elements.append({'id':row.get('ID',row.get('编号')),'type':kind,'points':[ns[a],ns[b]]})
    if not elements:
        plan_edges=set();plan_levels=set()
        if pngs:
            from PIL import Image
            for record in records:
                if not any(t['text']=='Z' and t['box'][1]<150 for t in record['brownTexts']):continue
                png=drawings/Path(record['path']).name;decoded=decode(record,png)['nodes'];im=Image.open(png).convert('RGB');pixels=record['nodes'];plan_levels.update(n['z'] for n in decoded)
                for i,a in enumerate(decoded):
                    for j,b in enumerate(decoded[i+1:],i+1):
                        if a['z']!=b['z'] or (a['x']!=b['x'] and a['y']!=b['y']):continue
                        pa,pb=pixels[i%len(pixels)],pixels[j%len(pixels)];samples=range(3,38);dark=0
                        for t in samples:
                            f=t/40;x=round(pa[0]*(1-f)+pb[0]*f);y=round(pa[1]*(1-f)+pb[1]*f)
                            dark+=any(max(im.getpixel((x+dx,y+dy)))<90 for dx in [-1,0,1] for dy in [-1,0,1])
                        if dark/len(samples)>.8:plan_edges.add(tuple(sorted([xyz(a),xyz(b)])))
        z0=min(n['z'] for n in nodes);levels=sorted({n['z'] for n in nodes});columns=bool(re.search(r'柱|column',part));base_lines={(n['x'],n['y']) for n in nodes if n['z']==z0}
        for axis,keys in [('x','yz'),('y','xz'),('z','xy')]:
            lines=defaultdict(list)
            for n in nodes:lines[tuple(n[k] for k in keys)].append(n)
            for line in lines.values():
                line=sorted(line,key=lambda n:n[axis])
                for a,b in zip(line,line[1:]):
                    if axis=='z':
                        if not columns or (a['x'],a['y']) not in base_lines:continue
                        kind='column'
                    else:
                        if columns and a['z']==z0:continue
                        if axis=='y' and not re.search(r'空间|three dimensions|X and Y|X、Y',part):continue
                        kind='beam'
                    if kind=='beam' and a['z'] in plan_levels and tuple(sorted([xyz(a),xyz(b)])) not in plan_edges:continue
                    elements.append({'type':kind,'points':[a,b]})
    assert nodes and elements,('Public graph not parsed',case['id'],role)
    return {'nodes':nodes,'elements':elements,'text':text,'role':role,'supportXs':sorted(support_xs) if pngs else [],'gridAxes':{k:sorted(v) for k,v in grid_axes.items()} if pngs else {}}

def address(e):return tuple(sorted(xyz(n) for n in e['points']))
def select(graph,text):
    ns=graph['nodes'];edges=graph['elements'];levels=sorted({n['z'] for n in ns});base=[n for n in ns if n['z']==levels[0]];xs=sorted({n['x'] for n in base});ys=sorted({n['y'] for n in base})
    kind='column' if re.search(r'column|柱',text,re.I) and not re.search(r'梁|beam',text,re.I) else 'beam'
    available=[e for e in edges if e['type']==kind];selected=available[:]
    explicit=[]
    # Literal member addresses (coordinates, not source numbering).
    for lev,x,y in re.findall(r'Level (\d+) column at gridlines (\d+)/([A-Z])',text):
        explicit += [e for e in available if max(n['z'] for n in e['points'])==levels[int(lev)] and all(n['x']==xs[int(x)-1] and n['y']==ys[ord(y)-65] for n in e['points'])]
    for lev,y,a,b in re.findall(r'Level (\d+) beam(?: on gridline ([A-Z]),)? between gridlines (\d+)[–~](\d+)',text):
        explicit += [e for e in available if all(n['z']==levels[int(lev)] and xs[int(a)-1]<=n['x']<=xs[int(b)-1] and (not y or n['y']==ys[ord(y)-65]) for n in e['points'])]
    for lev,y,a,b in re.findall(r'(\d+) 层(?: ([A-Z]) 轴)? (\d+)[~–](\d+) 轴之间(?:的)?梁',text):
        explicit += [e for e in available if all(n['z']==levels[int(lev)] and xs[int(a)-1]<=n['x']<=xs[int(b)-1] and (not y or n['y']==ys[ord(y)-65]) for n in e['points'])]
    for lev,x,y in re.findall(r'(\d+) 层 (\d+)/([A-Z]) 轴柱',text):
        explicit += [e for e in available if max(n['z'] for n in e['points'])==levels[int(lev)] and all(n['x']==xs[int(x)-1] and n['y']==ys[ord(y)-65] for n in e['points'])]
    floorall=re.findall(r'(?:all (?:beams|columns) at Level |(\d+) 层全部(?:梁|柱))',text)
    levelnums=[int(x) for x in re.findall(r'all (?:beams|columns) at Level (\d+)',text)]+[int(x) for x in floorall if x]
    directionlevels=re.findall(r'Level (\d+) X-direction beams',text)
    if directionlevels:levelnums += list(map(int,directionlevels))
    if levelnums:
        selected=[e for e in available if max(n['z'] for n in e['points']) in [levels[l] for l in levelnums]]
        if directionlevels:selected=[e for e in selected if e['points'][0]['y']==e['points'][1]['y']]
        if 'excluding' not in text and not re.search(r'除.*外',text):selected+=explicit
    elif explicit and 'excluding' not in text and not re.search(r'除.*外',text):selected=explicit
    if 'excluding' in text or re.search(r'除.*外',text):selected=[e for e in selected if address(e) not in {address(v) for v in explicit}]
    if re.search(r'edge columns|边柱（不含角柱）',text):selected=[e for e in available if sum([e['points'][0]['x'] in [xs[0],xs[-1]],e['points'][0]['y'] in [ys[0],ys[-1]]])==1]
    elif re.search(r'corner columns|^角柱采用',text):selected=[e for e in available if all(n['x'] in [xs[0],xs[-1]] and n['y'] in [ys[0],ys[-1]] for n in e['points'])]
    elif re.search(r'interior columns|^中柱采用',text):selected=[e for e in available if all(n['x'] not in [xs[0],xs[-1]] and n['y'] not in [ys[0],ys[-1]] for n in e['points'])]
    if re.search(r'all beams excluding.*beam segment between midspan',text):
        beam=sorted(available,key=lambda e:min(n['x'] for n in e['points']));selected=[e for i,e in enumerate(beam) if i not in [1,len(beam)-1]]
    if re.search(r'all beam members with upper ends',text):
        excluded=set(re.findall(r'\b[xcy]\d+-\d+-\d+\b',text));selected=[e for e in available if e.get('id') not in excluded]
    bounds={}
    for axis,a,b in re.findall(r'([XYZ]) = ('+NUM+r')(?:[~–]('+NUM+r'))? m',text):bounds[axis.lower()]=(float(a),float(b or a))
    for axis,(lo,hi) in bounds.items():
        if axis=='z' and re.search(r'upper ends|上端 Z',text):selected=[e for e in selected if lo-1e-8<=max(n[axis] for n in e['points'])<=hi+1e-8]
        else:selected=[e for e in selected if all(lo-1e-8<=n[axis]<=hi+1e-8 for n in e['points'])]
    if re.search(r'外侧 X 向梁|outer X-direction beams',text):selected = explicit + [e for e in available if e['points'][0]['y']==e['points'][1]['y'] and e['points'][0]['y'] in [ys[0],ys[-1]]]
    return sorted({address(e) for e in selected})

def parse(case,edition,optical):
    folder=Path(edition)/case['turns'][0]['public'];text=(folder/'engineering-brief.md').read_text();project='### 主体' in text or '### Primary structure' in text;role='primary' if project else 'structure';records=[];graph=None
    for turn in case['turns']:
        for p in sorted((Path(edition)/turn['public']).glob('*.md')):
            if p.name=='tool-contract.md':continue
            current_case='D'
            for raw in re.split(r'\n\n|。|(?<=\.) (?=[A-Z])',p.read_text()):
                match=re.search(r'工况 ([A-Za-z0-9_-]+) 为|Load case ([A-Za-z0-9_-]+) is',raw)
                if match:current_case=next(v for v in match.groups() if v)
                if not re.search(TRIGGER,raw,re.I):continue
                if re.search(r'设一根|Provide one truss|Members connecting levels|Delete the following|^The Level|global point loads|集中荷载|删除构件|记为 M',raw.strip()):continue
                if graph is None:graph=public_graph(case,edition,optical,role)
                if re.search(r'所有底层节点|At all base nodes',raw,re.I):
                    z0=min(n['z'] for n in graph['nodes']);targets=sorted({xyz(n) for n in graph['nodes'] if n['z']==z0});mask=[True]*6
                    if re.search(r'铰支|pinned',raw,re.I):mask=[True,True,True,True,False,True]
                    restraints=re.search(r'(?:restrain|约束) (.*?)(?:[;；（，]|\(|$)',raw,re.I)
                    if restraints:mask=[d in re.findall(r'\b(?:u[xyz]|r[xyz])\b',restraints[1]) for d in ['ux','uy','uz','rx','ry','rz']]
                    records.append({'turnId':turn['id'],'path':str(p.relative_to(edition)),'text':raw.strip(),'kind':'base-supports','targets':targets,'restraints':mask});continue
                for sentence in (re.split(r'；|;|(?<=\.) (?=Apply )',raw) if len(re.findall(r'w[xyz] = ',raw))>1 else [raw]):
                    if not re.search(r'梁|柱|beam|column',sentence,re.I):continue
                    targets=select(graph,sentence);assert targets,('Empty public target set',case['id'],sentence)
                    action='rotation' if re.search(r'转 90|Rotate',sentence) else 'load' if re.search(r'w[xyz] = ',sentence) else 'section' if re.search(r'section|截面',sentence,re.I) else None
                    assert action,('Unknown explicit selection action',case['id'],sentence)
                    row={'turnId':turn['id'],'path':str(p.relative_to(edition)),'text':sentence.strip(),'kind':action,'targets':targets,'loadCase':current_case}
                    if action=='load':row['components']={k:float(v) for k,v in re.findall(r'(w[xyz]) = ('+NUM+r') kN/m',sentence)}
                    if action=='section':
                        material=re.search(r'material (\S+) and|材料 ([^、， ]+)',sentence);row['material']=next(v for v in material.groups() if v) if material else None
                        match=re.search(r'section ("[^"]+"|[A-Za-z0-9_-]+) to|截面[“ ]([^”\s，。]+)',sentence);assert match,('Missing public section name',sentence);row['section']=next(v for v in match.groups() if v).strip('"')

                    if action=='section':
                        for paragraph in text.split('\n\n'):
                            if row['section'] not in paragraph:continue
                            dims=re.search(r'('+NUM+r') × ('+NUM+r') mm',paragraph)
                            if not dims:continue
                            factor=re.search(r'(?:moments.*?multiplied by|惯性矩.*?(?:乘以|值的)) ('+NUM+r')',paragraph)
                            row['sectionDimensionsMM']=list(map(float,dims.groups()));row['inertiaFactor']=float(factor[1]) if factor else 1.;break
                    records.append(row)
    return {'caseId':case['id'],'role':role,'records':records}
