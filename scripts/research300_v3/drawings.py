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
def difference(a,b):return number(float(Decimal(str(b))-Decimal(str(a))))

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
    def __init__(self,width,height,language='zh'):
        self.language=language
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
        if self.language=='en':
            from .languages import english
            s=english(s)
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
    if r==([True,True,True,False,False,False] if spatial else [True,True,True,True,False,True]):return 'pin'
    if not spatial and r==[False,True,True,True,False,True]:return 'roller'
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
        return [('x','z','y',model['nodes'][0]['y'],list(ns),elements)]
    corners=sorted({(n['x'],n['y']) for n in ns.values()})
    levels=sorted({n['z'] for n in ns.values()})
    if len(corners)==3 and len(ns)==3*len(levels):
        a=min(corners);b=max(corners,key=lambda p:p[0]);c=next(p for p in corners if p not in [a,b]);corners=[a,b,c];result=[]
        for z in levels[1:]:
            ids=[n['id'] for n in ns.values() if n['z']==z]
            result.append(('x','y','z',z,ids,[e for e in elements if set(e['nodes'])<=set(ids)]))
        for i,j in [(0,1),(1,2),(2,0)]:
            ids=[n['id'] for n in ns.values() if (n['x'],n['y']) in [corners[i],corners[j]]]
            result.append(('s','z','side',(corners[i],corners[j],chr(65+i),chr(65+j)),ids,[e for e in elements if set(e['nodes'])<=set(ids)]))
        return result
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
            if group['signature']==signature and numbering_step(group['views']+[(view,ordered)],ns,model) is not None:break
        else:
            group={'signature':signature,'views':[]};groups.append(group)
        group['views'].append((view,ordered))
    return groups


def numbering_step(views,ns,model):
    if len(views)<2:return None
    base,ids=views[0];from .presentation import floor_levels
    levels=floor_levels(model);steps=[]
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


def view_groups(model,visible=None):
    ns={n['id']:n for n in model['nodes']};groups=[]
    for view in views(model):
        hx,vy,fixed,value,ids,es=view
        if fixed=='z' and not es:continue
        coordinates=lambda n:(ns[n][hx],ns[n][vy])
        if hx=='s':groups.append(([view],None,True));continue
        ordered=sorted(ids,key=coordinates);index={n:i for i,n in enumerate(ordered)}
        signature=(hx,vy,[(coordinates(n),support_kind(ns[n],True) if vy=='z' else None) for n in ordered],sorted((tuple(index[n] for n in e['nodes']),str(e.get('releases',{})),e['type']) for e in es))
        if fixed=='z':
            # Elevation is omitted from a plan signature; every plan dimension remains.
            pass
        mark_nodes=set(ids)-{n for v in views(model) if v[1]=='z' for n in v[4]} if fixed=='z' and visible and visible.get('nodes') is not None else set(ids)
        has_marks=visible is None or any(visible.get(k) is None or set(mark_nodes if k=='nodes' else [e['id'] for e in es])&visible[k] for k in ['nodes','elements'])
        for old,old_signature,old_marks in groups:
            if signature==old_signature and not has_marks and not old_marks:old.append(view);break
        else:groups.append(([view],signature,has_marks))
    return [g if isinstance(g,list) else g[0] for g in groups]


def pages(model):
    for group in view_groups(model):yield group[0]


def elevation(value):
    if value==0:return '±0.000'
    label=number(value);return label+('.000' if '.' not in label else '0'*max(0,3-len(label.split('.')[1])))


def drawing_scale(model):
    ns=model['nodes'];extents={k:max(n[k] for n in ns)-min(n[k] for n in ns) for k in 'xyz'}
    side_widths=[math.dist(g[0][3][0],g[0][3][1]) for g in view_groups(model) if g[0][0]=='s']
    horizontal=max(extents['x'],extents['y'],*side_widths);vertical=max(extents['y'],extents['z'])
    scale=min(1050/horizontal if horizontal else math.inf,1250/vertical if vertical else math.inf)
    dense=any(b-a<45/scale for k in 'yz' for a,b in zip(sorted({n[k] for n in ns}),sorted({n[k] for n in ns})[1:]))
    return min(scale,520/horizontal if horizontal else math.inf) if dense else scale,dense


