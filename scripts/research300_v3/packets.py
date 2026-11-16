"""Public engineering packets: prose first, schedules only where needed."""
from copy import deepcopy
import csv
import re

from .documents import table,write
from .wording import model_notes,load_notes,combination_notes,floor_notes,report_notes,natural,number,marks
from .presentation import regular_geometry,numbering,location,member_location,support_notes,KINDS,DOFS

TITLES=['结构概况','材料与截面','支座与连接','荷载与组合','分析要求','需要报告的结果']
def read(p):
    import json
    return json.loads(p.read_text())
def replace(p,text):
    if p.exists():p.unlink()
    write(p,text)
def support_text(node,spatial):
    from .drawings import support_kind
    kind=support_kind(node,spatial)
    from .presentation import restraint_description
    return restraint_description(node['restraints'],kind)


def packet_geometry(folder,case,ref,models):
    low=case['level'] in ['L1','L2'];facts={};node_rows=[];member_rows=[]
    for role,model in models.items():
        rules=numbering(model);regular=regular_geometry(model)
        prose=regular is not None and (low or len(rules)==2)
        facts[role]={'form':'drawing' if case['family']=='MM' else 'prose' if prose else 'schedule','regular':regular,'numbering':rules}
        if case['family']=='MM' or prose:continue
        spatial=model['coordinate_system']['dimension']=='3d'
        for n in model['nodes']:node_rows.append([{'structure':'主体','primary':'主体','upper':'上部'}[role],n['id'],*[number(n[k]) for k in 'xyz'],support_text(n,spatial)])
        for e in model['elements']:member_rows.append([{'structure':'主体','primary':'主体','upper':'上部'}[role],e['id'],*e['nodes'],KINDS[e['type']]])
    if node_rows:
        multiple=len({r[0] for r in node_rows})>1
        write(folder/'nodes.csv',table((['所属'] if multiple else [])+['编号','X (m)','Y (m)','Z (m)','支座'],[r if multiple else r[1:] for r in node_rows]))
        write(folder/'members.csv',public_wording(table((['所属'] if multiple else [])+['编号','i 节点','j 节点','类型'],[r if multiple else r[1:] for r in member_rows])))
    return facts


def named_positions(model,required):
    ns={n['id']:n for n in model['nodes']};lines=[]
    for n in model['nodes']:
        if n['id'] in required:lines.append(location(n,model)+'节点记为 '+n['id']+'。')
    for e in model['elements']:
        if e['id'] in required:lines.append(member_location(e,ns,model)+'记为 '+e['id']+'。')
    return ['，'.join(line.rstrip('。') for line in lines)+'。'] if lines else []


def required_marks(case,source):
    """Explicit output locations, plus node keys needed for mode shapes."""
    required=set()
    for turn in case['turns']:
        ref=read(source/turn['private'])
        for q in ref.get('requests',[]):
            if q.get('location'):required.add(q['location']['id'])
            for part in q.get('path',[]):
                if isinstance(part,str):required.add(part)
        if ref.get('requireShapes'):required.update(n['id'] for n in ref['model']['nodes'])
        for key in ['monitorNodeIds','monitorElementIds','monitorSupportNodeIds']:required.update(ref.get('parameters',{}).get(key,[]))
    return required


def position(n,model):return location(n,model)


def without_unused_names(text,model,required):
    ns={n['id']:n for n in model['nodes']};aliases={n['id']:position(n,model) for n in model['nodes'] if n['id'] not in required}
    aliases.update({e['id']:member_location(e,ns,model) for e in model['elements'] if e['id'] not in required})
    pattern=re.compile(r'(?<![A-Za-z0-9_-])(?:节点 |构件 )?('+ '|'.join(re.escape(k) for k in sorted(aliases,key=len,reverse=True))+r')(?![A-Za-z0-9_-])') if aliases else None
    return pattern.sub(lambda m:aliases[m[1]],text) if pattern else text


def design_notes(folder,ref):
    write(folder/'design-options.csv',table(['方案','宽度系数','高度系数'],[[c['id'],number(c['widthFactor']),number(c['depthFactor'])] for c in ref['catalog']]))
    # Groups are section families, never a list of physical response values.
    return '上部两侧跨截面 OUTER 为 G0 组，中跨截面 MIDDLE 为 G1 组，主体全部截面为 G2 组。各组从 design-options.csv 的 A、B、C 中独立选择。将名义宽、高分别乘相应系数，以 m 计四舍五入至小数点后 6 位，再换算截面尺寸并按矩形公式重算 A、Iy、Iz、J；材料和坐标不变。'


