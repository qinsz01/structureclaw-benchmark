"""Literal object predicates over public prose/CSV; no reference-model input.

This module deliberately imports no authoring, numbering, load-conversion or
roundtrip modules. Public names are retained only when actually printed.
"""
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

NUM=r'[+\-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+\-]?\d+)?'
def values(text):return [float(x) for x in re.findall(NUM,text)]
def cum(start,gaps):
    result=[Decimal(str(start))]
    for gap in gaps:result.append(result[-1]+Decimal(str(gap)))
    return [float(x) for x in result]
def xyz(node):return tuple(round(node[k],8) for k in 'xyz')
def scoped(text,role):
    label={'upper':r'(?:上部梁|Upper beam)','primary':r'(?:主体|Primary structure)'}[role]
    return '\n\n'.join(re.findall(r'^### '+label+r'\n(.*?)(?=^##|\Z)',text,re.M|re.S))
def spans(text,axis):
    zh=re.search(axis+r' 向 ?([^。；\n]+)',text)
    en=re.search(r'Provide ((?:(?!\bProvide\b).)*?) along '+axis+r'\b',text,re.S)
    s=zh[1] if zh else en[1] if en else text
    match=re.search(r'(\d+) 跨，每跨 ('+NUM+r') m|(\d+) spans of ('+NUM+r') m(?: each)?',s)
    if match:
        a,b,c,d=match.groups();return [float(b or d)]*int(a or c)
    match=re.search(r'单跨，跨长 ('+NUM+r') m|a single ('+NUM+r') m span',s)
    if match:return [float(next(x for x in match.groups() if x))]
    match=re.search(r'跨长依次为 ([^m]+) m|span lengths of ([^m]+) m|spans of ([^m]+) m, from left',s)
    if match:return values(next(x for x in match.groups() if x))
    raise ValueError('Unparsed public span lengths: '+s[:160])
