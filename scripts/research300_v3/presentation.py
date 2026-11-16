"""Choose prose for regular structures and short schedules for irregular ones."""
from collections import defaultdict
from copy import deepcopy
import itertools
import re

from .wording import number,marks,KINDS
from .drawings import forward,DOFS,support_kind


def grid(model):
    ids={n for e in model['elements'] if e['type']=='column' for n in e['nodes']}
    nodes=[n for n in model['nodes'] if n['id'] in ids] or model['nodes']
    return {k:sorted({n[k] for n in nodes}) for k in 'xyz'}


def floor_levels(model):
    ns={n['id']:n for n in model['nodes']}
    tops={max(ns[n]['z'] for n in e['nodes']) for e in model['elements'] if e['type']=='column'}
    return [min(n['z'] for n in ns.values()),*sorted(tops)] if tops else sorted({n['z'] for n in ns.values()})


def floor(z,model):
    zs=floor_levels(model)
    if z not in zs:return '柱底'
    return '柱底' if z==zs[0] else str(zs.index(z))+' 层'


def location(n,model=None):
    if model is None:return '（'+ '，'.join(k.upper()+' = '+number(n[k])+' m' for k in 'xyz')+'）'
    axes=grid(model);xs,ys,zs=[axes[k] for k in 'xyz']
    corners=sorted({(p['x'],p['y']) for p in model['nodes']})
    if len(corners)==3 and len({p['y'] for p in model['nodes']})>1 and len(zs)>1 and len(model['nodes'])==3*len(zs):
        corners=[min(corners),max(corners,key=lambda p:p[0]),next(p for p in corners if p not in [min(corners),max(corners,key=lambda p:p[0])])]
        return '标高 '+number(n['z'])+' m 的 '+chr(65+corners.index((n['x'],n['y'])))+' 角点'
    if len(ys)==len(zs)==1:
        ns=sorted(model['nodes'],key=lambda p:p['x']);supports=sorted([p for p in ns if any(p['restraints'][i] for i in [0,2,4])],key=lambda p:p['x'])
        if n in supports:
            i=supports.index(n)
            return '左端支座' if n==ns[0] else '右端支座' if n==ns[-1] else '中间支座' if len(supports)==3 else '从左起第 '+str(i+1)+' 个支座'
        if n==ns[-1]:return '右端悬挑端'
        if n==ns[0]:return '左端悬挑端'
        for i,(a,b) in enumerate(zip(supports,supports[1:])):
            if a['x']<n['x']<b['x']:
                t=(n['x']-a['x'])/(b['x']-a['x']);span='左跨' if len(supports)==3 and i==0 else '右跨' if len(supports)==3 else '第 '+str(i+1)+' 跨'
                return span+('跨中' if abs(t-.5)<1e-10 else '距左支座 '+number(n['x']-a['x'])+' m 处')
        if abs(n['x']-(ns[0]['x']+ns[-1]['x'])/2)<1e-10:return '中点'
        return '距左端 '+number(n['x']-ns[0]['x'])+' m 的梁上分点'
    if n['x'] in xs and n['y'] in ys and n['z'] in zs and any(e['type']=='column' for e in model['elements']):
        mark=str(xs.index(n['x'])+1)+('/'+chr(65+ys.index(n['y'])) if len(ys)>1 else '')
        return floor(n['z'],model)+' '+mark+(' 轴交点' if len(ys)>1 else ' 轴节点')
    if any(e['type']=='column' for e in model['elements']) and n['z'] in zs and n['y'] in ys:
        for a,b in zip(xs,xs[1:]):
            if abs(n['x']-(a+b)/2)<1e-10:return floor(n['z'],model)+' '+str(xs.index(a)+1)+'~'+str(xs.index(b)+1)+' 轴之间的梁中点'
    if len(ys)==1 and len(zs)==2 and {e['type'] for e in model['elements']}=={'truss'} and n['x'] in xs:
        return ('下弦' if n['z']==zs[0] else '上弦')+('左端节点' if n['x']==xs[0] else '右端节点' if n['x']==xs[-1] else '第 '+str(xs.index(n['x']))+' 节间右端节点')
    if len(ys)==1:
        return '标高 '+number(n['z'])+' m、X = '+number(n['x'])+' m 处'
    return 'X = '+number(n['x'])+' m、Y = '+number(n['y'])+' m、标高 '+number(n['z'])+' m 处'


