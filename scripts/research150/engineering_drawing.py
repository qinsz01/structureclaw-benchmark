"""Global engineering grids and legible direction arrows for research150.

The preceding human-pilot drawing module remains byte-for-byte unchanged.
"""
from scripts.research300_v3.human_drawings_v6 import Drawing,INK,GREY,RED,level,mm
from scripts.research300_v3.drawings_v6 import font,MarkLabels


class EngineeringDrawing(Drawing):
    def seismic_details(self,ref):
        """Uncluttered load elevations for densely loaded multistorey frames."""
        actions=ref.get('extraPrimaryActions',[])
        if len(actions)<=24:return
        model=ref['primaryTemplate'];nodes={n['id']:n for n in model['nodes']}
        planes={}
        for action in actions:
            n=nodes[action['load']['node']]
            planes.setdefault((n['y'],n['z']),[]).append((n,action['load']['fx']))
        xmin=min(n['x'] for n in nodes.values());xmax=max(n['x'] for n in nodes.values())
        scale=1700/max(xmax-xmin,1)
        ordered=sorted(planes.items())
        for start in range(0,len(ordered),4):
            im,d=self.page(self.word('主体地震作用立面详图','PRIMARY SEISMIC LOAD ELEVATION DETAILS'),1500)
            d.text((70,170),self.word('各箭头作用于圆点所示连接位置，另取反向；轴网及杆件见主体立面。','Arrows act at the circled joints; also consider reverse. See primary elevations for grids and members.'),font=font(23),fill=INK)
            for j,((y,z),rows) in enumerate(ordered[start:start+4]):
                py=390+j*300
                common=len({force for _,force in rows})==1
                caption=f'Y={y:g} m; Z={z:g} m'
                if common:caption+=self.word(f'；每箭头 {rows[0][1]:.10g} kN，+X',f'; each arrow {rows[0][1]:.10g} kN, +X')
                d.text((70,py-125),caption,font=font(26),fill=INK)
                d.line((240,py,1940,py),fill=GREY,width=2)
                grids=sorted({n['x'] for n in nodes.values()})
                for i,(n,force) in enumerate(sorted(rows,key=lambda pair:pair[0]['x'])):
                    x=240+(n['x']-xmin)*scale
                    d.ellipse((x-5,py-5,x+5,py+5),outline=INK,width=2)
                    self.arrow(d,(x-45,py-45),(x-5,py-45))
                    d.line((x-5,py-45,x,py),fill=RED,width=1)
                    d.text((x,py+32),str(grids.index(n['x'])+1),font=font(19),anchor='mm',fill=INK)
                    if not common:d.text((x,py+65+(i%2)*30),f'{force:.8g} kN',font=font(18),anchor='mm',fill=RED)
            self.save('seismic-elevation-details',im)

    def dimension_grids(self,model,stem='setting-out-grids'):
        import math
        grids={k:sorted({n[k] for n in model['nodes']}) for k in 'xyz'}
        count=max(1,math.ceil(max(1,len(grids['x'])-1)/8),math.ceil(max(1,len(grids['y'])-1)/8),math.ceil(len(grids['z'])/9))
        for page in range(count):
            im,d=self.page(self.word('轴网尺寸与标高','GRID DIMENSIONS AND ELEVATIONS'),1500)
            for axis,y in [('x',350),('y',850)]:
                values=grids[axis];start=page*8;part=values[start:start+9]
                if not part:continue
                d.text((80,y-120),axis.upper()+self.word('向轴网（尺寸mm）',' GRIDS (dimensions mm)'),font=font(28),fill=INK)
                for j,value in enumerate(part):
                    x=140+j*185;label=str(start+j+1) if axis=='x' else chr(65+start+j)
                    d.ellipse((x-21,y-21,x+21,y+21),outline=INK,width=2)
                    d.text((x,y),label,font=font(23),anchor='mm',fill=INK)
                    if j:
                        previous=x-185;d.line((previous,y+65,x,y+65),fill=INK,width=2)
                        for pos in (previous,x):d.line((pos-5,y+72,pos+5,y+58),fill=INK,width=2)
                        d.text(((previous+x)/2,y+98),mm(value-part[j-1]),font=font(24),anchor='mm',fill=INK)
                first=str(start+1) if axis=='x' else chr(65+start)
                d.text((100,y+180),self.word(f'{first}轴定位：{axis.upper()}={part[0]:.10g} m。',f'Grid {first} datum: {axis.upper()}={part[0]:.10g} m.'),font=font(25),fill=INK)
            d.text((1800,180),self.word('标高 m','ELEVATIONS m'),font=font(25),fill=INK)
            levels=list(reversed(grids['z']))[page*9:page*9+9]
            for j,z in enumerate(levels):
                y=300+j*95;d.line((1810,y,1880,y),fill=INK,width=2)
                d.text((1900,y),level(z),font=font(25),anchor='lm',fill=INK)
                if j:d.line((1845,y-95,1845,y),fill=INK,width=1)
            self.save(stem,im)

    def support_in_view(self,d,x,y,r,horizontal):
        h=0 if horizontal=='x' else 1
        rotation=4 if horizontal=='x' else 3
        if r[h] and r[2] and r[rotation]:
            d.line((x-22,y+11,x+22,y+11),fill=INK,width=4)
            for dx in (-20,-10,0,10,20):d.line((x+dx,y+11,x+dx-10,y+25),fill=INK,width=2)
        elif r[h] or r[2]:
            # The rolling surface is perpendicular to the restrained motion.
            # A horizontal-only restraint therefore bears against a wall.
            horizontal_only=r[h] and not r[2]
            point=lambda u,v:(x+v,y-u) if horizontal_only else (x+u,y+v)
            d.polygon([point(0,3),point(-18,30),point(18,30)],outline=INK,width=3)
            if not r[h] or not r[2]:
                for dx in (-11,11):
                    cx,cy=point(dx,36)
                    d.ellipse((cx-4,cy-4,cx+4,cy+4),outline=INK,width=2)
            else:d.line((x-23,y+34,x+23,y+34),fill=INK,width=2)

    def view(self,ref,role,axes,fixed_axis,fixed_value,stem):
        model=ref[role+'Template'];nodes={n['id']:n for n in model['nodes']}
        frame_nodes={i for e in model['elements'] if e['type'] in ('beam','column') for i in e['nodes']}
        subset={i:n for i,n in nodes.items() if abs(n[fixed_axis]-fixed_value)<1e-8}
        elements=[e for e in model['elements'] if all(n in subset for n in e['nodes'])]
        if not subset:return
        a,b=axes;xs=sorted({n[a] for n in subset.values()});ys=sorted({n[b] for n in subset.values()})
        title=self.word('主体' if role=='primary' else '分配主梁','PRIMARY' if role=='primary' else 'DISTRIBUTION GIRDER')
        title+=' | '+self.word('平面' if b=='y' else '立面','PLAN' if b=='y' else 'ELEVATION')+f' | {fixed_axis.upper()}={level(fixed_value)} m'
        height=1400 if len(ys)>8 else 1280;im,d=self.page(title,height)
        world={k:sorted({n[k] for n in model['nodes']}) for k in 'xyz'}
        scale=min(1600/max(world['x'][-1]-world['x'][0],world['y'][-1]-world['y'][0],1),760/max(world['z'][-1]-world['z'][0],world['y'][-1]-world['y'][0],1))
        ox=240;oy=height-270
        pos=lambda n:(ox+(n[a]-world[a][0])*scale,oy-(n[b]-world[b][0])*scale)
        positions={i:pos(n) for i,n in subset.items()}
        # Dimension chains are setting-out dimensions, never coordinate tables.
        for i,x in enumerate(xs):
            px=ox+(x-world[a][0])*scale;d.line((px,180,px,oy+125),fill=GREY,width=1)
            d.ellipse((px-17,oy+130,px+17,oy+164),outline=INK,width=2)
            grid=str(world[a].index(x)+1) if a=='x' else chr(65+world[a].index(x))
            d.text((px,oy+147),grid,font=font(19),anchor='mm',fill=INK)
            if i:
                last=ox+(xs[i-1]-world[a][0])*scale;y=oy+72
                d.line((last,y,px,y),fill=INK,width=1)
                for q in (last,px):d.line((q-5,y+6,q+5,y-6),fill=INK,width=2)
                # Stagger dense dimensions; text does not touch the structure.
                d.text(((last+px)/2,y+(-18 if i%2 else 23)),mm(x-xs[i-1]),font=font(20),anchor='mm',fill=INK)
        regular=len(ys)<9 and (len(ys)<2 or min(b-a for a,b in zip(ys,ys[1:]))*scale>=36)
        if regular:
            for i,y in enumerate(ys):
                py=oy-(y-world[b][0])*scale;d.line((150,py,1960,py),fill=GREY,width=1)
                d.text((2000,py),level(y) if b=='z' else chr(65+world['y'].index(y))+' / '+mm(y),font=font(23),anchor='lm',fill=INK)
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
            if b=='z':
                restraints=list(n['restraints'])
                if nid not in frame_nodes:
                    restraints[3:]=[False,False,False]
                self.support_in_view(d,x,y,restraints,a)
            if not regular:labels.put(level(n['z']), (x,y),(x+8,y+9),size=19)
        for i,link in enumerate(ref['interface']):
            nid=link['primaryJoint'] if role=='primary' else link['upperSupport']
            if nid not in subset:continue
            x,y=positions[nid];labels.put(chr(65+i),(x,y),(x-28,y-60),color=RED,size=26)
        if b=='z' and role=='primary' and ref.get('extraPrimaryActions') and len(ref['extraPrimaryActions'])<=24:
            loads={v['load']['node']:v['load']['fx'] for v in ref['extraPrimaryActions']}
            bylevel={}
            for nid,n in subset.items():
                if nid not in loads:continue
                x,y=positions[nid]
                chosen=None
                for dx in (0,100,-100,200,-200,300,-300):
                    for dy in (-55,-80,55,80,-105,105,25,-25,40,-40):
                        box=(x+dx-75,y+dy-14,x+dx-8,y+dy+14)
                        if box[0]<60 or box[1]<160 or box[2]>2120 or box[3]>oy+15:continue
                        if any(box[0]<q[2]+5 and q[0]<box[2]+5 and box[1]<q[3]+4 and q[1]<box[3]+4 for q in labels.boxes):continue
                        chosen=(dx,dy);labels.boxes.append(box);break
                    if chosen is not None:break
                if chosen is None:raise ValueError('Seismic load arrow needs a separate readable detail')
                dx,dy=chosen
                self.arrow(d,(x+dx-70,y+dy),(x+dx-15,y+dy))
                d.line((x+dx-15,y+dy,x,y),fill=RED,width=1)
                bylevel.setdefault(n['z'],loads[nid])
        # Geographic setting-out directions are engineering drawing axes.
        self.arrow(d,(150,height-160),(230,height-160))
        self.arrow(d,(150,height-160),(150,height-230))
        d.text((252,height-160),a.upper(),fill=RED,font=font(23),anchor='lm')
        d.text((150,height-254),b.upper(),fill=RED,font=font(23),anchor='mm')
        self.save(stem,im)
