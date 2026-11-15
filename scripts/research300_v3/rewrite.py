"""Public-only v3 revision from hash-bound source packets; never solve again."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil

from .documents import write
from .wording import natural,number,marks
from .packets import initial,revision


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


def public_contract(text):
    paragraph='''根据 engineering-brief.md 的中文说明建立初始模型；不规则结构的节点、构件明细见所附 CSV 表，看图题的几何、连接和标准支座以结构图为准。材料、截面、荷载、组合及分析要求均在中文说明或所附明细表中给出，后续轮次按 engineering-revision.md 和 task.json 的修改说明更新。没有标注节点的交叉处不连接。

局部轴采用右手系，杆轴从 i 端指向 j 端。二维结构的局部 2 轴沿全局 Y 正向；三维结构默认竖直杆件以全局 X 为参考方向，其余杆件以全局 Z 为参考方向，局部 2 轴按参考方向与杆轴的右手叉积确定，局部 3 轴由杆轴与局部 2 轴的右手叉积确定。杆轴竖向方向余弦的绝对值大于 0.9 时按竖直杆件处理。截面宽、高分别沿局部 2、3 轴；题面另有截面转动说明时按该说明处理。'''
    if 'Reconstruct the initial model from ' in text:
        start=text.index('Reconstruct the initial model from ');end=text.index('\n\nWhen load-recipe.json',start)
        return text[:start]+paragraph+text[end:]
    assert text.startswith('# 公开求解工具与交付约定')
    end=text.index('\n\n静力请求')
    return text[:end]+'\n\n'+paragraph+text[end:]


def parameter_notes(params):
    labels={'numModes':'计算前 {} 阶振型','direction':'只计 {} 向','timeStep':'时间步长 {} s','duration':'计算时长 {} s','dampingRatio':'阻尼比 {}','groundMotionUnit':'地面加速度单位为 {}','monitorNodeIds':'监测节点为 {}','monitorElementIds':'监测构件为 {}','monitorSupportNodeIds':'监测支座节点为 {}','groundMotionFile':'地震波见 {}'}
    parts=[]
    if 'analysisType' in params:parts.append({'modal':'模态分析','time_history':'时程分析','static':'静力分析'}[params['analysisType']])
    for k,v in params.items():
        if k=='analysisType':continue
        value=marks(v) if isinstance(v,list) else number(v) if isinstance(v,(int,float)) else str(v).upper() if k=='direction' else str(v)
        parts.append(labels[k].format(value))
    return '，'.join(parts)+'。\n'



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
            if task.get('loadInput'):task['loadInput']='按 engineering-brief.md 建立各工况荷载，面压按受荷宽度只换算一次。'
            if case['family']=='MM' and 'authoringBasis' in task:task['authoringBasis']=[['几何和支座见结构图，材料、截面、荷载与简化假定见 engineering-brief.md。']]
            replace(folder/'task.json',task)
            ref=read(source/turn['private'])
            if turn['id']=='t1':initial(folder,case,ref,source)
            else:revision(folder,case,ref,source/turn['public'],previous)
            contract=folder/'tool-contract.md'
            if contract.exists():replace(contract,public_contract(contract.read_text()))
            task=read(folder/'task.json')
            from .packets import public_wording
            task['instruction']=public_wording(task['instruction'])
            previous=ref
            task['attachments']=sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p.name!='task.json')
            replace(folder/'task.json',task)
        if case['family']=='MM':case['inputMode']='drawing'
        else:case['inputMode']='prose-and-schedules' if any((output/case['turns'][0]['public']/name).exists() for name in ['nodes.csv','members.csv']) else 'prose'
        print(case['id'],flush=True)
    manifest['edition']='research300-v3-v2';manifest['summary']['inputMode']=dict(Counter(c['inputMode'] for c in manifest['cases']))
    catalogue=read(source/'catalogue.json');catalogue['summary']=manifest['summary'];catalogue['cases']=manifest['cases'];replace(output/'catalogue.json',catalogue)
    with (source/'catalogue.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader()
    for row in rows:
        row['inputMode']=next(c['inputMode'] for c in manifest['cases'] if c['id']==row['id'])
        w.writerow(row)
    replace(output/'catalogue.csv',out.getvalue())
    replace(output/'catalogue.md',natural((source/'catalogue.md').read_text()))
    manifest['files']=[{'path':p.relative_to(output).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(output.rglob('*')) if p.is_file() and p.name!='manifest.json']
    replace(output/'manifest.json',manifest)
    return manifest['summary']
