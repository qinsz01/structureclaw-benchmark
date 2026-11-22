# Calculation tools and submission / 计算工具与交付

Read the commission and all drawings. Choose your own model identifiers and retain the calculation models. Use StructureModelV2 schema 2.2.0: coordinates m, force kN, moment kN.m, elastic modulus MPa, density kg/m³, section dimensions mm, area m², inertia m⁴. Restraint-array order is ux, uy, uz, rx, ry, rz. The schema and examples are in TOOLS. Disable automatic self-weight when gravity is explicitly applied.

阅读任务书和全部图纸，模型编号自行确定，保留提交的计算模型。采用 StructureModelV2 2.2.0；坐标 m，力 kN，弯矩 kN.m，弹性模量 MPa，密度 kg/m³，截面尺寸 mm，面积 m²，惯性矩 m⁴。约束数组顺序 ux、uy、uz、rx、ry、rz。schema 及示例见 TOOLS。显式施加自重时关闭自动自重。

Submit a request through the provided Python client; include the current turn ID supplied by the controller. / 通过客户端提交请求，并使用控制端给出的当前轮次。

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --turn TURN --output SCRATCH/reply.json
```

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"D"}}
```

For a combination use kind=combination. Dynamic analysis uses analysis=modal or transient and a parameters object with analysisType=modal or time_history. Read excitation.csv into parameters.groundMotion when present; the acceleration unit is g. Cite actual returned jobId strings. / 组合采用 kind=combination。动力请求采用 analysis=modal 或 transient 及 parameters，其中 analysisType 为 modal 或 time_history。将 excitation.csv 读入 groundMotion 数组，单位 g。只引用回执中的真实 jobId。

Complete dynamic request examples / 动力请求完整示例（数值按本题条件填写）：

```json
{"model":{},"analysis":"modal","parameters":{"analysisType":"modal","numModes":2,"direction":"x"}}
```

```json
{"model":{},"analysis":"transient","parameters":{"analysisType":"time_history","timeStep":0.01,"duration":1.2,"dampingRatio":0.04,"direction":"x","groundMotion":[0.0,0.01,0.02],"groundMotionUnit":"g","monitorNodeIds":["your-node"],"monitorElementIds":["your-member"],"monitorSupportNodeIds":["your-support"]}}
```

groundMotion is an array of scalar accelerations at uniformly spaced times starting at zero, not an array of time/value objects. timeStep is seconds, duration the analysis duration in seconds, dampingRatio a dimensionless ratio. Replace the short illustrative array with every acceleration_g sample from excitation.csv. An extra sample after duration is an interpolation anchor; it does not extend the analysis. Request the monitoring locations shown on the history-output sheet, using your own model IDs. The controller selects the designated native engine; do not include an engine field in the request. / groundMotion 是从零时刻开始、等步长排列的加速度标量数组，不是时间/数值对象数组。timeStep、duration 单位 s，dampingRatio 无量纲。示例短数组须替换为 excitation.csv 的完整 acceleration_g 列。超出分析时长的附加样本只供插值，不延长分析。监测位置按图纸，用自行建模的编号填写。原生引擎由控制端选择，请求不另填 engine。

The reply contains ok, jobId and state. Static observations are in state.analysisResult, with selections under results; dynamic observations are in state.dynamicResult.data. Consult returned units and the schema instead of assuming array units. Displacement vectors and reactions follow the model's global axes. / 回执含 ok、jobId、state。静力结果位于 state.analysisResult 的工况 results，动力结果位于 state.dynamicResult.data。单位以回执及 schema 为准；节点位移和反力采用模型整体轴。

For member actions use the recovered memberResponses samples and their reported axes. N is tensile-positive along the member from its first end to its second; V2/V3 follow the reported transverse axes. T/M2/M3 follow the right-hand rule about the axial/second/third axes. The recovered section actions reverse the raw first-end solver resisting vector and retain the last-end vector; raw end actions must not be substituted without this conversion. A sample side=right is the section immediately to the right of its station along the member; left is immediately to the left. / 构件内力读取 memberResponses 的恢复截面 samples 及其 axes。N 沿构件首端至末端、拉力为正，V2/V3 按回执两横向轴，T/M2/M3 按相应轴的右手定则。恢复截面内力在首端对原生杆端抵抗力取反，在末端保留；不要未经换算直接抄原始杆端抵抗力。right/left 分别表示沿杆从首至末、测站右侧/左侧的截面。

