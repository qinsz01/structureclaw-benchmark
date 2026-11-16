# 评分 v3.4.1：按物理内容比对

适用于 **v3-v2 及以后的自然语言题库**；正式跑分选用 `evaluate-v34.cjs`。v3.3 及以前入口、题库、原始答案和原生输入输出保持原样。结果读取、符号、极值、监测对象、证据门槛、数值结果容差均沿用 v3.3；输入坐标 1e-8 m、性质与荷载相对容差 1e-6 保持不变。

| 规则 | 出处与边界 |
| --- | --- |
| id 通过几何/连接映射；name、description、purpose、group 等标签不计分 | 原物理匹配器；固定 SUT **db3c0b1** 的 `analysis/runtime/opensees_shared/model.py` 读取显式 E/ν/G 和截面性质，不读材料类别。PKPM/YJK 的材料类别、牌号及截面选择仍比较；YJK `yjk_native_materials.normalize_material` 的 name→grade 推断保留。 |
| 缺省 G=E/[2(1+ν)]；显式 G 与 E/ν 矛盾拒绝 | 同版本 `opensees_shared/model.py:55–65`；YJK `yjk_native_materials.py:225`。E、ν 严格比较；有效 G 不用字符串写法判断。 |
| custom/rectangular 等截面标签可不同，A/Iy/Iz/J、方向保留；两侧有尺寸仍比较尺寸 | OpenSees `model.py:135–155`。商业适配器实际使用的截面类别和剪切性质保留。有效审计注释沿用 `audit-metadata-v32.cjs` 的内容验证，并覆盖二维及轴力截面；扩展中以 note/purpose/description/label/source 结尾的纯文字说明不计分，数值或未知扩展保留。 |
| PKPM 无几何的完整数值截面中，general/custom 为同义名称 | 固定 SUT `analysis/runtime/native_model_contract.py:127–158` 明确将两者交给同一数值截面编译器，`pkpm-static/__tests__/test_native_numeric_sections.py:32` 同时验收两种名称。仅限无 shape、标准截面名、尺寸覆盖或非空 extra，且显式 A/Iy/Iz/J 为正的数值截面；剪切面积、数值、几何及未知类型仍严格比较。 |
| consideration_torsion 缺省 true；design_params 缺省 {}；空 extra 等价于缺省；节点质量 0 等价于缺省 | `structure_protocol/structure_model_v2.py` 的 AnalysisControlV2、NodeV2、各实体 extra；OpenSees `model.py` 初始化节点质量为 0。固定线弹性 OpenSees 路径不读取 consideration_torsion/design_params，故它们不参与比较；商业引擎保留非默认/非空值，其他有效控制仍严格。荷载工况同时声明 kind/type 时，仅 permanent/dead、variable/live 等一致别名可合并，矛盾仍拒绝（固定适配器读取 type）。 |
| OpenSees self_weight、p_delta、rigid_floor、rigid_offsets、construction_stage 缺省 false；标准重力 9.80665 / -z 与缺省等价 | `model.py:_control_evidence` 的 legacy-engine-default；原 v3.1 的重力默认规则。其他未知控制不推断。 |
| modal_count 可与 parameters.numModes 重复，但必须一致；有效模态数必须等于题目 | 动态入口以执行参数为准，模型 modal_count 不另行控制该调用。其他动态参数及输出由原结果比较器检查。 |
| 二维/三维在闭合 XZ 域可互换；无作用的楼层表可作分组 | 沿用 `closedPlanarDomain` / `liftPlanar`，保留实际局部轴和所有有效约束；二维细分点的 uy/rx/rz 隐含约束沿用 v3.3 规则，仍禁止新增有效支承或质量；OpenSees 楼层无荷载、质量、楼板约束、施工作用时，删除纯几何分组。is_basement=false、空 extra、零楼面荷载采用 schema 默认；未知楼层属性保留。非平面模型不能改成二维。 |
| 单位声明的常见别名可不同，数值仍按字段的规范单位比较 | `structure_model_v2.py` 文件头：坐标 m、力 kN、E/G MPa、密度 kg/m³；缺省 SI，并支持 SI、kN-m、N-mm 声明。这里不换算数值；实际执行必须先取得封存原生成功证据。坐标、荷载缩放仍失败。 |
| OpenSees 关闭自重，且静力或质量来自显式节点时不比 ρ | `opensees_shared/model.py` 静力构建不赋密度质量；`mass.py` 区分 nodal/density。自重、密度质量和 PKPM/YJK 的必需密度仍严格比较。 |

