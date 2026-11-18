"""Seal literal public construction/condition facts, with no private reads.

Original natural geometry and image bytes are bound separately to v3-v4.
New engineering conditions are parsed here without authoring converters.
"""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

NUM = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
_READS = set(); _GUARDED = False


def guard_public_reads():
    global _GUARDED
    if _GUARDED: return
    def guard(event, args):
        if event not in ('open', 'os.listdir', 'os.scandir') or not args or isinstance(args[0], int): return
        if not isinstance(args[0], (str, bytes, os.PathLike)): return
        p = Path(os.fsdecode(args[0])).resolve()
        if 'private' in p.parts or p.name == 'manifest.json': raise PermissionError('Public phase forbids private/manifest reads: '+str(p))
        if event == 'open':
            mode = args[1] if len(args) > 1 else None
            if not isinstance(mode, str) or not any(x in mode for x in 'wax'): _READS.add(str(p))
    sys.addaudithook(guard); _GUARDED = True


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    names = {
        '设计组': 'group', 'Group': 'group', '档位': 'option', 'Option': 'option', '截面': 'section', 'Section': 'section',
        '宽 (mm)': 'width_mm', 'Width (mm)': 'width_mm', '高 (mm)': 'depth_mm', 'Depth (mm)': 'depth_mm',
        '所属': 'role', 'Substructure': 'role', '构件': 'members', 'Members': 'members',
        '上部支点': 'upper_support', 'Upper support': 'upper_support', '主体节点': 'primary_node', 'Primary joint': 'primary_node',
        '分区': 'zone', 'Zone': 'zone', 'X 起点 (m)': 'start_X_m', 'Start X (m)': 'start_X_m',
        'X 终点 (m)': 'end_X_m', 'End X (m)': 'end_X_m', '原受荷宽度 (m)': 'width_m', 'Original tributary width (m)': 'width_m',
        'D (kN/m²)': 'D_kN_m2', 'Q (kN/m²)': 'Q_kN_m2', 'W (kN/m²)': 'W_kN_m2',
        '板块': 'panel', 'Panel': 'panel', '梁跨': 'span', 'Beam span': 'span',
        'i 节点': 'i_node', 'i node': 'i_node', 'j 节点': 'j_node', 'j node': 'j_node',
        '原跨内节点': 'interior_nodes', 'Original interior joints': 'interior_nodes',
        '板 X 起点 (m)': 'x0_m', 'Panel start X (m)': 'x0_m', '板 X 终点 (m)': 'x1_m', 'Panel end X (m)': 'x1_m',
        '板 Y 起点 (m)': 'y0_m', 'Panel start Y (m)': 'y0_m', '板 Y 终点 (m)': 'y1_m', 'Panel end Y (m)': 'y1_m',
        '板标高 (m)': 'z_m', 'Panel elevation (m)': 'z_m', '导荷方式': 'system', 'Load distribution': 'system',
        '板厚 (mm)': 'thickness_mm', 'Thickness (mm)': 'thickness_mm', '重度 (kN/m³)': 'unit_weight_kN_m3', 'Unit weight (kN/m³)': 'unit_weight_kN_m3',
        '面层 (kN/m²)': 'finish_kN_m2', 'Finishes (kN/m²)': 'finish_kN_m2', '外部支承边数': 'external_edges', 'External bearing edges': 'external_edges',
        '时间 (s)': 'time_s', 'Time (s)': 'time_s', '加速度 (g)': 'acceleration_g', 'Acceleration (g)': 'acceleration_g'}
    def value(v):
        return {'主体': 'primary', 'Primary structure': 'primary', '上部梁': 'upper', 'Upper beam': 'upper',
                '双向板（45° 线导荷）': 'two-way-45', 'Two-way panel, 45 degrees': 'two-way-45'}.get(v, v)
    with p.open(newline='') as f: return [{names.get(k, k): value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def nominal_sections(text):
    match = re.search(r'^## (?:材料与截面|Materials and sections)\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    if not match: raise ValueError('No public material/section specification')
    body = match[1]; common = body.split('### ')[0]; result = {}
    for role, label in [('primary', r'主体|Primary structure'), ('upper', r'上部梁|Upper beam')]:
        scope = re.search(r'^### (?:'+label+r')\n(.*?)(?=^### |\Z)', body, re.M | re.S)
        part = common+'\n'+scope[1] if scope else body if role == 'primary' and '### ' not in body else ''
        if not part: continue
        parsed = []
        for paragraph in part.split('\n\n'):
            dim = re.search(r'(?:宽 × 高为|width × depth =)\s*('+NUM+r')\s*×\s*('+NUM+r')\s*mm', paragraph)
            if not dim: continue
            prefix = paragraph[:dim.start()]
            if '截面' in prefix:
                labels = re.findall(r'截面\s*[“\"]?([^”\"，、\s]+)', prefix)
            else:
                name = re.search(r'Sections? (.*?) (?:is|are) rectangular', prefix)
                if not name: raise ValueError('Unparsed public section name: '+prefix)
                labels = re.split(r', and | and |, ', name[1])
            for label in labels:
                label = re.sub(r'^sections?\s+', '', label.strip(), flags=re.I)
                parsed.append({'section': label.strip('“”" '), 'width_mm': float(dim[1]), 'depth_mm': float(dim[2])})
        if not parsed: raise ValueError('No dimensioned public nominal sections for '+role)
        result[role] = parsed
    return result


def material_conditions(text):
    match = re.search(r'^## (?:材料与截面|Materials and sections)\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    if not match: raise ValueError('Missing public material conditions')
    body = match[1]; common = body.split('### ')[0]; result = {}
    for role, title in [('primary', r'主体|Primary structure'), ('upper', r'上部梁|Upper beam')]:
        scoped = re.search(r'^### (?:'+title+r')\n(.*?)(?=^### |\Z)', body, re.M | re.S)
        part = common+'\n'+scoped[1] if scoped else body if role == 'primary' and '### ' not in body else ''
        if not part: continue
        values = {}
        for paragraph in part.split('\n\n'):
            name = re.search(r'Material (.+?) is |材料 (.+?) 为', paragraph)
            if not name: continue
            name = next(v for v in name.groups() if v).strip()
            fields = {}
            for key, pattern in [('E', r'\bE = ('+NUM+r') MPa'), ('G', r'\bG = ('+NUM+r') MPa'), ('nu', r'(?:ν|nu) = ('+NUM+r')'), ('rho', r'ρ = ('+NUM+r') kg/m³')]:
                found = re.search(pattern, paragraph)
                if found: fields[key] = float(found[1])
            if not all(k in fields for k in ('E', 'nu', 'rho')): raise ValueError('Incomplete material conditions for '+name)
            fields.setdefault('G', fields['E']/(2*(1+fields['nu'])))
            if name in values and values[name] != fields: raise ValueError('Conflicting public material conditions for '+name)
            values[name] = fields
        if not values: raise ValueError('No public material conditions for '+role)
        result[role] = values
    return result


def clauses(text):
    r = {}
    if 'Use linear elastic members with small displacements' in text or 'Use linear elastic small-displacement analysis' in text or '采用线弹性小位移杆系' in text or '采用线弹性小位移分析' in text: r['linearElastic'] = True
    if 'Global Z is upward' in text or 'global Z upward' in text or '全局 Z 轴向上' in text: r['globalZUp'] = True
    if 'with no stiffness' in text or 'provide no stiffness' in text or '不提供刚度' in text: r['noPanelStiffness'] = True
    if 'Automatic gravity is disabled' in text or '自动重力关闭' in text: r['externalGravity'] = True
    if 'Member self-weight belongs to D' in text or '构件自重计入 D' in text: r['memberGravity'] = 'D'
    if '45-degree tributary boundaries' in text or '45° 线导荷' in text: r['loadKind'] = 'panel-edges'
    elif 'original lumped-strip model' in text or '集中条带作用' in text: r['loadKind'] = 'lumped-strips'
    elif 'original load-zones.csv strips' in text or '原受荷条带' in text: r['loadKind'] = 'original-upper-strips'
    if 'three edges have external bearings' in text or '另三边由本子结构以外的支承承担' in text: r['externalPanelEdges'] = 3
    if 'Panel tributaries persist' in text or '板的受荷边界不随 Q 分界移动' in text: r['fixedTributaries'] = True
    if 'entire listed panels' in text or '表列整块板' in text: r['liveTotalBasis'] = 'entire-panels'
    if 'one-way force transfer' in text or '单向传力' in text: r['connection'] = 'one-way'
    elif 'rigidly connected, with compatible translations and rotations' in text or '每对节点刚接，平移与转角相容' in text: r['connection'] = 'rigid'
    if 'Minimize total volume subject to all constraints' in text or '满足全部约束时以总体积最小为目标' in text: r['minimumFeasibleVolume'] = True
    if 'If infeasible, minimize maximum constraint utilization' in text or '无可行解时以最大约束利用率最小为目标' in text: r['minimaxInfeasible'] = True
    if 'Any tied optimum is accepted' in text or '并列最优均接受' in text: r['tiedOptimaAccepted'] = True
    if 'Interfaces are not ground supports' in text or '接口不是对地支座' in text: r['interfaceGroundSupport'] = False
    if 'upper support schedule describes its detached bearing arrangement' in text or '上部支承表只表示脱离主体时的支承构造' in text: r['detachedUpperSupports'] = True
    if 'upper Y plane coincides with the common Y plane' in text or '上部所在 Y 平面与四个主体接口共同的 Y 平面重合' in text: r['commonInterfaceYPlane'] = True
    if 'upper internal out-of-plane restraints apply only to a planar assembly' in text or '上部内部节点的平面外约束只在二维整体中适用' in text: r['upperOutOfPlanePlanarOnly'] = True
    if 'ry is free at axial-only primary interface joints' in text or '主体纯轴力接口节点的 ry 为自由转角' in text: r['axialInterfaceRyFree'] = True
    if 'five design-options.csv options independently' in text or '5 档中独立选择' in text: r['independentOptions'] = 5
    if 'G0, G1 and G2 are the original upper left, middle and right spans' in text or 'G0、G1、G2 分别为原上部梁的左、中、右跨' in text: r['groups'] = 'upper-three-spans-and-primary'
    if 'reference-bearing chord' in text or '参考支点连线' in text: r['referenceChord'] = True
    if ('orthogonal projection onto the initial endpoint chord' in text and 'excludes initial camber' in text) or ('初始跨端弦上的正交投影比例' in text and '不计初始拱度' in text): r['relativeChord'] = True
    if 'extreme-fiber bending stresses' in text or '最外缘弯曲应力' in text: r['biaxialStress'] = True
    if 'local axis 2 is global Y' in text or '二维局部 2 轴沿全局 Y' in text or '局部 2 轴沿全局 Y' in text: r['planarAxis2Y'] = True
    if 'reference vector crossed with the member axis' in text or '参考向量与杆轴的叉积' in text: r['referenceCrossMember'] = True
    if 'Positive section rotation takes local axis 2 toward local axis 3' in text or '由局部 2 轴转向局部 3 轴' in text: r['positiveRotation'] = True
    if 'SERVICE = D + Q' in text:
        if 'WIND = D + 0.5Q + W' not in text or 'REVERSE = D + 0.25Q − W' not in text: raise ValueError('Conflicting combinations')
        r['combinations'] = [{'id': 'SERVICE', 'factors': {'D': 1., 'Q': 1.}}, {'id': 'WIND', 'factors': {'D': 1., 'Q': .5, 'W': 1.}}, {'id': 'REVERSE', 'factors': {'D': 1., 'Q': .25, 'W': -1.}}]
    for pattern in [rf'Gravity is ({NUM}) m/s²', rf'重力加速度为 ({NUM}) m/s²']:
        m = re.search(pattern, text)
        if m: r['gravity'] = float(m[1])
    for pattern in [rf'original strip width is ({NUM}) m', rf'原条带宽度为 ({NUM}) m']:
        m = re.search(pattern, text)
        if m: r['stripWidth'] = float(m[1])
    for pattern in [rf'original strip plan edges are Y = ({NUM}) m and Y = ({NUM}) m', rf'原条带平面边界为 Y = ({NUM}) m 和 Y = ({NUM}) m']:
        m = re.search(pattern, text)
        if m: r['planEdgesY'] = [float(m[1]), float(m[2])]
    if 'highest original joints at each X/Y position, on Y lines containing at least two such joints' in text or '原条带支点指每个 X/Y 位置的最高原节点，仅包括同一 Y 线上至少有两个这类节点的线' in text: r['stripBearingScope'] = 'highest-per-XY-on-nontrivial-Y-lines'
    if 'original strip bearings share the W horizontal resultant' in text or '原条带支点中 Z 最高' in text:
        tail = text[text.index('All highest-Z'):] if 'All highest-Z' in text else text[text.index('原条带支点中 Z 最高'):]
        r['horizontal'] = {c: float(re.search(c+rf' = ({NUM}) kN', tail)[1]) if re.search(c+rf' = ({NUM}) kN', tail) else 0. for c in ('Fx', 'Fy')}
    if 'primary also carries a W equipment force' in text or '主体另受 W 设备力' in text:
        tail = text[text.index('The primary also carries'):] if 'The primary also carries' in text else text[text.index('主体另受 W 设备力'):]
        r['equipment'] = {'x': float(re.search(rf'X = ({NUM}) m', tail)[1]), **{c: float(re.search(c+rf' = ({NUM}) kN', tail)[1]) if re.search(c+rf' = ({NUM}) kN', tail) else 0. for c in ('Fx', 'Fy')}}
        if 'lever rule' not in tail and '杠杆原理' not in tail: raise ValueError('Missing equipment equilibrium condition')
    if 'Change Q only.' in text or '仅调整 Q：' in text or 'In relocated, change Q only:' in text or 'relocated 仅调整 Q' in text:
        m = re.search(rf'(?:boundary(?: is)?|分界(?:改为)?)\s*X = ({NUM}) m', text)
        ratio = re.search(rf'(?:pressure ratio(?: is)?|面压比(?:为)?)\s*({NUM})', text)
        total = re.search(rf'(?:live load(?: remains)?|总活荷载(?:仍为)?)\s*({NUM}) kN', text)
        if not (m and ratio and total): raise ValueError('Incomplete public Q revision')
        r['liveRevision'] = {'splitX': float(m[1]), 'ratio': float(ratio[1]), 'total': float(total[1])}
    if 'Restore only Q' in text or '仅将 Q 恢复' in text: r['restoreLive'] = True
    m = re.search(rf'Add an equipment dead load of ({NUM}) kN in global -Z at (upper|primary) node ([\w-]+)', text)
    if m: r['addedDeadEquipment'] = {'weightKN': float(m[1]), 'role': m[2], 'node': m[3]}
    m = re.search(rf'在(上部|主体)节点 ([\w-]+) 增加设备恒载 ({NUM}) kN', text)
    if m: r['addedDeadEquipment'] = {'weightKN': float(m[3]), 'role': 'upper' if m[1] == '上部' else 'primary', 'node': m[2]}
    if 'live-load combination value coefficient of 0.5' in text or '活荷载组合值系数为 0.5' in text: r['massCoefficient'] = .5
    if 'preserving resultant and first moment, without end moments' in text or '保持合力和一阶矩，不保留端弯矩' in text: r['massLumping'] = 'force-first-moment'
    if 'Only X inertia participates' in text or '质量只参与 X 向惯性' in text: r['massDirections'] = ['x']
    if 'L/400' in text: r['deflectionLimit'] = 1/400
    if '1/550' in text: r['driftLimit'] = 1/550
    if 'L/500' in text: r['lateralLimit'] = 1/500
    if '160 MPa' in text: r['stressLimit'] = 160.
    for pattern in [rf'vertical direction cosine exceeds ({NUM})', rf'竖向方向余弦绝对值大于 ({NUM})']:
        m = re.search(pattern, text)
        if m: r['verticalCosineThreshold'] = float(m[1])
    if 'Width and depth follow the rotated local axes 2 and 3' in text or '截面宽、高分别沿转动后的局部 2、3 轴' in text: r['sectionAxisDimensions'] = [2, 3]
    if 'horizontal' in r and r.get('stripBearingScope') != 'highest-per-XY-on-nontrivial-Y-lines':
        raise ValueError('Horizontal wind requires an explicit nontrivial-Y-line strip-bearing scope')
    return r


def analysis_parameters(parameters, motion):
    import copy
    params = copy.deepcopy(parameters)
    if 'groundMotionFile' in params:
        if params.pop('groundMotionFile') != 'excitation.csv': raise ValueError('Unknown public excitation carrier')
        for i, row in enumerate(motion):
            if not math.isclose(float(row['time_s']), i*params['timeStep'], rel_tol=1e-12, abs_tol=1e-12): raise ValueError('Public excitation time column differs from the stated time step')
        params['groundMotion'] = [float(row['acceleration_g']) for row in motion]
    return params


def reporting_contract(text):
    """Read explicit wire-format choices from public prose and JSON examples."""
    examples = [json.loads(x) for x in re.findall(r'```json\s*([\s\S]*?)```', text)]
    records = [x['transfers'] for x in examples if isinstance(x, dict) and 'transfers' in x]
    if len(records) != 1 or not isinstance(records[0], list) or len(records[0]) != 1:
        raise ValueError('Explicit transfers array example required')
    block = records[0][0]
    if not isinstance(block, dict) or set(block) != {'selection', 'values'}:
        raise ValueError('Explicit selection/values block fields required')
    if block['selection'] != {'kind': 'case', 'id': 'D'}:
        raise ValueError('Explicit selection identity required')
    rows = block['values']
    if not isinstance(rows, list) or len(rows) != 1 or set(rows[0]) != {'upperSupport', 'primaryJoint', 'fx', 'fz'}:
        raise ValueError('Explicit interface row fields required')
    if not all(re.search(r'\b'+g+r'\b', text) for g in ('G0','G1','G2','G3')):
        raise ValueError('All four design groups must be declared')
    if 'pair.ends[1]' not in text or 'governingJoint' not in text or 'scopeId' not in text:
        raise ValueError('Explicit drift upper-joint report identity required')
    if not any(s in text for s in ('array of returned jobId strings', '真实返回 jobId 字符串的数组')):
        raise ValueError('Explicit string-array job references required')
    return {'transfers':'array-selection-values', 'interfaces':['upperSupport','primaryJoint','fx','fz'],
            'driftGovernor':'pair.ends[1]', 'designGroups':['G0','G1','G2','G3'], 'jobReferences':'string-arrays'}


def parse(public, output):
    guard_public_reads(); _READS.clear()
    public, output = Path(public), Path(output); output.mkdir(parents=True, exist_ok=False)
    task = json.loads((public/'task.json').read_bytes())
    text = '\n'.join(p.read_text() for p in [public/'engineering-brief.md', public/'engineering-revision.md'] if p.exists())
    from .sentence_inventory_v5 import inventory
    conditions = re.split(r'^## (?:工程条件|Engineering conditions)\n', text, flags=re.M)
    reviewed_text = (conditions[1] if len(conditions) == 2 else text)+'\n'+task['instruction']
    facts = {'task': task, 'clauses': clauses(text), 'sentenceInventory': inventory(reviewed_text)}
    if (public/'engineering-revision.md').exists() and (public/'engineering-revision.md').read_text().strip() != task['instruction']:
        raise ValueError('Task instruction contradicts the issued revision')
    if (public/'engineering-brief.md').exists():
        facts['nominalSections'] = nominal_sections(text)
        facts['materials'] = material_conditions(text)
        facts['zones'] = rows(public/'load-zones.csv'); facts['panels'] = rows(public/'panels.csv') if (public/'panels.csv').exists() else []
        if task['kind'] == 'project':
            facts.update(designOptions=rows(public/'design-options.csv'), designGroups=rows(public/'design-groups.csv'),
                         interfaces=rows(public/'interfaces.csv'), metricScopes=task['metricScopes'],
                         reportingContract=reporting_contract((public/'tool-contract.md').read_text()))
    if 'analysisParameters' in task: facts['analysisParameters'] = task['analysisParameters']
    if (public/'excitation.csv').exists(): facts['excitation'] = rows(public/'excitation.csv')
    if 'analysisParameters' in facts: facts['dynamicParameters'] = analysis_parameters(facts['analysisParameters'], facts.get('excitation', []))
    facts['inputs'] = [{'path': str(p), 'sha256': sha(p)} for p in sorted(public.rglob('*')) if p.is_file()]
    facts['reader'] = {'privateFilesRead': 0, 'manifestFilesRead': 0, 'geometryMethod': 'original natural blueprint; unchanged-geometry binding is audited separately', 'readInputs': sorted(_READS)}
    dest = output/'parsed.json'; dest.write_text(json.dumps(facts, ensure_ascii=False, indent=2)+'\n')
    return {'caseId': task['caseId'], 'turnId': task['turnId'], 'parsedSha256': sha(dest), 'inputFiles': len(facts['inputs'])}
