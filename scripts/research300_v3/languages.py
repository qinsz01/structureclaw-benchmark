"""Deterministic bilingual presentation templates; numbers and answer marks pass through."""
from functools import lru_cache
import re

HAN=re.compile(r'[\u3400-\u9fff]')

# Templates consume whole engineering clauses, with recursive position/group phrases.
# A missing production is an error, never a partially translated public packet.
PAIRS='''
结构概况\tStructure
材料与截面\tMaterials and sections
支座与连接\tSupports and connections
荷载与组合\tLoads and combinations
分析要求\tAnalysis
需要报告的结果\tRequired results
主体\tprimary structure
上部梁\tupper beam
上部\tupper structure
编号\tID
所属\tSubstructure
支座\tSupport
i 节点\ti node
j 节点\tj node
类型\tType
方案\tOption
宽度系数\tWidth factor
高度系数\tDepth factor
时间 (s)\tTime (s)
加速度 ({0})\tAcceleration ({0})
固定\tfixed
铰接\tpinned
竖向滑动\tvertical roller
自由\tfree
约束 {0}\trestrained: {0}
梁\tbeam
柱\tcolumn
桁架杆\ttruss member
斜撑\tbrace
边跨\touter span
中跨\tmiddle span
角柱\tcorner column
边柱\tedge column
中柱\tinterior column
斜杆钢材\tbracing steel
悬挑\toverhang
总荷载\ttotal load
西区\twest zone
东区\teast zone
所有杆件均为{0}\tAll members are {0}s
采用 SI 单位制，全局 Z 轴向上，X、Y 轴为水平方向；{0}长度及标高以 m 为单位\tUse SI units, with global Z upward and X and Y horizontal; {0}lengths and elevations are in m
采用 SI 单位制，全局 Z 轴向上，X、Y 轴为水平方向；长度及标高以 m 为单位\tUse SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m
图中\tdrawing\x20
结构位于 X-Z 平面内\tThe structure lies in the X-Z plane
按空间结构分析\tAnalyze the structure in three dimensions
竖直杆件为柱，其余杆件为梁\tVertical members are columns; all other members are beams
连接上下层的杆件为柱，同层杆件为梁\tMembers connecting levels are columns; members within a level are beams
水平杆件为梁，其余杆件为桁架杆\tHorizontal members are beams; all other members are truss members
从最低标高起的竖杆为柱，其余杆件为桁架杆\tVertical members starting at the lowest elevation are columns; all other members are truss members
水平杆件为梁，竖直杆件为柱，其余斜杆为桁架杆\tHorizontal members are beams, vertical members are columns, and the remaining inclined members are truss members
第 n 层指自下而上第 n 层柱及其顶部的梁和节点，柱底为第 0 层\tLevel n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0
第 n 层指自下而上第 n 个层间及其顶部的杆件和节点，最低层底为第 0 层\tLevel n denotes the nth story from the bottom and the members and nodes at its top; the lowest story starts at Level 0
{0}采用材料 {1}、截面 {2}\tAssign material {1} and section {2} to {0}
材料 {0} 为{1}，{2}\tMaterial {0} is {1}: {2}
钢材\tsteel
混凝土\tconcrete
弹性材料\telastic material
{0}钢材\t{0} steel
{0}混凝土\t{0} concrete
弹性模量 E（MPa） = {0}\tE = {0} MPa
剪切模量 G（MPa） = {0}\tG = {0} MPa
泊松比 ν = {0}\tν = {0}
密度 ρ（kg/m³） = {0}\tρ = {0} kg/m³
截面 {0} 为矩形，宽 × 高为 {1}\tSection {0} is rectangular, with width × depth = {1}
截面{0}为矩形，宽 × 高为 {1}\tSection {0} is rectangular, with width × depth = {1}
截面 {0} 按 {1} 矩形取值，惯性矩取矩形截面值的 {2} 倍\tSection {0} has the properties of a {1} rectangle, with both second moments of area multiplied by {2}
截面{0}按 {1} 矩形取值，惯性矩取矩形截面值的 {2} 倍\tSection {0} has the properties of a {1} rectangle, with both second moments of area multiplied by {2}
截面 {0} 的性质为：{1}\tSection {0} has the following properties: {1}
矩形截面的扭转常数按 J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))] 计算，a、t 分别为以 m 计的长、短边\tFor rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m
{0}截面转 90°，长边横放\tRotate the sections of {0} by 90°, with the longer side horizontal
所有节点均约束 uy、rx、rz，平面内约束按以下说明采用\tRestrain uy, rx and rz at every node; apply the in-plane restraints specified below
所有节点均约束 uy、rx、rz，平面内约束按图示支座采用\tRestrain uy, rx and rz at every node; use the supports shown for in-plane restraints
所有节点均约束 uy、rx、rz，平面内约束按节点表采用\tRestrain uy, rx and rz at every node; use the node schedule for in-plane restraints
梁柱连接未注明释放时为刚接\tBeam-column connections are rigid unless releases are specified
梁端连接未注明释放时为刚接\tBeam-end connections are rigid unless releases are specified
柱端连接未注明释放时为刚接\tColumn-end connections are rigid unless releases are specified
{0}只传轴力，可受拉也可受压\t{0} carry axial force only, in tension or compression
{0}另约束 {1}，其余自由度按上述约定处理\tAdditionally restrain {1} at {0}; apply the preceding conventions to the other degrees of freedom
仅与轴力杆相连且未标支座的节点\tunsupported nodes connected only to axial members
未标支座的节点\tnodes without support symbols
{0} 的集中质量为 {1} t\tThe lumped mass at {0} is {1} t
构件 {0} 的 {1} 端释放 {2}；未列出的端部自由度不释放\tRelease {2} at end {1} of member {0}; retain all unlisted end degrees of freedom
{0}采用固定支座\tProvide fixed supports at {0}
{0}采用铰支座\tProvide pinned supports at {0}
{0}采用竖向滑动支座\tProvide vertical rollers at {0}
{0}采用约束 {1}，其余自由度开放\tRestrain {1} at {0}; leave all other degrees of freedom free
所有底层节点\tall base nodes
所有节点\tall nodes
按线弹性小位移静力分析，{0}，自重{1}\tUse linear elastic small-displacement static analysis, {0}; {1}
按线弹性小位移分析，{0}，自重{1}\tUse linear elastic small-displacement analysis, {0}; {1}
不考虑 P-Δ 效应、刚域、施工阶段\texcluding P-Δ effects, rigid offsets and construction stages
不自动计入\tdo not include self-weight automatically
自动计入 {0} 工况\tinclude self-weight automatically in load case {0}
不采用刚性楼板\tDo not use rigid diaphragms
采用刚性楼板\tUse rigid diaphragms
质量集中于节点，只计 {0} 向\tLump masses at nodes and include only the {0} direction
工况 {0} 为{1}工况\tLoad case {0} is a {1} case
恒载\tdead-load
活载\tlive-load
风荷载\twind-load
其他荷载\tother-load
{0} 的支座位移为 {1}\tThe prescribed support displacement at {0} is {1}
在{0}上作用{1}坐标系下的{2}：{3}\tApply the following {1} {2} to {0}: {3}
全局\tglobal
局部\tlocal
均布线荷载\tuniform line load
集中荷载\tconcentrated load
沿杆件从 {0} m 到 {1}\tfrom {0} m to {1} along the member
荷载组合 {0}：{1}\tLoad combination {0}: {1}
重力加速度取 {0} m/s²\tTake gravitational acceleration as {0} m/s²
D、Q 的面荷载按水平投影面积计算，方向为全局 -Z；W 按实际斜面面积计算，沿向上的表面法线\tCalculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal
分区在 X 方向截断\tClip load zones in the X direction
每个 X/Y 位置取最高的节点作为屋面节点；在各条 Y 线上，以相邻屋面节点为条带的两端支承\tAt each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip
按到两端的线性距离权重积分，将条带荷载分配到两个节点，保持合力和一阶矩\tIntegrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment
这是集中到节点的单向楼盖模型，不作板壳分析\tUse this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis
条带宽度为 {0} m\tThe strip width is {0} m
平面 Y 向两边界分别为 {0} m；相邻 Y 线的中点为条带分界\tThe two plan boundaries in Y are {0} m; strip boundaries lie midway between adjacent Y lines
分区 {0}：X 从 {1} m 到 {2} m，{3}\t{0} (X = {1}–{2} m): {3}
{0}：X 从 {1} m 到 {2} m，宽度为 {3} m，{4}\t{0} (X = {1}–{2} m; tributary width {3} m in Y): {4}
D、Q、W 的面压分别为 {0} kN/m²\tD, Q and W area loads are {0} kN/m², respectively
构件自重显式计入 D，自动自重关闭\tInclude member self-weight explicitly in D and disable automatic self-weight
梁柱自重为沿全局 -Z 的均布线荷载 ρAg/1000；轴力杆的自重 ρALg/1000 由两端节点各承担一半\tApply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node
ρ 的单位为 kg/m³，A 为 m²，L 为 m\tUse kg/m³ for ρ, m² for A and m for L
主体另受独立的 {0} 工况设备力，位置 X = {1} m，Fx = {2} kN，Fy = {3} kN；按线性距离权重分配给设备力位置两侧最近的两个传力节点（即上部支座对应的主体节点），保持合力和一阶矩\tThe primary structure also carries an independent equipment force in case {0} at X = {1} m, with Fx = {2} kN and Fy = {3} kN; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports), preserving the resultant and first moment
在 Z 最高的一组屋面节点上等分 W 工况水平力，总 Fx = {0} kN，总 Fy = {1} kN\tDistribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = {0} kN and total Fy = {1} kN
调整活荷载分区时，总量保持初始分区值不变\tKeep the total live load equal to its initial value when changing the load zones
方案 relocated（答题卡中的方案名）只调整 Q：以 X = {0} m 为界，西、东面压之比为 {1}，活荷载总量仍为 {2} kN\tScenario relocated changes only Q: the boundary is X = {0} m, the west-to-east pressure ratio is {1}, and the total live load remains {2} kN
D、W、自重和其余输入不变\tKeep D, W, self-weight and all other inputs unchanged
质量由 D + {0}×Q 的重力荷载除以 g 计算，仅用于 X 向运动\tCalculate mass as the gravity load D + {0}×Q divided by g, for motion in X only
梁柱自重产生的质量按两端各一半分配；X 向固定节点不计入参与质量，不再由材料密度自动生成质量\tAllocate half the mass from beam and column self-weight to each end; exclude nodes restrained in X from the participating mass, and do not generate additional mass automatically from material density
模态分析，计算前 {0} 阶振型，只计 {1} 向\tPerform modal analysis for the first {0} modes, in the {1} direction only
时程分析\tPerform a time-history analysis
时间步长 {0} s\ttime step {0} s
计算时长 {0} s\tduration {0} s
阻尼比 {0}\tdamping ratio {0}
只计 {0} 向\tinclude only the {0} direction
地面加速度单位为 {0}\tGround acceleration is in {0}
监测节点为 {0}\tMonitor nodes {0}
监测构件为 {0}\tMonitor members {0}
监测支座节点为 {0}\tMonitor support nodes {0}
地震波见 {0}\tGround motion is provided in {0}
按 task.json 指定的字段、位置和工况提交结果，保留正负号，注明单位和求解作业编号（jobId）\tSubmit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId)
同时报告所要求模态的振型\tAlso report the requested mode shapes
报告参与质量总量\tReport the total participating mass
对各方案报告全结构的位移、内力控制指标及控制位置；要求比较时报告相对变化\tFor each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested
报告最终设计、可行性、总体积、控制指标及位置、接口传力或位移和各模型的求解记录；各项限值见 task.json\tReport the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json
其余输入保持不变\tKeep all other inputs unchanged
根据图表和建模约定建立模型，完成指定分析\tBuild the model from the supplied information and perform the specified analysis
报告结果时保留正负号，写明单位和求解作业编号（jobId）\tRetain signs in the results, and state units and solver job IDs (jobId)
按本轮资料建立框架，用指定的商业引擎计算要求的响应，保留正负号，并按要求提交结构化结果\tBuild the frame from this turn's data, calculate the requested signed responses using the specified commercial engine, and submit the required structured results
根据首轮资料建立模型，按规定换算荷载，完成 task.json 中的设计和分析要求\tBuild the model from the first-turn data, convert loads as specified, and complete the design and analysis requirements in task.json
比较 baseline 和 relocated 两种使用分区下的全局控制指标及其相对变化\tCompare the global governing metrics and their relative changes for the baseline and relocated load-zone scenarios
Q 的总量不变，仍需重新计算荷载分配和控制位置\tThe total Q is unchanged; recalculate the load distribution and governing locations
用本轮的 D 和规定比例的 Q 重新计算参与 X 向运动的质量\tRecalculate the mass participating in X from this turn's D and the specified fraction of Q
即使活荷载总量不变，也要重新计算质量分布\tRecalculate the mass distribution even when the total live load is unchanged
只将本轮修改应用到上一轮确认的状态，其余输入保持不变\tApply only this turn's changes to the previously confirmed state, retaining all other inputs
恢复初始值时以第 1 轮为准\tUse turn 1 when restoring initial values
按 engineering-brief.md 建立各工况荷载，面压按受荷宽度只换算一次\tEstablish each load case from engineering-brief.md, converting area pressure using the tributary width exactly once
几何和支座见结构图，材料、截面、荷载与简化假定见 engineering-brief.md\tGeometry and supports are shown in the structural drawings; materials, sections, loads and simplifying assumptions are specified in engineering-brief.md
本轮只查询结果，沿用上一轮的求解作业，按答题卡报告本轮要求的结果\tThis turn requests results only; reuse the previous solver jobs and report the results requested by the task.json
将 {0} 工况中的外加荷载乘以 {1}，支座位移不变\tMultiply the applied loads in case {0} by {1}, keeping prescribed support displacements unchanged
将 {0} 工况恢复为第 {1} 轮的荷载\tRestore load case {0} to its turn-{1} loads
将截面 {0} 的各项截面性质乘以 {1}\tMultiply all properties of section {0} by {1}
将矩形截面 {0} 的宽、高分别乘以 {1}、{2}，按新尺寸重算截面性质\tMultiply the width and depth of rectangular section {0} by {1} and {2}, respectively, and recalculate its properties from the new dimensions
将节点 {0} 的 {1} 坐标改为 {2} m\tChange the {1} coordinate of node {0} to {2} m
将材料 {0} 的 {1} 改为 {2} MPa\tChange {1} of material {0} to {2} MPa
材料 {0} 的牌号改为 {1}\tChange the grade of material {0} to {1}
删除节点 {0}\tDelete the following nodes: {0}
删除构件 {0}\tDelete the following members: {0}
以以下荷载替换 {0} 工况原有外加荷载：\tReplace the applied loads in case {0} with the following:
活荷载 Q 的分区界线改为 X = {0} m，西区与东区面压之比为 {1}，活荷载总量仍为 {2} kN；按受荷范围重新分配，D、W、自重和结构不变\tMove the Q load-zone boundary to X = {0} m, with west-to-east pressure ratio {1} and total live load unchanged at {2} kN; redistribute it over the tributary area, retaining D, W, self-weight and the structure
在{0}增加设备恒载 {1} kN，竖直向下，仅计入 D；保留上一轮 Q 的分区和面压\tAdd an equipment dead load of {1} kN vertically downward at {0}, in D only; retain the previous turn's Q zones and pressures
屋面距 X = {0} m 最近的节点（距离相同时先取 Z 最高、再取 |Y| 最小的节点）\tthe roof node nearest X = {0} m (break ties by greatest Z, then smallest |Y|)
上部梁中跨跨中节点 {0}\tnode {0} at midspan of the upper beam's middle span
将 Q 恢复为第 1 轮的分区及面压，保留第 3 轮的设备恒载\tRestore the turn-1 Q zones and pressures, retaining the equipment dead load added in turn 3
按本轮 D 和规定比例的 Q 重新计算 X 向参与质量及其分布\tRecalculate the X participating mass and its distribution from this turn's D and the specified fraction of Q
'''