def member_location(e,ns,model=None):
    if model is None:return '从'+location(ns[e['nodes'][0]])+'到'+location(ns[e['nodes'][1]])+'的'+KINDS[e['type']]
    a,b=[ns[n] for n in e['nodes']];axes=grid(model);xs,ys,zs=[axes[k] for k in 'xyz']
    if any(c['type']=='column' for c in model['elements']) and all(n[k] in axes[k] for n in [a,b] for k in 'xyz'):
        level=floor(max(a['z'],b['z']),model)
        if a['x']==b['x'] and a['y']==b['y']:
            return level+' '+str(xs.index(a['x'])+1)+('/'+chr(65+ys.index(a['y'])) if len(ys)>1 else '')+' 轴柱'
        if a['z']==b['z']:
            if a['y']==b['y']:return level+(' '+chr(65+ys.index(a['y']))+' 轴' if len(ys)>1 else '')+' '+str(xs.index(min(a['x'],b['x']))+1)+'~'+str(xs.index(max(a['x'],b['x']))+1)+' 轴之间的梁'
            if a['x']==b['x']:return level+' '+str(xs.index(a['x'])+1)+' 轴 '+chr(65+ys.index(min(a['y'],b['y'])))+'~'+chr(65+ys.index(max(a['y'],b['y'])))+' 轴之间的梁'
    if len(ys)==len(zs)==1:
        if len(model['elements'])==1:return '整根梁'
        if len(model['elements'])==2 and len(model['nodes'])==3:
            supports=[n for n in ns.values() if any(n.get('restraints',[False]*6)[i] for i in [0,2,4])]
            side='左' if min(a['x'],b['x'])==min(n['x'] for n in ns.values()) else '右'
            return side+('跨梁' if len(supports)==3 else '半段梁')
        return location(min([a,b],key=lambda n:n['x']),model)+'至'+location(max([a,b],key=lambda n:n['x']),model)+'之间的梁段'
    return location(a,model)+'与'+location(b,model)+'之间的'+KINDS[e['type']]


