"""Chinese question wording and the non-geometric drawing specifications."""
from collections import defaultdict
import re
import math

DOFS=['ux','uy','uz','rx','ry','rz']
def number(v):
    rounded=format(v,'.12g')
    if math.isclose(float(rounded),v,rel_tol=1e-12,abs_tol=0):return rounded
    for divisor in range(2,100):
        numerator=format(v*divisor,'.12g')
        if math.isclose(float(numerator)/divisor,v,rel_tol=5e-13,abs_tol=0):return numerator+' / '+str(divisor)
    raise ValueError('Value needs an exact engineering expression: '+repr(v))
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
    return text.strip()


def model_notes(model):
    from .drawings import support_kind
    spatial=model['coordinate_system']['dimension']=='3d';lines=[]
    lines.append('采用 SI 单位制。全局 Z 轴向上，X、Y 轴为水平方向；图中长度和标高的单位为 m。尺寸链起点处注明全局坐标，视图的固定坐标见图名；同编号节点在各投影中相互对应。'+('结构在 X-Z 平面内。所有节点均约束 uy、rx、rz，平面内约束按图中支座符号确定。' if not spatial else '按空间结构分析。'))
    from .drawings import plan_groups
    for group in plan_groups(model):
        if len(group['views'])<2:continue
        view,base=group['views'][0];base_es={tuple(base.index(n) for n in e['nodes']):e['id'] for e in view[5]}
        for target,ids in group['views'][1:]:
            lines.append('相同平面采用同一张图，节点编号对应：'+marks(a+'→'+b for a,b in zip(base,ids))+'；构件编号对应：'+marks(base_es[tuple(ids.index(n) for n in e['nodes'])]+'→'+e['id'] for e in target[5])+'。各层标高见立面图。')
    lines.append('图中实心点为节点，交叉处没有节点标记时不相连。杆件编号旁的引线指向该杆件，箭头由 i 端指向 j 端；空心圆表示相应杆端铰接。固定端、固定铰和滑动铰均按通常的支座符号绘制。梁柱节点未注明释放时为刚接；truss、brace 构件只传轴力，可受拉也可受压。')
    groups=defaultdict(list)
    for e in model['elements']:
        groups[(e['type'],e['material'],e['section'],e.get('rotation_angle',0))].append(e['id'])
    kinds={'beam':'梁','column':'柱','truss':'桁架杆','brace':'支撑杆'}
    for (kind,mat,sec,angle),ids in groups.items():lines.append(f'构件 {marks(ids)} 为{kinds[kind]}（{kind}），采用材料 {mat}、截面 {sec}，截面转角为 {number(angle)}°。')
    # The planar suppression of inactive DOFs is distinct from a physical
    # support. Remaining nonstandard restraints are stated in words.
    extra=defaultdict(list)
    for n in model['nodes']:
        kind=support_kind(n,spatial)
        if kind:continue
        base=[False]*6 if spatial else [False,True,False,True,False,True]
        added=tuple(d for d,on,b in zip(DOFS,n['restraints'],base) if on and not b)
        if added:extra[added].append(n['id'])
    for ds,ids in extra.items():lines.append(f'节点 {marks(ids)} 另约束 {marks(ds)}，其余自由度按上述约定处理。')
    for m in model['materials']:
        if m['id'] not in {e['material'] for e in model['elements']}:continue
        fields={'E':'弹性模量 E（MPa）','G':'剪切模量 G（MPa）','nu':'泊松比 ν','rho':'密度 ρ（kg/m³）'}
        s='；'.join(label+' = '+number(m[k]) for k,label in fields.items() if k in m)
        lines.append(f'材料 {m["id"]}：{m.get("name",m["id"])}，类型为 {m.get("type","custom")}；{s}。')
    for sec in model['sections']:
        if sec['id'] not in {e['section'] for e in model['elements']}:continue
        shape=sec.get('shape',{});props=sec.get('properties',{});parts=[]
        for k,v in shape.items():parts.append(('形状' if k=='kind' else k+'（mm）')+' = '+(number(v) if isinstance(v,(int,float)) else str(v)))
        for k,v in props.items():parts.append(k+('（m²）' if k=='A' else '（m⁴）')+' = '+number(v))
        lines.append(f'截面 {sec["id"]}：'+ '；'.join(parts)+'。')
    vectors=defaultdict(list)
    for eid,v in model.get('metadata',{}).get('elementReferenceVectors',{}).items():vectors[tuple(v)].append(eid)
    for v,ids in vectors.items():lines.append(f'构件 {marks(ids)} 的局部参考向量为全局 [{", ".join(number(x) for x in v)}]。')
    for e in model['elements']:
        for end,mask in e.get('releases',{}).items():
            lines.append(f'构件 {e["id"]} 的 {end} 端释放 {marks(k for k,v in mask.items() if v)}；未列出的端部自由度不释放。')
    for n in model['nodes']:
        if 'mass' in n:lines.append(f'节点 {n["id"]} 的集中质量为 {number(n["mass"])} t。')
    control=model.get('analysis_control',{});names={'self_weight':'自动自重','rigid_floor':'刚性楼板','p_delta':'P-Δ 效应','rigid_offsets':'刚域偏移','construction_stage':'施工阶段分析'}
    lines.append('分析设置：'+'；'.join(names[k]+('开启' if v else '关闭') for k,v in control.items() if k in names)+'。')
    if control.get('mass_source'):lines.append('质量来源为 '+control['mass_source']+'，参与方向为 '+marks(control['mass_directions'])+'。')
    if control.get('self_weight_case_id'):lines.append('自动自重计入 '+control['self_weight_case_id']+' 工况。')
    return '\n\n'.join(lines)+'\n'


