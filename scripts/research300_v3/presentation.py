"""Choose prose for regular structures and short schedules for irregular ones."""
from collections import defaultdict
from copy import deepcopy
import itertools
import re

from .wording import number,marks,KINDS
from .drawings import forward,DOFS,support_kind


def location(n):return '（'+ '，'.join(k.upper()+' = '+number(n[k])+' m' for k in 'xyz')+'）'
def member_location(e,ns):return '从'+location(ns[e['nodes'][0]])+'到'+location(ns[e['nodes'][1]])+'的'+KINDS[e['type']]
def sequence(ids):
    parts=[re.fullmatch(r'([^0-9]*)([0-9]+)',s) for s in ids]
    if not parts or not all(parts):return None
    prefix=parts[0][1];start=int(parts[0][2]);width=len(parts[0][2])
    if any(p[1]!=prefix or len(p[2])!=width or int(p[2])!=start+i for i,p in enumerate(parts)):return None
    return [prefix,start,width]


def numbering(model):
    """A rule is accepted only if expanding its order reproduces every mark."""
    ns={n['id']:n for n in model['nodes']};result={}
    for axes,label in [('zxy','先按标高自下而上，同标高按 X、Y 从小到大'),('xzy','先按 X 从小到大，同 X 按标高自下而上、再按 Y 从小到大'),('xyz','先按 X、Y、Z 从小到大')]:
        ordered=sorted(ns,key=lambda n:tuple(ns[n][k] for k in axes));seq=sequence(ordered)
        if seq:result['nodes']={'order':axes,'sequence':seq,'text':'节点'+label+'，依次编号为 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'};break
    column_nodes={n for e in model['elements'] if e['type']=='column' for n in e['nodes']}
    if column_nodes and column_nodes!=set(ns):
        ordered=sorted(column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'))+sorted(set(ns)-column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'));seq=sequence(ordered)
        if seq:result['nodes']={'order':'columns-first','sequence':seq,'text':'先对柱线上的节点按标高、X、Y 从小到大编号，再对其余梁内分点及悬挑端点按标高、X、Y 从小到大编号；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
    def edge_key(e,order):
        a,b=[ns[n] for n in e['nodes']];lo,hi=sorted([a,b],key=lambda n:tuple(n[k] for k in 'zxy'))
        if order=='floor-bays':
            column_x=sorted({ns[n]['x'] for c in model['elements'] if c['type']=='column' for n in c['nodes']});bay=max(i for i,x in enumerate(column_x) if x<=min(a['x'],b['x']))
            return (hi['z'],0 if e['type']=='column' else 1,lo['x'] if e['type']=='column' else bay,0 if e['type']=='beam' else 1,lo['x'],hi['x'])
        if order=='floor-kind':return (hi['z'],['column','beam','truss','brace'].index(e['type']),lo['x'],lo['y'],hi['x'],hi['y'])
        if order=='floor-grid':return (hi['z'],lo['x'],lo['y'],0 if e['type']=='column' else 1 if a['y']==b['y'] else 2)
        if order=='chord-web':return (0 if a['x']==b['x'] else 1,min(a['x'],b['x']),0 if a['z']==b['z']==min(n['z'] for n in ns.values()) else 1 if a['z']==b['z'] else 2,(a['x'] if a['z']<b['z'] else b['x']) if a['z']!=b['z'] else 0)
        return tuple(lo[k] for k in order)+tuple(hi[k] for k in order)
    labels={'floor-bays':'构件逐层自下而上编号；每层先将柱从左到右编号，再按跨从左到右，每跨先将梁段从左到右编号，再将斜杆按下端 X 从小到大编号',
            'floor-kind':'构件按所在楼层自下而上；每层先柱、再梁、再桁架杆、再斜撑，同类按低端 X、Y 及高端 X、Y 从小到大（同高时以 X、Y 较小端为排序起端）',
            'floor-grid':'构件按所在楼层自下而上；每层按 X、Y 从小到大遍历轴网交点，在每处依次编入下方柱、通向 X 正向的梁、通向 Y 正向的梁',
            'chord-web':'先按 X 从小到大编入所有竖杆，再按节间从左到右，每节间依次编入下弦、上弦和斜杆（斜杆按下端 X 从小到大）',
            'xyz':'构件按较低端的 X、Y、Z 从小到大，同端时按另一端的 X、Y、Z 从小到大（同高时以 X、Y 较小端作为排序起端）',
            'zxy':'构件按较低端的 Z、X、Y 从小到大，同端时按另一端的 Z、X、Y 从小到大（同高时以 X、Y 较小端作为排序起端）'}
    for order,label in labels.items():
        if order=='floor-bays' and (not column_nodes or len({n['y'] for n in ns.values()})>1):continue
        ordered=sorted(model['elements'],key=lambda e:edge_key(e,order));seq=sequence([e['id'] for e in ordered])
        if len({edge_key(e,order) for e in ordered})!=len(ordered):continue
        if seq:result['elements']={'order':order,'sequence':seq,'text':label+'，依次编号为 '+ordered[0]['id']+' 起，数字逐次加 1，前缀和位数不变。'};break
        # The distribution beam uses conventional span and quarter-point names.
    bearings=sorted([n for n in ns.values() if re.fullmatch(r'S[0-3]',n['id'])],key=lambda n:n['x'])
    if len(bearings)==4 and [n['id'] for n in bearings]==['S0','S1','S2','S3']:
        expected={n['id'] for n in bearings}|{f'U{j}-{k}' for j in range(3) for k in range(1,4)}
        if set(ns)==expected and all(abs(ns[f'U{j}-{k}']['x']-(bearings[j]['x']+(bearings[j+1]['x']-bearings[j]['x'])*k/4))<1e-9 for j in range(3) for k in range(1,4)):
            result['nodes']={'order':'quarters','text':'四个跨端节点从左到右记为 S0、S1、S2、S3；跨号从 0 起，各跨的三个四等分点从左到右记为 U跨号-1、U跨号-2、U跨号-3。'}
        if {e['id'] for e in model['elements']}=={f'U{j}-{k}' for j in range(3) for k in range(4)}:
            result['elements']={'order':'quarters','text':'每跨的四段梁从左到右记为 U跨号-0 至 U跨号-3。'}
    return result


def expand_numbering(nodes,elements,rules):
    """Expand public ordering facts on an unnamed geometry graph."""
    model={'nodes':deepcopy(nodes),'elements':deepcopy(elements)};ns={n['id']:n for n in model['nodes']}
    for field in ['nodes','elements']:
        if field not in rules:continue
        rule=rules[field];order=rule['order']
        if order=='quarters':
            if field=='nodes':
                ordered=sorted(model[field],key=lambda n:n['x']);mapping={n['id']:('S'+str(i//4) if i%4==0 else f'U{i//4}-{i%4}') for i,n in enumerate(ordered)}
            else:
                ordered=sorted(model[field],key=lambda e:min(ns[n]['x'] for n in e['nodes']));mapping={e['id']:f'U{i//4}-{i%4}' for i,e in enumerate(ordered)}
            for row in model[field]:row['id']=mapping[row['id']]
            if field=='nodes':
                for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
                ns={n['id']:n for n in model['nodes']}
            continue
        prefix,start,width=rule['sequence']
        if field=='nodes':
            column_nodes={n for e in model['elements'] if e['type']=='column' for n in e['nodes']}
            key=(lambda n:(n['id'] not in column_nodes,n['z'],n['x'],n['y'])) if order=='columns-first' else lambda n:tuple(n[k] for k in order)
        else:
            def key(e):
                a,b=[ns[n] for n in e['nodes']];lo,hi=sorted([a,b],key=lambda n:tuple(n[k] for k in 'zxy'))
                if order=='floor-bays':
                    column_x=sorted({ns[n]['x'] for c in model['elements'] if c['type']=='column' for n in c['nodes']});bay=max(i for i,x in enumerate(column_x) if x<=min(a['x'],b['x']))
                    return (hi['z'],0 if e['type']=='column' else 1,lo['x'] if e['type']=='column' else bay,0 if e['type']=='beam' else 1,lo['x'],hi['x'])
                if order=='floor-kind':return (hi['z'],['column','beam','truss','brace'].index(e['type']),lo['x'],lo['y'],hi['x'],hi['y'])
                if order=='floor-grid':return (hi['z'],lo['x'],lo['y'],0 if e['type']=='column' else 1 if a['y']==b['y'] else 2)
                if order=='chord-web':return (0 if a['x']==b['x'] else 1,min(a['x'],b['x']),0 if a['z']==b['z']==min(n['z'] for n in ns.values()) else 1 if a['z']==b['z'] else 2,(a['x'] if a['z']<b['z'] else b['x']) if a['z']!=b['z'] else 0)
                return tuple(lo[k] for k in order)+tuple(hi[k] for k in order)
        mapping={row['id']:prefix+str(start+i).zfill(width) for i,row in enumerate(sorted(model[field],key=key))}
        for row in model[field]:row['id']=mapping[row['id']]
        if field=='nodes':
            for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
            ns={n['id']:n for n in model['nodes']}
    return model


def regular_geometry(model,extended=True):
    """Return compact geometry facts; exceptions are left to schedules/drawings."""
    if extended:
        extra=extended_frame(model)
        if extra:return extra
    ns=model['nodes'];es=model['elements'];lookup={n['id']:n for n in ns};axes={k:sorted({n[k] for n in ns}) for k in 'xyz'};xs,ys,zs=[axes[k] for k in 'xyz'];facts={'axes':axes};edges=[];kind=None;lines=[]
    def add(a,b,t):edges.append((tuple(a),tuple(b),t))
    if len(ys)==len(zs)==1 and {e['type'] for e in es}=={'beam'}:
        kind='beam';lines=[f'一根沿 X 方向的连续梁，Y = {number(ys[0])} m，Z = {number(zs[0])} m；从 X = {number(xs[0])} m 起，各相邻节点间距依次为 '+marks(number(b-a) for a,b in zip(xs,xs[1:]))+' m。每对相邻节点之间为一段梁。']
        for a,b in zip(xs,xs[1:]):add((a,ys[0],zs[0]),(b,ys[0],zs[0]),'beam')
    elif len(zs)>1 and len(ns)==len(xs)*len(ys)*len(zs) and {e['type'] for e in es}<={'beam','column','truss','brace'} and any(e['type']=='column' for e in es):
        kind='frame';lines=[f'{len(zs)-1} 层'+('平面' if len(ys)==1 else '空间')+'框架，X 向各跨依次为 '+marks(number(b-a) for a,b in zip(xs,xs[1:]))+' m，'+('Y = '+number(ys[0])+' m；' if len(ys)==1 else 'Y 向各跨依次为 '+marks(number(b-a) for a,b in zip(ys,ys[1:]))+' m；')+'各层层高自下而上为 '+marks(number(b-a) for a,b in zip(zs,zs[1:]))+f' m。西南角柱底为（{number(xs[0])}，{number(ys[0])}，{number(zs[0])}）m。每条竖向轴线上逐层设柱，各楼层相邻轴网交点之间沿 X'+('、Y' if len(ys)>1 else '')+' 方向设梁，地面层不设梁。']
        for z0,z in zip(zs,zs[1:]):
            for x,y in itertools.product(xs,ys):
                add((x,y,z0),(x,y,z),'column')
                if x!=xs[-1]:add((x,y,z),(xs[xs.index(x)+1],y,z),'beam')
                if y!=ys[-1]:add((x,y,z),(x,ys[ys.index(y)+1],z),'beam')
        braces=[e for e in es if e['type'] in ['truss','brace']]
        if braces:
            if len(ys)>1:return None
            runs=[]
            for e in braces:
                a,b=sorted([lookup[n] for n in e['nodes']],key=lambda n:n['z']);j=zs.index(b['z']);bay=xs.index(min(a['x'],b['x']))+1
                if b['z']!=zs[zs.index(a['z'])+1] or abs(xs.index(a['x'])-xs.index(b['x']))!=1:return None
                runs.append([j,bay,'右上' if a['x']<b['x'] else '左上',e['type']]);add(tuple(a[k] for k in 'xyz'),tuple(b[k] for k in 'xyz'),e['type'])
            facts['braces']=runs;lines.append('各层斜杆位置（楼层、从左起跨号、由下端指向上端的方向）依次为：'+'；'.join(f'第 {j} 层第 {b} 跨{direction}方向的{KINDS[t]}' for j,b,direction,t in runs)+'。')
    elif len(ys)==1 and len(zs)==2 and len(ns)==len(xs)*2 and {e['type'] for e in es}=={'truss'}:
        kind='truss';lines=[f'平面平行弦桁架，Y = {number(ys[0])} m，下弦标高 {number(zs[0])} m，桁高 {number(zs[1]-zs[0])} m；从 X = {number(xs[0])} m 起，各节间依次为 '+marks(number(b-a) for a,b in zip(xs,xs[1:]))+' m。每个节间设上、下弦杆，各节间端部设竖杆。']
        for x in xs:add((x,ys[0],zs[0]),(x,ys[0],zs[1]),'truss')
        patterns=[]
        for a,b in zip(xs,xs[1:]):
            for z in zs:add((a,ys[0],z),(b,ys[0],z),'truss')
            diag=[]
            for e in es:
                aa,bb=[lookup[n] for n in e['nodes']]
                if {aa['x'],bb['x']}!={a,b} or aa['z']==bb['z']:continue
                lower,upper=sorted([aa,bb],key=lambda n:n['z']);diag.append('右上' if lower['x']<upper['x'] else '左上');add(tuple(lower[k] for k in 'xyz'),tuple(upper[k] for k in 'xyz'),'truss')
            patterns.append(sorted(diag))
        facts['diagonals']=patterns
        if len({tuple(x) for x in patterns})==1:lines.append('每个节间'+('设交叉双斜杆，交叉处不连接。' if len(patterns[0])==2 else '设一根由下弦指向'+patterns[0][0]+'方的斜杆。'))
        else:lines.append('各节间斜杆由下弦指向上弦的方向，从左到右依次为 '+marks('/'.join(p) for p in patterns)+'。')
    else:return None
    actual={frozenset(tuple(lookup[n][k] for k in 'xyz') for n in e['nodes']):e['type'] for e in es};expected={frozenset([a,b]):t for a,b,t in edges}
    if actual!=expected or len(edges)!=len(es):return None
    facts['kind']=kind;facts['text']='\n\n'.join(lines);return facts


def extended_frame(model):
    ns={n['id']:n for n in model['nodes']};column_ids={n for e in model['elements'] if e['type']=='column' for n in e['nodes']}
    if not column_ids or len({n['y'] for n in ns.values()})!=1:return None
    extras=[n for n in ns.values() if n['id'] not in column_ids]
    if not extras or len(extras)>8:return None
    axes={k:sorted({ns[n][k] for n in column_ids}) for k in 'xyz'};xs,ys,zs=[axes[k] for k in 'xyz']
    if len(column_ids)!=len(xs)*len(zs):return None
    core={'nodes':[ns[n] for n in column_ids],'elements':[]};lookup={tuple(n[k] for k in 'xyz'):n['id'] for n in core['nodes']}
    def add(a,b,t):core['elements'].append({'id':str(len(core['elements'])),'nodes':[lookup[a],lookup[b]],'type':t})
    for z0,z in zip(zs,zs[1:]):
        for x in xs:add((x,ys[0],z0),(x,ys[0],z),'column')
        for a,b in zip(xs,xs[1:]):add((a,ys[0],z),(b,ys[0],z),'beam')
    facts=regular_geometry(core,False)
    if not facts:return None
    facts['stations']=[];facts['extraBraces']=[];text=[facts['text']]
    for n in sorted(extras,key=lambda n:tuple(n[k] for k in 'zxy')):
        if n['z'] not in zs[1:]:return None
        floor=zs.index(n['z']);x=n['x'];row={k:n[k] for k in 'xyz'};facts['stations'].append(row)
        if xs[0]<x<xs[-1]:
            bay=next(i for i,(a,b) in enumerate(zip(xs,xs[1:])) if a<x<b);fraction=(x-xs[bay])/(xs[bay+1]-xs[bay]);text.append(f'第 {floor} 层左起第 {bay+1} 跨梁在距左柱 {number(fraction)} 倍跨长处保留一个节点，梁在此连续分段。')
        elif floor==len(zs)-1 and x>xs[-1]:text.append(f'屋面最右端梁向右悬挑 {number(x-xs[-1])} m，悬挑端保留节点。')
        else:return None
    for e in model['elements']:
        if e['type'] not in ['truss','brace']:continue
        a,b=sorted([ns[n] for n in e['nodes']],key=lambda n:n['z']);facts['extraBraces'].append([[a[k] for k in 'xyz'],[b[k] for k in 'xyz'],e['type']]);text.append('在'+location(a)+'与'+location(b)+'之间设一根'+KINDS[e['type']]+'。')
    facts['text']='\n\n'.join(text);rebuilt=expand_geometry(facts);actual={frozenset(tuple(ns[n][k] for k in 'xyz') for n in e['nodes']):e['type'] for e in model['elements']};rn={n['id']:n for n in rebuilt['nodes']};expected={frozenset(tuple(rn[n][k] for k in 'xyz') for n in e['nodes']):e['type'] for e in rebuilt['elements']}
    return facts if actual==expected and len(rebuilt['elements'])==len(model['elements']) else None


def expand_geometry(facts):
    """Rebuild the regular geometry from the facts behind the printed prose."""
    axes=facts['axes'];xs,ys,zs=[axes[k] for k in 'xyz'];nodes=[];elements=[]
    for x,y,z in itertools.product(xs,ys,zs):nodes.append({'id':str(len(nodes)), 'x':x,'y':y,'z':z})
    lookup={tuple(n[k] for k in 'xyz'):n['id'] for n in nodes}
    def add(a,b,t):elements.append({'id':str(len(elements)),'nodes':[lookup[tuple(a)],lookup[tuple(b)]],'type':t})
    if facts['kind']=='beam':
        for a,b in zip(xs,xs[1:]):add((a,ys[0],zs[0]),(b,ys[0],zs[0]),'beam')
    elif facts['kind']=='frame':
        for z0,z in zip(zs,zs[1:]):
            for x,y in itertools.product(xs,ys):
                add((x,y,z0),(x,y,z),'column')
                if x!=xs[-1]:add((x,y,z),(xs[xs.index(x)+1],y,z),'beam')
                if y!=ys[-1]:add((x,y,z),(x,ys[ys.index(y)+1],z),'beam')
        for j,b,d,t in facts.get('braces',[]):add((xs[b-1 if d=='右上' else b],ys[0],zs[j-1]),(xs[b if d=='右上' else b-1],ys[0],zs[j]),t)
    else:
        for x in xs:add((x,ys[0],zs[0]),(x,ys[0],zs[1]),'truss')
        for i,(a,b) in enumerate(zip(xs,xs[1:])):
            for z in zs:add((a,ys[0],z),(b,ys[0],z),'truss')
            for d in facts['diagonals'][i]:add((a if d=='右上' else b,ys[0],zs[0]),(b if d=='右上' else a,ys[0],zs[1]),'truss')
    if facts.get('stations'):
        for row in facts['stations']:
            nid=str(len(nodes));nodes.append({'id':nid,**row});lookup[tuple(row[k] for k in 'xyz')]=nid
        elements=[e for e in elements if e['type']!='beam']
        for i,e in enumerate(elements):e['id']=str(i)
        for z in zs[1:]:
            coords=sorted([tuple(n[k] for k in 'xyz') for n in nodes if n['z']==z])
            for a,b in zip(coords,coords[1:]):add(a,b,'beam')
        for a,b,t in facts['extraBraces']:add(a,b,t)
    return {'nodes':nodes,'elements':elements}


def support_notes(model):
    spatial=model['coordinate_system']['dimension']=='3d';base=[False]*6 if spatial else [False,True,False,True,False,True];groups=defaultdict(list)
    for n in model['nodes']:
        if n['restraints']!=base:groups[tuple(n['restraints'])].append(n)
    lines=[]
    for mask,nodes in groups.items():
        if len(nodes)==sum(n['z']==min(x['z'] for x in model['nodes']) for n in model['nodes']) and all(n['z']==min(x['z'] for x in model['nodes']) for n in nodes):label='所有底层节点'
        elif len(nodes)==len(model['nodes']):label='所有节点'
        else:label='、'.join('节点 '+n['id'] for n in nodes)
        kind=support_kind({'restraints':list(mask)},spatial)
        description={'fixed':'固定支座','pin':'铰支座','roller':'竖向滑动支座'}.get(kind)
        if not description:description='约束 '+marks(d for d,on in zip(DOFS,mask) if on)+'，其余自由度开放'
        lines.append(label+'采用'+description+'。')
    return lines
