"""Retain v3-v4 natural geometry, numbering, schedules and actual PNG sheets."""
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
from .wording import model_notes
from .packets import public_wording
from .languages import render_text


def sections(text):
    return {m[1].strip(): m[2].strip() for m in re.finditer(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S)}


def preserve(folder, case, ref, baseline):
    """Authoring only. Never used by the public parser/comparator."""
    origin = Path(baseline)/'cases'/case['id']/'public/t1'
    for p in origin.rglob('*'):
        if p.is_file() and p.suffix in ('.csv', '.png') and p.name not in ('design-options.csv', 'excitation.csv'):
            dest = folder/p.relative_to(origin); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, dest)
    before = sections((origin/'engineering-brief.md').read_text())
    en = case['language'] == 'en'
    names = ['Structure', 'Materials and sections', 'Supports and connections'] if en else ['结构概况', '材料与截面', '支座与连接']
    material = before[names[1]]
    if ref['kind'] == 'project':
        notes = {role: model_notes(ref[role+'Template'], parts=True, density=True)['材料与截面'] for role in ('primary', 'upper')}
        common = list(dict.fromkeys(p for p in notes['primary']+notes['upper'] if p in notes['primary'] and p in notes['upper'] or p.startswith('矩形截面的扭转常数')))
        material = '\n\n'.join(common+['### '+('主体' if role == 'primary' else '上部梁')+'\n\n'+'\n\n'.join(p for p in notes[role] if p not in common) for role in ('primary', 'upper')])
        material = render_text(public_wording(material), '.md', case['language'])
    supports = before[names[2]]
    # These old paragraphs prescribe a solution algorithm. The new connection
    # condition is stated once in the engineering-conditions section instead.
    paragraphs = supports.split('\n\n')
    prefixes = ('连接方式为', '连接方式：', 'Connection type:', 'Use one-way load transfer.',
                'The connection uses one-way', 'Use a rigidly connected assembly', 'Rigid connection:')
    filtered = []
    for p in paragraphs:
        if (ref['kind'] == 'project' and re.search(r'\b(?:assemble|merge|combine)\b|反力.*取负|先按.*求解|将上部与主体合为|每对节点合并', p, re.I)) or p.startswith(prefixes) or ('support reactions' in p and ('negative' in p or 'negat' in p)) or ('刚接整体' in p and ('合并' in p or '求解' in p)):
            continue
        filtered.append(p)
    supports = '\n\n'.join(filtered)
    upper = re.search(r'(### (?:Upper beam|上部梁)\n)(.*?)(?=### |\Z)', supports, re.S)
    if upper:
        explicit = upper[2].replace('at every node', 'at every upper-beam node').replace('所有节点均约束', '上部梁各节点约束')
        supports = supports[:upper.start(2)]+explicit+supports[upper.end(2):]
    # No geometric coordinate, connection, support or naming sentence is edited.
    return '\n\n'.join('## '+name+'\n\n'+value for name, value in zip(names, [before[names[0]], material, supports]))


def public_scopes(specifications):
    result = deepcopy(specifications)
    for spec in result.values():
        if spec['kind'] == 'reference-displacement':
            spec['scopeId'] = 'primary-reference'
            spec.pop('referenceLengthM')
            spec['lengthBasis'] = 'overall-X-extent-or-cantilever-height'
    return result