验证：`node --test scripts/research300_v3/test_{physical,evaluate}_v34.cjs`；每条规则有等价正例和物理改动反例，包含 E/ν/有效ρ/G、截面及宽高、节点/约束/释放/偏移、荷载/位置/组合、模态数/控制/质量。`check-corpus-v34.cjs EDITION OUTPUT` 对全部 560 轮执行自身、等价改写和固定种子的随机物理改动检查；商业引擎保留实际读取的标签，只有闭合平面模型执行二维/三维改写。

正式程序使用 `prepare_readiness_v34.py` 与 `grade_candidate_v34.cjs`，选用 `corpora/research300-v3-v4` 和 `run-configuration-v341.template.json`。新运行的评分闭包由 `code-closure-v34.cjs` 绑定，须以本版 `qualify-v34.cjs` 的真实原生作业和控制检查签发资格，再生成 source binding、readiness pin 和外部 operator pin。资格证书与具体候选运行的配置就绪状态分别核验；模板没有实际模型、采集器和运行时回执时仍会阻塞。旧资格和 pin 不能套用于新闭包。

`regrade-v34.cjs EDITION CAPTURE PIN BASELINE OUTPUT` 仅重评封存证据；保留外部 pin、原始答案哈希、原生回执及 source binding 校验。v3-v3 历史采集使用原运行的 `run_codex_corpus_v3v3.py`、`grade_codex_corpus_v3v3.cjs` 和 source-snapshot。旧入口、共享库、绑定及证据不改写。

2026-11-16 修订 v3.4.1：正式入口选 `corpora/research300-v3-v4`、`prepare_readiness_v34.py`、`grade_candidate_v34.cjs`；新运行必须重新生成 source binding、readiness pin 和外部 operator pin。旧 pin 及原始 source-snapshot 保留。12 题开发复跑使用 `run_codex_corpus_v3v4.py` / `grade_codex_corpus_v3v4.cjs`，固定 48 轮，始终为非正式诊断。

- 静力活动视图支持 `displacement`，组合系数同时作用于 ux/uy/uz/rx/ry/rz；作用节点及位移值仍通过同一物理比较器严格检查。
- 仅当执行模型省略 `unit_system` 且原杆件后处理因 units/mesh 不可读时，在只读派生视图中补 schema 默认 SI 并调用本版冻结的原生后处理副本。副本来自固定 db3c0b1 的 `backend/dist/engineering/member-response{,-query}.js`，只改模块语法；其他单位声明、原始模型、原生数组和旧评分共用库不变。只从真实保护的位移/杆端力恢复，不用私参合成响应。
- `qualify-v34.cjs` 对新运行的维护者原生作业执行全库正例及既有 mutation controls；资格签发还需覆盖审计等价、未知字段、物理严格性、采集身份、原生绑定、失败归因和逐字投递的实际契约检查。无模型 key 的步骤可独立执行，不能用旧资格或合成测试回执冒充新证书。

重现最小题面生成：`python -m scripts.research300_v3.revision_v4 --source corpora/research300-v3-v3 --output corpora/research300-v3-v4`。输出必须不存在；只重发 INT-055～066 第3轮的公开两份文本及 manifest。全量重建及两语往返另作审计；原有 catalogue 字节保留。

公开条件选取审计分为两步：先从最终 Markdown、task instruction、CSV 及 PNG 提取并封存对象集合，再读取 private 比较。PNG 只读取像素和可见文字，不重建作者 SVG，也不调用题库荷载转换或编号函数；只使用题面明示的名字和连续编号约定。光学提取依赖 Pillow、NumPy、SciPy 和 Tesseract；全部输出写到题库外的工作目录。

```sh
python -m scripts.research300_v3.optical_selection_v4 --edition EDITION --output OPTICAL
python -m scripts.research300_v3.audit_selections_v4 --edition EDITION --optical OPTICAL --public-output SPATIAL_PARSE --comparison-output SPATIAL_RESULT
python -m scripts.research300_v3.audit_explicit_v4 --edition EDITION --optical OPTICAL --public-output EXPLICIT_PARSE --comparison-output EXPLICIT_RESULT
python -m scripts.research300_v3.audit_selection_coverage_v4 --edition EDITION --public-parses SPATIAL_PARSE EXPLICIT_PARSE --output COVERAGE
```

第一项覆盖屋面/条带端点/最近/最高/两侧传力/边跨中跨/悬挑，第二项覆盖层轴、坐标范围、角边中柱、点荷载、支座、斜杆端点、排除、删除、释放及参与质量对象；覆盖清单扫描当前语法中的条件指令，遇到未解析指令报错。它不是任意自然语言理解器，也不替代全部模型属性的字面往返。比较前的公开解析文件包含所有原句、对象及输入哈希；存在覆盖清单语法以外的新措辞时必须扩展规则和负例。
