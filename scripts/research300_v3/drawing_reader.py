"""Read visible SVG marks; no model, coordinate table or hidden data attributes."""
from collections import defaultdict
from decimal import Decimal
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .drawings import INK,NODE,DIM,MARK,SUPPORT,DOFS

def scalar(text):return float(text)

def point(el):return tuple(float(el.get(k)) for k in ['cx','cy'])
def endpoints(el):return tuple(tuple(float(el.get(k+str(i))) for k in ['x','y']) for i in [1,2])
def near(a,b):return math.dist(a,b)<.001

def published_text(folder):
    folder=Path(folder);path=folder/'engineering-brief.md'
    if not path.exists():path=folder.parent/'engineering-brief.md'
    text=path.read_text() if path.exists() else ''
    if folder.name in ['primary','upper']:
        role={'primary':'主体','upper':'上部梁'}[folder.name]
        text='\n\n'.join(re.findall(r'^### '+role+r'\n(.*?)(?=^##|\Z)',text,re.M|re.S))
    return text


def classify(elements,nodes,text):
    kinds={'梁':'beam','柱':'column','桁架杆':'truss','斜撑':'brace'}
    single=re.search('所有杆件均为(梁|柱|桁架杆|斜撑)。',text)
    for e in elements.values():
        a,b=[nodes[n] for n in e['nodes']];vertical=all(a[k]==b[k] for k in 'xy');horizontal=a['z']==b['z']
        if single:kind=kinds[single[1]]
        elif '竖直杆件为柱，其余杆件为梁。' in text:kind='column' if vertical else 'beam'
        elif '连接上下层的杆件为柱，同层杆件为梁。' in text:kind='beam' if horizontal else 'column'
        elif '水平杆件为梁，其余杆件为桁架杆。' in text:kind='beam' if horizontal else 'truss'
        elif '从最低标高起的竖杆为柱，其余杆件为桁架杆。' in text:kind='column' if vertical and min(a['z'],b['z'])==min(n['z'] for n in nodes.values()) else 'truss'
        else:
            assert '水平杆件为梁，竖直杆件为柱，其余斜杆为桁架杆。' in text
            kind='beam' if horizontal else 'column' if vertical else 'truss'
        e['type']=kind


