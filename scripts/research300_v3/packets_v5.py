"""Engineering conditions, with original structures and no solution recipe."""
from copy import deepcopy
import csv
import io
from pathlib import Path
from .documents import write
from .baseline_public_v5 import preserve, public_scopes
from .structures_v5 import resized, GROUPS


def table(path, headings, rows, language=None):
    out = io.StringIO(); w = csv.writer(out, lineterminator='\n')
    zh = {'group': '设计组', 'option': '档位', 'section': '截面', 'width_mm': '宽 (mm)', 'depth_mm': '高 (mm)',
          'role': '所属', 'members': '构件', 'upper_support': '上部支点', 'primary_node': '主体节点',
          'zone': '分区', 'start_X_m': 'X 起点 (m)', 'end_X_m': 'X 终点 (m)', 'width_m': '原受荷宽度 (m)',
          'D_kN_m2': 'D (kN/m²)', 'Q_kN_m2': 'Q (kN/m²)', 'W_kN_m2': 'W (kN/m²)',
          'panel': '板块', 'span': '梁跨', 'i_node': 'i 节点', 'j_node': 'j 节点', 'interior_nodes': '原跨内节点',
          'x0_m': '板 X 起点 (m)', 'x1_m': '板 X 终点 (m)', 'y0_m': '板 Y 起点 (m)', 'y1_m': '板 Y 终点 (m)',
          'z_m': '板标高 (m)', 'system': '导荷方式', 'thickness_mm': '板厚 (mm)',
          'unit_weight_kN_m3': '重度 (kN/m³)', 'finish_kN_m2': '面层 (kN/m²)', 'external_edges': '外部支承边数',
          'time_s': '时间 (s)', 'acceleration_g': '加速度 (g)'}
    english = {'group': 'Group', 'option': 'Option', 'section': 'Section', 'width_mm': 'Width (mm)', 'depth_mm': 'Depth (mm)',
               'role': 'Substructure', 'members': 'Members', 'upper_support': 'Upper support', 'primary_node': 'Primary joint',
               'zone': 'Zone', 'start_X_m': 'Start X (m)', 'end_X_m': 'End X (m)', 'width_m': 'Original tributary width (m)',
               'D_kN_m2': 'D (kN/m²)', 'Q_kN_m2': 'Q (kN/m²)', 'W_kN_m2': 'W (kN/m²)',
               'panel': 'Panel', 'span': 'Beam span', 'i_node': 'i node', 'j_node': 'j node', 'interior_nodes': 'Original interior joints',
               'x0_m': 'Panel start X (m)', 'x1_m': 'Panel end X (m)', 'y0_m': 'Panel start Y (m)', 'y1_m': 'Panel end Y (m)',
               'z_m': 'Panel elevation (m)', 'system': 'Load distribution', 'thickness_mm': 'Thickness (mm)',
               'unit_weight_kN_m3': 'Unit weight (kN/m³)', 'finish_kN_m2': 'Finishes (kN/m²)', 'external_edges': 'External bearing edges',
               'time_s': 'Time (s)', 'acceleration_g': 'Acceleration (g)'}
    def value(x):
        if isinstance(x, float): return format(x, '.12g')
        if not isinstance(x, str) or not language: return x
        if language == 'zh':
            x = {'primary': '主体', 'upper': '上部梁', 'two-way-45': '双向板（45° 线导荷）', 'WEST': '西区', 'EAST': '东区', 'Z-WEST': '西区', 'Z-EAST': '东区'}.get(x, x)
            return x.replace('OUTER', '边跨').replace('MIDDLE', '中跨')
        return {'primary': 'Primary structure', 'upper': 'Upper beam', 'two-way-45': 'Two-way panel, 45 degrees', 'WEST': 'West zone', 'EAST': 'East zone', 'Z-WEST': 'West zone', 'Z-EAST': 'East zone'}.get(x, x)
    labels = zh if language == 'zh' else english if language == 'en' else {}
    w.writerow([labels.get(k, k) for k in headings]); w.writerows([[value(v) for v in row] for row in rows]); write(path, out.getvalue())


