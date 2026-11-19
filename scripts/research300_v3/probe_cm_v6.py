"""Author public C/M packets in a new NAS experiment directory only."""
from copy import deepcopy
import argparse
import csv
import io
import json
from pathlib import Path
import re
import shutil
from .probe_v6 import read,sha,verify_source,issued_attachments
from .design_v6 import prepare,concrete,primary_beam_spans
from .drawings_v6 import Sheets
from .baseline_public_v5 import public_scopes


def csv_file(path,headings,rows):
    out=io.StringIO();w=csv.writer(out,lineterminator='\n');w.writerow(headings);w.writerows(rows)
    path.write_text(out.getvalue())


def validate_c_equipment(folder,ref):
    rows=list(csv.DictReader((Path(folder)/'equipment.csv').read_text().splitlines()))
    action=ref['loadRules']['equipmentAction']
    if len(rows)!=1 or rows[0].get('Action case')!='W':
        raise ValueError('C equipment action must explicitly belong to W')
    if float(rows[0]['X (m)'])!=action['positionX'] or float(rows[0]['Fx (kN)'])!=action['fxKN']:
        raise ValueError('C equipment schedule differs from the issued action')


def validate_equipment_path(folder,language):
    clause=('nearest primary interface joints on either side' if language=='en' else
            '两侧最近的主体接口节点')
    for name in ('engineering-brief.md','user-message.txt'):
        if clause not in (Path(folder)/name).read_text():
            raise ValueError('C/M equipment resultant must explicitly act on primary interface joints')


def strength_choice(language):
    return ('For normal-stress and stability checks, conservatively use the design strength for the thickest plate in the section. Shear design strength follows the plate carrying that shear: web for strong-axis shear and flanges for weak-axis shear.'
            if language=='en' else
            '正应力及稳定验算保守采用截面最厚板对应的设计强度；受剪设计强度按实际受剪板厚确定，强轴剪力用腹板、弱轴剪力用翼缘。')


def report_example(ref,language):
    rigid=ref['integration']=='rigid'
    scope='combinedSelections' if rigid else 'upperSelections'
    roles={'combined':['COMBINED_JOB_ID']} if rigid else {'upper':['UPPER_JOB_ID'],'primary':['PRIMARY_JOB_ID']}
    row=dict(upperSupport='PUBLIC_UPPER_MARK',primaryJoint='PUBLIC_PRIMARY_MARK',**({'ux':0,'uz':0} if rigid else {'fx':0,'fz':0}))
    example=dict(design={g:'ISSUED_OPTION_'+g for g in ['G0','G1','G2','G3']},feasible=True,cost=dict(value=0,unit='CNY'),jobIdsByModel=roles,
                 transfers=[dict(selection=dict(kind='combination' if rigid else 'case',id='ISSUED_SELECTION_ID'),values=[row])])
    if language=='en':
        text=f'\n`transfers` is one JSON array, without nested model-role keys. Include exactly one block for each entry of task.json requirements.{scope}, and exactly one values row for each issued interface. '
        text+=('The reported ux/uz are the compatible global translations at the primary interface joint. ' if rigid else
               'The reported fx/fz are global support reactions exerted by the support on the upper structure; positive components follow the positive global axes. Primary-combination evidence belongs in jobIdsByModel and does not add transfers blocks. ')
        text+='This complete JSON example illustrates one block and one interface only: replace every identifier and zero placeholder, and include all required jobs, blocks and interfaces.\n\n'
    else:
        text=f'\ntransfers 必须为一个 JSON 数组，不嵌套结构角色键。逐 task.json requirements.{scope} 条目恰报一个块，每块 values 对每个题给接口恰报一行。'
        text+=('ux、uz 为主体接口节点相容的全局平移。' if rigid else
               'fx、fz 为支座对上部结构施加的全局支座反力，正号沿全局坐标正向。主体组合证据列入 jobIdsByModel，不增加 transfers 块。')
        text+='下列完整 JSON 仅示范一个块及一个接口；须替换所有标识及零占位值，并补齐全部规定作业、块和接口。\n\n'
    return text+'```json\n'+json.dumps(example,ensure_ascii=False,indent=2)+'\n```\n'


