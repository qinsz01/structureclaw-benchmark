"""Copy byte-bound public materials into an independent-reader packet.

The packet includes no private files. A prior image review may be reused only
by exact SHA256; every other image remains pending an actual visual inspection.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import os
import shutil

from .author import read,write
from .preflight import digest


def build(staging,drafts,output,tools,previous=None):
    cases=read(staging/'catalogue.json')['cases']
    found={};checks=[]
    for draft in drafts:
        for record_path in (draft/'completed').glob('*.json'):
            record=read(record_path);cid=record['caseId']
            assert cid not in found,'Duplicate completed case'
            checks.extend((draft/f['path'],f['sha256']) for f in record['files'])
            found[cid]=draft
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(pool.map(lambda pair:digest(pair[0])==pair[1],checks)), 'Draft bytes changed'
    cases=[c for c in cases if c['id'] in found]
    output.mkdir(exist_ok=False,parents=True)
    shutil.copytree(tools,output/'TOOLS')
    contract=Path(__file__).with_name('tool-contract.md')
    for name in ('tool-contract.md','quantity-contract.md'):
        shutil.copyfile(contract,output/'TOOLS'/name)
    tool_manifest=read(output/'TOOLS/manifest.json')
    tool_manifest['files']=[dict(path=p.relative_to(output/'TOOLS').as_posix(),sha256=digest(p),bytes=p.stat().st_size)
                            for p in sorted((output/'TOOLS').rglob('*')) if p.is_file() and p.name!='manifest.json']
    (output/'TOOLS/manifest.json').unlink()
    write(output/'TOOLS/manifest.json',tool_manifest)
    packets=[]
    for c in cases:
        turns=[]
        for t in c['turns']:
            source=found[c['id']]/t['public'];dest=output/c['family']/c['id']/t['id']
            dest.mkdir(parents=True)
            for p in source.iterdir():
                if p.is_file() and p.name!='task.json':
                    # Completed drafts are immutable; a same-filesystem link
                    # avoids copying thousands of raster files over NAS.
                    try:os.link(p,dest/p.name)
                    except OSError:shutil.copyfile(p,dest/p.name)
            turns.append(dict(id=t['id'],files=[dict(path=p.relative_to(output).as_posix(),sha256=digest(p),bytes=p.stat().st_size)
                                                for p in sorted(dest.iterdir()) if p.is_file()]))
        packets.append(dict(caseId=c['id'],family=c['family'],language=c['language'],level=c['level'],turns=turns))
    index=dict(candidateCalls=0,packets=packets,privateFilesIncluded=False)
    write(output/'PUBLIC-INDEX.json',index)
    for family in ('STD','MM','INT'):
        images=defaultdict(list)
        for c in packets:
            if c['family']!=family:continue
            for t in c['turns']:
                for f in t['files']:
                    if f['path'].endswith('.png'):images[f['sha256']].append(f['path'])
        prior=set()
        if previous:
            d=read(previous/family/'VIEWS.json');rows=d if isinstance(d,list) else d['views']
            prior={r['sha256'] for r in rows if r.get('viewed',r.get('actually_viewed',False))}
        write(output/(family+'-IMAGE-REVIEW.json'),dict(unique=len(images),priorExactShaReused=len(set(images)&prior),
              pending=len(set(images)-prior),images=[dict(sha256=s,path=paths[0],occurrences=paths,priorExactShaViewed=s in prior)
              for s,paths in images.items()]))
    return dict(cases=len(cases),turns=sum(len(c['turns']) for c in cases),manifestSha256=digest(output/'PUBLIC-INDEX.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('staging','output','tools'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--draft',type=Path,action='append',required=True)
    p.add_argument('--previous',type=Path)
    a=p.parse_args();print(build(a.staging,a.draft,a.output,a.tools,a.previous))
