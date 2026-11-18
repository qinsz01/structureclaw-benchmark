# 公开求解工具与交付约定

阅读本协议、本轮 task.json、运行器交付要求及所附资料。运行器提供 SESSION、TOOLS、SCRATCH 路径。不得访问后续未给出的轮次或私有参考。引擎由题目指定，客户端不能另选。

工具目录的 TOOLS/structure_protocol/structure_model_v2.py 说明固定的 StructureModelV2 2.2.0 格式，并提供通用依赖；安装 pydantic 2 后可在本地验证。工具不含题目专用模型。单位用 m、kN、MPa、rad；显式截面性质用 m²、m⁴，密度用 kg/m³，节点质量用 tonne。shape 尺寸为 mm，约束顺序为 ux、uy、uz、rx、ry、rz。

自行编写请求 JSON，然后执行：

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

静力请求如下，标识为占位示例：

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"YOUR_CASE"}}
```

根据 engineering-brief.md 建立初始模型。不规则结构的节点、构件明细见所附 CSV 表；看图题的几何、连接和标准支座以结构图为准。材料、截面、荷载、组合及分析要求均在说明或明细表中给出。后续轮次按 engineering-revision.md 和 task.json 更新；没有标注节点的交叉处不连接。

局部轴采用右手系，杆轴从 i 端指向 j 端。二维结构的局部 2 轴沿全局 Y 正向；三维结构默认竖直杆件以全局 X 为参考方向，其余杆件以全局 Z 为参考方向，局部 2 轴按参考方向与杆轴的右手叉积确定，局部 3 轴由杆轴与局部 2 轴的右手叉积确定。杆轴竖向方向余弦的绝对值大于 0.9 时按竖直杆件处理。截面宽、高分别沿局部 2、3 轴；题面另有截面转动说明时按该说明处理。

model 填完整且符合格式的模型。组合用 {"kind":"combination","id":"YOUR_COMBINATION"}。计算全部要求的工况或组合，不默认增加自重或无关自动设置。服务验证模型并运行指定后端，不替你修复模型、读取参考、生成答案或绘图。

模态和时程请求用 analysis:"modal" 或 analysis:"transient"，省略 selection，提供 parameters。模态参数包括 analysisType:"modal"、numModes、direction:"x"。时程参数用 analysisType:"time_history"、timeStep、duration、dampingRatio、direction、groundMotion、groundMotionUnit（g 或 m/s2）及给定的监测节点、构件、支座标识。按行序把 excitation.csv 读成数值数组。第零个样本在 t=0，输出从 timeStep 开始；求解器在相邻样本间线性插值。采用题给记录、单位、节点质量来源及参与方向；报告相对一致激励基底的位移。

返回 {ok,jobId,state}。保留 UUID 格式的 jobId，读取实际 state。静力结果在 state.analysisResult.results["case:ID" 或 "combination:ID"].data：displacements[node] 为全局 ux、uy、uz、rx、ry、rz；reactions[node] 为全局小写 fx、fy、fz、mx、my、mz（公开请求用 Fx、Fy、Fz、Mx、My、Mz）；memberResponses 包含物理杆件位置 x（m）、side 以及带符号 N、V2、V3、T、M2、M3。采用所要求的位置和侧别及恢复后的物理截面内力；原始杆端抵抗力向量在某些端部采用不同符号。N 受拉为正。

动力结果在 state.dynamicResult.data。模态 modes 包含 period、frequency、effectiveMass、modeShape（全局六分量数组）；时程各行包含时间及监测节点结果，按公开请求路径读取。operation:"max_abs" 选择绝对值最大项并保留符号，完全相同的峰值取时间最早者。

在运行器指定位置保存本轮答案：

```json
{"jobIds":["ACTUAL_JOB_UUID"],"quantities":[{"id":"PUBLIC_REQUEST_ID","value":0.0,"unit":"m"}],"derived":[],"clarifications":[]}
```

零仅为格式示例。quantities 恰好覆盖本轮 reportIds，后者可能只是 requests 的子集。即使模型内部标识不同，公开请求标识仍须照抄。接受相容的 m/mm、rad/mrad、kN/N、kN.m/N.m/kN.mm/N.mm、tonne/kg 换算，也支持 s、Hz。至少保留 8 位有效数字；时程带符号峰值另报 time（s），不得换成无符号最大值。

每个派生量报告 id、value、unit、governingOperand、governingSelection。控制项为胜出操作数的公开请求标识和 {kind,id}；不需控制项的算术表达式两者均填 null。按给定操作数顺序及 tiePolicy 处理并列，默认 first，any 允许任一共同控制项；嵌套表达式可填直接胜出的派生操作数。不能用范围不同的通用包络替代。

方案题另报 selectedScheme（全部不可行时为 null）及每个给定方案的 schemes:[{id,jobIds,maximum,volume,feasible}]。maximum 为全部列出组合和约束节点的最大绝对位移（m）；volume 为所有构件 A×实际长度之和（m³）。只替换指定方案截面，其余构件、荷载、设置保持；在可行方案中选体积最小者。

要求振型时，用 modeShapes:[{modeNumber:1,values:{PUBLIC_NODE_ID:0.0}}] 覆盖每个要求的模态和节点。允许振型整体乘共同非零比例或反号。

若缺少必要物理输入，针对缺项提问，在澄清前不报 jobIds 或数值。clarifications 用 [{field,question}]，field 用公开概念的 JSON 指针，例如 /geometry/ySpan、/requestedOutputs/maximumAxialForce/scope；动力字段用 parameters:FIELD_NAME，例如 parameters:groundMotionUnit。查询歧义可能只影响部分结果；其余确定结果按 task.json 计算。只查询的轮次沿用已有 jobIds，不新算。

结构化答案为准，正文简述即可，图片可选且不评分。模型格式、默认值或后端错误返回失败，不产生成功作业；检查并修正自己的输入后重试。

task.json 和本协议定义交付要求。reportIds 列出必须报告的量，其他请求可定义派生量的操作数。题面不提供预期数值、容差、最优方案或必报问题清单。

模型审查题按说明检查和修正实际问题，计算修正模型，并额外报告：

```json
{"issues":[{"path":"/materials/0/E","reason":"Explain the discrepancy and correction."}]}
```

path 是被审查模型字段的 JSON 指针，数组下标从 0 起；摘录沿用原字段和数组顺序。对象键中的 ~、/ 分别转义为 ~0、~1。字段身份和非空解释均须正确，解释可用中文或英文，无英文词数门槛。仅指出问题不能代替正确输入和实际求解记录，不要把与资料一致的字段报成问题。看图审查题的几何仍由结构图及给定工程事实确定。

后续轮次只提供文字修改及明确替换的地震波等输入，不给完整当前模型。按顺序把修改应用到上一轮确认状态，未变部分保留；同一修改不得因文字重复而应用两次。缩放工况时只缩放外力、力矩、线荷载及其端值或分段强度，不缩放坐标、位置、区间端点、单位或支座位移。恢复工况只恢复指定工况，其他当前截面、材料、质量保留。

改变矩形截面时按给定宽高系数更新 shape 和显式性质，B/H 为 mm，转为 m 后计算 A、Iy、Iz、J；J 的约定及局部轴见本协议。抽象截面按给定性质倍数更新。显式节点质量只按指定倍数缩放或恢复初始值，不新增密度质量；约束限值变更不改变模型输入。若任务明确给出 JSON 补丁，其路径相对当前完整模型，数组下标从 0 起，依序执行 replace、add、remove，其余字段保留。新地震波或参数替换当前相应输入，没有替换的参数沿用。出处与作者简化分别说明；改编子题不代表原完整工程。