def compile_template(template):
    parts=re.split(r'(\{\d+\})',template);seen=set();pattern=''
    for part in parts:
        if re.fullmatch(r'\{\d+\}',part):
            key=part[1:-1];pattern+=('(?P=v'+key+')') if key in seen else '(?P<v'+key+'>'+('[0-9、]+' if template=='{0} 层为 {1} kN/m²' else '\\d+' if parts[parts.index(part)+1].startswith((' 层','号',' 号')) else '(?:梁|柱|桁架杆|斜撑)' if template=='{0} 层全部{1}' and key=='1' else '.+?')+')';seen.add(key)
        else:pattern+=re.escape(part)
    return re.compile(pattern,re.S)

@lru_cache(None)
def rules():
    return [(compile_template(zh),en,zh) for zh,en in sorted((line.split('\t') for line in PAIRS.strip().splitlines() if line),key=lambda pair:-len(re.sub(r'\{\d+\}','',pair[0])))]

class Phrase:
    def __init__(self,zh,en,children=()):self.zh,self.en,self.children=zh,en,children
    def render(self,language,leaves=None):
        text=self._render(language,leaves)
        return polish(text) if language=='en' else text
    def _render(self,language,leaves=None):
        if not self.children:
            if leaves is not None and not HAN.search(self.zh) and self.zh:
                key=leaves.setdefault(self.zh,'v'+str(len(leaves)));return '⟪'+key+'⟫'
            return self.en if language=='en' else self.zh
        template=self.en if language=='en' else self.zh
        return re.sub(r'\{(\d+)\}',lambda m:self.children[int(m[1])]._render(language,leaves),template)
    def recover(self,text):
        leaves={};pattern=self.render('en',leaves);zh=self.render('zh',leaves)
        seen=set()
        def capture(match):
            key=match[1]
            if key in seen:return '(?P='+key+')'
            seen.add(key);return '(?P<'+key+r'>[\s\S]*?)'
        parts=re.split(r'(⟪v\d+⟫)',pattern)
        pattern=''.join(capture(re.fullmatch(r'⟪(v\d+)⟫',part)) if part.startswith('⟪') else re.escape(part) for part in parts)
        match=re.fullmatch(pattern,text)
        if match is None:raise ValueError('English text does not match its engineering template')
        originals={v:k for k,v in leaves.items()}
        return re.sub(r'⟪v(\d+)⟫',lambda m:match['v'+m[1]].replace('–','~') if '~' in originals['v'+m[1]] else match['v'+m[1]],zh)


def split_list(text,separator):
    if separator!='、':return text.split(separator)
    n=r'[+\-0-9.e]+'
    points=[m.span() for m in re.finditer(r'X = '+n+r' m、Y = '+n+r' m、标高 '+n+r' m 处|标高 '+n+r' m、X = '+n+r' m 处',text)]
    cuts=[i for i,c in enumerate(text) if c==separator and not any(a<=i<b for a,b in points)]
    return [text[a:b] for a,b in zip([0,*[i+1 for i in cuts]],[*cuts,len(text)])]


