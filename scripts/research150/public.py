"""Render L1--L3 commissions with all physical inputs in engineering sheets."""
from copy import deepcopy
import csv
import json
import math
from pathlib import Path

from PIL import ImageDraw
from .drawings import Issue, number
from scripts.research300_v3.drawings_v6 import font
from scripts.research300_v3.human_drawings_v6 import mm, level


def source_loading(issue, source, caption):
    rules = source['rules']
    panels = source['panels']
    w = issue.word
    if panels:
        for start in range(0,len(panels),4):
            im,d=issue.drawing.page(w('板荷载布置 ','PANEL LOADING ')+caption,1700)
            for row,p in enumerate(panels[start:start+4]):
                a,b,c,e=p['bounds']
                top=220+row*340
                d.rectangle((250,top,1500,top+170),outline='#193649',width=3)
                d.line((250,top+170,1500,top+170),fill='#a83628',width=7)
                members=', '.join(issue.marks[i] for i in p['span']['members'])
                d.text((260,top+180),members,font=font(22),fill='#a83628')
                d.text((260,top-42),w(f'沿X起距 {mm(a-min(issue.grids["x"]))}；标高{level(p["levelZ"])}',
                                         f'From left X grid {mm(a-min(issue.grids["x"]))} mm; elev. {level(p["levelZ"])}'),font=font(23),fill='#193649')
                d.text((875,top+35),w(f'长{mm(b-a)} × 宽{mm(e-c)} mm',f'{mm(b-a)} × {mm(e-c)} mm'),font=font(26),anchor='mm',fill='#193649')
                d.text((875,top+90),w(f'厚{mm(p["thicknessM"])} mm；重度{p["unitWeightKNPerM3"]:g} kN/m³；面层{p["finishKNPerM2"]:g} kN/m²',
                                     f'{mm(p["thicknessM"])} mm thick; {p["unitWeightKNPerM3"]:g} kN/m³; finishes {p["finishKNPerM2"]:g} kN/m²'),font=font(23),anchor='mm',fill='#193649')
                d.text((1540,top+45),w('另三边外部支承','Other three edges'),font=font(22),fill='#193649')
                d.text((1540,top+90),w('双向板45°导荷','externally supported'),font=font(22),fill='#193649')
                d.text((1540,top+135),w('仅红边传给本结构','45° two-way tributaries'),font=font(22),fill='#193649')
            issue.drawing.save('panel-loads-'+caption,im)
    else:
        width=rules.get('stripWidthM')
        edges=rules.get('planEdgesY')
        lines=[w('屋面按单向条带传至同一Y线上相邻的屋面连接点；屋面连接点取同一X/Y位置的最高点。按静力等效保持合力及一阶矩。条带不提供刚度。',
                 'One-way roof strips bear on adjacent roof joints on each Y line. At each X/Y position use its highest joint. Preserve resultant and first moment; strips provide no stiffness.')]
        if width is not None:
            lines.append(w(f'受荷宽度 {width:g} m。',f'Tributary width {width:g} m.'))
        if edges:
            lines.append(w(f'屋面外缘Y={edges[0]:g}至{edges[1]:g}m；内部按相邻屋面支承线的中线划分受荷宽度。',
                           f'Roof edges Y={edges[0]:g} to {edges[1]:g} m; interior tributaries end at midlines between roof bearing lines.'))
        lines.append(w('D、Q按水平投影面积，W按实际面积沿向上表面法线；有坡度时其水平分量亦计入。',
                       'D/Q use horizontal projected area. W uses actual area and acts along the upward surface normal, including its horizontal component on slopes.'))
        issue.paragraphs('strip-loading-'+caption,w('屋面荷载布置 ','ROOF LOADING ')+caption,lines)
    revised=bool(rules.get('liveRevision'))
    active=('D','W') if revised else ('D','Q','W')
    issue.table('area-loads-'+caption,w('本轮恒载及风分区 ' if revised else '本轮面荷载分区 ',
                                      'CURRENT D/W ZONES ' if revised else 'CURRENT AREA ACTION ZONES ')+caption,
                [w('分区','Zone'),w('距左端起m','Start from left m'),w('距左端终m','End from left m'),
                 *[c+' kN/m²' for c in active]],
                [[i+1,number(z['startX']-min(issue.grids['x'])),number(z['endX']-min(issue.grids['x'])),
                  *[w('由板厚与面层确定','Slab and finishes') if c=='D' and panels else z[c] for c in active]]
                 for i,z in enumerate(rules['zones'])])
    lines=[w('构件自重计入D；g=9.80665 m/s²。双向板W向上。全部面荷载及各独立作用的范围以本轮图纸为准。',
             'Include member self-weight in D; g=9.80665 m/s². Panel W is upward. Use the current sheets for all loaded areas and independent actions.')]
    action=rules.get('horizontalAction')
    if action:
        values=', '.join(f'{axis.upper()} {action.get(axis+"KN",0):g} kN' for axis in ('fx','fy') if action.get(axis+'KN'))
        values=values.replace('FX','X').replace('FY','Y')
        lines.append(w('另有W水平合力 '+values+'，均分至最高标高处、且同一Y线上至少有两个屋面连接点的屋面连接点。',
                       'Additional W horizontal resultant '+values+'; divide equally among highest roof joints on Y lines containing at least two roof joints.'))
    revision=rules.get('liveRevision')
    if revision:
        lines.append(w(f'仅Q重新分区：分界距左端{revision["splitX"]-min(issue.grids["x"]):.10g}m；西/东面压比{revision["westEastPressureRatio"]:g}；总活荷载保持{revision["totalLiveKN"]:.10g}kN。D、W原分界保留。',
                       f'Redistribute Q only: boundary {revision["splitX"]-min(issue.grids["x"]):.10g} m from the left; west/east pressure ratio {revision["westEastPressureRatio"]:g}; retain total live load {revision["totalLiveKN"]:.10g} kN. Keep original D/W boundaries.'))
        lines.append(w('本轮Q单独采用上述分界及面压比；不采用D/W分区表的分界。',
                       'Current Q uses the separate boundary and pressure ratio above; the D/W zone boundaries do not apply to Q.'))
    eq=rules.get('addedEquipment')
    if eq:
        from scripts.research300_v3.analyses import roof_lines
        roofs=[n for line in roof_lines(issue.model) for n in line]
        n=min(roofs,key=lambda n:(abs(n['x']-eq['positionX']),-n['z'],abs(n['y'])))
        lines.append(w(f'永久设备：{issue.joint(n["id"])}，竖向向下{eq["weightKN"]:g} kN，计入D。',
                       f'Permanent equipment at {issue.joint(n["id"])}: {eq["weightKN"]:g} kN downward in D.'))
    issue.paragraphs('area-notes-'+caption,w('本轮作用说明 ','CURRENT ACTION NOTES ')+caption,lines)
    combos=[[c['id'],' + '.join(number(v)+' '+k for k,v in c['factors'].items() if v)] for c in issue.model['load_combinations']]
    issue.table('area-combinations',w('作用组合','ACTION COMBINATIONS'),[w('组合','Combination'),w('表达式','Expression')],combos)