def render(folder, case, ref, ordinal, baseline=None):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    en = case['language'] == 'en'; text = lambda zh, english: english if en else zh
    project = ref['kind'] == 'project'
    row = ref if project or ref['kind'] != 'analysis' else ref['scenarios'][0]
    source = row['loadSource']; rules = source['rules']
    task = {'caseId': case['id'], 'turnId': f't{ordinal}', 'family': case['family'], 'designedLevel': case['level'],
            'engine': 'OpenSees', 'kind': ref['kind'], 'title': case['title'], 'answerFile': 'answer.json'}
    if case.get('sourceId'): task['sourceId'] = case['sourceId']
    instruction = text('按本轮工程条件完成分析或设计，提交规定的结果及真实求解记录。',
                       'Complete the analysis or design from the issued engineering conditions and report the required results with actual solver records.')
    if ordinal > 1:
        if ordinal == 2:
            r = rules['liveRevision']
            instruction = text(f'仅调整 Q：西、东区分界改为 X = {r["splitX"]:.12g} m，西、东面压比为 {r["westEastPressureRatio"]:.12g}，原总活荷载仍为 {r["totalLiveKN"]:.12g} kN。受荷几何及 D、W 不变。',
                f'Change Q only. The west/east boundary is X = {r["splitX"]:.12g} m, the west/east pressure ratio is {r["westEastPressureRatio"]:.12g}, and the original total live load remains {r["totalLiveKN"]:.12g} kN. Loaded geometry, D and W persist.')
        elif ordinal == 3:
            r = rules['addedEquipment']; location = r.get('upperJoint')
            if not location:
                from .analyses import roof_lines
                m = row['model']; roofs = [n for line in roof_lines(m) for n in line]
                location = min(roofs, key=lambda n: (abs(n['x']-r['positionX']), -n['z'], abs(n['y'])))['id']
            instruction = text(f'在{"上部" if project else "主体"}节点 {location} 增加设备恒载 {r["weightKN"]:.12g} kN，沿全局 -Z，仅计入 D。保留第 2 轮 Q 分区及其他输入。',
                f'Add an equipment dead load of {r["weightKN"]:.12g} kN in global -Z at {"upper" if project else "primary"} node {location}, in D only. Retain turn-2 Q zoning and all other inputs.')
        else:
            instruction = text('仅将 Q 恢复为首轮面压分区；保留第 3 轮设备恒载及其他未撤销输入。',
                               'Restore only Q to its initial pressure zoning. Retain the turn-3 equipment dead load and all other unretracted inputs.')
        write(folder/'engineering-revision.md', instruction+'\n')
    task['instruction'] = instruction
    if project:
        task.update(integration=ref['integration'], constraints=ref['constraints'], requirements=ref['requirements'], report=['design', 'feasible', 'volume', 'metrics', 'transfers', 'jobIdsByModel'])
    elif ref['kind'] == 'analysis':
        task.update(scenarios=[s['id'] for s in ref['scenarios']], selections=row['selections'], report=['jobIdsByScenario', 'metrics']+(['relativeChangeWhenRequested'] if len(ref['scenarios']) == 2 else []))
    else:
        task.update(requests=[{k: v for k, v in q.items() if k not in ('value', 'tolerance', 'time')} for q in ref['requests']], reportIds=ref['reportIds'], requireShapes=ref.get('requireShapes', False), reportMassTotal=True)
        params = deepcopy(ref['parameters']); motion = params.pop('groundMotion', None)
        if motion is not None and ordinal == 1:
            table(folder/'excitation.csv', ['time_s', 'acceleration_g'], [(i*params['timeStep'], v) for i, v in enumerate(motion)], case['language']); params['groundMotionFile'] = 'excitation.csv'
        if ordinal == 1: task['analysisParameters'] = params
    if ordinal == 1:
        models = {r: ref[r+'Template'] for r in ('primary', 'upper')} if project else {'primary': row['model']}
        baseline = baseline or Path(__file__).resolve().parents[2]/'corpora/research300-v3-v4'
        original_geometry = preserve(folder, case, ref, baseline)
        active = ('Q', 'W') if source['kind'] == 'panel-edges' else ('D', 'Q', 'W')
        widths = source['kind'] != 'panel-edges' and any('widthM' in z for z in rules['zones'])
        table(folder/'load-zones.csv', ['zone', 'start_X_m', 'end_X_m']+(['width_m'] if widths else [])+[c+'_kN_m2' for c in active], [[z['id'], z['startX'], z['endX']]+([z['widthM']] if widths else [])+[z[c] for c in active] for z in rules['zones']], case['language'])
        if source['panels']:
            table(folder/'panels.csv', ['panel', 'span', 'i_node', 'j_node', 'interior_nodes', 'members', 'x0_m', 'x1_m', 'y0_m', 'y1_m', 'z_m', 'system', 'thickness_mm', 'unit_weight_kN_m3', 'finish_kN_m2', 'external_edges'], [[p['id'], p['span']['id'], *p['span']['ends'], ' '.join(p['span']['points']), ' '.join(p['span']['members']), *p['bounds'], p['levelZ'], p['system'], p['thicknessM']*1000, p['unitWeightKNPerM3'], p['finishKNPerM2'], 3] for p in source['panels']], case['language'])
        if project:
            options = []
            for opt in ref['catalog']:
                for role in ('primary', 'upper'):
                    m = resized(ref[role+'Template'], dict.fromkeys(GROUPS, opt['id']), role, ref['designGroups'], ref['catalog'])
                    for g in ref['designGroups']:
                        if g['model'] != role: continue
                        used = {e['section'] for e in m['elements'] if e['id'] in g['members']}
                        for s in m['sections']:
                            if s['id'] in used: options.append([g['id'], opt['id'], s['id'], s['shape']['B'], s['shape']['H']])
            table(folder/'design-options.csv', ['group', 'option', 'section', 'width_mm', 'depth_mm'], options, case['language'])
            table(folder/'design-groups.csv', ['group', 'role', 'members'], [[g['id'], g['model'], ' '.join(g['members'])] for g in ref['designGroups']], case['language'])
            table(folder/'interfaces.csv', ['upper_support', 'primary_node'], [[r['upperSupport'], r['primaryJoint']] for r in ref['interface']], case['language'])
            task['metricScopes'] = public_scopes(ref['metricSpecifications'])
        lines = [text('## 工程条件', '## Engineering conditions'),
            text('采用线弹性小位移杆系。梁柱刚接，轴力杆可受拉、受压；构件连接、分段、支座及材料见各子结构的施工记录。未标注交点不连接。楼板及条带只提供荷载和质量，不提供刚度。', 'Use linear elastic members with small displacements. Beam-column joints are rigid; axial bars carry tension and compression. Construction records define member connections, segments, supports and materials for each substructure. Unmarked crossings are not connected. Panels and strips contribute loads and mass, with no stiffness.'),
            text('全局 Z 轴向上。connection-details.json 中每种支承细节列出的全局自由度受约束，其余开放；joint-details.csv 指定各节点的细节。construction-runs.csv 中各段保留独立身份，forward、reverse 分别表示杆件 i 至 j 与路径同向、反向。图纸为示意布置，尺寸键为权威尺寸。', 'Global Z is upward. Each connection-details.json support detail restrains its listed global degrees of freedom and leaves the others free; joint-details.csv assigns details to joints. Each construction-runs.csv segment keeps its identity; forward and reverse give its i-to-j direction relative to the path. Drawing layouts are schematic; dimension keys govern.'),
            text('局部轴为右手系，杆轴沿 i 至 j；二维局部 2 轴沿全局 Y。三维局部 2 轴为参考向量与杆轴的叉积方向，局部 3 轴补成右手系。参考向量见 section-reference-planes.json；未列杆件采用格式默认约定。正截面转角以杆轴为正轴，由局部 2 轴转向局部 3 轴。', 'Local axes are right-handed, with the member axis from i to j. Planar local axis 2 is global Y. Spatial local axis 2 is the reference vector crossed with the member axis; local axis 3 completes the triad. section-reference-planes.json gives reference vectors; unlisted members use schema defaults. Positive section rotation takes local axis 2 toward local axis 3 about the positive member axis.'),
            text('## 荷载与组合', '## Loads and combinations'),
            text('构件自重计入 D。自动重力关闭，重力作用为所属工况内的外加荷载；重力加速度为 9.80665 m/s²。梁柱自重沿杆均布，轴力杆自重由两端各承担一半。', 'Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member; each axial-bar end carries half its gravity.'),
            text('组合为 SERVICE = D + Q、WIND = D + 0.5Q + W、REVERSE = D + 0.25Q − W。指标覆盖规定的全部组合。', 'The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.')]
        if source['kind'] == 'panel-edges':
            lines += [text('panels.csv 给出水平双向板及受荷边梁，按 45° 线导荷；另三边由本子结构以外的支承承担，不向本子结构传力。板自重及面层属于 D；Q、W 面压及其 X 分区见 load-zones.csv，W 向上。板厚、重度和面层为板 D 的依据。', 'The panels.csv schedule defines horizontal two-way panels and loaded edge beams, with 45-degree tributary boundaries. The other three edges have external bearings and transfer no force into this substructure. Panel gravity and finishes belong to D. The load-zones.csv schedule gives Q and upward W pressures and X zones. Thickness, unit weight and finishes define panel D.'),
                text('Q 调整保持表列整块板的初始活荷载总合力，含外部支承承担的部分。板的受荷边界不随 Q 分界移动。', 'Revised Q preserves the initial total live load on the entire listed panels, including tributaries carried by external bearings. Panel tributaries persist when the Q boundary moves.')]
        elif source['kind'] == 'original-upper-strips':
            lines.append(text('上部梁承受 load-zones.csv 的原受荷条带。D、Q 按水平投影面积沿全局 -Z；W 按实际条带面积沿向上的表面法线，各区宽度固定。', 'The upper beam carries the original load-zones.csv strips. D and Q act downward on projected horizontal area; W acts on actual strip area in the upward surface-normal direction. Zoned widths are fixed.'))
        else:
            lines.append(text('外加荷载保留原结构的集中条带作用。同一 Y 线上相邻支点承担其间条带荷载的静力等效力，不保留端弯矩。D、Q 按水平投影面积沿全局 -Z，W 按实际面积沿向上的表面法线。面压及 X 分区见 load-zones.csv。', 'External actions retain the original lumped-strip model. Adjacent bearings on each Y line carry statically equivalent forces of the intervening strip, without end moments. D and Q act downward on projected horizontal area; W acts on actual area in the upward surface-normal direction. The load-zones.csv schedule gives pressures and X zones.'))
        load_model_geometry = models['upper' if project else 'primary']
        if source['kind'] != 'panel-edges':
            from .analyses import roof_lines
            sloping = any(abs(a['z']-b['z']) > 1e-9 for line in roof_lines(load_model_geometry) for a, b in zip(line, line[1:]))
            if not sloping:
                lines = [line.replace('D、Q 按水平投影面积沿全局 -Z；W 按实际条带面积沿向上的表面法线，各区宽度固定。', 'D、Q 沿全局 -Z，W 为向上的面压，均按水平条带面积；各区宽度固定。').replace('D、Q 按水平投影面积沿全局 -Z，W 按实际面积沿向上的表面法线。', 'D、Q 沿全局 -Z，W 为向上的面压，均按水平条带面积。').replace('D and Q act downward on projected horizontal area; W acts on actual strip area in the upward surface-normal direction.', 'D and Q act downward; W is upward pressure, all on horizontal strip area.').replace('D and Q act downward on projected horizontal area; W acts on actual area in the upward surface-normal direction.', 'D and Q act downward; W is upward pressure, all on horizontal strip area.') for line in lines]
        if case['family'] != 'INT' and len(ref.get('scenarios', [])) != 2:
            lines = [line for line in lines if not line.startswith(('Q 调整保持', 'Revised Q preserves'))]
        # Axis statements apply only to the actual dimensions in this case.
        lines = [line for line in lines if not line.startswith(('局部轴为右手系', 'Local axes are right-handed'))]
        if any(m['coordinate_system']['dimension'] == '2d' for m in models.values()):
            lines.append(text('平面子结构的局部轴为右手系，杆轴沿 i 至 j，局部 2 轴沿全局 Y。',
                'Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.'))
        if any(m['coordinate_system']['dimension'] == '3d' for m in models.values()):
            lines.append(text('空间子结构的局部轴为右手系，杆轴沿 i 至 j，局部 2 轴为参考向量与杆轴的叉积方向，局部 3 轴补成右手系。参考向量见 section-reference-planes.json；未列杆件在杆轴竖向方向余弦绝对值大于 0.9 时采用全局 X，否则采用全局 Z。正截面转角以杆轴为正轴，由局部 2 轴转向局部 3 轴；截面宽、高分别沿转动后的局部 2、3 轴。',
                'Spatial substructures use right-handed axes, with the member axis from i to j. Local axis 2 is the reference vector crossed with the member axis; local axis 3 completes the triad. section-reference-planes.json gives reference vectors; unlisted members use global X when the absolute vertical direction cosine exceeds 0.9, and global Z otherwise. Positive section rotation takes local axis 2 toward local axis 3 about the member axis. Width and depth follow the rotated local axes 2 and 3.'))
        if not project and source['kind'] != 'panel-edges':
            if rules.get('stripWidthM') is not None:
                lines.append(text(f'原条带宽度为 {rules["stripWidthM"]:.12g} m。', f'The original strip width is {rules["stripWidthM"]:.12g} m.'))
            else:
                lo, hi = rules['planEdgesY']; lines.append(text(f'原条带平面边界为 Y = {lo:.12g} m 和 Y = {hi:.12g} m；相邻 Y 线以中线分担受荷面积。', f'The original strip plan edges are Y = {lo:.12g} m and Y = {hi:.12g} m; adjacent Y lines share area at their midline.'))
        if not project:
            lines.append(text('原条带支点指每个 X/Y 位置的最高原节点，仅包括同一 Y 线上至少有两个这类节点的线。', 'The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.'))
            a = rules['horizontalAction']
            lines.append(text(f'原条带支点中 Z 最高的全部节点均分 W 水平合力 Fx = {a["fxKN"]:.12g} kN'+(f'、Fy = {a["fyKN"]:.12g} kN' if a['fyKN'] else '')+'。', f'All highest-Z original strip bearings share the W horizontal resultant equally: Fx = {a["fxKN"]:.12g} kN'+(f', Fy = {a["fyKN"]:.12g} kN' if a['fyKN'] else '')+'.'))
        if project:
            if ref['integration'] == 'rigid':
                lines.append(text('刚接时，上部所在 Y 平面与四个主体接口共同的 Y 平面重合，X、Z 沿用上部定位。刚接整体中，上部内部节点的平面外约束只在二维整体中适用；空间整体中不适用。二维整体中，主体纯轴力接口节点的 ry 为自由转角；其余原主体约束保留。',
                    'In a rigid assembly, the upper Y plane coincides with the common Y plane of the four primary interfaces; upper X and Z positions remain as issued. In a rigid assembly, upper internal out-of-plane restraints apply only to a planar assembly. Spatial assemblies have no such restraints. In a planar assembly, ry is free at axial-only primary interface joints; the other original primary restraints remain.'))
            lines += [text('## 连接与设计', '## Connections and design'),
                text('上部梁支承于 interfaces.csv 的主体节点，采用单向传力，主体变形不反馈上部。transfers 的 fx、fz 为上部支座的全局反力，单位 kN。' if ref['integration'] == 'one-way' else 'interfaces.csv 每对节点刚接，平移与转角相容。接口不是对地支座，整体对地支承仅来自主体，上部支承表只表示脱离主体时的支承构造。transfers 为共同接口的 ux、uz，单位 m。', 'The upper beam bears on interfaces.csv primary joints, with one-way force transfer and no displacement feedback. The transfers fields fx and fz are upper global support reactions, in kN.' if ref['integration'] == 'one-way' else 'Each node pair in interfaces.csv is rigidly connected, with compatible translations and rotations. Interfaces are not ground supports; ground supports come only from the primary. The upper support schedule describes its detached bearing arrangement. The transfers report gives common-interface ux and uz, in m.'),
                text('G0、G1、G2 分别为原上部梁的左、中、右跨，G3 为原主体全部构件，具体成员见 design-groups.csv。材料与截面中的尺寸为名义模板；各组从 design-options.csv 的 5 档中独立选择，组内构件采用选项尺寸，选项尺寸和性质为权威值。满足全部约束时以总体积最小为目标；无可行解时以最大约束利用率最小为目标。并列最优均接受。', 'G0, G1 and G2 are the original upper left, middle and right spans; G3 contains all original primary members. The design-groups.csv schedule lists membership. The Materials and sections section gives nominal templates. Choose one of the five design-options.csv options independently per group; group members use the chosen option dimensions; its dimensions and properties govern. Minimize total volume subject to all constraints. If infeasible, minimize maximum constraint utilization. Any tied optimum is accepted.'),
                text('上部相对挠度限值为 L/400。metric-scopes.json 列出原有跨端及检查节点。相对挠度只计位移增量，不计初始拱度；按检查点在初始跨端弦上的正交投影比例，对两端竖向位移线性插值，再取检查点竖向位移的差值并除以初始跨端距离 L。只检查表列原节点。', 'The upper relative-deflection limit is L/400. The metric-scopes.json field lists original span ends and checking joints. Relative deflection uses displacement increments and excludes initial camber. Interpolate endpoint vertical displacements using the joint orthogonal projection onto the initial endpoint chord; take the joint vertical-displacement difference and divide by initial endpoint distance L. Only listed original nodes are checked.'),
                text('主体竖向使用性限值为 L/400，按 metric-scopes.json 的 referenceLengthM 和参考支点连线检查表列全部节点；参考支点位移按节点初始 X 坐标线性插值或外推；两参考支点相同时取该支点位移。primaryVertical 为带符号相对竖向位移除以 L。此全局检查为本题对规范挠度概念的采用方式。', 'Primary vertical serviceability is L/400, using metric-scopes.json referenceLengthM and the reference-bearing chord at all listed joints. Interpolate or extrapolate bearing displacements linearly in initial X. A repeated bearing supplies its own displacement. Metric primaryVertical is signed relative vertical displacement divided by L. This global check is the project adoption of the code deflection concept.'),
                text('主体有竖直柱时，层间位移角限值为 1/550，检查表列柱上下端水平相对位移除以柱高；三维取位移差的欧氏范数，二维取 X 向差的绝对值。无竖直柱时采用项目横向使用性限值 L/500，按参考支点连线及 L 检查水平相对位移。primaryLateral 为控制比值。', 'For primaries with vertical columns, interstory drift is limited to 1/550 at listed column ends: relative horizontal displacement divided by column height, using its Euclidean norm in space or absolute X difference in a plane. Otherwise the project horizontal serviceability limit is L/500, referenced to the bearing chord and L. Metric primaryLateral reports the governing ratio.'),
                text('主体杆端弹性正应力的项目限值为 160 MPa。应力为轴向应力与各主轴最外缘弯曲应力绝对值之和；二维仅含平面内弯曲，轴力杆只含轴向应力。primaryEndAction 报告控制杆端，component 为 elastic-normal-stress。本题不验算稳定、抗震承载力及连接强度。', 'The project elastic normal-stress limit at primary member ends is 160 MPa. Sum absolute axial stress and extreme-fiber bending stresses about the principal axes; planar members include only in-plane bending and axial bars only axial stress. Metric primaryEndAction reports the governing end, with component elastic-normal-stress. Stability, seismic strength and connection strength are outside this task.')]
            a = rules['equipmentAction']
            lines.append(text(f'主体另受 W 设备力，X = {a["positionX"]:.12g} m，Fx = {a["fxKN"]:.12g} kN'+(f'、Fy = {a["fyKN"]:.12g} kN' if a['fyKN'] else '')+'，按杠杆原理由其两侧最近的两个传力节点承担；传力节点为 interfaces.csv 的主体节点。', f'The primary also carries a W equipment force at X = {a["positionX"]:.12g} m: Fx = {a["fxKN"]:.12g} kN'+(f', Fy = {a["fyKN"]:.12g} kN' if a['fyKN'] else '')+'. The nearest transfer joints on either side carry it by the lever rule; these are interfaces.csv primary joints.'))
        elif ref.get('massRule'):
            lines.append(text('动力质量采用重力荷载代表值，活荷载组合值系数为 0.5。采用节点集中质量：杆件及其承担的重力等效于两端节点的力，保持合力和一阶矩，不保留端弯矩。质量只参与 X 向惯性，X 向固定节点不计入参与质量；不另从密度自动生成质量。参数见 analysis-parameters.json。', 'Dynamic mass uses representative gravity load with a live-load combination value coefficient of 0.5. Use nodal lumped mass: members and their carried gravity are equivalent to end-node forces, preserving resultant and first moment, without end moments. Only X inertia participates; omit X-fixed nodes from participating mass. No additional density-generated mass is present. See analysis-parameters.json.'))
        elif len(ref.get('scenarios', [])) == 2:
            r = ref['scenarios'][1]['loadRules']['liveRevision']
            lines.append(text(f'baseline 为初始状态；relocated 仅调整 Q，分界 X = {r["splitX"]:.12g} m，西、东面压比 {r["westEastPressureRatio"]:.12g}，原总活荷载 {r["totalLiveKN"]:.12g} kN。D、W 及其他输入相同。', f'Scenario baseline is the initial state. In relocated, change Q only: boundary X = {r["splitX"]:.12g} m, west/east pressure ratio {r["westEastPressureRatio"]:.12g}, original total live load {r["totalLiveKN"]:.12g} kN. D, W and other inputs are identical.'))
        if case.get('sourceId'):
            lines.append(text('本题保留原文献或工程改编的杆系子结构；新增荷载、截面档位及检查标准为作者题设，不代表原工程设计结论。', 'This task retains the original literature- or project-adapted member substructure. Added loads, section options and checking criteria are authored assumptions and do not certify the source project.'))
        lines.append(text('术语含义、出处及本题选择见 terminology.md。', 'See terminology.md for term meanings, sources and adopted choices.'))
        # Original natural geometry, support schedules, numbering and PNGs
        # remain authoritative. No solver-shaped geometry carrier is issued.
        lines = [line for line in lines if not line.startswith(('全局 Z 轴向上。connection-details', 'Global Z is upward. Each connection-details'))]
        lines = [line.replace('构件连接、分段、支座及材料见各子结构的施工记录。', '').replace('Construction records define member connections, segments, supports and materials for each substructure. ', '') for line in lines]
        lines = [line.replace('metric-scopes.json', 'task.json 的 metricScopes' if not en else 'task.json metricScopes').replace('analysis-parameters.json', 'task.json 的 analysisParameters' if not en else 'task.json analysisParameters') for line in lines]
        lines = [line.replace('的 referenceLengthM 和参考支点连线', '规定的参考支点连线').replace('using task.json metricScopes referenceLengthM and the reference-bearing chord', 'using the task.json metricScopes reference-bearing chord') for line in lines]
        lines = [line.replace('参考向量见 section-reference-planes.json；未列杆件', '除原截面朝向说明另有规定外，杆件').replace('section-reference-planes.json gives reference vectors; unlisted members', 'Unless the original section-orientation notes state otherwise, members') for line in lines]
        if project:
            lines.append(text('主体参考位移比的 L 为主体 X 向总投影长度；两参考支点相同时 L 为主体总高。截面选项只给宽、高，采用材料与截面一节的性质约定。', 'For primary reference-displacement ratios, L is the overall primary extent in X, or its total height when the reference bearings coincide. Section options give dimensions only; the Materials and sections conventions define their properties.'))
        types = {e['type'] for model in models.values() for e in model['elements']}
        for i, line in enumerate(lines):
            if line.startswith(('采用线弹性小位移杆系。', 'Use linear elastic members with small displacements.')):
                lines[i] = text('采用线弹性小位移分析，不考虑 P-Δ 效应、刚域和施工阶段。未标注交点不连接；荷载板及条带不提供刚度。', 'Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.')
            if line.startswith(('构件自重计入 D。', 'Member self-weight belongs to D.')):
                base = text('构件自重计入 D。自动重力关闭，重力作用为所属工况内的外加荷载；重力加速度为 9.80665 m/s²。', 'Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s².')
                if types & {'beam', 'column'}: base += text('梁柱自重沿杆均布。', ' Beam and column gravity is uniform along the member.')
                if types & {'truss', 'brace'}: base += text('轴力杆自重由两端各承担一半。', ' Each axial-bar end carries half its gravity.')
                lines[i] = base
            if project and line.startswith(('主体有竖直柱时', 'For primaries with vertical columns')):
                spatial = ref['primaryTemplate']['coordinate_system']['dimension'] == '3d'
                if ref['metricSpecifications']['primaryLateral']['kind'] == 'interstory-drift':
                    lines[i] = text('层间位移角限值为 1/550，按表列柱上下端的水平相对位移的'+('欧氏范数' if spatial else ' X 向绝对值')+'除以柱高。primaryLateral 为控制比值。', 'The interstory drift limit is 1/550: divide the '+('Euclidean norm of relative horizontal displacement' if spatial else 'absolute relative X displacement')+' at the listed column ends by column height. Metric primaryLateral reports the governing ratio.')
                else:
                    lines[i] = text('主体水平使用性限值为 L/500，按参考支点连线及 L 检查水平相对位移的'+('欧氏范数' if spatial else ' X 向绝对值')+'。primaryLateral 为控制比值。', 'The project horizontal serviceability limit is L/500: check the '+('Euclidean norm of relative horizontal displacement' if spatial else 'absolute relative X displacement')+' from the reference-bearing chord, divided by L. Metric primaryLateral reports the governing ratio.')
            lines[i] = lines[i].replace('选项尺寸和性质为权威值', '选项尺寸为权威值').replace('its dimensions and properties govern', 'its dimensions govern')
        write(folder/'engineering-brief.md', original_geometry+'\n\n'+'\n\n'.join(lines)+'\n')
        write(folder/'terminology.md', Path(__file__).with_name('TERMINOLOGY-V35.en.md' if en else 'TERMINOLOGY-V35.md').read_text())
        from .protocol_v5 import contract
        write(folder/'tool-contract.md', contract(case['language'], project=project))
    task['attachments'] = sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file())
    write(folder/'task.json', task)
