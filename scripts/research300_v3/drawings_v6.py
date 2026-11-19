"""Deterministic construction sheets for the isolated L4 drawing experiment.

Dimensions, connectivity, sections, supports and loading are issued as pixels.
The accompanying text contains only conventions and the answer contract.
"""
from pathlib import Path
import csv
import hashlib
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
CJK_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'


@lru_cache(maxsize=64)
def font(size):
    path = CJK_FONT if Path(CJK_FONT).is_file() else FONT
    return ImageFont.truetype(path, size)


def number(value):
    return format(value, '.12g') if isinstance(value, (int, float)) else str(value)


class MarkLabels:
    """Deterministic collision-free marks with explicit attachment leaders."""
    def __init__(self,draw,bounds):self.draw=draw;self.bounds=bounds;self.boxes=[]

    def put(self,text,origin,preferred,color='black',size=22):
        d=self.draw;f=font(size);left,top,right,bottom=self.bounds
        for shift in range(30):
            for dx,dy in ((dx,dy) for dx in (0,-65,65,-130,130,-195,195)
                          for dy in (-30*shift,30*shift)):
                x,y=preferred[0]+dx,preferred[1]+dy
                b=d.textbbox((x,y),text,font=f);box=(b[0]-4,b[1]-3,b[2]+4,b[3]+3)
                if box[0]<left or box[1]<top or box[2]>right or box[3]>bottom:continue
                if any(box[0]<q[2]+5 and q[0]<box[2]+5 and box[1]<q[3]+4 and q[1]<box[3]+4 for q in self.boxes):continue
                self.boxes.append(box)
                target=(min(max(origin[0],box[0]),box[2]),min(max(origin[1],box[1]),box[3]))
                d.line((*origin,*target),fill='#70808e',width=1)
                d.rectangle(box,fill='white');d.text((x,y),text,fill=color,font=f)
                return
        raise ValueError('A construction mark needs a detail sheet: '+text)