@lru_cache(32768)
def derive(text):
    if '\n' in text:
        parts=text.split('\n');return Phrase('\n'.join('{'+str(i)+'}' for i in range(len(parts))),'\n'.join('{'+str(i)+'}' for i in range(len(parts))),[derive(p) for p in parts])
    if '。' in text:
        parts=text.split('。');closed=parts[-1]==''
        if closed:parts.pop()
        return Phrase('。'.join('{'+str(i)+'}' for i in range(len(parts)))+('。' if closed else ''),'. '.join('{'+str(i)+'}' for i in range(len(parts)))+('.' if closed else ''),[derive(p) for p in parts])
    stripped=text.strip()
    if stripped!=text:
        child=derive(stripped);return Phrase(text[:len(text)-len(text.lstrip())]+'{0}'+text[len(text.rstrip()):],'{0}',[child])
    if not HAN.search(text):
        for a,b in [('；','; '),('，',', '),('、',', ')]:
            if a in text:
                parts=text.split(a);return Phrase(a.join('{'+str(i)+'}' for i in range(len(parts))),b.join('{'+str(i)+'}' for i in range(len(parts))),[derive(p) for p in parts])
        return Phrase(text,text)
    if text.startswith(('`','{','"')):
        literal=text
        for a,b in [('完整模型','complete model'),('本轮分析参数','current analysis parameters'),('数值','value'),('指标','metric'),('或',' or ')]:literal=literal.replace(a,b)
        if not HAN.search(literal):return Phrase(text,literal)
    if text.startswith('“') and text.endswith('”'):return Phrase('“{0}”','"{0}"',[derive(text[1:-1])])
    if text.startswith('#'):
        prefix,body=text.split(' ',1);return Phrase(prefix+' {0}',prefix+' {0}',[derive(body)])
    schedule=re.fullmatch(r'(全局|局部)坐标系下的均布线荷载：(.*)',text)
    if schedule:
        children=[derive(schedule[1])];zh=['{0}坐标系下的均布线荷载：'];en=[]
        for i,entry in enumerate(schedule[2].split('；')):
            target,values=entry.split('：',1)
            children += [derive(target),derive(values)]
            zh.append(('{'+str(2*i+1)+'}：{'+str(2*i+2)+'}'))
            en.append('Apply a uniform line load {'+str(2*i+2)+'} in {0} coordinates to {'+str(2*i+1)+'}')
        return Phrase(zh[0]+'；'.join(zh[1:]),'. '.join(en),children)
    for pattern,result,template in rules():
        match=pattern.fullmatch(text)
        if not match:continue
        values=list(match.groupdict().values())
        if template in ['标高 {0} m、X = {1} m 处','X = {0} m、Y = {1} m、标高 {2} m 处'] and not all(re.fullmatch(r'[+\-0-9.e]+',v) for v in values):continue
        if template=='{0} 范围内的{1}' and (not re.fullmatch(r'[XYZ] = [+\-0-9.e]+(?:~[+\-0-9.e]+)? m(?:、[XYZ] = [+\-0-9.e]+(?:~[+\-0-9.e]+)? m)*',values[0]) or values[1] not in ['梁','柱','桁架杆','斜撑','角柱','边柱（不含角柱）','中柱']):continue
        if template=='{0}另约束 {1}' and '；' in values[0]:continue
        if template=='第 {0} 跨跨中' and '、' in values[0]:result='midspans of spans {0}'
        if template=='第 {0} 层第 {1} 跨{2}方向的{3}' and (not all(v.isdigit() for v in values[:2]) or values[2] not in ['右上','左上'] or values[3] not in ['梁','柱','桁架杆','斜撑']):continue
        if template=='{0} 跨，每跨 {1} m' and not all(re.fullmatch(r'[+\-0-9.e]+',v) for v in values):continue
        kind_index={'{0} 层全部{1}':1,'{0} 层 {1} 向{2}':2,'{0} 向{1}':1,'上端 Z = {0} m 的全部{1}':1}.get(template)
        if kind_index is not None and values[kind_index] not in ['梁','柱','桁架杆','斜撑']:continue
        if template=='从左起第 {0} 个支座':
            if not values[0].isdigit():continue
            ordinal=int(values[0])
            return Phrase(text,result.replace('{0}',{1:'first',2:'second',3:'third',4:'fourth',5:'fifth',6:'sixth'}.get(ordinal,str(ordinal)+'th')))
        if template.startswith('沿 1 轴布置单柱') and values[3]=='1':result=result.replace('{3} segments of heights {4} m, respectively','{3} segment of height {4} m')
        if template=='{0} 层 {1} 轴柱' and '/' not in values[1]:result=result.replace('gridlines','gridline')
        if template=='{0} 层为 {1} kN/m²':result=result.replace('Level(s)','Levels' if '、' in values[0] else 'Level')
        if template in ['节点 {0}','构件 {0}'] and '、' in values[0]:result=result.replace('node ','nodes ').replace('member ','members ')
        if template in ['除{0}以外的{1}','除{0}外的{1}'] and any(s in values[0] for s in ['、','及']):result=result.replace('except {0}','except ({0})').replace('excluding {0}','excluding ({0})')
        if template in ['监测节点为 {0}','监测构件为 {0}','监测支座节点为 {0}'] and '、' not in values[0]:result=result.replace('nodes ','node ').replace('members ','member ')
        if any(word in v for v in values for word in ['采用材料','记为']):continue
        try:
            children=[derive(match['v'+str(i)]) for i in range(len(values))]
            if template in ['第 {0} 跨跨中','{0} 层为 {1} kN/m²','构件 {0}'] and '、' in values[0]:
                items=values[0].split('、');slots=['{'+str(i)+'}' for i in range(len(items))]
                children[0]=Phrase('、'.join(slots),', '.join(slots[:-1])+(' and ' if len(slots)==2 else ', and ')+slots[-1],[derive(v) for v in items])
            if template.startswith('{0} 工况楼面面荷载：') and '，' in values[1]:
                items=values[1].split('，');slots=['{'+str(i)+'}' for i in range(len(items))]
                children[1]=Phrase('，'.join(slots),', '.join(slots[:-1])+(' and ' if len(slots)==2 else ', and ')+slots[-1],[derive(v) for v in items])
            if children:return Phrase(template,result,children)
            # Fixed bilingual productions are semantic terminals, not numeric leaves.
            return Phrase(text,result)
        except ValueError:continue
    for a,b in [('；','; '),('，','; ' if '记为' in text else ', '),('、',', '),('及',' and ')]:
        if a in text:
            parts=split_list(text,a)
            if len(parts)<2:continue
            children=[derive(p) for p in parts]
            if a in ['、','及'] and any(',' in child._render('en') for child in children):b='; '
            slots=['{'+str(i)+'}' for i in range(len(parts))]
            en=b.join(slots)
            if a=='、' and b==', ':en=', '.join(slots[:-1])+(' and ' if len(slots)==2 else ', and ')+slots[-1]
            return Phrase(a.join(slots),en,children)
    raise ValueError('Missing English template: '+repr(text))


@lru_cache(32768)
def english(text):return derive(text).render('en')

