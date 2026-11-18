"""Deterministic v3.5 increment on the exact per-turn v3-v4 structures."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter
from copy import deepcopy
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from .documents import write
from .structures_v5 import analysis_reference, prepare, project_reference, source_for, SECTION_POLICY
from .packets_v5 import render, table


def read(path): return json.loads(path.read_bytes())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def compatible_checkpoint(case, source, checkpoint):
    for turn in case['turns']:
        path = Path(checkpoint)/turn['private']
        if not path.is_file(): return False
        ref, old = read(path), read(source/turn['private'])
        if ref['kind'] == 'project':
            if ref.get('difficultyEvidence', {}).get('sectionSizingPolicy') != SECTION_POLICY: return False
            expected = source_for(old['upperTemplate'], case, old['loadRules'], 'upper')
            if ref.get('loadSource') != expected: return False
        elif ref['kind'] == 'analysis':
            for current, before in zip(ref['scenarios'], old['scenarios']):
                if current.get('loadSource') != source_for(before['model'], case, before['loadRules'], 'primary'): return False
        elif ref.get('loadSource') != source_for(old['model'], case, old['loadRules'], 'primary'):
            return False
    return True


def author(payload):
    case, source, output = payload
    source, output = Path(source), Path(output); case = deepcopy(case); nominal = None
    for ordinal, turn in enumerate(case['turns'], 1):
        old = read(source/turn['private'])
        if case['level'] == 'L4':
            base = prepare(old, case, nominal)
            if nominal is None:
                nominal = (deepcopy(base['primaryTemplate']['sections']), deepcopy(base['upperTemplate']['sections']))
            ref = project_reference(base)
            if ordinal == 1:
                assert bool(ref['optimalDesigns']) != old['difficultyEvidence']['noFeasibleDesign'], case['id']+': inherited feasibility changed'
        else:
            ref = analysis_reference(old, case)
        write(output/turn['private'], json.dumps(ref, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n')
        render(output/turn['public'], case, ref, ordinal, baseline=source)
        if ordinal == 1:
            case['difficultyEvidence'] = ref.get('difficultyEvidence', {'constructionReconstruction': True,
                'gravityDerivedMass': ref['kind'] in ('modal', 'transient')})
        print(json.dumps({'caseId': case['id'], 'turn': turn['id']}), flush=True)
    return case


def build(source, output, workers=4, selected=None, reuse_private=None):
    source, output = Path(source), Path(output); manifest = read(source/'manifest.json')
    for row in manifest['files']:
        if sha(source/row['path']) != row['sha256']: raise ValueError('Source binding differs: '+row['path'])
    output.mkdir(parents=True, exist_ok=False)
    wanted = set(selected) if selected else {c['id'] for c in manifest['cases']}
    if wanted-{c['id'] for c in manifest['cases']}: raise ValueError('Unknown case selection')
    cases = [deepcopy(c) for c in manifest['cases'] if c['id'] in wanted]; authored = {}; payloads = []; checkpoint = {}
    for case in cases:
        if case['level'] in ('L1', 'L2'):
            shutil.copytree(source/'cases'/case['id'], output/'cases'/case['id']); authored[case['id']] = case
        elif reuse_private and compatible_checkpoint(case, source, reuse_private):
            from .audit_structure_v5 import models, geometry
            for ordinal, turn in enumerate(case['turns'], 1):
                cached = Path(reuse_private)/turn['private']; ref = read(cached); before = models(read(source/turn['private']))
                assert all(geometry(m) == geometry(before[role]) for role, m in models(ref).items()), case['id']
                checkpoint[turn['private']] = sha(cached)
                target = output/turn['private']; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(cached, target)
                render(output/turn['public'], case, ref, ordinal, baseline=source)
                if ordinal == 1: case['difficultyEvidence'] = ref.get('difficultyEvidence', {'constructionReconstruction': True, 'gravityDerivedMass': ref['kind'] in ('modal', 'transient')})
            authored[case['id']] = case
        else:
            payloads.append((case, str(source), str(output)))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for future in as_completed([pool.submit(author, p) for p in payloads]):
            case = future.result(); authored[case['id']] = case
    cases = [authored[c['id']] for c in cases]
    for name in ('legacy-source',):
        if (source/name).exists(): shutil.copytree(source/name, output/name)
    for name in ('source_registry.json',):
        if (source/name).exists(): shutil.copyfile(source/name, output/name)
    summary = {'cases': len(cases), 'turns': sum(len(c['turns']) for c in cases),
        **{k: dict(Counter(c.get(k) for c in cases)) for k in ('level', 'family', 'analysis', 'engine', 'language', 'origin')},
        'uniqueTopologyFingerprints': len({c['topologyFingerprint'] for c in cases}),
        'highTopologyFingerprints': len({c['topologyFingerprint'] for c in cases if c['level'] in ('L3', 'L4')}),
        'candidateOutcomesUsedForAuthoring': False}
    if not selected:
        assert (summary['cases'], summary['turns'], summary['uniqueTopologyFingerprints'], summary['highTopologyFingerprints']) == (300, 560, 229, 174)
    write(output/'catalogue.json', {'schemaVersion': 3, 'summary': summary, 'cases': cases})
    keys = ['id', 'family', 'level', 'language', 'engine', 'analysis', 'origin', 'legacyId', 'baseModelGroup', 'modelFamily', 'topologyFingerprint', 'title']
    table(output/'catalogue.csv', keys+['turns'], [[c.get(k, '') for k in keys]+[len(c['turns'])] for c in cases])
    write(output/'catalogue.md', '# research300-v3-v5\n\n'+'\n'.join(f'- [{c["id"]}]({c["turns"][0]["public"]}/task.json) {c["title"]}' for c in cases)+'\n')
    write(output/'authoring-selection.json', {'sourceManifestSha256': sha(source/'manifest.json'),
        'selectionPolicy': 'Every v3-v4 case and corresponding turn retained. Only loads, sections, design grouping, limits and analysis wording change. Original geometry, supports, segmentation, dimension and catalogue provenance are immutable.',
        'candidateOutcomesUsedForAuthoring': False,
        'maintainerCheckpointPrivateTurns': len(checkpoint),
        'maintainerCheckpointSha256': hashlib.sha256(json.dumps(checkpoint, sort_keys=True, separators=(',', ':')).encode()).hexdigest() if checkpoint else None})
    write(output/'manifest.json', {**{k: v for k, v in manifest.items() if k not in ('files', 'cases', 'summary', 'edition', 'status')},
        'edition': 'research300-v3-v5', 'status': 'pending-validation-and-pilot', 'summary': summary, 'cases': cases,
        'files': [{'path': p.relative_to(output).as_posix(), 'sha256': sha(p), 'bytes': p.stat().st_size} for p in sorted(output.rglob('*')) if p.is_file()]})
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'output'): p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--workers', type=int, default=4, choices=range(1, 5)); p.add_argument('--cases')
    p.add_argument('--reuse-private', type=Path, help='Verified maintainer authoring checkpoint only; regenerate public files and missing cases')
    a = p.parse_args(); print(json.dumps(build(a.source.resolve(), a.output.resolve(), a.workers, a.cases.split(',') if a.cases else None, a.reuse_private)))
