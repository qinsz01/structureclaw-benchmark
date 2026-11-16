"""Chinese question wording and the non-geometric drawing specifications."""
from collections import defaultdict
import re
import math

DOFS=['ux','uy','uz','rx','ry','rz']
def number(v):return format(v,'.12g')
def marks(values):return '、'.join(values)
def natural(text):
    if text.startswith('依据施工轴网、构件分段、材料和名义截面建立工程子结构。'):
        common="""按图表中的轴网、节点、构件、材料和名义截面建立模型。保留所有标注节点；没有标注节点的交叉处不连接。各节点约束的全局自由度见 connection-details.json。二维结构在 X-Z 平面内。梁柱连接为刚接；truss、brace 只传递轴力，可受拉也可受压。

上部三跨梁分为 OUTER、MIDDLE 两个截面组，主体的全部截面族合为第三个设计组。三个组分别从 A、B、C 中选择一种方案，按 design-catalog.json 修改截面尺寸和全部截面性质。根据修改后的截面重新计算自重，将其显式计入 D 工况，关闭自动 self_weight。材料总体积为所有杆件 A*L 之和，单位为 m³。

上部梁承受 load-zones.json 中的分区面荷载。D、Q 按水平投影面积计算；W 按实际斜面面积计算，沿向上的表面法线作用。分区按 X 坐标截断，各区宽度保持给定值；每区的总荷载不能重复施加到每根构件。上部和主体的自重各计一次。equipmentAction 是主体在 W 工况下另受的水平力，按作用位置的 X 坐标，在相邻两个接口之间线性分配。

计算给定的三个荷载组合，检查全部分析节点及主体梁柱的所有杆端截面，报告控制位置。主体只有轴力杆时比较 N，含梁柱时比较 M2、M3；水平位移指标取 sqrt(ux²+uy²)。设计须满足全部约束，在可行设计中选择总体积最小者。若没有可行设计，选择最大约束利用率最小的方案。同样最优的方案均可接受。只需提交最终方案和相应求解记录，无需提交所有试算方案的完整模型。

"""
        if '连接方式：单向' in text:
            coupling="""连接方式为单向荷载传递。先按图示支座单独计算上部的 D、Q、W 基本工况，再将四个支座的全局 Fx、Fz 反力分别取负，施加到接口表对应的主体节点。各工况分别传递，并保留主体自身荷载；主体变形不反馈给上部。上部的组合响应可由基本工况线性叠加，主体须计算全部组合。不要将上部支座反力原值作为主体节点力，也不要对传递后的荷载再次换算面荷载。transfers 填写上部支座反力。"""
        else:
            coupling="""四个接口采用刚接，位移和转角相容。将上部与主体合为一个模型，接口表中每对节点合并，其余节点保持独立。上部放在四个主体接口共同的 Y 平面内，X、Z 位置按上部轴网确定。平面上部接入空间主体时，其内部节点的六个自由度全部开放。上部接口不作为对地支座，对地支座只取主体原有支座。二维主体的纯轴力节点若原为消除无刚度自由度而固定 ry，则在连接上部梁的接口处开放 ry，其余主体约束保持不变。可用 P-、U- 前缀区分主体和上部节点，合并接口保留 P- 名称。空间上部构件的局部参考向量取全局 [0,0,1]，主体采用给定的局部参考平面。合并后自重只计入 D 一次，全部面荷载直接施加到上部，不再通过单独支座反力加载。计算三个组合，transfers 填写四个共同接口的 ux、uz。"""
        coupling=coupling.replace('空间上部构件的局部参考向量取全局 [0,0,1]，主体采用给定的局部参考平面。','')
        text=common+coupling
    replacements={
      '按本轮签发资料建立裸框架，使用指定商业引擎计算所列带符号响应。结构化交付即可。':'按本轮资料建立裸框架，用指定的商业引擎计算要求的响应，保留正负号，并按要求提交结构化结果。',
      '按本轮局部修订单更新；未变更输入保持。若本轮仅查询，复用前轮真实作业并重新报告指定结果。':'按本轮修改说明更新模型，其余输入保持不变。如果本轮只查询结果，沿用上一轮的求解作业，重新报告本轮要求的结果。',
      '依据签发图表和约定重建物理模型，执行指定分析并交付带符号结果、单位及真实作业标识。':'根据图表和建模约定建立模型，完成指定分析。报告结果时保留正负号，写明单位和求解作业编号（jobId）。',
      '依据首轮完整工程资料建立物理模型、转换荷载并完成 task.json 的全部设计/分析要求。':'根据首轮资料建立模型，按规定换算荷载，完成 task.json 中的设计和分析要求。',
      '由本轮 D 与规定比例 Q 重新推导参与 X 向质量；即使总活荷载不变也不能沿用原质量分布。':'用本轮的 D 和规定比例的 Q 重新计算参与 X 向运动的质量。即使活荷载总量不变，也要重新计算质量分布。',
      '根据受荷几何重新分配，不提供接收节点或构件荷载。':'根据受荷范围重新分配荷载，题目不直接给出分配后的节点力或构件荷载。',
      '比较 baseline 和 relocated 两种使用分区的全局控制指标及其相对变化；总 Q 不变，需重算分配和控制位置。':'比较 baseline 和 relocated 两种使用分区下的全局控制指标及其相对变化。Q 的总量不变，仍需重新计算荷载分配和控制位置。',
      '其他已签发输入不变':'其余输入保持不变',
      '仅按修订单更新指定截面；保留上一轮已更新的荷载/质量及其余构件。':'只按修改说明调整指定截面。保留上一轮已经修改的荷载或质量，其余构件保持不变。',
      '保留其他荷载、连接、支承、材料和截面。':'其余荷载、连接、支座、材料和截面保持不变。',
      '机械荷载':'外加荷载',
      'Retain all other issued geometry, material, section-family, support and load data. No full updated model is supplied.':'其他几何、材料、截面、支座和荷载数据保持不变。本轮只提供修改说明，不提供修改后的完整模型。',
      '相同距离取 Z 最高，再取 |Y| 最小':'距离相同时先取 Z 最高的节点，再取 |Y| 最小的节点',
      '真实求解记录':'求解记录','真实控制位置':'控制位置','实际设计及其作业证据':'设计及其求解记录',
      '真实作业标识':'求解作业编号（jobId）','签发参考平面':'给定的局部参考平面','全部下发的':'给出的全部',
      '按本轮签发':'按本轮给定','已签发':'给定','签发':'给定',
    }
    for a,b in replacements.items():text=text.replace(a,b)
    for a,b in {'裸框架':'框架','下发':'给出','作业证据':'求解记录','见证设计':'所选设计','真实作业':'求解作业'}.items():text=text.replace(a,b)
    text=re.sub(r'（ +','（',text);text=re.sub(r' +）','）',text);text=re.sub(r'。 +','。',text)
    return text.strip()