PAIRS+='''
各{0} i 端在{1}\tThe i-end of each {0} is at {1}
左端\tthe left end
下端\tthe lower end
X 较小端，X 相同时取 Y 较小端\tthe end with smaller X (smaller Y when X is equal)
X 较小端\tthe end with smaller X
其中水平杆取 {0}\tfor horizontal members use {0}
图中仅在例外杆件上画出由 i 端指向 j 端的箭头\tOnly exceptional members have an i-to-j direction arrow in the drawings
以下构件的 i 端与默认方向相反：{0}\tReverse the default i-end direction for these members: {0}
节点位置和支座见 nodes.csv，构件连接及 i、j 端见 members.csv\tNode positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv
两表的“所属”区分各子结构\tThe Substructure column in both schedules distinguishes the substructures
楼层 {0} 的起始标高为 {1} m，层高为 {2} m\tStory {0} starts at elevation {1} m and has height {2} m
{0}节点记为 {1}\tThe node at {0} is {1}
{0}记为 {1}\t{0} is {1}
节点 {0}\tnode {0}
构件 {0}\tmember {0}
柱底 {0} 轴交点\tthe base intersection of gridlines {0}
{0} 层 {1} 轴交点\tthe intersection of gridlines {1} at Level {0}
{0} 层 {1} 轴柱\tthe Level {0} column at gridlines {1}
{0} 层 {1} 轴 {2} 跨梁\tthe Level {0} beam on gridline {1}, between gridlines {2}
{0} 层 {1} 跨梁\tthe Level {0} beam between gridlines {1}
左端支座\tthe left support
右端支座\tthe right support
中间支座\tthe intermediate support
从左起第 {0} 个支座\tthe {0} support from the left
右端悬挑端\tthe right cantilever tip
左端悬挑端\tthe left cantilever tip
跨中\tmidspan
左跨跨中\tmidspan of the left span
右跨跨中\tmidspan of the right span
第 {0} 跨跨中\tmidspan of span {0}
第 {0} 跨距左支座 {1} m 处\tthe point {1} m from the left support of span {0}
距左端 {0} m 的梁上分点\tthe beam node {0} m from the left end
标高 {0} m、X = {1} m 处\tthe point at elevation {0} m, X = {1} m
X = {0} m、Y = {1} m、标高 {2} m 处\tthe point at X = {0} m, Y = {1} m, elevation {2} m
整根梁\tthe entire beam
左跨梁\tthe left-span beam
右跨梁\tthe right-span beam
左半段梁\tthe left half of the beam
右半段梁\tthe right half of the beam
{0}至{1}之间的梁段\tthe beam segment between {0} and {1}
{0}与{1}之间的{2}\tthe {2} between {0} and {1}
从{0}到{1}的{2}\tthe {2} from {0} to {1}
{0} 层全部{1}\tall {1}s at Level {0}
{0} 层 {1} 向{2}\tthe Level {0} {1}-direction {2}s
全部{0}\tall {0}s
除{0}以外的{1}\t{1} except {0}
除{0}外的{1}\t{1} excluding {0}
{0} 范围内的{1}\t{1}s within {0}
{0}向梁\t{0}-direction beams
{0} 向{1}\t{0}-direction {1}s
边柱（不含角柱）\tedge columns excluding corner columns
外侧{0} 向梁\touter {0}-direction beams
内侧{0} 向梁\tinner {0}-direction beams
竖直杆件\tvertical members
非竖直杆件\tnonvertical members
中跨梁\tthe middle-span beams
两侧跨的梁\tthe beams in the two outer spans
上端 Z = {0} m 的全部{1}\tall {1} members with upper ends at Z = {0} m
上端 Z = {0} m 的{1} 向梁\t{1}-direction beams with upper ends at Z = {0} m
沿 X 方向的连续梁，{0}；左端 X = {1} m，Y = {2} m，标高 {3} m\tA continuous beam along X, {0}; the left end is at X = {1} m, Y = {2} m, elevation {3} m
沿 X 方向、长 {0} m 的悬臂梁，全梁 {1} 等分；左端 X = {2} m，Y = {3} m，标高 {4} m\tA {0} m cantilever along X, divided into {1} equal segments; the left end is at X = {2} m, Y = {3} m, elevation {4} m
{0} 跨，每跨 {1} m\t{0} spans of {1} m each
跨长依次为 {0} m\tspan lengths of {0} m, in order
每跨 {0} 等分\tdivide each span into {0} equal segments
各分点保留节点，相邻节点之间为一段梁\tRetain a node at every division point, with one beam segment between adjacent nodes
相邻节点之间为一段梁\tProvide one beam segment between adjacent nodes
{0} 层平面框架，{1}\tThe structure is a {0}-story plane frame {1}
{0} 层空间框架，{1}\tThe structure is a {0}-story space frame {1}
层高均为 {0} m\twith uniform story height {0} m
层高为 {0} m\twith story height {0} m
层高自下而上为 {0} m\twith story heights {0} m from bottom to top
层高依次为 {0} m\twith story heights {0} m in order
X 向{0}，轴号从左至右为 {1}\tProvide {0} along X, with gridlines {1} from left to right
X 向{0}，轴号为 {1}\tProvide {0} along X, with gridlines {1}
Y 向{0}，轴号依次为 {1}\tProvide {0} along Y, with gridlines {1}
Y 向{0}，轴号为 {1}\tProvide {0} along Y, with gridlines {1}
起始轴线 X = {0} m、Y = {1} m，柱底标高 {2} m\tThe first gridlines are at X = {0} m and Y = {1} m; column bases are at elevation {2} m
每条柱线上逐层设柱，各楼层相邻轴网交点之间沿 X、Y 方向设梁，柱底不设梁\tProvide columns on every column line in each story, and beams in X and Y between adjacent grid intersections at every floor; provide no beams at the column bases
每条柱线上逐层设柱，各楼层相邻轴网交点之间沿 X 方向设梁，柱底不设梁\tProvide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases
每条保留的柱线逐层设柱，同层相邻轴网交点之间设梁，柱底不设梁\tProvide columns on each retained column line in every story, and beams between adjacent grid intersections at each level; provide no beams at the column bases
{0} 层的轴网范围为 {1} 轴；其余标高处覆盖全部轴网\tAt Level {0}, retain gridlines {1}; use the full grid at all other levels
第 {0} 层左起第 {1} 跨梁在距左柱 {2} 倍跨长处保留一个节点，梁在此连续分段\tIn span {1} from the left at Level {0}, retain a node at {2} times the span length from the left column, dividing the beam continuously at that point
屋面最右端梁向右悬挑 {0} m，悬挑端保留节点\tExtend the rightmost roof beam {0} m to the right as a cantilever, retaining a node at the tip
在{0}与{1}之间设一根{2}\tProvide one {2} between {0} and {1}
平面平行弦桁架，Y = {0} m，下弦标高 {1} m，桁高 {2} m；从 X = {3} m 起，各节间依次为 {4} m\tA plane parallel-chord truss at Y = {0} m, with lower-chord elevation {1} m and depth {2} m; starting at X = {3} m, panel lengths are {4} m in order
每个节间设上、下弦杆，各节间端部设竖杆\tProvide upper and lower chords in each panel and vertical members at the panel ends
每个节间设交叉双斜杆，交叉处不连接\tProvide two crossing diagonals in each panel, without a connection at their crossing
每个节间设一根由下弦指向{0}方的斜杆\tProvide one diagonal in each panel, rising from the lower chord toward the {0}
右上\tupper right
左上\tupper left
各节间斜杆由下弦指向上弦的方向，从左到右依次为 {0}\tFrom left to right, the panel diagonal directions from lower to upper chord are {0}
各层斜杆位置（楼层、从左起跨号、由下端指向上端的方向）依次为：{0}\tThe diagonal positions (level, span counted from the left, and direction from lower to upper end) are: {0}
第 {0} 层第 {1} 跨{2}方向的{3}\tLevel {0}, span {1}, {3} rising toward the {2}
节点先按标高自下而上，同标高按 X、Y 从小到大，依次编号为 {0} 起，数字逐次加 1，前缀和位数不变\tNumber nodes by increasing elevation, then increasing X and Y at each elevation, starting at {0}; increment the number by 1, retaining its prefix and digit count
节点先按 X 从小到大，同 X 按标高自下而上、再按 Y 从小到大，依次编号为 {0} 起，数字逐次加 1，前缀和位数不变\tNumber nodes by increasing X, then elevation, then Y, starting at {0}; increment the number by 1, retaining its prefix and digit count
节点先按 X、Y、Z 从小到大，依次编号为 {0} 起，数字逐次加 1，前缀和位数不变\tNumber nodes by increasing X, then Y, then Z, starting at {0}; increment the number by 1, retaining its prefix and digit count
先对轴力杆端节点按 X、标高、Y 从小到大编号，再对其余节点按相同顺序编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber axial-member end nodes by increasing X, elevation and Y, then number the remaining nodes in the same order; start at {0}, increment by 1 and retain the prefix and digit count
先对柱线上的节点按标高、X、Y 从小到大编号，再对其余梁内分点及悬挑端点按标高、X、Y 从小到大编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber column-line nodes by increasing elevation, X and Y, then number the remaining beam division points and cantilever tips in the same order; start at {0}, increment by 1 and retain the prefix and digit count
先将柱线节点按标高自下而上、同标高按 X、Y 从小到大编号；再将各跨屋脊节点从左到右编号，最后将其余梁上分点从左到右编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber column-line nodes by increasing elevation, then X and Y; next number the ridge nodes from left to right, then the remaining beam division points from left to right; start at {0}, increment by 1 and retain the prefix and digit count
{0}，依次编号为 {1} 起，数字逐次加 1，前缀和位数不变\t{0}; start at {1}, increment by 1 and retain the prefix and digit count
构件先柱、再梁{0}；各类按楼层自下而上，同层按起端 X、Y 及终端 X、Y 从小到大（起端取标高、X、Y 较小端）\tNumber columns first, then beams{0}; within each type, order by story from bottom to top, then by starting-end X and Y and finishing-end X and Y (take the end with smaller elevation, X and Y as the starting end)
、再桁架杆及斜撑\t, then truss members and braces
、再桁架杆\t, then truss members
构件先柱、再梁；各类按楼层自下而上，同层按起端 X、Y 及终端 X、Y 从小到大（起端取标高、X、Y 较小端）\tNumber columns first, then beams; within each type, order by story from bottom to top, then by starting-end X and Y and finishing-end X and Y (take the end with smaller elevation, X and Y as the starting end)
先编轴力杆：竖杆从左到右，其余按节间从左到右，每节间先下弦、再上弦、再斜杆；再按原轴力杆节间从左到右编梁，每节间先下弦、再上弦，各弦梁段从左到右；最后柱从左到右\tNumber axial members first: verticals from left to right, then the other members panel by panel from left to right, with lower chord, upper chord and diagonals in that order; next number beams by the original axial-member panels from left to right, lower chord before upper chord and each chord's beam segments from left to right; finally number columns from left to right
构件逐层自下而上编号；每层先将柱从左到右编号，再按跨从左到右，每跨先将梁段从左到右编号{0}\tNumber members story by story from bottom to top; in each story number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right{0}
构件逐层自下而上编号；每层先将柱从左到右编号，再按跨从左到右，每跨先将梁段从左到右编号\tNumber members story by story from bottom to top; in each story number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right
，再将斜杆按下端 X 从小到大编号\t, then diagonals by increasing X of their lower ends
构件按所在楼层自下而上；每层先柱、再梁{0}，同类按低端 X、Y 及高端 X、Y 从小到大（同高时以 X、Y 较小端为排序起端）\tNumber members by story from bottom to top; within each story number columns, then beams{0}, and within each type by lower-end X and Y, then upper-end X and Y (for equal elevations, use the end with smaller X and Y as the starting end)
构件按所在楼层自下而上；每层按 X、Y 从小到大遍历轴网交点，在每处依次编入下方柱、通向 X 正向的梁、通向 Y 正向的梁\tNumber members by story from bottom to top; within each story visit grid intersections in increasing X and Y, numbering the column below, the beam toward positive X and the beam toward positive Y at each intersection
先按 X 从小到大编入所有竖杆，再按节间从左到右，每节间依次编入下弦、上弦{0}\tNumber all verticals by increasing X, then proceed panel by panel from left to right, numbering the lower chord, upper chord{0} in each panel
和斜杆（斜杆按下端 X 从小到大）\t and diagonals (by increasing X of their lower ends)
构件按较低端的 {0} 从小到大，同端时按另一端的 {1} 从小到大（同高时以 X、Y 较小端作为排序起端）\tNumber members by increasing {0} of the lower end, then {1} of the other end (for equal elevations, start at the end with smaller X and Y)
四个跨端节点从左到右记为 S0、S1、S2、S3；跨号从 0 起，各跨的三个四等分点从左到右记为 U跨号-1、U跨号-2、U跨号-3\tLabel the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right
每跨的四段梁从左到右记为 U跨号-0 至 U跨号-3\tLabel the four beam segments in each span U{span}-0 through U{span}-3 from left to right
平面三个角点按左下、右下、上方依次称 A、B、C；节点按标高自下而上，每层按 A、B、C 顺序，从 {0} 起连续编号，数字位数不变\tCall the lower-left, lower-right and upper plan corners A, B and C; number nodes by elevation from bottom to top and in A, B, C order at each level, consecutively from {0}, retaining the digit count
构件逐层自下而上编号；每层按 A~B、B~C、C~A 侧面顺序，各面依次编入上边水平杆、前一角点竖杆、由前一角点下端至后一角点上端的斜杆{0}；从 {1} 起连续编号，数字位数不变\tNumber members by story from bottom to top, visiting sides A~B, B~C and C~A in each story; on each side number the top horizontal member, the vertical at the first corner, and the diagonal from the first corner's lower end to the second corner's upper end{0}; start at {1} and retain the digit count
、另一根交叉斜杆\t, then the other crossing diagonal
节点编号为 n{X轴序}-{Y轴序}-{层号}；X、Y 轴序均从 0 起，层号在柱底为 0，向上逐层加 1\tUse node IDs n{Xindex}-{Yindex}-{level}; X and Y indices start at 0, and levels start at 0 at the column bases and increase by 1 upward
构件编号中，c、x、y 分别表示柱、X 向梁、Y 向梁，后接较小轴序端的 X轴序-Y轴序-层号；柱取上端层号，轴序与节点编号相同\tUse member ID prefixes c, x and y for columns, X-direction beams and Y-direction beams, followed by Xindex-Yindex-level of the end with smaller grid indices; use the upper-end level for columns and the same grid indices as the node IDs
{0}~{1} 层共用平面图，图中标注第 {2} 层编号；每升一层，节点编号增加 {3}，构件编号增加 {4}，编号前缀和位数不变\tLevels {0}~{1} share a plan labeled with Level {2} IDs; for each level upward, add {3} to node numbers and {4} to member numbers, retaining prefixes and digit counts
各层标高见立面图\tLevel elevations are shown in the elevations
第 {0} 层的 {1} 工况楼面面压为 {2} kN/m²，沿全局 -Z 作用，只分配给 X 向梁；受荷宽度为相邻保留 Y 向跨宽的一半之和\tAt Level {0}, the floor pressure in case {1} is {2} kN/m² in global -Z, distributed only to X-direction beams; the tributary width is the sum of half the adjacent retained Y-span widths
换算后的线荷载已列入上述工况，不重复施加\tThe converted line loads are already included in the cases above; do not apply them again
上部两侧跨截面“边跨”为 G0 组，中跨截面“中跨”为 G1 组，主体全部截面为 G2 组\tDesign group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections
各组从 design-options.csv 的 A、B、C 中独立选择\tIndependently select A, B or C from design-options.csv for each group
将名义宽、高分别乘相应系数，以 m 计四舍五入至小数点后 6 位，再换算截面尺寸并按矩形公式重算 A、Iy、Iz、J；材料和坐标不变\tMultiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates
上部支点与主体节点一一对应：{0}\tThe upper supports correspond to primary nodes as follows: {0}
{0} 对应 {1}\t{0} corresponds to {1}
计算给定的三个荷载组合，检查全部分析节点及主体梁柱的所有杆端截面，报告控制位置\tCalculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations
主体杆件比较 N；水平位移指标取 √(ux²+uy²)\tCompare N for primary members; use √(ux²+uy²) as the lateral displacement metric
主体梁柱杆端比较 M2、M3；水平位移指标取 √(ux²+uy²)\tCompare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric
设计须满足全部约束，在可行设计中选择总体积最小者\tSatisfy all constraints and choose the feasible design with the smallest total volume
若没有可行设计，选择最大约束利用率最小的方案\tIf no design is feasible, choose the design with the smallest maximum constraint utilization
同样最优的方案均可接受\tAny equally optimal design is acceptable
只需提交最终方案和相应求解记录，无需提交所有试算方案的完整模型\tSubmit only the final design and its solver records; complete models for every trial design are not required
连接方式为单向荷载传递\tUse one-way load transfer
先按本题支座条件单独计算上部的 D、Q、W 基本工况，再将四个支座的全局 Fx、Fz 反力分别取负，施加到以下对应的主体节点\tSolve the upper structure separately for D, Q and W using the specified supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below
各工况分别传递，并保留主体自身荷载；主体变形不反馈给上部\tTransfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure
上部的组合响应可由基本工况线性叠加，主体须计算全部组合\tUpper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure
不要将上部支座反力原值作为主体节点力，也不要对传递后的荷载再次换算面荷载\tDo not apply upper support reactions without negating them, or convert the transferred loads from area pressures again
transfers 填写上部支座反力\tReport the upper support reactions in transfers
四个接口采用刚接，位移和转角相容\tUse rigid connections at all four interfaces, with compatible displacements and rotations
将上部与主体合为一个模型，以下对应的每对节点合并，其余节点保持独立\tCombine the upper and primary structures in one model, merging each node pair listed below while retaining all other nodes independently
上部放在四个主体接口共同的 Y 平面内，X、Z 位置按上部轴网确定\tPlace the upper structure in the common Y plane of the four primary interfaces, using the upper grid for X and Z positions
平面上部接入空间主体时，其内部节点的六个自由度全部开放\tWhen the plane upper structure joins a space primary structure, leave all six degrees of freedom free at its internal nodes
上部接口不作为对地支座，对地支座只取主体原有支座\tThe upper interfaces are not ground supports; retain only the primary structure's original ground supports
二维主体的纯轴力节点若原为消除无刚度自由度而固定 ry，则在连接上部梁的接口处开放 ry，其余主体约束保持不变\tFor a two-dimensional primary structure, release ry at interfaces joining upper beams if it was restrained at axial-only nodes to eliminate zero-stiffness degrees of freedom; retain all other primary restraints
可用 P-、U- 前缀区分主体和上部节点，合并接口保留 P- 名称\tUse P- and U- prefixes to distinguish primary and upper nodes if needed; retain the P- name at merged interfaces
合并后自重只计入 D 一次，全部面荷载直接施加到上部，不再通过单独支座反力加载\tInclude self-weight once in D after merging; apply all area loads directly to the upper structure, without reapplying separate support reactions
计算三个组合，transfers 填写四个共同接口的 ux、uz\tSolve all three combinations and report ux and uz at the four shared interfaces in transfers
梁布置图\tBeam layout
桁架立面图\tTruss elevation
框架立面图\tFrame elevation
{0}~{1} 侧面立面图\tSide {0}~{1} elevation
{0} 轴立面图（各轴相同）\tGridlines {0} elevation (identical)
{0} 轴立面图\tGridline {0} elevation
{0}~{1} 层平面图\tLevels {0}~{1} plan
{0} 层平面图\tLevel {0} plan
屋面平面图\tRoof plan
空间杆件正立面图\tSpatial members: front elevation
空间杆件侧立面图\tSpatial members: side elevation
标高 {0}\tElev. {0}
'''
PAIRS+='''
{0}采用材料 {1}、截面{2}\tAssign material {1} and section {2} to {0}
全部杆件\tall members
跨中节点\tthe midspan node
右端支座节点\tthe right support node
左端支座节点\tthe left support node
X 向，轴号从左至右为 {0}\tIn X, use gridlines {0} from left to right
X = {0} m 处\tthe point at X = {0} m
{0}节点\tthe node at {0}
沿 X 方向的连续梁\tA continuous beam along X
左端 X = {0} m\tleft end at X = {0} m
标高 {0} m\televation {0} m
'''
PAIRS=PAIRS.replace('U跨号','U 跨号').replace('X轴序','X 轴序').replace('Y轴序','Y 轴序')
# The optional second diagonal is absent in single-diagonal towers.
PAIRS+='\n'+next(line for line in PAIRS.splitlines() if line.startswith('构件逐层自下而上编号；每层按 A~B')).replace('斜杆{0}；从 {1}','斜杆；从 {0}').replace('end{0}; start at {1}','end; start at {0}')+'\n'


