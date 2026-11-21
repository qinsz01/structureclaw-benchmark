"""Render only revised support sheets, preserving all physical private inputs."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse

from .author import read,write
from .drawings import Issue
from .preflight import digest


def one(payload):
    source,output,case=payload;rows=[]
    for turn in case['turns']:
        ref=read(source/turn['private'])
        model=ref.get('model') or ref.get('scenarios',[{}])[0].get('model')
        if not model or model['coordinate_system']['dimension']!='2d':continue
        original=sorted((source/turn['public']).glob('*-supports.png'))
        assert original,'Issued support sheets required'
        folder=output/turn['public'];folder.mkdir(parents=True)
        issue=Issue(folder,model,case['language']);issue.supports()
        generated=sorted(folder.glob('*.png'));assert len(generated)==len(original),'Support-sheet pagination changed; full turn rerender required'
        for new,old in zip(generated,original):
            final=folder/old.name;new.rename(final)
            rows.append(dict(caseId=case['id'],turnId=turn['id'],path=final.relative_to(output).as_posix(),
                             originalSha256=digest(old),sha256=digest(final),privateSha256=digest(source/turn['private'])))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(exist_ok=False,parents=True)
    cases=read(a.source/'catalogue.json')['cases'] if (a.source/'catalogue.json').exists() else None
    assert cases,'Source must carry its bound catalogue'
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=[row for group in pool.map(one,[(a.source,a.output,c) for c in cases]) for row in group]
    write(a.output/'REPAIR.json',dict(candidateCalls=0,physicalInputsChanged=False,reason='Clarify planar scope of remaining free motions',files=rows))
    print(dict(cases=len({r['caseId'] for r in rows}),sheets=len(rows)),flush=True)
