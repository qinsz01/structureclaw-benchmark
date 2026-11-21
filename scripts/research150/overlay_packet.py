"""Apply a registered public-only repair to a fresh immutable reader packet."""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import argparse
import os
import shutil

from .author import read,write
from .preflight import digest


def apply(source,repair,output):
    index=deepcopy(read(source/'PUBLIC-INDEX.json'));record=read(repair/'REPAIR.json')
    replacements={(r['caseId'],r['turnId'],Path(r['path']).name):r for r in record['files']}
    shutil.copytree(source,output,copy_function=os.link)
    used=set()
    for c in index['packets']:
        for t in c['turns']:
            for f in t['files']:
                key=(c['caseId'],t['id'],Path(f['path']).name)
                if key not in replacements:continue
                r=replacements[key];new=repair/r['path'];target=output/f['path']
                assert f['sha256']==r['originalSha256'] and digest(new)==r['sha256']
                assert digest(target)==r['originalSha256']
                target.unlink();os.link(new,target)
                f.update(sha256=r['sha256'],bytes=new.stat().st_size);used.add(key)
    assert used==set(replacements),'Every registered repair must have an issued target'
    index['publicRepair']=dict(sourceIndexSha256=digest(source/'PUBLIC-INDEX.json'),
                             files=[dict(caseId=r['caseId'],turnId=r['turnId'],sha256=r['sha256'],originalSha256=r['originalSha256']) for r in record['files']])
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
    return dict(cases=len(index['packets']),replacedSheets=len(used),indexSha256=digest(output/'PUBLIC-INDEX.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','repair','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(apply(a.source,a.repair,a.output))