def assign_languages(cases):
    """Fix half per family/level, then minimize squared marginal imbalances.

    Hash-ordered starts and best-improving within-stratum swaps avoid RNG/library
    solver dependence. Ties are broken by IDs; all five marginal facets count.
    """
    from collections import Counter,defaultdict
    from hashlib import sha256
    facets=['engine','analysis','origin','split','inputMode'];strata=defaultdict(list)
    for c in cases:strata[c['family'],c['level']].append(c)
    groups={c['id']:[(scope,facet,c.get(facet,'')) for scope in ['all',c['family'],c['family']+'/'+c['level']] for facet in facets] for c in cases}
    best=None
    for start in range(16):
        signs={}
        for key,rows in sorted(strata.items()):
            ordered=sorted(rows,key=lambda c:(sha256(f'{start}/{c["id"]}'.encode()).hexdigest(),c['id']))
            for i,c in enumerate(ordered):signs[c['id']]=1 if i<len(rows)//2 else -1
        counts=Counter()
        for ident,keys in groups.items():
            for key in keys:counts[key]+=signs[ident]
        score=sum(v*v for v in counts.values())
        while True:
            choice=None
            for _,rows in sorted(strata.items()):
                for a in sorted(c['id'] for c in rows if signs[c['id']]==1):
                    for b in sorted(c['id'] for c in rows if signs[c['id']]==-1):
                        delta=Counter({k:-2 for k in groups[a]});delta.update({k:2 for k in groups[b]})
                        change=sum(2*counts[k]*v+v*v for k,v in delta.items())
                        candidate=(change,a,b)
                        if change<0 and (choice is None or candidate<choice):choice=candidate
            if choice is None:break
            change,a,b=choice;signs[a],signs[b]=-1,1;score+=change
            for k in groups[a]:counts[k]-=2
            for k in groups[b]:counts[k]+=2
        candidate=(score,tuple(sorted(k for k,v in signs.items() if v==1)))
        if best is None or candidate<best:best=candidate
    zh=set(best[1]);return {c['id']:'zh' if c['id'] in zh else 'en' for c in cases}
PAIRS+='''
公开求解工具与交付约定\tPublic solver protocol and delivery requirements
工具目录提供 StructureModelV2 JSON schema、模型示例、原生结果说明和 analyze.py\tThe tools directory supplies the StructureModelV2 JSON schema, model examples, native result documentation and analyze.py
Python 客户端接收请求 JSON 文件：\tThe Python client accepts a request JSON file:
根据 engineering-brief.md 的中文说明建立初始模型；不规则结构的节点、构件明细见所附 CSV 表，看图题的几何、连接和标准支座以结构图为准\tBuild the initial model from engineering-brief.md; use the attached CSV node and member schedules for irregular structures, and the structural drawings for drawing-task geometry, connectivity and standard supports
材料、截面、荷载、组合及分析要求均在中文说明或所附明细表中给出，后续轮次按 engineering-revision.md 和 task.json 的修改说明更新\tMaterials, sections, loads, combinations and analysis requirements are given in the brief or attached schedules; apply later changes from engineering-revision.md and task.json
没有标注节点的交叉处不连接\tUnmarked crossings are not connected
局部轴采用右手系，杆轴从 i 端指向 j 端\tUse right-handed local axes, with the member axis from i to j
二维结构的局部 2 轴沿全局 Y 正向；三维结构默认竖直杆件以全局 X 为参考方向，其余杆件以全局 Z 为参考方向，局部 2 轴按参考方向与杆轴的右手叉积确定，局部 3 轴由杆轴与局部 2 轴的右手叉积确定\tIn two dimensions, local axis 2 is global positive Y; in three dimensions the default reference is global X for vertical members and global Z for others, local axis 2 is the reference crossed with the member axis, and local axis 3 is the member axis crossed with local axis 2
杆轴竖向方向余弦的绝对值大于 0.9 时按竖直杆件处理\tTreat a member as vertical when the absolute vertical direction cosine exceeds 0.9
截面宽、高分别沿局部 2、3 轴；题面另有截面转动说明时按该说明处理\tSection width and depth lie along local axes 2 and 3; apply any section rotation specified in the task
静力请求为 {0}；基本工况用 kind=case\tA static request is {0}; use kind=case for a basic load case
动力请求为 {0}；时程的 parameters.analysisType 为 time_history\tA dynamic request is {0}; for time history, parameters.analysisType is time_history
完整模型\tcomplete model
本轮分析参数\tcurrent analysis parameters
数值\tvalue
指标\tmetric
{0}或{1}\t{0} or {1}
时程 groundMotionFile 须先读取为 groundMotion 数组，groundMotionUnit 保持 g\tFor time history, first read groundMotionFile into the groundMotion array and retain g as groundMotionUnit
返回真实 jobId 和原生 state/analysisResult\tThe reply contains the actual jobId and native state/analysisResult
每次请求只能读取自己提交模型的结果，客户端不提供题目答案、转换后荷载、控制位置或最优方案\tEach request can read only results for its submitted model; the client supplies no task answers, converted loads, governing locations or optimal designs
交付 `answer.json`\tSubmit `answer.json`
所有数值都必须来自实际作业；作业 ID 不可编造\tAll values must come from actual jobs; do not fabricate job IDs
可自行编程整理施工资料、计算荷载、搜索设计和读取原生结果\tYou may write programs to organize the data, calculate loads, search designs and read native results
面荷载与重力转换规则是题设的分析模型\tThe area-load and gravity conversion rules define the task's analysis model
相同物理输入允许改变内部 ID，评测将建立几何及输入对应关系；报告中的节点/构件采用图纸标注\tInternal IDs may differ for physically identical inputs; evaluation establishes geometry and input correspondences, while reported node and member IDs follow the drawings
允许正确换算单位，但不能只比较绝对值后丢掉符号\tCorrect unit conversions are allowed; retain signs rather than reporting only absolute values
L1/L2 的 quantities、derived 等格式见 task.json 的逐项要求及工具目录旧版数量交付约定\tFor L1/L2 quantities and derived formats, follow the individual requirements in task.json and the tools directory's quantity delivery contract
动力题沿用 quantities/modeShapes/jobIds 格式，并额外报告 {0}，表示显式参与 X 向惯性质量之和\tDynamic tasks retain the quantities/modeShapes/jobIds format and additionally require {0}, the sum of explicit mass participating in X
L3 静力交付格式：\tL3 static delivery format:
仅有 current 场景时只交 current，无需相对变化\tIf only current is present, report current only, without relative changes
两个场景时相对变化定义为 `(abs(relocated)-abs(baseline))/abs(baseline)`，无量纲\tFor two scenarios, relative change is `(abs(relocated)-abs(baseline))/abs(baseline)`, dimensionless
每场景必须覆盖三个组合\tEach scenario must cover all three combinations
uz 是全部分析节点有符号最大绝对竖向位移；lateral 是全部节点最大 sqrt(ux²+uy²)，非负；force 为全部梁柱两个端部 M2/M3 有符号最大绝对值（二维只 M2），纯轴力模型用 N，单位不得混用\t`uz` is the signed greatest absolute vertical displacement over all analysis nodes; lateral is the maximum sqrt(ux²+uy²) over all nodes, nonnegative; force is the signed greatest absolute M2/M3 at both ends of every beam and column (M2 only in two dimensions), or N for axial-only models; do not mix units
指标结构：{0}；构件指标改为 {1}（N/M2/M3）\tMetric structure: {0}; for member metrics use {1} (N/M2/M3)
端截面位置为沿签发构件 i→j 的距离，i 端 side=right，j 端 side=left\tEnd-section position is distance along the given member from i to j; use side=right at i and side=left at j
并列控制允许其中任一实际位置\tAny actual co-governing location is acceptable
L4 交付格式：\tL4 delivery format:
单向传递要求上部 D/Q/W 三个基本工况和主体三个组合的真实证据\tOne-way transfer requires actual solver evidence for upper D/Q/W basic cases and all three primary combinations
transfers 含三个基本工况×四个接口，上部全局支座反力单位 kN\tThe transfers array covers three basic cases times four interfaces, with upper global support reactions in kN
刚接组合题 jobIdsByModel 仅用 `combined`，覆盖三个组合；transfers 含三个组合×四个接口，报告 `ux`/`uz`（m）\tFor rigid integration, jobIdsByModel uses only `combined` for all three combinations; transfers covers three combinations times four interfaces and reports `ux`/`uz` in m
选择本身、全部约束、体积、控制值及身份、接口传递/相容值和实际输入均独立核验\tThe choice, all constraints, volume, governing values and identities, interface transfer or compatibility values and actual inputs are checked independently
仅给正确设计标签或恰好相同数值不能替代真实建模证据\tA correct design label or coincidentally matching values cannot replace actual modeling evidence
后续轮次只签发变更\tLater turns provide changes only
保留此前未撤销的输入；“只恢复初始 Q”不表示恢复 D 或撤销新增设备\tRetain all inputs not revoked; restoring only the initial Q does not restore D or remove added equipment
不得查看其他题、未签发轮次或私有参考资料\tDo not inspect other tasks, unreleased turns or private references
评测不向候选返回分数或修改建议\tEvaluation returns no scores or correction advice to the candidate
'''
PAIRS+='''
连续与支承梁系：构造{0}\tContinuous and supported beams: configuration {0}
多跨框架：构造{0}\tMultispan frame: configuration {0}
空间框架：构造{0}\tSpace frame: configuration {0}
平面轴力桁架：构造{0}\tPlane axial-force truss: configuration {0}
空间轴力杆系：构造{0}\tSpace axial-member system: configuration {0}
梁柱与双向轴力杆混合体系：构造{0}\tMixed beams, columns and tension/compression members: configuration {0}
{0}：显式节点质量模态\t{0}: modal analysis with explicit nodal masses
{0}：显式节点质量线弹性时程\t{0}: linear elastic time history with explicit nodal masses
{0}：模型审查与重算\t{0}: model review and recalculation
{0}商业原生模型重组\t{0} commercial native-model reconstruction
指定工况自动自重与荷载保持\tAutomatic self-weight in a specified case and load retention
端部弯曲释放与连续观测节点\tEnd flexural releases and continuous observation nodes
连续梁已知支座变位\tContinuous beam with prescribed support displacements
{0}：{1}号分析子结构\t{0}: analysis substructure {1}
PKPM 结构 V{0} 全新三维门刚项目实测：江苏某工业厂房设计\tPKPM Structures V{0} three-dimensional portal-frame project study: an industrial building in Jiangsu
PKPM结构V{0}全新三维门刚项目实测：江苏某工业厂房设计\tPKPM Structures V{0} three-dimensional portal-frame project study: an industrial building in Jiangsu
不等高嵌固多层框架结构抗震性能变化规律的探讨\tStudy of seismic performance variation in multistory frames with unequal restraint elevations
低烈度区典型房屋建筑和桥梁抗震加固案例：单层混凝土工业厂房\tSeismic retrofit cases for buildings and bridges in low-intensity regions: single-story concrete industrial building
低烈度区典型房屋建筑和桥梁抗震加固案例：单层钢结构工业厂房\tSeismic retrofit cases for buildings and bridges in low-intensity regions: single-story steel industrial building
低烈度区典型房屋建筑和桥梁抗震加固案例：钢筋混凝土框架结构房屋·校舍{0}\tSeismic retrofit cases for buildings and bridges in low-intensity regions: reinforced concrete frame school building {0}
某体育综合训练馆大跨钢结构楼盖振动舒适度分析\tVibration serviceability analysis of a long-span steel floor in a sports training hall
某单层钢结构冷库结构设计\tStructural design of a single-story steel cold-storage building
桁架跨高比对用钢量影响的研究\tStudy of the effect of truss span-to-depth ratio on steel consumption
洛阳钢构工程：洛阳卓扬春都生物科技钢结构厂房\tLuoyang steel construction: Luoyang Zhuoyang Chundu Biotechnology steel industrial building
湖南新新线缆有限公司风电线缆项目可行性研究报告\tFeasibility study of the wind-power cable project of Hunan Xinxin Cable Co., Ltd.
'''
PAIRS+='''
恢复初始值时以第1轮为准\tUse turn 1 when restoring initial values
'''