def reconstruct(folder,text_folder=None):
    nodes={};elements={};proof={};supports={};aliases={};planes=[];shared=defaultdict(lambda:[set(),set()]);releases=defaultdict(dict);arrows={};prose=published_text(text_folder or folder)
    for path in sorted(Path(folder).glob('drawing-*.svg')):
        root=ET.parse(path).getroot();els=list(root)
        assert all(not any(k.startswith('data-') for k in e.attrib) for e in els)
        lines=[e for e in els if e.tag.endswith('}line')];texts=[e for e in els if e.tag.endswith('}text')]
        from .languages import chinese_drawing_text
        for t in texts:t.text=chinese_drawing_text(t.text)
        dots=[e for e in els if e.tag.endswith('}circle') and e.get('fill')==NODE]
        points=[point(e) for e in dots];assert len(points)==len(set(points))
        caption=next(t.text for t in texts if t.get('fill')==INK)
        plane=next((t.text for t in texts if t.get('x')=='45' and t.get('y')=='105'),'')
        hx,vy=('x','y') if '平面' in caption else ('y','z') if '侧立面' in caption or plane.startswith('X = ') else ('x','z')
        fixed_key=next(k for k in 'xyz' if k not in [hx,vy]);fixed_value=None
        match=re.search(r'[XYZ] = ([+\-0-9.e]+)(?:~[+\-0-9.e]+)? m',plane)
        if match:fixed_value=float(match[1])
        mapping={};chains={}
        for axis,horizontal in [(hx,True),(vy,False)]:
            origin=next(t.text.split()[-1].replace('±','') for t in texts if t.text.startswith('标高 ')) if axis=='z' else next(t.text.split('=')[1].split()[0] for t in texts if t.text.startswith(axis.upper()+' = '))
            edges=[]
            for line in lines:
                if line.get('stroke')!=DIM or line.get('stroke-width')!='1':continue
                a,b=endpoints(line)
                if horizontal:
                    if a[1]!=b[1] or a[1]<=max(p[1] for p in points)+70:continue
                    candidates=[t for t in texts if t.get('fill')==DIM and re.fullmatch(r'[+\-0-9.e]+',t.text) and abs(float(t.get('y'))-(a[1]-10))<.001]
                    mid=(a[0]+b[0])/2
                    candidates=[t for t in candidates if abs(float(t.get('x'))+len(t.text)*28*.602/2-mid)<3]
                    if len(candidates)!=1:raise ValueError(('Ambiguous horizontal dimension',path,a,b))
                    edges.append((a[0],b[0],Decimal(candidates[0].text)))
                else:
                    if a[0]!=b[0] or a[0]>min(p[0] for p in points)-70:continue
                    if not all(any(z.get('stroke')==DIM and z.get('stroke-width')=='2' and near(endpoints(z)[0],(p[0]-6,p[1]+5)) and near(endpoints(z)[1],(p[0]+6,p[1]-5)) for z in lines) for p in [a,b]):continue
                    mid=(a[1]+b[1])/2
                    candidates=[t for t in texts if t.get('fill')==DIM and re.fullmatch(r'[+\-0-9.e]+',t.text) and abs(float(t.get('y'))-(mid+10))<.001 and float(t.get('x'))<a[0]]
                    candidates=sorted(candidates,key=lambda t:abs(float(t.get('x'))+len(t.text)*28*.602+12-a[0]))
                    assert candidates,(path,a,b)
                    edges.append((a[1],b[1],Decimal(candidates[0].text)))
            values=sorted({p[0 if horizontal else 1] for p in points},reverse=not horizontal)
            values=sorted(set(values)|{v for a,b,_ in edges for v in [a,b]},reverse=not horizontal)
            coords={values[0]:Decimal(origin)};history={values[0]:[origin]}
            for a,b,delta in sorted(edges,key=lambda e:e[0],reverse=not horizontal):
                a=min(values,key=lambda v:abs(v-a));b=min(values,key=lambda v:abs(v-b))
                assert a in coords and b not in coords,(path,axis,coords,edges)
                coords[b]=coords[a]+delta;history[b]=history[a]+[str(delta)]
            assert len(coords)==len(values),(path,axis,values,coords)
            mapping[axis]=coords;chains[axis]=history
        labels={}
        for text in texts:
            if text.get('fill')!=NODE:continue
            # Labels attach through a visible leader, whose endpoint is inside
            # the printed text. Its other endpoint is the marked joint.
            x,y=float(text.get('x')),float(text.get('y'));width=len(text.text)*28*.6021
            leaders=[z for z in lines if z.get('stroke')==NODE and abs(endpoints(z)[1][1]-(y-14))<.001 and x-.1<=endpoints(z)[1][0]<=x+width+.2]
            assert len(leaders)==1,(path,text.text)
            p=endpoints(leaders[0])[0];assert any(near(p,q) for q in points)
            nid,*alias=text.text.split('/');labels[p]=nid
            if alias:aliases[nid]=alias[0]
            coords={k:float(mapping[k][p[j]]) for j,k in enumerate([hx,vy])}
            if fixed_value is not None:coords[fixed_key]=fixed_value
            old=nodes.setdefault(nid,{'id':nid})
            for k,v in coords.items():
                if k in old:assert math.isclose(old[k],v,abs_tol=1e-10,rel_tol=0),(text.text,k,old[k],v)
                old[k]=v
            proof.setdefault(nid,{})[path.name]={k:chains[k][p[j]] for j,k in enumerate([hx,vy])}
        if fixed_value is not None:planes.append((path.name,fixed_key,list(labels.values())))
        shared_match=re.search(r'(\d+)~\d+ 层平面',caption)
        if shared_match:shared[int(shared_match[1])][0].update(labels.values())
        struct=[endpoints(z) for z in lines if z.get('stroke')==INK and z.get('stroke-width')=='3']
        for text in texts:
            if text.get('fill')!=MARK:continue
            x,y=float(text.get('x')),float(text.get('y'));width=len(text.text)*28*.6021
            leaders=[z for z in lines if z.get('stroke')==MARK and abs(endpoints(z)[1][1]-(y-14))<.001 and x-.1<=endpoints(z)[1][0]<=x+width+.2]
            assert len(leaders)==1,(path,text.text)
            anchor=endpoints(leaders[0])[0]
            matches=[(a,b) for a,b in struct if any(near(anchor,(a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)) for t in [.37,.63])]
            assert len(matches)==1,(path,text.text,matches)
            a,b=matches[0]
            polys=[z for z in els if z.tag.endswith('}polygon') and z.get('fill')==INK]
            tips=[tuple(map(float,z.get('points').split()[0].split(','))) for z in polys]
            directed=any(near(t,(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)) or near(t,(a[0]*.6+b[0]*.4,a[1]*.6+b[1]*.4)) for t in tips)
            if directed and not any(near(t,(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)) for t in tips):a,b=b,a
            pair=[labels[min(labels,key=lambda p:math.dist(p,q))] for q in [a,b]]
            if directed:
                if text.text in arrows:assert arrows[text.text]==pair
                arrows[text.text]=pair
            if text.text in elements:assert sorted(elements[text.text]['nodes'])==sorted(pair)
            elements[text.text]={'id':text.text,'nodes':pair}
            if shared_match:shared[int(shared_match[1])][1].add(text.text)
            length=math.dist(a,b);ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            for end,p,sign in [('i',a,1),('j',b,-1)]:
                if any(z.tag.endswith('}circle') and z.get('stroke')==INK and z.get('r')=='5' and near(point(z),(p[0]+sign*ux*12,p[1]+sign*uy*12)) for z in els):releases[text.text][pair[0 if end=='i' else 1]]=True
        for p,nid in labels.items():
            fixed_lines=[z for z in lines if z.get('stroke')==SUPPORT and z.get('stroke-width')=='4' and near(endpoints(z)[0],(p[0]-17,p[1]+8))]
            triangles=[z for z in els if z.tag.endswith('}polygon') and z.get('stroke')==SUPPORT and near(tuple(map(float,z.get('points').split()[0].split(','))),(p[0],p[1]+6))]
            kind='fixed' if fixed_lines else None
            if triangles:
                circles=[z for z in els if z.tag.endswith('}circle') and z.get('stroke')==SUPPORT and near(point(z),(p[0]-8,p[1]+34))]
                kind='roller' if circles else 'pin'
            if kind:
                if nid in supports:assert supports[nid]==kind
                supports[nid]=kind
    def shifted(ident,delta):
        prefix,digits=re.fullmatch(r'([^0-9]*)([0-9]+)',ident).groups()
        return prefix+str(int(digits)+delta).zfill(len(digits))
    for start,end,nd,ed in re.findall(r'(\d+)~(\d+) 层共用平面图，图中标注第 \d+ 层编号；每升一层，节点编号增加 (\d+)，构件编号增加 (\d+)',prose):
        start,end,nd,ed=map(int,[start,end,nd,ed]);base_nodes,base_elements=shared[start]
        assert base_nodes and base_elements,'Shared plan has no visible base marks'
        for step in range(1,end-start+1):
            mapping={n:shifted(n,nd*step) for n in base_nodes}
            anchors=sorted(target for target in mapping.values() if target in nodes and any('z' in p for p in proof[target].values()))
            assert anchors,'Shared plan needs a dimensioned elevation anchor'
            anchor=anchors[0];elevation=nodes[anchor]['z'];chain=next(p['z'] for p in proof[anchor].values() if 'z' in p)
            for base,target in mapping.items():
                copied={'id':target,'x':nodes[base]['x'],'y':nodes[base]['y'],'z':elevation}
                old=nodes.setdefault(target,copied)
                for k in 'xyz':assert math.isclose(old[k],copied[k],rel_tol=1e-12,abs_tol=1e-12),(target,k)
                proof.setdefault(target,{})['shared-plan']={'x':next(p['x'] for p in proof[base].values() if 'x' in p),'y':next(p['y'] for p in proof[base].values() if 'y' in p),'z':chain}
                if base in supports:supports[target]=supports[base]
            for base in sorted(base_elements):
                target=shifted(base,ed*step);copied={'id':target,'nodes':[mapping[n] for n in elements[base]['nodes']]}
                if target in elements:assert sorted(elements[target]['nodes'])==sorted(copied['nodes'])
                elements[target]=copied
                if base in arrows:
                    direction=[mapping[n] for n in arrows[base]]
                    if target in arrows:assert arrows[target]==direction
                    arrows[target]=direction
                if base in releases:releases[target]={mapping[n]:v for n,v in releases[base].items()}
    # A floor-plan joint inherits the elevation of its plane from a joint
    # identified on both that plan and a dimensioned elevation. This also
    # certifies observation joints lying between columns on a floor beam.
    for sheet,axis,ids in planes:
        anchors=[nid for nid in ids if any(axis in p for p in proof[nid].values())]
        if not anchors:continue
        anchor=anchors[0];chain=next(p[axis] for p in proof[anchor].values() if axis in p)
        for nid in ids:
            if not any(axis in p for p in proof[nid].values()):proof[nid][sheet][axis]=['same '+axis.upper()+' plane as '+anchor,*chain]
    assert all(set('xyz')<=set(n) for n in nodes.values()),'Unresolved 3D coordinates'
    classify(elements,nodes,prose)
    assert 'i 端' in prose,'Missing endpoint convention'
    for eid,e in elements.items():
        order='xyz' if e['type']=='beam' else 'zxy'
        pair=sorted(e['nodes'],key=lambda n:tuple(nodes[n][k] for k in order))
        if eid in arrows:
            assert arrows[eid]==pair[::-1],(eid,'Unnecessary or inconsistent direction arrow')
            pair=arrows[eid]
        e['nodes']=pair
    releases={eid:{('i' if n==elements[eid]['nodes'][0] else 'j'):v for n,v in ends.items()} for eid,ends in releases.items()}
    return {'nodes':list(nodes.values()),'elements':list(elements.values()),'supports':supports,'dimensionChains':proof,'interfaces':aliases,'graphicReleases':releases}