def geometry_pages(model,folder,title,aliases=None,audit=False,visible=None,language='zh',scale_hint=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);ns={n['id']:n for n in model['nodes']};spatial=model['coordinate_system']['dimension']=='3d';files=[]
    groups=view_groups(model,visible)
    # One drawing scale and origin for all plans/elevations of this structure.
    scale,dense=drawing_scale(model)
    if scale_hint is not None:scale=min(scale,scale_hint)
    def draw(view,index):
        hx,vy,fixed,value,ids,elements=view
        nodes=[ns[n] for n in ids]
        def abscissa(n):
            if hx!='s':return n[hx]
            a,b,_,_=value;length=math.dist(a,b);result=((n['x']-a[0])*(b[0]-a[0])+(n['y']-a[1])*(b[1]-a[1]))/length
            return 0. if abs(result)<1e-12 else result
        xs=sorted({abscissa(n) for n in (ns.values() if hx!='s' else nodes)});ys=sorted({n[vy] for n in (ns.values() if vy=='y' else nodes)});dx=xs[-1]-xs[0];dy=ys[-1]-ys[0]
        lanes=[];positions=[]
        for a,b in zip(xs,xs[1:]):
            mid=(a+b-2*xs[0])*scale/2;w=face(28).getlength(difference(a,b));span=(mid-w/2-8,mid+w/2+8)
            for lane,occupied in enumerate(lanes):
                if not any(span[0]<r and l<span[1] for l,r in occupied):break
            else:lane=len(lanes);lanes.append([])
            lanes[lane].append(span);positions.append(lane)
        bottom=230+48*len(lanes)
        width=2000;height=max(850,40*len(ys)+240 if vy=='z' else 0,math.ceil(dy*scale+340+bottom));s=Sheet(width,height,language)
        left,base=(1110 if dense else 520),height-bottom
        def point(n):return left+(abscissa(n)-xs[0])*scale,base-(n[vy]-ys[0])*scale
        group=next(g for g in groups if g[0]==view)
        all_axes={k:sorted({n[k] for n in ns.values()}) for k in 'xyz'}
        from .presentation import floor_levels
        levels=floor_levels(model)
        if fixed=='side':caption=value[2]+'~'+value[3]+' 侧面立面图'
        elif fixed=='z':
            floors=[levels.index(v[3]) for v in group]
            caption=(str(floors[0])+'~'+str(floors[-1])+' 层' if len(group)>1 else '屋面' if value==levels[-1] else str(floors[0])+' 层')+'平面图'
        elif value is None:caption='空间杆件'+('正' if hx=='x' else '侧')+'立面图'
        elif spatial:
            labels=[str(all_axes[fixed].index(v[3])+1) if fixed=='x' else chr(65+all_axes[fixed].index(v[3])) for v in group]
            caption=(labels[0]+'~'+labels[-1] if len(labels)>1 else labels[0])+' 轴立面图'+('（各轴相同）' if len(labels)>1 else '')
        else:caption='梁布置图' if all(e['type']=='beam' for e in elements) else '桁架立面图' if all(e['type'] in ['truss','brace'] for e in elements) else '框架立面图'
        s.text((45,55),caption,30,INK,True)
        # The origins are ordinary drawing annotations, separate from the title.
        if fixed in 'xyz' and value is not None:
            location=number(value)+('~'+number(group[-1][3]) if len(group)>1 else '')
            s.text((45,105),fixed.upper()+' = '+location+' m',28,DIM)
        if hx!='s':s.text((left,base+70),hx.upper()+' = '+number(xs[0])+' m',28,DIM)
        # Keep dense elevation callouts in physical order, even when their
        # lettering needs vertical leaders to clear nearby elevations.
        level_positions={};previous_y=130
        for level_value in reversed(ys):
            yy=max(base-(level_value-ys[0])*scale-8,previous_y+40)
            level_positions[level_value]=yy;previous_y=yy
        shift=max(0,previous_y-(height-50))
        level_positions={v:y-shift for v,y in level_positions.items()}
        def level_label(value,y):
            label='标高 '+elevation(value);yy=level_positions[value]
            s.polygon([(width-275,y),(width-257,y-12),(width-293,y-12)],DIM)
            if abs(yy-(y-8))>1e-8:s.line((width-257,y-12),(width-252,yy-10),DIM,1)
            s.text((width-250,yy),label,28,DIM,True)
        if vy=='z':
            level_label(ys[0],base)
        else:
            origin=vy.upper()+' = '+number(ys[0])+' m';s.text((left-face(28).getlength(origin)-55,base+70),origin,28,DIM)
        for axis,vals in [(hx,xs),(vy,ys)]:
            if axis=='s':continue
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
                        level=left-70-lane*(label_width+28)
                        box=(level-label_width-12,yy-28,level-12,yy+4)
                        if box[0]>=15 and not any(overlaps(box,bb,3) for bb in s.boxes):break
                    else:raise ValueError(('Vertical dimensions need space',label,xs,ys,left,s.boxes))
                    s.line((level-7,pa),(left-70,pa),DIM,1);s.line((level-7,pb),(left-70,pb),DIM,1);s.line((level,pa),(level,pb),DIM,1)
                    for y in [pa,pb]:s.line((level-6,y+5),(level+6,y-5),DIM,2)
                    s.text((level-label_width-12,yy),label,28,DIM)
        tower_plan=vy=='y' and len({(n['x'],n['y']) for n in ns.values()})==3
        if tower_plan:
            corners=sorted(nodes,key=lambda n:n['x']);corners=[corners[0],corners[-1],corners[1]]
            for j,n in enumerate(corners):
                x,y=point(n);cx,cy=(x-65,y) if j==0 else (x+65,y) if j==1 else (x,y-65)
                label=chr(65+j);s.circle((cx,cy),30,'#999999');s.text((cx-face(28).getlength(label)/2,cy+9),label,28,'#777777')
        if spatial and not tower_plan:
            for axis,vals in [(hx,xs),(vy,ys)]:
                for j,v in enumerate(vals):
                    pos=(v-vals[0])*scale
                    if axis==hx:
                        x=left+pos
                        label=(value[2+j] if hx=='s' else str(all_axes[axis].index(v)+1) if axis=='x' else chr(65+all_axes[axis].index(v)))
                        s.line((x,215),(x,base+50),'#dddddd',1);s.circle((x,195),30,'#999999')
                        s.text((x-face(28).getlength(label)/2,204),label,28,'#777777')
                    elif axis=='y':
                        y=base-pos;label=chr(65+all_axes[axis].index(v));s.line((left-50,y),(width-140,y),'#dddddd',1);s.circle((width-110,y),30,'#999999');s.text((width-110-face(28).getlength(label)/2,y+9),label,28,'#777777')
        if vy=='z':
            for v in ys[1:]:
                y=base-(v-ys[0])*scale
                s.line((left-40,y),(width-295,y),'#dddddd',1)
                level_label(v,y)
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
            if kind and (vy=='z' or not any(g[0][1]=='z' for g in groups)):support(s,p,kind);obstacles.append((p[0]-25,p[1],p[0]+25,p[1]+52))
        for n in nodes:
            if fixed=='z' and visible and visible.get('nodes') is not None and any(n['id'] in v[4] for v in views(model) if v[1]=='z'):continue
            if visible is None or visible.get('nodes') is None or n['id'] in visible['nodes']:s.label(point(n),n['id']+('/'+aliases[n['id']] if aliases and n['id'] in aliases else ''),28,NODE,obstacles)
        for e in elements:
            if visible is not None and visible.get('elements') is not None and e['id'] not in visible['elements']:continue
            a,b=[point(ns[n]) for n in e['nodes']];s.label((a[0]*.63+b[0]*.37,a[1]*.63+b[1]*.37),e['id'],28,MARK,obstacles)
        return s
    for group in groups:
        view=group[0];index=len(files)+1;s=draw(view,index)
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
    # Dimension extensions stop at lettering, as on a drafted sheet.
    for el in root:
        if not el.tag.endswith('text'):continue
        a=el.attrib;p=(float(a['x']),float(a['y']));font=face(int(a['font-size']),a['font-family'].startswith('Noto'))
        box=d.textbbox(p,el.text,font=font,anchor='ls');d.rectangle((box[0]-3,box[1]-2,box[2]+3,box[3]+2),fill='white')
        d.text(p,el.text,font=font,fill=a['fill'],anchor='ls')
    assert max(im.size)<=2000,im.size
    for el in root:
        if not el.tag.endswith('text'):continue
        font=face(int(el.get('font-size')),el.get('font-family').startswith('Noto'))
        sample=''.join(c for c in el.text if c.isalnum())
        box=font.getbbox(sample)
        assert (box[3]-box[1])*min(1,1568/max(im.size))>=14,('Small text at 1568 px',el.text,im.size)
    im.save(output,optimize=False,compress_level=9)
