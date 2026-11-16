"""Roundtrip the public prose facts, CSV schedules and visible drawing primitives."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

from .drawing_reader import specifications,loads,zones,classify,endpoints,point,near,resolve_locations
from .drawings import INK,NODE,MARK,DIM,SUPPORT,DOFS,geometry_pages,forward
from .presentation import expand_geometry,expand_numbering
from .packets import initial,revision
from .rewrite import read,models,prepare_task


def compare(a,b,path=''):
    if isinstance(b,dict):
        assert isinstance(a,dict),(path,a,b)
        for k,v in b.items():assert k in a,(path,k);compare(a[k],v,path+'/'+k)
    elif isinstance(b,list):
        assert isinstance(a,list) and len(a)==len(b),(path,len(a),len(b))
        for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+'/'+str(i))
    elif isinstance(b,(int,float)) and not isinstance(b,bool):assert isinstance(a,(int,float)) and not isinstance(a,bool) and math.isclose(a,b,rel_tol=1e-12,abs_tol=0),(path,a,b)
    else:assert a==b,(path,a,b)


def graphic_graph(folder,prose):
    """Read dimensions and connectivity without requiring joint/member labels."""
    nodes={};edges={};named_nodes={};named_edges={};shared=[];proof={};supports={};hinges={};directions={};repeated=[]
    def ident(coords):return '|'.join(format(coords[k],'.12g') for k in 'xyz')
    for path in sorted(Path(folder).glob('drawing-*.svg')):
        els=list(ET.parse(path).getroot());lines=[e for e in els if e.tag.endswith('}line')];texts=[e for e in els if e.tag.endswith('}text')];dots=[point(e) for e in els if e.tag.endswith('}circle') and e.get('fill')==NODE]
        from .languages import chinese_drawing_text
        for t in texts:t.text=chinese_drawing_text(t.text)
        caption=next(t.text for t in texts if t.get('fill')==INK)
        plane=next((t.text for t in texts if t.get('x')=='45' and t.get('y')=='105'),None)
        side=re.fullmatch(r'([ABC])~([ABC]) 侧面立面图',caption)
        hx,vy=('s','z') if side else ('x','y') if '平面' in caption else ('y','z') if plane and plane.startswith('X = ') or '侧立面' in caption else ('x','z')
        fixed='side' if side else next(k for k in 'xyz' if k not in [hx,vy])
        match=re.search(r'[XYZ] = ([+\-0-9.e]+)(?:~([+\-0-9.e]+))? m',plane or '')
        assert match or side,('Oblique projections require their visible joint marks',path)
        if side:
            xy=sorted({(n['x'],n['y']) for n in nodes.values()});assert len(xy)==3
            corners=[min(xy),max(xy,key=lambda p:p[0])];corners.append(next(p for p in xy if p not in corners));aa,bb=[corners[ord(k)-65] for k in side.groups()];side_length=math.dist(aa,bb)
        coords={};chains={}
        from decimal import Decimal
        for axis,horizontal in [(hx,True),(vy,False)]:
            if axis=='s':
                values=sorted({p[0] for p in dots});assert len(values)==2
                coords[axis]=dict(zip(values,[0,side_length]))
                chains[axis]={v:['plan endpoints '+side[1]+'~'+side[2],str(coords[axis][v])] for v in values}
                continue
            origin=next((t.text.split()[-1].replace('±','') for t in texts if axis=='z' and t.text.startswith('标高 ')),None) if axis=='z' else next(t.text.split('=')[1].split()[0] for t in texts if t.text.startswith(axis.upper()+' = '));values=sorted({p[0 if horizontal else 1] for p in dots},reverse=not horizontal);deltas=[]
            for line in lines:
                if line.get('stroke')!=DIM or line.get('stroke-width')!='1':continue
                a,b=endpoints(line)
                if horizontal:
                    if a[1]!=b[1] or a[1]<=max(p[1] for p in dots)+70:continue
                    candidates=[t for t in texts if t.get('fill')==DIM and re.fullmatch(r'[+\-0-9.e]+',t.text) and abs(float(t.get('y'))-(a[1]-10))<.001 and abs(float(t.get('x'))+len(t.text)*28*.602/2-(a[0]+b[0])/2)<3]
                else:
                    if a[0]!=b[0] or a[0]>min(p[0] for p in dots)-70:continue
                    if not all(any(z.get('stroke')==DIM and z.get('stroke-width')=='2' and near(endpoints(z)[0],(p[0]-6,p[1]+5)) and near(endpoints(z)[1],(p[0]+6,p[1]-5)) for z in lines) for p in [a,b]):continue
                    candidates=sorted([t for t in texts if t.get('fill')==DIM and re.fullmatch(r'[+\-0-9.e]+',t.text) and abs(float(t.get('y'))-((a[1]+b[1])/2+10))<.001 and float(t.get('x'))<a[0]],key=lambda t:abs(float(t.get('x'))+len(t.text)*28*.602+12-a[0]))[:1]
                assert len(candidates)==1,(path,axis,a,b)
                deltas.append((a[0 if horizontal else 1],b[0 if horizontal else 1],candidates[0].text))
            values=sorted(set(values)|{v for a,b,_ in deltas for v in [a,b]},reverse=not horizontal)
            result={values[0]:Decimal(origin)};history={values[0]:[origin]}
            for a,b,delta in sorted(deltas,reverse=not horizontal):
                a=min(values,key=lambda p:abs(p-a));b=min(values,key=lambda p:abs(p-b));assert a in result and b not in result
                result[b]=result[a]+Decimal(delta);history[b]=history[a]+[delta]
            assert len(result)==len(values),(path,axis,'Incomplete dimension chain');coords[axis]=result;chains[axis]=history
        local={}
        for p in dots:
            if side:
                distance=float(coords[hx][p[0]]);assert distance==0 or math.isclose(distance,side_length,rel_tol=1e-12,abs_tol=0),'Side length differs from plan'
                fraction=0 if distance==0 else 1;xyz={'x':aa[0]+fraction*(bb[0]-aa[0]),'y':aa[1]+fraction*(bb[1]-aa[1]),'z':float(coords[vy][p[1]])}
                for k in 'xy':
                    if abs(xyz[k])<1e-11:xyz[k]=0.
            else:xyz={hx:float(coords[hx][p[0]]),vy:float(coords[vy][p[1]]),fixed:float(match[1])}
            nid=ident(xyz);local[p]=nid;nodes[nid]={'id':nid,**xyz};proof.setdefault(nid,{})[path.name]={hx:chains[hx][p[0]],vy:chains[vy][p[1]],fixed:['side endpoints '+side[1]+'~'+side[2]] if side else ['view plane '+match[1]]}
        for p,nid in local.items():
            fixed_lines=[z for z in lines if z.get('stroke')==SUPPORT and z.get('stroke-width')=='4' and near(endpoints(z)[0],(p[0]-17,p[1]+8))]
            triangles=[z for z in els if z.tag.endswith('}polygon') and z.get('stroke')==SUPPORT and near(tuple(map(float,z.get('points').split()[0].split(','))),(p[0],p[1]+6))]
            kind='fixed' if fixed_lines else None
            if triangles:kind='roller' if any(z.tag.endswith('}circle') and z.get('stroke')==SUPPORT and near(point(z),(p[0]-8,p[1]+34)) for z in els) else 'pin'
            if kind:supports[nid]=kind
        def label_position(text,color):
            x,y=float(text.get('x')),float(text.get('y'));width=len(text.text)*28*.6021
            leaders=[z for z in lines if z.get('stroke')==color and abs(endpoints(z)[1][1]-(y-14))<.001 and x-.1<=endpoints(z)[1][0]<=x+width+.2];assert len(leaders)==1
            return endpoints(leaders[0])[0]
        for t in texts:
            if t.get('fill')==NODE:
                p=label_position(t,NODE);p=min(local,key=lambda q:math.dist(q,p));name=t.text.split('/')[0]
                assert name not in named_nodes or named_nodes[name]==local[p];named_nodes[name]=local[p]
        sheet_edges=[]
        for line in lines:
            if line.get('stroke')!=INK or line.get('stroke-width')!='3':continue
            a,b=endpoints(line);aa=min(local,key=lambda p:math.dist(p,a));bb=min(local,key=lambda p:math.dist(p,b));assert near(aa,a) and near(bb,b)
            pair=[local[aa],local[bb]];key=tuple(sorted(pair));edges[key]={'id':'/'.join(key),'nodes':pair};sheet_edges.append((a,b,key))
            length=math.dist(a,b);ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            tips=[tuple(map(float,z.get('points').split()[0].split(','))) for z in els if z.tag.endswith('}polygon') and z.get('fill')==INK]
            if any(near(t,(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)) for t in tips):directions[key]=pair
            elif any(near(t,(a[0]*.6+b[0]*.4,a[1]*.6+b[1]*.4)) for t in tips):directions[key]=pair[::-1]

            for p,nid,sign in [(a,pair[0],1),(b,pair[1],-1)]:
                if any(z.tag.endswith('}circle') and z.get('stroke')==INK and z.get('r')=='5' and near(point(z),(p[0]+sign*ux*12,p[1]+sign*uy*12)) for z in els):hinges.setdefault(key,set()).add(nid)

        for t in texts:
            if t.get('fill')!=MARK:continue
            anchor=label_position(t,MARK);matches=[key for a,b,key in sheet_edges if any(near(anchor,(a[0]*(1-v)+b[0]*v,a[1]*(1-v)+b[1]*v)) for v in [.37,.63])];assert len(matches)==1
            named_edges[t.text]=matches[0]
        if '各轴相同' in caption:repeated.append((fixed,list(local.values()),[k for _,_,k in sheet_edges]))
        shared_match=re.search(r'(\d+)~(\d+) 层平面',caption)
        if shared_match:
            assert match and match[2],'Shared plans require an elevation range'
            shared.append((int(shared_match[1]),int(shared_match[2]),list(local.values()),[k for _,_,k in sheet_edges],float(match[1]),float(match[2])))
    # Repeated elevations are located by the axis grid visible on the plan.
    for fixed,base_nodes,base_edges in repeated:
        values=sorted({n[fixed] for n in nodes.values()})
        for value in values:
            mapping={}
            for nid in base_nodes:
                n={**nodes[nid],fixed:value};new=ident(n);n['id']=new;nodes[new]=n;mapping[nid]=new;proof.setdefault(new,{})['repeated-elevation']={'from':nid,'axisCoordinateFromPlan':value}
                if nid in supports:supports[new]=supports[nid]
            for key in base_edges:
                pair=[mapping[n] for n in edges[key]['nodes']];new=tuple(sorted(pair));edges[new]={'id':'/'.join(new),'nodes':pair}
                if key in hinges:hinges[new]={mapping[n] for n in hinges[key]}
                if key in directions:directions[new]=[mapping[n] for n in directions[key]]
    from .presentation import floor_levels
    classify({e['id']:e for e in edges.values()},nodes,prose)
    levels=floor_levels({'nodes':list(nodes.values()),'elements':list(edges.values())})
    for start,end,base_nodes,base_edges,low,high in shared:
        assert end<len(levels) and math.isclose(levels[start],low,rel_tol=1e-12) and math.isclose(levels[end],high,rel_tol=1e-12),'Plan elevation range differs from elevation'
        for level in range(start+1,end+1):
            assert level<len(levels),'Shared plan requires a full dimensioned elevation'
            mapping={}
            for nid in base_nodes:
                n={**nodes[nid],'z':levels[level]};new=ident(n);n['id']=new;nodes[new]=n;mapping[nid]=new;proof.setdefault(new,{})['shared-plan']={'xyFrom':nid,'zFromElevation':levels[level]}
            for key in base_edges:
                pair=[mapping[n] for n in key];new=tuple(sorted(pair));edges[new]={'id':'/'.join(new),'nodes':pair}
                if key in hinges:hinges[new]={mapping[n] for n in hinges[key]}
                if key in directions:directions[new]=[mapping[n] for n in directions[key]]
    elements={e['id']:e for e in edges.values()};classify(elements,nodes,prose)
    for key,e in edges.items():
        order='xyz' if e['type']=='beam' else 'zxy';pair=sorted(e['nodes'],key=lambda n:tuple(nodes[n][k] for k in order))
        if key in directions:assert directions[key]==pair[::-1],'Unnecessary direction arrow';pair=directions[key]
        e['nodes']=pair

    return {'nodes':list(nodes.values()),'elements':list(elements.values()),'namedNodes':named_nodes,'namedElements':{name:edges[k]['id'] for name,k in named_edges.items()},'dimensionChains':proof,'supports':supports,'hinges':hinges,'oriented':True}


def geometry_check(graph,expected,rules,low):
    """Compare geometry by physical location; separately validate every public name."""
    en={tuple(format(n[k],'.12g') for k in 'xyz'):n for n in expected['nodes']};an={tuple(format(n[k],'.12g') for k in 'xyz'):n for n in graph['nodes']};assert en.keys()==an.keys(),'Node coordinates'
    name_map={n['id']:en[xyz]['id'] for xyz,n in an.items()}
    ee={frozenset(e['nodes']):e for e in expected['elements']};ae={frozenset(name_map[n] for n in e['nodes']):e for e in graph['elements']};assert ee.keys()==ae.keys(),'Member connectivity'
    for pair,e in ae.items():assert e['type']==ee[pair]['type'],('Member type',pair)
    if graph.get('oriented'):
        for pair,e in ae.items():compare([name_map[n] for n in e['nodes']],ee[pair]['nodes'],'Graphic member direction')

    if 'hinges' in graph and not graph.get('schedule'):
        from .drawings import support_kind
        spatial=expected['coordinate_system']['dimension']=='3d'
        actual={name_map[k]:v for k,v in graph['supports'].items()};wanted={n['id']:support_kind(n,spatial) for n in expected['nodes'] if support_kind(n,spatial)};assert actual==wanted,('Graphic supports',actual,wanted)
        for pair,e in ae.items():
            target=ee[pair];wanted=set(target['nodes']) if target['type'] in ['truss','brace'] else {target['nodes'][0 if end=='i' else 1] for end,mask in target.get('releases',{}).items() if any(mask.values())}
            original=tuple(sorted(e['nodes']));got={name_map[n] for n in graph['hinges'].get(original,set())};assert got==wanted,('Graphic hinges',target['id'],got,wanted)

    for public,internal in graph.get('namedNodes',{}).items():assert name_map[internal]==public,('Visible node mark',public)
    edge_map={e['id']:ee[pair]['id'] for pair,e in ae.items()}
    for public,internal in graph.get('namedElements',{}).items():assert edge_map[internal]==public,('Visible member mark',public)
    expanded=expand_numbering(graph['nodes'],graph['elements'],rules if not low else {})
    for field,mapping in [('nodes',name_map),('elements',edge_map)]:
        if field not in rules or low:continue
        for a,b in zip(graph[field],expanded[field]):assert b['id']==mapping[a['id']],('Numbering expansion',field,a,b)
    return name_map,edge_map


def public_check(edition):
    allowed={'task.json','engineering-brief.md','engineering-revision.md','tool-contract.md','nodes.csv','members.csv','design-options.csv','excitation.csv'};counts=Counter();files=[]
    for folder in (edition/'cases').glob('*/public'):
        case_files=[p for p in folder.rglob('*') if p.is_file()];files.append(len(case_files))
        for p in case_files:
            assert p.name in allowed or p.suffix=='.png',('Unexpected public carrier',p)
            assert p.suffix!='.json' or p.name=='task.json',p
            counts[p.suffix]+=1
            if p.suffix=='.png':
                from PIL import Image
                with Image.open(p) as im:assert max(im.size)<=2000 and not im.info,p
            if p.suffix=='.md' and p.name!='tool-contract.md':assert not re.search('裸框架|签发|下发|作业证据|见证设计|<svg',p.read_text()),p
    import statistics
    return {'allowed':True,'filesBySuffix':dict(counts),'perCase':{'maximum':max(files),'median':statistics.median(files),'minimum':min(files),'total':sum(files)}}


def constraints_from_prose(graph,text,spatial):
    from .presentation import location
    ns={n['id']:n for n in graph['nodes']};base=[False]*6 if spatial else [False,True,False,True,False,True]
    for n in ns.values():n['restraints']=base[:]
    # Natural support names on a beam refer to the span ends printed in its geometry.
    if len({n['z'] for n in ns.values()})==len({n['y'] for n in ns.values()})==1:
        origin=min(n['x'] for n in ns.values());left=re.search(r'最左侧支座外向左悬挑 ([+\-0-9.e]+) m',text)
        if left:origin+=float(left[1])
        equal=re.search(r'(\d+) 跨，每跨 ([+\-0-9.e]+) m',text);unequal=re.search(r'跨长依次为 ([+\-0-9.e、]+) m',text);single=re.search(r'单跨，跨长 ([+\-0-9.e]+) m',text)
        lengths=[float(equal[2])]*int(equal[1]) if equal else [float(v) for v in unequal[1].split('、')] if unequal else [float(single[1])] if single else []
        bearings=[origin]
        for length in lengths:bearings.append(bearings[-1]+length)
        for n in ns.values():
            if any(math.isclose(n['x'],x,abs_tol=1e-10) for x in bearings):n['restraints'][2]=True
    aliases={location(n,graph):n['id'] for n in ns.values()}
    for n in ns.values():n['restraints']=base[:]
    for label,kind in re.findall(r'^([^\n]+?) ?采用(固定支座（[^。]+）|铰支座（[^。]+）|竖向支承、水平可滑动支座（[^。]+）|约束 [^。]+|不约束任何自由度[^。]*)。',text,re.M):
        label=label.strip()
        if label=='所有节点':selected=list(ns.values())
        elif label=='所有底层节点':selected=[n for n in ns.values() if n['z']==min(p['z'] for p in ns.values())]
        elif label.startswith('除') and label.endswith(' 外的所有节点'):
            names=label[1:-len(' 外的所有节点')].removeprefix('节点 ').split('、')
            excluded={name.strip() if name.strip() in ns else aliases[name.strip()] for name in names}
            selected=[n for nid,n in ns.items() if nid not in excluded]
        else:
            names=label[3:] if label.startswith('节点 ') else label
            selected=[ns[name.strip()] if name.strip() in ns else ns[aliases[name.strip()]] for name in names.split('、')]
        for n in selected:n['restraints']=decode_support(kind,spatial)
    return graph


def decode_support(text,spatial):
    baseline=[False]*6 if spatial else [False,True,False,True,False,True]
    explicit=re.search(r'(约束 [urxyz、]+|不约束任何自由度)，(放开 [urxyz、]+|无开放自由度)',text)
    if explicit:
        on=re.findall(r'[ur][xyz]',explicit[1]);off=re.findall(r'[ur][xyz]',explicit[2])
        assert set(on).isdisjoint(off) and sorted(on+off)==sorted(DOFS),('Incomplete support DOFs',text)
        return [d in on for d in DOFS]
    if text in ['固定','固定支座']:return [True]*6
    if text in ['铰接','铰支座']:return [True,True,True,False,False,False] if spatial else [True,True,True,True,False,True]
    if text in ['竖向滑动','竖向滑动支座']:return [False,True,True,True,False,True]
    if text=='自由':return baseline
    match=re.search(r'约束 (.*?)(?:，|$)',text);assert match,('Unknown restraint',text)
    return [d in match[1].split('、') for d in DOFS]


def orientation_check(actual,expected):
    """Compare stiffness tensors, allowing physically immaterial local axes."""
    def tensor(model,e):
        ns={n['id']:n for n in model['nodes']};a,b=[ns[n] for n in e['nodes']]
        unit=lambda v:[x/math.sqrt(sum(t*t for t in v)) for x in v]
        cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
        x=unit([b[k]-a[k] for k in 'xyz'])
        if model.get('coordinate_system',expected['coordinate_system'])['dimension']=='2d':y=[0,1,0]
        else:
            reference=model.get('metadata',{}).get('elementReferenceVectors',{}).get(e['id'],[1,0,0] if abs(x[2])>.9 else [0,0,1])
            y=unit(cross(reference,x))
        z=cross(x,y);angle=math.radians(e.get('rotation_angle',0));c,s=math.cos(angle),math.sin(angle)
        y,z=([c*a+s*b for a,b in zip(y,z)],[-s*a+c*b for a,b in zip(y,z)])
        p=next(sec['properties'] for sec in model['sections'] if sec['id']==e['section'])
        return [p['Iy']*y[i]*y[j]+p['Iz']*z[i]*z[j] for i in range(3) for j in range(3)]
    es={e['id']:e for e in actual['elements']}
    for e in expected['elements']:
        if e['type'] not in ['beam','column']:continue
        a,b=tensor(actual,es[e['id']]),tensor(expected,e);scale=max(map(abs,b))
        assert max(abs(x-y) for x,y in zip(a,b))<=scale*1e-12,(e['id'],'Section stiffness orientation')


def rebuild_geometry(folder,role,fact,expected,text,case,ref):
    low=case['level'] in ['L1','L2'];spatial=expected['coordinate_system']['dimension']=='3d'
    if fact['form']=='drawing':
        path=folder if low else folder/role
        from .drawings import drawing_scale
        geometry_pages(expected,path,case['id'] if low else case['id']+' '+{'structure':'结构','primary':'主体','upper':'上部梁'}[role],{r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if role=='upper' else None,audit=True,visible=fact['visible'],language=case.get('language','zh'),scale_hint=min(drawing_scale(m)[0] for m in models(ref).values()))
        try:graph=graphic_graph(path,text)
        except AssertionError as e:
            if 'Oblique projections require' not in str(e):raise
            from .drawing_reader import reconstruct
            # All marks are retained for nonplanar exceptional projections.
            assert all(v is None for v in fact['visible'].values())
            (path/'engineering-brief.md').write_text(text)
            graph=reconstruct(path);graph['namedNodes']={n['id']:n['id'] for n in graph['nodes']};graph['namedElements']={e['id']:e['id'] for e in graph['elements']}
        nmap,emap=geometry_check(graph,expected,fact['numbering'],low)
        # Public unnamed geometry may use arbitrary internal names. The map
        # below is only a physical comparison correspondence, never a label source.
        for n in graph['nodes']:n['id']=nmap[n['id']]
        for e in graph['elements']:e.update(id=emap[e['id']],nodes=[nmap[n] for n in e['nodes']])
        if 'supports' in graph:graph['supports']={nmap[k]:v for k,v in graph['supports'].items()}
        # The final printed scoped text supplies additional restraints, and the images supply the standard symbols.
        graph.setdefault('supports',{});graph['schedule']=True
    elif fact['form']=='prose':
        graph=expand_geometry(fact['regular']);nmap,emap=geometry_check(graph,expected,fact['numbering'],low)
        for n in graph['nodes']:n['id']=nmap[n['id']]
        for e in graph['elements']:e.update(id=emap[e['id']],nodes=[nmap[n] for n in e['nodes']])
        graph=constraints_from_prose(graph,text,spatial);graph.update(supports={},schedule=True,dimensionChains={})
        if '以下构件的 i 端与默认方向相反' in text:exceptions=set(resolve_locations(re.search('以下构件的 i 端与默认方向相反：(.*?)。',text)[1],graph,'elements'))
        else:exceptions=set()
        for e in graph['elements']:
            ns={n['id']:n for n in graph['nodes']};order='xyz' if e['type']=='beam' else 'zxy';e['nodes'].sort(key=lambda n:tuple(ns[n][k] for k in order))
            if e['id'] in exceptions:e['nodes'].reverse()
    else:
        with (folder/'nodes.csv').open(newline='') as f:ns=[{'id':r['编号'],**{k:float(r[k.upper()+' (m)']) for k in 'xyz'},'restraints':decode_support(r['支座'],spatial)} for r in csv.DictReader(f) if '所属' not in r or r['所属']=={'structure':'主体','primary':'主体','upper':'上部'}[role]]
        with (folder/'members.csv').open(newline='') as f:es=[{'id':r['编号'].replace('悬挑','overhang'),'nodes':[r['i 节点'],r['j 节点']],'type':{'梁':'beam','柱':'column','桁架杆':'truss','斜撑':'brace'}[r['类型']]} for r in csv.DictReader(f) if '所属' not in r or r['所属']=={'structure':'主体','primary':'主体','upper':'上部'}[role]]
        graph={'nodes':ns,'elements':es,'supports':{},'schedule':True,'dimensionChains':{}};geometry_check(graph,expected,{},True)
    # Read the printed property sentences against the independently rebuilt graph.
    (folder/'engineering-brief.md').write_text(text)
    got=specifications(folder,spatial,folder,drawing=graph)
    for field in ['nodes','elements','materials','sections']:
        actual={x['id']:x for x in got[field]};wanted={x['id']:x for x in expected[field]}
        if field in ['materials','sections']:
            used={e['material' if field=='materials' else 'section'] for e in expected['elements']};wanted={k:v for k,v in wanted.items() if k in used}
        assert actual.keys()==wanted.keys(),field
        keys={'nodes':['x','y','z','restraints'],'elements':['nodes','type','material','section'],'materials':['E','G','nu','rho'],'sections':['shape','properties']}[field]
        for ident,row in wanted.items():
            for key in keys:
                if key in row:compare(actual[ident].get(key),row[key],case['id']+'/'+role+'/'+ident+'/'+key)
            if field=='elements':
                compare(actual[ident].get('releases',{}),row.get('releases',{}))
    compare(got['analysis_control'],expected['analysis_control']);orientation_check(got,expected)
    # Direction exception arrows must survive even when an element label is omitted.
    if fact['form']=='drawing':
        from .drawings import views
        arrow_count=sum(1 for p in path.glob('drawing-*.svg') for e in ET.parse(p).getroot() if e.tag.endswith('}polygon') and e.get('fill')==INK)
        assert bool(arrow_count)==any(not forward(e,{n['id']:n for n in expected['nodes']}) for e in expected['elements'])
    return got


def physical_model(actual,expected,label):
    for field,keys in [('nodes',['x','y','z','restraints']),('elements',['nodes','type','material','section']),('materials',['E','G','nu','rho']),('sections',['shape','properties'])]:
        aa={x['id']:x for x in actual[field]};bb={x['id']:x for x in expected[field]}
        if field in ['materials','sections']:
            used={e['material' if field=='materials' else 'section'] for e in expected['elements']};bb={k:v for k,v in bb.items() if k in used}
        assert set(bb)<=set(aa),(label,field)
        if field in ['nodes','elements']:assert aa.keys()==bb.keys(),(label,field)
        for ident,row in bb.items():
            for key in keys:
                if key in row:compare(aa[ident].get(key),row[key],label+'/'+ident+'/'+key)
            if field=='nodes':compare(aa[ident].get('mass',0),row.get('mass',0),label+'/'+ident+'/mass')
            if field=='elements':
                compare(aa[ident].get('releases',{}),row.get('releases',{}))
    from .literal_inputs import normalized_loads
    compare(normalized_loads(actual['load_cases']),normalized_loads(expected['load_cases']),label+'/load_cases')
    for key in ['analysis_control','load_combinations']:compare(actual[key],expected[key],label+'/'+key)
    orientation_check(actual,expected)


def live_total(base,model,project):
    if project:return sum((z['endX']-z['startX'])*z['widthM']*z['Q'] for z in base['zones'])
    from .analyses import areas
    return sum(a*z['Q'] for a,z in zip(areas(model,base),base['zones']))


def revised_rules(text,ordinal,base,previous):
    rule=deepcopy(base if ordinal in [1,4] else previous)
    if ordinal==2:
        match=re.search(r'X = ([\d.e+\-]+) m，西区与东区面压之比为 ([\d.e+\-]+)，活荷载总量仍为 ([\d.e+\-]+) kN',text);assert match
        rule['liveRevision']=dict(zip(['splitX','westEastPressureRatio','totalLiveKN'],map(float,match.groups())))
    if ordinal==3:
        weight=float(re.search(r'增加设备恒载 ([\d.e+\-]+) kN',text)[1]);target=re.search(r'距 X = ([\d.e+\-]+) m 最近',text)
        rule['addedEquipment']={'weightKN':weight,'case':'D',**({'positionX':float(target[1])} if target else {'upperJoint':'U1-2'})}
    if ordinal==4:rule['addedEquipment']=deepcopy(previous['addedEquipment'])
    return rule


def parameters_check(ref,text,folder):
    if not ref.get('parameters'):return
    from .rewrite import parameter_notes
    params=deepcopy(ref['parameters']);motion=params.pop('groundMotion',None)
    if motion is not None:
        params['groundMotionFile']='excitation.csv'
        with (folder/'excitation.csv').open(newline='') as f:rows=list(csv.DictReader(f))
        values=[list(r.values()) for r in rows];compare([float(v[1]) for v in values],motion,'Ground motion')
        compare([float(v[0]) for v in values],[i*params['timeStep'] for i in range(len(motion))],'Time steps')
    if ref.get('massRule'):params.pop('direction',None)
    assert parameter_notes(params).strip() in text,'Unspecified analysis parameters'


def audit_packets(source,edition,output,model_sink=None):
    source,edition,output=map(Path,[source,edition,output]);output.mkdir(parents=True,exist_ok=True);manifest=read(edition/'manifest.json');records=[];counts=Counter();proof={}
    def emit(case,turn,label,actual,expected,ref):
        if model_sink:model_sink(case,turn,label,actual,expected,ref)
    def emit_project(case,turn,ref,truth,actual,rebuilt):
        if not model_sink:return
        from .mechanics import selected_models,combine_rigid
        public_ref={'integration':ref['integration'],'primaryTemplate':rebuilt['primary'],'upperTemplate':rebuilt['upper']}
        if ref['integration']=='rigid':public_ref['combinedTemplate']=combine_rigid(rebuilt['primary'],rebuilt['upper'],interface)[0]
        expected=selected_models(ref,truth)
        for role,model in selected_models(public_ref,actual).items():emit(case,turn,truth['id']+'/'+role,model,expected[role],ref)
    for row in manifest['files']:assert hashlib.sha256((edition/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    for case in manifest['cases']:
        record={'caseId':case['id'],'passed':False};records.append(record)
        try:
            first=case['turns'][0];ref=read(source/first['private']);low=case['level'] in ['L1','L2'];rebuilt={}
            with tempfile.TemporaryDirectory() as temp:
                folder=Path(temp);(folder/'task.json').write_text(json.dumps(prepare_task(read(source/first['public']/'task.json'),case),ensure_ascii=False))
                src=source/first['public']
                if (src/'engineering-brief.md').exists():(folder/'engineering-brief.md').write_bytes((src/'engineering-brief.md').read_bytes())
                facts,canonical=initial(folder,case,ref,source)
                from .rewrite import localize_packet
                from .languages import recover_text
                originals={p.relative_to(folder):p.read_text() for p in folder.rglob('*') if p.suffix in ['.md','.csv']}
                localize_packet(folder,case.get('language','zh'))
                for key in ['title','instruction','interactionRule','loadInput','authoringBasis']:
                    assert read(folder/'task.json').get(key)==read(edition/first['public']/'task.json').get(key),('Task rendering',case['id'],key)
                # Byte-bind every public engineering carrier before using its facts.
                for p in folder.rglob('*'):
                    if p.is_file() and p.name!='task.json':assert p.read_bytes()==(edition/first['public']/p.relative_to(folder)).read_bytes(),('Public fact binding',case['id'],p.name)
                for name,text in originals.items():
                    recovered=recover_text(text,(folder/name).read_text(),name.suffix) if case.get('language')=='en' else (folder/name).read_text()
                    assert recovered==text,('Bilingual text roundtrip',case['id'],name)
                    (folder/name).write_text(recovered)
                    counts['textRenderings']+=1
                public_text=(folder/'engineering-brief.md').read_text()
                from .scope_audit import check_scope,scoped_text,internal_names
                scope=check_scope(public_text,models(ref));record['scope']=scope
                assert scope['passed'],('Literal public scope',scope['hits'])
                record['forms']={k:v['form'] for k,v in facts.items()}
                expected_models=deepcopy(models(ref))
                if not low:
                    for m in expected_models.values():
                        for n in m['nodes']:n.pop('mass',None)
                for role,expected in expected_models.items():
                    role_folder=folder/('audit-'+role);role_folder.mkdir()
                    for p in folder.glob('*.csv'):(role_folder/p.name).write_bytes(p.read_bytes())
                    got=rebuild_geometry(role_folder,role,facts[role],expected,internal_names(scoped_text(public_text,role),expected),case,ref);proof[case['id']+'/'+role]=got.pop('dimensionChains');counts['models']+=1
                    if facts[role]['form']=='drawing':
                        graphic_folder=role_folder if low else role_folder/role;printed=edition/first['public'] if low else edition/first['public']/role
                        for png in graphic_folder.glob('drawing-*.png'):assert png.read_bytes()==(printed/png.name).read_bytes(),('Audit primitive/PNG binding',case['id'],png.name)
                    for key in ['nodes','elements']:got[key].sort(key=lambda n:next(i for i,x in enumerate(expected[key]) if x['id']==n['id']))
                    from .literal_inputs import combinations
                    printed_combinations=combinations(public_text)
                    compare({c['id']:c['factors'] for c in printed_combinations},{c['id']:c['factors'] for c in expected['load_combinations']},'Printed combinations')
                    model={**deepcopy(expected),**got,'load_cases':[],'load_combinations':printed_combinations};rebuilt[role]=model
                    from .literal_inputs import field_values
                    record.setdefault('literalFields',{})[role]=field_values(model)
                if low:
                    for n in rebuilt['structure']['nodes']:
                        original=next(x for x in ref['model']['nodes'] if x['id']==n['id']);compare(n.get('mass',0),original.get('mass',0))
                    grouped=loads(internal_names(public_text,rebuilt['structure']),rebuilt['structure'])
                    assert {c['id'] for c in grouped}=={c['id'] for c in ref['model']['load_cases']}
                    for a in grouped:
                        b=next(c for c in ref['model']['load_cases'] if c['id']==a['id'])
                        clean=lambda ls:sorted([{k:v for k,v in l.items() if k!='id' and not (k in ['fx','fy','fz','mx','my','mz','wx','wy','wz'] and v==0)} for l in ls],key=lambda l:json.dumps(l,sort_keys=True))
                        compare(clean(a['loads']),clean(b['loads']),'Expanded grouped loads')
                    rebuilt['structure']['load_cases']=grouped
                    emit(case,first,'structure',rebuilt['structure'],ref['model'],ref)
                    record['literalFields']['structure']=field_values(rebuilt['structure'])
                    counts['loadStates']+=1
                else:
                    from .analyses import load_model,mass_model
                    rules=zones(public_text,ref['kind']=='project');expected_rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules']
                    for k,v in rules.items():compare(expected_rules[k],v,case['id']+'/load-rule/'+k)
                    if ref['kind']=='analysis':
                        for scenario in ref['scenarios']:
                            current=deepcopy(rules)
                            if scenario['id']=='relocated':
                                match=re.search(r'方案 relocated（答题卡中的方案名）只调整 Q：以 X = (.*?) m 为界，西、东面压之比为 (.*?)，活荷载总量仍为 (.*?) kN',public_text);assert match
                                current['liveRevision']=dict(zip(['splitX','westEastPressureRatio','totalLiveKN'],map(float,match.groups())))
                                exact=live_total(rules,rebuilt['structure'],False);compare(current['liveRevision']['totalLiveKN'],exact);current['liveRevision']['totalLiveKN']=exact
                            actual=load_model(rebuilt['structure'],current);compare(actual['load_cases'],scenario['model']['load_cases']);counts['loadStates']+=1
                            emit(case,first,scenario['id'],actual,scenario['model'],ref)
                    elif ref['kind'] in ['modal','transient']:
                        fraction=float(re.search(r'质量由 D \+ (.*?)×Q',public_text)[1]);actual,_=mass_model(rebuilt['structure'],rules,fraction);compare(actual['load_cases'],ref['model']['load_cases'])
                        for a,b in zip(actual['nodes'],ref['model']['nodes']):compare(a.get('mass',0),b.get('mass',0))
                        emit(case,first,'structure',actual,ref['model'],ref)
                        counts['massStates']+=1
                    else:
                        interface=[{'upperSupport':a,'primaryJoint':b} for a,b in re.findall(r'(S[0-3]) 对应 ([A-Za-z0-9_-]+)',public_text)]
                        compare(interface,ref['interface'],'Printed interface pairs')
                        with (folder/'design-options.csv').open(newline='') as f:
                            catalog=[{'id':r['方案'],'widthFactor':float(r['宽度系数']),'depthFactor':float(r['高度系数'])} for r in csv.DictReader(f)]
                        compare(catalog,ref['catalog'],'Printed design catalog')
                        from .mechanics import project,rigid_project
                        calc=rigid_project if ref['integration']=='rigid' else project
                        for truth in ref['truths']:
                            a=calc(rebuilt['primary'],rebuilt['upper'],interface,rules,truth['choice']);b=calc(expected_models['primary'],expected_models['upper'],ref['interface'],expected_rules,truth['choice'])
                            for key in ['primarySections','upperSections','combinedSections','primaryLoadCases','upperLoadCases','combinedLoadCases']:
                                if key in a:
                                    if key.endswith('Sections'):
                                        for aa in a[key]:
                                            bb=next(x for x in b[key] if x['id']==aa['id']);compare(aa['shape'],bb['shape']);compare(aa['properties'],bb['properties'])
                                    else:compare(a[key],b[key],case['id']+'/'+truth['id']+'/'+key)
                            counts['designLoadStates']+=1
                            emit_project(case,first,ref,truth,a,rebuilt)
                previous=ref;state=rebuilt.get('structure');history={'t1':deepcopy(state)};prior_rules=rules if not low else None
                parameters_check(ref,public_text,edition/first['public'])
                for turn in case['turns']:
                    assert (source/turn['private']).read_bytes()==(edition/turn['private']).read_bytes();counts['privateFiles']+=1
                    task=read(edition/turn['public']/'task.json');old_task=read(source/turn['public']/'task.json')
                    for k,v in old_task.items():
                        if k not in ['title','instruction','attachments','interactionRule','loadInput','authoringBasis']:assert task[k]==v,(case['id'],turn['id'],k)
                    assert task['attachments']==sorted(p.relative_to(edition/turn['public']).as_posix() for p in (edition/turn['public']).rglob('*') if p.is_file() and p.name!='task.json');counts['taskContracts']+=1
                    if turn['id']=='t1':continue
                    current=read(source/turn['private']);revision_folder=folder/turn['id'];revision_folder.mkdir();(revision_folder/'task.json').write_text(json.dumps(prepare_task(read(source/turn['public']/'task.json'),case),ensure_ascii=False));revision(revision_folder,case,current,source/turn['public'],previous)
                    originals={p.name:p.read_text() for p in revision_folder.iterdir() if p.suffix in ['.md','.csv']}
                    localize_packet(revision_folder,case.get('language','zh'))
                    for key in ['title','instruction','interactionRule','loadInput','authoringBasis']:
                        assert read(revision_folder/'task.json').get(key)==task.get(key),('Task rendering',case['id'],turn['id'],key)
                    for p in revision_folder.iterdir():
                        if p.is_file() and p.name!='task.json':assert p.read_bytes()==(edition/turn['public']/p.name).read_bytes(),('Revision binding',case['id'],turn['id'])
                    for name,text in originals.items():
                        recovered=recover_text(text,(revision_folder/name).read_text(),Path(name).suffix) if case.get('language')=='en' else (revision_folder/name).read_text()
                        assert recovered==text,('Bilingual revision roundtrip',case['id'],turn['id'],name)
                        (revision_folder/name).write_text(recovered);counts['textRenderings']+=1
                    # The reconstructed instruction is the same printed revision text.
                    task['instruction']=(revision_folder/'engineering-revision.md').read_text().strip()
                    (revision_folder/'task.json').write_text(json.dumps(task,ensure_ascii=False))
                    if low:
                        from .literal_inputs import apply_revision
                        state=apply_revision(state,internal_names(task['instruction'],state),history)
                        physical_model(state,current['model'],case['id']+'/'+turn['id'])
                        emit(case,turn,'structure',state,current['model'],current)
                        history[turn['id']]=deepcopy(state)
                        record.setdefault('revisionLiteralFields',{})[turn['id']]=field_values(state)
                    else:
                        from .audit import revision_check
                        base=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules'];new=current['scenarios'][0]['loadRules'] if current['kind']=='analysis' else current['loadRules'];revision_check(revision_folder,new,base)
                        current_rules=revised_rules(task['instruction'],int(turn['id'][1:]),rules,prior_rules)
                        if current_rules.get('liveRevision'):
                            exact=live_total(rules,rebuilt.get('structure'),ref['kind']=='project');compare(current_rules['liveRevision']['totalLiveKN'],exact);current_rules['liveRevision']['totalLiveKN']=exact
                        for key,value in current_rules.items():compare(new[key],value,case['id']+'/'+turn['id']+'/'+key)
                        if current['kind']=='analysis':
                            from .analyses import load_model
                            got=load_model(rebuilt['structure'],current_rules);physical_model(got,current['scenarios'][0]['model'],case['id']+'/'+turn['id'])
                            emit(case,turn,current['scenarios'][0]['id'],got,current['scenarios'][0]['model'],current)
                        elif current['kind'] in ['modal','transient']:
                            from .analyses import mass_model
                            got,_=mass_model(rebuilt['structure'],current_rules,current['massRule']['fractionQ']);physical_model(got,current['model'],case['id']+'/'+turn['id'])
                            emit(case,turn,'structure',got,current['model'],current)
                        else:
                            for truth in current['truths']:
                                a=calc(rebuilt['primary'],rebuilt['upper'],interface,current_rules,truth['choice']);b=calc(expected_models['primary'],expected_models['upper'],current['interface'],new,truth['choice'])
                                for key in ['primaryLoadCases','upperLoadCases','combinedLoadCases']:
                                    if key in a:compare(a[key],b[key],case['id']+'/'+turn['id']+'/'+truth['id']+'/'+key)
                                counts['designLoadStates']+=1
                                emit_project(case,turn,current,truth,a,rebuilt)
                        prior_rules=current_rules
                    compare(current.get('parameters'),previous.get('parameters'),'Unchanged analysis parameters')

                    previous=current;counts['revisionStates']+=1
            record['passed']=True
        except Exception as error:
            import traceback
            traceback.print_exc();record['error']=repr(error)
        print(json.dumps({k:v for k,v in record.items() if k not in ['literalFields','revisionLiteralFields']},ensure_ascii=False),flush=True)
    result={'cases':len(records),'passed':sum(r['passed'] for r in records),'checks':dict(counts),'publicFiles':public_check(edition),'rows':records,'scope':'Public carrier bytes bound to regenerated prose facts/visible PNG primitives; regular geometry and numbering independently expanded, CSV and printed properties read; all turns checked. Relative tolerance 1e-12. No solver/SUT/model execution.'}
    (output/'roundtrip.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(output/'dimension-chains.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--edition',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=audit_packets(a.source,a.edition,a.output);print(json.dumps({k:v for k,v in r.items() if k!='rows'}));raise SystemExit(r['passed']!=r['cases'])
