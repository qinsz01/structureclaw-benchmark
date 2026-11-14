"""Public-only v3 revision from hash-bound source packets; never solve again."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil

from .documents import write,rewrite_drawing
from .wording import natural,model_notes,load_notes,zone_notes,combination_notes,number,marks,floor_notes,report_notes


def read(p):return json.loads(p.read_text())
def replace(p,value):
    if p.exists():p.unlink()
    write(p,value)
def models(ref):
    if ref['kind']=='project':
        upper=deepcopy(ref['upperTemplate'])
        if ref['integration']=='rigid':
            for n in upper['nodes']:n['restraints']=[False,True,False,True,False,True]
        return {'primary':ref['primaryTemplate'],'upper':upper}
    if ref['kind']=='analysis':return {'structure':ref['scenarios'][0]['model']}
    return {'structure':ref['model']}


def parameter_notes(params):
    labels={'analysisType':'分析类型','numModes':'计算模态数','direction':'激励或质量方向','timeStep':'时间步长（s）','duration':'时长（s）','dampingRatio':'阻尼比','groundMotionUnit':'地面加速度单位','monitorNodeIds':'监测节点','monitorElementIds':'监测构件','monitorSupportNodeIds':'监测支座节点','groundMotionFile':'地震波附件'}
    return '分析参数：'+'；'.join(labels[k]+'为 '+(marks(v) if isinstance(v,list) else (number(v) if isinstance(v,(int,float)) else str(v))) for k,v in params.items())+'。\n'


def rewrite_mm(folder,case,ref):
    low=case['level'] in ['L1','L2'];sections={k:[] for k in ['结构概况','材料与截面','支座与连接','荷载与组合','分析要求','需要报告的结果']}
    for name,model in models(ref).items():
        model=deepcopy(model)
        if low:
            from scripts.research300_v2.public import geometry_pages
            for p in folder.glob('geometry-*'):p.unlink()
            geometry_pages(model,folder,case['id'],drawing=True)
            sections['荷载与组合']+=[load_notes(model['load_cases']),floor_notes(model.get('metadata',{})),combination_notes(model['load_combinations'])]
            for p in list(folder.iterdir()):
                if p.name in ['members.csv','materials.csv','materials.json','sections.json','loads.json','combinations.json','analysis-control.json','model-convention.json','metadata.json','mass.csv','stories.json','drawing-layers.json']:p.unlink()
        else:
            for n in model['nodes']:n.pop('mass',None)
            aliases={r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if name=='upper' else None
            rewrite_drawing(folder/name,model,case['id']+' '+{'primary':'主体','upper':'上部梁','structure':'结构'}[name],aliases)
        for category,paragraphs in model_notes(model,parts=True).items():
            prefix='### '+{'primary':'主体','upper':'上部梁'}[name]+'\n\n' if ref['kind']=='project' else ''
            sections[category].append(prefix+'\n\n'.join(paragraphs))
    if (folder/'engineering-brief.md').exists():
        paragraphs=natural((folder/'engineering-brief.md').read_text()).split('\n\n')
        for category,index in [('材料与截面',1),('荷载与组合',2),('分析要求',3),('支座与连接',4)]:
            text=paragraphs[index].replace('load-zones.json 中的分区面荷载','本节给出的分区面荷载').replace('承受 本节','承受本节').replace('接口表对应的主体节点','图中斜线编号对应的主体节点').replace('接口表中每对节点','图中斜线编号所示的每对节点')
            sections[category].append(text)
        sections['支座与连接'].append('上部梁支点编号中，斜线左侧为上部节点，右侧为对应的主体节点。')
    if (folder/'load-zones.json').exists():
        sections['荷载与组合'].append(zone_notes(read(folder/'load-zones.json')));(folder/'load-zones.json').unlink()
    if (folder/'mass-source.json').exists():
        rule=read(folder/'mass-source.json');sections['分析要求'].append('质量由 D + '+number(rule['fractionQ'])+'×Q 的重力荷载除以 g 计算，仅用于 X 向运动。梁柱自重产生的质量按两端各一半分配；X 向固定节点不计入参与质量，不再由材料密度自动生成质量。');(folder/'mass-source.json').unlink()
    if (folder/'combinations.json').exists():
        sections['荷载与组合'].append(combination_notes(read(folder/'combinations.json')));(folder/'combinations.json').unlink()
    if (folder/'analysis-parameters.json').exists():sections['分析要求'].append(parameter_notes(read(folder/'analysis-parameters.json')))
    if (folder/'proposed-revision.json').exists():
        r=read(folder/'proposed-revision.json');sections['荷载与组合'].append(f'relocated 方案只调整 Q：以 X = {number(r["splitX"])} m 为界，西、东面压之比为 {number(r["westEastPressureRatio"])}，活荷载总量仍为 {number(r["totalLiveKN"])} kN。D、W、自重和其余输入不变。');(folder/'proposed-revision.json').unlink()
    for name in ['interface-details.csv','load-units.json']:
        if (folder/name).exists():(folder/name).unlink()
    if (folder/'source-basis.json').exists():
        basis=read(folder/'source-basis.json');source=basis.get('source',basis)
        sections['结构概况'].append('本题改编自 '+source['sourceId']+'《'+source['title']+'》（'+source['url']+'）。原工程事实及出处见 source_registry.json。本题是另设的线弹性小位移杆系子问题；截面、连接简化和新增边界均为题设，不代表原工程的完整模型或规范设计结论。');(folder/'source-basis.json').unlink()
    sections['需要报告的结果'].append(report_notes(read(folder/'task.json')))
    replace(folder/'engineering-brief.md','\n\n'.join('## '+k+'\n\n'+'\n\n'.join(p.strip() for p in v) for k,v in sections.items())+'\n')


def revise(source,output):
    if output.exists():raise FileExistsError('A new edition directory is required')
    manifest=read(source/'manifest.json')
    for f in manifest['files']:
        if hashlib.sha256((source/f['path']).read_bytes()).hexdigest()!=f['sha256']:raise ValueError('Source binding differs: '+f['path'])
    shutil.copytree(source,output)
    for case in manifest['cases']:
        for turn in case['turns']:
            folder=output/turn['public'];task=read(folder/'task.json');task['instruction']=natural(task['instruction'])
            if task.get('interactionRule'):task['interactionRule']='只将本轮修改应用到上一轮确认的状态，其余输入保持不变。恢复初始值时以第1轮为准。'
            if task.get('loadInput'):task['loadInput']='根据 load-recipe.json 建立各工况荷载。面压按受荷宽度换算为构件线荷载，只换算一次。'
            for p in folder.glob('*.md'):
                if p.name=='tool-contract.md':continue
                text=natural(p.read_text())
                if p.name=='engineering-brief.md' and case['family']!='MM':
                    paragraphs=text.split('\n\n')
                    text='\n\n'.join('## '+title+'\n\n'+paragraphs[i] for title,i in [('结构概况',0),('材料与截面',1),('支座与连接',4),('荷载与组合',2),('分析要求',3)])+'\n\n## 需要报告的结果\n\n'+report_notes(task).strip()
                replace(p,text+'\n')
            if case['family']=='MM' and turn['id']=='t1':
                rewrite_mm(folder,case,read(source/turn['private']))
                if 'authoringBasis' in task:task['authoringBasis']=[['本题的几何和支座按结构图采用；材料、截面、荷载及作者简化假定见 engineering-brief.md。原工程事实及出处按 sourceId 查阅 source_registry.json。']]
            task['attachments']=sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p.name!='task.json')
            replace(folder/'task.json',task)
        if case['family']=='MM':case['inputMode']='drawing'
        print(case['id'],flush=True)
    manifest['edition']='research300-v3-v2';manifest['summary']['inputMode']=dict(Counter(c['inputMode'] for c in manifest['cases']))
    catalogue=read(source/'catalogue.json');catalogue['summary']=manifest['summary'];catalogue['cases']=manifest['cases'];replace(output/'catalogue.json',catalogue)
    with (source/'catalogue.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader()
    for row in rows:
        if row['family']=='MM':row['inputMode']='drawing'
        w.writerow(row)
    replace(output/'catalogue.csv',out.getvalue())
    replace(output/'catalogue.md',natural((source/'catalogue.md').read_text()))
    manifest['files']=[{'path':p.relative_to(output).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(output.rglob('*')) if p.is_file() and p.name!='manifest.json']
    replace(output/'manifest.json',manifest)
    return manifest['summary']
