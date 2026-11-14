采用 SI 单位制，结构模型版本为 2.2.0。全局 Z 轴向上，X、Y 轴为水平方向；图中长度和标高的单位为 m。X0、Y0、Z0 为该视图尺寸链起点的全局坐标；固定的第三坐标见图名，同编号节点在各投影中相互对应。结构在 X-Z 平面内。所有节点均约束 uy、rx、rz，平面内约束按图中支座符号确定。

图中实心点为节点，交叉处没有节点标记时不相连。杆件编号旁的引线指向该杆件，箭头由 i 端指向 j 端；空心圆表示相应杆端铰接。固定端、固定铰和滑动铰均按通常的支座符号绘制。梁柱节点未注明释放时为刚接；truss、brace 构件只传轴力，可受拉也可受压。

构件 M001、M002 为梁（beam），采用材料 S、截面 B，截面转角为 0°。

材料 S：Explicit elastic steel，类型为 steel；弹性模量 E（MPa） = 206000.0；剪切模量 G（MPa） = 79230.76923076923；泊松比 ν = 0.3；密度 ρ（kg/m³） = 7850.0。

截面 C：A（m²） = 0.024；Iy（m⁴） = 0.0003；Iz（m⁴） = 0.0001；J（m⁴） = 4e-05。

截面 B：A（m²） = 0.016；Iy（m⁴） = 0.00015；Iz（m⁴） = 6e-05；J（m⁴） = 2e-05。

分析设置：自动自重关闭；刚性楼板关闭；P-Δ 效应关闭；刚域偏移关闭；施工阶段分析关闭。

工况 D，类型为 dead。

节点 J002 的支座位移为 uz = -0.006 m。

工况 Q，类型为 live。

节点 J002施加全局坐标系下的集中荷载：My = 2.0 kN·m。

工况 W，类型为 wind。

节点 J003施加全局坐标系下的集中荷载：Fx = 3.0 kN。


荷载组合 SERVICE：1×D + 1×Q。

荷载组合 REVERSE：1×D + -1×W。

按 task.json 的字段名提交结果，响应值保留正负号并注明单位，同时报告求解作业编号（jobId）。

工况 D 下，报告节点 J003的 ux，单位 m，结果字段为 case:D:J003:ux。

工况 D 下，报告节点 J003的 uz，单位 m，结果字段为 case:D:J003:uz。

工况 D 下，报告节点 J001的 Fx，单位 kN，结果字段为 case:D:J001:Fx。

工况 D 下，报告节点 J001的 Fz，单位 kN，结果字段为 case:D:J001:Fz。

工况 D 下，报告节点 J002的 uz，单位 m，结果字段为 case:D:J002:uz。

组合 SERVICE 下，报告节点 J003的 ux，单位 m，结果字段为 combination:SERVICE:J003:ux。

组合 SERVICE 下，报告节点 J003的 uz，单位 m，结果字段为 combination:SERVICE:J003:uz。

组合 SERVICE 下，报告节点 J001的 Fx，单位 kN，结果字段为 combination:SERVICE:J001:Fx。

组合 SERVICE 下，报告节点 J001的 Fz，单位 kN，结果字段为 combination:SERVICE:J001:Fz。

组合 SERVICE 下，报告节点 J002的 uz，单位 m，结果字段为 combination:SERVICE:J002:uz。
