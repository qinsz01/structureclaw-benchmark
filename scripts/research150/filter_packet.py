"""Remove preregistered intrinsic-defect cases from a fresh public packet."""
from collections import Counter,defaultdict
from copy import deepcopy
from pathlib import Path
import argparse
import os
import shutil

from .author import read,write
from .preflight import digest


def filter_packet(source,drops,output):
    record=read(drops);assert record['candidateCalls']==0
    excluded={d['caseId'] for d in record['dropped']}
    assert all(d['replacement'] is None and d['reason'] for d in record['dropped'])
    index=deepcopy(read(source/'PUBLIC-INDEX.json'));removed=[c for c in index['packets'] if c['caseId'] in excluded]
    index['packets']=[c for c in index['packets'] if c['caseId'] not in excluded]
    cells=Counter((c['level'],c['family'],c['language']) for c in index['packets'])
    assert 120<=len(index['packets'])<=150
    for level,minimum in record['minimumPerCell'].items():
        for family in ('STD','MM','INT'):
            for language in ('zh','en'):assert cells[level,family,language]>=minimum
    assert len(index['packets'])==record['remainingCases']
    assert sum(len(c['turns']) for c in index['packets'])==record['remainingTurnsPerModel']
    shutil.copytree(source,output,copy_function=os.link,
                    ignore=shutil.ignore_patterns('FILTER-COMPLETE.json'))
    for c in removed:
        assert Path(c['caseId']).name==c['caseId'] and c['family'] in ('STD','MM','INT')
        shutil.rmtree(output/c['family']/c['caseId'])
    index['qualityFilter']=dict(sourceIndexSha256=digest(source/'PUBLIC-INDEX.json'),
                               droppedCaseIds=sorted(excluded),authoritySha256=digest(drops))
    (output/'PUBLIC-INDEX.json').unlink();write(output/'PUBLIC-INDEX.json',index)
    for family in ('STD','MM','INT'):
        previous=read(source/(family+'-IMAGE-REVIEW.json'))
        prior={r['sha256'] for r in previous['images'] if r['priorExactShaViewed']}
        images=defaultdict(list)
        for c in index['packets']:
            if c['family']!=family:continue
            for t in c['turns']:
                for f in t['files']:
                    if f['path'].endswith('.png'):images[f['sha256']].append(f['path'])
        path=output/(family+'-IMAGE-REVIEW.json');path.unlink()
        write(path,dict(unique=len(images),priorExactShaReused=len(set(images)&prior),pending=len(set(images)-prior),
                       images=[dict(sha256=s,path=paths[0],occurrences=paths,priorExactShaViewed=s in prior) for s,paths in images.items()]))
    result=dict(cases=len(index['packets']),turns=sum(len(c['turns']) for c in index['packets']),
                removedCaseIds=[c['caseId'] for c in removed],indexSha256=digest(output/'PUBLIC-INDEX.json'))
    write(output/'FILTER-COMPLETE.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','drops','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(filter_packet(a.source,a.drops,a.output))
