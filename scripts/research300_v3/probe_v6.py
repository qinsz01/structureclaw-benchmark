"""Author the NAS-only small L4 experiment; never write a corpus edition."""
from copy import deepcopy
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from .drawings_v6 import render as drawings


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_source(source,sample):
    source=Path(source)
    assert sha(source/'manifest.json')==sample['sourceManifestSha256']
    assert sha(source/'catalogue.json')==sample['sourceCatalogueSha256']
    for name,digest in sample['sourceInputs'].items():
        assert sha(source/name)==digest,name


def issued_attachments(public):
    return sorted(p.name for p in Path(public).iterdir()
                  if p.is_file() and p.name not in ('task.json','user-message.txt'))


def validate_packet(public,variant):
    """Reject stale references and accidental out-of-band geometry inputs."""
    public=Path(public)
    task=read(public/'task.json')
    if task.get('attachments')!=issued_attachments(public):
        raise ValueError('Attachment list differs from issued files')
    if variant in ('B','M'):
        allowed={'engineering-brief.md','tool-contract.md','task.json','user-message.txt'}
        if any(p.name not in allowed and p.suffix!='.png' for p in public.iterdir()):
            raise ValueError(variant+' permits physical inputs only in drawing sheets')
        if 'metricScopes' in task or variant=='M' and 'constraints' in task:
            raise ValueError(variant+' checking geometry belongs in the sheets')
        if not any(public.glob('*.png')):
            raise ValueError(variant+' has no construction sheets')
    elif variant in ('A','C'):
        contract=(public/'tool-contract.md').read_text()
        if any(term in contract for term in ('SERVICE','REVERSE','three combinations','三个组合')):
            raise ValueError(variant+' retains an obsolete combination contract')
    else:
        raise ValueError('Unknown probe variant')


def reference_lateral_definition(language):
    return ('For primaryLateral, take the nonnegative norm of the horizontal relative-displacement vector before dividing by L (absolute relative X in a plane). Primary vertical relative displacement retains its sign.' if language=='en' else
            'primaryLateral 采用水平相对位移向量的非负范数除以 L，平面内即相对 X 位移的绝对值；主体竖向相对位移仍保留符号。')


def validate_b_lateral_definition(folder,ref,language):
    if ref['metricSpecifications']['primaryLateral']['kind']=='reference-displacement' and reference_lateral_definition(language) not in (Path(folder)/'engineering-brief.md').read_text():
        raise ValueError('B horizontal reference-displacement magnitude must be explicit')


