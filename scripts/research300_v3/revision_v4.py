"""Minimal generator revision over a verified v3-v3 public release."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from .packets import revision
from .rewrite import localize_packet


def revise(source,output):
    source,output=Path(source),Path(output)
    manifest=json.loads((source/'manifest.json').read_bytes())
    if output.exists():raise FileExistsError('A new edition directory is required')
    for f in manifest['files']:
        if hashlib.sha256((source/f['path']).read_bytes()).hexdigest()!=f['sha256']:
            raise ValueError('Source binding differs: '+f['path'])
    shutil.copytree(source,output)
    selected={f'V3-INT-{n:03}' for n in range(55,67)}
    assert selected<={c['id'] for c in manifest['cases']}
    for case in manifest['cases']:
        if case['id'] not in selected:continue
        previous=json.loads((source/case['turns'][1]['private']).read_bytes())
        turn=case['turns'][2];ref=json.loads((source/turn['private']).read_bytes())
        revision(output/turn['public'],case,ref,source/turn['public'],previous)
        localize_packet(output/turn['public'],case['language'])
    manifest['edition']='research300-v3-v4'
    manifest['files']=[{'path':p.relative_to(output).as_posix(),
        'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
        for p in sorted(output.rglob('*')) if p.is_file() and p.name!='manifest.json']
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    differences=[f['path'] for f in manifest['files'] if (source/f['path']).read_bytes()!=(output/f['path']).read_bytes()]
    expected={f'cases/{c}/public/t3/{name}' for c in selected for name in ['task.json','engineering-revision.md']}
    assert set(differences)==expected,differences
    return {'edition':manifest['edition'],'changedFiles':differences+['manifest.json'],'privateUnchanged':560}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','output']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(revise(a.source.resolve(),a.output.resolve()),ensure_ascii=False))