def prose_nodes(text):
    nodes=[]
    frame=re.search(r'(\d+) 层(?:平面|空间)框架|a (\d+)-story (?:plane|space) frame',text)
    if frame:
        count=int(next(x for x in frame.groups() if x));heights=re.search(r'层高(?:均)?为 ('+NUM+r') m|(?:uniform )?story height ('+NUM+r') m',text)
        if heights:hs=[float(next(x for x in heights.groups() if x))]*count
        else:
            heights=re.search(r'层高(?:自下而上|依次)为 ([^m]+) m|story heights ([^m]+) m',text);assert heights,'Missing public story heights';hs=values(next(x for x in heights.groups() if x));assert len(hs)==count
        origin=re.search(r'起始轴线 X = ('+NUM+r') m、Y = ('+NUM+r') m，柱底标高 ('+NUM+r') m|first gridlines are at X = ('+NUM+r') m and Y = ('+NUM+r') m; column bases are at elevation ('+NUM+r') m',text)
        assert origin,'Missing public frame origin';x0,y0,z0=map(float,[x for x in origin.groups() if x is not None])
        xs=cum(x0,spans(text,'X'));ys=cum(y0,spans(text,'Y')) if re.search(r'空间框架|space frame',text) else [y0];zs=cum(z0,hs)
        nodes=[dict(x=x,y=y,z=z) for z in zs for x in xs for y in ys]
        for level,bay in re.findall(r'第 (\d+) 层左起第 (\d+) 跨梁在跨中保留节点',text):nodes.append(dict(x=(xs[int(bay)-1]+xs[int(bay)])/2,y=y0,z=zs[int(level)]))
        for bay,level in re.findall(r'Retain a node at midspan of span (\d+) from the left at Level (\d+)',text):nodes.append(dict(x=(xs[int(bay)-1]+xs[int(bay)])/2,y=y0,z=zs[int(level)]))
        for level,bay,ratio in re.findall(r'第 (\d+) 层左起第 (\d+) 跨梁在距左柱 ('+NUM+r') 倍跨长处',text):nodes.append(dict(x=xs[int(bay)-1]+float(ratio)*(xs[int(bay)]-xs[int(bay)-1]),y=y0,z=zs[int(level)]))
        for ratio,bay,level in re.findall(r'Retain a node at ('+NUM+r') times the span from the left column in span (\d+) at Level (\d+)',text):nodes.append(dict(x=xs[int(bay)-1]+float(ratio)*(xs[int(bay)]-xs[int(bay)-1]),y=y0,z=zs[int(level)]))
        tip=re.search(r'屋面最右端梁向右悬挑 ('+NUM+r') m|Extend the rightmost roof beam ('+NUM+r') m',text)
        if tip:nodes.append(dict(x=xs[-1]+float(next(x for x in tip.groups() if x)),y=y0,z=zs[-1]))
        return nodes
    truss=re.search(r'平面平行弦桁架，Y = ('+NUM+r') m，下弦标高 ('+NUM+r') m，桁高 ('+NUM+r') m；从 X = ('+NUM+r') m 起，共 (\d+) 个节间，每节间长 ('+NUM+r') m',text)
    if truss:y,z,h,x,count,gap=map(float,truss.groups())
    else:
        truss=re.search(r'A planar parallel-chord truss lies in Y = ('+NUM+r') m, with its lower chord at elevation ('+NUM+r') m and a depth of ('+NUM+r') m; it has (\d+) panels of ('+NUM+r') m, starting at X = ('+NUM+r') m',text)
        if truss:y,z,h,count,gap,x=map(float,truss.groups())
    if truss:return [dict(x=xx,y=y,z=zz) for xx in cum(x,[gap]*int(count)) for zz in [z,z+h]]
    variable=re.search(r'平面平行弦桁架，Y = ('+NUM+r') m，下弦标高 ('+NUM+r') m，桁高 ('+NUM+r') m；从 X = ('+NUM+r') m 起，各节间依次为 ([^m]+) m',text)
    if variable:
        y,z,h,x=map(float,variable.groups()[:4]);return [dict(x=xx,y=y,z=zz) for xx in cum(x,values(variable[5])) for zz in [z,z+h]]
    variable=re.search(r'A plane parallel-chord truss at Y = ('+NUM+r') m, with lower-chord elevation ('+NUM+r') m and depth ('+NUM+r') m; starting at X = ('+NUM+r') m, panel lengths are ([^m]+) m',text)
    if variable:
        y,z,h,x=map(float,variable.groups()[:4]);return [dict(x=xx,y=y,z=zz) for xx in cum(x,values(variable[5])) for zz in [z,z+h]]
    beam=re.search(r'沿 X 方向的连续梁|A continuous beam along X',text)
    if beam:
        part=text[beam.start():];gaps=spans(part,'X')
        origin=re.search(r'左端 X = ('+NUM+r') m，Y = ('+NUM+r') m，标高 ('+NUM+r') m|left end is at X = ('+NUM+r') m, Y = ('+NUM+r') m, elevation ('+NUM+r') m',part)
        assert origin,'Missing public beam origin';x,y,z=map(float,[v for v in origin.groups() if v is not None]);div=re.search(r'每跨 (\d+) 等分|each (?:divided into|span into) (\d+) equal segments|Divide each span into (\d+) equal segments|span divided into (\d+) equal segments',part);n=int(next(v for v in div.groups() if v)) if div else 1;ends=cum(x,gaps)
        over=re.search(r'beam cantilevers ('+NUM+r') m to the right|最右侧支座外向右悬挑 ('+NUM+r') m',part)
        if over:ends.append(ends[-1]+float(next(v for v in over.groups() if v)))
        return [dict(x=a+(b-a)*i/n,y=y,z=z) for a,b in zip(ends,ends[1:]) for i in range(n)]+[dict(x=ends[-1],y=y,z=z)]
    zh_cantilever=re.search(r'沿 X 方向、长 ('+NUM+r') m 的悬臂梁，全梁 (\d+) 等分；左端 X = ('+NUM+r') m，Y = ('+NUM+r') m，标高 ('+NUM+r') m',text)
    if zh_cantilever:
        length,n,x,y,z=map(float,zh_cantilever.groups());return [dict(x=x+length*i/int(n),y=y,z=z) for i in range(int(n)+1)]
    cantilever=re.search(r'A ('+NUM+r') m cantilever along X, divided into (\d+) equal segments; the left end is at X = ('+NUM+r') m, Y = ('+NUM+r') m, elevation ('+NUM+r') m',text)
    if cantilever:
        length,n,x,y,z=map(float,cantilever.groups());return [dict(x=x+length*i/int(n),y=y,z=z) for i in range(int(n)+1)]
    raise ValueError('No independently parsed public geometry')
def public_nodes(folder,text,role='structure'):
    folder=Path(folder);table=folder/'nodes.csv'
    if table.exists():
        result=[]
        for r in csv.DictReader(table.read_text().splitlines()):
            group=r.get('所属',r.get('Substructure',r.get('Structure')))
            if role!='structure' and group is None and 'nodes.csv' not in scoped(text,role):continue
            if group and group not in ({'upper':['上部','Upper','Upper beam','Upper structure'],'primary':['主体','Primary','Primary structure'],'structure':['主体','Primary','Primary structure']}[role]):continue
            result.append({'id':r.get('编号',r.get('ID')),**{k:float(r[k.upper()+' (m)']) for k in 'xyz'}})
        if result:return result
    return prose_nodes(scoped(text,role) if role!='structure' else text)