def render(folder, case, original, ordinal):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    ref=deepcopy(original)
    row=ref['scenarios'][0] if ref['kind']=='analysis' else ref
    issue=Issue(folder,row['model'],case['language'])
    w=issue.word
    issue.geometry()
    issue.properties()
    issue.supports()
    ref['engineeringPrecision']=True
    for r in ref.get('scenarios',[ref]):
        r['model'].setdefault('metadata',{})['humanReading']=True
    public_requests=[]
    remap={q['id']:'Q'+str(i+1) for i,q in enumerate(ref.get('requests',[]))}
    request_lines=[]
    scales={}
    for q in ref.get('requests',[]):
        scales[q['unit']]=max(scales.get(q['unit'],0),abs(q['value']))
    for q in ref.get('requests',[]):
        old_id=q['id'];q['id']=remap[old_id]
        # Match the human pilot's output precision as well as its input gate.
        # Small permitted input rounding must not become a strict-output trap.
        floor=1e-8 if q['unit'] in ('m','s','Hz','tonne') else 1e-3
        q['tolerance']={'absolute':max(floor,.001*scales[q['unit']]),'relative':.005}
        if 'location' in q:
            loc=q['location']
            target=issue.joint(loc['id']) if loc['kind']=='node' else issue.marks[loc['id']]
            if loc['kind']=='member':
                e=next(e for e in row['model']['elements'] if e['id']==loc['id'])
                target+=' '+w('从','from ')+issue.joint(e['nodes'][0])+f' {loc["positionM"]:.10g} m'
            components={'ux':('X向位移','X displacement'),'uy':('Y向位移','Y displacement'),
                        'uz':('竖向位移','vertical displacement'),'Fx':('X向反力','X reaction'),
                        'Fy':('Y向反力','Y reaction'),'Fz':('竖向反力','vertical reaction'),
                        'Mx':('绕X反力矩','reaction moment about X'),
                        'My':('绕Y反力矩','reaction moment about Y'),
                        'Mz':('绕Z反力矩','reaction moment about Z'),
                        'N':('轴力','axial force'),'M2':('立面弯矩','elevation-plane moment'),
                        'M3':('另一弯矩分量','other bending component'),'T':('扭矩','torsion')}
            request_lines.append(q['id']+': '+q['selection']['id']+'; '+target+'; '+w(*components[q['component']])+'; '+q['unit'])
            public_requests.append(dict(id=q['id'],selection=q['selection'],component=q['component'],unit=q['unit']))
        else:
            path=deepcopy(q['path'])
            public_requests.append({k:deepcopy(v) for k,v in q.items() if k in ('id','unit','operation')})
            if path[0]=='modes':
                field={'period':w('周期','period'),'frequency':w('频率','frequency'),
                       'effectiveMass':w('X向有效质量','effective X mass')}[path[-1]]
                request_lines.append(q['id']+': '+w(f'第{path[1]+1}阶{field}',f'Mode {path[1]+1} {field}')+'; '+q['unit'])
            else:
                node=path[path.index('nodes')+1]
                target=issue.joint(node)
                text=w('X向位移带符号峰值及发生时刻','signed peak X displacement and its time') if q.get('operation')=='max_abs' else w(f'{(path[1]+1)*ref["parameters"]["timeStep"]:g}s时的X向位移',f'X displacement at {(path[1]+1)*ref["parameters"]["timeStep"]:g} s')
                request_lines.append(q['id']+': '+target+'; '+text+'; '+q['unit'])
    ref['reportIds']=[remap.get(q,q) for q in ref.get('reportIds',[])]
    for i,d in enumerate(ref.get('derived',[]),1):
        d['operands']=[remap.get(q,q) for q in d['operands']]
        d['id']='R'+str(i)
        operations={'max_abs':('带符号绝对最大值','signed value with greatest absolute magnitude'),
                    'max':('最大值','maximum'),'min':('最小值','minimum'),
                    'sum':('和','sum'),'difference':('差','difference')}
        request_lines.append(d['id']+': '+w(*operations[d['operation']])+' ('+', '.join(d['operands'])+'); '+d['unit']+
                             w('；同时指出控制观测项；并列可取任一。','; identify the governing observation; any actual tie is allowed.'))
    if request_lines:
        issue.paragraphs('observations',w('计算成果要求','REQUIRED OBSERVATIONS'),request_lines)
    if case['level'] in ('L1','L2'):
        issue.loads()
        control=row['model'].get('analysis_control',{})
        own=w('构件自重由本轮附图列出的外加荷载确定。', 'Member self-weight is included only as shown in the issued action sheets.')
        if control.get('self_weight'):
            own=w('另计全部构件自重，重力向下，归入D。', 'Additionally include all member self-weight downward in D.')
        brief=w(f'# 结构分析委托（第{ordinal}次）\n\n请按附图完成结构的线弹性静力分析，并提交图示位置的位移、支座反力及构件内力。\n\n结构尺寸、材料、截面、支承及荷载均见图纸。{own} 除图示条件外不计附加约束、楼板刚度及施工阶段。',
                f'# Structural analysis commission — issue {ordinal}\n\nAnalyze the issued structure under the current actions using linear elastic statics. Report displacements, support reactions and member actions at the locations on the observation sheet.\n\nThe drawings define dimensions, materials, sections, supports and actions. {own} Do not add restraints, slab stiffness or construction stages beyond the issued conditions.')
    else:
        scenarios=ref.get('scenarios',[ref])
        for i,s in enumerate(scenarios):
            source_loading(issue,s['loadSource'],str(i+1))
        brief=w(f'# 结构复核委托（第{ordinal}次）\n\n按附图建立结构计算模型，自行确定荷载及传力，完成本轮复核。楼面及屋面仅提供荷载和质量，不提供刚度。构件自重计入D，不考虑二阶效应。\n',
                f'# Structural assessment commission — issue {ordinal}\n\nBuild the calculation model from the drawings, derive actions and load transfer, and complete this assessment. Floors and roofs contribute actions and mass, with no stiffness. Include member self-weight in D and omit second-order effects.\n')
        if ref['kind']=='analysis':
            names=[s['id'] for s in ref['scenarios']]
            brief+=w('\n依次计算附图各方案（'+', '.join(names)+'），比较全部节点竖向位移、水平位移合量及全部梁柱杆端弯矩的控制值和位置；纯轴力杆系比较轴力。两方案时给出控制值绝对量的相对变化。\n',
                     '\nAssess the drawing scenarios ('+', '.join(names)+'). Find governing signed vertical displacement, horizontal displacement magnitude and beam/column end moment over the whole structure; use axial force for an axial-only system. With two scenarios report relative changes in their absolute governing values.\n')
        else:
            brief+=w('\n由D+0.5Q的重力荷载代表值确定X向集中质量，按力与一阶矩等效分配至构件两端；X向固定支点不计参与质量。质量以吨计。\n',
                     '\nDerive X-direction lumped masses from D+0.5Q gravity, distributing to member ends while conserving resultant and first moment. Omit inertia at X-fixed supports. Mass units are tonnes.\n')
            params=deepcopy(ref['parameters'])
            motion=params.pop('groundMotion',None)
            if motion is not None:
                with (folder/'excitation.csv').open('x') as f:
                    writer=csv.writer(f);writer.writerow(['time_s','acceleration_g'])
                    writer.writerows((i*params['timeStep'],v) for i,v in enumerate(motion))
                params['groundMotionFile']='excitation.csv'
            if ref['kind']=='modal':
                brief+=w(f'\n求前{params["numModes"]}阶振型、周期、频率及X向有效质量。\n',
                         f'\nFind the first {params["numModes"]} mode shapes, periods, frequencies and effective X masses.\n')
            else:
                brief+=w(f'\n沿X方向一致基底加速度激励，波形见excitation.csv（g）。计算时长{params["duration"]:g}s，步长{params["timeStep"]:g}s，阻尼比{params["dampingRatio"]:g}。\n',
                         f'\nApply uniform X base acceleration from excitation.csv (g). Duration {params["duration"]:g} s, time step {params["timeStep"]:g} s, damping ratio {params["dampingRatio"]:g}.\n')
                monitors=[]
                for key,title in [('monitorNodeIds',w('位移时程测点','Displacement-history locations')),
                                  ('monitorSupportNodeIds',w('反力时程支点','Reaction-history supports')),
                                  ('monitorElementIds',w('杆件时程','Member histories'))]:
                    values=params.get(key,[])
                    monitors.append(title+': '+('; '.join(issue.marks[x] if key=='monitorElementIds' else issue.joint(x) for x in values)))
                issue.paragraphs('history-monitors',w('时程输出位置','HISTORY OUTPUT LOCATIONS'),monitors)
    if ordinal>1:
        if case['level']=='L3':
            changes={2:('仅按图示条件重分Q，其余条件保留。','Redistribute Q as shown and retain all other conditions.'),
                     3:('保留上一轮Q重分条件，增加图示永久设备。','Retain the previous Q redistribution and add the permanent equipment shown.'),
                     4:('仅将Q恢复为初始分区；保留新增永久设备及其他条件。','Restore only Q to its original zones; retain the added permanent equipment and all other conditions.')}
            brief+=w('\n甲方变更：','\nOwner revision: ')+w(*changes[ordinal])+'\n'
        else:
            brief+=w('\n甲方复核委托：重发本轮完整图纸及成果要求，按本轮资料复核。未标示变化的项目维持原状。\n',
                     '\nOwner assessment request: the current complete sheets and observation requirements are reissued for review. Items without a shown change retain their previous conditions.\n')
    # The tool sheet is separate from the engineering commission.
    contract=Path(__file__).with_name('tool-contract.md').read_text()
    # task.json is a controller-only bait, never issued to a candidate.
    (folder/'task.json').write_text('{}\n')
    (folder/'engineering-brief.md').write_text(brief)
    (folder/'tool-contract.md').write_text(contract)
    (folder/'user-message.txt').write_text(brief+'\n\n'+contract)
    return ref,issue.pages()
