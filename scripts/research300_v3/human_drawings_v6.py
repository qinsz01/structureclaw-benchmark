"""Deterministic dimensioned engineering drawings, without node/edge schedules."""
from pathlib import Path
import hashlib
import math
from PIL import Image,ImageDraw
from .drawings_v6 import font,MarkLabels,Sheets

INK='#193649';GREY='#b4c1c8';RED='#a83628'


def mm(x):return format(x*1000,'.3f').rstrip('0').rstrip('.')
def level(x):return f'{x:+.4f}'.rstrip('0').rstrip('.')


class Drawing:
    def __init__(self,folder,en):self.folder=Path(folder);self.en=en;self.pages=[]
    def word(self,zh,en):return en if self.en else zh
    def page(self,title,height=1280):
        im=Image.new('RGB',(2200,height),'white');d=ImageDraw.Draw(im)
        d.rectangle((20,20,2180,height-20),outline=INK,width=2)
        d.text((60,42),title,font=font(34),fill=INK)
        d.text((60,100),self.word('尺寸单位：mm；标高：m。尺寸优先，不得量图。','Dimensions mm; elevations m. Figured dimensions govern.'),font=font(24),fill=INK)
        d.text((60,height-66),self.word('结构设计委托图 | 实心圆为连接；无圆点交叉不连接','STRUCTURAL DESIGN ISSUE | solid dot = joint; unmarked crossings unconnected'),font=font(23),fill=INK)
        return im,d
    def save(self,stem,im):
        name=f'{len(self.pages)+1:02}-{stem}.png';p=self.folder/name;im.save(p,compress_level=9)
        self.pages.append(dict(path=name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=list(im.size)))
    def arrow(self,d,a,b,label=None):
        d.line((*a,*b),fill=RED,width=3);v=(b[0]-a[0],b[1]-a[1]);L=math.hypot(*v)
        if L:
            u=(v[0]/L,v[1]/L);q=(-u[1],u[0])
            d.polygon([b,(b[0]-14*u[0]+6*q[0],b[1]-14*u[1]+6*q[1]),(b[0]-14*u[0]-6*q[0],b[1]-14*u[1]-6*q[1])],fill=RED)
        if label:d.text(((a[0]+b[0])/2,(a[1]+b[1])/2-25),label,fill=RED,font=font(21),anchor='mm')
    def support(self,d,x,y,restraints,plane='xz'):
        r=restraints
        fixed=all(r) or all(r[k] for k in (0,2,4)) and plane=='xz'
        if fixed:
            d.line((x-22,y+11,x+22,y+11),fill=INK,width=4)
            for dx in (-20,-10,0,10,20):d.line((x+dx,y+11,x+dx-10,y+25),fill=INK,width=2)
        elif any(r[k] for k in ((0,2) if plane=='xz' else (0,1,2))):
            d.polygon([(x,y+3),(x-18,y+30),(x+18,y+30)],outline=INK,width=3)
            if not r[0] or not r[2]:
                for dx in (-11,11):d.ellipse((x+dx-4,y+32,x+dx+4,y+40),outline=INK,width=2)
            else:d.line((x-23,y+34,x+23,y+34),fill=INK,width=2)
    def view(self,ref,role,axes,fixed_axis,fixed_value,stem):
        model=ref[role+'Template'];nodes={n['id']:n for n in model['nodes']}
        subset={i:n for i,n in nodes.items() if abs(n[fixed_axis]-fixed_value)<1e-8}
        elements=[e for e in model['elements'] if all(n in subset for n in e['nodes'])]
        if not elements:return
        a,b=axes;xs=sorted({n[a] for n in subset.values()});ys=sorted({n[b] for n in subset.values()})
        title=self.word('主体' if role=='primary' else '分配主梁','PRIMARY' if role=='primary' else 'DISTRIBUTION GIRDER')
        title+=' | '+self.word('平面' if b=='y' else '立面','PLAN' if b=='y' else 'ELEVATION')+f' | {fixed_axis.upper()}={level(fixed_value)} m'
        height=1400 if len(ys)>8 else 1280;im,d=self.page(title,height)
        scale=min(1600/max(xs[-1]-xs[0],1),760/max(ys[-1]-ys[0],1))
        ox=240;oy=height-270
        pos=lambda n:(ox+(n[a]-xs[0])*scale,oy-(n[b]-ys[0])*scale)
        positions={i:pos(n) for i,n in subset.items()}
        # Dimension chains are setting-out dimensions, never coordinate tables.
        for i,x in enumerate(xs):
            px=ox+(x-xs[0])*scale;d.line((px,180,px,oy+125),fill=GREY,width=1)
            d.ellipse((px-17,oy+130,px+17,oy+164),outline=INK,width=2)
            d.text((px,oy+147),str(i+1),font=font(19),anchor='mm',fill=INK)
            if i:
                last=ox+(xs[i-1]-xs[0])*scale;y=oy+72
                d.line((last,y,px,y),fill=INK,width=1)
                for q in (last,px):d.line((q-5,y+6,q+5,y-6),fill=INK,width=2)
                # Stagger dense dimensions; text does not touch the structure.
                d.text(((last+px)/2,y+(-18 if i%2 else 23)),mm(x-xs[i-1]),font=font(20),anchor='mm',fill=INK)
        regular=len(ys)<9 and (len(ys)<2 or min(b-a for a,b in zip(ys,ys[1:]))*scale>=36)
        if regular:
            for i,y in enumerate(ys):
                py=oy-(y-ys[0])*scale;d.line((150,py,1960,py),fill=GREY,width=1)
                d.text((2000,py),level(y) if b=='z' else mm(y),font=font(23),anchor='lm',fill=INK)
        labels=MarkLabels(d,(60,160,2120,oy+15))
        for e in elements:
            p,q=[positions[n] for n in e['nodes']];axial=e['type'] in ('truss','brace')
            d.line((*p,*q),fill='#33785d' if axial else INK,width=4)
            midpoint=((p[0]+q[0])/2,(p[1]+q[1])/2)
            mark=ref['humanMarks'][role][e['id']]
            if e.get('rotation_angle',0)%180:mark+=self.word('（平放）',' (flat)')
            labels.put(mark,midpoint,(midpoint[0]+8,midpoint[1]-32),size=19)
        for nid,n in subset.items():
            x,y=positions[nid];d.ellipse((x-4,y-4,x+4,y+4),fill=INK)
            if b=='z':self.support(d,x,y,n['restraints'])
            if not regular:labels.put(level(n['z']), (x,y),(x+8,y+9),size=19)
        for i,link in enumerate(ref['interface']):
            nid=link['primaryJoint'] if role=='primary' else link['upperSupport']
            if nid not in subset:continue
            x,y=positions[nid];labels.put(chr(65+i),(x,y),(x-28,y-60),color=RED,size=26)
        if b=='z' and role=='primary' and ref.get('extraPrimaryActions'):
            loads={v['load']['node']:v['load']['fx'] for v in ref['extraPrimaryActions']}
            bylevel={}
            for nid,n in subset.items():
                if nid not in loads:continue
                x,y=positions[nid];self.arrow(d,(x-38,y-12),(x,y-12));bylevel.setdefault(n['z'],loads[nid])
        # Geographic setting-out directions are engineering drawing axes.
        self.arrow(d,(150,height-160),(230,height-160),a.upper())
        self.arrow(d,(150,height-160),(150,height-230),b.upper())
        self.save(stem,im)
    def loading(self,ref):
        u=ref['upperTemplate'];ns={n['id']:n for n in u['nodes']};rules=ref['loadSource']['rules']
        lo=min(n['x'] for n in ns.values());hi=max(n['x'] for n in ns.values())
        im,d=self.page(self.word('分配梁受荷平面及挡风墙条件','DISTRIBUTION GIRDER LOADING PLAN AND WIND SCREEN'),1500)
        scale=1750/max(hi-lo,1);x=lambda v:220+(v-lo)*scale
        y=600;d.line((x(lo),y,x(hi),y),fill=INK,width=6)
        labels=MarkLabels(d,(50,180,2120,1030))
        source=ref['loadSource']
        if source['kind']=='panel-edges':
            for j,p in enumerate(source['panels']):
                a,b,c,e=p['bounds'];top=y-180-(j%2)*40
                d.rectangle((x(a),top,x(b),y),outline=INK,width=2)
                labels.put(self.word(f'双向板 厚{mm(p["thicknessM"])} 重度{p["unitWeightKNPerM3"]:g} kN/m³ 面层{p["finishKNPerM2"]:g} kN/m²',f'Two-way slab {mm(p["thicknessM"])} mm thick; unit weight {p["unitWeightKNPerM3"]:g} kN/m³; finishes {p["finishKNPerM2"]:g} kN/m²'),((x(a)+x(b))/2,top),((x(a)+x(b))/2-100,top-70),size=20)
                d.text(((x(a)+x(b))/2,top+30),self.word('另三边外部支承','Other three edges supported externally'),font=font(18),anchor='mm',fill=INK)
                d.text(((x(a)+x(b))/2,top+70),self.word(f'板宽 {mm(e-c)}',f'Panel width {mm(e-c)}'),font=font(21),anchor='mm',fill=INK)
        else:
            for j,z in enumerate(rules['zones']):
                a,b=z['startX'],z['endX'];top=y-180-45*(j%2)
                d.rectangle((x(a),top,x(b),y),outline=INK,width=2)
                label=self.word(f'受荷宽{mm(z["widthM"])}；附加恒载{z["D"]:g} kN/m²',f'Loaded width {mm(z["widthM"])}; superimposed dead {z["D"]:g} kN/m²')
                labels.put(label,((x(a)+x(b))/2,top+60),((x(a)+x(b))/2-100,top+30),size=21)
                for v in (a,b):d.text((x(v),top-18),self.word('距左端 ','from left ')+mm(v-lo),font=font(19),fill=INK,anchor='mm')
        for i,link in enumerate(ref['interface']):
            n=ns[link['upperSupport']];xx=x(n['x']);d.polygon([(xx,y),(xx-16,y+27),(xx+16,y+27)],outline=RED,width=3)
            d.text((xx,y+55),chr(65+i),font=font(28),fill=RED,anchor='mm')
        if rules.get('addedEquipment'):
            e=rules['addedEquipment'];n=ns[e['upperJoint']];self.arrow(d,(x(n['x']),y-105),(x(n['x']),y),f'{e["weightKN"]:g} kN')
            labels.put(self.word(f'永久设备↓，距A {mm(n["x"]-ns["S0"]["x"])}',f'Permanent equipment ↓; {mm(n["x"]-ns["S0"]["x"])} from A'),(x(n['x']),y-100),(x(n['x'])-80,y-150),color=RED,size=24)
        action=ref['loadRules']['equipmentAction'];xx=x(action['positionX']);self.arrow(d,(xx-65,800),(xx+65,800))
        d.text((xx,850),self.word('墙支架合力作用点：距左端 ','Screen bracket resultant: from left ')+mm(action['positionX']-lo),font=font(23),anchor='mm',fill=RED)
        c=ref['codeConditions'];d.rectangle((180,1050,480,1250),outline=INK,width=3)
        d.text((330,1280),mm(c['wallAreaM2']/2),font=font(24),anchor='mm',fill=INK)
        d.text((120,1150),'2000',font=font(24),anchor='mm',fill=INK)
        lines=[self.word('独立实心挡风墙','Independent solid wind screen'),
               self.word(f'基本风压 {c["basicWindPressureKNPerM2"]:g} kN/m²',f'Basic wind pressure {c["basicWindPressureKNPerM2"]:g} kN/m²'),
               self.word(f'墙顶标高 {level(max(n["z"] for n in ns.values()))}；挡风墙迎风地坪标高 {level(c["groundZ"])}',f'Screen top elevation {level(max(n["z"] for n in ns.values()))}; windward screen ground {level(c["groundZ"])}'),
               self.word('墙面法线沿X；墙重由外部基础承担','Wall normal X; wall gravity carried by external foundations')]
        for i,line in enumerate(lines):d.text((570,1040+i*60),line,font=font(26),fill=INK)
        self.save('loads',im)
    def details(self,ref):
        im,d=self.page(self.word('连接、截面分组与抗震条件','CONNECTIONS, SECTION GROUPS AND SEISMIC CONDITIONS'),1500)
        r=ref['primaryTemplate'];mats={m['id']:m['type'] for m in r['materials']}
        lines=[self.word('支座图例：斜线基座=固定；三角=铰；三角带滚轮=竖向承托且水平滑动。','Supports: hatched base fixed; triangle pinned; rollers vertical support with horizontal sliding.'),
               self.word('GL1、GL2、GL3：按A—B、B—C、C—D三跨分组，各跨所有分段同截面。','GL1, GL2, GL3: spans A–B, B–C, C–D; all segments in a span share a section.'),
               self.word('ZT1：全部主体KZ、KL、ZC。KZ为柱，KL为梁，ZC为双向轴力杆。','ZT1: all primary KZ columns, KL beams and ZC bilateral axial bars.'),
               self.word('GL和KL为连续抗弯杆件；ZC端部为铰接；其余有圆点连接为刚接。','GL/KL have flexural continuity; ZC ends are pinned; other dotted connections are rigid.'),
               self.word('平面结构在各连接点设平面外支承及扭转支承，不限制平面内转动。','Planar structures have lateral and torsional restraint at each joint, with in-plane rotation free.'),
               self.word('上部梁位于Y=0。A—D在两张结构图中表示同一支承位置。','Distribution girder lies on Y=0. A–D identify the same bearing positions in both structures.'),
               self.word('梁腹板通常竖直；“平放”梁腹板位于水平面。平面柱腹板位于立面内。','Beam webs vertical unless marked flat. Planar column webs lie in the elevation plane.'),
               self.word('空间柱腹板沿X方向；标“平放”的柱腹板沿Y方向。','Space-frame column webs parallel X; those marked flat have webs parallel Y.'),
               self.word('尺寸链上的分段圆点为图示连接及侧向支承位置，不另作竖向支座。','Intermediate chain dots are connections and lateral braces, with no added vertical bearings.'),
               self.word('竖向重力荷载向下。双向板采用45°线导荷；条带按水平投影面积计。','Gravity acts down. Two-way slabs use 45° tributaries; strip areas use horizontal projection.'),
               self.word('所有受荷区域为普通办公室；条带附加恒载已含设计构件自重以外的全部永久面荷载。','Ordinary offices; strip superimposed dead load includes all permanent area loads except designed members.')]
        if ref['integration']=='rigid':lines.append(self.word('A—D均与主体刚接；上部梁支座图仅表示脱开时的构造。','A–D rigidly connected to primary; girder bearing symbols describe the detached arrangement.'))
        if len(mats)>1:
            steel=[ref['humanMarks']['primary'][e['id']] for e in r['elements'] if mats[e['material']]=='steel']
            lines.append(self.word('钢支撑：','Steel braces: ')+', '.join(steel)+self.word('；其余主体为C30。','; other primary members C30.'))
        if 'concreteConditions' in ref:
            c=ref['concreteConditions'];lines.extend([
                self.word(f'所属现浇框架：{c["storeys"]}层，高{c["buildingHeightM"]:g}m，丙类；{c["intensity"]}度，{c["basicAccelerationG"]:g}g。',f'Parent cast-in-place frame: {c["storeys"]} storeys, {c["buildingHeightM"]:g}m, category C; intensity {c["intensity"]}, {c["basicAccelerationG"]:g}g.'),
                self.word('主体场坪标高±0.000；场地II类，设计地震第一组；多遇地震边界作用见立面红色箭头。','Primary building ground elevation 0.000; site class II, earthquake group 1; frequent-earthquake boundary forces are red arrows on elevations.')])
            ns={n['id']:n for n in r['nodes']};levels={}
            for row in ref['extraPrimaryActions']:levels[ns[row['load']['node']]['z']]=row['load']['fx']
            lines.append(self.word('地震标准作用表（各层每个红箭头，同层同值，正X，另取反向）：',
                'Standard seismic actions: each red arrow at a level has the following +X force; also consider reverse.'))
            lines.extend(self.word(f'标高 {level(z)} m：每红箭头 {fx:.7g} kN',
                f'Elevation {level(z)} m: {fx:.7g} kN per red arrow') for z,fx in sorted(levels.items()))
        if 'concreteConditions' in ref:
            mixed=ref['designCatalogues']['G3'][0]['material']=='mixed'
            widths='250,300,350,400' if mixed else '200,250,300,350,400,450,500,550'
            depths='400,450,500,550' if mixed else '300,350,400,450,500,550,600,650'
            lines.extend([self.word('ZT1梁模数：宽b可取 '+widths+' mm；高h可取 '+depths+' mm。',
                'ZT1 beam module: b = '+widths+' mm; h = '+depths+' mm.'),
                self.word('主体各混凝土梁采用b×h；柱宽取b但不小于300，柱高取h但不小于400。',
                'All primary concrete beams use b×h; column width max(b,300), depth max(h,400), mm.')])
            lines.append(self.word('混凝土梁宽b垂直立面、截面高h竖直；柱宽b垂直立面、截面深h位于立面内。',
                'RC beam b is normal to the elevation, h vertical; column b is normal to the elevation, h in its plane.'))
            if mixed:lines.append(self.word('全部钢支撑统一选一种，与梁柱模数独立：HW100×100×6×8、HW150×150×7×10、HW200×200×8×12、HW250×250×9×14。',
                'All braces share one choice, independent of the RC module: HW100x100x6x8, HW150x150x7x10, HW200x200x8x12 or HW250x250x9x14.'))
        else:lines.append(self.word('ZT1全部构件统一选用型钢表中一种截面。','All ZT1 members use one section from the H-section schedule.'))
        lines.append(self.word('型钢表A、I计入根部圆角；J采用不计圆角修正的薄壁值。重力加速度9.80665 m/s²。',
            'Scheduled A/I include root fillets; J is the thin-wall value without fillet correction. Gravity 9.80665 m/s².'))
        wrapped=[]
        for line in lines:
            current=''
            for char in line:
                if d.textlength(current+char,font=font(24))>2050:
                    wrapped.append(current);current=''
                current+=char
            wrapped.append(current);wrapped.append('')
        for page,start in enumerate(range(0,len(wrapped),26),1):
            if page>1:im,d=self.page(self.word('结构详图说明（续）','STRUCTURAL DETAILS (CONTINUED)'),1500)
            for i,line in enumerate(wrapped[start:start+26]):d.text((65,180+i*44),line,font=font(24),fill=INK)
            self.save('details',im)