KINDS={'beam':'梁','column':'柱','truss':'桁架杆','brace':'斜撑'}


def member_groups(model,ids):
    """Prefer a structural description; reserve marks for isolated exceptions."""
    ns={n['id']:n for n in model['nodes']};es=model['elements'];wanted=set(ids);candidates=[]
    for kind,label in KINDS.items():
        if wanted=={e['id'] for e in es if e['type']==kind}:return '全部'+label
    def add(label,selected):
        selected={e['id'] for e in selected}
        if selected and selected<=wanted:candidates.append((label,selected))
    def vertical(e):return all(ns[e['nodes'][0]][k]==ns[e['nodes'][1]][k] for k in 'xy')
    from .presentation import floor,member_location
    for kind,label in KINDS.items():
        for z in sorted({max(ns[n]['z'] for n in e['nodes']) for e in es if e['type']==kind}):
            group=[e for e in es if e['type']==kind and max(ns[n]['z'] for n in e['nodes'])==z]
            add(floor(z,model)+'全部'+label,group)
            other=[e for e in group if e['id'] not in wanted]
            if len(other)==1:add('除'+member_location(other[0],ns,model)+'外的'+floor(z,model)+'全部'+label,[e for e in group if e['id'] in wanted])
            for axis in 'xy':add(floor(z,model)+' '+axis.upper()+' 向'+label,[e for e in group if all(ns[e['nodes'][0]][k]==ns[e['nodes'][1]][k] for k in 'xyz' if k!=axis)])
    # Single-member descriptions use the same physical position in every section.
    for e in es:add(member_location(e,ns,model),[e])
    for kind,label in KINDS.items():
        group=[e for e in es if e['type']==kind];add('全部'+label,group)
        other={e['id'] for e in group}-wanted
        if 0<len(other)<=2:add('除'+marks(member_location(e,ns,model) for e in group if e['id'] in other)+'外的全部'+label,[e for e in group if e['id'] in wanted])
        elif 2<len(other)<len(wanted):
            try:add('除'+member_groups(model,other)+'以外的全部'+label,[e for e in group if e['id'] in wanted])
            except ValueError:pass
        chosen=[e for e in group if e['id'] in wanted]
        if chosen:
            bounds={k:(min(ns[n][k] for e in chosen for n in e['nodes']),max(ns[n][k] for e in chosen for n in e['nodes'])) for k in 'xyz'}
            selected=[e for e in group if all(bounds[k][0]<=ns[n][k]<=bounds[k][1] for n in e['nodes'] for k in 'xyz')]
            conditions='、'.join(k.upper()+' = '+(number(lo) if lo==hi else number(lo)+'~'+number(hi))+' m' for k,(lo,hi) in bounds.items() if (lo,hi)!=(min(n[k] for n in ns.values()),max(n[k] for n in ns.values())))
            if conditions:add(conditions+' 范围内的'+label,selected)
        for axis in 'xy':
            directional=[e for e in group if all(ns[e['nodes'][0]][k]==ns[e['nodes'][1]][k] for k in 'xyz' if k!=axis)]
            add(axis.upper()+' 向'+label,directional)
        if kind=='column' and group and model['coordinate_system']['dimension']=='3d' and len({ns[e['nodes'][0]]['y'] for e in group})>1:
            bounds={k:(min(ns[e['nodes'][0]][k] for e in group),max(ns[e['nodes'][0]][k] for e in group)) for k in 'xy'}
            for count,name in [(2,'角柱'),(1,'边柱（不含角柱）'),(0,'中柱')]:
                add(name,[e for e in group if sum(ns[e['nodes'][0]][k] in bounds[k] for k in 'xy')==count])
        if kind=='beam' and group:
            for axis,other in [('x','y'),('y','x')]:
                edges=(min(n[other] for n in ns.values()),max(n[other] for n in ns.values()))
                parallel=[e for e in group if ns[e['nodes'][0]][other]==ns[e['nodes'][1]][other] and ns[e['nodes'][0]]['z']==ns[e['nodes'][1]]['z']]
                for outer,name in [(True,'外侧'),(False,'内侧')]:add(name+' '+axis.upper()+' 向梁',[e for e in parallel if (ns[e['nodes'][0]][other] in edges)==outer])
    add('全部杆件',es);add('竖直杆件',[e for e in es if vertical(e)]);add('非竖直杆件',[e for e in es if not vertical(e)])
    bearings=sorted(n['x'] for n in ns.values() if n['id'] in ['S0','S1','S2','S3'])
    if len(bearings)==4:
        for middle,name in [(True,'中跨梁'),(False,'两侧跨的梁')]:add(name,[e for e in es if (bearings[1]<sum(ns[n]['x'] for n in e['nodes'])/2<bearings[2])==middle])
    chosen=[e for e in es if e['id'] in wanted]
    bounds={k:(min(ns[n][k] for e in chosen for n in e['nodes']),max(ns[n][k] for e in chosen for n in e['nodes'])) for k in 'xyz'}
    # Intersect structural types with the target elevation range, e.g. first-storey edge columns.
    for kind,label in KINDS.items():
        group=[e for e in es if e['type']==kind]
        if kind=='column' and group and model['coordinate_system']['dimension']=='3d' and len({ns[e['nodes'][0]]['y'] for e in group})>1:
            xy={k:(min(ns[e['nodes'][0]][k] for e in group),max(ns[e['nodes'][0]][k] for e in group)) for k in 'xy'}
            for count,name in [(2,'角柱'),(1,'边柱（不含角柱）'),(0,'中柱')]:
                filtered=[e for e in group if sum(ns[e['nodes'][0]][k] in xy[k] for k in 'xy')==count and all(bounds['z'][0]<=ns[n]['z']<=bounds['z'][1] for n in e['nodes'])]
                add('Z = '+number(bounds['z'][0])+'~'+number(bounds['z'][1])+' m 范围内的'+name,filtered)
    for kind,label in KINDS.items():
        for z in sorted({max(ns[n]['z'] for n in e['nodes']) for e in es if e['type']==kind}):
            group=[e for e in es if e['type']==kind and max(ns[n]['z'] for n in e['nodes'])==z]
            title='上端 Z = '+number(z)+' m 的全部'+label
            add(title,group)
            other={e['id'] for e in group}-wanted
            if 0<len(other)<=2:add('除'+marks(member_location(e,ns,model) for e in group if e['id'] in other)+'外的'+title,[e for e in group if e['id'] in wanted])
            if kind=='beam':
                for axis in 'xy':
                    add('上端 Z = '+number(z)+' m 的'+axis.upper()+' 向梁',[e for e in group if all(ns[e['nodes'][0]][k]==ns[e['nodes'][1]][k] for k in 'xyz' if k!=axis)])
    result=[];remaining=set(wanted)
    while remaining:
        available=[(label,group) for label,group in candidates if group<=remaining]
        if not available:break
        label,group=max(available,key=lambda x:(len(x[1]),-len(x[0])))
        result.append(label);remaining-=group
    if remaining:
        if len(remaining)>2:raise ValueError('Member assignment needs a structural description: '+marks(sorted(remaining)))
        result.append('构件 '+marks(sorted(remaining)))
    return '及'.join(result)


