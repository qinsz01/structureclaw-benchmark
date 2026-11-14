"""Dimensioned PNG sheets; vector primitives exist only during generation/audit."""
from decimal import Decimal
from functools import lru_cache
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image,ImageDraw,ImageFont

INK='#202020';NODE='#075985';DIM='#805020';MARK='#505050';SUPPORT='#000000'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
CJK='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
DOFS=['ux','uy','uz','rx','ry','rz']
def number(v):return format(v,'.12g')
def difference(a,b):return str(Decimal(str(b))-Decimal(str(a))).rstrip('0').rstrip('.') if '.' in str(Decimal(str(b))-Decimal(str(a))) else str(Decimal(str(b))-Decimal(str(a)))
@lru_cache(maxsize=None)
def face(size,cjk=False):return ImageFont.truetype(CJK if cjk else FONT,size)
def overlaps(a,b,pad=3):return a[0]<b[2]+pad and b[0]<a[2]+pad and a[1]<b[3]+pad and b[1]<a[3]+pad

def crosses(a,b,box):
    lo,hi=0.,1.;dx,dy=b[0]-a[0],b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if p==0:
            if q<0:return False
        elif p<0:lo=max(lo,q/p)
        else:hi=min(hi,q/p)
    return lo<=hi

class Sheet:
    def __init__(self,width,height):
        self.root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(width),height=str(height),viewBox=f'0 0 {width} {height}')
        ET.SubElement(self.root,'rect',x='0',y='0',width=str(width),height=str(height),fill='white')
        self.boxes=[];self.segments=[];self.leaders=[]
    def line(self,a,b,color=INK,width=3):
        if color==INK and width==3:self.segments.append((a,b))
        if color in [NODE,MARK] and width==1:self.leaders.append((a,b))
        ET.SubElement(self.root,'line',x1=number(a[0]),y1=number(a[1]),x2=number(b[0]),y2=number(b[1]),stroke=color,**{'stroke-width':str(width)})
    def circle(self,p,r,color,fill='white'):
        ET.SubElement(self.root,'circle',cx=number(p[0]),cy=number(p[1]),r=str(r),stroke=color,fill=fill,**{'stroke-width':'2'})
    def polygon(self,points,color,fill='none'):
        ET.SubElement(self.root,'polygon',points=' '.join(number(x)+','+number(y) for x,y in points),stroke=color,fill=fill,**{'stroke-width':'2'})
    def text(self,p,s,size=20,color=MARK,cjk=False):
        w=face(size,cjk).getlength(s);box=(p[0],p[1]-size,p[0]+w,p[1]+4)
        assert not any(overlaps(box,b,1) for b in self.boxes),(s,box)
        assert 5<=box[0] and box[2]<=float(self.root.get('width'))-5 and 5<=box[1] and box[3]<=float(self.root.get('height'))-5,('Clipped text',s,box)
        self.boxes.append(box)
        ET.SubElement(self.root,'text',x=number(p[0]),y=number(p[1]),fill=color,**{'font-family':'Noto Sans CJK SC' if cjk else 'DejaVu Sans Mono','font-size':str(size)}).text=s
    def label(self,p,s,size,color,obstacles):
        w=face(size).getlength(s)
        for radius in [18,36,64,96,140,190,250,340,450]:
            for dx,dy in [(12,-radius),(12,radius+size),(-w-12,-radius),(-w-12,radius+size),(-w/2,-radius),(-w/2,radius+size),(radius,-18),(radius,size+18),(-w-radius,-18),(-w-radius,size+18)]:
                q=(p[0]+dx,p[1]+dy);box=(q[0]-3,q[1]-size-3,q[0]+w+3,q[1]+6)
                if box[0]<170 or box[2]>float(self.root.get('width'))-80 or box[1]<160 or box[3]>float(self.root.get('height'))-170:continue
                if any(overlaps(box,b,2) for b in self.boxes+obstacles):continue
                if any(crosses(a,b,box) for a,b in self.segments+self.leaders):continue
                end=(max(q[0],min(p[0],q[0]+w)),q[1]-size/2)
                if any(crosses(p,end,b) for b in self.boxes):continue
                self.text(q,s,size,color)
                self.line(p,end,color,1)
                return
        raise ValueError('Unplaced drawing label: '+s)
    def save(self,path):
        ET.indent(self.root);ET.ElementTree(self.root).write(path,encoding='utf-8',xml_declaration=True)


