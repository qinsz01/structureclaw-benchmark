"""Audit every visible text carrier, with explicit interface/answer-token exemptions."""
from collections import Counter
import json
from pathlib import Path
import re

from .languages import HAN

INTERFACE_WORDS=set('''SI JSON CSV PNG MPa mm kg kN m s t rad Hz tonne mrad N E G X Y Z A B C D Q W J Iy Iz Iyz M2 M3 V2 V3 T Fx Fy Fz Mx My Mz ux uy uz rx ry rz wx wy wz i j n a p q g L H b h l nu rho 3D P U UUID ID SESSION TOOLS SCRATCH StructureModelV2 pydantic Python schema model shape nodes node materials sections B H analysis static modal transient selection kind case combination SERVICE YOUR_CASE YOUR_COMBINATION parameters analysisType numModes direction x time_history timeStep duration dampingRatio groundMotion groundMotionFile groundMotionUnit monitorNodeIds monitorElementIds monitorSupportNodeIds ok jobId state analysisResult results data displacements reactions memberResponses position side right left dynamicResult modes period frequency effectiveMass modeShape time operation max_abs jobIds quantities derived clarifications ACTUAL_JOB_UUID PUBLIC_REQUEST_ID reportIds requests value unit governingOperand governingSelection id null tiePolicy first any selectedScheme schemes maximum volume feasible modeShapes modeNumber values PUBLIC_NODE_ID field question geometry ySpan requestedOutputs maximumAxialForce scope FIELD_NAME path reason issues replace add remove current baseline relocated abs sqrt metrics force lateral uz governingJoint governingMember positionM component design G0 G1 G2 jobIdsByScenario relativeChangeWhenRequested jobIdsByModel combined upper primary upperVertical primaryVertical primaryLateral primaryEndAction transfers upperSupport primaryJoint fx fz material section constraints constraintHint self_weight REVERSE TOTAL OUTER MIDDLE WEST EAST BRACE STEEL OpenSees PKPM YJK V2'''.split())
INTERFACE_WORDS.update('tip-0 tip-2 AB BC CD BT S M c y at Ag ALg X-Z s2 fy mx my mz state.analysisResult.results state.dynamicResult.data parameters.analysisType N.m kN.mm N.mm D_eq BX BY'.split())
TOKENS=re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:[.-][A-Za-z0-9_]+)*')
EXPLANATORY={'title','instruction','interactionRule','loadInput','authoringBasis'}

ENGLISH_PROSE={
    'semicolon_capital_clause':r'; (?:The|Label|Apply|Allocate|Calculate|Integrate|Distribute|Retain|Transfer|Assign|Provide|Restrain|Release|Use|Keep|Report|Monitor|Ground)\b',
    'tilde_range':r'(?<=[A-Za-z0-9])~(?=[A-Za-z0-9])',
    'of_type':r'\bof type\b',
    'nested_member_alias':r'\bThe the\b|is [A-Za-z0-9_-]+ between (?:truss|beam|column)',
    'phantom_single_axis_range':r'gridlines 1[–~]1',
    'duplicated_zone':r'Load zone (?:west|east) zone',
    'singular_span':r'\b1 (?:spans|segments)\b',
    'planar_grid_intersection':r'intersection of gridlines \d+(?![\d/]) at Level|column at gridlines \d+(?![\d/])\b',
    'repeated_node_word':r'\bnode [A-Za-z0-9_-]+, node\b|node at the (?:base )?node\b|node support \d',
    'answer_card':r'answer[ -]card',
    'british_spelling':r'\b(?:storey|storeys|multistorey|centre|centres|analyse|analysed)\b',
    'concatenated_scope':r'\bmembers at Level \d+ members\b|\bElev\. [\d.]+ m each\b',
    'comma_chained_time_history':r'time-history analysis, time step',
    'capitalized_command':r'(?m)^Python3? /',
    'capitalized_field':r'\bUz is|\bTransfers covers|\bJobIdsByModel\b',
    'counted_support':r'support \d+ counted from the left',
    'duplicated_direction':r'rising toward the upper (?:right|left) rising',
}
SHARED_PROSE={
    'awkward_load_target':r'\b(?:load|loads) to [（(]|(?:线荷载|集中荷载)(?:施加于|作用于)[（(]',
    'repeated_target_noun':r'\b(member|node)s? [A-Za-z0-9_-]+(?:,? and |[,;] )\1s?\b|(构件|节点) [A-Za-z0-9_-]+\s*[、及]\s*\2 ',
    'zero_force_component':r'\b[FwM][xyz] = -?0(?:\.0+)? (?:kN|kN/m)',
    'unit_before_value':r'(?:E|G|ρ)[（(](?:MPa|kg/m³)[）)] =',
    'clip_zone':r'分区在 X 方向截断|Clip load zones',
    'blanket_live_total':r'调整活荷载分区时，总量保持初始分区值不变|Keep the total live load equal to its initial value when changing',
    'identity_section_scaling':r'宽、高分别乘以 (?:1、|[^，。]+、1[，。])|width and depth[^.\n]*by (?:1 and|[^,]+ and 1,)',
    'repeated_planar_restraints':r'平面外仍约束 uy、rx、rz|retain uy, rx and rz out of plane',
    'undefined_restraint_convention':r'其余自由度按上述约定处理|apply the preceding conventions to the other degrees',
    'obsolete_instruction':r'根据图表和建模约定|supplied material and modeling conventions',
}