def section_basis(section,model):
    """Recover a dimensioned rectangle or a declared inertia multiplier."""
    if section.get('shape'):return section['shape'],1
    p=section['properties']
    for base in model['sections']:
        if not base.get('shape'):continue
        q=base['properties'];factor=p['Iy']/q['Iy']
        if all(math.isclose(p[k],q[k],rel_tol=1e-12) for k in ['A','J']) and math.isclose(p['Iz']/q['Iz'],factor,rel_tol=1e-12):return base['shape'],factor
    return None,None


def model_notes(model,parts=False,density=False):
    from .drawings import support_kind,plan_groups,numbering_step,forward
    spatial=model['coordinate_system']['dimension']=='3d';ns={n['id']:n for n in model['nodes']}
    notes={k:[] for k in ['结构概况','材料与截面','支座与连接','分析要求']}
    lines=notes['结构概况']
    lines.append('采用 SI 单位制，全局 Z 轴向上，X、Y 轴为水平方向；图中长度及标高以 m 为单位。'+('结构位于 X-Z 平面内。' if not spatial else '按空间结构分析。'))
    types={e['type'] for e in model['elements']}
    if len(types)==1:lines.append('所有杆件均为'+KINDS[next(iter(types))]+'。')
    elif types=={'beam','column'}:
        vertical=all(all(ns[e['nodes'][0]][k]==ns[e['nodes'][1]][k] for k in 'xy') for e in model['elements'] if e['type']=='column')
        lines.append('竖直杆件为柱，其余杆件为梁。' if vertical else '连接上下层的杆件为柱，同层杆件为梁。')
    elif types=={'beam','truss'}:lines.append('水平杆件为梁，其余杆件为桁架杆。')
    elif types=={'column','truss'}:lines.append('从最低标高起的竖杆为柱，其余杆件为桁架杆。')
    else:lines.append('水平杆件为梁，竖直杆件为柱，其余斜杆为桁架杆。')
    for group in plan_groups(model):
        if len(group['views'])<2:continue
        from .presentation import floor_levels
        levels=floor_levels(model);floors=[levels.index(v[0][3]) for v in group['views']];nd,ed=numbering_step(group['views'],ns,model)
        lines.append(f'{floors[0]}~{floors[-1]} 层共用平面图，图中标注第 {floors[0]} 层编号；每升一层，节点编号增加 {nd}，构件编号增加 {ed}，编号前缀和位数不变。各层标高见立面图。')
    ends=[]
    for kind in KINDS:
        members=[e for e in model['elements'] if e['type']==kind]
        if not members:continue
        pairs=[[ns[n] for n in e['nodes']] for e in members]
        horizontal=[(a,b) for a,b in pairs if a['z']==b['z']]
        direction='X 较小端'+('，X 相同时取 Y 较小端' if any(a['x']==b['x'] and a['y']!=b['y'] for a,b in pairs if kind=='beam' or a['z']==b['z']) else '')
        if kind=='beam':direction='左端' if types=={'beam'} and not spatial else direction
        elif not horizontal:direction='下端'
        elif len(horizontal)!=len(pairs):direction='下端；其中水平杆取 '+direction
        ends.append('各'+KINDS[kind]+' i 端在'+(' ' if direction.startswith('X') else '')+direction)
    lines.append('；'.join(ends)+'。'+('图中仅在例外杆件上画出由 i 端指向 j 端的箭头。' if any(not forward(e,ns) for e in model['elements']) else ''))

    lines=notes['材料与截面'];groups=defaultdict(list)
    for e in model['elements']:groups[(e['material'],e['section'])].append(e['id'])
    for (mat,sec),ids in groups.items():lines.append(f'{member_groups(model,ids)}采用材料 {mat}、截面 {sec}。')
    for m in model['materials']:
        if m['id'] not in {e['material'] for e in model['elements']}:continue
        label={'steel':'钢材','concrete':'混凝土'}.get(m.get('type'),'弹性材料')
        grade=m.get('name','');grade=grade if re.fullmatch(r'(?:C|Q)[0-9]+',grade) else ''
        fields={'E':'E','G':'G','nu':'ν','rho':'ρ'}
        implicit='G' in m and 'nu' in m and math.isclose(m['G'],m['E']/(2*(1+m['nu'])),rel_tol=1e-12)
        values='，'.join(label+' = '+number(m[k])+({'E':' MPa','G':' MPa','rho':' kg/m³'}.get(k,'')) for k,label in fields.items() if k in m and not (k=='G' and implicit))
        lines.append(f'材料 {m["id"]} 为{grade+label}，{values}。')
    for sec in model['sections']:
        if sec['id'] not in {e['section'] for e in model['elements']}:continue
        shape,factor=section_basis(sec,model)
        if shape:
            size=f'{number(shape["B"])} × {number(shape["H"])} mm'
            lines.append(f'截面 {sec["id"]} '+(f'为矩形，宽 × 高为 {size}。' if sec.get('shape') else f'按 {size} 矩形取值，惯性矩取矩形截面值的 {number(factor)} 倍。'))
        else:lines.append(f'截面 {sec["id"]} 的性质为：'+'，'.join(k+' = '+number(v)+(' m²' if k=='A' else ' m⁴') for k,v in sec['properties'].items())+'。')
    rectangles=defaultdict(list)
    for i,line in enumerate(lines):
        match=re.fullmatch(r'截面 (.*?) 为矩形，宽 × 高为 (.*?)。',line)
        if match:rectangles[match[2]].append((i,match[1]))
    for size,items in rectangles.items():
        if len(items)<2:continue
        lines[items[0][0]]=marks('截面 '+sid for _,sid in items)+' 均为矩形，宽 × 高为 '+size+'。'
        for i,_ in items[1:]:lines[i]=''
    lines[:]=[p for p in lines if p]
    if spatial and any(section_basis(s,model)[0] for s in model['sections'] if s['id'] in {e['section'] for e in model['elements'] if e['type'] in ['beam','column']}):
        lines.append('矩形截面的扭转常数按 J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))] 计算，a、t 分别为以 m 计的长、短边。')
    rotated=defaultdict(list)
    for e in model['elements']:
        if e.get('rotation_angle',0):rotated[e['rotation_angle']].append(e['id'])
    for angle,ids in rotated.items():
        assert angle==90,'Review non-quarter-turn section orientation'
        lines.append(f'{member_groups(model,ids)}截面转 90°，长边横放。')
    lines=notes['支座与连接']
    if not spatial:lines.append('所有节点均约束 uy、rx、rz，平面内约束按图示支座采用。')
    if types&{'beam','column'}:lines.append(('梁柱连接' if types>={'beam','column'} else '梁端连接' if 'beam' in types else '柱端连接')+'未注明释放时为刚接。')
    if types&{'truss','brace'}:lines.append(marks(KINDS[t] for t in KINDS if t in types&{'truss','brace'})+'只传轴力，可受拉也可受压。')
    extra=defaultdict(list);unmarked=[]
    for n in model['nodes']:
        if support_kind(n,spatial):continue
        unmarked.append(n['id']);base=[False]*6 if spatial else [False,True,False,True,False,True]
        added=tuple(d for d,on,b in zip(DOFS,n['restraints'],base) if on and not b)
        if added:extra[added].append(n['id'])
    axial={nid for nid in unmarked if all(e['type'] in ['truss','brace'] for e in model['elements'] if nid in e['nodes'])}
    if not spatial and types<= {'truss','brace'}:
        lines=[p for p in lines if not p.startswith('所有节点均约束')]
        notes['支座与连接']=lines
        clauses=['各节点约束平面外自由度 uy、rx、rz']
        for d in ['ux','uz','ry']:
            ids=[nid for ds,group in extra.items() if d in ds for nid in group]
            if not ids:continue
            others=[nid for nid in ns if nid not in ids]
            label='除节点 '+marks(others)+' 外，各节点' if len(others)<len(ids) else '节点 '+marks(ids)
            clauses.append(label+'另约束 '+d)
        lines.append('；'.join(clauses)+'。支座按图示。')
    else:
        for ds,ids in extra.items():lines.append(('未标支座的节点' if set(ids)==set(unmarked) else '仅与轴力杆相连且未标支座的节点' if set(ids)==axial else '除节点 '+marks(n for n in ns if n not in ids)+' 外的所有节点' if len(ids)>len(ns)/2 and len(ns)-len(ids)<=3 else '节点 '+marks(ids))+f'另约束 {marks(ds)}。')
    for e in model['elements']:
        for end,mask in e.get('releases',{}).items():lines.append(f'构件 {e["id"]} 的 {end} 端释放 {marks(k for k,v in mask.items() if v)}；未列出的端部自由度不释放。')
    lines=notes['分析要求']
    for n in model['nodes']:
        if 'mass' in n:lines.append(f'节点 {n["id"]} 的集中质量为 {number(n["mass"])} t。')
    control=model.get('analysis_control',{})
    disabled=[label for k,label in [('p_delta','P-Δ 效应'),('rigid_offsets','刚域'),('construction_stage','施工阶段')] if not control.get(k)]
    enabled=[label for k,label in [('p_delta','P-Δ 效应'),('rigid_offsets','刚域'),('construction_stage','施工阶段')] if control.get(k)]
    analysis=('按线弹性小位移分析' if control.get('mass_source') else '按线弹性小位移静力分析')+('，不考虑'+marks(disabled) if disabled else '')+('，考虑'+marks(enabled) if enabled else '')
    analysis+='，自重'+('自动计入 '+control.get('self_weight_case_id','D')+' 工况' if control.get('self_weight') else '不自动计入')+'。'
    if spatial and (types>={'beam','column'} and len({n['z'] for n in model['nodes']})>2 or control.get('rigid_floor')):analysis+=('采用' if control.get('rigid_floor') else '不采用')+'刚性楼板。'
    lines.append(analysis)
    if control.get('mass_source'):lines.append('质量集中于节点，只计 '+marks(k.upper() for k in control['mass_directions'])+' 向。')
    return notes if parts else '\n\n'.join('## '+k+'\n\n'+'\n\n'.join(v) for k,v in notes.items())+'\n'