def validate_cm_contract(folder,ref,language):
    if report_example(ref,language) not in (Path(folder)/'tool-contract.md').read_text():
        raise ValueError('C/M requires the explicit transfer array, selection scope and force convention')


def contract(ref,language):
    en=language=='en';primitive='/'.join(ref['primitiveCases'])
    if en:
        return f'''# Solver and reporting contract

Use StructureModelV2 schema 2.2.0. Coordinates are m, forces kN, moments kN.m, E/G MPa, density kg/m³, shape dimensions mm, A m² and I/J m⁴. Restraint order is ux, uy, uz, rx, ry, rz. Internal IDs may differ; interface reports use the public marks.

The runner supplies TOOLS, SESSION and SCRATCH. A static request contains your complete model and one selection:

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```
```json
{{"model":{{}},"analysis":"static","selection":{{"kind":"case","id":"D"}}}}
```

Each reply contains ok, jobId and state. Only the returned jobId identifies protected evidence. Static results are in state.analysisResult.results["case:ID" or "combination:ID"].data. Global displacements and reactions use lowercase component names. Member section actions N, V2, V3, T, M2, M3 are signed; N is positive in tension. An i cut is 0/right and a j cut is full length/left. Raw end resisting vectors use a different face convention.

Write answer.json with design (exactly G0, G1, G2, G3), feasible, cost {{value,unit:"CNY"}}, jobIdsByModel and transfers. Report cost to the nearest cent or at least eight significant digits. Every jobIdsByModel value is an array of returned jobId strings. Use exactly the roles and selections listed in task.json requirements; omit unused search jobs and duplicate or extraneous selections. Full enumeration and a utilization report are not required.

For one-way native evidence, include upper {primitive} cases and all required primary combinations in jobIdsByModel. Interface transfers cover only the upper cases; report one unique {{upperSupport,primaryJoint,fx,fz}} row per issued interface, in kN, using support-on-upper reactions. For a rigid assembly, use only combined; report {{upperSupport,primaryJoint,ux,uz}} in m for each required combination. Each block has selection {{kind,id}} and a values array. Preserve the signs and at least eight significant digits.

The selected physical design is checked using the stated reference calculations. A pass requires feasibility and cost no greater than 1.03 times the exact optimum. Extra explanatory text does not replace the JSON or actual native execution. No feedback or corrections are provided during the run.
'''+report_example(ref,language)
    return f'''# 求解与交付约定

采用 StructureModelV2 schema 2.2.0：坐标 m、力 kN、弯矩 kN.m、E/G 为 MPa、密度 kg/m³、截面尺寸 mm、A 为 m²、I/J 为 m⁴；约束顺序 ux、uy、uz、rx、ry、rz。模型内部编号可不同，接口报告采用公开编号。

试跑程序提供 TOOLS、SESSION、SCRATCH。每份静力请求包含完整模型和一个选择：

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```
```json
{{"model":{{}},"analysis":"static","selection":{{"kind":"case","id":"D"}}}}
```

回执包含 ok、jobId、state；保护证据只认实际返回的 jobId。静力结果位于 state.analysisResult.results["case:ID" 或 "combination:ID"].data。全局位移和反力采用小写分量名。杆件截面力 N、V2、V3、T、M2、M3 保留符号，N 以拉为正；i 端截面为 0/right，j 端为全杆长/left。原始杆端抵抗力向量的截面面向约定不同。

将 answer.json 写成包含 design（恰有 G0、G1、G2、G3）、feasible、cost {{value,unit:"CNY"}}、jobIdsByModel、transfers 的对象。造价保留到分或至少八位有效数字。jobIdsByModel 每个值为实际返回 jobId 的字符串数组；结构角色和分析选择恰为 task.json requirements 所列，省略搜索中未采用的作业、重复和额外选择。不要求提交全枚举或利用率报告。

单向传力时，jobIdsByModel 列上部 {primitive} 基本工况及全部规定主体组合证据；接口 transfers 只覆盖上部基本工况，逐接口报告唯一的 {{upperSupport,primaryJoint,fx,fz}}，单位 kN，采用支座对上部结构的反力。刚接整体只使用 combined，逐规定组合报告 {{upperSupport,primaryJoint,ux,uz}}，单位 m。每块含 selection {{kind,id}} 及 values 数组。所有有符号量保留符号及至少八位有效数字。

所选物理方案按题定参考验算核查；通过要求为方案可行，且造价不超过精确最优值的 1.03 倍。说明文字不能代替 JSON 或真实原生求解。试跑中不反馈、不纠错。
'''+report_example(ref,language)