def support_kind(node,spatial):
    r=node['restraints']
    if all(r):return 'fixed'
    if r[:3]==[True,True,True] and (not r[4]) and (not spatial or not any(r[3:])):return 'pin'
    if not spatial and r[:3]==[False,True,True] and not r[4]:return 'roller'
    return None

def support(sheet,p,kind):
    x,y=p
    if kind=='fixed':
        sheet.line((x-17,y+8),(x+17,y+8),SUPPORT,4)
        for dx in [-15,-5,5,15]:sheet.line((x+dx,y+8),(x+dx-7,y+20),SUPPORT,2)
    else:
        sheet.polygon([(x,y+6),(x-14,y+28),(x+14,y+28)],SUPPORT)
        bottom=y+32
        if kind=='roller':
            for dx in [-8,8]:sheet.circle((x+dx,y+34),4,SUPPORT)
            bottom=y+42
        sheet.line((x-20,bottom),(x+20,bottom),SUPPORT,2)
        for dx in [-16,-6,4,14]:sheet.line((x+dx,bottom),(x+dx-6,bottom+7),SUPPORT,1)


def views(model):
    ns={n['id']:n for n in model['nodes']};elements=model['elements'];spatial=model['coordinate_system']['dimension']=='3d'
    if not spatial:
        bearings=sorted([n for n in ns.values() if n['id'] in ['S0','S1','S2','S3']],key=lambda n:n['x'])
        if len(bearings)==4:
            result=[]
            for a,b in zip(bearings,bearings[1:]):
                ids=[n['id'] for n in ns.values() if a['x']-1e-10<=n['x']<=b['x']+1e-10]
                result.append(('x','z','y',a['y'],ids,[e for e in elements if set(e['nodes'])<=set(ids)]))
            return result
        return [('x','z','y',model['nodes'][0]['y'],list(ns),elements)]
    result=[];covered=set()
    for hx,vy,fixed in [('x','y','z'),('x','z','y'),('y','z','x')]:
        for value in sorted({n[fixed] for n in ns.values()}):
            ids=[n['id'] for n in ns.values() if n[fixed]==value];ids_set=set(ids)
            es=[e for e in elements if set(e['nodes'])<=ids_set]
            if fixed!='z' and not any(e['id'] not in covered for e in es):continue
            result.append((hx,vy,fixed,value,ids,es));covered.update(e['id'] for e in es)
    extra=[e for e in elements if e['id'] not in covered]
    # Oblique members get paired orthogonal projections. A pair never hides
    # two different joints at one projected point.
    groups=[]
    for e in extra:
        for group in groups:
            ids=set(n for z in group+[e] for n in z['nodes'])
            if len(ids)>10:continue
            if all(len({(ns[n][h],ns[n]['z']) for n in ids})==len(ids) for h in 'xy'):
                group.append(e);break
        else:groups.append([e])
    for group in groups:
        ids=list(dict.fromkeys(n for e in group for n in e['nodes']))
        for h,f in [('x','y'),('y','x')]:result.append((h,'z',f,None,ids,group))
    return result