def visible_task(task):
    def strings(value):
        if isinstance(value,str):yield value
        elif isinstance(value,list):
            for item in value:yield from strings(item)
        elif isinstance(value,dict):
            for item in value.values():yield from strings(item)
    return '\n'.join(s for key,value in task.items() if key in EXPLANATORY for s in strings(value))


def audit_languages(edition,annotations=()):
    edition=Path(edition);manifest=json.loads((edition/'manifest.json').read_text());counts=Counter(english_han=0,chinese_english_word=0,chinese_variable_space=0,english_duplicate_sentence=0,english_reference_vector=0,english_obsolete_file=0,english_irrelevant_member_type=0,english_ordinal_location=0);counts.update({k:0 for k in [*ENGLISH_PROSE,*SHARED_PROSE,'unused_length_unit','query_retains_inputs','axial_torsion_formula','flat_roof_slope_rule','planar_corner_column','wave_after_retention','irrelevant_support_displacement','irrelevant_tie_rule']});hits=[]
    # Only literal schema keys and single-token answer identifiers are exempt.
    allowed=set(INTERFACE_WORDS)
    def names(value):
        if isinstance(value,dict):
            for k,v in value.items():allowed.update(TOKENS.findall(k));names(v)
        elif isinstance(value,list):
            for v in value:names(v)
        elif isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_.:/-]+',value):allowed.update(TOKENS.findall(value))
    for c in manifest['cases']:
        for t in c['turns']:names(json.loads((edition/t['public']/'task.json').read_text()))
    scanned=Counter()
    def inspect(text,language,path,protocol=False):
        found=Counter()
        for k,pattern in SHARED_PROSE.items():found[k]+=len(re.findall(pattern,text))
        if language=='en':
            for k,pattern in ENGLISH_PROSE.items():found[k]+=len(re.findall(pattern,text))
            found['english_han']=len(HAN.findall(text))
            sentences=[s.strip() for s in re.split(r'(?<!\d)\.(?=\s|$)',text) if len(s.strip())>35 and '\n' not in s.strip()]
            found['english_duplicate_sentence']=sum(n-1 for n in Counter(sentences).values() if n>1)
            found['english_reference_vector']=len(re.findall(r'reference vector|section rotation (?:is|=) 0',text,re.I))
            found['english_ordinal_location']=len(re.findall(r'row \d+ from (?:the )?bottom|position \d+ in increasing [XY]',text,re.I))
            found['english_obsolete_file']=len(re.findall(r'load-recipe\.json|model-convention\.json|materials\.json|metadata\.json|change-order\.json|source_registry',text))
        else:
            body=re.sub(r'```.*?```','',text,flags=re.S)
            body=re.sub(r'`[^`]*`','',body)
            # Filenames and paths are literals, including tool-directory paths.
            body=re.sub(r'(?:[A-Za-z0-9_./-]+\.(?:py|json|md|csv|png))','',body)
            words=[w for w in TOKENS.findall(body) if w not in allowed and not re.fullmatch(r'(?:[JMnUSGQCVB][0-9][A-Za-z0-9_.-]*|[cxy][0-9]+-[0-9]+-[0-9]+|s[0-9]+|[eE]-[0-9]+|(?:SRC-|INT-|STD-|MM-|Z-)[A-Za-z0-9_.-]*)',w)]
            found['chinese_english_word']=len(words)
            found['chinese_variable_space']=len(re.findall(r'[\u3400-\u9fff][A-Za-z0-9]|[A-Za-z0-9][\u3400-\u9fff]',body))
            if words:hits.append({'path':path,'words':dict(Counter(words))})
        counts.update(found);scanned[language]+=1
        for k,n in found.items():
            if n:hits.append({'path':path,'check':k,'count':n})
    for c in manifest['cases']:
        from .rewrite import models
        ms=models(json.loads((edition/c['turns'][0]['private']).read_text()))
        types={e['type'] for model in ms.values() for e in model['elements']}
        planar=all(model['coordinate_system']['dimension']=='2d' for model in ms.values())
        sloping=False
        if c['level'] not in ['L1','L2']:
            ref=json.loads((edition/c['turns'][0]['private']).read_text())
            if ref['kind']=='project':
                ns={n['id']:n for n in ms['upper']['nodes']};sloping=any(ns[e['nodes'][0]]['z']!=ns[e['nodes'][1]]['z'] for e in ms['upper']['elements'])
            else:
                from .analyses import widths
                rules=ref['scenarios'][0]['loadRules'] if ref['kind']=='analysis' else ref['loadRules']
                sloping=any(a['z']!=b['z'] for line,_ in widths(ms['structure'],rules) for a,b in zip(line,line[1:]))
        for t in c['turns']:
            folder=edition/t['public']
            for p in sorted(folder.rglob('*')):
                if p.suffix not in ['.md','.csv','.json']:continue
                value=json.loads(p.read_text()) if p.suffix=='.json' else None
                text=json.dumps(value,ensure_ascii=False) if c['language']=='en' and value is not None else visible_task(value) if value is not None else p.read_text()
                inspect(text,c['language'],p.relative_to(edition).as_posix(),p.name=='tool-contract.md')
                if p.name.startswith('engineering-'):
                    contextual=Counter()
                    current=json.loads((edition/t['private']).read_text())
                    current_model=current['scenarios'][0]['model'] if current['kind']=='analysis' else current.get('model')
                    if p.name=='engineering-revision.md' and current_model:
                        settlements=any(l['type']=='displacement' for c in current_model['load_cases'] for l in c['loads'])
                        contextual['irrelevant_support_displacement']=int(not settlements and bool(re.search(r'支座位移不变|keeping prescribed support displacements unchanged',text)))
                        if re.search(r'距离相同|break ties',text):
                            from .analyses import roof_lines
                            x=float(re.search(r'X = ([+\-0-9.e]+) m',text)[1]);roof=[n for line in roof_lines(current_model) for n in line];distance=min(abs(n['x']-x) for n in roof);tied=[n for n in roof if abs(n['x']-x)==distance]
                            contextual['irrelevant_tie_rule']=int(len(tied)<2 or current_model['coordinate_system']['dimension']=='2d' and '|Y|' in text)

                    contextual['unused_length_unit']=int('ρAg/1000' in text and 'ρALg/1000' not in text and bool(re.search(r'L 为 m|m for L',text)))
                    contextual['query_retains_inputs']=int(bool(re.search(r'只查询结果|requests results only',text)) and bool(re.search(r'其余输入保持不变|Keep all other inputs',text)))
                    contextual['axial_torsion_formula']=int(not types&{'beam','column'} and 'J = at³' in text)
                    contextual['flat_roof_slope_rule']=int(c['level'] not in ['L1','L2'] and not sloping and bool(re.search(r'实际斜面面积|actual sloping area',text)))
                    contextual['planar_corner_column']=int(planar and bool(re.search(r'^角柱采用|to corner columns?\b',text,re.M)))
                    contextual['wave_after_retention']=int(bool(re.search(r'(?:其余输入保持不变|Keep all other inputs unchanged)[\s\S]+(?:地震波|[Gg]round motion)',text)))
                    counts.update(contextual)
                    for k,n in contextual.items():
                        if n:hits.append({'path':p.relative_to(edition).as_posix(),'check':k,'count':n})
                if c['language']=='en' and p.name.startswith('engineering-'):
                    for kind in ['beam','column','truss','brace']:
                        n=len(re.findall(r'\b'+kind+r's?\b',text,re.I)) if kind not in types else 0
                        counts['english_irrelevant_member_type']+=n
                        if n:hits.append({'path':p.relative_to(edition).as_posix(),'check':'english_irrelevant_member_type','type':kind,'count':n})
    for row in annotations:inspect('\n'.join(row['labels']),row['language'],row['caseId']+'/'+row['role']+'/'+row['file'])
    return {'scanned':dict(scanned),'counts':dict(counts),'passed':not any(counts.values()),'whitelist':sorted(allowed),'hits':hits}
