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
    if kind:return {'fixed':'固定','pin':'铰接','roller':'竖向滑动'}[kind]
    baseline=[False]*6 if spatial else [False,True,False,True,False,True]
    return '自由' if node['restraints']==baseline else '约束 '+marks(d for d,on in zip(DOFS,node['restraints']) if on)


def packet_geometry(folder,case,ref,models):
    low=case['level'] in ['L1','L2'];facts={};node_rows=[];member_rows=[]
    for role,model in models.items():
        rules=numbering(model);regular=regular_geometry(model)
        prose=regular is not None and (low or len(rules)==2)
        facts[role]={'form':'drawing' if case['family']=='MM' else 'prose' if prose else 'schedule','regular':regular,'numbering':rules}
        if case['family']=='MM' or prose:continue
        spatial=model['coordinate_system']['dimension']=='3d'
        for n in model['nodes']:node_rows.append([role,n['id'],*[number(n[k]) for k in 'xyz'],support_text(n,spatial)])
        for e in model['elements']:member_rows.append([role,e['id'],*e['nodes'],KINDS[e['type']]])
    if node_rows:
        write(folder/'nodes.csv',table(['所属','编号','X (m)','Y (m)','Z (m)','支座'],node_rows))
        write(folder/'members.csv',table(['所属','编号','i 节点','j 节点','类型'],member_rows))
    return facts


def named_positions(model,required):
    ns={n['id']:n for n in model['nodes']};lines=[]
    for n in model['nodes']:
        if n['id'] in required:lines.append(location(n)+'处的节点记为 '+n['id']+'。')
    for e in model['elements']:
        if e['id'] in required:lines.append(member_location(e,ns)+'记为 '+e['id']+'。')
    return lines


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


def position(n,model):
    if len({(p['y'],p['z']) for p in model['nodes']})==1:
        ordered=sorted(model['nodes'],key=lambda p:p['x']);i=next(i for i,p in enumerate(ordered) if p['id']==n['id'])
        return '（左端）' if i==0 else '（右端）' if i==len(ordered)-1 else '（梁中点）' if len(ordered)==3 else '（从左数第 '+str(i+1)+' 个节点）'
    levels=sorted({p['z'] for p in model['nodes']});xs=sorted({p['x'] for p in model['nodes'] if p['z']==n['z']});ys=sorted({p['y'] for p in model['nodes'] if p['z']==n['z'] and p['x']==n['x']})
    return '（标高从低到高第 '+str(levels.index(n['z'])+1)+' 排，X 从小到大第 '+str(xs.index(n['x'])+1)+' 处'+('，Y 从小到大第 '+str(ys.index(n['y'])+1)+' 处' if len(ys)>1 else '')+'）'


