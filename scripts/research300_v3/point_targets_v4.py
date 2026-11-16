"""Coordinate predicates in public point-load/support and brace instructions.

No reference, authoring helper, compiler or source-number mapping is read.
"""
from pathlib import Path
import re
from .public_selection_v4 import NUM,xyz,spans,cum
from .explicit_targets_v4 import public_graph

def choose(graph,text):
    ns=graph['nodes'];zs=sorted({n['z'] for n in ns});base=[n for n in ns if n['z']==zs[0]];xs=sorted({n['x'] for n in base});ys=sorted({n['y'] for n in base});out=[]
    xs=graph.get('gridAxes',{}).get('x') or xs;ys=graph.get('gridAxes',{}).get('y') or ys
    for lev,x,y in re.findall(r'(\d+) 层 (\d+)(?:/([A-Z]))? 轴(?:节点|交点)',text):out += [n for n in ns if n['z']==zs[int(lev)] and n['x']==xs[int(x)-1] and (not y or n['y']==ys[ord(y)-65])]
    for x,y,lev in re.findall(r'(?:node on gridline|intersection of gridlines) (\d+)(?:/([A-Z]))? at Level (\d+)',text):out += [n for n in ns if n['z']==zs[int(lev)] and n['x']==xs[int(x)-1] and (not y or n['y']==ys[ord(y)-65])]
    for x,y in re.findall(r'柱底 (\d+)(?:/([A-Z]))? 轴(?:节点|交点)',text):out += [n for n in ns if n['z']==zs[0] and n['x']==xs[int(x)-1] and (not y or n['y']==ys[ord(y)-65])]
    for x,y in re.findall(r'base intersection of gridlines (\d+)/([A-Z])',text):out += [n for n in base if n['x']==xs[int(x)-1] and n['y']==ys[ord(y)-65]]
    for distance in re.findall(r'距左端 ('+NUM+r') m 的梁上分点',text):out += [n for n in ns if abs(n['x']-min(v['x'] for v in ns)-float(distance))<1e-8]
    for x in re.findall(r'base node on gridline (\d+)',text):out += [n for n in base if n['x']==xs[int(x)-1]]
    mids=[(int(lev),int(a),int(b)) for lev,a,b in re.findall(r'(\d+) 层 (\d+)[~–](\d+) 轴之间的梁中点',text)]
    mids += [(int(lev),int(a),int(b)) for lev,a,b in re.findall(r'midspan of the Level (\d+) beam between gridlines (\d+)[~–](\d+)',text)]
    for lev,a,b in mids:out += [n for n in ns if n['z']==zs[lev] and abs(n['x']-(xs[a-1]+xs[b-1])/2)<1e-8]
    for m in re.finditer(r'标高 ('+NUM+r') m、X = ('+NUM+r') m|point at elevation ('+NUM+r') m, X = ('+NUM+r') m',text):
        z,x=map(float,[v for v in m.groups() if v is not None]);out += [n for n in ns if abs(n['x']-x)<1e-8 and abs(n['z']-z)<1e-8]
    # A span is bounded by the publicly shown supports; use printed spans
    # where prose is present and the independently read support markers otherwise.
    if re.search(r'midspan|跨中',text) and not re.search(r'Level|层',text):
        try:ends=cum(min(n['x'] for n in ns),spans(graph['text'],'X'))
        except (ValueError,AssertionError):ends=graph.get('supportXs',[]) or ([min(n['x'] for n in ns)] if re.search(r'cantilever along X|悬臂梁',graph['text']) else [])
        assert len(ends)>=2,('Missing public span support markers',text)
        indices=[]
        if re.search(r'midspan of (?:the )?left span',text):indices.append(1)
        if re.search(r'midspan of (?:the )?right span',text):indices.append(len(ends)-1)
        indices += [int(v) for v in re.findall(r'midspan of span (\d+)',text)]
        plural=re.search(r'midspans of spans ([^:]+)',text)
        if plural:indices += [int(v) for v in re.findall(r'\d+',plural[1])]
        for i in indices:out += [n for n in ns if abs(n['x']-(ends[i-1]+ends[i])/2)<1e-8]
    for z,corner in re.findall(r'标高 ('+NUM+r') m 的 ([ABC]) 角点',text):
        plane=[n for n in ns if abs(n['z']-float(z))<1e-8];cornernodes=sorted(plane,key=lambda n:(n['y'],n['x']));out.append(cornernodes[ord(corner)-65])
    if re.search(r'支座|support',text) and not re.search(r'except|除',text):
        try:ends=cum(min(n['x'] for n in ns),spans(graph['text'],'X'))
        except (ValueError,AssertionError):ends=graph.get('supportXs',[]) or ([min(n['x'] for n in ns)] if re.search(r'cantilever along X|悬臂梁',graph['text']) else [])
        indices=[]
        if re.search(r'左端支座|(?:the )?left support',text):indices.append(0)
        if re.search(r'右端支座|(?:the )?right support',text):indices.append(len(ends)-1)
        if re.search(r'中间支座|intermediate support',text):indices.append(1)
        indices += [int(v)-1 for v in re.findall(r'从左起第 (\d+) 个支座',text)]
        if 'second support from the left' in text:indices.append(1)
        if 'third support from the left' in text:indices.append(2)
        assert ends or not indices,('Missing public support coordinates',text)
        for i in indices:out += [n for n in ns if abs(n['x']-ends[i])<1e-8]
    dist=re.search(r'beam node ('+NUM+r') m from the left end',text)
    if dist:out += [n for n in ns if abs(n['x']-min(v['x'] for v in ns)-float(dist[1]))<1e-8]
    # Chord addresses use geometric left/right and panel positions.
    for chord,side in re.findall(r'(上弦|下弦)(左端|右端)节点',text):
        zz=max(zs) if chord=='上弦' else min(zs);xx=min(n['x'] for n in ns) if side=='左端' else max(n['x'] for n in ns);out += [n for n in ns if n['x']==xx and n['z']==zz]
    for side,chord in re.findall(r'(left|right) (upper|lower)-chord node',text):
        zz=max(zs) if chord=='upper' else min(zs);xx=min(n['x'] for n in ns) if side=='left' else max(n['x'] for n in ns);out += [n for n in ns if n['x']==xx and n['z']==zz]
    allxs=sorted({n['x'] for n in ns})
    for chord,panel in re.findall(r'(上弦|下弦)第 (\d+) 节间右端节点',text):out += [n for n in ns if n['x']==allxs[int(panel)] and n['z']==(max(zs) if chord=='上弦' else min(zs))]
    for chord,panel in re.findall(r'(upper|lower)-chord node at the right end of panel (\d+)',text):out += [n for n in ns if n['x']==allxs[int(panel)] and n['z']==(max(zs) if chord=='upper' else min(zs))]
    for corner,z in re.findall(r'corner ([ABC]) at elevation ('+NUM+r') m',text):
        plane=[n for n in ns if abs(n['z']-float(z))<1e-8];out.append(sorted(plane,key=lambda n:(n['y'],n['x']))[ord(corner)-65])
    if re.search(r'在中点作用|at (?:the )?midpoint',text):out += [n for n in ns if abs(n['x']-(min(v['x'] for v in ns)+max(v['x'] for v in ns))/2)<1e-8]
    return sorted({xyz(n) for n in out})