def load_notes(cases):
    lines=[]
    labels={'fx':'Fx','fy':'Fy','fz':'Fz','mx':'Mx','my':'My','mz':'Mz','wx':'wx','wy':'wy','wz':'wz'}
    for case in cases:
        lines.append(f'工况 {case["id"]}，类型为 {case.get("type","other")}。')
        for load in case['loads']:
            kind=load['type']
            if kind=='displacement':
                lines.append('节点 '+load['node']+' 的支座位移为 '+ '，'.join(k+' = '+number(v)+(' rad' if k.startswith('r') else ' m') for k,v in load.items() if k in DOFS)+'。');continue
            target='节点 '+load['node'] if kind=='nodal' else '构件 '+load['element'];components=[]
            for k,label in labels.items():
                if k in load:
                    unit='kN/m' if k.startswith('w') else 'kN·m' if k.startswith('m') else 'kN';components.append(label+' = '+number(load[k])+' '+unit)
            frame='全局' if load.get('reference_frame','global')=='global' else '局部'
            extent=''
            if 'start' in load or 'end' in load:extent=f'，沿杆件从 {number(load.get("start",0))} m 到 '+(number(load['end'])+' m' if 'end' in load else 'j 端')
            lines.append(('荷载 '+load['id']+'：' if 'id' in load else '')+'在'+target+' 上作用'+frame+'坐标系下的'+('均布线荷载' if kind=='distributed' else '集中荷载')+'：'+'，'.join(components)+extent+'。')
    return '\n\n'.join(lines)+'\n'


def zone_notes(rules):
    lines=[f'重力加速度取 {number(rules["gravityMPerS2"])} m/s²。D、Q 的面荷载按水平投影面积计算，方向为全局 -Z；W 按实际斜面面积计算，沿向上的表面法线。分区在 X 方向截断。']
    project='equipmentAction' in rules
    if not project:
        lines.append('每个 X/Y 位置取最高的节点作为屋面节点；在各条 Y 线上，以相邻屋面节点为条带的两端支承。按到两端的线性距离权重积分，将条带荷载分配到两个节点，保持合力和一阶矩。这是集中到节点的单向楼盖模型，不作板壳分析。')
        if rules['stripWidthM'] is not None:lines.append('条带宽度为 '+number(rules['stripWidthM'])+' m。')
        else:lines.append('平面 Y 向两边界分别为 '+marks(number(v) for v in rules['planEdgesY'])+' m；相邻 Y 线的中点为条带分界。')
    for z in rules['zones']:
        lines.append(f'分区 {z["id"]}：X 从 {number(z["startX"])} m 到 {number(z["endX"])} m，'+(f'宽度为 {number(z["widthM"])} m，' if 'widthM' in z else '')+'D、Q、W 的面压分别为 '+marks(number(z[k]) for k in ['D','Q','W'])+' kN/m²。')
    lines.append('构件自重显式计入 D，自动自重关闭。梁柱自重为沿全局 -Z 的均布线荷载 ρAg/1000；轴力杆的自重 ρALg/1000 由两端节点各承担一半。ρ 的单位为 kg/m³，A 为 m²，L 为 m。')
    if project:
        e=rules['equipmentAction'];lines.append(f'主体另受独立的 {e["case"]} 工况设备力，位置 X = {number(e["positionX"])} m，Fx = {number(e["fxKN"])} kN，Fy = {number(e["fyKN"])} kN；按到相邻两个接口的线性距离权重分配，保持合力和一阶矩。')
    else:
        a=rules['horizontalAction'];lines.append(f'在 Z 最高的一组屋面节点上等分 W 工况水平力，总 Fx = {number(a["fxKN"])} kN，总 Fy = {number(a["fyKN"])} kN。')
    return '\n\n'.join(lines)+'\n'


