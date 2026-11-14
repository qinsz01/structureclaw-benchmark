"""Read visible SVG marks; no model, coordinate table or hidden data attributes."""
from collections import defaultdict
from decimal import Decimal
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .drawings import INK,NODE,DIM,MARK,SUPPORT,DOFS

def scalar(text):
    parts=text.split(' / ');return float(parts[0])/(float(parts[1]) if len(parts)>1 else 1)

def point(el):return tuple(float(el.get(k)) for k in ['cx','cy'])
def endpoints(el):return tuple(tuple(float(el.get(k+str(i))) for k in ['x','y']) for i in [1,2])
def near(a,b):return math.dist(a,b)<.001

def reconstruct(folder,text_folder=None):
    nodes={};elements={};proof={};supports={};aliases={};planes=[];releases=defaultdict(dict)
    for path in sorted(Path(folder).glob('drawing-*.svg')):
        root=ET.parse(path).getroot();els=list(root)
        assert all(not any(k.startswith('data-') for k in e.attrib) for e in els)
        lines=[e for e in els if e.tag.endswith('}line')];texts=[e for e in els if e.tag.endswith('}text')]
        dots=[e for e in els if e.tag.endswith('}circle') and e.get('fill')==NODE]
        points=[point(e) for e in dots];assert len(points)==len(set(points))
        caption=next(t.text for t in texts if t.get('fill')==INK)
        hx,vy=('x','y') if '平面' in caption else ('y','z') if 'Y-Z 投影' in caption or 'X = ' in caption else ('x','z')
        fixed_key=next(k for k in 'xyz' if k not in [hx,vy]);fixed_value=None
        match=re.search(r'（[XYZ] = ([+\-0-9.e]+) m）',caption)
        if match:fixed_value=float(match[1])
        mapping={};chains={}
        for axis,horizontal in [(hx,True),(vy,False)]:
            origin=next(t.text.split('=')[1].split()[0] for t in texts if t.text.startswith(axis.upper()+' = '))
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
                    mid=(a[1]+b[1])/2
                    candidates=[t for t in texts if t.get('fill')==DIM and re.fullmatch(r'[+\-0-9.e]+',t.text) and abs(float(t.get('y'))-(mid+10))<.001 and float(t.get('x'))<a[0]]
                    candidates=sorted(candidates,key=lambda t:abs(float(t.get('x'))+len(t.text)*28*.602+12-a[0]))
                    assert candidates,(path,a,b)
                    edges.append((a[1],b[1],Decimal(candidates[0].text)))
            values=sorted({p[0 if horizontal else 1] for p in points},reverse=not horizontal)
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
            # Arrow tip is at 60% of the visible member line. Read the
            # direction rather than relying on SVG endpoint ordering.
            polys=[z for z in els if z.tag.endswith('}polygon') and z.get('fill')==INK]
            tips=[tuple(map(float,z.get('points').split()[0].split(','))) for z in polys]
            if not any(near(t,(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)) for t in tips):a,b=b,a
            assert any(near(t,(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)) for t in tips)
            pair=[labels[min(labels,key=lambda p:math.dist(p,q))] for q in [a,b]]
            if text.text in elements:assert elements[text.text]['nodes']==pair
            elements[text.text]={'id':text.text,'nodes':pair}
            length=math.dist(a,b);ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            for end,p,sign in [('i',a,1),('j',b,-1)]:
                if any(z.tag.endswith('}circle') and z.get('stroke')==INK and z.get('r')=='5' and near(point(z),(p[0]+sign*ux*12,p[1]+sign*uy*12)) for z in els):releases[text.text][end]=True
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
    note=Path(text_folder or folder)/'structure-notes.md'
    if not note.exists():note=Path(text_folder or folder)/'engineering-brief.md'
    text=note.read_text() if note.exists() else ''
    for joint_pairs,member_pairs in re.findall(r'节点编号对应：(.*?)；构件编号对应：(.*?)。',text):
        mapping=dict(pair.split('→') for pair in joint_pairs.split('、'))
        anchors=[target for target in mapping.values() if target in nodes and any('z' in p for p in proof[target].values())]
        assert anchors,'Shared plan needs a dimensioned elevation anchor'
        anchor=anchors[0];elevation=nodes[anchor]['z'];chain=next(p['z'] for p in proof[anchor].values() if 'z' in p)
        for base,target in mapping.items():
            copied={'id':target,'x':nodes[base]['x'],'y':nodes[base]['y'],'z':elevation}
            old=nodes.setdefault(target,copied)
            for k in 'xyz':assert math.isclose(old[k],copied[k],rel_tol=1e-12,abs_tol=1e-12),(target,k)
            proof.setdefault(target,{})['shared-plan']={'x':next(p['x'] for p in proof[base].values() if 'x' in p),'y':next(p['y'] for p in proof[base].values() if 'y' in p),'z':chain}
            if base in supports:supports[target]=supports[base]
        if member_pairs:
            for pair in member_pairs.split('、'):
                base,target=pair.split('→');copied={'id':target,'nodes':[mapping[n] for n in elements[base]['nodes']]}
                if target in elements:assert elements[target]==copied
                elements[target]=copied
                if base in releases:releases[target]=dict(releases[base])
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
    return {'nodes':list(nodes.values()),'elements':list(elements.values()),'supports':supports,'dimensionChains':proof,'interfaces':aliases,'graphicReleases':dict(releases)}