def load_notes(cases,model=None):
    lines=[];seen_cases=[]
    labels={'fx':'Fx','fy':'Fy','fz':'Fz','mx':'Mx','my':'My','mz':'Mz','wx':'wx','wy':'wy','wz':'wz'}
    for case in sorted(cases,key=lambda c:(['D','Q','W'].index(c['id']) if c['id'] in ['D','Q','W'] else 3)):
        first_line=len(lines)
        kind={'dead':'恒载','live':'活载','wind':'风荷载','other':'其他荷载'}[case.get('type','other')]
        lines.append(f'工况 {case["id"]} 为{kind}工况。')
        signature=[{k:v for k,v in load.items() if k!='id'} for load in case['loads']]
        prior=next((cid for sig,cid in seen_cases if sig==signature),None) if model is not None and signature else None
        if prior:
            lines.append(f'本工况的外加荷载与工况 {prior} 相同。');continue
        seen_cases.append((signature,case['id']))
        if not case['loads']:lines.append('该工况无外加荷载。')
        grouped=[]
        for load in case['loads']:
            signature={k:v for k,v in load.items() if k not in ['id','node','element']}
            for sig,items in grouped:
                if sig==signature and load['type'] in ['distributed','nodal'] and model is not None and not {'start','end'}&load.keys():items.append(load);break
            else:grouped.append((signature,[load]))
        for signature,items in grouped:
            load=items[0];kind=load['type']
            if kind=='displacement':
                lines.append('节点 '+load['node']+' 的支座位移为 '+ '，'.join(k+' = '+number(v)+(' rad' if k.startswith('r') else ' m') for k,v in load.items() if k in DOFS)+'。');continue
            target='节点 '+marks(l['node'] for l in items) if kind=='nodal' else member_groups(model,[l['element'] for l in items]) if model is not None else '构件 '+load['element'];components=[]
            for k,label in labels.items():
                if k in load and load[k]!=0:
                    unit='kN/m' if k.startswith('w') else 'kN·m' if k.startswith('m') else 'kN';components.append(label+' = '+number(load[k])+' '+unit)
            frame='全局' if load.get('reference_frame','global')=='global' else '局部'
            extent=''
            if 'start' in load or 'end' in load:extent=f'，沿杆件从 {number(load.get("start",0))} m 到 '+(number(load['end'])+' m' if 'end' in load else 'j 端')
            lines.append((('荷载 '+load['id']+'：' if 'id' in load else '') if model is None else '')+'在'+target+('上各作用' if len(items)>1 and kind=='nodal' else '上作用')+frame+'坐标系下的'+('均布线荷载' if kind=='distributed' else '集中荷载')+'：'+'，'.join(components)+extent+'。')
        if model is not None:
            # Coalesce one load rule with different values/locations within this case.
            entries=lines[first_line+1:];groups=defaultdict(list)
            for i,line in enumerate(entries):
                match=re.fullmatch(r'在(.*?)(?:上作用|作用)(全局|局部)坐标系下的均布线荷载：(.*?)。',line)
                if match and '沿杆件从' not in match[3]:groups[match[2]].append((i,match[1],match[3]))
            for frame,items in groups.items():
                if len(items)<2:continue
                entries[items[0][0]]=frame+'坐标系下的均布线荷载：'+'；'.join(target+'：'+value for _,target,value in items)+'。'
                for i,_,_ in items[1:]:entries[i]=''
            lines[first_line+1:]=[line for line in entries if line]
    return '\n\n'.join(lines)+'\n'