def source_note(text,language):
    """Remove obsolete carrier names in the four legacy source adaptations."""
    shared={
        '作者材料：':('作者材料为线弹性钢，参数见 engineering-brief.md。','The authored material is linear elastic steel; parameters are given in engineering-brief.md.'),
        '作者截面：':('B、C、A 均为作者设定的等效实心矩形，尺寸见 engineering-brief.md；不代表原工程型钢或实配筋。','B, C and A are authored equivalent solid rectangles, with dimensions in engineering-brief.md; they do not represent the original rolled sections or reinforcement.'),
        '自重自动生成关闭。':('自重自动生成关闭；D、Q、W 均显式给定，面荷载只按面压乘分担宽度折算一次，沿实际杆长作用。组合 SERVICE = D + Q，REVERSE = D − W。','Disable automatic self-weight. D, Q and W are explicitly specified; convert area pressure times tributary width once and apply it per actual member length. Combinations are SERVICE = D + Q and REVERSE = D − W.'),
        '观测跨中节点':('观测跨中节点与两侧梁连续连接，不新增铰、质量或约束；细分段保持原截面和荷载强度，答题卡约束位置指向实际节点。','Observation nodes at midspan connect continuously to the beams on both sides, without additional hinges, masses or restraints; subdivisions retain the original sections and load intensity, and task.json constraint locations refer to actual nodes.'),
    }
    for prefix,pair in shared.items():
        if text.startswith(prefix):return pair[language=='en']
    return english(text) if language=='en' else text.replace('recipe中','说明中')

PAIRS+='''
BC跨22m实腹屋面梁来自来源；统一柱顶33.6m是选取报告一个标高并作等高理想化，格构柱为作者等效常截面，不声称原各柱相同\tThe 22 m solid-web roof beam in bay BC is source-based; the common column-top elevation of 33.6 m idealizes one reported elevation, and the lattice columns use authored equivalent constant sections without claiming that the original columns were identical
W为最高自由节点上题给等效横力10kN；3D另加全局y向4kN，不声称原工程风压规范计算结果\tW is an authored equivalent horizontal force of 10 kN at the highest free node; in 3D add 4 kN in global Y, without claiming a wind-code calculation for the original project
仅线弹性小位移杆系；刚接梁柱、双向轴力杆及题给支座\tUse a linear elastic small-displacement member model, with rigid beam-column joints, tension/compression axial members and the specified supports
所有截面、连接简化与新增边界属于作者设定，不是原工程图纸复现或规范设计结论\tAll sections, connection idealizations and added boundary conditions are authored assumptions, not a reproduction of the original drawings or a code-design conclusion
作者两跨连续檩条子问题，柱距7.7m来自来源，连续性及1.8m受荷带宽为题设\tThis authored two-span continuous-purlin subproblem uses the source column spacing of 7.7 m; continuity and the 1.8 m tributary width are task assumptions
公开受荷：D对recipe中全部指定梁，p=0.8kN/m²；Q对列出的交替梁，p=0.5kN/m²；分担宽{0}m\tApplied loading: D acts on all specified beams at p=0.8 kN/m²; Q acts on the listed alternating beams at p=0.5 kN/m², with tributary width {0} m
未列构件不重复分配面载\tDo not redistribute area loads to unlisted members
吊车作用点7.5m、柱顶11.35m；30/12/25kN竖向等效作用及8/6kN横向作用均为作者给定，不从5t吊车吨位推算轮压\tThe crane action elevation is 7.5 m and column top 11.35 m; the vertical equivalent actions of 30/12/25 kN and horizontal actions of 8/6 kN are authored values, not wheel loads calculated from the 5 t crane rating
截面尺寸(m)：{0}\tSection dimensions (m): {0}
抗风柱高11.35m；底铰为来源事实，作者增设顶部水平约束、竖向自由，形成稳定风柱子问题；中点风力12kN为题给\tThe wind column is 11.35 m high with a source-based pinned base; an authored top horizontal restraint with vertical freedom stabilizes the subproblem, and the midpoint wind force is specified as 12 kN
来源 SRC-JIANGSU-2023；含7.5m吊车作用点的单根阶梯柱/带横梁局部构架：用题给等效节点力，检查反力及分段内力\tSource SRC-JIANGSU-2023: a stepped column or local frame with a crossbeam and crane action at 7.5 m; use the specified equivalent nodal forces to check reactions and segment forces
来源 SRC-JIANGSU-2023；抗风柱局部构件：柱脚铰支、顶部水平约束，题面补足稳定约束及风压折算宽度\tSource SRC-JIANGSU-2023: a wind-column subproblem with pinned base and horizontal restraint at the top; stabilizing restraints and wind-pressure tributary width are task assumptions
来源 SRC-LUOYANG-2022；局部屋面梁/檩条连续体系：以柱列7.7m跨距建两跨梁，明确构件性质、支座及分担宽度\tSource SRC-LUOYANG-2022: a local continuous roof-beam or purlin system, modeled as two 7.7 m spans using the column spacing, with member properties, supports and tributary width specified
来源 SRC-SH-STEEL-2020；BC跨22m实腹屋面梁及支柱的弹性局部框架：几何高程及柱等效刚度明确给出\tSource SRC-SH-STEEL-2020: an elastic local frame comprising the 22 m solid-web roof beam in bay BC and its columns, with elevations and equivalent column stiffness specified
来源事实：SRC-JIANGSU-2023-F1 江苏某五跨工业厂房；檐口11.35m、柱距8m、屋面坡度5%\tSource fact SRC-JIANGSU-2023-F1: a five-span industrial building in Jiangsu, with eaves at 11.35 m, column spacing 8 m and roof slope 5%
；SRC-JIANGSU-2023-F2 每跨两台5t吊车；吊车柱脚按刚接，抗风柱脚按铰接\tSource fact SRC-JIANGSU-2023-F2: two 5 t cranes per span; crane-column bases are fixed and wind-column bases pinned
；SRC-JIANGSU-2023-F3 吊车建模标高7.5m\tSource fact SRC-JIANGSU-2023-F3: crane modeling elevation 7.5 m
来源事实：SRC-LUOYANG-2022-F1 项目为宜阳县香鹿山镇联合生产车间，单层门式刚架并有局部夹层\tSource fact SRC-LUOYANG-2022-F1: a combined production workshop in Xianglushan, Yiyang County, with single-story portal frames and a partial mezzanine
；SRC-LUOYANG-2022-F2 三跨24.46+25+24.46m，柱距7.7m，柱顶8.5m\tSource fact SRC-LUOYANG-2022-F2: three spans of 24.46+25+24.46 m, column spacing 7.7 m and column tops at 8.5 m
；SRC-LUOYANG-2022-F3 钢柱、梁及连接板为Q355B\tSource fact SRC-LUOYANG-2022-F3: steel columns, beams and connection plates use Q355B
来源事实：SRC-SH-STEEL-2020-F1 上海1999年冶金厂房改会议中心；三跨29/22/35.4m，柱距13.5m，总轴长94.5m\tSource fact SRC-SH-STEEL-2020-F1: a Shanghai metallurgical workshop converted to a conference center in 1999, with spans 29/22/35.4 m, column spacing 13.5 m and overall grid length 94.5 m
；SRC-SH-STEEL-2020-F2 AB/CD跨为平行弦屋架，BC跨为实腹梁；纵向2–3及4–5轴有柱间支撑\tSource fact SRC-SH-STEEL-2020-F2: bays AB/CD have parallel-chord roof trusses and BC a solid-web beam; longitudinal gridlines 2–3 and 4–5 have column bracing
；SRC-SH-STEEL-2020-F3 下柱为格构柱，部分顶标高24.450/20.086m；上柱顶33.600/32.970m\tSource fact SRC-SH-STEEL-2020-F3: lower columns are lattice columns, with some tops at 24.450/20.086 m; upper-column tops are at 33.600/32.970 m
'''


def chinese_drawing_text(text):
    """Read localized captions and elevation labels; dimensional values are untouched."""
    captions=PAIRS
    for line in captions.splitlines():
        if not line:continue
        zh,en=line.split('\t')
        if not ('图' in zh or zh.startswith('标高 ')):continue
        match=compile_template(en).fullmatch(text.replace('–','~'))
        if match:return re.sub(r'\{(\d+)\}',lambda m:match['v'+m[1]],zh)
    return text.replace('–','~')