def resolve_locations(text,model,field='nodes'):
    """Read an ID/position list without splitting coordinate commas inside a position."""
    from .presentation import location,member_location
    nodes={n['id']:n for n in model['nodes']};aliases={}
    for row in model[field]:
        aliases[row['id']]=row['id']
        if field=='nodes':aliases[location(row,model)]=row['id']
        else:
            for pair in [row['nodes'],row['nodes'][::-1]]:aliases[member_location({**row,'nodes':pair},nodes,model)]=row['id']
    text=text.strip()
    if text.startswith('节点 '):text=text[3:]
    if text.startswith('构件 '):text=text[3:]
    match=re.fullmatch(r'第 ([0-9、]+) 跨跨中',text)
    if match:text='、'.join('第 '+i+' 跨跨中' for i in match[1].split('、'))
    result=[]
    while text:
        found=next((name for name in sorted(aliases,key=len,reverse=True) if text.startswith(name) and (len(text)==len(name) or text[len(name):].lstrip().startswith('、'))),None)
        assert found,('Unknown printed location',text)
        result.append(aliases[found]);text=text[len(found):].strip().removeprefix('、').strip()
    return result


def member_selector(model):
    nodes={n['id']:n for n in model['nodes']};elements={e['id']:e for e in model['elements']}
    def select(description):
        description=description.strip().replace('外侧 ','外侧').replace('内侧 ','内侧')
        from .presentation import member_location
        model={'nodes':list(nodes.values()),'elements':list(elements.values())}
        matches={e['id'] for e in elements.values() if re.sub(r'(?<=[\u3400-\u9fff])(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])(?=[\u3400-\u9fff])',' ',member_location(e,nodes,model))==description}
        if matches:return matches
        identifiers=re.fullmatch(r'构件 ([A-Za-z0-9_-]+(?:、[A-Za-z0-9_-]+)*)',description)
        if identifiers:return set(identifiers[1].split('、'))
        match=re.fullmatch(r'除(.*?)以外的(.*)',description) or re.fullmatch(r'除(.*?) ?外的(.*)',description)
        if match:return select(match[2])-select(match[1])
        if '及' in description:return set().union(*(select(p) for p in description.split('及')))
        if '、' in description and '=' not in description:return set().union(*(select(p) for p in description.split('、')))
        level=re.fullmatch(r'(\d+) 层(.*)',description)
        if level:
            from .presentation import floor_levels
            zs=floor_levels(model);z=zs[int(level[1])]
            return {eid for eid in select(level[2].strip()) if max(nodes[n]['z'] for n in elements[eid]['nodes'])==z}
        match=re.fullmatch(r'上端 Z = ([+\-0-9.e]+) m 的(.*)',description)
        if match:return {eid for eid in select(match[2]) if max(nodes[n]['z'] for n in elements[eid]['nodes'])==float(match[1])}
        if description.startswith('构件 '):return set(description[3:].split('、'))
        match=re.fullmatch(r'Z = ([+\-0-9.e]+)~([+\-0-9.e]+) m 范围内的(角柱|边柱（不含角柱）|中柱)',description)
        if match:return {eid for eid in select(match[3]) if all(float(match[1])<=nodes[n]['z']<=float(match[2]) for n in elements[eid]['nodes'])}

        kinds={'梁':'beam','柱':'column','桁架杆':'truss','斜撑':'brace'}
        def vertical(e):return all(nodes[e['nodes'][0]][k]==nodes[e['nodes'][1]][k] for k in 'xy')
        if description in ['全部杆件','竖直杆件','非竖直杆件']:
            return {eid for eid,e in elements.items() if description=='全部杆件' or vertical(e)==(description=='竖直杆件')}
        if description in ['中跨梁','两侧跨的梁']:
            bearings=sorted(n['x'] for n in nodes.values() if n['id'] in ['S0','S1','S2','S3']);assert len(bearings)==4
            return {eid for eid,e in elements.items() if (bearings[1]<sum(nodes[n]['x'] for n in e['nodes'])/2<bearings[2])==(description=='中跨梁')}
        if description in ['角柱','边柱（不含角柱）','中柱']:
            group=[e for e in elements.values() if e['type']=='column'];bounds={k:(min(nodes[e['nodes'][0]][k] for e in group),max(nodes[e['nodes'][0]][k] for e in group)) for k in 'xy'}
            count={'角柱':2,'边柱（不含角柱）':1,'中柱':0}[description]
            return {e['id'] for e in group if sum(nodes[e['nodes'][0]][k] in bounds[k] for k in 'xy')==count}
        for label,kind in kinds.items():
            if not description.endswith(label):continue
            group=[e for e in elements.values() if e['type']==kind];prefix=description[:-len(label)]
            if prefix=='全部':return {e['id'] for e in group}
            if prefix.endswith(' 范围内的'):
                constraints=re.findall(r'([XYZ]) = ([+\-0-9.e]+)(?:~([+\-0-9.e]+))? m',prefix)
                assert constraints,description
                return {e['id'] for e in group if all(float(lo)<=nodes[n][axis.lower()]<=float(hi or lo) for axis,lo,hi in constraints for n in e['nodes'])}
            match=re.fullmatch(r'(外侧|内侧)?([XY]) 向',prefix)
            assert match,description
            axis=match[2].lower();other='y' if axis=='x' else 'x';edges=(min(n[other] for n in nodes.values()),max(n[other] for n in nodes.values()))
            return {e['id'] for e in group if all(nodes[e['nodes'][0]][k]==nodes[e['nodes'][1]][k] for k in 'xyz' if k!=axis) and (not match[1] or (nodes[e['nodes'][0]][other] in edges)==(match[1]=='外侧'))}
        raise ValueError('Unknown member description: '+description)
    return select


