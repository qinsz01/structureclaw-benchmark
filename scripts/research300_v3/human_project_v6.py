"""Engineering-language issue of the retained L4 structures. No solver tables.

Private authoring identities never enter the commission or drawing labels.
The controller's task descriptor is excluded from the actual issued packet.
"""
from copy import deepcopy
import argparse
import hashlib
import json
from pathlib import Path
from .design_v6 import prepare,concrete
from .member_checks_v6 import frame_grade
from .norms_v6 import mu_z,WALL_SHAPE
from .human_drawings_v6 import render

GROUP_NAMES={'G0':'GL1','G1':'GL2','G2':'GL3','G3':'ZT1'}


def human_reference(old,turn):
    old=deepcopy(old)
    # Follow-ups are owner revisions. Supersede the previous synthetic Q
    # redistribution with one explicit office use and an enlarged screen.
    for rules in (old['loadRules'],old['loadSource']['rules']):rules.pop('liveRevision',None)
    r=prepare(old,'M');r['humanReading']=True
    # GB 55001-2021 Table 4.2.2 supersedes the former office minimum.
    # Keep the older probe and all original corpus bytes unchanged.
    for rules in (r['loadRules'],r['loadSource']['rules']):
        for zone in rules['zones']:zone['Q']=2.5
    r['codeValues']['qKNPerM2']=2.5
    c=r['codeConditions'];c['wallAreaM2']=(6.,9.,9.,12.)[turn-1]
    # GB 55001-2021 4.6.5: the commission adopts the primary-structure minimum.
    wind=1.2*c['basicWindPressureKNPerM2']*c['wallAreaM2']*WALL_SHAPE*mu_z(c['referenceHeightM'])
    r['loadRules']['equipmentAction']['fxKN']=wind
    r['loadSource']['rules']['equipmentAction']['fxKN']=wind
    r['codeValues']['equipmentWindKN']=wind
    if concrete(r) and turn==4:
        cc=r['concreteConditions'];cc.update(intensity=8,basicAccelerationG=.2,
            seismicGrade=frame_grade(8,cc['buildingHeightM'],cc['largeSpanFrame']))
        for row in r['extraPrimaryActions']:row['load']['fx']*=2
    for role in ('primary','upper'):
        r[role+'Template'].setdefault('metadata',{})['humanReading']=True
    r['humanGroupNames']=GROUP_NAMES.copy()
    selections=[dict(kind='case',id=c) for c in r['primitiveCases']]
    r['requirements']={role+'Selections':deepcopy(selections) for role in
        (('combined',) if r['integration']=='rigid' else ('primary','upper'))}
    return r


def marks(ref):
    result={}
    for role in ('primary','upper'):
        counts={};rows={}
        for e in ref[role+'Template']['elements']:
            prefix='GL' if role=='upper' else {'column':'KZ','beam':'KL','truss':'ZC','brace':'ZC'}[e['type']]
            counts[prefix]=counts.get(prefix,0)+1
            if role=='upper':
                g=next(g for g in ref['designGroups'] if e['id'] in g['members']);rows[e['id']]=GROUP_NAMES[g['id']]+'.'+str(g['members'].index(e['id'])+1)
            else:rows[e['id']]=prefix+str(counts[prefix])
        result[role]=rows
    return result