def conditions(ref,language):
    en=language=='en';mixed=concrete(ref);m=ref['probeVariant']=='M'
    if en:
        text='''Use GB 55001-2021, GB 55002-2021, GB 50009-2012, GB 50011-2010 (2016 edition), GB 50017-2017, and the issued subset of GB/T 11263-2017. Safety grade II; 50-year life. Use linear elastic gross sections, small displacements, no automatic gravity, P-delta, rigid offsets or construction stages. Loading surfaces add no stiffness. Retain every original joint, connection, support and member rotation. Steel is Q235. Explicit catalogue A/I/J govern the analysis; circular root fillets are included in A and I, and the issued J is the thin-wall value without a fillet correction. Plastic section reserve is not used.

Members use a right-handed local system, axis 1 from i to j and unrotated axis 2 along global Y. B is along local 2 and H along local 3; member rotation turns these axes about i-to-j. All original out-of-plane restraints persist. Each original numbered member is a checking segment. The prescribed effective lengths about both section axes and lateral fork spacing are its original end-to-end length. Loads act at member centroids. Use the conservative uniform maximum-moment envelope with beta_m = beta_t = beta_b = 1, symmetric-section eta = 1, full unperforated sections, and adequate external bearing stiffeners/connections. Check elastic normal strength, shear strength, compression/bending member stability and local plate eligibility. Use GB 50017 Table 7.2.1-1 (including note 1 for Q235) and Tables D.0.1/D.0.2/D.0.3; round reduced slenderness upward to the next integer printed row. This exercise permits only the transcribed a/b/c domain (up to 249/250/250 respectively) and S1–S4 plates for bending/beam-column members. Axial compression bars instead use the applicable 7.3 width/thickness limits. No postbuckling/effective-width resistance is used. Beam LTB uses C.0.1 and its C.0.1-7 correction. Include interior force/stress extrema. For local plate eligibility, use the conservative compression-force and absolute biaxial-moment envelope without beneficial axial-tension credit.

The issued upper spans are main load-bearing beams and have continuous relative vertical-deflection limits L/400 for characteristic action combinations and L/500 for Q alone. The reference chord interpolates the displaced span ends at the orthogonal projection of each original position; initial camber is excluded. The original nodal checking scopes also persist with the current limits. Steel frame story drift uses wind standard value alone (both signs), as in GB 50017 B.2; nonframe lateral movement retains the issued reference-displacement scope. Member self-weight belongs to D, with g = 9.80665 m/s²; beam/column gravity is distributed and axial-bar gravity is split equally between ends. Panel D follows thickness, unit weight and finishes. Two-way panels use 45-degree tributaries to the listed edge, with the other three edges externally supported. Strip gravity/live load acts downward per horizontal projected area. The equipment resultant acts at its listed original X and transfers by the lever rule through the nearest primary interface joints on either side.

Choose one issued option independently for each original group. G0/G1/G2 select the three upper spans; G3 selects the original primary group, preserving its nominal section families. Minimize cost = steel mass × 5 CNY/kg + concrete volume × 600 CNY/m³. Only the modeled structural members enter this objective. All steel groups use the same 64-row catalogue; each concrete-primary option specifies all used original section families. Geometry is unchanged by a section choice.
'''
        text+='\nFor the 6.1.5 reduced-stress check, adopt the conservative coincident envelope of extreme-fiber normal stress and maximum elastic shear components at each section (no local bearing stress). The primary steel beam chains between columns or vertical bearings also use continuous L/400 characteristic and L/500 Q-only relative deflection. Intermediate mesh joints are not bearings.\n'
        if m:
            text+='''
For the original primary steel nodal scopes, adopt the project limits L/400 characteristic and L/500 Q-only for relative vertical movement, 1/250 for column story drift, and L/250 for nonframe relative lateral movement. The reference length and checking scopes are in the sheets.

All loaded floor areas are ordinary offices, without live-load area/story reductions. Determine the minimum office characteristic live load and combination-value coefficient from the code. Q and D are each fully correlated actions. Only the rigid independent solid screen wall shown in the wind-condition sheet is exposed; adopt GB 50009 Table 8.3.1 item 34, terrain B, flat terrain, no adjacent-building interference, wind dynamic factor 1.0 and linear interpolation in printed Table 8.2.1. Uniform equivalent pressure is evaluated at the wall top, the maximum upper-joint elevation above the issued ground datum. Its external bearings transmit only a horizontal resultant, with no couple, to this substructure. Consider both wind signs; other surfaces have no W action. Determine the action combinations and factors from the stated limit state. Use the minimum adverse and maximum favorable factors permitted by GB 55001; no frequent or quasi-permanent displacement check is requested.

Combination names identify evidence only: U0/U1 are favorable/adverse D factors, S is a characteristic combination, Q/W identify the leading variable action, p/m the wind sign, Q0 has no accompanying W, and W0p/W0m omit accompanying Q. S-Qonly is Q alone, and S-Wonlyp/S-Wonlym are the two wind-only signs. The names do not supply numeric factors.
'''
        else:
            text+='''
External D/Q/W characteristic values and the complete numeric action combinations are in the load schedules. The equipment horizontal resultant belongs to W; its listed positive Fx is along global +X. Strip W acts per actual strip area along its upward normal. Use U combinations for resistance, S combinations for nonseismic serviceability, and S-Qonly for the Q-only deflection check.
'''
        if mixed:
            text+='''
The primary remains concrete C30, E/nu/rho as originally issued, with fc = 14.3 MPa. Its options use 50 mm modular b×h dimensions. Check only the uncracked elastic frequent-earthquake story drift (GB 50011 Table 5.5.1), column axial-force ratio under seismic action combinations (Table 6.3.6, without special-confinement/core-column increases), and applicable beam/column section dimensions (6.3.1 and 6.3.5). Beam clear span is between column faces, not a numerical subdivision. Effective depth for the shear-span definition is h0 = h - 50 mm, an issued fixed dimension; take the larger of the two corresponding end |M/(Vh0)| values. A zero-shear column is not a short column; the issued feasible domain excludes shear-span ratio ≤2. No reinforcement, cracking, cracked stiffness, concrete flexural resistance or concrete deflection verification is requested.

The seismic-condition and E-action schedules describe the parent cast-in-place moment-frame building and the frequent-earthquake standard-value actions transmitted to this substructure, independent of its section choice. They are boundary data from the external whole-building analysis, not an invitation to derive a new global seismic action. Use E alone (both signs) for the elastic story-drift check. U-E0p/U-E0m and U-E1p/U-E1m identify favorable/adverse gravity with the two seismic signs. No wind accompanies the seismic combination. Action-combination factors follow GB 55001/GB 55002-2021 in priority to older coefficients; the retained 2016 clauses govern the specified grade/drift/section provisions. No beneficial seismic resistance increase is used for steel (conservative gamma_RE = 1.0). The height boundary in Table 6.1.2 is taken literally; do not apply its discretionary boundary adjustment or a site-class reduction. For C the numeric seismic grade, limits and combinations are supplied; for M determine them from the stated building conditions and the 2016 code.
'''
        if m:
            text=text.replace('Its options use 50 mm modular b×h dimensions.','Its options use the modular b×h dimensions in the section sheets.').replace('h0 = h - 50 mm, an issued fixed dimension','h0 = h minus the fixed effective-cover offset in the seismic-condition sheet')
        return text+'\n\n'+strength_choice(language)+'\n'
    # This is an independent Chinese engineering brief, not a sentence-level
    # translation pipeline; Latin identifiers match the language-neutral schema.
    text='''采用 GB 55001-2021、GB 55002-2021、GB 50009-2012、GB 50011-2010（2016 年版）、GB 50017-2017 及题给 GB/T 11263-2017 截面子集。安全等级二级，使用年限 50 年。采用线弹性毛截面及小位移分析；关闭自动重力，不计 P-Δ、刚域及施工阶段。受荷面不提供刚度。原节点、连接、支座和构件转角保持不变。钢材为 Q235；目录明确给出的 A/I/J 为分析性质，A、I 计入根部圆角，J 为题定不计圆角修正的薄壁值；不利用塑性发展系数增加承载力。

构件局部轴组成右手系，1 轴由 i 指向 j，未转动的 2 轴沿全局 Y；截面 B、H 分别沿局部 2、3 轴。构件转角按绕 i 至 j 的右手规则旋转截面。原平面外约束保留；每个原编号构件为一段验算构件，题定两个截面主轴的计算长度及侧向叉形支承间距均等于原杆端间长度。荷载作用于截面形心。采用均匀最大弯矩的保守包络，βm、βt、βb 均取 1，双轴对称 H 截面的 η 取 1；采用无孔毛截面，外部支承加劲肋及连接足够。验算弹性正应力强度、受剪强度、受压及压弯构件稳定和板件宽厚比适用性。按 GB 50017 表 7.2.1-1 确定截面类别，φ 按附录 D 的 a、b、c 印刷表，并计入表 7.2.1-1 注 1 对 Q235 的星号类别规定，缩减长细比向上取整到整数档。本题验算域为 a 类不超过 249、b 和 c 类不超过 250，受弯及压弯构件板件仅允许 S1～S4；纯轴压杆按第 7.3 节适用的宽厚比限值。不使用屈曲后强度或有效宽度。梁整体稳定按 C.0.1 及 C.0.1-7 修正；内力和应力检查包括杆内极值；板件适用性采用受压轴力及双轴弯矩绝对值的保守应力包络，不计轴向拉力的有利抵减。

上部梁定为承重主梁，按全部连续位置检查相对挠度：标准组合限值 L/400，仅 Q 作用限值 L/500。按原位置在初始跨端弦线上的正交投影，在变形后两跨端之间插值得到基准；不计初始拱度。原节点检查范围同时保留，采用本版限值。钢框架层间位移角按 GB 50017 附录 B.2 采用风标准值单独作用的正负两向；非框架侧移沿用图示参考位移范围。构件自重计入 D，g = 9.80665 m/s²；梁柱沿杆均布，轴力杆两端各承担一半。板的 D 按板厚、重度和面层确定；双向板按 45° 线导荷至所列受荷边，其余三边由外部支承承担。条带的重力和活荷载按水平投影面积沿全局 -Z。设备合力按所列原 X 位置，由两侧最近的主体接口节点按杠杆原理承担。

原四组分别独立选择一档，G0、G1、G2 为上部三跨，G3 为原主体构件组，保留其中的名义截面族。目标为造价最小：钢材重量 × 5 元/kg ＋ 混凝土体积 × 600 元/m³，仅计模型中的结构构件。钢组共用 64 档标准型钢目录；混凝土主体的每档同时指定全部实际使用的原名义截面族。选截面不改变结构几何。
'''
    text+='\n第 6.1.5 条折算应力采用同一截面极纤维正应力与最大弹性剪应力各分量重合的保守包络，不另叠加局部承压。钢主体梁以柱或竖向支座之间的连续梁段验算相对挠度，标准组合 L/400、仅 Q 为 L/500；中间网格节点不作支座。\n'
    if m:
        text+='''
钢主体原节点范围采用项目限值：相对竖向位移标准组合 L/400、仅 Q 为 L/500，柱端层间位移角 1/250、非框架参考相对侧移 L/250；L 与检查范围只见图纸。

所有受荷楼面为普通办公室，不作活荷载从属面积或楼层折减。活荷载标准值及组合值系数取规范最低值；D、Q 分别为完全相关的作用。仅风条件图中的刚性独立实心挡风墙受风，体型采用 GB 50009 表 8.3.1 第 34 项，地貌 B 类、平坦、无邻近建筑干扰，风振系数取 1，高度系数按印刷表 8.2.1 线性插值。全墙采用墙顶参考高度的均布等效风压；墙顶为上部节点最高标高，高度由图给地面标高起算。墙的外部支承只向本子结构传入水平合力，不传附加力偶。考虑正负风向，其余受荷面遮蔽，无 W。各极限状态的作用组合及系数按规范确定；GB 55001 不利系数取允许下限、有利系数取允许上限，不另验算频遇或准永久位移。

组合名仅为证据标识：U0、U1 分别表示 D 有利、不利，S 为标准组合，Q、W 为主导可变作用，p、m 为风向，Q0 无伴随风，W0p、W0m 无伴随 Q；S-Qonly 为仅 Q，S-Wonlyp、S-Wonlym 为仅风的正负两向。名称不提供数值系数。
'''
    else:
        text+='''
外加 D、Q、W 标准值和完整数值组合见荷载表。设备水平合力归入 W，表列正 Fx 沿全局 +X。条带 W 按实际条带面积沿向上法线；承载力用 U 组合，非地震使用性用 S 组合，仅 Q 挠度用 S-Qonly。
'''
    if mixed:
        text+='''
主体保留 C30 混凝土，E、ν、ρ 为原给值，fc = 14.3 MPa；截面按 50 mm 模数选 b×h。主体只验算 GB 50011 表 5.5.1 的弹性多遇地震层间位移角、表 6.3.6 的地震作用组合柱轴压比及第 6.3.1、6.3.5 条适用的截面构造尺寸，不采用特殊约束箍筋或芯柱的轴压比提高值。梁净跨为两柱表面间距，不是数值细分段长度。剪跨比的有效高度采用题定 h0 = h - 50 mm，以两端各自对应的 |M/(Vh0)| 取较大值；零剪力柱不作短柱处理。本题可行域排除剪跨比不大于 2 的柱。不进行配筋、裂缝、开裂刚度、混凝土抗弯承载力或混凝土挠度验算。

抗震条件图和 E 节点力表给出所属现浇框架房屋条件及其多遇地震标准作用，均为外部整体分析传入的边界资料，不随本子结构截面变化，不另要求推导整体地震作用。弹性层间位移角采用仅 E 的正、负作用；U-E0p、U-E0m 和 U-E1p、U-E1m 分别为重力有利、不利的正负地震承载力组合。作用组合分项系数优先采用 GB 55001、GB 55002-2021；题定的抗震等级、位移与截面条款采用 GB 50011 的 2016 年版。不利用钢构件抗震承载力调整的有利提高，统一保守取 γRE = 1.0。表 6.1.2 高度分界按题给高度直接采用，不作注中边界酌定或场地降级。C 直接给出抗震等级、限值及数值组合；M 由候选按所属房屋条件和 2016 年版规范确定。
'''
    if m:
        text=text.replace('截面按 50 mm 模数选 b×h','截面按截面图所列模数选 b×h').replace('h0 = h - 50 mm','h0 = h 减抗震条件图给定的有效保护层偏移量')
    return text+'\n\n'+strength_choice(language)+'\n'