def specifications(folder,spatial,text_folder=None,drawing=None):
    """Parse the printed engineering sentences, then join the drawing marks."""
    folder=Path(folder);drawing=reconstruct(folder,text_folder) if drawing is None else drawing
    folder=Path(text_folder or folder)
    text=published_text(folder);nodes={n['id']:n for n in drawing['nodes']};elements={e['id']:e for e in drawing['elements']}
    for n in nodes.values():
        r=[False]*6 if spatial else [False,True,False,True,False,True];kind=drawing['supports'].get(n['id'])
        if kind=='fixed':r=[True]*6
        if kind=='pin':r=[True,True,True,False,False,False] if spatial else [True,True,True,True,False,True]
        if kind=='roller':r=[False,True,True,True,False,True]
        n['restraints']=n.get('restraints',r)
    for ids,dofs in re.findall(r'(仅与轴力杆相连且未标支座的节点|未标支座的节点|除节点 [^。；]*? 外，各节点|除节点 [^。；]*? 外的所有节点|节点 [^。；]*?)另约束 ([urxyz、]+)(?=[，。；])',text):
        selected=[n for n in nodes if n not in drawing['supports'] and (ids=='未标支座的节点' or all(e['type'] in ['truss','brace'] for e in elements.values() if n in e['nodes']))] if '未标支座' in ids else ids[3:].strip().split('、')
        if ids.startswith('除节点 '):selected=[nid for nid in nodes if nid not in re.sub(r' 外(?:的所有节点|，各节点)$','',ids[len('除节点 '):]).split('、')]
        for nid in selected:
            for d in dofs.split('、'):nodes[nid]['restraints'][DOFS.index(d)]=True
    if re.search(r'(?:所有节点均约束|上部梁各节点均约束|各节点约束平面外自由度) uy、rx、rz',text):
        for n in nodes.values():
            for d in [1,3,5]:n['restraints'][d]=True
    for nid,value in re.findall(r'节点 (.*?) 的集中质量为 (.*?) t。',text):nodes[nid]['mass']=scalar(value)
    select=member_selector({'nodes':list(nodes.values()),'elements':list(elements.values())})
    assigned=set()
    for description,material,section in re.findall(r'^([^\n]+?)采用材料 (.*?)、截面 (.*?)。',text,re.M):
        selected=select(description);assert selected and not assigned.intersection(selected),(folder,description)
        assigned.update(selected)
        for eid in selected:elements[eid].update(material=material.strip(),section=section.strip(),rotation_angle=0)
    assert assigned==elements.keys(),(folder,'Incomplete member assignments')
    for description in re.findall(r'^([^\n]+?)截面转 90°，长边横放。',text,re.M):
        selected=select(description);assert selected,(folder,description)
        for eid in selected:elements[eid]['rotation_angle']=90
    for label,end,dofs in re.findall(r'^([^\n]+?) 的 (i|j) 端释放 (.*?)；',text,re.M):
        eid=resolve_locations(label,{'nodes':list(nodes.values()),'elements':list(elements.values())},'elements')[0]
        elements[eid].setdefault('releases',{})[end]={d:True for d in dofs.split('、')}
        assert drawing.get('graphicReleases',{}).get(eid,{}).get(end) or drawing.get('schedule'),(folder,eid,end,'Missing hinge symbol')
    for e in elements.values():
        expected={'i':True,'j':True} if e['type'] in ['truss','brace'] else {k:True for k in e.get('releases',{})}
        assert drawing.get('graphicReleases',{}).get(e['id'],{})==expected or drawing.get('schedule'),(folder,e['id'],'Unexpected hinge symbol')
    materials=[]
    for mid,body in re.findall(r'材料 (\S+) 为([^\n]+)',text):
        m={'id':mid}
        if '钢材' in body:m['type']='steel'
        elif '混凝土' in body:m['type']='concrete'
        grade=re.search(r'\b(?:Q\d+[A-E]?|C\d+|HRB\d+)\b',body)
        if grade:m['name']=grade[0]
        for key,label in [('E','E'),('G','G'),('nu','ν'),('rho','ρ')]:
            match=re.search(re.escape(label)+r' = ([+\-0-9.eE]+(?: / [0-9]+)?)',body)
            if match:m[key]=scalar(match[1])
        if 'G' not in m and 'E' in m and 'nu' in m:m['G']=m['E']/(2*(1+m['nu']))
        materials.append(m)
    sections=[]
    text=re.sub(r'(截面 [^。\n]+?)均为矩形，宽 × 高为 ([^。\n]+)。',lambda m:'\n\n'.join(part.strip()+' 为矩形，宽 × 高为 '+m[2]+'。' for part in m[1].split('、')),text)
    for sid,body in re.findall(r'^截面 (\S+) (?:为(?=矩形)|按|的性质为：)([^\n]+)',text,re.M):
        s={'id':sid,'shape':{},'properties':{}}
        shape=re.search(r'([+\-0-9.e]+) × ([+\-0-9.e]+) mm',body)
        factor=re.search(r'惯性矩取矩形截面值的 ([+\-0-9.e]+) 倍',body)
        if shape and not factor:s['shape']={'kind':'rectangular','B':float(shape[1]),'H':float(shape[2])}
        for key,value in re.findall(r'\b(A|Iy|Iz|J) = ([+\-0-9.e]+) m[²⁴]',body):s['properties'][key]=float(value)
        if shape:
            b,h=float(shape[1])/1000,float(shape[2])/1000;a,t=max(b,h),min(b,h)
            calculated={'A':b*h,'Iy':b*h**3/12,'Iz':h*b**3/12,'J':a*t**3*(1/3-.21*t/a*(1-t**4/(12*a**4)))}
            if factor:
                for key in ['Iy','Iz']:calculated[key]*=float(factor[1])
            s['properties']=calculated
        s['type']='rectangular' if shape and not factor else 'custom'
        sections.append(s)
    vectors={}
    if spatial:
        for eid,e in elements.items():
            a,b=[nodes[n] for n in e['nodes']];vertical=abs(b['z']-a['z'])/math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])>.9
            vectors[eid]=[1,0,0] if vertical else [0,0,1]
    control={k:False for k in ['self_weight','rigid_floor','p_delta','rigid_offsets','construction_stage']}
    for key,label in [('p_delta','P-Δ 效应'),('rigid_offsets','刚域'),('construction_stage','施工阶段')]:
        positive=re.search(r'，考虑([^。]+)',text);control[key]=bool(positive and label in positive[1])
    control['rigid_floor']='。采用刚性楼板。' in text
    match=re.search('自重自动计入 (.*?) 工况',text)
    if match:control.update(self_weight=True,self_weight_case_id=match[1])
    match=re.search(r'质量集中于节点，只计 (.*?) 向。',text) or re.search(r'仅用于 (.*?) 向运动。',text)
    if match:control.update(mass_source='nodal',mass_directions=[k.lower() for k in match[1].split('、')])
    return {'nodes':list(nodes.values()),'elements':list(elements.values()),'materials':materials,'sections':sections,'analysis_control':control,'metadata':{'elementReferenceVectors':vectors},'dimensionChains':drawing['dimensionChains']}