def zone_notes(rules,types=None,model=None):
    from .analyses import widths
    project='equipmentAction' in rules
    if project:
        ns={n['id']:n for n in model['nodes']}
        sloping=any(ns[e['nodes'][0]]['z']!=ns[e['nodes'][1]]['z'] for e in model['elements'])
    else:sloping=any(a['z']!=b['z'] for line,_ in widths(model,rules) for a,b in zip(line,line[1:]))
    wind='W 按实际斜面面积计算，沿向上的表面法线' if sloping else 'W 为向上的面荷载，按水平面积计算'
    lines=[f'重力加速度取 {number(rules["gravityMPerS2"])} m/s²。D、Q 的面荷载按水平投影面积计算，方向为全局 -Z；{wind}。各分区按 X 范围划分。']
    if not project:
        lines.append('每个 X/Y 位置取最高的节点作为屋面节点；在各条 Y 线上，以相邻屋面节点为条带的两端支承。按到两端的线性距离权重积分，将条带荷载分配到两个节点，保持合力和一阶矩。这是集中到节点的单向楼盖模型，不作板壳分析。')
        if rules['stripWidthM'] is not None:lines.append('条带宽度为 '+number(rules['stripWidthM'])+' m。')
        else:lines.append('平面 Y 向两边界分别为 '+marks(number(v) for v in rules['planEdgesY'])+' m；相邻 Y 线的中点为条带分界。')
    if project:
        lines += [f'受荷宽度分区（X = {number(z["startX"])}~{number(z["endX"])} m）：Y 向宽度为 {number(z["widthM"])} m。' for z in rules['zones']]
        lines.append('受荷宽度分界与 Q 面压分界相互独立；以下为 D、Q、W 的初始面压分区。')
    for z in rules['zones']:
        lines.append(f'{z["id"]}（X = {number(z["startX"])}~{number(z["endX"])} m）：D、Q、W 面荷载分别为 '+marks(number(z[k]) for k in ['D','Q','W'])+' kN/m²。')
    types=set(KINDS) if types is None else types
    weights=[]
    if types&{'beam','column'}:weights.append(('梁柱' if types>={'beam','column'} else '梁' if 'beam' in types else '柱')+'自重为沿全局 -Z 的均布线荷载 ρAg/1000')
    if types&{'truss','brace'}:weights.append('轴力杆的自重 ρALg/1000 由两端节点各承担一半')
    lines.append('构件自重显式计入 D，自动自重关闭。'+'；'.join(weights)+'。ρ 的单位为 kg/m³，A 为 m²'+('，L 为 m' if types&{'truss','brace'} else '')+'。')
    if project:
        e=rules['equipmentAction'];components='，'.join(k+' = '+number(e[v])+' kN' for k,v in [('Fx','fxKN'),('Fy','fyKN')] if e[v])
        lines.append(f'主体另受独立的 {e["case"]} 工况设备力，位置 X = {number(e["positionX"])} m，{components}；按线性距离权重分配给设备力位置两侧最近的两个传力节点（即上部支座对应的主体节点），保持合力和一阶矩。')
    else:
        a=rules['horizontalAction'];components='，'.join('总 '+k+' = '+number(a[v])+' kN' for k,v in [('Fx','fxKN'),('Fy','fyKN')] if a[v])
        lines.append(f'在作为屋面条带端点的节点中，取 Z 最高的全部节点等分 W 工况水平力，{components}。')
    if project:
        gravity,area=lines[0].split('。',1)
        cut=next(i for i,p in enumerate(lines) if p.startswith('构件自重'))
        lines=[gravity+'。',*lines[cut:],'### 上部梁',area,*lines[1:cut]]
    return '\n\n'.join(lines)+'\n'