def specifications(folder,spatial,text_folder=None):
    """Parse the printed engineering sentences, then join the drawing marks."""
    folder=Path(folder);drawing=reconstruct(folder,text_folder)
    folder=Path(text_folder or folder)
    path=folder/'structure-notes.md'
    if not path.exists():path=folder/'engineering-brief.md'
    text=path.read_text();nodes={n['id']:n for n in drawing['nodes']};elements={e['id']:e for e in drawing['elements']}
    for n in nodes.values():
        r=[False]*6 if spatial else [False,True,False,True,False,True];kind=drawing['supports'].get(n['id'])
        if kind=='fixed':r=[True]*6
        if kind=='pin':r=[True,True,True,False,False,False] if spatial else [True,True,True,True,False,True]
        if kind=='roller':r=[False,True,True,True,False,True]
        n['restraints']=r
    for ids,dofs in re.findall(r'节点 (.*?) 另约束 (.*?)，',text):
        for nid in ids.split('、'):
            for d in dofs.split('、'):nodes[nid]['restraints'][DOFS.index(d)]=True
    for nid,value in re.findall(r'节点 (.*?) 的集中质量为 (.*?) t。',text):nodes[nid]['mass']=scalar(value)
    for ids,kind,material,section,angle in re.findall(r'构件 (.*?) 为[^\n]*?（(beam|column|truss|brace)），采用材料 (.*?)、截面 (.*?)，截面转角为 (.*?)°。',text):
        for eid in ids.split('、'):elements[eid].update(type=kind,material=material,section=section,rotation_angle=float(angle))
    for eid,end,dofs in re.findall(r'构件 (.*?) 的 (i|j) 端释放 (.*?)；',text):
        elements[eid].setdefault('releases',{})[end]={d:True for d in dofs.split('、')}
        assert drawing['graphicReleases'].get(eid,{}).get(end),(folder,eid,end,'Missing hinge symbol')
    for e in elements.values():
        expected={'i':True,'j':True} if e['type'] in ['truss','brace'] else {k:True for k in e.get('releases',{})}
        assert drawing['graphicReleases'].get(e['id'],{})==expected,(folder,e['id'],'Unexpected hinge symbol')
    materials=[]
    for mid,body in re.findall(r'材料 (\S+)：([^\n]+)',text):
        m={'id':mid}
        for key,label in [('E','弹性模量 E（MPa）'),('G','剪切模量 G（MPa）'),('nu','泊松比 ν'),('rho','密度 ρ（kg/m³）')]:
            match=re.search(re.escape(label)+r' = ([+\-0-9.eE]+(?: / [0-9]+)?)',body)
            if match:m[key]=scalar(match[1])
        materials.append(m)
    sections=[]
    for sid,body in re.findall(r'截面 (\S+)：([^\n]+)',text):
        s={'id':sid,'shape':{},'properties':{}}
        for key,value in re.findall(r'(形状|B（mm）|H（mm）|A（m²）|I[yz]（m⁴）|J（m⁴）) = ([^；。]+)',body):
            if key=='形状':s['shape']['kind']=value
            elif 'mm' in key:s['shape'][key[0]]=float(value)
            else:s['properties'][key.split('（')[0]]=scalar(value)
        sections.append(s)
    vectors={}
    for ids,values in re.findall(r'构件 (.*?) 的局部参考向量为全局 \[(.*?)\]',text):
        for eid in ids.split('、'):vectors[eid]=[float(v) for v in values.split(', ')]
    names={'self_weight':'自动自重','rigid_floor':'刚性楼板','p_delta':'P-Δ 效应','rigid_offsets':'刚域偏移','construction_stage':'施工阶段分析'};control={}
    for k,label in names.items():
        found=re.search(label+'(开启|关闭)',text);assert found,(folder,k);control[k]=found[1]=='开启'
    match=re.search('自动自重计入 (.*?) 工况',text)
    if match:control['self_weight_case_id']=match[1]
    match=re.search(r'质量来源为 (.*?)，参与方向为 (.*?)。',text)
    if match:control.update(mass_source=match[1],mass_directions=match[2].split('、'))
    return {'nodes':list(nodes.values()),'elements':list(elements.values()),'materials':materials,'sections':sections,'analysis_control':control,'metadata':{'elementReferenceVectors':vectors},'dimensionChains':drawing['dimensionChains']}