def combination_notes(combinations):
    def expression(factors):
        return ''.join((' − ' if v<0 else ' + ' if i else '')+(format(abs(v),'.12g') if abs(v)!=int(abs(v)) else str(int(abs(v)))+'.0')+k for i,(k,v) in enumerate(factors.items()))
    return '\n\n'.join('荷载组合 '+c['id']+'：'+expression(c.get('factors',{}))+'。' for c in combinations)+'\n'


def floor_notes(metadata):
    lines=[]
    for floor in metadata.get('floorAreaLoads',[]):
        groups=defaultdict(list)
        for e in floor['members']:groups[(e['tributaryWidthM'],e['lineLoadKNPerM'],tuple(e['globalDirection']))].append(e['member'])
        for (width,load,direction),ids in groups.items():
            lines.append(f'第 {floor["level"]} 层的 {floor["case"]} 工况楼面荷载：面压 {number(floor["pressureKNPerM2"])} kN/m²，只分配给 X 向梁，受荷宽度为相邻保留 Y 向跨宽的一半之和。构件 {marks(ids)} 的受荷宽度为 {number(width)} m，对应线荷载 {number(load)} kN/m，方向为全局 [{", ".join(number(v) for v in direction)}]。该线荷载已包含在上述工况荷载中，不重复施加。')
    return '\n\n'.join(lines)+'\n' if lines else ''


def report_notes(task):
    lines=['按 task.json 的字段名提交结果，响应值保留正负号并注明单位，同时报告求解作业编号（jobId）。']
    for q in task.get('requests',[]):
        if 'selection' in q:
            selection=q['selection'];loc=q['location'];where=('节点 ' if loc['kind']=='node' else '构件 ')+loc['id']
            if 'positionM' in loc:where+=' 距 i 端 '+number(loc['positionM'])+' m 的'+('右侧' if loc['side']=='right' else '左侧')+'截面'
            lines.append(('工况 ' if selection['kind']=='case' else '组合 ')+selection['id']+' 下，报告'+where+'的 '+q['component']+'，单位 '+q['unit']+'，结果字段为 '+q['id']+'。')
        elif q.get('path',[None])[0]=='modes':
            labels={'period':'周期','frequency':'频率','effectiveMass':'有效质量'};p=q['path'];lines.append(f'报告第 {p[1]+1} 阶模态的{labels[p[2]]}，单位 {q["unit"]}，结果字段为 {q["id"]}。')
        else:
            path='/'.join(map(str,q['path']));lines.append(f'报告结果路径 {path} 对应的响应，单位 {q["unit"]}，结果字段为 {q["id"]}。'+('在全部匹配值中取绝对值最大的值，保留原符号。' if q.get('operation')=='max_abs' else ''))
    if task.get('requireShapes'):lines.append('同时报告所要求模态的振型。')
    if task.get('reportMassTotal'):lines.append('报告参与质量总量。')
    if task.get('kind')=='analysis':lines.append('对 task.json 中列出的各方案，报告全结构的竖向位移、水平位移合量和构件内力控制指标及控制位置；需要比较时，报告相对变化和各方案的求解作业编号。')
    labels={'upperVertical':'上部全部节点的竖向位移绝对值','primaryVertical':'主体全部节点的竖向位移绝对值','primaryLateral':'主体全部节点的水平位移合量 sqrt(ux²+uy²)','primaryEndAction':'主体梁柱端截面 M2/M3 的绝对值（主体只有轴力杆时取 N 的绝对值）'}
    for c in task.get('constraints',[]):lines.append('在全部规定组合下，'+labels[c['id']]+'不得超过 '+number(c['absoluteLimit'])+' '+c['unit']+'。报告最大绝对值时保留相应响应的原符号。')
    return '\n\n'.join(lines)+'\n'