def initial(folder,case,ref,source):
    """Consume the old public facts, then remove their programmatic carriers."""
    from .rewrite import models,parameter_notes
    low=case['level'] in ['L1','L2'];selective=low or ref['kind'] in ['modal','transient'];drawing=case['family']=='MM';ms=deepcopy(models(ref));sections={k:[] for k in TITLES};required=required_marks(case,source)
    old_brief=natural((folder/'engineering-brief.md').read_text()) if (folder/'engineering-brief.md').exists() else ''
    if not low:
        for model in ms.values():
            for n in model['nodes']:n.pop('mass',None)
    # Geometry carriers from the source edition are replaced as a unit.
    for p in list(folder.rglob('*')):
        if p.is_file() and p.name not in ['task.json','tool-contract.md','excitation.csv']:p.unlink()
    for p in sorted(folder.rglob('*'),reverse=True):
        if p.is_dir() and not any(p.iterdir()):p.rmdir()
    facts=packet_geometry(folder,case,ref,ms)
    canonical={}
    for role,model in ms.items():
        f=facts[role];notes=model_notes(model,parts=True,density=not low);spatial=model['coordinate_system']['dimension']=='3d';rules=f['numbering']
        if role=='upper':notes['结构概况']=[p.replace('结构位于 X-Z 平面内','上部梁位于 X-Z 平面内') for p in notes['结构概况']]
        if selective and not low:
            rules={k:v for k,v in rules.items() if k=='nodes'};f['numbering']=rules
        if ref['kind']=='project' and role=='upper':rules={k:v for k,v in rules.items() if k=='nodes'};f['numbering']=rules
        if drawing:
            from .presentation import restraint_description
            from .drawings import support_kind
            definitions={restraint_description(n['restraints'],support_kind(n,spatial)) for n in model['nodes'] if support_kind(n,spatial)}
            notes['支座与连接'] += ['图示'+d+'。' for d in sorted(definitions)]
            from .drawings import geometry_pages,views,drawing_scale
            aliases={r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if role=='upper' else None
            path=folder if low else folder/role
            visible={'nodes':required if selective else None,'elements':required if selective else None}
            if low and any(v[3] is None for v in views(model)):visible={'nodes':None,'elements':None}
            # Rules replace repeated marks; irregular layouts keep their marks.
            if not selective:
                visible={k:set() if k in rules else None for k in ['nodes','elements']}
                if role=='upper':visible.update(nodes=set(aliases),elements=set())
            if selective and not low and 'nodes' in rules:visible['nodes']=set()
            geometry_pages(model,path,case['id'] if low else case['id']+' '+{'structure':'结构','primary':'主体','upper':'上部梁'}[role],aliases,visible=visible,language=case.get('language','zh'),scale_hint=min(drawing_scale(m)[0] for m in ms.values()))
            f['visible']=visible
            if not low:
                notes['结构概况']=[p for p in notes['结构概况'] if '层共用平面图' not in p] if 'nodes' in rules and 'elements' in rules else notes['结构概况']
                notes['结构概况'] += [r['text'] for r in rules.values()]
        else:
            notes['结构概况']=[p for p in notes['结构概况'] if '层共用平面图' not in p]
            notes['结构概况']=[p.replace('图中长度及标高','长度及标高').replace('各层标高见立面图。','').replace('标高及层高见立面尺寸。','').replace('图中仅在例外杆件上画出由 i 端指向 j 端的箭头。','') for p in notes['结构概况']]
            if f['form']=='prose':
                notes['结构概况'].insert(1,f['regular']['text'])
                if not low:notes['结构概况'] += [r['text'] for r in rules.values()]
                notes['支座与连接']=[p.replace('平面内约束按图示支座采用。','平面内约束按以下说明采用。') for p in notes['支座与连接'] if '另约束' not in p and '支座按图示' not in p]
                if not spatial and not any('所有节点均约束' in p for p in notes['支座与连接']):notes['支座与连接'].insert(0,'所有节点均约束 uy、rx、rz，平面内约束按以下说明采用。')
                notes['支座与连接']+=support_notes(model)
                from .drawings import forward
                if any(not forward(e,{n['id']:n for n in model['nodes']}) for e in model['elements']):
                    ns={n['id']:n for n in model['nodes']}
                    notes['结构概况'].append('以下构件的 i 端与默认方向相反：'+marks(e['id'] for e in model['elements'] if not forward(e,ns))+'。')
            else:
                notes['结构概况']=[p for p in notes['结构概况'] if ' i 端' not in p and not re.search(r'所有杆件均为|杆件为|竖杆为',p)]
                multiple=sum(v['form']=='schedule' for v in facts.values())>1
                notes['结构概况'].append('节点位置和支座见 nodes.csv，构件连接及 i、j 端见 members.csv'+('；两表的“所属”区分各子结构。' if multiple else '。'))
                notes['支座与连接']=[p.replace('平面内约束按图示支座采用。','平面内约束按节点表采用。') for p in notes['支座与连接'] if '另约束' not in p and '支座按图示' not in p]
        if selective and not drawing and f['form']=='prose':
            if low and 'nodes' in rules:notes['结构概况'].append(rules['nodes']['text'])
            notes['结构概况']+=named_positions(model,{n for n in required if n not in {p['id'] for p in model['nodes']} or 'nodes' not in rules})
            if low and rules.get('nodes',{}).get('order')=='grid-name' and 'elements' in rules:notes['结构概况'].append(rules['elements']['text'])
        if role=='upper' and ms['primary']['coordinate_system']['dimension']=='3d':notes['支座与连接']=[p.replace('所有节点均约束','上部梁各节点均约束') for p in notes['支座与连接']]
        canonical[role]=deepcopy(notes)
        for category,paragraphs in notes.items():
            text='\n\n'.join(paragraphs)
            if selective and f['form']!='schedule':text=without_unused_names(text,model,set() if category=='支座与连接' and f['form']=='prose' else required)
            if f['form']=='schedule':
                ns={n['id']:n for n in model['nodes']}
                for e in model['elements']:text=text.replace(member_location(e,ns,model),'构件 '+e['id'])
            prefix='### '+{'primary':'主体','upper':'上部梁'}[role]+'\n\n' if ref['kind']=='project' else ''
            sections[category].append(prefix+text)
    if low:
        model=ms['structure'];sections['荷载与组合']=[load_notes(model['load_cases'],model)+'\n'+floor_notes(model.get('metadata',{})),combination_notes(model['load_combinations'])]
        if facts['structure']['form']!='schedule':sections['荷载与组合'][0]=without_unused_names(sections['荷载与组合'][0],model,set())
        else:
            ns={n['id']:n for n in model['nodes']}
            for e in model['elements']:sections['荷载与组合'][0]=sections['荷载与组合'][0].replace(member_location(e,ns,model),'构件 '+e['id'])
    else:
        from .wording import zone_notes
        rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules']
        load_text=zone_notes(rules,{e['type'] for m in ms.values() for e in m['elements']},ms.get('upper',ms.get('structure')))
        combinations=combination_notes(next(iter(ms.values()))['load_combinations'])
        sections['荷载与组合'] += [combinations,load_text] if ref['kind']=='project' else [load_text,combinations]
        if ref['kind']=='project':
            paragraphs=old_brief.split('\n\n')
            if ref['integration']=='rigid':
                if ms['primary']['coordinate_system']['dimension']=='2d':paragraphs[4]=paragraphs[4].replace('平面上部接入空间主体时，其内部节点的六个自由度全部开放。','')
                if ms['primary']['coordinate_system']['dimension']=='3d' or not any(e['type'] in ['truss','brace'] for e in ms['primary']['elements']):paragraphs[4]=paragraphs[4].replace('二维主体的纯轴力节点若原为消除无刚度自由度而固定 ry，则在连接上部梁的接口处开放 ry，其余主体约束保持不变。','')
            for category,index in [('分析要求',3),('支座与连接',4)]:
                sections[category].append(paragraphs[index].replace('load-zones.json 中的分区面荷载','本节给出的分区面荷载').replace('承受 本节','承受本节').replace('接口表对应的主体节点','以下对应的主体节点').replace('接口表中每对节点','以下对应的每对节点').replace('按图示支座','按本题支座条件'))
            primary_types={e['type'] for e in ms['primary']['elements']};label='主体'+('梁柱' if primary_types>={'beam','column'} else '梁' if 'beam' in primary_types else '柱' if 'column' in primary_types else '杆件')
            sections['分析要求']=[p.replace('主体只有轴力杆时比较 N，含梁柱时比较 M2、M3','主体杆件比较 N' if not primary_types&{'beam','column'} else label+'杆端比较 M2、M3').replace('主体梁柱的所有杆端截面',label+'的所有杆端截面') for p in sections['分析要求']]
            sections['材料与截面'].append(design_notes(folder,ref))
            sections['支座与连接'].append('上部支点与主体节点一一对应：'+'；'.join(r['upperSupport']+' 对应 '+r['primaryJoint'] for r in ref['interface'])+'。')
        elif ref['kind']=='analysis' and len(ref['scenarios'])>1:
            r=ref['scenarios'][1]['loadRules']['liveRevision'];sections['荷载与组合'].append(f'方案 relocated（答题卡中的方案名）只调整 Q：以 X = {number(r["splitX"])} m 为界，西、东面压之比为 {number(r["westEastPressureRatio"])}，活荷载总量仍为 {number(r["totalLiveKN"])} kN。D、W、自重和其余输入不变。')
        if ref.get('massRule'):sections['分析要求'].append('质量由 D + '+number(ref['massRule']['fractionQ'])+'×Q 的重力荷载除以 g 计算。梁柱自重产生的质量按两端各一半分配；X 向固定节点不计入参与质量，不再由材料密度自动生成质量。')
    if ref.get('parameters'):
        params=deepcopy(ref['parameters'])
        if 'groundMotion' in params:
            motion=params.pop('groundMotion')
            replace(folder/'excitation.csv',table(['时间 (s)','加速度 ('+params.get('groundMotionUnit','m/s²')+')'],[[number(i*params['timeStep']),number(v)] for i,v in enumerate(motion)]))
            params['groundMotionFile']='excitation.csv'
        params.pop('direction',None) if ref.get('massRule') else None
        sections['分析要求'].append(parameter_notes(params))
    if ref['kind']=='project':
        for category,paragraphs in sections.items():
            if len(paragraphs)<2 or not all(p.startswith('### ') for p in paragraphs[:2]):continue
            pieces=[p.split('\n\n',1) for p in paragraphs[:2]]
            bodies=[[v.strip() for v in re.split(r'(?<=。)',p[1]) if v.strip()] for p in pieces]
            common=list(dict.fromkeys(p for p in bodies[0]+bodies[1] if p in bodies[0] and p in bodies[1] or p.startswith('矩形截面的扭转常数')))
            sections[category]=list(dict.fromkeys(common))+paragraphs[2:]+[pieces[i][0]+'\n\n'+'\n\n'.join(p for p in body if p not in common) for i,body in enumerate(bodies) if any(p not in common for p in body)]
    # Connection conventions apply once to the whole question.
    if ref['kind']=='project':
        for i,p in enumerate(sections['支座与连接']):sections['支座与连接'][i]=re.sub(r'(?:梁柱连接|梁端连接|柱端连接)未注明释放时为刚接。','',p)
        types={e['type'] for m in ms.values() for e in m['elements']}
        if types&{'beam','column'}:sections['支座与连接'].insert(0,('梁柱连接' if types>={'beam','column'} else '梁端连接' if 'beam' in types else '柱端连接')+'未注明释放时为刚接。')
    if re.search(r'\d+ 层',str(sections)):
        columns=any(e['type']=='column' for m in ms.values() for e in m['elements']);beams=any(e['type']=='beam' for m in ms.values() for e in m['elements'])
        sections['结构概况'].insert(0,'第 n 层指自下而上第 n 层柱及其顶部的梁和节点，柱底为第 0 层。' if columns else '第 n 层指自下而上第 n 个层间及其顶部的杆件和节点，最低层底为第 0 层。')
        if columns and not beams:sections['结构概况'][0]=sections['结构概况'][0].replace('梁和节点','节点')
    sections['需要报告的结果'].append(report_notes(read(folder/'task.json')))
    replace(folder/'engineering-brief.md',public_wording('\n\n'.join('## '+k+'\n\n'+'\n\n'.join(p.strip() for p in v) for k,v in sections.items())+'\n'))
    if low:
        task=read(folder/'task.json');form=facts['structure']['form']
        task['instruction']={'prose':'根据文字说明建立模型，完成指定分析。','schedule':'根据文字说明和明细表建立模型，完成指定分析。','drawing':'根据图纸和文字说明建立模型，完成指定分析。'}[form]+'报告结果时保留正负号，写明单位和求解作业编号（jobId）。'
        replace(folder/'task.json',task)
    return facts,canonical


def revision(folder,case,ref,source,previous):
    """Replace array-index patches by engineering edits to named locations."""
    path=source/'change-order.json';lines=[]
    if path.exists():
        order=read(path)
        for op in order['operations']:
            action=op['op']
            if action=='scale-load-case':
                settlement=any(l['type']=='displacement' for c in previous['model']['load_cases'] for l in c['loads'])
                lines.append(f'将 {op["caseId"]} 工况中的外加荷载乘以 {number(op["factor"])}'+('，支座位移不变。' if settlement else '。'))
            elif action=='restore-load-case':lines.append(f'将 {op["caseId"]} 工况恢复为第 {op.get("fromTurn","t1")[1:]} 轮的荷载。')
            elif action=='resize-section':
                if 'propertiesFactor' in op:lines.append(f'将截面 {op["sectionId"]} 的各项截面性质乘以 {number(op["propertiesFactor"])}。')
                else:
                    w,h=op['widthFactor'],op['depthFactor']
                    change=('高度乘以 '+number(h)+'，宽度不变') if w==1 else ('宽度乘以 '+number(w)+'，高度不变') if h==1 else '宽、高分别乘以 '+number(w)+'、'+number(h)
                    lines.append(f'将矩形截面 {op["sectionId"]} 的{change}，按新尺寸重算截面性质。')
            elif action in ['replace','remove']:
                # The state diff below coalesces index edits into physical edits.
                continue
            else:raise ValueError('Unrendered change: '+action)
        if any(o['op'] in ['replace','remove'] for o in order['operations']):
            target=ref['model'];old=previous['model']
            for key in ['nodes','elements','materials']:
                aa={x['id']:x for x in old[key]};bb={x['id']:x for x in target[key]}
                removed=set(aa)-set(bb)
                if removed:
                    label={'nodes':'节点','elements':'构件','materials':'材料'}[key]
                    if case['family']=='MM' or regular_geometry(old) is not None:
                        descriptions=[location(aa[n],old) if key=='nodes' else member_location(aa[n],{p['id']:p for p in old['nodes']},old) if key=='elements' else n for n in sorted(removed)]
                    else:descriptions=sorted(removed)
                    lines.append('删除'+label+' '+marks(descriptions)+'。')
                for ident,row in bb.items():
                    if ident not in aa:raise ValueError('New row requires explicit rendering')
                    before=aa[ident]
                    if key=='nodes':
                        for k in 'xyz':
                            if before[k]!=row[k]:lines.append(f'将节点 {ident} 的 {k.upper()} 坐标改为 {number(row[k])} m。')
                    if key=='materials':
                        for k in ['E','G']:
                            if k=='G' and 'nu' in row and abs(row['G']/(row['E']/(2*(1+row['nu'])))-1)<=1e-12:continue
                            if before[k]!=row[k]:lines.append(f'将材料 {ident} 的 {k} 改为 {number(row[k])} MPa。')
                        if before.get('name')!=row.get('name'):lines.append(f'材料 {ident} 的牌号改为 {row["name"]}。')
                    if key=='elements':
                        assert all(before.get(k)==row.get(k) for k in ['nodes','type','section','material','rotation_angle','releases']),(case['id'],ident)
            old_loads={c['id']:c for c in old['load_cases']}
            for c in target['load_cases']:
                if c==old_loads[c['id']]:continue
                retained=[l for l in old_loads[c['id']]['loads'] if l.get('node') not in {n['id'] for n in old['nodes']} - {n['id'] for n in target['nodes']} and l.get('element') not in {e['id'] for e in old['elements']} - {e['id'] for e in target['elements']}]
                if retained==c['loads']:
                    lines.append(c['id']+' 工况中作用于所删节点和构件的荷载随之取消。');continue
                # Only these revised loads are issued; all other cases persist.
                lines.append('以以下荷载替换 '+c['id']+' 工况原有外加荷载：\n\n'+load_notes([c],target).strip())
    task=read(folder/'task.json')
    if not lines and case['level'] not in ['L1','L2']:
        ordinal=int(task['turnId'][1:]);rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules']
        if ordinal==2:
            r=rules['liveRevision'];lines=[f'活荷载 Q 的分区界线改为 X = {number(r["splitX"])} m，西区与东区面压之比为 {number(r["westEastPressureRatio"])}，活荷载总量仍为 {number(r["totalLiveKN"])} kN；按受荷范围重新分配，D、W、自重和结构不变。']
        elif ordinal==3:
            r=rules['addedEquipment'];target=('上部梁中跨跨中节点 '+r['upperJoint']) if r.get('upperJoint') else equipment_target(ref['scenarios'][0]['model'] if ref['kind']=='analysis' else ref['model'],r['positionX'])
            lines=[f'在{target}增加设备恒载 {number(r["weightKN"])} kN，竖直向下，仅计入 D；保留上一轮 Q 的分区和面压。']
        elif ordinal==4:lines=['将 Q 恢复为第 1 轮的分区及面压，保留第 3 轮的设备恒载。']
        else:raise ValueError('Unknown revision turn')
        if ref['kind']=='project' and ordinal in [2,3]:
            lines.append('本轮只移动 Q 面压分界，受荷宽度分界及各区宽度不变。' if ordinal==2 else '受荷宽度分界及各区宽度仍保持第 1 轮的取值。')
        if ref.get('massRule'):lines.append('按本轮 D 和规定比例的 Q 重新计算 X 向参与质量及其分布。')
    query=not lines
    if query:lines=['本轮只查询结果，沿用上一轮的求解作业，按 task.json 报告本轮要求的结果。']
    if query:task.pop('interactionRule',None)
    if case['level'] in ['L1','L2']:
        first=read(source.parents[3]/case['turns'][0]['private'])['model']
        if case['family']=='MM' or regular_geometry(first) is not None:
            lines=[without_unused_names(p,previous['model'],required_marks(case,source.parents[3])) for p in lines]
    if (source/'excitation.csv').exists():lines.append('本轮地震波仍见 excitation.csv。')
    text=public_wording('\n\n'.join(lines)+('\n' if query else '\n\n其余输入保持不变。\n'))
    task['instruction']=text.strip();replace(folder/'task.json',task)
    replace(folder/'engineering-revision.md',text)
    for p in list(folder.glob('*.json')):
        if p.name not in ['task.json','analysis-parameters.json']:p.unlink()
    if (source/'analysis-parameters.json').exists():
        from .rewrite import parameter_notes
        params=read(source/'analysis-parameters.json');changed={k:v for k,v in params.items() if previous.get('parameters',{}).get(k)!=v}
        changed.pop('groundMotion',None)
        if (source/'excitation.csv').exists():changed.pop('groundMotionFile',None)
        if changed:replace(folder/'engineering-revision.md',text+'\n'+parameter_notes(changed))
    if (folder/'analysis-parameters.json').exists():(folder/'analysis-parameters.json').unlink()
    if (source/'excitation.csv').exists():
        with (source/'excitation.csv').open(newline='') as f:rows=list(csv.DictReader(f))
        values=[float(r['acceleration']) for r in rows];step=read(source/'analysis-parameters.json')['timeStep']
        replace(folder/'excitation.csv',table(['时间 (s)','加速度 ('+params.get('groundMotionUnit','m/s²')+')'],[[number(i*step),number(v)] for i,v in enumerate(values)]))


def public_wording(text):
    # A list of identifiers shares its noun in both language renderings.
    text=re.sub(r'构件 ([A-Za-z0-9_-]+)(?:\s*[及、]构件 [A-Za-z0-9_-]+)+',lambda m:'构件 '+'、'.join(re.findall(r'构件 ([A-Za-z0-9_-]+)',m[0])),text)
    aliases={'C_edge':'边柱','C_corner':'角柱','C_CORNER':'角柱','C_EDGE':'边柱','C_INTERIOR':'中柱','BRACE-STEEL':'斜杆钢材','overhang':'悬挑','OUTER':'边跨','MIDDLE':'中跨','WEST':'西区','EAST':'东区','equipmentAction':'设备水平力','self_weight':'自动自重','sqrt':'√'}
    for a,b in aliases.items():text=text.replace(a,b)
    text=re.sub(r'(?<=[\u3400-\u9fff])(?=[A-Za-z0-9])',' ',text)
    text=re.sub(r'(?<=[A-Za-z0-9])(?=[\u4e00-\u9fff])',' ',text)
    text=re.sub(r'(?<=[\u4e00-\u9fff])(?=[0-9]+ 层)',' ',text)
    text=text.replace('不考虑P-','不考虑 P-')
    text=re.sub(r'(?<=[\u4e00-\u9fff])(?=[XYZ] =)',' ',text)
    text=re.sub(r'(?<=[\u4e00-\u9fff])(?=[0-9])',' ',text)
    text=re.sub(r'(?<=[0-9])(?=[\u4e00-\u9fff])',' ',text)
    text=text.replace('所有底层节点 采用','所有底层节点采用').replace('所有节点 采用','所有节点采用')
    text=re.sub(r'(?<=[\u3400-\u9fff]) +(?=采用)','',text)
    text=re.sub(r'截面 ([\u4e00-\u9fff]+)',r'截面“\1”',text)
    text=re.sub(r'(截面“[^”]+”) +',r'\1',text)
    text=text.replace('分区 Z-西区','西区').replace('分区 Z-东区','东区').replace('Z-西区','西区').replace('Z-东区','东区')
    text=re.sub(r'\n{3,}','\n\n',text)
    text=text.replace('节点  ','节点 ').replace('构件  ','构件 ')
    text=text.replace('节点 跨中','跨中节点').replace('节点 左端支座','左端支座节点').replace('节点 右端支座','右端支座节点')
    text=re.sub(r'第 (\d+) 跨跨中(?:、第 \d+ 跨跨中)+',lambda m:'第 '+'、'.join(re.findall(r'第 (\d+)',m[0]))+' 跨跨中',text)
    for ending in ['跨中','中点','处']:text=text.replace(ending+'上作用',ending+'作用').replace(ending+'上各作用',ending+'各作用')
    text=re.sub(r'（ +','（',text);text=re.sub(r' +）','）',text);text=re.sub(r'。 +','。',text)
    # Keep a rule once even when two substructures share its conventions.
    seen=set();parts=[];section=scope=load_case=''
    for p in text.split('\n\n'):
        if p.startswith('## '):section=p;scope=load_case=''
        elif p.startswith('### '):scope=p
        if p.startswith('工况 ') and p.endswith('工况。'):load_case=p
        key=(section,scope,load_case,p)
        if p and not p.startswith('#') and key in seen:continue
        seen.add(key);parts.append(p)
    parts=[p for i,p in enumerate(parts) if not p.startswith('### ') or i+1<len(parts) and not parts[i+1].startswith('#')]
    return '\n\n'.join(parts)


def equipment_target(model,x):
    from .analyses import roof_lines
    candidates=[n for line in roof_lines(model) for n in line]
    nearest=min(abs(n['x']-x) for n in candidates)
    tied=[n for n in candidates if abs(n['x']-x)==nearest]
    rules=[]
    if len(tied)>1:
        if len({n['z'] for n in tied})>1:rules.append('先取 Z 最高');tied=[n for n in tied if n['z']==max(p['z'] for p in tied)]
        if len(tied)>1 and len({abs(n['y']) for n in tied})>1:rules.append(('再' if rules else '')+'取 |Y| 最小')
    # Name the narrower set when the public roof definition includes closer isolated points.
    roofs={}
    for n in model['nodes']:
        key=(n['x'],n['y'])
        if key not in roofs or n['z']>roofs[key]['z']:roofs[key]=n
    narrower=min(abs(n['x']-x) for n in roofs.values())<nearest
    scope='屋面条带端点中距' if narrower else '屋面距'
    return f'{scope} X = {number(x)} m 最近的节点'+('（距离相同时'+'、'.join(rules)+'的节点）' if rules else '')
