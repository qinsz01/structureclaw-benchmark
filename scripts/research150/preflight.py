"""Audit source geometry and quota feasibility without reading candidate results.

This preflight deliberately does not select cases or invoke any model. Its only
inputs are the source catalogue/manifest, private structural definitions, and
the previously registered human-pilot case IDs.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    # Exact numeric equality, independent of JSON integer/float spelling.
    value = Decimal(str(value))
    return '0' if value == 0 else format(value.normalize(), 'f')


def geometry(model, include_supports=False):
    nodes = {n['id']: tuple(number(n.get(axis, 0)) for axis in 'xyz')
             for n in model['nodes']}
    result = {
        'points': sorted(nodes.values()),
        'edges': sorted(sorted(nodes[node] for node in e['nodes'])
                        for e in model['elements']),
    }
    if include_supports:
        result['supports'] = sorted(
            (nodes[n['id']], n.get('restraints', [])) for n in model['nodes'])
    return result


def models(reference):
    if 'model' in reference:
        return {'structure': reference['model']}
    if 'primaryTemplate' in reference:
        return {role: reference[role + 'Template'] for role in ('primary', 'upper')}
    scenarios = reference.get('scenarios', [])
    if scenarios:
        first = scenarios[0]['model']
        for scenario in scenarios[1:]:
            if geometry(scenario['model'], True) != geometry(first, True):
                raise ValueError('Scenario geometry differs; define a policy explicitly')
        return {'structure': first}
    raise ValueError('Unrecognized structural reference; do not silently skip')


def signature(reference, include_supports=False):
    value = {role: geometry(model, include_supports)
             for role, model in models(reference).items()}
    serialized = json.dumps(value, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(serialized.encode()).hexdigest()


def quota_matching(rows, quota, reserved=()):
    """Maximum bipartite matching: cell slots -> unused geometry signatures."""
    cells = [(f, l) for f in ('STD', 'MM', 'INT') for l in ('zh', 'en')]
    pools = {cell: sorted({r['geometry'] for r in rows
                          if (r['family'], r['language']) == cell}
                         - set(reserved)) for cell in cells}
    slots = [cell for cell in cells for _ in range(quota)]
    matched = {}

    def assign(slot, seen):
        for geom in pools[slots[slot]]:
            if geom in seen:
                continue
            seen.add(geom)
            if geom not in matched or assign(matched[geom], seen):
                matched[geom] = slot
                return True
        return False

    size = sum(assign(slot, set()) for slot in range(len(slots)))
    return {'required': len(slots), 'maximumFilledSlots': size,
            'feasible': size == len(slots)}


def audit(source, pilot, output):
    source, pilot, output = map(Path, (source, pilot, output))
    catalogue = json.loads((source / 'catalogue.json').read_bytes())
    manifest = json.loads((source / 'manifest.json').read_bytes())
    bound = {entry['path']: entry for entry in manifest['files']}
    pilot_ids = set(json.loads(pilot.read_bytes())['caseIds'])
    inputs = {str(pilot): digest(pilot)}
    for filename in ('catalogue.json', 'manifest.json'):
        inputs[str(source / filename)] = digest(source / filename)
    rows = []
    for case in catalogue['cases']:
        turns = []
        for turn in case['turns']:
            path = source / turn['private']
            reference = json.loads(path.read_bytes())
            inputs[str(path)] = digest(path)
            expected = bound[turn['private']]
            if (inputs[str(path)] != expected['sha256']
                    or path.stat().st_size != expected['bytes']):
                raise ValueError('Source private input does not match its manifest')
            turns.append({'turnId': turn['id'], 'geometry': signature(reference),
                          'geometryWithSupports': signature(reference, True)})
        rows.append({'caseId': case['id'], 'level': case['level'],
                     'family': case['family'], 'language': case['language'],
                     'analysis': case['analysis'], 'geometry': turns[0]['geometry'],
                     'turns': turns, 'mandatoryPilot': case['id'] in pilot_ids})
    levels = {}
    for level, quota in zip(('L1', 'L2', 'L3', 'L4'), (5, 6, 7, 7)):
        selected = [r for r in rows if r['level'] == level]
        groups = defaultdict(list)
        for row in selected:
            groups[row['geometry']].append(row['caseId'])
        sequences = {tuple(t['geometry'] for t in r['turns']) for r in selected}
        levels[level] = {
            'sourceCases': len(selected), 'requiredCases': quota * 6,
            'uniqueFirstTurnGeometry': len(groups),
            'uniqueFirstTurnGeometryWithSupports': len({
                r['turns'][0]['geometryWithSupports'] for r in selected}),
            'uniqueWholeTurnSequences': len(sequences),
            'uniqueWholeTurnSequencesWithSupports': len({
                tuple(t['geometryWithSupports'] for t in r['turns']) for r in selected}),
            'duplicates': [ids for ids in groups.values() if len(ids) > 1],
            'quotaMatching': quota_matching(selected, quota),
            'sourceCells': dict(Counter(r['family'] + '/' + r['language']
                                        for r in selected)),
        }
        levels[level]['maximumBalancedCases'] = max(
            q * 6 for q in range(quota + 1)
            if quota_matching(selected, q)['feasible'])
    mandatory = defaultdict(list)
    for row in rows:
        if row['mandatoryPilot']:
            mandatory[row['geometry']].append(row['caseId'])
    result = {
        'createdAt': datetime.now(timezone.utc).isoformat(),
        'allPrivateInputsMatchSourceManifest': True,
        'source': str(source.resolve()), 'inputSha256': inputs,
        'definition': ('First-turn exact coordinate multiset and undirected member '
                       'endpoint multiset, separately for primary/upper where present; '
                       'numeric spelling and internal IDs ignored. No coordinate rounding, '
                       'translations, rotations, section/material/load distinctions, '
                       'or support distinctions. Support-aware and whole-turn counts '
                       'are separately reported. No graph-isomorphism claim.'),
        'levels': levels,
        'mandatoryPilotDuplicates': [v for v in mandatory.values() if len(v) > 1],
        'rows': rows, 'candidateInvocations': 0, 'readerInvocations': 0,
        'selectedCases': None, 'selectionFrozen': False,
        'status': 'awaiting user resolution of incompatible source/quota/dedup requirements',
    }
    with output.open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'pilot', 'output'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    result = audit(args.source, args.pilot, args.output)
    print(json.dumps({k: result[k] for k in
                      ('levels', 'mandatoryPilotDuplicates', 'candidateInvocations')},
                     ensure_ascii=False, indent=2))