def schedules(ref,folder,original_public,language):
    """Inputs are explicit facts; no response, optimum or feasibility is issued."""
    folder.mkdir(parents=True,exist_ok=True)
    steel=ref['designCatalogues']['G0']
    csv_file(folder/'steel-dimensions.csv',['Option','H (mm)','B (mm)','tw (mm)','tf (mm)','r (mm)'],
             [[o['id'],*[o['shape'][k] for k in ('H','B','tw','tf','r')]] for o in steel])
    csv_file(folder/'steel-properties.csv',['Option','A (m2)','Iy (m4)','Iz (m4)','J (m4)'],
             [[o['id'],*[format(o['properties'][k],'.12g') for k in ('A','Iy','Iz','J')]] for o in steel])
    csv_file(folder/'design-groups.csv',['Group','Role','Members','Nominal sections','Catalogue'],
             [[g['id'],g['model'],' '.join(g['members']),' '.join(g['sectionFamilies']),
               'concrete-options' if g['id']=='G3' and concrete(ref) else 'steel'] for g in ref['designGroups']])
    if concrete(ref):
        rows=[]
        for o in ref['designCatalogues']['G3']:
            for sid,section in o['sections'].items():rows.append([o['id'],sid,section['shape']['B'],section['shape']['H']])
        csv_file(folder/'concrete-options.csv',['Option','Nominal section','b (mm)','h (mm)'],rows)
        c=ref['concreteConditions']
        rows=[[k,v] for k,v in c.items() if k not in ('seismicGrade',)]
        if ref['probeVariant']=='C':
            rows.extend([['seismicGrade',c['seismicGrade']],['elasticStoryDriftLimit',1/550],['seismicColumnAxialRatioLimit',{1:.65,2:.75,3:.85,4:.90}[c['seismicGrade']]]])
        csv_file(folder/'seismic-conditions.csv',['Condition','Value'],rows)
        csv_file(folder/'seismic-actions.csv',['Primary joint','E Fx (kN)'],
                 [[a['load']['node'],format(a['load']['fx'],'.12g')] for a in ref['extraPrimaryActions']])
    for name in ('interfaces','panels','load-zones'):
        source=original_public/(name+'.csv')
        if not source.exists():continue
        rows=list(csv.reader(source.read_text().splitlines()))
        if ref['probeVariant']=='M' and name=='load-zones':
            keep=[i for i,k in enumerate(rows[0]) if not (re.match(r'^[QW](?:\s|$)',k))]
            rows=[[row[i] for i in keep] for row in rows]
        csv_file(folder/(name+'.csv'),rows[0],rows[1:])
    if not concrete(ref):
        csv_file(folder/'primary-beam-spans.csv',['Scope','Ends','Members'],
                 [[s['id'],' '.join(s['ends']),' '.join(s['members'])] for s in primary_beam_spans(ref['primaryTemplate'])])
    a=ref['loadRules']['equipmentAction']
    if ref['probeVariant']=='M':
        c=ref['codeConditions']
        csv_file(folder/'wind-conditions.csv',['Condition','Value','Unit'],[
            ['equipment X',a['positionX'],'m'],['wall area',c['wallAreaM2'],'m2'],
            ['ground Z',c['groundZ'],'m'],['basic wind pressure',c['basicWindPressureKNPerM2'],'kN/m2']])
    else:
        csv_file(folder/'equipment.csv',['Action case','X (m)','Fx (kN)'],[['W',a['positionX'],a['fxKN']]])
        csv_file(folder/'combinations.csv',['Selection','D','Q','W','E','Limit state'],
                 [[c['id'],*[c['factors'].get(k,0.) for k in ('D','Q','W','E')],c['limitState']] for c in ref['codeValues']['combinationRecords']])


