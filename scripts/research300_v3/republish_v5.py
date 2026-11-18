"""Render bound, unchanged mechanical references into a fresh edition.

This is also the opposite-language and deterministic-rendering entry point.
It never recalculates or patches a private reference.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil

from .documents import write
from .packets_v5 import render, table


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def republish(source, output, opposite=False, low_opposite=None):
    source, output = Path(source), Path(output)
    manifest = json.loads((source/'manifest.json').read_bytes())
    for row in manifest['files']:
        if sha(source/row['path']) != row['sha256']:
            raise ValueError('Bound input changed: '+row['path'])
    output.mkdir(parents=True, exist_ok=False)
    cases = deepcopy(manifest['cases'])
    opposite_cases = {}
    if opposite:
        if not low_opposite:
            raise ValueError('Opposite rendering requires the bound old low-level edition')
        opposite_cases = {c['id']: c for c in json.loads((Path(low_opposite)/'manifest.json').read_bytes())['cases']}
    for case in cases:
        if case['level'] in ('L1', 'L2'):
            origin = Path(low_opposite) if opposite else source
            shutil.copytree(origin/'cases'/case['id'], output/'cases'/case['id'])
            if opposite:
                case.update(deepcopy(opposite_cases[case['id']]))
            continue
        if opposite:
            case['language'] = 'zh' if case['language'] == 'en' else 'en'
            case['title'] = opposite_cases[case['id']]['title']
        for ordinal, turn in enumerate(case['turns'], 1):
            dest = output/turn['private']; dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/turn['private'], dest)
            render(output/turn['public'], case, json.loads(dest.read_bytes()), ordinal,
                   baseline=Path(low_opposite) if opposite else Path(__file__).resolve().parents[2]/'corpora/research300-v3-v4')
    for name in ('legacy-source',):
        if (source/name).exists():
            shutil.copytree(source/name, output/name)
    if (source/'source_registry.json').exists():
        shutil.copyfile(source/'source_registry.json', output/'source_registry.json')
    summary = deepcopy(manifest['summary'])
    summary['language'] = {language: sum(c['language'] == language for c in cases) for language in ('zh', 'en')}
    write(output/'catalogue.json', {'schemaVersion': 3, 'summary': summary, 'cases': cases})
    keys = ['id', 'family', 'level', 'language', 'engine', 'analysis', 'origin', 'inputMode', 'title']
    table(output/'catalogue.csv', keys+['turns'], [[c.get(k, '') for k in keys]+[len(c['turns'])] for c in cases])
    write(output/'catalogue.md', '# research300-v3-v5\n\n'+'\n'.join(
        f'- [{c["id"]}]({c["turns"][0]["public"]}/task.json) {c["family"]}/{c["level"]}/{c["language"]}: {c["title"]}' for c in cases)+'\n')
    shutil.copyfile(source/'authoring-selection.json', output/'authoring-selection.json')
    write(output/'manifest.json', {**{k: v for k, v in manifest.items() if k not in ('files', 'cases', 'summary')},
        'cases': cases, 'summary': summary, 'files': [
            {'path': p.relative_to(output).as_posix(), 'sha256': sha(p), 'bytes': p.stat().st_size}
            for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'cases': len(cases), 'turns': sum(len(c['turns']) for c in cases),
            'sourceManifestSha256': sha(source/'manifest.json'), 'manifestSha256': sha(output/'manifest.json'),
            'opposite': opposite, 'privateRecalculated': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--opposite', action='store_true')
    p.add_argument('--low-opposite', type=Path)
    args = p.parse_args()
    print(json.dumps(republish(args.source, args.output, args.opposite, args.low_opposite)))