class Sheets:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.files = []
        self.labels = []

    def save(self, name, img, labels):
        file = self.folder / name
        img.save(file, optimize=False, compress_level=9)
        self.files.append(file)
        self.labels.append({'path': name, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                            'size': list(img.size), 'visibleLabels': labels})

    def table(self, stem, title, headings, rows, page_size=30):
        rows = [[number(v) for v in row] for row in rows]
        assert all(len(row) == len(headings) for row in rows)
        probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
        sizes=[max(probe.textbbox((0,0),str(row[j]),font=font(25))[2]
                   for row in [headings,*rows])+38 for j in range(len(headings))]
        if sum(sizes)+100>2000:
            # Keep the first identifying field and a common drawing row number
            # on every horizontal continuation; never shrink the print size.
            parts=[];part=[];used=sizes[0]+110
            for j in range(1,len(headings)):
                if part and used+sizes[j]>1900:
                    parts.append(part);part=[];used=sizes[0]+110
                if used+sizes[j]>1900:raise ValueError('A single table cell needs a shorter drawing continuation')
                part.append(j);used+=sizes[j]
            if part:parts.append(part)
            for i,columns in enumerate(parts,1):
                self.table(f'{stem}-part{i}',f'{title} | part {i}/{len(parts)}',
                           ['Row',headings[0],*[headings[j] for j in columns]],
                           [[str(k+1),row[0],*[row[j] for j in columns]] for k,row in enumerate(rows)],page_size)
            return
        for page, start in enumerate(range(0, max(1, len(rows)), page_size), 1):
            part = rows[start:start+page_size]
            body = font(25)
            probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
            widths = [max(probe.textbbox((0,0), str(row[j]), font=body)[2]
                          for row in [headings, *part])+38 for j in range(len(headings))]
            width = max(1300, int(sum(widths)+100))
            height = 205+52*(len(part)+1)
            img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(img)
            caption = f'{title} | {page} | rows {start+1}-{start+len(part)}'
            draw.text((50,25), caption, fill='black', font=font(34))
            draw.text((50,85), 'Dimensions: m unless marked mm. Forces: kN. Distributed loads: kN/m.',
                      fill='black', font=font(23))
            labels = [caption, *map(str,headings)]
            y = 145
            for i, row in enumerate([headings, *part]):
                x = 50
                if i == 0:
                    draw.rectangle((50,y,width-50,y+52),fill='#e7ecf0')
                for j, text in enumerate(row):
                    draw.rectangle((x,y,x+widths[j],y+52),outline='#70808e',width=1)
                    draw.text((x+12,y+7),str(text),fill='black',font=body)
                    labels.append(str(text))
                    x += widths[j]
                y += 52
            self.save(f'{stem}-{page:02}.png',img,labels)

    def elevation(self, role, model, groups):
        assert model['coordinate_system']['dimension'] == '2d', 'Only verified planar sheets are implemented'
        nodes = {n['id']: n for n in model['nodes']}
        assert len({n['y'] for n in nodes.values()})==1, 'Nonplanar setting out is not implemented'
        supported={'id','nodes','type','material','section','rotation_angle'}
        assert all(set(e)<=supported for e in model['elements']), 'Unsupported member attributes need drawing review'
        xs = sorted({n['x'] for n in nodes.values()})
        zs = sorted({n['z'] for n in nodes.values()})
        # Coordinate-proportional drawings plus exact station/level schedules.
        scale = min(135.,1500/max(xs[-1]-xs[0],1.),1450/max(zs[-1]-zs[0],1.))
        W = max(1600, int((xs[-1]-xs[0])*scale+450))
        H = max(900, int((zs[-1]-zs[0])*scale+500))
        img = Image.new('RGB',(W,H),'white')
        d = ImageDraw.Draw(img)
        title = f'{role.upper()} | elevation on Y = {number(nodes[next(iter(nodes))]["y"])} | positive Z up'
        d.text((50,25),title,fill='black',font=font(36))
        d.text((50,90),'Exact station and level labels are given in the setting-out schedule. Crossings without a joint dot are unconnected.',
               fill='black',font=font(22))
        def xy(n):
            return (230+(n['x']-xs[0])*scale,H-210-(n['z']-zs[0])*scale)
        for i,x in enumerate(xs):
            px=230+(x-xs[0])*scale
            d.line((px,180,px,H-165),fill='#cdd6dc',width=1)
            # Dense intermediate stations are identified in the setting-out table.
            if len(xs)<11 or i%2==0:
                d.text((px,H-150),f'X{i+1}',fill='#455968',font=font(20),anchor='mt')
        last_level_y=math.inf
        for i,z in enumerate(zs):
            py=H-210-(z-zs[0])*scale
            if last_level_y-py<30:
                continue  # Closely spaced camber levels remain exact in the schedule.
            last_level_y=py
            d.line((175,py,W-70,py),fill='#cdd6dc',width=1)
            d.text((155,py),f'Z{i+1}',fill='#455968',font=font(22),anchor='rm')
        labels=[title]
        annotations=[]
        for e in model['elements']:
            a,b=[xy(nodes[n]) for n in e['nodes']]
            color='#204763' if e['type'] not in ('truss','brace') else '#326d54'
            d.line((*a,*b),fill=color,width=5)
            dx,dy=b[0]-a[0],b[1]-a[1]
            L=math.hypot(dx,dy)
            offset=(-dy/L*15,dx/L*15)
            label=e['id']
            midpoint=((a[0]+b[0])/2,(a[1]+b[1])/2)
            preferred=(midpoint[0]+17,midpoint[1]-16) if abs(dy)>abs(dx) else (midpoint[0]-30,midpoint[1]-43)
            annotations.append((label,midpoint,preferred,'#183344'))
            labels.append(label)
        for n in nodes.values():
            x,y=xy(n)
            d.ellipse((x-5,y-5,x+5,y+5),fill='black')
            if all(n['restraints'][j] for j in (0,2,4)):
                d.line((x-20,y+10,x+20,y+10),fill='black',width=5)
                for dx in (-18,-6,6,18):
                    d.line((x+dx,y+10,x+dx-9,y+24),fill='black',width=2)
            elif n['restraints'][0] and n['restraints'][2]:
                d.polygon([(x,y+8),(x-14,y+34),(x+14,y+34)],outline='black',width=2)
            elif n['restraints'][2]:
                d.ellipse((x-11,y+10,x+11,y+32),outline='black',width=2)
            annotations.append((n['id'],(x,y),(x+9,y+2),'black'))
            labels.append(n['id'])
        marks=MarkLabels(d,(175,185,W-45,H-172))
        for label,origin,preferred,color in annotations:marks.put(label,origin,preferred,color)
        d.text((50,H-65),'Support glyphs are schematic; the six-DOF support schedule governs. Node dots, member IDs and dimensions govern.',
               fill='black',font=font(22))
        self.save(role+'-elevation.png',img,labels)
        self.table(role+'-stations',role.upper()+' | setting out',
                   ['Station','X (m)','Level','Z (m)'],
                   [[f'X{i+1}',x,'',''] for i,x in enumerate(xs)]+
                   [['','',f'Z{i+1}',z] for i,z in enumerate(zs)])
        self.table(role+'-joints',role.upper()+' | joint locations and restraints',
                   ['Joint','X station','Z level','Y (m)','Fixed DOFs (others free)'],
                   [[n['id'],f'X{xs.index(n["x"])+1}',f'Z{zs.index(n["z"])+1}',n['y'],
                     ','.join(k for k,fixed in zip(('ux','uy','uz','rx','ry','rz'),n['restraints']) if fixed) or '-']
                    for n in nodes.values()])
        membership={eid:g['id'] for g in groups if g['model']==role for eid in g['members']}
        self.table(role+'-members',role.upper()+' | member and section marks',
                   ['Member','i joint','j joint','Member type','Material','Section group','Nominal section','Rotation (deg)'],
                   [[e['id'],*e['nodes'],e['type'],e['material'],membership[e['id']],e['section'],e.get('rotation_angle',0)]
                    for e in model['elements']])

    def plan(self, upper, source):
        xs=sorted({n['x'] for n in upper['nodes']})
        width=min(2000,max(1400, int((xs[-1]-xs[0])*42+350)))
        img=Image.new('RGB',(width,800),'white')
        d=ImageDraw.Draw(img)
        d.text((50,25),'UPPER | plan and loaded strips/panels',fill='black',font=font(36))
        scale=(width-330)/max(xs[-1]-xs[0],1)
        x=lambda v: 180+(v-xs[0])*scale
        d.line((x(xs[0]),480,x(xs[-1]),480),fill='#204763',width=7)
        labels=[]
        for n in upper['nodes']:
            d.ellipse((x(n['x'])-4,476,x(n['x'])+4,484),fill='black')
            labels.append(n['id'])
        marks=MarkLabels(d,(100,490,width-45,650))
        for n in upper['nodes']:
            marks.put(n['id'],(x(n['x']),480),(x(n['x'])-12,506),size=22)
        for i,z in enumerate(source['rules']['zones']):
            a,b=x(z['startX']),x(z['endX'])
            if source['kind']=='panel-edges':
                d.line((a,160,a,480),fill='#8c99a0',width=2)
                d.text(((a+b)/2,145),z['id'],fill='black',font=font(25),anchor='mt')
            else:
                d.rectangle((a,220,b,480),outline='#455968',width=3)
                d.text(((a+b)/2,240),z['id'],fill='black',font=font(28),anchor='mt')
                d.text(((a+b)/2,300),f"X {number(z['startX'])} to {number(z['endX'])} m",fill='black',font=font(23),anchor='mt')
                if 'widthM' in z:
                    d.text(((a+b)/2,355),f"width {number(z['widthM'])} m",fill='black',font=font(23),anchor='mt')
        if source['kind']=='panel-edges':
            for panel in source['panels']:
                x0,x1,y0,y1=panel['bounds'];a,b=x(x0),x(x1)
                d.rectangle((a,245,b,480),outline='#455968',width=3)
                d.text(((a+b)/2,275),panel['id'],fill='black',font=font(28),anchor='mt')
                d.text(((a+b)/2,335),f'Y {number(y0)} to {number(y1)} m',fill='black',font=font(23),anchor='mt')
            d.text((50,675),'Panels load the drawn beam edge; the other three edges have external bearings.',fill='black',font=font(23))
        d.text((50,725),'The load schedules define pressure, tributary boundaries and external bearings. This plan is schematic in Y.',
               fill='black',font=font(23))
        self.save('upper-load-plan.png',img,labels)


