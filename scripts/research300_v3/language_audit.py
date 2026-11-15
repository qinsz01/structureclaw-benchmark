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


def visible_task(task):return json.dumps({k:v for k,v in task.items() if k in EXPLANATORY},ensure_ascii=False)


def audit_languages(edition,annotations=()):
    edition=Path(edition);manifest=json.loads((edition/'manifest.json').read_text());counts=Counter(english_han=0,chinese_english_word=0,chinese_variable_space=0,english_duplicate_sentence=0,english_reference_vector=0,english_obsolete_file=0,english_irrelevant_member_type=0,english_ordinal_location=0);hits=[]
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
        if language=='en':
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
            found['chinese_variable_space']=len(re.findall(r'[\u3400-\u9fff][XYZ] =',body))
            if words:hits.append({'path':path,'words':dict(Counter(words))})
        counts.update(found);scanned[language]+=1
        for k,n in found.items():
            if n:hits.append({'path':path,'check':k,'count':n})
    for c in manifest['cases']:
        from .rewrite import models
        types={e['type'] for model in models(json.loads((edition/c['turns'][0]['private']).read_text())).values() for e in model['elements']}
        for t in c['turns']:
            folder=edition/t['public']
            for p in sorted(folder.rglob('*')):
                if p.suffix not in ['.md','.csv','.json']:continue
                value=json.loads(p.read_text()) if p.suffix=='.json' else None
                text=json.dumps(value,ensure_ascii=False) if c['language']=='en' and value is not None else visible_task(value) if value is not None else p.read_text()
                inspect(text,c['language'],p.relative_to(edition).as_posix(),p.name=='tool-contract.md')
                if c['language']=='en' and p.name.startswith('engineering-'):
                    for kind in ['beam','column','truss','brace']:
                        n=len(re.findall(r'\b'+kind+r's?\b',text,re.I)) if kind not in types else 0
                        counts['english_irrelevant_member_type']+=n
                        if n:hits.append({'path':p.relative_to(edition).as_posix(),'check':'english_irrelevant_member_type','type':kind,'count':n})
    for row in annotations:inspect('\n'.join(row['labels']),row['language'],row['caseId']+'/'+row['role']+'/'+row['file'])
    return {'scanned':dict(scanned),'counts':dict(counts),'passed':not any(counts.values()),'whitelist':sorted(allowed),'hits':hits}
