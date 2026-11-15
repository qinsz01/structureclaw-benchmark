"""Check published engineering text separately from interface documentation."""
from collections import Counter
import argparse
import csv
import json
from pathlib import Path
import re

PATTERNS={
    'ordinal_location':r'标高从低到高第\s*\d+\s*排|[XY] 从小到大第\s*\d+\s*处',
    'coordinate_name':r'（X\s*=.*?Y\s*=.*?Z\s*=.*?）处的节点记为',
    'inaccessible_source':r'sourceId|source_registry',
    'missing_space':r'[\u3400-\u9fff][A-Za-z0-9]|[A-Za-z0-9][\u3400-\u9fff]',
    'extra_space':r'（\s+|\s+）|。[^\S\n]+',
    'positional_rounding':r'以上性质数值为舍入值',
    'unquoted_chinese_section':r'截面 [\u4e00-\u9fff]+',
    'internal_zone_prefix':r'分区 Z-',
    'reference_vector':r'参考向量',
    'section_rotation_value':r'截面转角为',
    'rectangular_properties':r'矩形[^。\n]*(?:A（m²）|I[yz]（m⁴）|J（m⁴）)\s*=',
    'rounding_check_value':r'舍入核对值',
    'space_after_section_quote':r'截面“[^”]+” +',
}


def english_word_count(text,allowed,interface=False):
    if interface:
        from .language_audit import INTERFACE_WORDS
        # Commands, JSON examples and inline literals are explicitly exempt in BRIEF-10.
        text=re.sub(r'```.*?```|`[^`]*`','',text,flags=re.S)
        text=re.sub(r'[A-Za-z0-9_./-]+\.(?:py|json|md|csv|png)','',text)
        allowed=allowed|{w for token in INTERFACE_WORDS for w in re.findall('[A-Za-z]{4,}',token)}
    return sum(w not in allowed for w in re.findall('[A-Za-z]{4,}',text))