def parse(case,edition,optical):
    records=[];graph=None;folder=Path(edition)/case['turns'][0]['public'];text=(folder/'engineering-brief.md').read_text();project='### 主体' in text or '### Primary structure' in text;role='primary' if project else 'structure'
    for turn in case['turns']:
        for p in sorted((Path(edition)/turn['public']).glob('*.md')):
            if p.name=='tool-contract.md':continue
            loadcase='D'
            for raw in re.split(r'\n\n|。|(?<=\.) (?=[A-Z])',p.read_text()):
                m=re.search(r'工况 ([A-Za-z0-9_-]+) 为|Load case ([A-Za-z0-9_-]+) is',raw)
                if m:loadcase=next(v for v in m.groups() if v)
                brace=bool(re.search(r'之间设一根桁架杆|Provide one truss member between',raw))
                point=bool(re.search(r'集中荷载|concentrated load|global point loads',raw))
                support=bool(re.search(r'采用.*(?:支座|约束)|restrain',raw,re.I)) and bool(re.search(r'层.*轴(?:节点|交点)|node on gridline|柱底.*轴交点|base intersection|lower-chord node|下弦.*端节点|left support|right support|intermediate support|support from the left|左端支座|右端支座|中间支座|从左起第.*支座',raw))
                if not(brace or point or support):continue
                if support and re.search(r'除.*外|except',raw):continue
                # Explicit public IDs alone have no conditional predicate here.
                if not re.search(r'轴|gridline|chord|弦|midspan|from the left end|标高|elevation|分点|支座|support|中点|midpoint',raw):continue
                if graph is None:graph=public_graph(case,edition,optical,role)
                targets=choose(graph,raw);assert targets,('Unparsed public coordinate predicate',case['id'],raw)
                row={'turnId':turn['id'],'path':str(p.relative_to(edition)),'text':raw.strip(),'targets':targets,'kind':'brace' if brace else 'point-load' if point else 'point-support','loadCase':loadcase}
                if brace:assert len(targets)==2,('Brace needs two public endpoints',row)
                if point:row['components']={k.lower():float(v) for k,v in re.findall(r'([FM][xyz]) = ('+NUM+r') kN',raw)};assert row['components'],row
                if support:
                    m=re.search(r'(?:restrain|约束) (.*?)(?:[;；（，]|\(|$)',raw,re.I);assert m,row;row['restraints']=[d in re.findall(r'\b(?:u[xyz]|r[xyz])\b',m[1]) for d in ['ux','uy','uz','rx','ry','rz']]
                records.append(row)
    return {'caseId':case['id'],'role':role,'records':records}
