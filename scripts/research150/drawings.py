"""Engineer-facing setting-out, section and loading sheets for L1--L3.

Authoring IDs are used internally only. They never become visible drawing text.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw
from scripts.research300_v3.human_drawings_v6 import level, mm
from .engineering_drawing import EngineeringDrawing as Drawing
from scripts.research300_v3.drawings_v6 import Sheets, font


def number(x):
    return format(x, '.10g') if isinstance(x, (float, int)) else str(x)


class Issue:
    def __init__(self, folder, model, language):
        self.folder = Path(folder)
        self.model = model
        self.en = language == 'en'
        self.tables = Sheets(folder)
        self.drawing = Drawing(folder, self.en)
        self.counts = Counter()
        self.marks = {}
        self.nodes = {n['id']: n for n in model['nodes']}
        self.grids = {a: sorted({n[a] for n in model['nodes']}) for a in 'xyz'}
        for e in model['elements']:
            prefix = {'column':'KZ', 'beam':'KL', 'truss':'ZC', 'brace':'ZC'}[e['type']]
            self.counts[prefix] += 1
            self.marks[e['id']] = prefix + str(self.counts[prefix])
        self.sections = {s['id']: self.word('截面', 'Section ')+str(i+1)
                         for i, s in enumerate(model['sections'])}
        self.materials = {s['id']: self.word('材料', 'Material ')+str(i+1)
                          for i, s in enumerate(model['materials'])}

    def word(self, zh, en):
        return en if self.en else zh

    def joint(self, node_id):
        n = self.nodes[node_id]
        x, y = [self.grids[a].index(n[a])+1 for a in 'xy']
        return self.word(f'{x}/{chr(64+y)}轴，标高{level(n["z"])}',
                         f'Grid {x}/{chr(64+y)}, elev. {level(n["z"])}')

    def table(self, stem, title, headings, rows):
        self.tables.table(stem, title, headings, rows, page_size=20)

    def paragraphs(self, stem, title, lines):
        wrapped = []
        probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
        for line in lines:
            current = ''
            for char in line:
                if probe.textlength(current+char, font=font(25)) > 2020:
                    wrapped.append(current)
                    current = ''
                current += char
            wrapped.extend([current, ''])
        for start in range(0, len(wrapped), 24):
            im, d = self.drawing.page(title, 1500)
            for i, text in enumerate(wrapped[start:start+24]):
                d.text((70, 185+i*44), text, fill='#193649', font=font(25))
            self.drawing.save(stem, im)

    def geometry(self):
        ref = dict(primaryTemplate=self.model, humanMarks={'primary':self.marks}, interface=[])
        self.drawing.dimension_grids(self.model)
        for y in self.grids['y']:
            self.drawing.view(ref, 'primary', ('x','z'), 'y', y, 'elevation')
        if self.model['coordinate_system']['dimension'] == '3d':
            for x in self.grids['x']:
                self.drawing.view(ref, 'primary', ('y','z'), 'x', x, 'section')
            for z in self.grids['z']:
                self.drawing.view(ref, 'primary', ('x','y'), 'z', z, 'plan')
            im, d = self.drawing.page(self.word('空间杆系轴测图', 'SPATIAL MEMBER ARRANGEMENT'), 1700)
            ns = self.model['nodes']
            raw = {n['id']:(n['x']+.48*n['y'], n['z']+.27*n['y']) for n in ns}
            lo = [min(p[i] for p in raw.values()) for i in (0,1)]
            hi = [max(p[i] for p in raw.values()) for i in (0,1)]
            scale = min(1700/max(1,hi[0]-lo[0]),1150/max(1,hi[1]-lo[1]))
            points = {i:(220+(p[0]-lo[0])*scale,1450-(p[1]-lo[1])*scale) for i,p in raw.items()}
            from scripts.research300_v3.drawings_v6 import MarkLabels
            labels = MarkLabels(d,(60,160,2120,1500))
            for e in self.model['elements']:
                a,b=[points[i] for i in e['nodes']]
                d.line((*a,*b),fill='#193649',width=4)
                center=tuple((a[i]+b[i])/2 for i in (0,1))
                labels.put(self.marks[e['id']],center,(center[0]+8,center[1]-25),size=19)
            # Plane drawings already locate orthogonal members. Keep the
            # axonometric readable; explicitly locate every endpoint of a
            # spatial diagonal that cannot occur in a plane drawing.
            required=set()
            for e in self.model['elements']:
                a,b=[self.nodes[i] for i in e['nodes']]
                if all(abs(a[k]-b[k])>1e-8 for k in 'xyz'):
                    required.update(e['nodes'])
            original_image=im.copy();member_boxes=labels.boxes.copy()
            try:
                for n in ns:
                    x,y=points[n['id']]
                    d.ellipse((x-4,y-4,x+4,y+4),fill='#193649')
                    labels.put(self.joint(n['id']),(x,y),(x+8,y+14),size=18)
            except ValueError:
                im=original_image;d=ImageDraw.Draw(im)
                labels=MarkLabels(d,(60,160,2120,1500));labels.boxes=member_boxes
                for n in ns:
                    x,y=points[n['id']]
                    d.ellipse((x-4,y-4,x+4,y+4),fill='#193649')
                    corner=all(n[k] in (self.grids[k][0],self.grids[k][-1]) for k in 'xyz')
                    if corner or n['id'] in required:
                        labels.put(self.joint(n['id']),(x,y),(x+8,y+14),size=18)
            self.drawing.save('axonometric',im)
        # Drawings establish Y grids as letters in addition to their dimensions.
        self.paragraphs('setting-out', self.word('定位与连接说明', 'SETTING OUT AND CONNECTIONS'), [
            self.word('X轴从左至右依次为1、2、3…；Y轴从小至大依次为A、B、C…。各图中的尺寸链及标高为定位依据。',
                      'X grids are 1, 2, 3… in increasing X; Y grids are A, B, C… in increasing Y. Figured dimensions and elevations govern.'),
            self.word('圆点为连接；交叉无圆点不连接。KZ为柱，KL为梁，ZC为双向轴力杆。梁柱节点为刚接，ZC两端为铰接；端部释放另见详图。',
                      'A dot marks a joint; unmarked crossings are unconnected. KZ: columns; KL: beams; ZC: bilateral axial bars. Beam-column joints are rigid, ZC ends pinned; specific end releases govern.'),
            self.word('各图比例为示意，禁止量图。实线圆点之间的每段构件均保留图示连接位置。',
                      'Views are schematic; do not scale. Retain every marked connection between member segments.'),
        ])

    def properties(self):
        rows = []
        for s in self.model['sections']:
            shape = s.get('shape', {})
            p = s['properties']
            rows.append([self.sections[s['id']], shape.get('B','—'), shape.get('H','—'),
                         *[number(p.get(k, 0)) for k in ('A','Iy','Iz','J')]])
        self.table('sections', self.word('截面特性表', 'SECTION PROPERTIES'),
                   [self.word('截面', 'Section'),'b mm','h mm','A m²','I strong m⁴','I weak m⁴','J m⁴'], rows)
        self.table('materials', self.word('材料表', 'MATERIALS'),
                   [self.word('材料','Material'),self.word('类别/牌号','Type / grade'),'E MPa','ν','G MPa','ρ kg/m³'],
                   [[self.materials[m['id']], m.get('grade', m.get('name', m.get('type',''))),
                     m['E'], m.get('nu', .3), m.get('G', m['E']/(2*(1+m.get('nu',.3)))),
                     m.get('rho',0)] for m in self.model['materials']])
        rows = []
        for e in self.model['elements']:
            rows.append([self.marks[e['id']], self.sections[e['section']], self.materials[e['material']],
                         self.word('平放','Flat') if e.get('rotation_angle',0)%180 else self.word('通常','Normal')])
        self.table('member-sections', self.word('构件截面表', 'MEMBER SECTION SCHEDULE'),
                   [self.word('构件','Member'),self.word('截面','Section'),self.word('材料','Material'),
                    self.word('截面朝向','Orientation')], rows)
        self.paragraphs('section-orientation', self.word('截面朝向', 'SECTION ORIENTATION'), [
            self.word('矩形梁通常为截面高度沿竖向；平放表示宽、高方向对调。平面柱截面高度位于立面内。空间柱的通常截面高度沿X向，平放时沿Y向。',
                      'For normal rectangular beams, section depth is vertical; flat interchanges breadth and depth. Planar column depth lies in the elevation. Normal space-frame column depth is along X, flat along Y.'),
            self.word('仅轴力杆采用面积计算。梁柱采用给定弹性截面特性，线弹性小位移，不计剪切变形、二阶效应及刚域。',
                      'Axial bars use area only. Beams and columns use the scheduled elastic properties, small displacements and linear elasticity, with no shear deformation, second-order effects or rigid zones.'),
        ])

    def supports(self):
        lines = []
        planar = self.model['coordinate_system']['dimension'] == '2d'
        frame = {n for e in self.model['elements'] if e['type'] in ('beam','column') for n in e['nodes']}
        if planar:
            lines.append(self.word('平面杆系在各连接点设平面外及扭转支承，平面内转动仅按以下支承说明限制。',
                                   'At each planar joint provide lateral and torsional restraint; in-plane rotation is restrained only as specified below.'))
        for n in self.model['nodes']:
            fixed = n['restraints']
            components = []
            for i, a in enumerate('XYZ'):
                if fixed[i] and (not planar or i != 1):
                    components.append(self.word(a+'向平动',a+' translation'))
            for i, a in enumerate('XYZ',3):
                if fixed[i] and n['id'] in frame and (not planar or i == 4):
                    components.append(self.word('绕'+a+'转动','rotation about '+a))
            if components:
                remaining=self.word('受限；其余平面内运动开放。',
                                    ' restrained; remaining in-plane motions free.') if planar else self.word('受限；其余开放。',' restrained; remaining motions free.')
                lines.append(self.joint(n['id']) + ': ' + ', '.join(components) + remaining)
        for e in self.model['elements']:
            raw=e.get('releases') or {}
            releases={end+'_'+key:value for end,row in raw.items() if end in ('i','j') and isinstance(row,dict)
                      for key,value in row.items()}
            releases.update({k:v for k,v in raw.items() if k not in ('i','j')})
            for k, v in releases.items():
                if v:
                    # Mechanical release names are rendered as end conditions.
                    end = e['nodes'][0 if k.startswith('i_') else 1]
                    names = {'ry':('立面弯矩','in-plane bending moment'),
                             'rz':('面外弯矩','out-of-plane bending moment'),
                             'rx':('扭矩','torsion')}
                    component = names.get(k.split('_')[-1])
                    if component is None:
                        raise ValueError('Unimplemented engineering release drawing: '+k)
                    lines.append(self.marks[e['id']]+' '+self.joint(end)+': '+self.word(*component)+self.word('释放。',' released.'))
            if e.get('offsets'):
                raise ValueError('Offset drawing detail requires explicit authoring')
        self.paragraphs('supports', self.word('支承与端部详图', 'SUPPORT AND MEMBER-END DETAILS'), lines)

    def loads(self, model=None, caption=''):
        model = model or self.model
        rows = []
        for case in model['load_cases']:
            for original in case['loads']:
                load = deepcopy(original)
                if load.get('element'):
                    e = next(e for e in model['elements'] if e['id'] == load['element'])
                    a,b = [self.nodes[i] for i in e['nodes']]
                    if (a['z'],a['x'],a['y']) > (b['z'],b['x'],b['y']):
                        L = math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])
                        if load['type'] == 'point':
                            load['position'] = L-load['position']
                        if 'start' in load or 'end' in load:
                            load['start'],load['end'] = L-load.get('end',L),L-load.get('start',0)
                        if load.get('points'):
                            load['points']=[{**p,'position':1-p['position']} for p in reversed(load['points'])]
                        for akey,bkey in [('wx_start','wx_end'),('wy_start','wy_end'),('wz_start','wz_end')]:
                            if akey in load or bkey in load:
                                load[akey],load[bkey]=load.get(bkey,0),load.get(akey,0)
                if load['type'] in ('nodal','displacement'):
                    target = self.joint(load['node'])
                else:
                    target = self.marks[load['element']]
                if load.get('reference_frame','global') != 'global':
                    raise ValueError('Local load needs a physical direction drawing')
                values = []
                for key in ('fx','fy','fz','mx','my','mz','wx','wy','wz','ux','uy','uz','rx','ry','rz'):
                    if load.get(key):
                        names = {'fx':'X kN','fy':'Y kN','fz':'Z kN','mx':'about X kN.m','my':'about Y kN.m','mz':'about Z kN.m',
                                 'wx':'X kN/m','wy':'Y kN/m','wz':'Z kN/m','ux':'X m','uy':'Y m','uz':'Z m',
                                 'rx':'about X rad','ry':'about Y rad','rz':'about Z rad'}
                        values.append(names[key]+' = '+number(load[key]))
                distribution = self.word('集中','Concentrated') if load['type']=='nodal' else self.word('支座变位','Prescribed movement') if load['type']=='displacement' else self.word('杆上集中','Member point') if load['type']=='point' else self.word('均布','Uniform')
                if load.get('distribution') == 'piecewise_linear' or load.get('points'):
                    distribution = self.word('分段线性','Piecewise linear')
                    for p in load['points']:
                        values.append(number(p['position'])+': '+', '.join(k[1:].upper()+' '+number(v) for k,v in p.items() if k!='position' and v))
                for key in ('wx_start','wx_end','wy_start','wy_end','wz_start','wz_end'):
                    if key in load:
                        distribution = self.word('线性变化','Linear variation')
                        values.append(key[1].upper()+' '+self.word('起' if key.endswith('start') else '终','start' if key.endswith('start') else 'end')+' '+number(load[key]))
                positions = ', '.join(self.word({'position':'距构件起端','start':'起距','end':'终距'}[k],k)+' '+number(load[k])+' m'
                                      for k in ('position','start','end') if k in load)
                if not values:
                    continue
                for v in values:
                    rows.append([case['id'],target,distribution,positions,v])
        self.table('loading'+caption, self.word('荷载布置及数值 ','LOADING ARRANGEMENT ')+caption,
                   [self.word('工况','Action'),self.word('位置','Location'),self.word('形式','Form'),
                    self.word('作用范围','Extent'),self.word('方向及数值','Direction and magnitude')],rows)
        self.paragraphs('load-conventions',self.word('荷载说明','LOADING NOTES'),[
            self.word('方向以图示X、Y、Z为正；负值反向。构件起端为较低标高端，同高时为较小X端，再以较小Y端区分。杆上范围为沿杆的实际距离；分段线性点列位置为整根构件长度比例。',
                      'Signs follow the drawing X/Y/Z directions. A member starts at its lower end; equal elevations use smaller X, then smaller Y. Extents are distances along the member; piecewise-linear stations are fractions of its full length.'),
            self.word('本轮图纸为完整当前工况；未列外加荷载为零。', 'The sheets define the complete current actions; unlisted applied loads are zero.'),
        ])
        combos = [[c['id'], ' + '.join(number(v)+' '+k for k,v in c['factors'].items() if v)]
                  for c in model.get('load_combinations',[])]
        if combos:
            self.table('combinations',self.word('工况组合','ACTION COMBINATIONS'),
                       [self.word('组合','Combination'),self.word('表达式','Expression')],combos)

    def pages(self):
        result = list(self.drawing.pages)
        for row in self.tables.labels:
            p = self.folder/row['path']
            result.append(dict(path=row['path'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=row['size']))
        return result