def brief(case,ref,turn):
    en=case['language']=='en';rc=concrete(ref)
    if en:
        text=f'''# Structural design commission — issue {turn}

Design the supporting structure and its three-span continuous distribution girder shown in the issued drawings. The structural arrangement is adapted from “{case['title']}”. The actions and design conditions below are project assumptions for this commission.

Provide an economical feasible design. Select GL1, GL2 and GL3 independently from the H-section schedule; ZT1 denotes the primary structure. All members within each scheduled group share its section choice. Count the structural members only: steel 5 CNY/kg; concrete 600 CNY/m³. Submit the chosen sections, total cost, governing actions and principal checks, and the sclaw calculation model.

Design conditions: safety grade II; 50-year life; ordinary offices; no live-load area or storey reductions. Use GB 55001-2021, GB 55002-2021, GB 50009-2012, GB 50011-2010 (2016 edition), GB 50017-2017 and the issued GB/T 11263-2017 section schedule. Current general-code characteristic action values and factors take precedence. Use the minimum adverse and maximum favourable factors allowed by GB 55001. Permanent and live loading are each one fully correlated action.

Wind reference height is measured from the windward screen ground shown in the load drawing; the primary building stands on its separate terrace at elevation 0.000. The drawings give all setting-out, supports, connections, loading areas and screen dimensions. Only the independent solid screen is exposed to wind; terrain B, flat terrain, no neighbouring-building interference. Use the independent-wall shape and linear interpolation between the printed GB 50009 height-table entries. For this commission, treat wind pulsation as for a primary load-bearing structure and adopt the general code minimum amplification factor. Adopt uniform pressure at the screen top and consider either wind direction. Its external bearings transmit a horizontal resultant to the primary at the indicated position; use a simply supported distribution bracket whose two ends are the adjacent lettered A–D bearings bracketing the indicated resultant. Other surfaces are sheltered.

Technical measures:

- Linear elastic gross sections; include member self-weight. No second-order effects, rigid offsets or construction stages. Loading surfaces provide no stiffness.
- Q235 steel: E = 206000 MPa, Poisson ratio 0.30, density 7850 kg/m³. Use the schedule's section properties. Full unperforated sections; no plastic reserve.
- Check strength, shear, reduced stress, member stability and plate slenderness. Use maximum absolute moments, equivalent-moment factors 1.0 and H-section interaction factor 1.0. Design strength for normal stress/stability follows the thickest plate; shear strength follows the plate carrying that shear.
- Both effective-length factors are 1.0. The marked member ends have fork restraint; unbraced length is the marked member length. Bending members must fall within S1–S4; compression-only bars follow the axial-member plate rules. Stability coefficients use the next higher integer slenderness in the printed GB 50017 Appendix D tables.
- Main-girder deflection: L/400 for characteristic combinations, L/500 for live load alone; measure relative to the displaced bearings and do not deduct initial camber. Use the same limits for primary steel beams. Steel frame drift: 1/250 under wind alone; truss lateral movement: span/250. Check the whole span and all stories.
- Free-warping Saint-Venant torsion. Conservatively add its maximum shear to each transverse shear envelope for the reduced-stress check. Connections and bearing stiffeners are adequate.
'''
        if rc:
            text+='''
Concrete C30: E = 30000 MPa, Poisson ratio 0.20, density 2500 kg/m³; design compressive strength 14.3 MPa. Use elastic gross sections. The scope is elastic frequent-earthquake drift, column axial-force ratio and beam/column dimensional provisions; reinforcement, cracking and cracked stiffness are outside this commission. The drawings give the parent building's seismic conditions and imposed frequent-earthquake boundary actions, independent of section selection. Determine the seismic grade from the 2016 tables, with no discretionary height adjustment or site reduction. Use earthquake-only actions for drift and earthquake combinations for axial-force ratio; no accompanying wind or confinement credit. Steel seismic resistance adjustment factor is 1.0. Effective cover offset is 50 mm. The project excludes columns with shear-span ratio at or below 2; use the larger end ratio. Zero shear is treated as an infinite ratio.
'''
        text+='\n'+('The distribution girder is rigidly connected to the primary at the four marked bearings. Use the assembled structure and primary ground supports.' if ref['integration']=='rigid' else 'The continuous girder passes through its internal bearings; bearing A is pinned and B/C/D slide horizontally. It transfers force one way to the primary. Primary deformation does not feed back into that girder.')+'\n'
        if turn>1:text+='\nOwner revision: '+{2:'enlarge the wind screen as shown; reassess and adjust the design.',3:'retain the enlarged screen and add the permanent equipment shown; reassess and adjust the design.',4:'enlarge the screen as shown and retain the previously added permanent equipment. The seismic requirement, where applicable, is raised as shown. The current drawings define the complete current arrangement. Reassess and adjust the design.'}[turn]+'\n'
    else:
        text=f'''# 结构设计任务书（第{turn}次委托）

请完成图示主体支承结构及其三跨连续分配主梁的截面设计。结构布置由“{case['title']}”改编，本委托的荷载与设计条件另行给定。

目标为满足设计要求并降低造价。GL1、GL2、GL3 三个分配梁组各选一种型钢；ZT1 为主体构件组，按截面表统一选型。仅计结构构件：钢材5元/kg，混凝土600元/m³。提交各组选用截面、总造价、控制工况与主要验算，以及 sclaw 计算模型。

设计条件：安全等级二级，设计使用年限50年；普通办公室，不作活荷载面积及楼层折减。采用 GB 55001-2021、GB 55002-2021、GB 50009-2012、GB 50011-2010（2016年版）、GB 50017-2017 及所附 GB/T 11263-2017 型钢表。作用标准值及分项系数优先执行通用规范，不利系数取允许下限、有利系数取允许上限。恒载、活载分别作为一个完全相关作用。

主体所在场坪标高±0.000；挡风墙风高度由图示迎风地坪起算。结构定位、支座、连接、受荷范围和挡风墙尺寸见图。仅独立实心挡风墙受风，地面粗糙度B类，平坦地形，无邻楼干扰；采用独立墙体型，高度系数按GB 50009风高度表线性插值；本委托的风脉动按主要受力结构考虑，放大系数统一取通用规范下限。全墙按墙顶高度取均布等效风压，考虑两个风向。墙的外部支架只向主体传入水平合力，不传力偶；简支分配托架的两端仅支承于图示A～D字母支座中夹住该合力位置的相邻两处。其余受荷面遮蔽。

设计统一措施：

- 线弹性毛截面分析，计入构件自重；不考虑二阶效应、刚域和施工阶段。受荷面不提供刚度。
- 钢材Q235，弹性模量206000 MPa，泊松比0.30，密度7850 kg/m³；截面特性采用所附表值。无孔毛截面，不利用塑性发展。
- 验算强度、受剪、折算应力、构件稳定与板件宽厚比。弯矩取绝对值最大包络，等效弯矩系数均取1.0，H型钢相互作用系数取1.0。正应力及稳定按最厚板取设计强度，剪切按受剪板厚取值。
- 两个方向计算长度系数均取1.0；图示杆端有叉形支承，侧向无支承长度取该杆长度。受弯、压弯板件只采用S1～S4；纯轴压杆按轴压杆宽厚比规定。稳定系数按GB 50017附录D印刷表的上邻整数长细比取值。
- 主梁相对挠度：标准组合L/400，仅活载L/500，不扣除初始拱度；钢主体梁同此。风标准值单独作用下，钢框架层间位移角1/250，桁架相对侧移为跨度的1/250。检查全跨及各层。
- 采用自由翘曲的圣维南扭转；折算应力保守采用扭转最大剪应力与两向剪应力分别叠加的包络。连接及支承加劲肋足够。
'''
        if rc:
            text+='''
混凝土C30，弹性模量30000 MPa，泊松比0.20，密度2500 kg/m³，抗压设计强度14.3 MPa，采用弹性毛截面。仅验算多遇地震弹性层间位移角、柱轴压比和梁柱截面尺寸；本委托不含配筋、裂缝和开裂刚度设计。图给所属房屋抗震条件及外部整体分析传入的多遇地震标准作用，不随本子结构截面变化；按2016年版表确定抗震等级，不作高度边界酌定或场地降级。位移采用地震单独作用，轴压比采用地震组合，不伴随风、不利用特殊约束提高限值；钢构件抗震承载力调整系数取1.0。有效保护层偏移50 mm；本项目不采用剪跨比不大于2的柱，剪跨比取两端较大值，零剪按无穷大处理。
'''
        text+='\n'+('分配主梁与主体在图示四个支点刚接，按整体计算；整体对地支承采用主体支座。' if ref['integration']=='rigid' else '分配主梁简支在图示主体支点上，单向传力；主体变形不反馈上部分配梁。')+'\n'
        if turn>1:text+='\n甲方变更：'+{2:'扩大挡风墙，尺寸见本次荷载图，请复核并调整设计。',3:'保留扩大后的挡风墙，增设图示永久设备，请复核并调整设计。',4:'挡风墙扩大至本图尺寸，保留此前增设的永久设备；适用时提高图示设防要求。当前完整布置以本次图纸为准，请复核并调整设计。'}[turn]+'\n'
    if rc:
        text=text.replace('Steel frame drift: 1/250 under wind alone; truss lateral movement: span/250. Check the whole span and all stories.','').replace('风标准值单独作用下，钢框架层间位移角1/250，桁架相对侧移为跨度的1/250。检查全跨及各层。','')
    if not rc:
        lateral=ref['metricSpecifications']['primaryLateral']['kind']
        old_en='Steel frame drift: 1/250 under wind alone; truss lateral movement: span/250. Check the whole span and all stories.'
        old_zh='风标准值单独作用下，钢框架层间位移角1/250，桁架相对侧移为跨度的1/250。检查全跨及各层。'
        en_rule=('Under wind alone, each KZ column end-to-end horizontal displacement difference, in any horizontal direction, divided by its height must not exceed 1/250.'
            if lateral=='interstory-drift' else 'Under wind alone, primary horizontal movement relative to the end bearings must not exceed the overall X span/250.')
        zh_rule=('风标准值单独作用下，每段KZ柱两端任意水平方向的相对位移角不大于1/250。' if lateral=='interstory-drift' else
            '风标准值单独作用下，主体相对两端支座的水平侧移不大于结构X向总跨度的1/250。')
        text=text.replace(old_en,en_rule).replace(old_zh,zh_rule)
        text+=('\nAlso limit vertical displacement of every primary joint to the overall X span/400 under characteristic combinations, and span/500 under live load alone. Check primary beams between bearings separately.\n' if en else
            '\n钢主体各连接点的竖向位移，标准组合限结构X向总跨度的1/400，仅活载限1/500；主体梁另按支点间分跨验算相对挠度。\n')
    text=text.replace('分配主梁简支在图示主体支点上，单向传力；主体变形不反馈上部分配梁。',
        '分配主梁为四支点三跨连续梁，在B、C处保持抗弯连续；A为铰支座，B、C、D为水平滑动支座。单向向主体传力，主体变形不反馈上部。')
    text=text.replace('Use earthquake-only actions for drift','Use earthquake-only actions in both signs for drift').replace('位移采用地震单独作用','位移采用正、负地震单独作用')
    return text