def loads(text,model=None):
    cases=[];case=None
    for paragraph in text.split('\n\n'):
        same=re.fullmatch(r'本工况的外加荷载与工况 (.*?) 相同。',paragraph.strip())
        if same:
            from copy import deepcopy
            case['loads']=deepcopy(next(c['loads'] for c in cases if c['id']==same[1]));continue
        match=re.fullmatch(r'工况 (.*?) 为(恒载|活载|风荷载|其他荷载)工况。',paragraph.strip())
        if match:
            case={'id':match[1],'type':{'恒载':'dead','活载':'live','风荷载':'wind','其他荷载':'other'}[match[2]],'loads':[]};cases.append(case);continue
        displacement=re.fullmatch(r'(.*?) ?的支座位移为 (.*?)。',paragraph.strip())
        if displacement:
            target=displacement[1].strip();nid=target[3:].strip() if target.startswith('节点 ') else target
            if model is not None and nid not in {n['id'] for n in model['nodes']}:
                from .presentation import location
                nid=next(n['id'] for n in model['nodes'] if location(n,model)==nid)
            case['loads'].append({'type':'displacement','node':nid,**{k:float(v) for k,v in re.findall(r'([ur][xyz]) = ([+\-0-9.eE]+) ',displacement[2])}});continue
        if model is not None:
            schedule=re.fullmatch(r'(全局|局部)坐标系下的均布线荷载：(.*?)。',paragraph.strip())
            if schedule:
                for entry in schedule[2].split('；'):
                    target,values=entry.split('：',1)
                    part=loads('工况 '+case['id']+' 为其他荷载工况。\n\n在'+target+'上作用'+schedule[1]+'坐标系下的均布线荷载：'+values+'。',model)[0]
                    case['loads']+=part['loads']
                continue
            nodal=re.fullmatch(r'在(.*?)(?:上各作用|各作用|上作用|作用)(全局|局部)坐标系下的集中荷载：(.*?)。',paragraph.strip())
            if nodal:
                from .presentation import location
                ids=resolve_locations(nodal[1],model)
                for nid in ids:
                    item=loads('工况 '+case['id']+' 为其他荷载工况。\n\n在节点 '+nid+'上作用'+nodal[2]+'坐标系下的集中荷载：'+nodal[3]+'。')[0]['loads'][0]
                    case['loads'].append(item)
                continue
            grouped=re.fullmatch(r'在(.*?)上作用(全局|局部)坐标系下的均布线荷载：(.*?)。',paragraph.strip())
            if grouped:
                ids=member_selector(model)(grouped[1]);assert ids,grouped[1]
                for eid in sorted(ids):
                    item=loads('工况 '+case['id']+' 为其他荷载工况。\n\n在构件 '+eid+'上作用'+grouped[2]+'坐标系下的均布线荷载：'+grouped[3]+'。')[0]['loads'][0]
                    case['loads'].append(item)
                continue
        match=re.fullmatch(r'(?:荷载 (.*?)：)?在(节点|构件) (.*?) ?上作用(全局|局部)坐标系下的(均布线荷载|集中荷载)：(.*?)。',paragraph.strip())
        if not match:
            assert '坐标系下的' not in paragraph,('Unparsed load sentence',paragraph)
            continue
        ident,target,nid,frame,kind,values=match.groups();l={'type':'nodal' if target=='节点' else 'distributed','node' if target=='节点' else 'element':nid,'reference_frame':'global' if frame=='全局' else 'local'}
        if ident:l['id']=ident
        components=re.findall(r'([FMw][xyz]) = ([+\-0-9.eE]+) (kN/m|kN·m|kN)(?=，|$)',values.split('，沿杆件从')[0])
        assert components,('Missing load direction/value/unit',paragraph)
        for key,value,unit in components:
            assert unit==('kN/m' if key.startswith('w') else 'kN·m' if key.startswith('M') else 'kN'),('Wrong load unit',paragraph)
            l[key.lower() if key[0]!='w' else key]=scalar(value)
        assert len(components)==len(re.findall(r'[FMw][xyz] = ',values)),('Unparsed load component',paragraph)
        match=re.search(r'沿杆件从 ([+\-0-9.eE]+) m 到 ([+\-0-9.eE]+) m',values)
        if match:l.update(start=float(match[1]),end=float(match[2]))
        assert case is not None;case['loads'].append(l)
    return cases