def roof_sets(nodes):
    # Literal: highest at each X/Y, then adjacent pairs along each constant-Y line.
    roof={}
    for n in nodes:
        key=(n['x'],n['y'])
        if key not in roof or n['z']>roof[key]['z']:roof[key]=n
    lines={}
    for n in roof.values():lines.setdefault(n['y'],[]).append(n)
    pairs=[(a,b) for line in lines.values() for a,b in zip(sorted(line,key=lambda n:n['x']),sorted(line,key=lambda n:n['x'])[1:])]
    endpoints={xyz(n):n for pair in pairs for n in pair}
    return list(roof.values()),list(endpoints.values()),pairs
def nearest(nodes,x,text):
    best=min(abs(n['x']-x) for n in nodes);tied=[n for n in nodes if abs(abs(n['x']-x)-best)<1e-10]
    if re.search(r'Z 最高|greatest Z',text):tied=[n for n in tied if n['z']==max(v['z'] for v in tied)]
    if re.search(r'\|Y\| 最小|smallest \|Y\|',text):tied=[n for n in tied if abs(n['y'])==min(abs(v['y']) for v in tied)]
    assert len(tied)==1,('Ambiguous public nearest node',tied);return tied


def parse_case(case,edition,optical):
    """Return public object sets. Private files/values are not an argument."""
    edition,optical=Path(edition),Path(optical);first=edition/case['turns'][0]['public'];text=(first/'engineering-brief.md').read_text();inputs=[]
    for turn in case['turns']:
        for p in sorted((edition/turn['public']).rglob('*')):
            if p.is_file():inputs.append({'path':p.relative_to(edition).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    def geometry(role,horizontal_only=False):
        folder=first if role=='structure' and case['level'] in ['L1','L2'] else first/role
        pngs=sorted(folder.glob('drawing-*.png'))
        if not pngs:return public_nodes(first,text,role)
        from .raster_selection_v4 import decode
        out=[]
        for p in pngs:
            name='--'.join(p.relative_to(edition).parts)+'.json';facts=json.loads((optical/name).read_bytes())
            out+=decode(facts,p,horizontal_only=horizontal_only)['nodes']
        assert out,'No public raster geometry';return out
    all_text=[]
    trigger=r'最近|最高|屋面|端点|两侧|nearest|highest|greatest Z|roof.node|roof-strip.endpoints|outer.spans|rightmost.roof|middle.span|中跨梁|增加设备恒载|Add an equipment dead load'
    for turn in case['turns']:
        for p in sorted((edition/turn['public']).glob('*')):
            if p.name=='tool-contract.md' or p.suffix not in ['.md','.json']:continue
            value=json.loads(p.read_bytes())['instruction'] if p.name=='task.json' else p.read_text()
            for clause in re.split(r'\n\n|。|(?<=\.)\s+(?=[A-Z])',value):
                if re.search(trigger,clause,re.I):all_text.append((turn['id'],p.relative_to(edition).as_posix(),clause.strip()))
    if not all_text:return {'caseId':case['id'],'inputs':inputs,'clauses':[],'sets':{}}
    sets={};project=bool(re.search(r'### (?:上部梁|Upper beam)',text))
    if project:
        upper=sorted(geometry('upper',horizontal_only=True),key=lambda n:n['x']);dedup={n['x']:n for n in upper};upper=sorted(dedup.values(),key=lambda n:n['x']);assert len(upper)==13,'Public upper beam must have three quartered spans'
        # X is a unique public address within this beam; no hidden node name
        # or uncertain near-horizontal elevation is needed for object identity.
        supports=[]
        if all(n.get('id') for n in upper):supports=[i for i,n in enumerate(upper) if re.fullmatch(r'S[0-3]',n['id'])]
        if not supports and re.search(r'U.*(?:跨号|span)',text):supports=[0,4,8,12]
        if not supports:
            from PIL import Image
            png=next((first/'upper').glob('drawing-*.png'));im=Image.open(png).convert('RGB')
            for i,n in enumerate(upper):
                px,py=map(round,n['pixel'])
                if any(im.getpixel((px+dx,py+6+dy))==(0,0,0) for dx in [-1,0,1] for dy in [-1,0,1]):supports.append(i)
        assert len(supports)==4,('Missing four publicly identified beam supports',supports)
        sets['publicSupportIndices']=supports
        spans_ends=[upper[i] for i in supports]
        segments=[(round(a['x'],8),round(b['x'],8)) for a,b in zip(upper,upper[1:])]
        group=re.search(r'两侧跨截面[^。]*?为 (G\d+) 组|Design group (G\d+) comprises[^.]*?outer spans',text);assert group,'Missing public outer design group'
        sets['outerGroup']=next(v for v in group.groups() if v)
        group=re.search(r'中跨截面[^。]*?为 (G\d+) 组|(G\d+) its middle span',text);assert group,'Missing public middle design group'
        sets['middleGroup']=next(v for v in group.groups() if v)
        sets.update(outerSegments=segments[:supports[1]]+segments[supports[2]:],middleSegments=segments[supports[1]:supports[2]],upperNodes=[{'x':n['x']} for n in upper])
        mapping=dict(re.findall(r'(S[0-3]) (?:对应|corresponds to) ([A-Za-z0-9_-]+)',text))
        if not mapping:
            mapping=dict(re.findall(r'(S[0-3]) (?:→|->) ([A-Za-z0-9_-]+)',text))
        assert len(mapping)==4,('Missing public interface names',mapping)
        sets['interface']=mapping
        match=re.search(r'设备力，位置 X = ('+NUM+r') m|equipment force(?: in case [A-Za-z0-9_-]+)?(?: Fx = '+NUM+r' kN(?: and Fy = '+NUM+r' kN)? to the primary structure)? at X = ('+NUM+r') m',text)
        assert match,'Missing public equipment-force coordinate';x=float(next(v for v in match.groups() if v is not None))
        left=max((i for i,n in enumerate(spans_ends) if n['x']<=x),key=lambda i:spans_ends[i]['x']);right=min((i for i,n in enumerate(spans_ends) if n['x']>=x),key=lambda i:spans_ends[i]['x']);assert left!=right,'Equipment lies exactly on a support'
        sets['transferNodes']=[mapping['S'+str(i)] for i in [left,right]]
        mid=(spans_ends[1]['x']+spans_ends[2]['x'])/2
        equipment=min(upper,key=lambda n:abs(n['x']-mid));sets['equipmentNode']=[(round(equipment['x'],8),)]
        if re.search(r'屋面最右端|rightmost roof|悬挑端点|cantilever tips',text):
            primary=geometry('primary');rr=roof_sets(primary)[0];sets['rightmostRoofNodes']=[xyz(n) for n in rr if n['x']==max(v['x'] for v in rr)]
    else:
        nodes=geometry('structure');roofs,endpoints,pairs=roof_sets(nodes)
        sets.update(roofNodes=[xyz(n) for n in roofs],stripEndpoints=[xyz(n) for n in endpoints])
        if endpoints:sets['windNodes']=[xyz(n) for n in endpoints if n['z']==max(v['z'] for v in endpoints)]
        sets['rightmostRoofNodes']=[xyz(n) for n in roofs if n['x']==max(v['x'] for v in roofs)]
        for turn,path,clause in all_text:
            if re.search(r'增加设备恒载|Add an equipment dead load',clause):
                match=re.search(r'距 X = ('+NUM+r') m 最近|nearest X = ('+NUM+r') m',clause);assert match,'Missing equipment predicate'
                x=float(next(v for v in match.groups() if v is not None));narrow=bool(re.search(r'屋面条带端点|among the roof-strip endpoints',clause))
                sets['equipmentNode']=[xyz(n) for n in nearest(endpoints if narrow else roofs,x,clause)]
    clauses=[]
    for turn,path,clause in all_text:
        if re.search(r'增加设备恒载|Add an equipment dead load',clause):kind='equipmentNode'
        elif re.search(r'最近|nearest',clause):kind='transferNodes' if re.search(r'传力节点|transfer node',clause) else 'equipmentNode'
        elif re.search(r'W.*水平力|W horizontal force',clause):kind='windNodes'
        elif re.search(r'屋面节点|roof node',clause):kind='roofNodes'
        elif re.search(r'两侧跨|outer.spans',clause,re.I):kind='outerSegments'
        elif re.search(r'中跨|middle.span|中跨梁|增加设备恒载|Add an equipment dead load',clause,re.I):kind='middleSegments'
        elif re.search(r'悬挑|cantilever|rightmost roof',clause):kind='rightmostRoofNodes'
        else:raise ValueError('Unparsed public selection clause: '+clause)
        assert kind in sets,('Selection set was not parsed',kind,clause)
        clauses.append({'turnId':turn,'path':path,'text':clause,'set':kind,'objects':sets[kind]})
    return {'caseId':case['id'],'inputs':inputs,'clauses':clauses,'sets':sets}