def without_unused_names(text,model,required):
    ns={n['id']:n for n in model['nodes']};aliases={n['id']:position(n,model) for n in model['nodes'] if n['id'] not in required}
    aliases.update({e['id']:'（连接节点'+position(ns[e['nodes'][0]],model)+'与'+position(ns[e['nodes'][1]],model)+'的'+KINDS[e['type']]+'）' for e in model['elements'] if e['id'] not in required})
    pattern=re.compile(r'(?<![A-Za-z0-9_-])('+ '|'.join(re.escape(k) for k in sorted(aliases,key=len,reverse=True))+r')(?![A-Za-z0-9_-])') if aliases else None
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
        f=facts[role];notes=model_notes(model,parts=True);spatial=model['coordinate_system']['dimension']=='3d';rules=f['numbering']
        if selective and not low:
            rules={k:v for k,v in rules.items() if k=='nodes' and ref.get('requireShapes')};f['numbering']=rules
        if ref['kind']=='project' and role=='upper':rules={k:v for k,v in rules.items() if k=='nodes'};f['numbering']=rules
        if drawing:
            from .drawings import geometry_pages,views
            aliases={r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if role=='upper' else None
            path=folder if low else folder/role
            visible={'nodes':required if selective else None,'elements':required if selective else None}
            if low and any(v[3] is None for v in views(model)):visible={'nodes':None,'elements':None}
            # Rules replace repeated marks; irregular layouts keep their marks.
            if not selective:
                visible={k:set() if k in rules else None for k in ['nodes','elements']}
                if role=='upper':visible.update(nodes=set(aliases),elements=set())
            if selective and not low and 'nodes' in rules:visible['nodes']=set()
            geometry_pages(model,path,case['id'] if low else case['id']+' '+{'structure':'结构','primary':'主体','upper':'上部梁'}[role],aliases,visible=visible)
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
                notes['支座与连接']=[p.replace('平面内约束按图示支座采用。','平面内约束按以下说明采用。') for p in notes['支座与连接'] if '另约束' not in p]
                notes['支座与连接']+=support_notes(model)
                from .drawings import forward
                if any(not forward(e,{n['id']:n for n in model['nodes']}) for e in model['elements']):
                    ns={n['id']:n for n in model['nodes']}
                    notes['结构概况'].append('以下构件的 i 端与默认方向相反：'+marks(e['id'] for e in model['elements'] if not forward(e,ns))+'。')
            else:
                notes['结构概况']=[p for p in notes['结构概况'] if '梁的 i 端' not in p]
                notes['结构概况'].append('节点位置和支座见 nodes.csv，构件连接及 i、j 端见 members.csv；两表的“所属”区分各子结构。')
                notes['支座与连接']=[p.replace('平面内约束按图示支座采用。','平面内约束按节点表采用。') for p in notes['支座与连接'] if '另约束' not in p]
            for story in model.get('stories',[]):notes['结构概况'].append(f'楼层 {story["id"]} 的起始标高为 {number(story["elevation"])} m，层高为 {number(story["height"])} m。')
        if selective:notes['结构概况']+=named_positions(model,required) if not drawing and 'nodes' not in rules else []
        canonical[role]=deepcopy(notes)
        for category,paragraphs in notes.items():
            text='\n\n'.join(paragraphs)
            if selective:text=without_unused_names(text,model,required)
            prefix='### '+{'primary':'主体','upper':'上部梁'}[role]+'\n\n' if ref['kind']=='project' else ''
            sections[category].append(prefix+text)
    if low:
        model=ms['structure'];sections['荷载与组合']=[without_unused_names(load_notes(model['load_cases'])+'\n'+floor_notes(model.get('metadata',{})),model,required),combination_notes(model['load_combinations'])]
    else:
        from .wording import zone_notes
        rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules']
        sections['荷载与组合'] += [zone_notes(rules),combination_notes(next(iter(ms.values()))['load_combinations'])]
        if ref['kind']=='project':
            paragraphs=old_brief.split('\n\n')
            for category,index in [('荷载与组合',2),('分析要求',3),('支座与连接',4)]:
                sections[category].append(paragraphs[index].replace('load-zones.json 中的分区面荷载','本节给出的分区面荷载').replace('承受 本节','承受本节').replace('接口表对应的主体节点','以下对应的主体节点').replace('接口表中每对节点','以下对应的每对节点'))
            sections['材料与截面'].append(design_notes(folder,ref))
            sections['支座与连接'].append('上部支点与主体节点一一对应：'+'；'.join(r['upperSupport']+' 对应 '+r['primaryJoint'] for r in ref['interface'])+'。')
        elif ref['kind']=='analysis' and len(ref['scenarios'])>1:
            r=ref['scenarios'][1]['loadRules']['liveRevision'];sections['荷载与组合'].append(f'relocated 方案只调整 Q：以 X = {number(r["splitX"])} m 为界，西、东面压之比为 {number(r["westEastPressureRatio"])}，活荷载总量仍为 {number(r["totalLiveKN"])} kN。D、W、自重和其余输入不变。')
        if ref.get('massRule'):sections['分析要求'].append('质量由 D + '+number(ref['massRule']['fractionQ'])+'×Q 的重力荷载除以 g 计算，仅用于 X 向运动。梁柱自重产生的质量按两端各一半分配；X 向固定节点不计入参与质量，不再由材料密度自动生成质量。')
    if not low:sections['荷载与组合'].append('调整活荷载分区时，总量保持初始分区值不变；所列活荷载总量为舍入核对值。')
    if ref.get('parameters'):
        params=deepcopy(ref['parameters'])
        if 'groundMotion' in params:
            motion=params.pop('groundMotion')
            replace(folder/'excitation.csv',table(['时间 (s)','加速度 ('+params.get('groundMotionUnit','m/s²')+')'],[[number(i*params['timeStep']),number(v)] for i,v in enumerate(motion)]))
            params['groundMotionFile']='excitation.csv'
        sections['分析要求'].append(parameter_notes(params))
    basis_path=source/case['turns'][0]['public']/'source-basis.json'
    if basis_path.exists():
        basis=read(basis_path);s=basis.get('source',basis)
        sections['结构概况'].append('本题改编自 '+s['sourceId']+'《'+s['title']+'》（'+s['url']+'）。原工程事实及出处按 sourceId 查阅题库的 source_registry.json。本题仅作线弹性小位移杆系分析；截面、连接简化及新增边界为题设，不代表原工程完整模型或规范设计结论。')
    sections['需要报告的结果'].append(report_notes(read(folder/'task.json')))
    replace(folder/'engineering-brief.md','\n\n'.join('## '+k+'\n\n'+'\n\n'.join(p.strip() for p in v) for k,v in sections.items())+'\n')
    return facts,canonical


def revision(folder,case,ref,source,previous):
    """Replace array-index patches by engineering edits to named locations."""
    path=source/'change-order.json';lines=[]
    if path.exists():
        order=read(path)
        for op in order['operations']:
            action=op['op']
            if action=='scale-load-case':lines.append(f'将 {op["caseId"]} 工况中的外加荷载乘以 {number(op["factor"])}，支座位移不变。')
            elif action=='restore-load-case':lines.append(f'将 {op["caseId"]} 工况恢复为第 {op.get("fromTurn","t1")[1:]} 轮的荷载。')
            elif action=='resize-section':
                if 'propertiesFactor' in op:lines.append(f'将截面 {op["sectionId"]} 的各项截面性质乘以 {number(op["propertiesFactor"])}。')
                else:lines.append(f'将矩形截面 {op["sectionId"]} 的宽、高分别乘以 {number(op["widthFactor"])}、{number(op["depthFactor"])}，按第1轮的矩形公式重算全部截面性质。')
            elif action in ['replace','remove']:
                # The state diff below coalesces index edits into physical edits.
                continue
            else:raise ValueError('Unrendered change: '+action)
        if any(o['op'] in ['replace','remove'] for o in order['operations']):
            target=ref['model'];old=previous['model']
            for key in ['nodes','elements','materials']:
                aa={x['id']:x for x in old[key]};bb={x['id']:x for x in target[key]}
                removed=set(aa)-set(bb)
                if removed:lines.append('删除'+{'nodes':'节点','elements':'构件','materials':'材料'}[key]+' '+marks(sorted(removed))+'。')
                for ident,row in bb.items():
                    if ident not in aa:raise ValueError('New row requires explicit rendering')
                    before=aa[ident]
                    if key=='nodes':
                        for k in 'xyz':
                            if before[k]!=row[k]:lines.append(f'将节点 {ident} 的 {k.upper()} 坐标改为 {number(row[k])} m。')
                    if key=='materials':
                        for k in ['E','G']:
                            if before[k]!=row[k]:lines.append(f'将材料 {ident} 的 {k} 改为 {number(row[k])} MPa。')
                        if before.get('name')!=row.get('name'):lines.append(f'材料 {ident} 的牌号改为 {row["name"]}。')
                    if key=='elements':
                        assert all(before.get(k)==row.get(k) for k in ['nodes','type','section','material','rotation_angle','releases']),(case['id'],ident)
            old_loads={c['id']:c for c in old['load_cases']}
            for c in target['load_cases']:
                if c==old_loads[c['id']]:continue
                # Only these revised loads are issued; all other cases persist.
                lines.append('以以下荷载替换 '+c['id']+' 工况原有外加荷载：\n\n'+load_notes([c]).strip())
    task=read(folder/'task.json')
    if not lines:lines=[task['instruction']]
    if case['level'] in ['L1','L2']:
        lines=[without_unused_names(p,previous['model'],required_marks(case,source.parents[3])) for p in lines]
    text='\n\n'.join(lines)+'\n\n其余输入保持不变。\n'
    replace(folder/'engineering-revision.md',text)
    for p in list(folder.glob('*.json')):
        if p.name not in ['task.json','analysis-parameters.json']:p.unlink()
    if (source/'analysis-parameters.json').exists():
        from .rewrite import parameter_notes
        params=read(source/'analysis-parameters.json');replace(folder/'engineering-revision.md',text+'\n'+parameter_notes(params))
    if (folder/'analysis-parameters.json').exists():(folder/'analysis-parameters.json').unlink()
    if (source/'excitation.csv').exists():
        with (source/'excitation.csv').open(newline='') as f:rows=list(csv.DictReader(f))
        values=[float(r['acceleration']) for r in rows];step=read(source/'analysis-parameters.json')['timeStep']
        replace(folder/'excitation.csv',table(['时间 (s)','加速度 ('+params.get('groundMotionUnit','m/s²')+')'],[[number(i*step),number(v)] for i,v in enumerate(values)]))