def render(folder, ref, public_source):
    """Draw all physical inputs; return a maintainer-only rendering inventory."""
    s=Sheets(folder)
    for role in ('primary','upper'):
        s.elevation(role,ref[role+'Template'],ref['designGroups'])
    s.plan(ref['upperTemplate'],ref['loadSource'])
    # Tables are drawing schedules. No CSV or numeric model accompanies them.
    for name in ('design-options','interfaces','panels','load-zones'):
        p=Path(public_source)/(name+'.csv')
        if p.is_file():
            rows=list(csv.reader(p.read_text().splitlines()))
            s.table(name,name.replace('-',' ').upper(),rows[0],rows[1:])
    scopes=ref['metricSpecifications']
    rows=[]
    for key,spec in scopes.items():
        if spec['kind']=='relative-deflection':
            rows += [[key,span['id'],' '.join(span['ends']),' '.join(span['points'])]
                     for span in spec['spans']]
        elif spec['kind']=='interstory-drift':
            rows += [[key,pair['id'],' '.join(pair['ends']),''] for pair in spec['pairs']]
        elif spec['kind']=='reference-displacement':
            rows += [[key,'reference-bearing chord',' '.join(spec['referenceNodes']),
                      'L='+number(spec['referenceLengthM'])+' m; joints '+' '.join(spec['nodes'])]]
        else:
            rows += [[key,'member end cuts',' '.join(spec['members']),'i/right and j/left']]
    # Long member/node sets are split into separate rows, preserving exact text.
    expanded=[]
    for row in rows:
        if max(map(len,row))>62:
            import textwrap
            cols=[textwrap.wrap(v,62) or [''] for v in row]
            expanded += [[c[i] if i<len(c) else '' for c in cols] for i in range(max(map(len,cols)))]
        else:
            expanded.append(row)
    s.table('checking-scopes','CHECKING SCOPES',['Metric','Scope','Ends / members','Check joints / notes'],expanded)
    action=ref['loadRules']['equipmentAction']
    s.table('equipment','PRIMARY | equipment action in W',
            ['X (m)','Fx (kN)','Fy (kN)','Location / distribution'],
            [[action['positionX'],action['fxKN'],action['fyKN'],'Nearest interface joints on either side; lever rule']])
    return s.labels
