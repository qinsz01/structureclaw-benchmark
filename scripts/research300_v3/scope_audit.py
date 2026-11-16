"""Read the printed section scope literally; shared rules apply to every model."""
import re

from .presentation import numbering
from .drawing_reader import member_selector
from .wording import KINDS

ROLES={'主体':'primary','上部梁':'upper'}


def paragraphs(text):
    section=scope=None
    for block in text.split('\n\n'):
        if block.startswith('## '):section=block[3:].strip();scope=None
        elif block.startswith('### '):scope=ROLES[block[4:].strip()]
        elif block.strip():yield section,scope,block.strip()


def scoped_text(text,role):
    return '\n\n'.join(p for _,scope,p in paragraphs(text) if scope is None or scope==role)


def internal_names(text,model=None):
    if model is not None:
        from .packets import public_wording
        for field,label in [('sections','截面 '),('materials','材料 ')]:
            for row in model[field]:text=text.replace(public_wording(label+row['id']),label+row['id']+' ')
    for public,internal in [('边跨','OUTER'),('中跨','MIDDLE'),('角柱','C_CORNER'),('边柱','C_EDGE'),('中柱','C_INTERIOR'),('斜杆钢材','BRACE-STEEL')]:
        text=text.replace('截面“'+public+'”','截面 '+internal+' ').replace('材料 '+public,'材料 '+internal)
    return re.sub(' +',' ',re.sub(r'截面“([^”]+)”',r'截面 \1 ',text))


def check_scope(text,models):
    """Check constraints, sections, types, numbering, i-ends and load ownership.

    No model dimension or structural inference narrows a shared statement.
    Explicit identifiers/selectors still denote their literal named objects.
    """
    hits=[];checked=0
    def fail(check,scope,p,role,details):hits.append(dict(check=check,scope=scope or 'shared',role=role,text=p,details=details))
    for section,scope,original in paragraphs(text):
        p=original
        explicit='upper' if p.startswith('上部梁位于') else None
        selected={k:m for k,m in models.items() if (scope is None or k==scope) and (explicit is None or k==explicit)}
        for role,m in selected.items():
            p=internal_names(original,m)
            ns={n['id']:n for n in m['nodes']};es=m['elements']
            for dofs in re.findall(r'(?:所有节点均约束|上部梁各节点均约束|各节点约束平面外自由度) (uy、rx、rz)',p):
                checked+=1;bad=[n['id'] for n in ns.values() if any(not n['restraints'][['ux','uy','uz','rx','ry','rz'].index(d)] for d in dofs.split('、'))]
                if bad:fail('restraint_scope',scope,original,role,{'nodes':bad})
            if re.search(r'(?:结构|上部梁)位于 X-Z 平面内',p):
                checked+=1
                if m['coordinate_system']['dimension']!='2d':fail('plane_scope',scope,original,role,{})
            if re.search(r'杆件为|竖杆为',p):
                from copy import deepcopy
                from .drawing_reader import classify
                checked+=1;typed={e['id']:deepcopy(e) for e in es}
                classify(typed,ns,p)
                bad=[e['id'] for e in es if typed[e['id']]['type']!=e['type']]
                if bad:fail('member_type_prose',scope,original,role,{'members':bad})
            match=re.fullmatch(r'所有杆件均为(梁|柱|桁架杆|斜撑)。',p)
            if match:
                checked+=1;kind=next(k for k,v in KINDS.items() if v==match[1])
                if any(e['type']!=kind for e in es):fail('member_type_scope',scope,original,role,{})
            match=re.fullmatch(r'(.*?)采用材料 (.*?)、截面 (.*?)。',p)
            if match:
                checked+=1
                try:ids=member_selector(m)(match[1])
                except (ValueError,AssertionError,IndexError):ids=set()
                wrong=[e['id'] for e in es if e['id'] in ids and (e['material']!=match[2].strip() or e['section']!=match[3].strip())]
                if wrong:fail('section_assignment_scope',scope,original,role,{'members':wrong,'emptySelector':not ids})
            for kind,rule in re.findall(r'各(梁|柱|桁架杆|斜撑) i 端在(.*?)(?=；各|。)',p):
                checked+=1;t=next(k for k,v in KINDS.items() if v==kind);bad=[]
                for e in es:
                    if e['type']!=t:continue
                    a,b=[ns[n] for n in e['nodes']]
                    forward=a['z']<b['z'] if a['z']!=b['z'] and '下端' in rule else (a['x'],a['y'])<(b['x'],b['y'])
                    if not forward and '以下构件的 i 端与默认方向相反' not in scoped_text(text,role) and '箭头' not in scoped_text(text,role):bad.append(e['id'])
                if bad:fail('i_end_scope',scope,original,role,{'members':bad})
            if '编号' in p and ('依次编号' in p or '从左到右编号' in p or '跨端节点从左到右' in p):
                checked+=1
                rules=numbering(m)
                if not any(internal_names(r['text']).rstrip('。') in p for r in rules.values()):fail('numbering_scope',scope,original,role,{})
            # A common roof load-transfer rule cannot silently include the primary.
            if len(models)>1 and section=='荷载与组合' and 'D、Q 的面荷载按水平投影面积计算' in p:
                checked+=1
                if scope is None:fail('area_load_scope',scope,original,role,{})
    return {'checked':checked,'hits':hits,'passed':not hits}