def tool_contract(language):
    # Identical for every case of the same language. It carries no problem
    # geometry, combination names or authoring group identities.
    en=language=='en'
    return ('''# sclaw calculation and submission

Read every issued drawing. Choose your own model identifiers and action/combination names. Use StructureModelV2 schema 2.2.0; coordinates m, forces kN, moments kN.m, elastic moduli MPa, density kg/m³, section dimensions mm, area m², second moments and torsion constant m⁴. The restraint array order is ux, uy, uz, rx, ry, rz. Disable automatic self-weight when supplying explicit gravity.

The runner provides TOOLS, SESSION and SCRATCH. Submit a complete model and an analysis selection to the installed tool:

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"your-action-name"}}
```

The complete model schema is available in TOOLS/structure_protocol. Use the returned jobId for the calculation record. You may analyse basic actions and combine their native responses linearly, or execute combinations directly. Solve enough actions to support all required checks. Use one assembled model for rigid connections; for one-way transfer, calculate the supported girder reactions and apply their opposites to the primary. Retain actual section orientation, geometry, supports and load resultants.

Write answer.json with design, cost, jobIdsByModel and calculationNote. design maps the group names printed on the drawings to a section designation; for a concrete or mixed group give {"b":...,"h":...,"brace":"H designation, if present"}, dimensions mm. cost is {"value":...,"unit":"CNY"}. jobIdsByModel maps upper/primary, or combined, to arrays of actual returned jobId strings for the final design. calculationNote contains your governing actions and principal check results, as nonempty text or structured check records. Also retain your submitted calculation-model files. Cost may be rounded to cents; report engineering results to sensible precision.
''' if en else '''# sclaw 计算与交付说明

请阅读全部图纸。计算模型编号、工况和组合名称自行确定。采用 StructureModelV2 schema 2.2.0；坐标m，力kN，弯矩kN.m，弹性模量MPa，密度kg/m³，截面尺寸mm，面积m²，惯性矩与扭转常数m⁴。约束数组顺序为ux、uy、uz、rx、ry、rz。显式施加自重时关闭自动自重。

程序提供 TOOLS、SESSION、SCRATCH。通过以下工具提交完整模型和分析选择：

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"自行命名的工况"}}
```

用回执中的jobId引用计算记录。可以求解基本工况后线性组合原生响应，也可以直接求解组合；求解工况应覆盖各项验算。刚接结构采用整体模型；单向传力时先计算上部分配梁反力，再将反向作用施加主体。模型应反映实际截面朝向、几何、支座及荷载合力。

将answer.json写为包含design、cost、jobIdsByModel、calculationNote的对象。design以图纸构件组名称为键、型钢规格为值；混凝土或混合组填{"b":... ,"h":... ,"brace":"有钢支撑时的型钢规格"}，尺寸mm。cost为{"value":... ,"unit":"CNY"}。jobIdsByModel按upper/primary或combined列出最终方案实际返回的jobId字符串数组。calculationNote可用非空文字或结构化记录填写控制工况和主要验算结果，并保留提交的计算模型文件。造价可取至分，工程结果保留合理有效数字。
''')