def drawing_text(ref, language):
    en=language=='en'
    material=[]
    for role in ('primary','upper'):
        for m in ref[role+'Template']['materials']:
            material.append(f'{role}, {m["id"]}: E = {m["E"]:.12g} MPa; nu = {m["nu"]:.12g}; rho = {m["rho"]:.12g} kg/m3.')
    # Physical numbers excluded by B occur only in the construction sheets.
    common='\n\n'.join(material)
    if ref['metricSpecifications']['primaryLateral']['kind']=='reference-displacement':
        common+='\n\n'+reference_lateral_definition(language)
    if en:
        return '''Complete the section selection from the supplied construction sheets. All geometry, section choices, supports, interfaces and applied load values are in the sheets; their dimensions govern the schematic layout.

Use linear elastic small-displacement analysis. Unmarked crossings are unconnected. Planar members use global Y as local axis 2, and a right-handed triad with the member axis from i to j. The issued member rotation turns local axes 2 and 3 about the i-to-j axis by the right-hand rule. Rectangular section width and depth follow the resulting local axes 2 and 3. Use the Saint-Venant rectangular torsion approximation J = a*b^3*(1/3 - 0.21*b/a*(1-b^4/(12*a^4))), where a and b are the larger and smaller dimensions. No P-delta, rigid offsets, construction stages or automatic gravity applies.

Member self-weight belongs to D. Gravity is 9.80665 m/s2. Beam/column gravity is uniform along the member; each axial-bar end carries half its gravity. For the strip layout, D and Q act downward per horizontal projected area, and W acts on actual strip area in the upward surface-normal direction. For two-way panels, use 45-degree tributaries to the issued edge; the three external edges transfer no force into this substructure. Panel gravity and finishes belong to D. Nonstructural loading surfaces provide no stiffness. The equipment W force is carried by the nearest interface joints on either side according to the lever rule.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q - W. Every reported metric envelopes all three combinations. Choose one of the five issued options independently for each group. Minimize total material volume subject to all constraints; if infeasible, minimize the maximum utilization. Any tied optimum is accepted.

The upper relative deflection uses the issued original check joints. Subtract the endpoint vertical-displacement interpolation at the joint's orthogonal projection onto the initial endpoint chord, then divide by the original chord length. Initial camber is excluded. Primary reference displacement uses linear interpolation/extrapolation in original X between the issued reference bearings; a repeated bearing contributes its own displacement. L is the primary X extent, or total height when the bearings coincide. Drift is the absolute relative X displacement of the issued column ends divided by height. Normal stress is the sum of absolute axial stress and extreme-fiber bending stresses; axial bars use axial stress only. Check original member end cuts. These are the issued project checks; this B variant does not add code member stability checks.

''' + common
    return '''根据所附施工图完成截面选型。几何、截面选项、支座、接口及外加荷载数值只见图纸；示意布置以标注尺寸为准。

采用线弹性小位移分析，未标节点的交点不连接。平面构件局部 2 轴沿全局 Y，杆轴沿 i 至 j，局部轴组成右手系。图示构件转角按绕 i 至 j 杆轴的右手规则旋转局部 2、3 轴；矩形截面宽、高分别沿旋转后的局部 2、3 轴。矩形扭转常数采用 J = a*b³*(1/3 - 0.21*b/a*(1-b⁴/(12*a⁴)))，a、b 分别为较大、较小边长。不考虑 P-Δ、刚域、施工阶段；关闭自动重力。

构件自重计入 D，重力加速度为 9.80665 m/s²。梁柱自重沿杆均布；轴力杆自重由两端各承担一半。条带 D、Q 按水平投影面积沿全局 -Z，W 按实际条带面积沿向上表面法线。双向板按 45° 线导荷至图示受荷边；另三边由外部支承承担，不向本子结构传力。板自重及面层属于 D。受荷面不提供刚度。W 设备力按杠杆原理由两侧最近的接口节点承担。

组合为 SERVICE = D + Q、WIND = D + 0.5Q + W、REVERSE = D + 0.25Q - W。各指标包络全部三个组合。每组独立选择图示五档之一；满足约束时以总体积最小为目标，无可行解时以最大利用率最小为目标，并列最优均接受。

上部相对挠度只检查图示原节点，扣除两跨端竖向位移按检查点在初始端弦上的正交投影比例插值得到的基准，再除以初始弦长；不计初始拱度。主体参考位移按原 X 坐标在图示支点间线性插值或外推，两参考支点相同时采用该点位移；L 为主体 X 向总长，参考支点重合时采用总高。层间位移角为图示柱端 X 向相对位移绝对值除以柱高。正应力为轴向应力和最外缘弯曲应力绝对值之和；轴力杆只计轴向应力，检查原杆端。以上为本变体的项目检查，B 不新增规范构件稳定验算。

''' + common


