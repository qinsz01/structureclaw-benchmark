"""Audit the selected structures across every turn, independently of responses."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

from .author import read,write
from .preflight import digest,signature
from .select import QUOTAS


def audit(staging,source,selection):
    staging,source=Path(staging),Path(source)
    cases=read(staging/'catalogue.json')['cases']
    sources=read(source/'catalogue.json')['cases']
    source_geometries=set()
    for c in sources:
        for t in c['turns']:
            source_geometries.add(signature(read(source/t['private'])))
    counts=Counter((c['level'],c['family'],c['language']) for c in cases)
    assert len(cases)==150 and len({c['id'] for c in cases})==150
    assert all(counts[level,family,language]==quota for level,quota in QUOTAS.items()
               for family in ('STD','MM','INT') for language in ('zh','en'))
    groups=defaultdict(set);new_source_duplicates=[];rows=[]
    for c in cases:
        expected=(dict(L1=2,L2=3,L3=4,L4=4)[c['level']] if c['family']=='INT' else 1)
        assert len(c['turns'])==expected
        for t in c['turns']:
            p=staging/t['private'];sig=signature(read(p));groups[sig].add(c['id'])
            if c['origin']=='新编' and sig in source_geometries:
                new_source_duplicates.append(c['id']+'/'+t['id'])
            rows.append(dict(caseId=c['id'],turnId=t['id'],geometry=sig,privateSha256=digest(p)))
    collisions=[sorted(ids) for ids in groups.values() if len(ids)>1]
    result=dict(at=datetime.now(timezone.utc).isoformat(),cases=len(cases),turns=len(rows),
        counts={'/'.join(k):v for k,v in sorted(counts.items())},
        newCases=dict(Counter(c['level'] for c in cases if c['origin']=='新编')),
        sourceCases=dict(Counter(c['level'] for c in cases if c['origin']!='新编')),
        allTurnCrossCaseGeometryCollisions=collisions,newAnyTurnSourceGeometryCollisions=new_source_duplicates,
        allPassed=not collisions and not new_source_duplicates,rows=rows,
        selectionSha256=digest(Path(selection)),stagingCatalogueSha256=digest(staging/'catalogue.json'),
        candidateCalls=0,readerCalls=0)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('staging','source','selection','output'):p.add_argument('--'+name,required=True)
    a=p.parse_args();result=audit(a.staging,a.source,a.selection);write(a.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False))
    raise SystemExit(not result['allPassed'])