def render_text(text,suffix,language='en'):
    if suffix!='.csv':return derive(text).render(language)
    import csv,io
    out=io.StringIO();writer=csv.writer(out,lineterminator='\n')
    writer.writerows([[derive(cell).render(language) for cell in row] for row in csv.reader(io.StringIO(text))]);return out.getvalue()


def recover_text(template,text,suffix):
    if suffix!='.csv':return derive(template).recover(text)
    import csv,io
    old=list(csv.reader(io.StringIO(template)));new=list(csv.reader(io.StringIO(text)));assert len(old)==len(new)
    out=io.StringIO();writer=csv.writer(out,lineterminator='\n')
    for a,b in zip(old,new):
        assert len(a)==len(b);writer.writerow([derive(x).recover(y) for x,y in zip(a,b)])
    return out.getvalue()
PAIRS+='''
悬挑{0}\toverhang{0}
'''
PAIRS+='''
{0}：{1} 号分析子结构\t{0}: analysis substructure {1}
低烈度区典型房屋建筑和桥梁抗震加固案例：钢筋混凝土框架结构房屋·校舍 {0}\tSeismic retrofit cases for buildings and bridges in low-intensity regions: reinforced concrete frame school building {0}
'''

PAIRS+="\n桁架杆只传轴力，可受拉也可受压\tTruss members carry axial force only, in tension or compression\n斜撑只传轴力，可受拉也可受压\tBraces carry axial force only, in tension or compression\n"
PAIRS+='''
梁柱自重为沿全局 -Z 的均布线荷载 ρAg/1000\tApply beam and column self-weight as a uniform line load ρAg/1000 in global -Z
轴力杆的自重 ρALg/1000 由两端节点各承担一半\tAllocate half the axial-member self-weight ρALg/1000 to each end node
'''
PAIRS+='''
第 n 层指自下而上第 n 层柱及其顶部的节点，柱底为第 0 层\tLevel n denotes the nth story columns from the bottom and the nodes at their tops; column bases are at Level 0
每条柱线上逐层设柱\tProvide columns on every column line in each story
构件先{0}；各类按楼层自下而上，同层按起端 X、Y 及终端 X、Y 从小到大（起端取标高、X、Y 较小端）\tNumber members in this type order: {0}; within each type, order by story from bottom to top, then by starting-end X and Y and finishing-end X and Y (take the end with smaller elevation, X and Y as the starting end)
{0}、再{1}\t{0}, then {1}
先编轴力杆：竖杆从左到右，其余按节间从左到右，每节间先下弦、再上弦、再斜杆\tNumber axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order
先编轴力杆：竖杆从左到右，其余按节间从左到右，每节间先下弦、再上弦、再斜杆；再按原轴力杆节间从左到右编梁，每节间先下弦、再上弦，各弦梁段从左到右\tNumber axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; next number beams by the original axial-member panels from left to right, lower chord before upper chord, with each chord's beam segments from left to right
梁自重为沿全局 -Z 的均布线荷载 ρAg/1000\tApply beam self-weight as a uniform line load ρAg/1000 in global -Z
柱自重为沿全局 -Z 的均布线荷载 ρAg/1000\tApply column self-weight as a uniform line load ρAg/1000 in global -Z
计算给定的三个荷载组合，检查全部分析节点及主体杆件的所有杆端截面，报告控制位置\tCalculate the three specified combinations, check every analysis node and all primary member end sections, and report the governing locations
计算给定的三个荷载组合，检查全部分析节点及主体梁的所有杆端截面，报告控制位置\tCalculate the three specified combinations, check every analysis node and all primary beam end sections, and report the governing locations
计算给定的三个荷载组合，检查全部分析节点及主体柱的所有杆端截面，报告控制位置\tCalculate the three specified combinations, check every analysis node and all primary column end sections, and report the governing locations
主体梁杆端比较 M2、M3；水平位移指标取 √(ux²+uy²)\tCompare M2 and M3 at primary beam ends; use √(ux²+uy²) as the lateral displacement metric
主体柱杆端比较 M2、M3；水平位移指标取 √(ux²+uy²)\tCompare M2 and M3 at primary column ends; use √(ux²+uy²) as the lateral displacement metric
'''
PAIRS+='''
最后柱从左到右\tfinally number columns from left to right
'''


PAIRS+="""
E = {0} MPa\tE = {0} MPa
G = {0} MPa\tG = {0} MPa
ν = {0}\tν = {0}
ρ = {0} kg/m³\tρ = {0} kg/m³
质量集中于节点\tLump masses at nodes
其余自由度开放\tLeave the remaining degrees of freedom free
平面外仍约束 uy、rx、rz，其余平面内自由度开放\tRetain the out-of-plane restraints uy, rx and rz and leave the other in-plane degrees of freedom free
W 为向上的面荷载，按水平面积计算\tW is an upward area load per unit horizontal area
各分区按 X 范围划分\tDefine the load zones by their X ranges
{0}（X = {1}~{2} m）：{3}\t{0} (X = {1}–{2} m): {3}
Y 向受荷宽度为 {0} m，D、Q、W 面荷载分别为 {1} kN/m²\tThe tributary width in Y is {0} m; the D, Q and W area loads are {1} kN/m², respectively
D、Q、W 面荷载分别为 {0} kN/m²\tD, Q and W area loads are {0} kN/m², respectively
ρ 的单位为 kg/m³，A 为 m²\tUse kg/m³ for ρ and m² for A
主体另受独立的 {0} 工况设备力，位置 X = {1} m，Fx = {2} kN；按线性距离权重分配给设备力位置两侧最近的两个传力节点（即上部支座对应的主体节点），保持合力和一阶矩\tIn case {0}, apply an additional equipment force Fx = {2} kN to the primary structure at X = {1} m; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports) to preserve the resultant and first moment
在 Z 最高的一组屋面节点上等分 W 工况水平力，总 Fx = {0} kN\tDistribute the W horizontal force, totaling Fx = {0} kN, equally among the roof nodes at the highest elevation
{0} 工况中作用于所删节点和构件的荷载随之取消\tRemove the case-{0} loads acting on the deleted nodes and members
本轮地震波仍见 excitation.csv\tUse excitation.csv for the ground motion in this turn
根据文字说明建立模型，完成指定分析\tBuild the model from the written description and perform the specified analysis
根据文字说明和明细表建立模型，完成指定分析\tBuild the model from the written description and schedules, and perform the specified analysis
根据图纸和文字说明建立模型，完成指定分析\tBuild the model from the drawings and written description, and perform the specified analysis
{0} 层 {1} 轴节点\tthe node on gridline {1} at Level {0}
柱底 {0} 轴节点\tthe base node on gridline {0}
{0} 层 {1} 跨梁中点\tmidspan of the Level {0} beam between gridlines {1}
中点\tmid-length
外侧 {0} 向梁\touter {0}-direction beams
内侧 {0} 向梁\tinner {0}-direction beams
单跨，跨长 {0} m\ta single {0} m span
节点编号为 n{X 轴序}-{Y 轴序}-{层号}；X、Y 轴序均从 0 起，层号在柱底为 0，向上逐层加 1\tUse node IDs n{Xindex}-{Yindex}-{level}; X and Y indices start at 0, and levels start at 0 at the column bases and increase by 1 upward
构件编号中，c、x、y 分别表示柱、X 向梁、Y 向梁，后接较小轴序端的 X 轴序-Y 轴序-层号；柱取上端层号，轴序与节点编号相同\tUse member ID prefixes c, x and y for columns, X-direction beams and Y-direction beams, followed by Xindex-Yindex-level of the end with smaller grid indices; use the upper-end level for columns and the same grid indices as the node IDs
"""


def polish(text):
    """English typography and clause boundaries, shared by rendering and inverse grammar."""
    protected={'python','python3','ux','uy','uz','rx','ry','rz','fx','fy','fz','mx','my','mz','luoyang','wx','wy','wz','i','j','g','a','t','transfers','quantities','derived','clarifications','parameters'}
    def capital(match):
        word=match[1]
        return match[0] if word in protected or re.search(r'[A-Z_0-9]',word) else match[0][:-len(word)]+word[0].upper()+word[1:]
    chunks=re.split(r'(```[\s\S]*?```|`[^`]*`)',text)
    for i in range(0,len(chunks),2):
        part=chunks[i].replace('~','–').replace('truss memberss','truss members')
        part=re.sub(r'; (Additionally|Also) ',lambda m:'; '+m[1].lower()+' ',part)
        part=re.sub(r'; (?=(?:The |Label |Assign |Apply |Allocate |Calculate |Integrate |Distribute |Retain |Transfer |Provide |Restrain |Release |Use |Keep |Report |Monitor |Ground |Level n))','. ',part)
        part=re.sub(r'(?m)^([a-z][a-z]+)(?= |$)',capital,part)
        part=re.sub(r'(?m)^(#{1,6} )([a-z])',lambda m:m[1]+m[2].upper(),part)
        part=re.sub(r'(: )([A-Z][a-z]+)\b',lambda m:m[1]+(m[2] if m[2].lower() in protected else m[2].lower()),part)
        chunks[i]=re.sub(r'(?<=[.!?]) ([a-z][A-Za-z0-9_]*)',capital,part)
    return ''.join(chunks)