Write SCRATCH/answer.json using the applicable form below. Q1, Q2… are observation labels printed on the engineering sheets. Displacements and reactions use global drawing directions. Member responses use the schema's signed section convention; positionM is measured from the submitted member's first end, with side=right at its first end and left at its second end. Locations and selections may use your own executed model IDs. / 将答案写入 SCRATCH/answer.json。Q1、Q2… 对应图纸成果表。位移及反力按图示整体方向，杆件内力采用 schema 的带符号截面约定；positionM 从所提交杆件起端量起，起端 side=right，终端 side=left。位置及工况采用实际计算模型中的编号。

Static observations / 静力观测：

```json
{"jobIds":["actual-job-id"],"quantities":[{"id":"Q1","value":0.0,"unit":"m"}],"derived":[]}
```

If the observation sheet includes R1, R2… aggregate results, report each in derived as {"id":"R1","value":0.0,"unit":"m","governingOperand":"Q2"}; the controlling observation identifies its action. / 图纸如列 R1、R2… 综合结果，逐项放入 derived，并以 governingOperand 指明控制观测项；该观测项同时确定其工况。

Dynamics / 动力：use jobIds and quantities as above, plus massTotal={"value":...,"unit":"tonne"}; when mode shapes are requested, modeShapes is an array of {"modeNumber":1,"values":{"your-node-id":0.0}}. Periods, frequencies, effective masses, response samples and signed peaks follow the observation labels; report peak time where requested. / 同上提交 jobIds、quantities，另报 massTotal；模态振型按 modeShapes 数组提交，values 为各节点X向分量。周期、频率、有效质量、时程样本及带符号峰值按图纸观测项填写，峰值项同时报时刻。

For a signed peak, its quantities row contains value in the displayed displacement unit and time in seconds, for example {"id":"Q2","value":-0.001,"unit":"m","time":0.44}. Only the requested summary observations are submitted in answer.json; full time-history arrays remain in the cited native records. The history-output drawing identifies which histories to request from the solver. / 峰值项的同一 quantities 记录用 value、unit 报位移，用 time 报秒数。不必在 answer.json 重复全部时程数组；原生记录须保留图示监测范围的时程，答案只交所要求的摘要量。

Scenario assessment / 方案复核：

```json
{"jobIdsByScenario":{"baseline":["actual-job-id"],"relocated":["actual-job-id"]},"metrics":{"baseline":{"uz":{},"lateral":{},"force":{}},"relocated":{"uz":{},"lateral":{},"force":{}}},"relativeChangeWhenRequested":{"uz":0.0,"lateral":0.0,"force":0.0}}
```

Use only the scenario names on the current sheets. For one current scenario omit the second scenario and relative changes. Each metric is {"value":...,"unit":"m","selection":{"kind":"combination","id":"your-combination"},"governingJoint":"your-node"}; force uses unit kN.m (or kN for axial-only structures), governingMember, positionM, side and component=N/M2/M3 instead. uz is the signed greatest absolute vertical displacement, lateral the largest horizontal displacement magnitude, force the signed greatest absolute member-end action. Report any actual tied governor. Relative change is (abs(second)-abs(first))/abs(first). / 只使用本轮图纸的方案名称；单方案无相对变化。uz 为竖向位移带符号绝对最大值，lateral 为水平位移合量最大值，force 为杆端内力带符号绝对最大值；并列控制可报任一实际位置。

Section design / 截面设计：

```json
{"design":{"GL1":"H designation","GL2":"H designation","GL3":"H designation","ZT1":"H designation"},"cost":{"value":0.0,"unit":"CNY"},"jobIdsByModel":{"upper":["actual-job-id"],"primary":["actual-job-id"]},"calculationNote":"governing actions and principal checks"}
```

For an assembled rigid structure use combined instead of upper/primary. Concrete groups use {"b":... ,"h":...}, mm; mixed groups additionally specify brace. A group uses one choice throughout. calculationNote may be nonempty text or structured check records. Cost may be rounded to cents. One-way supported girders transfer reactions to the primary; rigid connections require an assembled model. Basic actions may be superposed after actual native execution, or combinations may be solved directly. / 刚接整体采用 combined。混凝土组选 b、h（mm），混合组另填 brace。各组统一选型；calculationNote 可为文字或结构化验算记录。造价可取至分。单向传力采用上部反力向主体传递，刚接采用整体模型；可叠加真实基本工况响应，也可直接计算组合。