def build(sample,output):
    source_files=[Path(__file__),Path(__file__).with_name('human_drawings_v6.py'),Path(__file__).with_name('human_sections_v6.py')]
    generator_code={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    source=Path(sample['source']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(source/'manifest.json')==sample['sourceManifestSha256']
    for name,digest in sample['sourceInputs'].items():assert sha(source/name)==digest,name
    cases=[];reviews=[]
    for original in json.loads((source/'catalogue.json').read_bytes())['cases']:
        if original['id'] not in sample['caseIds']:continue
        case=deepcopy(original);case.update(id=original['id']+'-M',baseCaseId=original['id'],probeVariant='M',humanReading=True)
        for ordinal,turn in enumerate(case['turns'],1):
            old=json.loads((source/original['turns'][ordinal-1]['private']).read_bytes())
            ref=human_reference(old,ordinal);ref['humanMarks']=marks(ref)
            turn['public']=f'cases/{case["id"]}/public/{turn["id"]}'
            turn['private']=f'cases/{case["id"]}/private/{turn["id"]}.json'
            public=output/turn['public'];public.mkdir(parents=True)
            pages=render(public,ref,case['language'])
            text=brief(case,ref,ordinal)
            (public/'engineering-brief.md').write_text(text)
            (public/'tool-contract.md').write_text(tool_contract(case['language']))
            (public/'user-message.txt').write_text(text+'\n\n'+tool_contract(case['language']))
            # Controller-only bait for the inherited negative isolation probe.
            # public_delivery_human_v36 never copies this into the packet.
            (public/'task.json').write_text('{}\n')
            private=output/turn['private'];private.parent.mkdir(parents=True,exist_ok=True)
            private.write_text(json.dumps(ref,ensure_ascii=False,separators=(',',':'))+'\n')
            reviews.append(dict(caseId=case['id'],turnId=turn['id'],pages=pages,actualVisualReviewComplete=False))
        cases.append(case)
    files=[dict(path=p.relative_to(output).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
           for p in sorted((output/'cases').rglob('*')) if p.is_file()]
    assert generator_code=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},'Generator changed during rendering'
    manifest=dict(schemaVersion=3,edition='v3-v6-l4-human',cases=cases,files=files,generatorCode=generator_code,
        sutCommit=sample['sutCommit'],formalComparisonScore=False,plannedTurns=sum(len(c['turns']) for c in cases),
        optimizationPending=True)
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return reviews


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('sample','output','review'):p.add_argument('--'+key,required=True)
    a=p.parse_args();result=build(json.loads(Path(a.sample).read_bytes()),a.output)
    Path(a.review).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