def spacing(values,label):
    gaps=[b-a for a,b in zip(values,values[1:])]
    if not gaps:return ''
    if len(gaps)==1:return '单跨，跨长 '+number(gaps[0])+' m' if label=='跨' else label+'长为 '+number(gaps[0])+' m'
    return (str(len(gaps))+' '+label+'，每'+label+' '+number(gaps[0])+' m') if max(gaps)-min(gaps)<1e-10 else label+'长依次为 '+marks(number(v) for v in gaps)+' m'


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
        if len({n['y'] for n in ns.values()})==1:
            if len({n['z'] for n in ns.values()})==1:label='从左到右'
            elif len({n['x'] for n in ns.values()})==1:label='按标高自下而上'
        ordered=sorted(ns,key=lambda n:tuple(ns[n][k] for k in axes));seq=sequence(ordered)
        if seq:result['nodes']={'order':axes,'sequence':seq,'text':'节点'+label+'，依次编号为 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'};break
    axial_nodes={n for e in model['elements'] if e['type'] in ['truss','brace'] for n in e['nodes']}
    if axial_nodes and axial_nodes!=set(ns):
        ordered=sorted(axial_nodes,key=lambda n:tuple(ns[n][k] for k in 'xzy'))+sorted(set(ns)-axial_nodes,key=lambda n:tuple(ns[n][k] for k in 'xzy'));seq=sequence(ordered)
        if seq:result['nodes']={'order':'axial-first','sequence':seq,'text':'先对轴力杆端节点按 X、标高、Y 从小到大编号，再对其余节点按相同顺序编号；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
    column_nodes={n for e in model['elements'] if e['type']=='column' for n in e['nodes']}
    if {e['type'] for e in model['elements']}=={'beam'} and len({n['y'] for n in ns.values()})==len({n['z'] for n in ns.values()})==1:
        supports={n for n,p in ns.items() if any(p['restraints'][i] for i in [0,2,4])}
        ordered=sorted(supports,key=lambda n:ns[n]['x'])+sorted(set(ns)-supports,key=lambda n:ns[n]['x']);seq=sequence(ordered)
        if seq and set(ns)-supports:result['nodes']={'order':'supports-first','sequence':seq,'text':'先将支座节点从左到右编号，再将其余节点从左到右编号；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
        main=supports|{min(ns,key=lambda n:ns[n]['x']),max(ns,key=lambda n:ns[n]['x'])}
        ordered=sorted(main,key=lambda n:ns[n]['x'])+sorted(set(ns)-main,key=lambda n:ns[n]['x']);seq=sequence(ordered)
        if seq and main!=supports and set(ns)-main:result['nodes']={'order':'beam-main-first','sequence':seq,'text':'先将支座和悬挑端节点从左到右编号，再将其余梁上分点从左到右编号；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
    if column_nodes and column_nodes!=set(ns):
        ordered=sorted(column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'))+sorted(set(ns)-column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'));seq=sequence(ordered)
        extra=set(ns)-column_nodes
        tips={n for n in extra if sum(n in e['nodes'] for e in model['elements'])==1}
        categories=marks((["梁上分点"] if extra-tips else [])+(["悬挑端点"] if tips else []))
        if seq:result['nodes']={'order':'columns-first','sequence':seq,'text':'先对柱线上的节点按标高、X、Y 从小到大编号，再对其余'+categories+'按标高、X、Y 从小到大编号；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
    if column_nodes and column_nodes!=set(ns):
        extra=set(ns)-column_nodes
        neighbors={n:{v for e in model['elements'] if e['type']=='beam' and n in e['nodes'] for v in e['nodes'] if v!=n} for n in extra}
        ridges={n for n in extra if len(neighbors[n])==2 and all(ns[v]['z']<ns[n]['z'] for v in neighbors[n])}
        if ridges:
            ordered=sorted(column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'))+sorted(ridges,key=lambda n:tuple(ns[n][k] for k in 'xyz'))+sorted(extra-ridges,key=lambda n:tuple(ns[n][k] for k in 'xyz'));seq=sequence(ordered)
            if seq:result['nodes']={'order':'ridges','sequence':seq,'text':'先将柱线节点按标高自下而上、同标高按 X、Y 从小到大编号；再将各跨屋脊节点从左到右编号'+('，最后将其余梁上分点从左到右编号' if extra-ridges else '')+'；从 '+ordered[0]+' 起，数字逐次加 1，前缀和位数不变。'}
    def edge_key(e,order):
        a,b=[ns[n] for n in e['nodes']];lo,hi=sorted([a,b],key=lambda n:tuple(n[k] for k in 'zxy'))
        if order=='type-floor':return (['column','beam','truss','brace'].index(e['type']),hi['z'],lo['x'],lo['y'],hi['x'],hi['y'])
        if order=='axial-beam-column':
            if e['type'] in ['truss','brace']:return (0,0 if a['x']==b['x'] else 1,min(a['x'],b['x']),0 if a['z']==b['z']==min(ns[n]['z'] for n in axial_nodes) else 1 if a['z']==b['z'] else 2,(a['x'] if a['z']<b['z'] else b['x']) if a['z']!=b['z'] else 0)
            principal=sorted({ns[n]['x'] for n in axial_nodes});bay=max(i for i,x in enumerate(principal) if x<=min(a['x'],b['x']))
            return (1 if e['type']=='beam' else 2,bay,lo['z'],lo['x'],hi['x'])
        if order=='floor-bays':
            column_x=sorted({ns[n]['x'] for c in model['elements'] if c['type']=='column' for n in c['nodes']});bay=max(i for i,x in enumerate(column_x) if x<=min(a['x'],b['x']))
            return (hi['z'],0 if e['type']=='column' else 1,lo['x'] if e['type']=='column' else bay,0 if e['type']=='beam' else 1,lo['x'],hi['x'])
        if order=='floor-kind':return (hi['z'],['column','beam','truss','brace'].index(e['type']),lo['x'],lo['y'],hi['x'],hi['y'])
        if order=='floor-grid':return (hi['z'],lo['x'],lo['y'],0 if e['type']=='column' else 1 if a['y']==b['y'] else 2)
        if order=='chord-web':return (0 if a['x']==b['x'] else 1,min(a['x'],b['x']),0 if a['z']==b['z']==min(n['z'] for n in ns.values()) else 1 if a['z']==b['z'] else 2,(a['x'] if a['z']<b['z'] else b['x']) if a['z']!=b['z'] else 0)
        return tuple(lo[k] for k in order)+tuple(hi[k] for k in order)
    labels={'type-floor':'构件先柱、再梁、再桁架杆及斜撑；各类按楼层自下而上，同层按起端 X、Y 及终端 X、Y 从小到大（起端取标高、X、Y 较小端）','axial-beam-column':'先编轴力杆：竖杆从左到右，其余按节间从左到右，每节间先下弦、再上弦、再斜杆；再按原轴力杆节间从左到右编梁，每节间先下弦、再上弦，各弦梁段从左到右；最后柱从左到右','floor-bays':'构件逐层自下而上编号；每层先将柱从左到右编号，再按跨从左到右，每跨先将梁段从左到右编号，再将斜杆按下端 X 从小到大编号',
            'floor-kind':'构件按所在楼层自下而上；每层先柱、再梁、再桁架杆、再斜撑，同类按低端 X、Y 及高端 X、Y 从小到大（同高时以 X、Y 较小端为排序起端）',
            'floor-grid':'构件按所在楼层自下而上；每层按 X、Y 从小到大遍历轴网交点，在每处依次编入下方柱、通向 X 正向的梁、通向 Y 正向的梁',
            'chord-web':'先按 X 从小到大编入所有竖杆，再按节间从左到右，每节间依次编入下弦、上弦和斜杆（斜杆按下端 X 从小到大）',
            'xyz':'构件按较低端的 X、Y、Z 从小到大，同端时按另一端的 X、Y、Z 从小到大（同高时以 X、Y 较小端作为排序起端）',
            'zxy':'构件按较低端的 Z、X、Y 从小到大，同端时按另一端的 Z、X、Y 从小到大（同高时以 X、Y 较小端作为排序起端）'}
    for order,label in labels.items():
        if order=='chord-web' and not any(ns[e['nodes'][0]]['z']==ns[e['nodes'][1]]['z'] for e in model['elements']):label=label.replace('每节间依次编入下弦、上弦和斜杆（斜杆按下端 X 从小到大）','每节间将斜杆按下端 X 从小到大编号')
        if order=='axial-beam-column' and not axial_nodes:continue
        if order=='floor-bays' and (not column_nodes or len({n['y'] for n in ns.values()})>1):continue
        ordered=sorted(model['elements'],key=lambda e:edge_key(e,order));seq=sequence([e['id'] for e in ordered])
        if len({edge_key(e,order) for e in ordered})!=len(ordered):continue
        if {e['type'] for e in model['elements']}=={'beam'} and len({n['y'] for n in ns.values()})==len({n['z'] for n in ns.values()})==1:label='梁从左到右'
        if seq:result['elements']={'order':order,'sequence':seq,'text':label+'，依次编号为 '+ordered[0]['id']+' 起，数字逐次加 1，前缀和位数不变。'};break
        # The distribution beam uses conventional span and quarter-point names.
    bearings=sorted([n for n in ns.values() if re.fullmatch(r'S[0-3]',n['id'])],key=lambda n:n['x'])
    if len(bearings)==4 and [n['id'] for n in bearings]==['S0','S1','S2','S3']:
        expected={n['id'] for n in bearings}|{f'U{j}-{k}' for j in range(3) for k in range(1,4)}
        if set(ns)==expected and all(abs(ns[f'U{j}-{k}']['x']-(bearings[j]['x']+(bearings[j+1]['x']-bearings[j]['x'])*k/4))<1e-9 for j in range(3) for k in range(1,4)):
            result['nodes']={'order':'quarters','text':'四个跨端节点从左到右记为 S0、S1、S2、S3；跨号从 0 起，各跨的三个四等分点从左到右记为 U跨号-1、U跨号-2、U跨号-3。'}
        if {e['id'] for e in model['elements']}=={f'U{j}-{k}' for j in range(3) for k in range(4)}:
            result['elements']={'order':'quarters','text':'每跨的四段梁从左到右记为 U跨号-0 至 U跨号-3。'}
    xy=sorted({(n['x'],n['y']) for n in ns.values()});zs=sorted({n['z'] for n in ns.values()})
    if len(xy)==3 and len({n['y'] for n in ns.values()})>1 and len(zs)>1 and len(ns)==3*len(zs):
        corners=[min(xy),max(xy,key=lambda p:p[0])];corners.append(next(p for p in xy if p not in corners))
        ordered=sorted(ns,key=lambda nid:(ns[nid]['z'],corners.index((ns[nid]['x'],ns[nid]['y']))));seq=sequence(ordered)
        if seq:result['nodes']={'order':'tower','sequence':seq,'text':'平面三个角点按左下、右下、上方依次称 A、B、C；节点按标高自下而上，每层按 A、B、C 顺序，从 '+ordered[0]+' 起连续编号，数字位数不变。'}
        ordered=[];valid=True;counts=[]
        for z in zs[1:]:
            bottom=zs[zs.index(z)-1];part=[]
            for i,j in [(0,1),(1,2),(2,0)]:
                def find(za,ia,zb,ib):
                    a=(*corners[ia],za);b=(*corners[ib],zb)
                    return next((e for e in model['elements'] if {tuple(ns[n][k] for k in 'xyz') for n in e['nodes']}=={a,b}),None)
                for e in [find(z,i,z,j),find(bottom,i,z,i),find(bottom,i,z,j),find(bottom,j,z,i)]:
                    if e and e not in part:part.append(e)
            counts.append(len(part));ordered+=part
        if len(ordered)==len(model['elements']) and len(set(counts))==1:
            seq=sequence([e['id'] for e in ordered])
            if seq:result['elements']={'order':'tower','sequence':seq,'text':'构件逐层自下而上编号；每层按 A~B、B~C、C~A 侧面顺序，各面依次编入上边水平杆、前一角点竖杆、由前一角点下端至后一角点上端的斜杆'+('、另一根交叉斜杆' if counts[0]==12 else '')+'；从 '+ordered[0]['id']+' 起连续编号，数字位数不变。'}
    axes=grid(model)
    if all(n[k] in axes[k] for n in model['nodes'] for k in 'xyz') and all(n['id']==f"n{axes['x'].index(n['x'])}-{axes['y'].index(n['y'])}-{axes['z'].index(n['z'])}" for n in model['nodes']):
        result['nodes']={'order':'grid-name','text':'节点编号为 n{X轴序}-{Y轴序}-{层号}；X、Y 轴序均从 0 起，层号在柱底为 0，向上逐层加 1。'}
    if 'nodes' in result and result['nodes']['order']=='grid-name':
        expected={e['id']:('c' if e['type']=='column' else 'x' if ns[e['nodes'][0]]['y']==ns[e['nodes'][1]]['y'] else 'y')+str(axes['x'].index(ns[e['nodes'][0]]['x']))+'-'+str(axes['y'].index(ns[e['nodes'][0]]['y']))+'-'+str(axes['z'].index(max(ns[n]['z'] for n in e['nodes']))) for e in model['elements']}
        if all(k==v for k,v in expected.items()):result['elements']={'order':'grid-name','text':'构件编号中，c、x、y 分别表示柱、X 向梁、Y 向梁，后接较小轴序端的 X轴序-Y轴序-层号；柱取上端层号，轴序与节点编号相同。'}
    for rule in result.values():
        if not any(ns[e['nodes'][0]]['z']!=ns[e['nodes'][1]]['z'] and any(ns[e['nodes'][0]][k]!=ns[e['nodes'][1]][k] for k in 'xy') for e in model['elements']):
            rule['text']=rule['text'].replace('，再将斜杆按下端 X 从小到大编号','').replace('、再斜杆','').replace('和斜杆（斜杆按下端 X 从小到大）','')
        for kind in ['truss','brace']:
            if not any(e['type']==kind for e in model['elements']):rule['text']=rule['text'].replace('、再'+KINDS[kind],'').replace('及'+KINDS[kind],'')
    for rule in result.values():
        if not any(e['type']=='beam' for e in model['elements']):rule['text']=rule['text'].replace('；再按原轴力杆节间从左到右编梁，每节间先下弦、再上弦，各弦梁段从左到右','').replace('、再梁','')
        if not any(e['type']=='column' for e in model['elements']):rule['text']=rule['text'].replace('；最后柱从左到右','').replace('先柱、再','先')
    diagonals=[e for e in model['elements'] if ns[e['nodes'][0]]['z']!=ns[e['nodes'][1]]['z'] and any(ns[e['nodes'][0]][k]!=ns[e['nodes'][1]][k] for k in 'xy')]
    if diagonals and all(e['type']=='beam' for e in diagonals):
        for rule in result.values():rule['text']=rule['text'].replace('斜杆','斜梁')
    return result


def expand_numbering(nodes,elements,rules):
    """Expand public ordering facts on an unnamed geometry graph."""
    model={'nodes':deepcopy(nodes),'elements':deepcopy(elements)};ns={n['id']:n for n in model['nodes']}
    for field in ['nodes','elements']:
        if field not in rules:continue
        rule=rules[field];order=rule['order']
        if order in ['supports-first','beam-main-first']:
            # Support identity is independently read from the printed restraints.
            limits=[min(n['x'] for n in nodes),max(n['x'] for n in nodes)]
            ordered=sorted(model['nodes'],key=lambda n:(not (order=='beam-main-first' and n['x'] in limits or any(next(p for p in nodes if p['id']==n['id']).get('restraints',[False]*6)[i] for i in [0,2,4])),n['x']))
            prefix,start,width=rule['sequence'];mapping={n['id']:prefix+str(start+i).zfill(width) for i,n in enumerate(ordered)}
            for n in model['nodes']:n['id']=mapping[n['id']]
            for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
            ns={n['id']:n for n in model['nodes']};continue
        if order=='ridges':
            column_nodes={n for e in model['elements'] if e['type']=='column' for n in e['nodes']};extra=set(ns)-column_nodes
            ridges=set()
            for n in extra:
                neighbors={v for e in model['elements'] if e['type']=='beam' and n in e['nodes'] for v in e['nodes'] if v!=n}
                if len(neighbors)==2 and all(ns[v]['z']<ns[n]['z'] for v in neighbors):ridges.add(n)
            ordered=sorted(column_nodes,key=lambda n:tuple(ns[n][k] for k in 'zxy'))+sorted(ridges,key=lambda n:tuple(ns[n][k] for k in 'xyz'))+sorted(extra-ridges,key=lambda n:tuple(ns[n][k] for k in 'xyz'))
            prefix,start,width=rule['sequence'];mapping={n:prefix+str(start+i).zfill(width) for i,n in enumerate(ordered)}
            for row in model['nodes']:row['id']=mapping[row['id']]
            for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
            ns={n['id']:n for n in model['nodes']};continue
        if order=='tower':
            xy=sorted({(n['x'],n['y']) for n in model['nodes']});zs=sorted({n['z'] for n in model['nodes']})
            corners=[min(xy),max(xy,key=lambda p:p[0])];corners.append(next(p for p in xy if p not in corners))
            if field=='nodes':ordered=sorted(model['nodes'],key=lambda n:(n['z'],corners.index((n['x'],n['y']))))
            else:
                ordered=[]
                for za,zb in zip(zs,zs[1:]):
                    for i,j in [(0,1),(1,2),(2,0)]:
                        for a,b in [((*corners[i],zb),(*corners[j],zb)),((*corners[i],za),(*corners[i],zb)),((*corners[i],za),(*corners[j],zb)),((*corners[j],za),(*corners[i],zb))]:
                            e=next((e for e in model['elements'] if {tuple(ns[n][k] for k in 'xyz') for n in e['nodes']}=={a,b}),None)
                            if e and e not in ordered:ordered.append(e)
            prefix,start,width=rule['sequence'];mapping={row['id']:prefix+str(start+i).zfill(width) for i,row in enumerate(ordered)}
            for row in model[field]:row['id']=mapping[row['id']]
            if field=='nodes':
                for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
                ns={n['id']:n for n in model['nodes']}
            continue
        if order=='grid-name':
            axes=grid(model)
            if field=='nodes':mapping={n['id']:f"n{axes['x'].index(n['x'])}-{axes['y'].index(n['y'])}-{axes['z'].index(n['z'])}" for n in model['nodes']}
            else:
                mapping={}
                for e in model['elements']:
                    a,b=sorted([ns[n] for n in e['nodes']],key=lambda n:(n['x'],n['y'],n['z']))
                    prefix='c' if e['type']=='column' else 'x' if a['y']==b['y'] else 'y'
                    mapping[e['id']]=prefix+str(axes['x'].index(a['x']))+'-'+str(axes['y'].index(a['y']))+'-'+str(axes['z'].index(max(a['z'],b['z'])))
            for row in model[field]:row['id']=mapping[row['id']]
            if field=='nodes':
                for e in model['elements']:e['nodes']=[mapping[n] for n in e['nodes']]
                ns={n['id']:n for n in model['nodes']}
            continue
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
            key=(lambda n:(n['id'] not in column_nodes,n['z'],n['x'],n['y'])) if order=='columns-first' else (lambda n:(n['id'] not in {v for e in model['elements'] if e['type'] in ['truss','brace'] for v in e['nodes']},n['x'],n['z'],n['y'])) if order=='axial-first' else lambda n:tuple(n[k] for k in order)
        else:
            def key(e):
                a,b=[ns[n] for n in e['nodes']];lo,hi=sorted([a,b],key=lambda n:tuple(n[k] for k in 'zxy'))
                if order=='type-floor':return (['column','beam','truss','brace'].index(e['type']),hi['z'],lo['x'],lo['y'],hi['x'],hi['y'])
                if order=='axial-beam-column':
                    axial_nodes={n for c in model['elements'] if c['type'] in ['truss','brace'] for n in c['nodes']}
                    if e['type'] in ['truss','brace']:return (0,0 if a['x']==b['x'] else 1,min(a['x'],b['x']),0 if a['z']==b['z']==min(ns[n]['z'] for n in axial_nodes) else 1 if a['z']==b['z'] else 2,(a['x'] if a['z']<b['z'] else b['x']) if a['z']!=b['z'] else 0)
                    principal=sorted({ns[n]['x'] for n in axial_nodes});bay=max(i for i,x in enumerate(principal) if x<=min(a['x'],b['x']))
                    return (1 if e['type']=='beam' else 2,bay,lo['z'],lo['x'],hi['x'])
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
        bearings=sorted({n['x'] for n in ns if any(n['restraints'][i] for i in [0,2,4])})
        base=bearings if len(bearings)>1 else [xs[0],xs[-1]]
        divisions=[sum(a<x<b for x in xs)+1 for a,b in zip(base,base[1:])]
        segment=('，每跨 '+str(divisions[0])+' 等分' if len(set(divisions))==1 and divisions[0]>1 else '')
        description=('沿 X 方向的连续梁，'+spacing(base,'跨')) if len(bearings)>1 else ('沿 X 方向、长 '+number(xs[-1]-xs[0])+' m 的悬臂梁' if len(bearings)==1 else '沿 X 方向、长 '+number(xs[-1]-xs[0])+' m 的梁')
        if len(bearings)<=1 and segment:segment=segment.replace('每跨','全梁')
        kind='beam';lines=[f'{description}{segment}；左端 X = {number(xs[0])} m，Y = {number(ys[0])} m，标高 {number(zs[0])} m。'+('各分点保留节点，相邻节点之间为一段梁。' if segment else '相邻节点之间为一段梁。')]
        if len(bearings)>1 and base!=xs and not segment:lines=[f'沿 X 方向的连续梁，Y = {number(ys[0])} m，标高 {number(zs[0])} m；从 X = {number(xs[0])} m 起，{spacing(xs,"段")}，各分点保留节点。']
        if len(bearings)>1 and segment:
            for side,start,end in [('左',xs[0],bearings[0]),('右',bearings[-1],xs[-1])]:
                if start==end:continue
                parts=sum(start<x<end for x in xs)+1
                gaps=[b-a for a,b in zip([x for x in xs if start<=x<=end],[x for x in xs if start<=x<=end][1:])]
                if max(gaps)-min(gaps)>1e-10:return None
                lines.append(f'最{side}侧支座外向{side}悬挑 {number(end-start)} m，悬挑段 {parts} 等分，各分点保留节点。')

        for a,b in zip(xs,xs[1:]):add((a,ys[0],zs[0]),(b,ys[0],zs[0]),'beam')
    elif len(zs)>1 and len(ns)!=len(xs)*len(ys)*len(zs) and any(e['type']=='column' for e in es) and {e['type'] for e in es}<={'column','beam'}:
        layouts={z:{k:sorted({n[k] for n in ns if n['z']==z}) for k in 'xy'} for z in zs}
        if any(sum(n['z']==z for n in ns)!=len(v['x'])*len(v['y']) for z,v in layouts.items()):return None
        facts['floorAxes']=[layouts[z] for z in zs];kind='stepped-frame'
        heights=[b-a for a,b in zip(zs,zs[1:])]
        height=('层高均为 ' if len(heights)>1 else '层高为 ')+number(heights[0])+' m' if max(heights)-min(heights)<1e-10 else '层高依次为 '+marks(number(v) for v in heights)+' m'
        lines=[f'{len(zs)-1} 层'+('平面' if len(ys)==1 else '空间')+f'框架，{height}；X 向{spacing(xs,"跨")}，轴号为 1~{len(xs)}'+('；Y 向'+spacing(ys,'跨')+'，轴号为 A~'+chr(64+len(ys)) if len(ys)>1 else '')+f'。起始轴线 X = {number(xs[0])} m、Y = {number(ys[0])} m，柱底标高 {number(zs[0])} m。']
        for j,z in enumerate(zs):
            xx,yy=layouts[z]['x'],layouts[z]['y']
            if len(xx)>1 and any(b-a!=1 for a,b in zip([xs.index(x) for x in xx],[xs.index(x) for x in xx][1:])):return None
            if len(yy)>1 and any(b-a!=1 for a,b in zip([ys.index(y) for y in yy],[ys.index(y) for y in yy][1:])):return None
            if set(xx)!=set(xs) or set(yy)!=set(ys):lines.append(('柱底' if j==0 else str(j)+' 层')+'的轴网范围为 '+str(xs.index(xx[0])+1)+'~'+str(xs.index(xx[-1])+1)+('/'+chr(65+ys.index(yy[0]))+'~'+chr(65+ys.index(yy[-1])) if len(ys)>1 else '')+' 轴；其余标高处覆盖全部轴网。')
            if j==0:continue
            prev=layouts[zs[j-1]]
            for x,y in itertools.product(xx,yy):
                if x not in prev['x'] or y not in prev['y']:return None
                add((x,y,zs[j-1]),(x,y,z),'column')
                if x!=xx[-1]:add((x,y,z),(xx[xx.index(x)+1],y,z),'beam')
                if y!=yy[-1]:add((x,y,z),(x,yy[yy.index(y)+1],z),'beam')
        lines.append('每条保留的柱线逐层设柱，同层相邻轴网交点之间设梁，柱底不设梁。')
    elif len(zs)>1 and len(ns)==len(xs)*len(ys)*len(zs) and {e['type'] for e in es}<={'beam','column','truss','brace'} and any(e['type']=='column' for e in es):
        heights=[b-a for a,b in zip(zs,zs[1:])]
        height=('层高均为 ' if len(heights)>1 else '层高为 ')+number(heights[0])+' m' if max(heights)-min(heights)<1e-10 else '层高自下而上为 '+marks(number(v) for v in heights)+' m'
        kind='frame';lines=[f'{len(zs)-1} 层'+('平面' if len(ys)==1 else '空间')+f'框架，{height}。X 向{spacing(xs,"跨")}，轴号从左至右为 1~{len(xs)}'+('；Y 向'+spacing(ys,'跨')+'，轴号依次为 A~'+chr(64+len(ys)) if len(ys)>1 else '')+f'。起始轴线 X = {number(xs[0])} m、Y = {number(ys[0])} m，柱底标高 {number(zs[0])} m。每条柱线上逐层设柱，各楼层相邻轴网交点之间沿 X'+('、Y' if len(ys)>1 else '')+' 方向设梁，柱底不设梁。']

        for z0,z in zip(zs,zs[1:]):
            layout=facts.get('floorAxes',[axes]*len(zs))[zs.index(z)];xx,yy=layout['x'],layout['y']
            for x,y in itertools.product(xx,yy):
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
        gaps=[b-a for a,b in zip(xs,xs[1:])]
        if max(gaps)-min(gaps)<1e-10:lines[0]=lines[0].replace('各节间依次为 '+marks(number(v) for v in gaps)+' m','共 '+str(len(gaps))+' 个节间，每节间长 '+number(gaps[0])+' m')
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
    if {e['type'] for e in es}=={'column'}:
        lines=[re.sub(r'每条柱线上逐层设柱，各楼层相邻轴网交点之间沿 X(?:、Y)? 方向设梁，柱底不设梁。','每条柱线上逐层设柱。',line) for line in lines]
        if len(xs)==len(ys)==1:
            lines=[f'沿 1 轴布置单柱，柱底 X = {number(xs[0])} m，Y = {number(ys[0])} m，标高 {number(zs[0])} m；自下而上分为 {len(zs)-1} 段，段高依次为 '+marks(number(b-a) for a,b in zip(zs,zs[1:]))+' m。相邻标高节点之间为一段柱。']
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
            bay=next(i for i,(a,b) in enumerate(zip(xs,xs[1:])) if a<x<b);fraction=(x-xs[bay])/(xs[bay+1]-xs[bay])
            text.append(f'第 {floor} 层左起第 {bay+1} 跨梁在跨中保留节点，梁在此连续分段。' if abs(fraction-.5)<1e-12 else f'第 {floor} 层左起第 {bay+1} 跨梁在距左柱 {number(fraction)} 倍跨长处保留一个节点，梁在此连续分段。')
        elif floor==len(zs)-1 and x>xs[-1]:text.append(f'屋面最右端梁向右悬挑 {number(x-xs[-1])} m，悬挑端保留节点。')
        else:return None
    for e in model['elements']:
        if e['type'] not in ['truss','brace']:continue
        a,b=sorted([ns[n] for n in e['nodes']],key=lambda n:n['z']);facts['extraBraces'].append([[a[k] for k in 'xyz'],[b[k] for k in 'xyz'],e['type']]);text.append('在'+location(a,model)+'与'+location(b,model)+'之间设一根'+KINDS[e['type']]+'。')
    facts['text']='\n\n'.join(text);rebuilt=expand_geometry(facts);actual={frozenset(tuple(ns[n][k] for k in 'xyz') for n in e['nodes']):e['type'] for e in model['elements']};rn={n['id']:n for n in rebuilt['nodes']};expected={frozenset(tuple(rn[n][k] for k in 'xyz') for n in e['nodes']):e['type'] for e in rebuilt['elements']}
    return facts if actual==expected and len(rebuilt['elements'])==len(model['elements']) else None


def expand_geometry(facts):
    """Rebuild the regular geometry from the facts behind the printed prose."""
    axes=facts['axes'];xs,ys,zs=[axes[k] for k in 'xyz'];nodes=[];elements=[]
    for j,z in enumerate(zs):
        layout=facts.get('floorAxes',[axes]*len(zs))[j]
        for x,y in itertools.product(layout['x'],layout['y']):nodes.append({'id':str(len(nodes)), 'x':x,'y':y,'z':z})
    lookup={tuple(n[k] for k in 'xyz'):n['id'] for n in nodes}
    def add(a,b,t):elements.append({'id':str(len(elements)),'nodes':[lookup[tuple(a)],lookup[tuple(b)]],'type':t})
    if facts['kind']=='beam':
        for a,b in zip(xs,xs[1:]):add((a,ys[0],zs[0]),(b,ys[0],zs[0]),'beam')
    elif facts['kind'] in ['frame','stepped-frame']:
        for z0,z in zip(zs,zs[1:]):
            layout=facts.get('floorAxes',[axes]*len(zs))[zs.index(z)];xx,yy=layout['x'],layout['y']
            for x,y in itertools.product(xx,yy):
                add((x,y,z0),(x,y,z),'column')
                if x!=xx[-1]:add((x,y,z),(xx[xx.index(x)+1],y,z),'beam')
                if y!=yy[-1]:add((x,y,z),(x,yy[yy.index(y)+1],z),'beam')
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
        elif len(nodes)>len(model['nodes'])/2 and len(model['nodes'])-len(nodes)<=3:label='除节点 '+marks(n['id'] for n in model['nodes'] if n not in nodes)+' 外的所有节点'
        else:label='节点 '+marks(n['id'] for n in nodes)
        kind=support_kind({'restraints':list(mask)},spatial)
        description=restraint_description(mask,kind)
        lines.append(label+' 采用'+description+'。')
    return lines


def restraint_description(mask,kind=None):
    """Every named support states its six global degrees of freedom."""
    fixed=marks(d for d,on in zip(DOFS,mask) if on)
    free=marks(d for d,on in zip(DOFS,mask) if not on)
    rule=('约束 '+fixed if fixed else '不约束任何自由度')+('，放开 '+free if free else '，无开放自由度')
    return ({'fixed':'固定支座','pin':'铰支座','roller':'竖向支承、水平可滑动支座'}[kind]+'（'+rule+'）') if kind else rule
