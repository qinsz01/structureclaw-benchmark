采用 SI 单位制。全局 Z 轴向上，X、Y 轴为水平方向；图中长度和标高的单位为 m。尺寸链起点处注明全局坐标，视图的固定坐标见图名；同编号节点在各投影中相互对应。按空间结构分析。

图中实心点为节点，交叉处没有节点标记时不相连。杆件编号旁的引线指向该杆件，箭头由 i 端指向 j 端；空心圆表示相应杆端铰接。固定端、固定铰和滑动铰均按通常的支座符号绘制。梁柱节点未注明释放时为刚接；truss、brace 构件只传轴力，可受拉也可受压。

构件 M001、M002、M003、M004、M005、M006、M007、M008、M009 为桁架杆（truss），采用材料 S、截面 A，截面转角为 0°。

节点 J004、J005、J006 另约束 rx、ry、rz，其余自由度按上述约定处理。

材料 S：Explicit elastic steel，类型为 steel；弹性模量 E（MPa） = 206000；剪切模量 G（MPa） = 79230.7692308；泊松比 ν = 0.3；密度 ρ（kg/m³） = 7850。

截面 A：形状 = rectangular；B（mm） = 60；H（mm） = 80；A（m²） = 0.0048；Iy（m⁴） = 2.56e-06；Iz（m⁴） = 1.44e-06；J（m⁴） = 3.1101609375e-06。

构件 M001、M003、M004、M006、M007、M009 的局部参考向量为全局 [0, 0, 1]。

构件 M002、M005、M008 的局部参考向量为全局 [1, 0, 0]。

分析设置：自动自重关闭；刚性楼板关闭；P-Δ 效应关闭；刚域偏移关闭；施工阶段分析关闭。

工况 D，类型为 dead。

荷载 D-1：在节点 J004 上作用全局坐标系下的集中荷载：Fz = -12 kN。

荷载 D-2：在节点 J005 上作用全局坐标系下的集中荷载：Fz = -12 kN。

荷载 D-3：在节点 J006 上作用全局坐标系下的集中荷载：Fz = -12 kN。

工况 Q，类型为 live。

荷载 Q-1：在节点 J005 上作用全局坐标系下的集中荷载：Fz = -7 kN。

工况 W，类型为 wind。

荷载 W-1：在节点 J006 上作用全局坐标系下的集中荷载：Fx = 8 kN，Fy = 5 kN。


荷载组合 SERVICE：1.0D + 1.0Q。

荷载组合 REVERSE：1.0D − 1.0W。

按 task.json 的字段名提交结果，响应值保留正负号并注明单位，同时报告求解作业编号（jobId）。

工况 D 下，报告节点 J005的 ux，单位 m，结果字段为 case:D:J005:ux。

工况 D 下，报告节点 J006的 uz，单位 m，结果字段为 case:D:J006:uz。

工况 D 下，报告节点 J001的 Fx，单位 kN，结果字段为 case:D:J001:Fx。

工况 D 下，报告节点 J001的 Fz，单位 kN，结果字段为 case:D:J001:Fz。

工况 D 下，报告节点 J005的 uz，单位 m，结果字段为 case:D:J005:uz。

工况 D 下，报告节点 J005的 uy，单位 m，结果字段为 case:D:J005:uy。

工况 D 下，报告节点 J001的 Fy，单位 kN，结果字段为 case:D:J001:Fy。

工况 D 下，报告构件 M001 距 i 端 0 m 的右侧截面的 N，单位 kN，结果字段为 case:D:M001:N。

工况 D 下，报告构件 M002 距 i 端 0 m 的右侧截面的 N，单位 kN，结果字段为 case:D:M002:N。

组合 SERVICE 下，报告节点 J005的 ux，单位 m，结果字段为 combination:SERVICE:J005:ux。

组合 SERVICE 下，报告节点 J006的 uz，单位 m，结果字段为 combination:SERVICE:J006:uz。

组合 SERVICE 下，报告节点 J001的 Fx，单位 kN，结果字段为 combination:SERVICE:J001:Fx。

组合 SERVICE 下，报告节点 J001的 Fz，单位 kN，结果字段为 combination:SERVICE:J001:Fz。

组合 SERVICE 下，报告节点 J005的 uz，单位 m，结果字段为 combination:SERVICE:J005:uz。

组合 SERVICE 下，报告节点 J005的 uy，单位 m，结果字段为 combination:SERVICE:J005:uy。

组合 SERVICE 下，报告节点 J001的 Fy，单位 kN，结果字段为 combination:SERVICE:J001:Fy。

组合 SERVICE 下，报告构件 M001 距 i 端 0 m 的右侧截面的 N，单位 kN，结果字段为 combination:SERVICE:M001:N。

组合 SERVICE 下，报告构件 M002 距 i 端 0 m 的右侧截面的 N，单位 kN，结果字段为 combination:SERVICE:M002:N。