def check(edition,source=None):
    edition=Path(edition);manifest=json.loads((edition/'manifest.json').read_text());allowed={'jobId'};cases={};protocol=Counter();counts=Counter({k:0 for k in [*PATTERNS,'english_word','duplicate_sentence','irrelevant_axial_member','rounding_before_sections','duplicate_rigid_connection','irrelevant_diagonal_numbering','irrelevant_i_rule','unnecessary_ownership','floor_convention']});hits=[]
    for c in manifest['cases']:
        folder=edition/'cases'/c['id']/'public';cases[c['id']]=c
        for p in folder.rglob('*'):
            if p.is_file():allowed.update(re.findall('[A-Za-z]{4,}',p.name))
            # A case/combination name explicitly defined in the public brief is a literal identifier.
            if p.suffix=='.md' and p.name!='tool-contract.md':
                for ident in re.findall(r'荷载组合 ([A-Za-z0-9_+.-]+)：',p.read_text()):allowed.update(re.findall('[A-Za-z]{4,}',ident))
            if p.name=='task.json':
                task=json.loads(p.read_text())
                # Only literal identifiers/keys in answer cards are exempt.
                def names(v):
                    if isinstance(v,dict):
                        for k,x in v.items():allowed.update(re.findall('[A-Za-z]{4,}',k));names(x)
                    elif isinstance(v,list):
                        for x in v:names(x)
                    elif isinstance(v,str):
                        if re.fullmatch(r'[A-Za-z0-9_.:/-]+',v):allowed.update(re.findall('[A-Za-z]{4,}',v))
                names(task)
    scanned=0;protocol_files=0
    for cid,c in cases.items():
        axial=True;ms={}
        if source:
            from .rewrite import models
            ref=json.loads((Path(source)/c['turns'][0]['private']).read_text());ms=models(ref);axial=any(e['type'] in ['truss','brace'] for m in ms.values() for e in m['elements'])
        for p in sorted((edition/'cases'/cid/'public').rglob('*')):
            if p.suffix not in ['.md','.csv']:continue
            scanned+=1;text=p.read_text();found=Counter()
            for name,pattern in PATTERNS.items():found[name]+=len(re.findall(pattern,text))
            found['english_word']+=english_word_count(text,allowed,p.name=='tool-contract.md')
            sentences=[s.strip() for s in re.findall(r'[^。！？\n]+[。！？]|^[A-Z][^\n]+[.!?]$',text,re.M) if s.strip() and not s.startswith('#')]
            found['duplicate_sentence']+=sum(n-1 for n in Counter(sentences).values() if n>1)
            if not axial:found['irrelevant_axial_member']+=len(re.findall('桁架|斜撑',text))
            rigid=re.findall(r'(?:梁柱连接|梁端连接|柱端连接)未注明释放时为刚接',text)
            found['duplicate_rigid_connection']+=max(0,len(rigid)-1)
            rounding=text.find('本题所列截面性质')
            if rounding>=0:found['rounding_before_sections']+=sum(m.start()>rounding for m in re.finditer(r'截面\S* (?:为矩形|的性质为：)|截面“[^”]+” *(?:为矩形|的性质为：)',text))
            if p.suffix=='.md' and p.name!='tool-contract.md':
                conventions=text if p.name=='engineering-brief.md' else (edition/c['turns'][0]['public']/'engineering-brief.md').read_text()+text
                found['floor_convention']+=int(bool(re.search(r'\d+ 层',text)) and conventions.count('第 n 层指自下而上')!=1)
            if p.suffix=='.csv':
                rows=list(csv.DictReader(text.splitlines()))
                if rows and '所属' in rows[0]:found['unnecessary_ownership']+=int(len({r['所属'] for r in rows})<2)
            if '两表的“所属”' in text:
                with (p.parent/'nodes.csv').open() as f:rows=list(csv.DictReader(f))
                found['unnecessary_ownership']+=int(len({r.get('所属') for r in rows})<2)
            if ms:
                for block in re.split(r'(?=^### )|(?=^## )',text,flags=re.M):
                    role='primary' if block.startswith('### 主体') else 'upper' if block.startswith('### 上部梁') else None
                    selected=[ms[role]] if role in ms else list(ms.values())
                    diagonal=any(a['z']!=b['z'] and any(a[k]!=b[k] for k in 'xy') for model in selected for e in model['elements'] for a,b in [[next(n for n in model['nodes'] if n['id']==nid) for nid in e['nodes']]])
                    if not diagonal:found['irrelevant_diagonal_numbering']+=len(re.findall(r'再将斜杆|再斜杆|和斜杆（',block))
                    for kind,rule in re.findall(r'各(梁|柱|桁架杆|斜撑) i 端在([^。]+?)(?=；各|。)',block):
                        t={'梁':'beam','柱':'column','桁架杆':'truss','斜撑':'brace'}[kind]
                        pairs=[(next(n for n in m['nodes'] if n['id']==e['nodes'][0]),next(n for n in m['nodes'] if n['id']==e['nodes'][1])) for m in selected for e in m['elements'] if e['type']==t]
                        found['irrelevant_i_rule']+=int(not pairs)
                        found['irrelevant_i_rule']+=int('X 相同时取 Y 较小端' in rule and not any(a['x']==b['x'] and a['y']!=b['y'] for a,b in pairs))
                        found['irrelevant_i_rule']+=int('水平杆取' in rule and not any(a['z']==b['z'] for a,b in pairs))
            counts.update(found)
            if p.name=='tool-contract.md':protocol.update(found);protocol_files+=1
            for name,n in found.items():
                if n:hits.append({'path':str(p.relative_to(edition)),'check':name,'count':n,'interfaceDocumentation':p.name=='tool-contract.md'})
    editable={k:counts[k]-protocol[k] for k in counts}
    return {'scannedMarkdownAndCsv':scanned,'allPublicText':dict(counts),'interfaceDocumentation':{'files':protocol_files,'hits':dict(protocol)},'engineeringText':editable,'engineeringPassed':not any(editable.values()),'allPassed':not any(counts.values()),'allowedEnglishTokens':sorted(allowed),'hits':hits}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=check(a.edition,a.source);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['hits','allowedEnglishTokens']},ensure_ascii=False));raise SystemExit(not r['engineeringPassed'])
