"""Read final engineering clauses; no source change-order or private value fallback."""
from copy import deepcopy
import re

from .drawing_reader import loads,resolve_locations
from .support import legacy_tasks

NUMBER=r'[+\-0-9.eE]+'


def combinations(text):
    result=[]
    for cid,expr in re.findall(r'荷载组合 (.*?)：(.*?)。',text):
        factors={name:float(value.replace(' ','')) for value,name in re.findall(r'([+\-]?\s*[0-9.]+)([A-Za-z][A-Za-z0-9_-]*)',expr.replace('−','-'))}
        assert factors,('Unparsed combination',expr)
        result.append({'id':cid,'factors':factors})
    return result


def apply_revision(model,text,history):
    """Apply only operations present in the released wording, then compare fields."""
    m=deepcopy(model);ns={n['id']:n for n in m['nodes']};sections={s['id']:s for s in m['sections']};mats={v['id']:v for v in m['materials']};cases={c['id']:c for c in m['load_cases']}
    for cid,factor in re.findall(r'将 (.*?) 工况中的外加荷载乘以 ('+NUMBER+r')',text):
        for load in cases[cid]['loads']:
            if load['type']=='displacement':continue
            for k in ['fx','fy','fz','mx','my','mz','wx','wy','wz']:
                if k in load:load[k]*=float(factor)
    for cid,ordinal in re.findall(r'将 (.*?) 工况恢复为第 (\d+) 轮的荷载',text):
        cases[cid]['loads']=deepcopy(next(c['loads'] for c in history['t'+ordinal]['load_cases'] if c['id']==cid))
    for sid,factor in re.findall(r'将截面 (.*?) 的各项截面性质乘以 ('+NUMBER+r')',text):
        for k in sections[sid]['properties']:sections[sid]['properties'][k]*=float(factor)
    for sid,change in re.findall(r'将矩形截面 (.*?) 的(.*?)，按新尺寸重算截面性质',text):
        if '高度乘以' in change:w,h=1.,float(re.search(r'高度乘以 ('+NUMBER+')',change)[1])
        elif '宽度乘以' in change:w,h=float(re.search(r'宽度乘以 ('+NUMBER+')',change)[1]),1.
        else:w,h=map(float,re.search(r'宽、高分别乘以 ('+NUMBER+r')、('+NUMBER+')',change).groups())
        legacy_tasks.resize(m,sid,w,h)
    for nid,axis,value in re.findall(r'将节点 (.*?) 的 ([XYZ]) 坐标改为 ('+NUMBER+r') m',text):ns[nid][axis.lower()]=float(value)
    for mid,key,value in re.findall(r'将材料 (.*?) 的 (E|G) 改为 ('+NUMBER+r') MPa',text):
        mats[mid][key]=float(value)
        if key=='E' and 'nu' in mats[mid]:mats[mid]['G']=float(value)/(2*(1+mats[mid]['nu']))
    for mid,grade in re.findall(r'材料 (.*?) 的牌号改为 (.*?)。',text):mats[mid]['name']=grade
    removed={}
    for name,field in [('节点','nodes'),('构件','elements')]:
        removed[field]=set()
        for target in re.findall(r'删除'+name+r' (.*?)。',text):removed[field].update(resolve_locations(target,model,field))
    for field,ids in removed.items():m[field]=[row for row in m[field] if row['id'] not in ids]
    for cid in re.findall(r'(.*?) 工况中作用于所删节点和构件的荷载随之取消。',text):
        cases[cid]['loads']=[v for v in cases[cid]['loads'] if v.get('node') not in removed['nodes'] and v.get('element') not in removed['elements']]
    for parsed in loads(text,m):cases[parsed['id']]['loads']=parsed['loads']
    return m


def normalized_loads(cases):
    def order(v):
        return tuple(str(v.get(k,'')) for k in ['type','node','element','reference_frame','start','end'])+(str(sorted(v.items())),)
    return {c['id']:{'type':c.get('type','other'),'loads':sorted([{k:v for k,v in l.items() if k!='id' and not (k in ['fx','fy','fz','mx','my','mz','wx','wy','wz'] and v==0)} for l in c['loads']],key=order)} for c in cases}


def field_values(model):
    """Flat receipts for the physical fields read by the packet auditor."""
    out={}
    def visit(value,path):
        if isinstance(value,dict):
            for key,item in value.items():visit(item,path+'/'+key)
        elif isinstance(value,list):
            for i,item in enumerate(value):visit(item,path+'/'+str(i))
        else:out[path]=value
    for field,keys in [('nodes',['x','y','z','restraints','mass']),('elements',['nodes','type','material','section','rotation_angle','releases']),('materials',['E','G','nu','rho']),('sections',['shape','properties'])]:
        for row in model[field]:visit({k:row[k] for k in keys if k in row},field+'/'+row['id'])
    visit(model['analysis_control'],'analysis_control')
    if model.get('load_cases'):visit(normalized_loads(model['load_cases']),'load_cases')
    if 'load_combinations' in model:visit({c['id']:c['factors'] for c in model['load_combinations']},'load_combinations')
    return out