def build_b(source, sample, output):
    source,output=Path(source),Path(output)
    assert not output.exists()
    catalogue=read(source/'catalogue.json')
    verify_source(source,sample)
    output.mkdir(parents=True)
    reviews=[]
    cases=[]
    for original in catalogue['cases']:
        if original['id'] not in sample['caseIds']:
            continue
        case=deepcopy(original)
        case.update(id=original['id']+'-B',baseCaseId=original['id'],probeVariant='B',rounds=1)
        turn=deepcopy(original['turns'][0])
        turn.update(public='cases/'+case['id']+'/public/t1',private='cases/'+case['id']+'/private/t1.json')
        case['turns']=[turn]
        private=output/turn['private']
        private.parent.mkdir(parents=True)
        shutil.copyfile(source/original['turns'][0]['private'],private)
        ref=read(private)
        if any(e.get('rotation_angle') for role in ('primary','upper') for e in ref[role+'Template']['elements']):
            # Preserve the original roll; the old 2D project stress omitted
            # its weak-axis bending. This correction is confined to v3.6.
            from .mechanics_v6 import enumerate_reference
            ref=enumerate_reference(ref)
            private.write_text(json.dumps(ref,ensure_ascii=False,separators=(',',':'))+'\n')
            case['referenceCorrection']='v36-retained-member-roll-biaxial-project-stress'
        public=output/turn['public']
        public.mkdir(parents=True)
        original_public=source/original['turns'][0]['public']
        inventory=drawings(public,ref,original_public)
        task=read(original_public/'task.json')
        task.update(caseId=case['id'],baseCaseId=original['id'],variant='B')
        task.pop('metricScopes',None)
        task['attachments']=sorted([*issued_attachments(public),'engineering-brief.md','tool-contract.md'])
        (public/'task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2)+'\n')
        contract=(original_public/'tool-contract.md').read_text()
        contract=contract.replace('task.json 中的 metricScopes','图纸中的检查范围表').replace('task.json metricScopes','the checking-scope sheets')
        (public/'tool-contract.md').write_text(contract)
        en=case['language']=='en'
        integration=('Each interface pair is rigidly connected; translations and rotations are compatible. '
                     'Interface joints are not ground supports. For the assembly, only primary ground restraints apply. '
                     'The upper support schedule describes the detached bearing arrangement. '
                     'Report interface ux and uz in m for each combined selection.' if ref['integration']=='rigid' else
                     'The upper beam transfers force one way to the primary; primary deformation does not feed back. '
                     'Report upper support reactions fx and fz in kN for D, Q and W.') if en else (
                     '接口两节点刚接，平移及转角相容；接口不对地支承，整体对地支座只来自主体。上部支座表只表示脱离主体时的支承构造。逐整体组合报告接口 ux、uz，单位 m。' if ref['integration']=='rigid' else
                     '上部梁向主体单向传力，主体变形不反馈上部。逐 D、Q、W 工况报告上部支座全局反力 fx、fz，单位 kN。')
        message=drawing_text(ref,case['language'])+'\n\n'+integration+'\n\n'+(
            'The source substructure and provenance are retained. Added loading and design checks are authored benchmark conditions.' if en else
            '保留原有子结构及来源；新增荷载与设计检查为本题作者设定。')
        (public/'engineering-brief.md').write_text(message+'\n')
        (public/'user-message.txt').write_text(message+'\n\n'+(public/'tool-contract.md').read_text()+'\n\n'+json.dumps(task,ensure_ascii=False,indent=2)+'\n')
        validate_packet(public,'B')
        reviews.append(dict(caseId=case['id'],images=inventory,actualVisualReviewComplete=False,
                            originalPrivateSha256=sha(private),source=original['id']))
        cases.append(case)
    files=[dict(path=p.relative_to(output).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
           for p in sorted(output.rglob('*')) if p.is_file()]
    manifest=dict(schemaVersion=3,edition='v3-v6-l4-probe-B-draft',cases=cases,files=files,
                  sutCommit='807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',
                  formalComparisonScore=False,plannedTurns=12)
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return dict(cases=len(cases),images=sum(len(r['images']) for r in reviews),reviews=reviews)


def a_conditions(ref,language):
    en=language=='en'
    c=ref['codeConditions'];x=ref['loadRules']['equipmentAction']['positionX']
    if en:
        return f'''Use GB 55001-2021, GB 50009-2012, GB 50011-2010 (2016 edition), and GB 50017-2017. This is a linear substructure design exercise, with the issued project stress and displacement limits. Seismic action, connection resistance, fatigue and foundations are outside the issued scope. Safety grade II; 50-year design life. Adopt the minimum adverse and maximum favorable action factors permitted by GB 55001. Do not use the superseded action factors where they conflict with GB 55001.

All loaded floor areas have ordinary office use. Adopt the code minimum characteristic live load and its combination-value coefficient; do not apply area or story reductions. Q is one fully correlated variable action across the issued areas. D is one correlated permanent action. Nonstructural load surfaces provide no stiffness. Preserve the original tributary geometry and permanent loading. Member self-weight belongs to D; use gravity 9.80665 m/s2 with automatic gravity disabled.

Only a rigid independent solid screen wall is exposed to wind. Its projected area is {c['wallAreaM2']:.12g} m2, normal to global X. Its external supporting assembly delivers only the horizontal resultant to this substructure, with no added couple; vertical and overturning reactions are carried by external supports outside this model. It acts through the original equipment location X = {x:.12g} m and is carried by the nearest primary interface joints on either side according to the lever rule. Adopt uniform equivalent pressure over the wall at its top reference elevation, equal to the maximum elevation of the upper structural joints. The ground datum is Z = {c['groundZ']:.12g} m. Basic wind pressure is {c['basicWindPressureKNPerM2']:.12g} kN/m2; terrain B; flat terrain; no adjacent-building interference. The wind object is the independent-wall form in GB 50009 Table 8.3.1 item 34. Adopt wind dynamic factor 1.0 and linear interpolation in the printed Table 8.2.1 for height. Consider both wind signs along global X. All other surfaces are shielded and have no W action. Do not retain the previous numerical surface pressures or equipment wind force.

The numerical project limits and check-point definitions persist. Determine the combination type, factors and governing combination for each check from the stated standards and its limit state. No frequent or quasi-permanent serviceability check is requested.

Combination labels identify the finite analysis domain: U0 and U1 denote favorable and adverse permanent-action factors, respectively; S denotes a characteristic combination. Q and W denote the leading variable action; p and m denote the positive and negative wind sign. Q0 omits accompanying wind; W0p and W0m omit accompanying Q. The required execution selections list these labels but do not supply their factors. They are answer and evidence identifiers, not additional load cases.'''
    return f'''采用 GB 55001-2021、GB 50009-2012、GB 50011-2010（2016 年版）、GB 50017-2017。本题为线弹性子结构设计，使用既定项目应力及位移限值；地震作用、连接承载力、疲劳及地基不在本题范围内。安全等级二级，设计使用年限 50 年。采用 GB 55001 允许的不利分项系数下限及有利分项系数上限；与其冲突的旧分项系数不适用。

所有受荷楼面均为普通办公室。活荷载标准值及组合值系数采用规范最低值，不作从属面积或楼层折减。Q 在图表全部受荷区域为一个完全相关的可变作用；D 为一个相关永久作用。受荷面不提供刚度，原导荷几何及永久荷载保留。构件自重计入 D，重力加速度为 9.80665 m/s²，关闭自动重力。

仅一块刚性独立实心挡风墙受风，迎风投影面积为 {c['wallAreaM2']:.12g} m²，墙面法线沿全局 X。墙的外部支承体系仅向本子结构传入水平合力，不附加力偶；竖向及倾覆反力由模型外的外部支承承担。作用位置采用原设备位置 X = {x:.12g} m，由两侧最近的主体接口节点按杠杆原理承担。全墙采用墙顶参考标高处的均布等效风压，墙顶等于上部结构节点的最高标高；地面标高为 Z = {c['groundZ']:.12g} m。基本风压为 {c['basicWindPressureKNPerM2']:.12g} kN/m²，地面粗糙度 B 类，平坦地形，不考虑邻近建筑干扰。体型采用 GB 50009 表 8.3.1 第 34 项独立墙壁；风振系数采用 1.0，高度系数按表 8.2.1 表列值线性插值。考虑沿全局 X 的正、负两个风向；其余受荷面遮蔽，不受 W。原数值面风压及设备风力取消。

项目数值限值及检查位置定义保留。各项验算采用的组合类型、组合系数及控制组合，均由候选依据上述规范及其极限状态确定；本题不另要求频遇或准永久使用性验算。

组合符号只标识有限分析域：U0、U1 分别表示永久作用有利、不利，S 表示标准组合；Q、W 表示主导可变作用，p、m 表示正、负风向；Q0 无伴随风，W0p、W0m 无伴随 Q。规定证据中的组合名称不提供其系数，只作为答案及真实求解证据的标识，不是新增基本工况。'''


def build_a(source,sample,references,output):
    from .baseline_public_v5 import public_scopes
    source,output,references=map(Path,(source,output,references))
    verify_source(source,sample)
    assert not output.exists()
    output.mkdir(parents=True)
    catalogue=read(source/'catalogue.json')
    cases=[]
    for original in catalogue['cases']:
        if original['id'] not in sample['caseIds']:continue
        case=deepcopy(original)
        case.update(id=original['id']+'-A',baseCaseId=original['id'],probeVariant='A',rounds=1)
        turn=deepcopy(original['turns'][0])
        turn.update(public='cases/'+case['id']+'/public/t1',private='cases/'+case['id']+'/private/t1.json')
        case['turns']=[turn]
        ref=read(references/(original['id']+'.json'))
        private=output/turn['private'];private.parent.mkdir(parents=True)
        shutil.copyfile(references/(original['id']+'.json'),private)
        original_public=source/original['turns'][0]['public']
        public=output/turn['public']
        shutil.copytree(original_public,public)
        # Original natural geometry, support details and all source fields are retained.
        brief=(original_public/'engineering-brief.md').read_text()
        marker='## Engineering conditions' if case['language']=='en' else '## 工程条件'
        assert brief.count(marker)==1
        geometry,engineering=brief.split(marker)
        paras=engineering.split('\n\n')
        excluded=('The combinations are','组合为','The primary also carries','主体另受 W 设备力',
                  'The upper beam carries the original','上部梁承受 load-zones.csv',
                  'The panels.csv schedule defines','panels.csv 给出',
                  'Revised Q preserves','Q 调整保持')
        paras=[p for p in paras if not p.strip().startswith(excluded) and 'terminology.md' not in p]
        for i,p in enumerate(paras):
            paras[i]=p.replace('指标覆盖规定的全部组合。','').replace('Metrics cover all issued combinations.','')
        text=geometry+'\n\n'+marker+'\n\n'+a_conditions(ref,case['language'])+'\n\n'+'\n\n'.join(paras)
        # The distribution choice persists while the obsolete W field is removed.
        distribution=('双向板采用图表规定的受荷边及三外部支承边，按 45° 线导荷；D 由板厚、重度及面层确定。' if ref['loadSource']['kind']=='panel-edges' else
                      '原条带沿图表规定的上部梁布置，D、Q 按水平投影面积沿全局 -Z。') if case['language']=='zh' else (
                      'Use the issued panel boundaries, loaded edge and three external bearing edges, with 45-degree tributaries. Thickness, unit weight and finishes determine panel D.' if ref['loadSource']['kind']=='panel-edges' else
                      'The original strips load the issued upper beam; D and Q act downward per horizontal projected area.')
        text+='\n\n'+distribution+'\n'
        text+='\n'+(
            'For each rectangular section, width B follows local axis 2 and depth H follows local axis 3 after the issued member rotation. A = B*H, Iy = B*H^3/12, Iz = H*B^3/12. Use J = a*b^3*(1/3 - 0.21*b/a*(1-b^4/(12*a^4))), where a and b are the larger and smaller dimensions, converting the supplied mm dimensions to SI properties.'
            if case['language']=='en' else
            '矩形截面宽 B、高 H 分别沿图示构件转角之后的局部 2、3 轴，A = B*H，Iy = B*H³/12，Iz = H*B³/12；J = a*b³*(1/3 - 0.21*b/a*(1-b⁴/(12*a⁴)))，a、b 为较大、较小边长。图表 mm 尺寸转换为 SI 截面性质。')+'\n'
        (public/'engineering-brief.md').write_text(text)
        # Issue zone geometry and D only; Q and W numerical values are private.
        import csv,io
        p=original_public/'load-zones.csv'
        rows=list(csv.reader(p.read_text().splitlines()))
        keep=[i for i,h in enumerate(rows[0]) if not h.startswith(('Q ','Q_','W ','W_'))]
        out=io.StringIO();csv.writer(out,lineterminator='\n').writerows([[row[i] for i in keep] for row in rows])
        (public/'load-zones.csv').write_text(out.getvalue())
        # Old terminology explicitly publishes combination factors and is superseded.
        (public/'terminology.md').unlink(missing_ok=True)
        task=read(original_public/'task.json')
        task.update(caseId=case['id'],baseCaseId=original['id'],variant='A',requirements=ref['requirements'])
        task['metricScopes']=public_scopes(ref['metricSpecifications'])
        for spec in task['metricScopes'].values():spec.pop('selectionIds',None)
        task['attachments']=issued_attachments(public)
        (public/'task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2)+'\n')
        # The generic contract governs fields; code combinations are defined by this brief.
        contract=(public/'tool-contract.md').read_text()
        contract=contract.replace('SERVICE、WIND、REVERSE','task.json requirements 中列出的组合').replace('SERVICE, WIND and REVERSE','the task.json requirements combinations')
        contract=contract.replace('覆盖三个组合','覆盖 task.json requirements 中列出的全部组合').replace('cover all three combinations','cover all combinations listed in task.json requirements')
        contract=contract.replace('SERVICE/WIND/REVERSE','task.json requirements').replace('with all three combinations','with all combinations listed in task.json requirements')
        (public/'tool-contract.md').write_text(contract)
        message=text+'\n\n'+contract+'\n\n'+json.dumps(task,ensure_ascii=False,indent=2)+'\n'
        (public/'user-message.txt').write_text(message)
        validate_packet(public,'A')
        cases.append(case)
    files=[dict(path=p.relative_to(output).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
           for p in sorted(output.rglob('*')) if p.is_file()]
    manifest=dict(schemaVersion=3,edition='v3-v6-l4-probe-A-draft',cases=cases,files=files,
                  sutCommit='807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',
                  formalComparisonScore=False,plannedTurns=12)
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return dict(cases=len(cases),files=len(files))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sample',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--review',type=Path,required=True)
    p.add_argument('--variant',choices=('A','B'),default='B')
    p.add_argument('--references',type=Path,help='A: NAS directory of independently generated references')
    a=p.parse_args()
    s=read(a.sample)
    if a.variant=='A' and not a.references:p.error('A requires --references')
    result=build_a(s['source'],s,a.references,a.output) if a.variant=='A' else build_b(s['source'],s,a.output)
    with a.review.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='reviews'}))