def plan_groups(model):
    ns={n['id']:n for n in model['nodes']};groups=[]
    for view in views(model):
        hx,vy,fixed,value,ids,es=view
        if fixed!='z':continue
        ordered=sorted(ids,key=lambda n:(ns[n]['x'],ns[n]['y']))
        index={n:i for i,n in enumerate(ordered)}
        signature=([(ns[n]['x'],ns[n]['y'],support_kind(ns[n],True)) for n in ordered],
                   sorted((tuple(index[n] for n in e['nodes']),str(e.get('releases',{})),e['type'] in ['truss','brace']) for e in es))
        for group in groups:
            if group['signature']==signature and numbering_step(group['views']+[(view,ordered)],ns) is not None:break
        else:
            group={'signature':signature,'views':[]};groups.append(group)
        group['views'].append((view,ordered))
    return groups


def numbering_step(views,ns):
    if len(views)<2:return None
    base,ids=views[0];levels=sorted({n['z'] for n in ns.values()});steps=[]
    def delta(a,b):
        aa=re.fullmatch(r'([^0-9]*)([0-9]+)',a);bb=re.fullmatch(r'([^0-9]*)([0-9]+)',b)
        return int(bb[2])-int(aa[2]) if aa and bb and aa[1]==bb[1] else None
    base_es={tuple(ids.index(n) for n in e['nodes']):e['id'] for e in base[5]}
    for view,other in views[1:]:
        floors=levels.index(view[3])-levels.index(base[3])
        if floors!=len(steps)+1:return None
        nd={delta(a,b) for a,b in zip(ids,other)}
        ed={delta(base_es[tuple(other.index(n) for n in e['nodes'])],e['id']) for e in view[5]}
        if len(nd)!=1 or len(ed)!=1 or None in nd|ed:return None
        step=(next(iter(nd))/floors,next(iter(ed))/floors)
        if any(v!=int(v) for v in step) or steps and step!=steps[0]:return None
        steps.append(tuple(map(int,step)))
    return steps[0]


def forward(e,ns):
    a,b=[ns[n] for n in e['nodes']]
    order='xyz' if e['type']=='beam' else 'zxy'
    return tuple(a[k] for k in order)<tuple(b[k] for k in order)