def render_m(folder,ref,tables):
    s=Sheets(folder)
    for role in ('primary','upper'):s.elevation(role,ref[role+'Template'],ref['designGroups'])
    s.plan(ref['upperTemplate'],ref['loadSource'])
    for table in sorted(tables.glob('*.csv')):
        if table.stem=='design-groups':
            # Detailed membership already appears, one member per row, in the
            # original construction member schedule; avoid an unprintable list.
            s.table('design-groups','DESIGN GROUPS',['Group','Role','Catalogue'],
                    [[g['id'],g['model'],'RC' if g['id']=='G3' and concrete(ref) else 'Steel'] for g in ref['designGroups']])
            continue
        rows=list(csv.reader(table.read_text().splitlines()))
        s.table(table.stem,table.stem.replace('-',' ').upper(),rows[0],rows[1:])
    # The original checking scopes are diagram facts, too.
    from .drawings_v6 import number
    rows=[]
    for key,spec in ref['metricSpecifications'].items():
        if spec['kind']=='relative-deflection':
            rows.extend([key,x['id'],' '.join(x['ends']),' '.join(x['points'])] for x in spec['spans'])
        elif spec['kind']=='interstory-drift':rows.extend([key,x['id'],' '.join(x['ends']),''] for x in spec['pairs'])
        elif spec['kind']=='reference-displacement':
            rows.append([key,'primary-reference',' '.join(spec['referenceNodes']),'L='+number(spec['referenceLengthM'])+' m'])
            rows.extend([key,'checking joint',nid,''] for nid in spec['nodes'])
    s.table('checking-scopes','CHECKING SCOPES',['Metric','Scope','Ends / joint','Original check joints'],rows)
    for role in ('primary','upper'):
        s.table(role+'-materials',role.upper()+' MATERIALS',['Material','Type','E (MPa)','nu','rho (kg/m3)'],
                [[m['id'],m['type'],m['E'],m['nu'],m['rho']] for m in ref[role+'Template']['materials']])
    return s.labels


