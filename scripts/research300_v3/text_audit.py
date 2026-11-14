"""Check every published text carrier; preserve the frozen tool protocol verbatim."""
from collections import Counter
import argparse
import json
from pathlib import Path
import re

PATTERNS={
    'ordinal_location':r'标高从低到高第\s*\d+\s*排|[XY] 从小到大第\s*\d+\s*处',
    'coordinate_name':r'（X\s*=.*?Y\s*=.*?Z\s*=.*?）处的节点记为',
    'inaccessible_source':r'sourceId|source_registry',
    'missing_space':r'[\u4e00-\u9fff](?:[JMnUSG][0-9][A-Za-z0-9_-]*|[0-9]+(?:层|轮|跨))|[A-Za-z][A-Za-z0-9_-]*[0-9][\u4e00-\u9fff]',
    'extra_space':r'（\s+|\s+）|。[^\S\n]+',
}


def check(edition,source=None):
    edition=Path(edition);manifest=json.loads((edition/'manifest.json').read_text());allowed={'jobId'};cases={};protocol=Counter();counts=Counter({k:0 for k in [*PATTERNS,'english_word','duplicate_sentence','irrelevant_axial_member']});hits=[]
    for c in manifest['cases']:
        folder=edition/'cases'/c['id']/'public';cases[c['id']]=c
        for p in folder.rglob('*'):
            if p.is_file():allowed.update(re.findall('[A-Za-z]{4,}',p.name))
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
        axial=True
        if source:
            from .rewrite import models
            ref=json.loads((Path(source)/c['turns'][0]['private']).read_text());axial=any(e['type'] in ['truss','brace'] for m in models(ref).values() for e in m['elements'])
        for p in sorted((edition/'cases'/cid/'public').rglob('*')):
            if p.suffix not in ['.md','.csv']:continue
            scanned+=1;text=p.read_text();found=Counter()
            for name,pattern in PATTERNS.items():found[name]+=len(re.findall(pattern,text))
            found['english_word']+=sum(w not in allowed for w in re.findall('[A-Za-z]{4,}',text))
            sentences=[s.strip() for s in re.findall(r'[^。！？\n]+[。！？]|^[A-Z][^\n]+[.!?]$',text,re.M) if s.strip() and not s.startswith('#')]
            found['duplicate_sentence']+=sum(n-1 for n in Counter(sentences).values() if n>1)
            if not axial:found['irrelevant_axial_member']+=len(re.findall('桁架|斜撑',text))
            counts.update(found)
            if p.name=='tool-contract.md':protocol.update(found);protocol_files+=1
            for name,n in found.items():
                if n:hits.append({'path':str(p.relative_to(edition)),'check':name,'count':n,'frozenProtocol':p.name=='tool-contract.md'})
    editable={k:counts[k]-protocol[k] for k in counts}
    return {'scannedMarkdownAndCsv':scanned,'allPublicText':dict(counts),'unchangedProtocol':{'files':protocol_files,'hits':dict(protocol)},'engineeringText':editable,'engineeringPassed':not any(editable.values()),'allPassed':not any(counts.values()),'allowedEnglishTokens':sorted(allowed),'hits':hits}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=check(a.edition,a.source);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['hits','allowedEnglishTokens']},ensure_ascii=False));raise SystemExit(not r['engineeringPassed'])