def loads(text):
    cases=[];case=None
    for paragraph in text.split('\n\n'):
        match=re.fullmatch(r'工况 (.*?)，类型为 (.*?)。',paragraph.strip())
        if match:
            case={'id':match[1],'type':match[2],'loads':[]};cases.append(case);continue
        displacement=re.fullmatch(r'节点 (.*?) 的支座位移为 (.*?)。',paragraph.strip())
        if displacement:
            case['loads'].append({'type':'displacement','node':displacement[1],**{k:float(v) for k,v in re.findall(r'([ur][xyz]) = ([+\-0-9.eE]+) ',displacement[2])}});continue
        match=re.fullmatch(r'(?:荷载 (.*?)：)?在(节点|构件) (.*?) 上作用(全局|局部)坐标系下的(均布线荷载|集中荷载)：(.*?)。',paragraph.strip())
        if not match:continue
        ident,target,nid,frame,kind,values=match.groups();l={'type':'nodal' if target=='节点' else 'distributed','node' if target=='节点' else 'element':nid,'reference_frame':'global' if frame=='全局' else 'local'}
        if ident:l['id']=ident
        for key,value in re.findall(r'([FMw][xyz]) = ([+\-0-9.eE]+(?: / [0-9]+)?) ',values):l[key.lower() if key[0]!='w' else key]=scalar(value)
        match=re.search(r'沿杆件从 ([+\-0-9.eE]+) m 到 ([+\-0-9.eE]+) m',values)
        if match:l.update(start=float(match[1]),end=float(match[2]))
        assert case is not None;case['loads'].append(l)
    return cases


def zones(text,project=False):
    # The textual rules accompanying these numbers are fixed by zone_notes;
    # numeric values are recovered from the printed sentences, never a model.
    r={'gravityMPerS2':float(re.search(r'重力加速度取 (.*?) m/s²',text)[1]),'zones':[]}
    for ident,start,end,width,values in re.findall(r'分区 (.*?)：X 从 (.*?) m 到 (.*?) m，(?:宽度为 (.*?) m，)?D、Q、W 的面压分别为 (.*?) kN/m²。',text):
        z={'id':ident,'startX':float(start),'endX':float(end),**dict(zip(['D','Q','W'],map(float,values.split('、'))))}
        if width:z['widthM']=float(width)
        r['zones'].append(z)
    if project:
        match=re.search(r'主体另受独立的 (.*?) 工况设备力，位置 X = (.*?) m，Fx = (.*?) kN，Fy = (.*?) kN',text)
        r['equipmentAction']={'case':match[1],'positionX':float(match[2]),'fxKN':float(match[3]),'fyKN':float(match[4])}
    else:
        match=re.search(r'条带宽度为 (.*?) m',text);r['stripWidthM']=float(match[1]) if match else None
        match=re.search(r'平面 Y 向两边界分别为 (.*?) m',text);r['planEdgesY']=list(map(float,match[1].split('、'))) if match else None
        match=re.search(r'总 Fx = (.*?) kN，总 Fy = (.*?) kN',text);r['horizontalAction']={'fxKN':float(match[1]),'fyKN':float(match[2])}
    return r