PAIRS+='''
本轮只查询结果，沿用上一轮的求解作业，按 task.json 报告本轮要求的结果\tThis turn requests results only; reuse the previous solver jobs and report the results requested in task.json
'''
PAIRS+='''
D、Q 的面荷载按水平投影面积计算，方向为全局 -Z\tD and Q are downward area loads per unit horizontal projected area (global -Z)
'''
PAIRS+='''
{0}另约束 {1}\tAdditionally restrain {1} at {0}
模态分析\tPerform a modal analysis
单跨\ta single span
跨长 {0} m\tspan length {0} m
Y 向受荷宽度为 {0} m\tThe tributary width in Y is {0} m
{0}（X = {1}~{2} m）：Y 向受荷宽度为 {3} m\t{0} (X = {1}–{2} m; tributary width in Y = {3} m)
'''
PAIRS+='''
计算前 {0} 阶振型\tCalculate the first {0} modes
质量由 D + {0}×Q 的重力荷载除以 g 计算\tCalculate mass by dividing the gravity load D + {0}×Q by g
'''
PAIRS+='''
{0}另约束 {1}，平面外仍约束 uy、rx、rz，其余平面内自由度开放\tAdditionally restrain {1} at {0}; retain uy, rx and rz out of plane and leave the remaining in-plane degrees of freedom free
{0}另约束 {1}，其余自由度开放\tRestrain {1} at {0} and leave all remaining degrees of freedom free
'''
PAIRS+='''
时程分析，时间步长 {0} s，计算时长 {1} s，阻尼比 {2}\tPerform a time-history analysis with a time step of {0} s, a duration of {1} s and a damping ratio of {2}
'''
PAIRS+='''
先将支座节点从左到右编号，再将其余节点从左到右编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber the support nodes from left to right, followed by the remaining nodes from left to right; start at {0}, increment by 1 and retain the prefix and digit count
沿 X 方向的连续梁，{0} 跨，每跨 {1} m，每跨 {2} 等分；左端 X = {3} m，Y = {4} m，标高 {5} m\tA continuous beam along X has {0} spans of {1} m, each divided into {2} equal segments. Its left end is at X = {3} m, Y = {4} m, elevation {5} m
沿 X 方向的连续梁，单跨，跨长 {0} m，每跨 {1} 等分；左端 X = {2} m，Y = {3} m，标高 {4} m\tA continuous beam along X has a single {0} m span divided into {1} equal segments. Its left end is at X = {2} m, Y = {3} m, elevation {4} m
'''
PAIRS+='''
{0} 的 {1} 端释放 {2}；未列出的端部自由度不释放\tRelease {2} at the {1}-end of {0}; retain all unlisted end degrees of freedom
'''
PAIRS+='''
先将支座和悬挑端节点从左到右编号，再将其余梁上分点从左到右编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber support and cantilever-tip nodes from left to right, followed by the remaining beam division points from left to right; start at {0}, increment by 1 and retain the prefix and digit count
最右侧支座外向右悬挑 {0} m，悬挑段 {1} 等分，各分点保留节点\tBeyond the rightmost support, the beam cantilevers {0} m to the right; divide this overhang into {1} equal segments and retain a node at every division point
最左侧支座外向左悬挑 {0} m，悬挑段 {1} 等分，各分点保留节点\tBeyond the leftmost support, the beam cantilevers {0} m to the left; divide this overhang into {1} equal segments and retain a node at every division point
沿 1 轴布置单柱，柱底 X = {0} m，Y = {1} m，标高 {2} m；自下而上分为 {3} 段，段高依次为 {4} m\tA single column lies on gridline 1, with its base at X = {0} m, Y = {1} m and elevation {2} m. From bottom to top, it has {3} segments of heights {4} m, respectively
相邻标高节点之间为一段柱\tProvide one column segment between successive elevation nodes
本题采用线弹性小位移杆系，连接和支座按本题说明；截面、连接简化及新增边界均为作者设定，不代表原工程设计结论\tUse a linear elastic small-displacement member model with the connections and supports specified in this task; sections, connection idealizations and added boundary conditions are authored assumptions and do not represent the original engineering design
'''
PAIRS+='''
该工况无外加荷载\tThere are no applied loads in this case
'''
PAIRS+='''
下弦左端节点\tthe left lower-chord node
上弦左端节点\tthe left upper-chord node
下弦右端节点\tthe right lower-chord node
上弦右端节点\tthe right upper-chord node
下弦第 {0} 节间右端节点\tthe lower-chord node at the right end of panel {0}
上弦第 {0} 节间右端节点\tthe upper-chord node at the right end of panel {0}
'''
PAIRS+='''
第 {0} 层左起第 {1} 跨梁在跨中保留节点，梁在此连续分段\tRetain a node at midspan of span {1} from the left at Level {0}; the beam remains continuous at this node
'''
PAIRS+='''
平面平行弦桁架，Y = {0} m，下弦标高 {1} m，桁高 {2} m；从 X = {3} m 起，共 {4} 个节间，每节间长 {5} m\tA planar parallel-chord truss lies in Y = {0} m, with its lower chord at elevation {1} m and a depth of {2} m; it has {4} panels of {5} m, starting at X = {3} m
'''
PAIRS+='''
沿 X 方向的连续梁，跨长依次为 {0} m，每跨 {1} 等分；左端 X = {2} m，Y = {3} m，标高 {4} m\tA continuous beam along X has spans of {0} m, from left to right. Divide each span into {1} equal segments. Its left end is at X = {2} m, Y = {3} m, elevation {4} m
'''
PAIRS+='''
除节点 {0} 外的所有节点\tall nodes except {0}
除{0}外的所有节点\tall nodes except {0}
'''
PAIRS+='''
节点从左到右，依次编号为 {0} 起，数字逐次加 1，前缀和位数不变\tNumber nodes from left to right, starting at {0}; increment by 1 and retain the prefix and digit count
节点按标高自下而上，依次编号为 {0} 起，数字逐次加 1，前缀和位数不变\tNumber nodes from bottom to top, starting at {0}; increment by 1 and retain the prefix and digit count
梁从左到右\tNumber beams from left to right
'''
PAIRS+='''
标高 {0} m 的 {1} 角点\tcorner {1} at elevation {0} m
按新分区重新计算荷载分配和控制位置\tRecalculate the load distribution and governing locations for the revised zones
'''
PAIRS+='''
在{0}作用{1}坐标系下的{2}：{3}\tApply the following {1} {2} at {0}: {3}
'''

PAIRS+="""
上部梁位于 X-Z 平面内\tThe upper beam lies in the X-Z plane
将 {0} 工况中的外加荷载乘以 {1}\tMultiply the applied loads in case {0} by {1}
将矩形截面 {0} 的高度乘以 {1}，宽度不变，按新尺寸重算截面性质\tMultiply the depth of rectangular section {0} by {1}, retain its width, and recalculate its properties from the new dimensions
将矩形截面 {0} 的宽度乘以 {1}，高度不变，按新尺寸重算截面性质\tMultiply the width of rectangular section {0} by {1}, retain its depth, and recalculate its properties from the new dimensions
屋面条带端点中距 X = {0} m 最近的节点\tthe node nearest X = {0} m among the roof-strip endpoints
屋面距 X = {0} m 最近的节点\tthe roof node nearest X = {0} m
屋面距 X = {0} m 最近的节点（距离相同时取 |Y| 最小的节点）\tthe roof node nearest X = {0} m (break ties by smallest |Y|)
屋面距 X = {0} m 最近的节点（距离相同时先取 Z 最高的节点）\tthe roof node nearest X = {0} m (break ties by greatest Z)
各节点约束平面外自由度 uy、rx、rz\tRestrain the out-of-plane degrees of freedom uy, rx and rz at every node
除节点 {0} 外，各节点另约束 {1}\tAlso restrain {1} at every node except {0}
支座按图示\tUse the supports shown
{0} 工况楼面面荷载：{1}；沿全局 -Z 作用，只分配给 X 向梁，受荷宽度为相邻保留 Y 向跨宽的一半之和\tIn case {0}, the floor area loads are {1}, acting in global -Z on X-direction beams only; take the tributary width as the sum of half the adjacent retained Y-span widths
{0} 层为 {1} kN/m²\t{1} kN/m² on Level(s) {0}
在{0}上各作用{1}坐标系下的集中荷载：{2}\tApply identical {1} point loads at {0}: {2}
在{0}各作用{1}坐标系下的集中荷载：{2}\tApply identical {1} point loads at {0}: {2}
"""

PAIRS+="""
{0}坐标系下的均布线荷载：{1}\tApply uniform line loads in {0} coordinates as follows: {1}
{0}为 {1}\t{0}: {1}
"""

PAIRS+="""
{0}均为矩形，宽 × 高为 {1}\t{0} are rectangular, with width × depth = {1}
截面 {0}\tsection {0}
截面{0}\tsection {0}
"""

PAIRS+='本工况的外加荷载与工况 {0} 相同\tUse the same applied loads as in case {0}\n'

PAIRS+='''
上部梁各节点均约束 uy、rx、rz，平面内约束按以下说明采用\tRestrain uy, rx and rz at every upper-beam node; apply the in-plane restraints specified below
上部梁各节点均约束 uy、rx、rz，平面内约束按图示支座采用\tRestrain uy, rx and rz at every upper-beam node; use the supports shown for in-plane restraints
上部梁各节点均约束 uy、rx、rz，平面内约束按节点表采用\tRestrain uy, rx and rz at every upper-beam node; use the node schedule for in-plane restraints
先对柱线上的节点按标高、X、Y 从小到大编号，再对其余{0}按标高、X、Y 从小到大编号；从 {1} 起，数字逐次加 1，前缀和位数不变\tNumber column-line nodes by increasing elevation, X and Y, then number the remaining {0} in the same order; start at {1}, increment by 1 and retain the prefix and digit count
梁上分点\tbeam division points
悬挑端点\tcantilever tips
先将柱线节点按标高自下而上、同标高按 X、Y 从小到大编号；再将各跨屋脊节点从左到右编号；从 {0} 起，数字逐次加 1，前缀和位数不变\tNumber column-line nodes by increasing elevation, then X and Y; next number the ridge nodes from left to right; start at {0}, increment by 1 and retain the prefix and digit count
'''

PAIRS+='先按 X 从小到大编入所有竖杆，再按节间从左到右，每节间将斜杆按下端 X 从小到大编号\tNumber all vertical members by increasing X, then proceed panel by panel from left to right, numbering the inclined members in each panel by increasing X of their lower ends\n'

PAIRS+='''
约束 {0}，放开 {1}\tRestrain {0}; leave {1} free
约束 {0}，无开放自由度\tRestrain {0}; leave no degrees of freedom free
不约束任何自由度，放开 {0}\tLeave {0} free; restrain no degrees of freedom
固定支座（{0}）\tfixed support ({0})
铰支座（{0}）\tpinned support ({0})
竖向支承、水平可滑动支座（{0}）\tvertically supported, horizontally sliding support ({0})
图示{0}\tThe drawing symbol denotes a {0}
{0}采用{1}\tAt {0}, use a {1}
受荷宽度分区（X = {0}~{1} m）：Y 向宽度为 {2} m\tTributary-width zone (X = {0}–{1} m): width in Y = {2} m
受荷宽度分界与 Q 面压分界相互独立；以下为 D、Q、W 的初始面压分区\tThe tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow
本轮只移动 Q 面压分界，受荷宽度分界及各区宽度不变\tMove only the Q-pressure boundary in this turn; retain the tributary-width boundaries and widths
受荷宽度分界及各区宽度仍保持第 1 轮的取值\tRetain the turn-1 tributary-width boundaries and widths
在作为屋面条带端点的节点中，取 Z 最高的全部节点等分 W 工况水平力，总 Fx = {0} kN，总 Fy = {1} kN\tDistribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = {0} kN and total Fy = {1} kN
在作为屋面条带端点的节点中，取 Z 最高的全部节点等分 W 工况水平力，总 Fx = {0} kN\tDistribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = {0} kN
{0} 层 {1} 轴 {2} 轴之间的梁\tthe Level {0} beam on gridline {1}, between gridlines {2}
{0} 层 {1} 轴之间的梁\tthe Level {0} beam between gridlines {1}
{0} 层 {1} 轴之间的梁中点\tmidspan of the Level {0} beam between gridlines {1}
'''

PAIRS+='''
，再将斜梁按下端 X 从小到大编号	, then inclined beams by increasing X of their lower ends
先按 X 从小到大编入所有竖杆，再按节间从左到右，每节间将斜梁按下端 X 从小到大编号	Number all vertical members by increasing X, then proceed panel by panel from left to right, numbering the inclined beams in each panel by increasing X of their lower ends
'''
PAIRS+='''
{0}采用固定支座（约束 {1}，无开放自由度）\tAt {0}, restrain {1} (fixed support; no degrees of freedom are free)
{0}采用铰支座（约束 {1}，放开 {2}）\tAt {0}, use pinned supports: restrain {1}; leave {2} free
{0}采用竖向支承、水平可滑动支座（约束 {1}，放开 {2}）\tAt {0}, provide vertical support with horizontal sliding: restrain {1}; leave {2} free
{0}采用约束 {1}，放开 {2}\tAt {0}, restrain {1}; leave {2} free
'''
