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
    low=case['level'] in ['L1','L2'];notes=[]
    for name,model in models(ref).items():
        if low:
            from scripts.research300_v2.public import geometry_pages
            for p in folder.glob('geometry-*'):p.unlink()
            geometry_pages(model,folder,case['id'],drawing=True)
            notes.append(model_notes(model))
            notes.append(load_notes(model['load_cases']))
            notes.append(floor_notes(model.get('metadata',{})))
            notes.append(combination_notes(model['load_combinations']))
            # Keep the literal inactive story identity without duplicating any
            # elevation/height: both are read from the dimensioned elevations.
            if model.get('stories'):notes.append('楼层自下而上编号为 '+marks(s['id'] for s in model['stories'])+'，均不采用刚性楼板。各层标高和层高见立面尺寸。\n')
            for p in list(folder.iterdir()):
                if p.name in ['members.csv','materials.csv','materials.json','sections.json','loads.json','combinations.json','analysis-control.json','model-convention.json','metadata.json','mass.csv','stories.json','drawing-layers.json']:p.unlink()
        else:
            # Dynamic mass is an output of the stated gravity rule, not an
            # extra prescribed mass schedule. Do not reveal the derived values.
            model=deepcopy(model)
            for n in model['nodes']:n.pop('mass',None)
            aliases={r['upperSupport']:r['primaryJoint'] for r in ref['interface']} if name=='upper' else None
            rewrite_drawing(folder/name,model,case['id']+' '+{'primary':'主体','upper':'上部梁','structure':'结构'}[name],aliases)
    if (folder/'engineering-brief.md').exists():
        text=natural((folder/'engineering-brief.md').read_text())
        first=text.index('\n\n')
        text='根据结构图和各结构的 structure-notes.md 建立模型；图中未标节点的交点不连接。二维部分在 X-Z 平面内，梁柱刚接，轴力杆可受拉也可受压。\n\n'+text[first+2:]
        text=text.replace('接口表对应主体节点','图中斜线编号对应的主体节点').replace('接口表对应的主体节点','图中斜线编号对应的主体节点').replace('接口表每对节点','图中斜线编号所示的每对节点').replace('主体按给定的局部参考平面','主体按 structure-notes.md 给定的局部参考平面').replace('主体采用给定的局部参考平面','主体采用 structure-notes.md 给定的局部参考平面').replace('各节点约束的全局自由度见 connection-details.json。','').replace('load-zones.json 中的分区面荷载','本说明中的分区面荷载').replace('接口表中每对节点','图中斜线编号所示的每对节点')
        notes.append(text)
        notes.append('上部梁支点的编号用斜线并列标出对应的主体节点，例如斜线左侧为上部节点，右侧为主体节点。刚接接口合并为同一节点；单向传递接口只传力，主体变形不反馈上部。\n')
    if (folder/'load-zones.json').exists():
        notes.append(zone_notes(read(folder/'load-zones.json')));(folder/'load-zones.json').unlink()
    if (folder/'mass-source.json').exists():
        rule=read(folder/'mass-source.json');notes.append('质量由 D + '+number(rule['fractionQ'])+'×Q 的重力荷载除以 g 计算，仅用于 X 向运动。梁柱自重产生的质量按两端各一半分配；X 向固定节点不计入参与质量，不再由材料密度自动生成质量。\n');(folder/'mass-source.json').unlink()
    if (folder/'combinations.json').exists():
        notes.append(combination_notes(read(folder/'combinations.json')));(folder/'combinations.json').unlink()
    if (folder/'analysis-parameters.json').exists():notes.append(parameter_notes(read(folder/'analysis-parameters.json')))
    if (folder/'proposed-revision.json').exists():
        r=read(folder/'proposed-revision.json');notes.append(f'relocated 方案只调整 Q：以 X = {number(r["splitX"])} m 为界，西、东面压之比为 {number(r["westEastPressureRatio"])}，活荷载总量仍为 {number(r["totalLiveKN"])} kN。D、W、自重和其余输入不变。\n');(folder/'proposed-revision.json').unlink()
    for name in ['interface-details.csv','load-units.json']:
        if (folder/name).exists():(folder/name).unlink()
    if (folder/'source-basis.json').exists():
        basis=read(folder/'source-basis.json');source=basis.get('source',basis)
        notes.append('本题改编自 '+source['sourceId']+'《'+source['title']+'》（'+source['url']+'）。原工程事实及出处保存在题库的 source_registry.json 中。本题是作者另设的线弹性小位移杆系子问题；截面、连接简化和新增边界为题设，不代表原工程的完整模型或规范设计结论。几何和支座见本题图纸，材料、截面和荷载按本题说明采用。\n')
        (folder/'source-basis.json').unlink()
    notes.append(report_notes(read(folder/'task.json')))
    replace(folder/'engineering-brief.md','\n'.join(notes))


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
                if p.name!='tool-contract.md':replace(p,natural(p.read_text())+'\n')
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
