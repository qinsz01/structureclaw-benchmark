# Calculation and submission / 计算与交付

Read the commission and all drawings; retain your models with consistent IDs of your choice. / 阅读任务书及全部图纸，保留计算模型，编号自行确定并前后一致。

Use StructureModelV2 2.2.0 in `TOOLS/structure_protocol`. Input units / 输入单位：coordinates坐标 m; forces力 kN; moments力矩 kN.m; elastic modulus弹性模量 MPa; density密度 kg/m³; section dimensions截面尺寸 mm; area面积 m²; inertia惯性矩 m⁴. Restraint order / 约束顺序：`ux,uy,uz,rx,ry,rz`.

Disable automatic self-weight when applying it explicitly. Building-adapter conventions: `TOOLS/native-input-notes.md`. / 显式施加自重时关闭自动自重；商业建筑接口约定见所列文件。

## Request / 请求

Use the supplied client and current `SESSION`, `TURN`, `SCRATCH`. The controller chooses the designated engine; omit `engine`. / 使用所给客户端及本轮路径；引擎由控制端指定，请求不填 `engine`。

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --turn TURN --output SCRATCH/reply.json
```

Fill these shapes with your actual model and issued values; use `kind:"combination"` for combinations. / 请求骨架须填实际模型与本题数值；组合采用 `kind:"combination"`。

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"D"}}
```

```json
{"model":{},"analysis":"modal","parameters":{"analysisType":"modal","numModes":2,"direction":"x"}}
```

```json
{"model":{},"analysis":"transient","parameters":{"analysisType":"time_history","timeStep":0.01,"duration":1.2,"dampingRatio":0.04,"direction":"x","groundMotion":[0.0,0.01,0.02],"groundMotionUnit":"g","monitorNodeIds":["your-node"],"monitorElementIds":["your-member"],"monitorSupportNodeIds":["your-support"]}}
```

`groundMotion`: every `acceleration_g` value from `excitation.csv`, as scalar samples at uniform times starting at zero, not time/value objects. `timeStep`, `duration`: seconds; `dampingRatio`: dimensionless. Samples after duration are interpolation anchors, not extra analysis time. Monitor the history-output sheet’s locations with your IDs. / 波形填完整加速度列（g），零时刻起等间隔标量数组；时间参数用秒，阻尼比无量纲。时长外样本只供插值；监测位置按成果图填写。

## Results and signs / 结果与符号

Reply / 回执：`ok`, `jobId`, `state`. Static静力：`state.analysisResult.results`; dynamic动力：`state.dynamicResult.data`. Use returned units and real returned job IDs. / 单位以回执为准，只引用真实返回的作业编号。

Displacements and reactions use global drawing axes. For recovered beam/column `memberResponses` rows, use `samples` and `axes`: N is tension-positive along first→second end; V2/V3 follow transverse axes; T/M2/M3 follow the right-hand rule. For truss/brace read tension-positive `samples[].N` directly; no basis conversion is needed and the row may omit `axes`. Retain recovered signs. Raw native end forces/stations require their own conversion, do not assume a uniform end-sign reversal for all components. / 位移、反力按图示整体轴；梁柱恢复行按samples及axes读取：N沿首至末、拉正，V2/V3沿横向轴，T/M2/M3按右手定则。纯轴杆直接读samples[].N（拉正），无需换基，行内可能没有axes。沿用恢复值；原生端力、测站须按各自约定换算，不可一概将所有端力分量统一换号。

`positionM`: metres from the submitted member’s first end. `right`/`left`: immediately after/before the station along first→second; first end uses `right`, second end `left`. / 位置自所提交杆件首端量起；截面侧沿首至末方向判定，首端右侧、末端左侧。

## Answer / 答案

Write `SCRATCH/answer.json`. Q1, Q2… are drawing labels; locations and selections use your executed model IDs. / 按相应格式交付，Q为图示观测标签，位置与工况用实际模型编号。

### Static / 静力