def zones(text,project=False):
    # The textual rules accompanying these numbers are fixed by zone_notes;
    # numeric values are recovered from the printed sentences, never a model.
    r={'gravityMPerS2':float(re.search(r'重力加速度取 (.*?) m/s²',text)[1]),'zones':[]}
    for ident,start,end,width,values in re.findall(r'(西区|东区|WEST|EAST|Z-WEST|Z-EAST)（X = (.*?)~(.*?) m）：(?:Y 向受荷宽度为 (.*?) m，)?D、Q、W 面荷载分别为 (.*?) kN/m²。',text):
        name=ident.replace('西区','WEST').replace('东区','EAST')
        z={'id':('Z-' if project and name in ['WEST','EAST'] else '')+name,'startX':float(start),'endX':float(end),**dict(zip(['D','Q','W'],map(float,values.split('、'))))}
        if width:z['widthM']=float(width)
        if project and not width:
            matches=re.findall(r'受荷宽度分区（X = (.*?)~(.*?) m）：Y 向宽度为 (.*?) m。',text)
            z['widthM']=next(float(w) for a,b,w in matches if float(a)==z['startX'] and float(b)==z['endX'])
        r['zones'].append(z)
    if project:
        match=re.search(r'主体另受独立的 (.*?) 工况设备力，位置 X = (.*?) m，(.*?)；',text)
        components=dict((k,float(v)) for k,v in re.findall(r'(F[xy]) = ([+\-0-9.e]+) kN',match[3]))
        r['equipmentAction']={'case':match[1],'positionX':float(match[2]),'fxKN':components.get('Fx',0.),'fyKN':components.get('Fy',0.)}
    else:
        match=re.search(r'条带宽度为 (.*?) m',text);r['stripWidthM']=float(match[1]) if match else None
        match=re.search(r'平面 Y 向两边界分别为 (.*?) m',text);r['planEdgesY']=list(map(float,match[1].split('、'))) if match else None
        components=dict((k,float(v)) for k,v in re.findall(r'总 (F[xy]) = ([+\-0-9.e]+) kN',text));r['horizontalAction']={'fxKN':components.get('Fx',0.),'fyKN':components.get('Fy',0.)}
    return r
