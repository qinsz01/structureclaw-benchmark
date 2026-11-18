"""Edition invariants and public/private byte bindings; no candidate execution."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def validate(source, edition):
    before, after = [json.loads((p/'manifest.json').read_bytes()) for p in (source, edition)]
    assert len(after['cases']) == 300
    assert sum(len(c['turns']) for c in after['cases']) == 560
    source_cases = {c['id']: c for c in before['cases']}
    old_files = {f['path']: f for f in before['files']}
    low_files = low_turns = high_turns = infeasible = spatial = 0
    language_hits, large = [], []
    for f in after['files']:
        p = edition/f['path']
        assert p.is_relative_to(edition) and p.is_file() and not p.is_symlink()
        assert sha(p) == f['sha256'] and p.stat().st_size == f['bytes'], f['path']
        if f['bytes'] > 1024*1024:
            large.append(f['path'])
    declared = {f['path'] for f in after['files']} | {'manifest.json'}
    actual = {p.relative_to(edition).as_posix() for p in edition.rglob('*') if p.is_file()}
    assert declared == actual
    l3 = Counter()
    for case in after['cases']:
        old = source_cases[case['id']]
        assert all(case.get(k) == old.get(k) for k in ('id', 'family', 'level', 'language', 'analysis', 'origin', 'legacyId', 'baseModelGroup', 'modelFamily', 'title', 'topologyFingerprint'))
        assert [t['id'] for t in case['turns']] == [t['id'] for t in old['turns']]
        if case['level'] in ('L1', 'L2'):
            low_turns += len(case['turns'])
            prefix = 'cases/'+case['id']+'/'
            current = {f['path']: f['sha256'] for f in after['files'] if f['path'].startswith(prefix)}
            original = {n: f['sha256'] for n, f in old_files.items() if n.startswith(prefix)}
            assert current == original, case['id']
            low_files += len(current)
            continue
        high_turns += len(case['turns'])
        assert case['engine'] == 'OpenSees'
        for ordinal, turn in enumerate(case['turns'], 1):
            public = edition/turn['public']; ref = json.loads((edition/turn['private']).read_bytes())
            task = json.loads((public/'task.json').read_bytes())
            assert task['caseId'] == case['id'] and task['turnId'] == turn['id']
            assert set(task['attachments']) == {p.relative_to(public).as_posix() for p in public.rglob('*') if p.is_file() and p.name != 'task.json'}
            if case['language'] == 'en':
                for p in public.rglob('*'):
                    if p.suffix in ('.md', '.csv', '.json') and re.search(r'[\u3400-\u9fff]', p.read_text()):
                        language_hits.append(str(p))
            if ref['kind'] == 'project':
                model = ref['primaryTemplate']; sections = {s['id']: s for s in model['sections']}; materials = {m['id']: m for m in model['materials']}
                for element in model['elements']:
                    concrete = materials[element['material']]['type'] == 'concrete'
                    lo = ((400, 400) if concrete else (160, 240)) if element['type'] == 'column' else ((250, 350) if concrete else (120, 200)) if element['type'] == 'beam' else (40, 60)
                    assert all(sections[element['section']]['shape'][k]+.001 >= v for k, v in zip(('B', 'H'), lo)), (case['id'], element['id'], 'section magnitude')
                if ordinal == 1 and not ref['optimalDesigns']: assert 1 < ref['minimumWorstUtilization'] <= 1.5, (case['id'], 'infeasibility magnitude')
                assert len(ref['designGroups']) == 4 and len(ref['catalog']) == 5
                assert len(ref['enumeration']) == 625 and len({r[0] for r in ref['enumeration']}) == 625
                assert [g['id'] for g in ref['designGroups']] == ['G0', 'G1', 'G2', 'G3']
                if ordinal == 1:
                    infeasible += not bool(ref['optimalDesigns'])
                    spatial += ref['primaryTemplate']['coordinate_system']['dimension'] == '3d'
            elif ordinal == 1:
                l3['static' if ref['kind'] == 'analysis' else ref['kind']] += 1
    old_spatial = sum(json.loads((source/c['turns'][0]['private']).read_bytes())['primaryTemplate']['coordinate_system']['dimension'] == '3d' for c in before['cases'] if c['level'] == 'L4')
    assert (low_turns, high_turns, infeasible, spatial) == (140, 420, 9, old_spatial)
    assert len({c['topologyFingerprint'] for c in after['cases']}) == 229
    assert len({c['topologyFingerprint'] for c in after['cases'] if c['level'] in ('L3', 'L4')}) == 174
    assert l3 == {'static': 90, 'modal': 20, 'transient': 10}
    assert not language_hits, language_hits
    assert not large, large
    return {'passed': True, 'cases': 300, 'turns': 560, 'manifestFiles': len(after['files']),
        'manifestSha256': sha(edition/'manifest.json'), 'lowTurnsByteIdentical': low_turns,
        'lowFilesByteIdentical': low_files, 'highTurns': high_turns, 'l3Analysis': dict(l3),
        'l4SpatialCases': spatial, 'initialInfeasibleCases': infeasible, 'languageHits': language_hits,
        'filesOverOneMiB': large, 'familyLevelLanguage': [
            {'family': f, 'level': l, 'language': lang, 'cases': len(rows), 'turns': sum(len(c['turns']) for c in rows)}
            for f in ('STD', 'MM', 'INT') for l in ('L1', 'L2', 'L3', 'L4') for lang in ('zh', 'en')
            for rows in [[c for c in after['cases'] if (c['family'], c['level'], c['language']) == (f, l, lang)]]]}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'edition', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args(); result = validate(a.source.resolve(), a.edition.resolve())
    with a.output.open('x') as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result))