```json
{"jobIds":["actual-job-id"],"quantities":[{"id":"Q1","value":0.0,"unit":"m"}],"derived":[]}
```

For requested R1, R2… use `derived`, e.g. `{"id":"R1","value":0.0,"unit":"m","governingOperand":"Q2"}`. The governing observation identifies its action. / 综合结果逐项放入 `derived`，控制观测项同时确定其工况。

### Dynamics / 动力

Add `massTotal:{"value":0.0,"unit":"tonne"}`: the sum of lumped masses on globally X-unrestrained DOFs, excluding X-fixed support masses, not a modal effective mass. / 另报X向未约束自由度上的集中质量总和（吨），不含X固定支点质量，不是振型有效质量。

When shapes are requested: `modeShapes:[{"modeNumber":1,"values":{"your-node-id":0.0}}]`, giving drawn nodes’ X components. / 振型按此数组给出图示节点X分量。

Report the requested periods, frequencies, effective masses, samples and signed peaks. A displacement peak is `{"id":"Q2","value":-0.001,"unit":"m","time":0.44}`; time is seconds. Keep full requested histories in cited native records, and only summaries in `answer.json`. / 动力观测按图交付；位移峰值同条记录含数值、单位、时刻（秒）。完整监测时程留在原生记录，答案只交摘要。

### Scenario assessment / 方案复核

```json
{"jobIdsByScenario":{"baseline":["actual-job-id"],"relocated":["actual-job-id"]},"metrics":{"baseline":{"uz":{},"lateral":{},"force":{}},"relocated":{"uz":{},"lateral":{},"force":{}}},"relativeChangeWhenRequested":{"uz":0.0,"lateral":0.0,"force":0.0}}
```

Current sheets define required scenarios. One scenario needs no relative change; supplementary comparisons never replace required results. / 必答方案按当前图纸；单方案无需相对变化，补充比较不得替代必答结果。

A displacement metric is `{"value":0.0,"unit":"m","selection":{"kind":"combination","id":"your-combination"},"governingJoint":"your-node"}`. / 位移指标报数值、单位、工况及控制节点。

| Metric / 指标 | Value and governor / 数值与位置 |
| --- | --- |
| `uz` | signed greatest-absolute vertical displacement / 竖向位移带符号绝对最大值 |
| `lateral` | maximum horizontal displacement magnitude / 水平位移合量最大值 |
| `force` | signed greatest-absolute physical member-end moment, or member axial force for axial-only structures / 物理杆端弯矩或纯轴力杆轴力的带符号绝对最大值 |

For `force` use kN.m or kN with `governingMember`, `positionM`, `side`, `component` (N/M2/M3). Any real tied governor is acceptable. Relative change: `(abs(second)-abs(first))/abs(first)`. / 杆件指标报控制杆、位置、截面侧及分量，并列控制可报任一真实位置；相对变化按此式。

### Section design / 截面设计

```json
{"design":{"GL1":"H designation","GL2":"H designation","GL3":"H designation","ZT1":"H designation"},"cost":{"value":0.0,"unit":"CNY"},"jobIdsByModel":{"upper":["actual-job-id"],"primary":["actual-job-id"]},"calculationNote":"governing actions and principal checks"}
```

Use `combined` for rigid assemblies instead of `upper`/`primary`. Concrete choices use `{"b":0.0,"h":0.0}` in mm; mixed groups also specify `brace`. Keep one choice throughout each group. Cost may be rounded to cents; `calculationNote` supplies the commissioned governing actions and principal checks, in text or structured records. / 刚接整体采用 `combined`；混凝土选型为b、h（mm），混合组另填brace，各组统一选型。造价可取至分，主要验算可用文字或结构化记录。

One-way girders transfer reactions to the primary; rigid connections use an assembled model. Superpose actual native basic-action responses or solve combinations directly. / 单向传力时传递上部反力，刚接时整体计算；可叠加真实原生基本工况响应，或直接计算组合。
