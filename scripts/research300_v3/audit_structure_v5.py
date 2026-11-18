"""Compare every corresponding private geometry state and catalogue source."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from .model_states_v5 import materialize

SOURCE_FIELDS = ('origin', 'legacyId', 'baseModelGroup', 'modelFamily', 'title',
                 'topologyFingerprint', 'sourceId', 'sourceProjectGroup', 'sourceIndex', 'subproblemIndex', 'authoringBasis')
ALLOWED = ['load_cases', 'loadRules/loadSource (including nonstructural panel boundaries)',
           'node.mass and explicit mass-source parameters', 'section shape/properties and design-specific section assignment',
           'catalog/designGroups', 'constraints/metricSpecifications', 'analysis requirements and public wording',
           'reference responses/enumeration/model-state codec/difficultyEvidence']


def geometry(model):
    """Include full node/member partition and every effective boundary field."""
    result = {k: deepcopy(model[k]) for k in ('coordinate_system', 'stories') if k in model}
    result['nodes'] = sorted([{k: deepcopy(v) for k, v in n.items() if k != 'mass'} for n in model['nodes']], key=lambda n: n['id'])
    result['elements'] = sorted([{k: deepcopy(v) for k, v in e.items() if k != 'section'} for e in model['elements']], key=lambda e: e['id'])
    result['materials'] = model['materials']
    result['referenceVectors'] = model.get('metadata', {}).get('elementReferenceVectors', {})
    return result


def models(ref):
    if ref['kind'] == 'project':
        return {role: ref[role+'Template'] for role in ('primary', 'upper')} | (
            {'combined': ref['combinedTemplate']} if ref['integration'] == 'rigid' else {})
    if ref['kind'] == 'analysis': return {r['id']: r['model'] for r in ref['scenarios']}
    return {'dynamic': ref['model']} if 'model' in ref else {}


def audit(source, edition):
    read = lambda p: json.loads(p.read_bytes())
    old, new = [read(p/'manifest.json') for p in (source, edition)]
    original = {c['id']: c for c in old['cases']}; hits = []; rows = []; truth_states = 0
    for case in new['cases']:
        baseline = original[case['id']]
        for key in SOURCE_FIELDS:
            if (key in case, case.get(key)) != (key in baseline, baseline.get(key)):
                hits.append({'caseId': case['id'], 'field': key})
        for turn in case['turns']:
            before, after = read(source/turn['private']), read(edition/turn['private'])
            if case['level'] in ('L1', 'L2') and (source/turn['private']).read_bytes() != (edition/turn['private']).read_bytes():
                hits.append({'caseId': case['id'], 'turnId': turn['id'], 'field': 'low-private-bytes'})
            previous = models(before); current = models(after)
            for role, model in current.items():
                if role not in previous or geometry(model) != geometry(previous[role]):
                    hits.append({'caseId': case['id'], 'turnId': turn['id'], 'role': role, 'field': 'geometry/support/material/axes'})
                # The nominal section-family partition itself stays original.
                if {e['id']: e['section'] for e in model['elements']} != {e['id']: e['section'] for e in previous[role]['elements']}:
                    hits.append({'caseId': case['id'], 'turnId': turn['id'], 'role': role, 'field': 'nominal-section-partition'})
            if after['kind'] == 'project' and 'modelBases' in after:
                for truth in after['truths']:
                    for role, model in materialize(after, truth).items():
                        truth_states += 1
                        if geometry(model) != geometry(previous[role]):
                            hits.append({'caseId': case['id'], 'turnId': turn['id'], 'role': role, 'design': truth['id'], 'field': 'executed-geometry'})
            rows.append({'caseId': case['id'], 'turnId': turn['id'], 'roles': list(current),
                'originalPrivateSha256': hashlib.sha256((source/turn['private']).read_bytes()).hexdigest(),
                'newPrivateSha256': hashlib.sha256((edition/turn['private']).read_bytes()).hexdigest()})
    topology = len({c['topologyFingerprint'] for c in new['cases']})
    high = len({c['topologyFingerprint'] for c in new['cases'] if c['level'] in ('L3', 'L4')})
    if len(new['cases']) == 300 and (topology, high) != (229, 174): hits.append({'field': 'topology-count', 'actual': [topology, high]})
    return {'passed': not hits, 'cases': len(new['cases']), 'turns': len(rows), 'detailedDesignModels': truth_states,
            'topologies': topology, 'highTopologies': high, 'sourceFields': SOURCE_FIELDS, 'allowedChanges': ALLOWED,
            'hitCount': len(hits), 'hits': hits, 'rows': rows}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'edition', 'output'): p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); r = audit(a.source, a.edition)
    with a.output.open('x') as f: json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in r.items() if k not in ('rows', 'hits')})); raise SystemExit(not r['passed'])
