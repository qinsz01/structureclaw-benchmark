采用 SI 单位制。全局 Z 轴向上，X、Y 轴为水平方向；图中长度和标高的单位为 m。尺寸链起点处注明全局坐标，视图的固定坐标见图名；同编号节点在各投影中相互对应。结构在 X-Z 平面内。所有节点均约束 uy、rx、rz，平面内约束按图中支座符号确定。

图中实心点为节点，交叉处没有节点标记时不相连。杆件编号旁的引线指向该杆件，箭头由 i 端指向 j 端；空心圆表示相应杆端铰接。固定端、固定铰和滑动铰均按通常的支座符号绘制。梁柱节点未注明释放时为刚接；truss、brace 构件只传轴力，可受拉也可受压。

构件 M001、M002、M004、M005 为柱（column），采用材料 S、截面 C，截面转角为 0°。

构件 M003、M006 为梁（beam），采用材料 S、截面 B，截面转角为 0°。

材料 S：Explicit elastic steel，类型为 steel；弹性模量 E（MPa） = 206000；剪切模量 G（MPa） = 79230.7692308；泊松比 ν = 0.3；密度 ρ（kg/m³） = 7850。

截面 B：形状 = rectangular；B（mm） = 180；H（mm） = 320；A（m²） = 0.0576；Iy（m⁴） = 0.00049152；Iz（m⁴） = 0.00015552；J（m⁴） = 0.00040346955434。

截面 C：形状 = rectangular；B（mm） = 245；H（mm） = 400；A（m²） = 0.098；Iy（m⁴） = 0.00392 / 3；Iz（m⁴） = 0.000490204166667；J（m⁴） = 0.00363918205582 / 3。

分析设置：自动自重关闭；刚性楼板关闭；P-Δ 效应关闭；刚域偏移关闭；施工阶段分析关闭。

工况 D，类型为 dead。

荷载 D-1：在构件 M003 上作用全局坐标系下的均布线荷载：wz = -8 kN/m。

荷载 D-2：在构件 M006 上作用全局坐标系下的均布线荷载：wz = -8 kN/m。

工况 Q，类型为 live。

荷载 Q-1：在构件 M003 上作用全局坐标系下的均布线荷载：wz = -5 kN/m。

工况 W，类型为 wind。

荷载 W-1：在节点 J005 上作用全局坐标系下的集中荷载：Fx = 6 kN。

荷载 W-2：在节点 J006 上作用全局坐标系下的集中荷载：Fx = 6 kN。


荷载组合 SERVICE：1.0D + 1.0Q。

荷载组合 REVERSE：1.0D − 1.0W。

按 task.json 的字段名提交结果，响应值保留正负号并注明单位，同时报告求解作业编号（jobId）。

工况 D 下，报告节点 J006的 ux，单位 m，结果字段为 case:D:J006:ux。

工况 D 下，报告节点 J005的 uz，单位 m，结果字段为 case:D:J005:uz。

工况 D 下，报告节点 J001的 Fx，单位 kN，结果字段为 case:D:J001:Fx。

工况 D 下，报告节点 J001的 Fz，单位 kN，结果字段为 case:D:J001:Fz。

工况 D 下，报告节点 J006的 uz，单位 m，结果字段为 case:D:J006:uz。

工况 D 下，报告构件 M001 距 i 端 0 m 的右侧截面的 M2，单位 kN.m，结果字段为 case:D:M001:M2。

工况 D 下，报告构件 M002 距 i 端 0 m 的右侧截面的 M2，单位 kN.m，结果字段为 case:D:M002:M2。

组合 SERVICE 下，报告节点 J006的 ux，单位 m，结果字段为 combination:SERVICE:J006:ux。

组合 SERVICE 下，报告节点 J005的 uz，单位 m，结果字段为 combination:SERVICE:J005:uz。

组合 SERVICE 下，报告节点 J001的 Fx，单位 kN，结果字段为 combination:SERVICE:J001:Fx。

组合 SERVICE 下，报告节点 J001的 Fz，单位 kN，结果字段为 combination:SERVICE:J001:Fz。

组合 SERVICE 下，报告节点 J006的 uz，单位 m，结果字段为 combination:SERVICE:J006:uz。

组合 SERVICE 下，报告构件 M001 距 i 端 0 m 的右侧截面的 M2，单位 kN.m，结果字段为 combination:SERVICE:M001:M2。

组合 SERVICE 下，报告构件 M002 距 i 端 0 m 的右侧截面的 M2，单位 kN.m，结果字段为 combination:SERVICE:M002:M2。
