"""Public-only inventory guard for conditional selection instructions.

Checks released prose and task instruction against sealed public parses. The
vocabulary intentionally describes spatial predicates, exceptions, load and
support actions; general modeling definitions and direct ID lists are outside
this inventory. Unknown instructions fail instead of silently disappearing.
"""
from pathlib import Path
import json,re,argparse
OBJECT=r'节点|node|构件|member|梁|beam|柱|column|支座|support|中点|midpoint'
ACTION=r'作用|Apply|采用|Assign|约束|restrain|转 90|Rotate|释放|Release|Delete|分配|Distribute|设备恒载|equipment dead load|组|group|Retain a node|保留.*节点'
PREDICATE=r'最近|最高|nearest|highest|greatest|roof|屋面|outer|两侧|中跨|middle|between|之间|within|范围内|Level|层|left|right|左|右|except|excluding|除|gridline|轴|固定节点|restrained in X|角柱|边柱|中柱|corner columns|edge columns|interior columns|中点|midpoint|connected only to axial|仅与轴力杆'
def audit(edition,public_parses):
    edition=Path(edition);known={};rows=[]
    for f in public_parses:
        parsed=json.loads(Path(f).read_bytes());assert parsed['publicOnly'] and parsed['privateFilesRead']==0
        for case in parsed['rows']:known.setdefault(case['caseId'],[]).extend(r['text'] for r in case.get('clauses',case.get('records',[])))
    manifest=json.loads((edition/'manifest.json').read_bytes())
    for case in manifest['cases']:
        for turn in case['turns']:
            for p in sorted((edition/turn['public']).glob('*')):
                if p.name=='tool-contract.md' or p.suffix not in ['.md','.json']:continue
                text=json.loads(p.read_bytes())['instruction'] if p.name=='task.json' else p.read_text()
                for clause in re.split(r'\n\n|。|(?<=\.) (?=[A-Z])',text):
                    clause=clause.strip()
                    if not all(re.search(expr,clause,re.I) for expr in [OBJECT,ACTION,PREDICATE]):continue
                    rows.append({'caseId':case['id'],'turnId':turn['id'],'path':p.relative_to(edition).as_posix(),'text':clause,'covered':any(clause in k or k in clause for k in known.get(case['id'],[]))})
    hits=[r for r in rows if not r['covered']]
    return {'publicOnly':True,'privateFilesRead':0,'cases':len(manifest['cases']),'conditionalInstructions':len(rows),'hitCount':len(hits),'passed':not hits,'hits':hits,'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--edition',required=True);p.add_argument('--public-parses',nargs='+',required=True);p.add_argument('--output',required=True);a=p.parse_args();r=audit(a.edition,a.public_parses)
    with Path(a.output).open('x') as f:f.write(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k not in ['hits','rows']}));raise SystemExit(not r['passed'])