def pages(model):
    ns={n['id']:n for n in model['nodes']};groups=plan_groups(model)
    omitted={v[0][3] for g in groups for v in g['views'][1:]}
    for view in views(model):
        hx,vy,fixed,value,ids,es=view
        if fixed=='z' and value in omitted:continue
        pending=[(ids,es)]
        while pending:
            ids,es=pending.pop(0)
            if (len(ids)>20 or len(es)>30) and len(es)>1:
                axis=max([hx,vy],key=lambda k:len({ns[n][k] for n in ids}))
                ordered=sorted(es,key=lambda e:(sum(ns[n][axis] for n in e['nodes']),e['id']))
                for part in [ordered[:len(es)//2],ordered[len(es)//2:]]:
                    selected=set(n for e in part for n in e['nodes'])
                    pending.append(([n for n in ids if n in selected],part))
                isolated=[n for n in ids if not any(n in e['nodes'] for e in es)]
                if isolated:pending.append((isolated,[]))
                continue
            yield hx,vy,fixed,value,ids,es


def geometry_pages(model,folder,title,aliases=None,audit=False,visible=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);ns={n['id']:n for n in model['nodes']};spatial=model['coordinate_system']['dimension']=='3d';files=[]
    def draw(view,index):
        hx,vy,fixed,value,ids,elements=view
        nodes=[ns[n] for n in ids];xs=sorted({n[hx] for n in nodes});ys=sorted({n[vy] for n in nodes});dx=xs[-1]-xs[0];dy=ys[-1]-ys[0]
        scale=min(1050/dx if dx else math.inf,950/dy if dy else math.inf)
        lanes=[];positions=[]
        for a,b in zip(xs,xs[1:]):
            mid=(a+b-2*xs[0])*scale/2;w=face(28).getlength(difference(a,b));span=(mid-w/2-8,mid+w/2+8)
            for lane,occupied in enumerate(lanes):
                if not any(span[0]<r and l<span[1] for l,r in occupied):break
            else:lane=len(lanes);lanes.append([])
            lanes[lane].append(span);positions.append(lane)
        bottom=230+48*len(lanes)
        width=1900;height=max(850,math.ceil(dy*scale+340+bottom));s=Sheet(width,height)
        left,base=520,height-bottom
        def point(n):return left+(n[hx]-xs[0])*scale,base-(n[vy]-ys[0])*scale
        caption=title+' '+('平面图' if vy=='y' else '立面图')+f' {index:02}'
        if value is not None:
            caption+=f'（{fixed.upper()} = {number(value)} m）'
        else:caption+=f'（{hx.upper()}-Z 投影）'
        if fixed=='z':
            group=next(g for g in plan_groups(model) if g['views'][0][0][3]==value)
            if len(group['views'])>1:
                levels=sorted({n['z'] for n in ns.values()});floors=[levels.index(v[0][3]) for v in group['views']]
                caption=title+f' {floors[0]}~{floors[-1]} 层平面 {index:02}（Z = {number(value)} m）'
        s.text((45,55),caption,30,INK,True)
        s.text((left,base+70),hx.upper()+' = '+number(xs[0])+' m',28,DIM)
        origin=vy.upper()+' = '+number(ys[0])+' m'
        s.text((left-face(28).getlength(origin)-55,base+70),origin,28,DIM)
        for axis,vals in [(hx,xs),(vy,ys)]:
            for j,(a,b) in enumerate(zip(vals,vals[1:])):
                label=difference(a,b);horizontal=axis==hx
                if horizontal:
                    pa=left+(a-xs[0])*scale;pb=left+(b-xs[0])*scale;level=base+120+positions[j]*46
                    s.line((pa,base+60),(pa,level+8),DIM,1);s.line((pb,base+60),(pb,level+8),DIM,1);s.line((pa,level),(pb,level),DIM,1)
                    for x in [pa,pb]:s.line((x-5,level+6),(x+5,level-6),DIM,2)
                    s.text(((pa+pb)/2-face(28).getlength(label)/2,level-10),label,28,DIM)
                else:
                    pa=base-(a-ys[0])*scale;pb=base-(b-ys[0])*scale
                    label_width=face(28).getlength(label)
                    yy=(pa+pb)/2+10
                    for lane in range(8):
                        level=450-lane*(label_width+28)
                        box=(level-label_width-12,yy-28,level-12,yy+4)
                        if box[0]>=15 and not any(overlaps(box,bb,3) for bb in s.boxes):break
                    else:raise ValueError('Vertical dimensions need a detail sheet')
                    s.line((level-7,pa),(left-70,pa),DIM,1);s.line((level-7,pb),(left-70,pb),DIM,1);s.line((level,pa),(level,pb),DIM,1)
                    for y in [pa,pb]:s.line((level-6,y+5),(level+6,y-5),DIM,2)
                    s.text((level-label_width-12,yy),label,28,DIM)
        if spatial:
            for axis,vals in [(hx,xs),(vy,ys)]:
                previous=-math.inf
                for j,v in enumerate(vals,1):
                    pos=(v-vals[0])*scale
                    if pos-previous<85:continue
                    previous=pos
                    if axis==hx:
                        x=left+pos;s.line((x,215),(x,base+50),'#dddddd',1);s.circle((x,195),28,'#999999');s.text((x-24,204),axis.upper()+str(j),28,'#777777')
                    else:
                        y=base-pos;s.line((left-50,y),(width-140,y),'#dddddd',1);s.circle((width-110,y),28,'#999999');s.text((width-134,y+9),axis.upper()+str(j),28,'#777777')
        obstacles=[]
        for e in elements:
            a,b=[point(ns[n]) for n in e['nodes']];s.line(a,b)
            length=math.dist(a,b)
            if length<1e-8:raise ValueError('Degenerate projected member '+e['id'])
            ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length;c=(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)
            if not forward(e,ns):s.polygon([c,(c[0]-10*ux+4*uy,c[1]-10*uy-4*ux),(c[0]-10*ux-4*uy,c[1]-10*uy+4*ux)],INK,INK)
            for t in range(21):
                x=a[0]+(b[0]-a[0])*t/20;y=a[1]+(b[1]-a[1])*t/20;obstacles.append((x-7,y-7,x+7,y+7))
            release_ends={**({'i':{'axial':True},'j':{'axial':True}} if e['type'] in ['truss','brace'] else {}),**e.get('releases',{})}
            for end,release in release_ends.items():
                if any(release.values()):
                    sign=1 if end=='i' else -1;p=a if end=='i' else b;s.circle((p[0]+sign*ux*12,p[1]+sign*uy*12),5,INK)
        for n in nodes:
            p=point(n);s.circle(p,4,NODE,NODE);kind=support_kind(n,spatial)
            if kind:support(s,p,kind);obstacles.append((p[0]-25,p[1],p[0]+25,p[1]+52))
        for n in nodes:
            if visible is None or visible.get('nodes') is None or n['id'] in visible['nodes']:s.label(point(n),n['id']+('/'+aliases[n['id']] if aliases and n['id'] in aliases else ''),28,NODE,obstacles)
        for e in elements:
            if visible is not None and visible.get('elements') is not None and e['id'] not in visible['elements']:continue
            a,b=[point(ns[n]) for n in e['nodes']];s.label((a[0]*.63+b[0]*.37,a[1]*.63+b[1]*.37),e['id'],28,MARK,obstacles)
        return s
    pending=list(pages(model))
    while pending:
        view=pending.pop(0);index=len(files)+1
        try:s=draw(view,index)
        except ValueError:
            hx,vy,fixed,value,ids,es=view
            if len(es)<=1:raise
            axis=max([hx,vy],key=lambda k:len({ns[n][k] for n in ids}))
            ordered=sorted(es,key=lambda e:(sum(ns[n][axis] for n in e['nodes']),e['id']))
            parts=[]
            for group in [ordered[:len(es)//2],ordered[len(es)//2:]]:
                selected=set(n for e in group for n in e['nodes'])
                parts.append((hx,vy,fixed,value,[n for n in ids if n in selected],group))
            pending=parts+pending
            continue
        filename=f'drawing-{index:02}.png';render(s.root,folder/filename)
        if audit:s.save(folder/f'drawing-{index:02}.svg')
        files.append(filename)
    return files


def preview(path,output):
    """Render our small SVG vocabulary identically for contact-sheet review."""
    render(ET.parse(path).getroot(),output)

def render(root,output):
    im=Image.new('RGB',(int(root.get('width')),int(root.get('height'))),'white');d=ImageDraw.Draw(im)
    for el in root:
        tag=el.tag.split('}')[-1];a=el.attrib;color=a.get('stroke');fill=a.get('fill');w=round(float(a.get('stroke-width',1)))
        if tag=='line':d.line(tuple(float(a[k]) for k in ['x1','y1','x2','y2']),fill=color,width=w)
        elif tag=='circle':
            x,y,r=[float(a[k]) for k in ['cx','cy','r']];d.ellipse((x-r,y-r,x+r,y+r),fill=None if fill=='none' else fill,outline=color,width=w)
        elif tag=='polygon':d.polygon([tuple(map(float,p.split(','))) for p in a['points'].split()],fill=None if fill=='none' else fill,outline=color,width=w)
        elif tag=='text':d.text((float(a['x']),float(a['y'])),el.text,font=face(int(a['font-size']),a['font-family'].startswith('Noto')),fill=fill,anchor='ls')
    assert max(im.size)<=2000,im.size
    for el in root:
        if not el.tag.endswith('text'):continue
        font=face(int(el.get('font-size')),el.get('font-family').startswith('Noto'))
        sample=''.join(c for c in el.text if c.isalnum())
        box=font.getbbox(sample)
        assert (box[3]-box[1])*min(1,1568/max(im.size))>=14,('Small text at 1568 px',el.text,im.size)
    im.save(output,optimize=False,compress_level=9)
