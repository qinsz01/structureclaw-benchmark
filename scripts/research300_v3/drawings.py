"""Dimensioned, visible-only SVG sheets; PNG previews are review artifacts."""
from decimal import Decimal
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image,ImageDraw,ImageFont

INK='#202020';NODE='#075985';DIM='#805020';MARK='#505050';SUPPORT='#000000'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
CJK='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
DOFS=['ux','uy','uz','rx','ry','rz']
def number(v):return format(v,'.15g')
def difference(a,b):return str(Decimal(str(b))-Decimal(str(a))).rstrip('0').rstrip('.') if '.' in str(Decimal(str(b))-Decimal(str(a))) else str(Decimal(str(b))-Decimal(str(a)))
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
        if len(bearings)==4 and min(b['x']-a['x'] for a,b in zip(bearings,bearings[1:]))<(bearings[-1]['x']-bearings[0]['x'])*.22:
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


def geometry_pages(model,folder,title,aliases=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);ns={n['id']:n for n in model['nodes']};spatial=model['coordinate_system']['dimension']=='3d';files=[]
    for index,(hx,vy,fixed,value,ids,elements) in enumerate(views(model),1):
        nodes=[ns[n] for n in ids];xs=sorted({n[hx] for n in nodes});ys=sorted({n[vy] for n in nodes});dx=xs[-1]-xs[0];dy=ys[-1]-ys[0]
        scale=1900/max(dx,1) if dx else 1600/max(dy,1)
        if dx>0 and dy>0:scale=min(1900/max(dx,1),1600/max(dy,1))
        scale=max(scale,85) if max(dx,dy)<24 else scale
        lanes=[];positions=[]
        for a,b in zip(xs,xs[1:]):
            mid=(a+b-2*xs[0])*scale/2;w=face(18).getlength(difference(a,b));span=(mid-w/2-8,mid+w/2+8)
            for lane,occupied in enumerate(lanes):
                if not any(span[0]<r and l<span[1] for l,r in occupied):break
            else:lane=len(lanes);lanes.append([])
            lanes[lane].append(span);positions.append(lane)
        bottom=230+46*len(lanes)
        dim_right=max([85,*[face(18).getlength(difference(a,b))+20 for a,b in zip(ys,ys[1:])]])
        extra=dim_right-85
        width=max(1200,math.ceil(dx*scale+700))+math.ceil(extra);height=max(600,math.ceil(dy*scale+340+bottom));s=Sheet(width,height)
        # Fixed baselines leave dimension chains and label leaders outside the
        # structural view. Both plotted axes use the same scale.
        left,base=370+extra,height-bottom
        def point(n):return left+(n[hx]-xs[0])*scale,base-(n[vy]-ys[0])*scale
        caption=title+' '+('平面图' if vy=='y' else '立面图')+f' {index:02}'
        s.text((45,55),caption,28,INK,True)
        s.text((45,105),hx.upper()+'-'+vy.upper()+' / '+(fixed.upper()+'='+number(value)+' m' if value is not None else 'DETAIL'),20,DIM)
        # Chained dimensions include an explicit coordinate origin, even for
        # a nonzero local minimum; no ordinate or dimension-key table exists.
        s.text((left, height-55),hx.upper()+'0='+number(xs[0])+' m',20,DIM)
        s.text((45,155),vy.upper()+'0='+number(ys[0])+' m',20,DIM)
        for axis,vals in [(hx,xs),(vy,ys)]:
            for j,(a,b) in enumerate(zip(vals,vals[1:])):
                label=difference(a,b);horizontal=axis==hx
                if horizontal:
                    pa=left+(a-xs[0])*scale;pb=left+(b-xs[0])*scale;level=base+120+positions[j]*46
                    s.line((pa,base+60),(pa,level+8),DIM,1);s.line((pb,base+60),(pb,level+8),DIM,1);s.line((pa,level),(pb,level),DIM,1)
                    for x in [pa,pb]:s.line((x-5,level+6),(x+5,level-6),DIM,2)
                    s.text(((pa+pb)/2-face(18).getlength(label)/2,level-10),label,18,DIM)
                else:
                    pa=base-(a-ys[0])*scale;pb=base-(b-ys[0])*scale;level=220+extra-(j%2)*120
                    s.line((level-7,pa),(left-70,pa),DIM,1);s.line((level-7,pb),(left-70,pb),DIM,1);s.line((level,pa),(level,pb),DIM,1)
                    for y in [pa,pb]:s.line((level-6,y+5),(level+6,y-5),DIM,2)
                    # Very close elevations have separate outward leaders.
                    yy=None
                    for step in range(math.ceil(height/32)):
                        for sign in [-1,1]:
                            candidate=(pa+pb)/2+sign*step*32
                            box=(dim_right-face(18).getlength(label),candidate-22,dim_right,candidate+4)
                            if box[1]>=170 and box[3]<=height-80 and not any(overlaps(box,bb,3) for bb in s.boxes):yy=candidate;break
                        if yy is not None:break
                    assert yy is not None,'Unplaced vertical dimension'
                    s.line((level, (pa+pb)/2),(dim_right+5,yy-8),DIM,1)
                    s.text((dim_right-face(18).getlength(label),yy),label,18,DIM)
        if spatial:
            for axis,vals in [(hx,xs),(vy,ys)]:
                previous=-math.inf
                for j,v in enumerate(vals,1):
                    pos=(v-vals[0])*scale
                    if pos-previous<85:continue
                    previous=pos
                    if axis==hx:
                        x=left+pos;s.line((x,215),(x,base+50),'#dddddd',1);s.circle((x,195),18,'#999999');s.text((x-15,201),axis.upper()+str(j),14,'#777777')
                    else:
                        y=base-pos;s.line((left-50,y),(width-140,y),'#dddddd',1);s.circle((width-110,y),18,'#999999');s.text((width-125,y+6),axis.upper()+str(j),14,'#777777')
        obstacles=[]
        for e in elements:
            a,b=[point(ns[n]) for n in e['nodes']];s.line(a,b)
            length=math.dist(a,b)
            if length<1e-8:raise ValueError('Degenerate projected member '+e['id'])
            ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length;c=(a[0]*.4+b[0]*.6,a[1]*.4+b[1]*.6)
            s.polygon([c,(c[0]-10*ux+4*uy,c[1]-10*uy-4*ux),(c[0]-10*ux-4*uy,c[1]-10*uy+4*ux)],INK,INK)
            for t in range(21):
                x=a[0]+(b[0]-a[0])*t/20;y=a[1]+(b[1]-a[1])*t/20;obstacles.append((x-7,y-7,x+7,y+7))
            release_ends={**({'i':{'axial':True},'j':{'axial':True}} if e['type'] in ['truss','brace'] else {}),**e.get('releases',{})}
            for end,release in release_ends.items():
                if any(release.values()):
                    sign=1 if end=='i' else -1;p=a if end=='i' else b;s.circle((p[0]+sign*ux*12,p[1]+sign*uy*12),5,INK)
        for n in nodes:
            p=point(n);s.circle(p,4,NODE,NODE);kind=support_kind(n,spatial)
            if kind:support(s,p,kind);obstacles.append((p[0]-25,p[1],p[0]+25,p[1]+52))
        for n in nodes:s.label(point(n),n['id']+('/'+aliases[n['id']] if aliases and n['id'] in aliases else ''),18,NODE,obstacles)
        for e in elements:
            a,b=[point(ns[n]) for n in e['nodes']];s.label((a[0]*.63+b[0]*.37,a[1]*.63+b[1]*.37),e['id'],16,MARK,obstacles)
        filename=f'drawing-{index:02}.svg';s.save(folder/filename);files.append(filename)
    return files


def preview(path,output):
    """Render our small SVG vocabulary identically for contact-sheet review."""
    root=ET.parse(path).getroot();im=Image.new('RGB',(int(root.get('width')),int(root.get('height'))),'white');d=ImageDraw.Draw(im)
    for el in root:
        tag=el.tag.split('}')[-1];a=el.attrib;color=a.get('stroke');fill=a.get('fill');w=round(float(a.get('stroke-width',1)))
        if tag=='line':d.line(tuple(float(a[k]) for k in ['x1','y1','x2','y2']),fill=color,width=w)
        elif tag=='circle':
            x,y,r=[float(a[k]) for k in ['cx','cy','r']];d.ellipse((x-r,y-r,x+r,y+r),fill=None if fill=='none' else fill,outline=color,width=w)
        elif tag=='polygon':d.polygon([tuple(map(float,p.split(','))) for p in a['points'].split()],fill=None if fill=='none' else fill,outline=color,width=w)
        elif tag=='text':d.text((float(a['x']),float(a['y'])),el.text,font=face(int(a['font-size']),a['font-family'].startswith('Noto')),fill=fill,anchor='ls')
    im.save(output)