def build(source,sample,output,variant):
    source,output=Path(source),Path(output);verify_source(source,sample)
    assert not output.exists();output.mkdir(parents=True)
    cases=[];reviews=[]
    for original in read(source/'catalogue.json')['cases']:
        if original['id'] not in sample['caseIds']:continue
        case=deepcopy(original);case.update(id=original['id']+'-'+variant,baseCaseId=original['id'],probeVariant=variant,rounds=1)
        turn=deepcopy(original['turns'][0]);turn.update(public=f'cases/{case["id"]}/public/t1',private=f'cases/{case["id"]}/private/t1.json');case['turns']=[turn]
        ref=prepare(read(source/original['turns'][0]['private']),variant)
        public=output/turn['public'];original_public=source/original['turns'][0]['public']
        tables=output/'authoring-tables'/case['id'];schedules(ref,tables,original_public,case['language'])
        if variant=='C':
            shutil.copytree(original_public,public)
            for p in (public/'design-options.csv',public/'terminology.md'):p.unlink(missing_ok=True)
            for p in tables.glob('*.csv'):shutil.copyfile(p,public/p.name)
            validate_c_equipment(public,ref)
            brief=(original_public/'engineering-brief.md').read_text();marker='## Engineering conditions' if case['language']=='en' else '## 工程条件'
            geometry=brief.split(marker)[0]
            geometry=re.sub(r'(?m)^.*(?:为矩形，宽 × 高为|are rectangular|is rectangular).*$','',geometry)
            message=geometry+'\n\n'+conditions(ref,case['language'])
        else:
            public.mkdir(parents=True)
            inventory=render_m(public,ref,tables)
            message=('All geometry, section options, supports and applied action values are issued in the construction sheets; marked dimensions govern.\n\n' if case['language']=='en' else
                     '几何、截面选项、支座及作用数值只见所附施工图，以标注尺寸为准。\n\n')+conditions(ref,case['language'])
            reviews.append(dict(caseId=case['id'],images=inventory,actualVisualReviewComplete=False))
        if case['language']=='en':
            message+='\nThe upper system transfers force one way; primary deformation does not feed back.\n' if ref['integration']=='one-way' else '\nThe interface pairs are rigid: translations and rotations are compatible. Only primary ground restraints apply; upper bearing marks describe the detached arrangement.\n'
        else:
            message+='\n上部向主体单向传力，主体变形不反馈上部。\n' if ref['integration']=='one-way' else '\n接口两节点刚接，平移及转角相容；整体只采用主体对地约束，上部支座图表示脱离主体时的支承构造。\n'
        message+='\n'+('The original substructure and source are retained; additional actions and design checks are authored benchmark conditions.' if case['language']=='en' else '保留原子结构及来源，新增作用和设计条件由本题作者设定。')
        (public/'engineering-brief.md').write_text(message+'\n');(public/'tool-contract.md').write_text(contract(ref,case['language']))
        validate_cm_contract(public,ref,case['language'])
        task=read(original_public/'task.json');task.update(caseId=case['id'],baseCaseId=original['id'],variant=variant,
            requirements=ref['requirements'],report=['design','feasible','cost','jobIdsByModel','transfers'])
        task.pop('metricScopes',None);task.pop('constraints',None)
        if variant=='C':task['metricScopes']=public_scopes(ref['metricSpecifications']);task['constraints']=ref['constraints']
        task['attachments']=issued_attachments(public)
        (public/'task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2)+'\n')
        (public/'user-message.txt').write_text(message+'\n\n'+(public/'tool-contract.md').read_text()+'\n\n'+json.dumps(task,ensure_ascii=False,indent=2)+'\n')
        validate_equipment_path(public,case['language'])
        private=output/turn['private'];private.parent.mkdir(parents=True);private.write_text(json.dumps(ref,ensure_ascii=False,separators=(',',':'))+'\n')
        cases.append(case)
    files=[dict(path=p.relative_to(output).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted((output/'cases').rglob('*')) if p.is_file()]
    manifest=dict(schemaVersion=3,edition='v3-v6-l4-probe-'+variant+'-public-draft',cases=cases,files=files,
                  sutCommit='807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',formalComparisonScore=False,
                  plannedTurns=12,optimizationPending=True)
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return dict(cases=len(cases),images=sum(len(r['images']) for r in reviews),reviews=reviews)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('sample','output','review'):parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--variant',choices=['C','M'],required=True);args=parser.parse_args();sample=read(args.sample)
    result=build(sample['source'],sample,args.output,args.variant)
    with args.review.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='reviews'}))