def combination_notes(combinations):
    def expression(factors):
        return ''.join((' − ' if v<0 else ' + ' if i else '')+(number(abs(v)) if abs(v)!=int(abs(v)) else str(int(abs(v)))+'.0')+k for i,(k,v) in enumerate(factors.items()))
    return '\n\n'.join('荷载组合 '+c['id']+'：'+expression(c.get('factors',{}))+'。' for c in combinations)+'\n'


def floor_notes(metadata):
    groups=defaultdict(list)
    for f in metadata.get('floorAreaLoads',[]):groups[f['case']].append(f)
    lines=[]
    for case,rows in groups.items():
        pressures=defaultdict(list)
        for f in rows:pressures[f['pressureKNPerM2']].append(f['level'])
        values='，'.join(marks(str(level) for level in levels)+' 层为 '+number(pressure)+' kN/m²' for pressure,levels in pressures.items())
        lines.append(f'{case} 工况楼面面荷载：{values}；沿全局 -Z 作用，只分配给 X 向梁，受荷宽度为相邻保留 Y 向跨宽的一半之和。')
    if lines:lines.append('换算后的线荷载已列入上述工况，不重复施加。')
    return '\n\n'.join(lines)


def report_notes(task):
    text='按 task.json 指定的字段、位置和工况提交结果，保留正负号，注明单位和求解作业编号（jobId）。'
    if task.get('requireShapes'):text+='同时报告所要求模态的振型。'
    if task.get('reportMassTotal'):text+='报告参与质量总量。'
    if task.get('kind')=='analysis':text+='对各方案报告全结构的位移、内力控制指标及控制位置；要求比较时报告相对变化。'
    if task.get('kind')=='project':text+='报告最终设计、可行性、总体积、控制指标及位置、接口传力或位移和各模型的求解记录；各项限值见 task.json。'
    return text+'\n'
