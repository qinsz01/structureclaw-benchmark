# 求解及交付约定

采用所附 StructureModelV2 2.2.0 格式。坐标为 m，力为 kN，力矩为 kN.m，E/G 及应力为 MPa，密度为 kg/m³，节点质量为 tonne；截面 shape 尺寸为 mm，A 为 m²，I/J 为 m⁴。全局约束顺序为 ux、uy、uz、rx、ry、rz。几何、材料及荷载必须符合已给工程条件。模型内部编号可不同，报告中的身份采用公开标记。

运行器提供 TOOLS、SESSION、SCRATCH。以下空 model 应填完整模型。静力 selection 的 kind 为 case 或 combination。模态及时程请求的 analysis 分别为 modal、transient，不含 selection，并提供给定的 parameters。excitation.csv 按行读为 groundMotion，地面加速度单位保持 g。

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"D"}}
```

返回值含 ok、jobId、state，交付真实返回的 jobId。静力结果在 state.analysisResult.results["case:ID" 或 "combination:ID"].data。displacements 为全局 ux、uy、uz、rx、ry、rz，reactions 为全局小写 fx、fy、fz、mx、my、mz。memberResponses 给出物理截面带符号的 N、V2、V3、T、M2、M3，位置 x 为 m，并附 side。原始杆端抵抗力向量的截面朝向约定不同。N 以受拉为正。动力数据在 state.dynamicResult.data。至少保留 8 位有效数字，带符号指标保留符号。

L3 静力答案包含 jobIdsByScenario、metrics，以及题目要求时的 relativeChangeWhenRequested。每个场景包含 uz、lateral、force。uz 是全部分析节点竖向位移的带符号最大绝对值；lateral 是全部节点的水平位移范数最大值，二维取 X 向绝对值；force 是全部梁柱杆端 M2、M3 的带符号最大绝对值，二维只取 M2；纯轴力结构比较全部杆端 N，单位为 kN。每项报告 value、unit、selection {kind,id}，以及 governingJoint；杆件指标则用 governingMember、positionM、side、component。i 端截面 positionM 为 0、side 为 right，j 端为杆长、side 为 left。实际并列控制位置均可接受。相对变化为 (abs(relocated)-abs(baseline))/abs(baseline)。仅有 current 场景时不报告相对变化。

L4 答案包含 design {G0,G1,G2,G3}、feasible、volume {value,unit:"m^3"}、metrics {upperVertical,primaryVertical,primaryLateral,primaryEndAction}、jobIdsByModel、transfers。工程指标定义见说明及 task.json 中的 metricScopes，相对挠度、参考位移比及层间位移角另报 scopeId；应力 unit 为 MPa、component 为 elastic-normal-stress。单向传力的真实证据包括上部 D、Q、W 基本工况及主体 SERVICE、WIND、REVERSE 组合，jobIdsByModel 用 upper、primary。transfers 每个上部工况一组，每组含四条不同的 {upperSupport,primaryJoint,fx,fz}，单位 kN。刚接整体仅用 combined，覆盖三个组合；每个组合报告四条接口 {upperSupport,primaryJoint,ux,uz}，单位 m。不要求在答案中提交全枚举。

动力答案包含 jobIds、quantities，恰好覆盖 reportIds。每项含 id、value、unit；时程 max_abs 指标另报 time，单位 s。完全相同的峰值取最早时刻。模态另报 modeShapes，每阶为 {modeNumber,values}，modeNumber 从 1 起，values 以公开节点编号为键、X 向振型幅值为值；整体振型比例和符号任意。massTotal {value,unit:"tonne"} 是参与惯性质量之和。各项数值、身份及物理输入均与封存的真实原生作业核对，不得编造结果或作业编号。

后续轮次按顺序只改变点名输入，保留此前未撤销状态。不得读取私参、其他题或未签发轮次。运行中不提供分数或修改建议。

## L4 精确交付字段

design 包含 G0、G1、G2、G3 四组。jobIdsByModel 的每个值均为真实返回 jobId 字符串的数组。结构角色及工况选择恰按 task.json 的 `requirements`；每组只引用足以供应这些选择的交付作业，不另附未使用的搜索作业或额外、重复工况/组合。

upperVertical 含 value、unit "1"、selection、scopeId（表列跨 id）、governingJoint（表列检查节点）。primaryVertical 及采用 `reference-displacement` 的 primaryLateral 含 value、unit "1"、selection、scopeId `"primary-reference"` 和 governingJoint。采用 `interstory-drift` 的 primaryLateral 中，scopeId 为表列 `pair` 的 id，governingJoint 为 `pair.ends[1]`，即柱上端节点；只报 governingMember 不能标识该位移指标。primaryEndAction 含 value、unit "MPa"、selection、governingMember、positionM、side、component "elastic-normal-stress"。杆端位置从公开 i 端起算：i 端为 0/right，j 端为完整杆长/left。刚接整体报告也采用原公开节点、构件标记。

transfers 必须是块的数组，不是以工况为键的对象。每块含 selection 及恰有四条接口记录的 values 数组，字段结构为：
```json
{"transfers":[{"selection":{"kind":"case","id":"D"},"values":[{"upperSupport":"S0","primaryJoint":"PUBLIC_JOINT","fx":0,"fz":0}]}]}
```
示例只展示一块、一条记录；零值仅示意数值位置，交付须填真实带符号值，并覆盖全部四个接口和全部规定选择。单向传力按上部 D、Q、W 基本工况分块，fx、fz 单位 kN。刚接整体按 combined 的 SERVICE、WIND、REVERSE 组合分块，kind 为 combination，将 fx/fz 换为 ux/uz，单位 m。块内数组键为 values，不用 `rows` 或映射；selection 为 {kind,id}。