def render(folder,ref,language):
    out=Drawing(folder,language=='en')
    for role in ('primary','upper'):
        m=ref[role+'Template'];ns=m['nodes']
        for y in sorted({n['y'] for n in ns}):out.view(ref,role,('x','z'),'y',y,role+'-elevation')
        if m['coordinate_system']['dimension']=='3d':
            for x in sorted({n['x'] for n in ns}):out.view(ref,role,('y','z'),'x',x,role+'-section')
            for z in sorted({n['z'] for n in ns}):out.view(ref,role,('x','y'),'z',z,role+'-plan')
    out.loading(ref);out.details(ref)
    # A section schedule is an ordinary engineer-facing material table.
    tables=Sheets(folder);steel=ref['designCatalogues']['G0']
    tables.table('sections',out.word('可选热轧H型钢 GB/T 11263-2017','AVAILABLE HOT-ROLLED H SECTIONS GB/T 11263-2017'),
        ['规格 / Designation','H mm','B mm','tw mm','tf mm','r mm','A cm²','I strong cm⁴','I weak cm⁴','J cm⁴'],
        [[o['id'].replace('-',''),*[o['shape'][k] for k in ('H','B','tw','tf','r')],
          f'{o["properties"]["A"]*1e4:.6g}',f'{o["properties"]["Iy"]*1e8:.6g}',f'{o["properties"]["Iz"]*1e8:.6g}',f'{o["properties"]["J"]*1e8:.6g}'] for o in steel],page_size=22)
    # Rename table output after the construction sheets to keep a stable index.
    for page in tables.labels:
        old=Path(folder)/page['path'];name=f'{len(out.pages)+1:02}-'+old.name;target=old.with_name(name);old.rename(target)
        out.pages.append(dict(path=name,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),size=page['size']))
    return out.pages
