"""Author registered supplements and stage immutable reference inputs on NAS."""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
import json
import math
from pathlib import Path
import random

from .preflight import digest, signature
from .select import SEED


def read(p):
    return json.loads(Path(p).read_bytes())


def write(p, value):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        f.write('\n')


def coordinate_map(refs, rng):
    result = {}
    for axis in 'xy':
        grid = sorted({Decimal(str(n[axis])) for r in refs for n in r['model']['nodes']})
        result[axis] = {grid[0]: grid[0]}
        for a, b in zip(grid, grid[1:]):
            factor = rng.choice(['0.90', '0.95', '1.05', '1.10', '1.15'])
            interval = max(Decimal('.05'),
                           ((b-a)*Decimal(factor)/Decimal('.05')).quantize(
                               Decimal('1'), rounding=ROUND_HALF_UP)*Decimal('.05'))
            result[axis][b] = result[axis][a] + interval
    return result


def transform(old, mapping, recompute=True):
    ref = deepcopy(old)
    model = ref['model']
    before = {n['id']: n for n in old['model']['nodes']}
    for node in model['nodes']:
        for axis in 'xy':
            node[axis] = float(mapping[axis][Decimal(str(node[axis]))])
    after = {n['id']: n for n in model['nodes']}
    ratios = {}
    for e in model['elements']:
        positions = lambda ns: [[ns[i][k] for k in 'xyz'] for i in e['nodes']]
        ratios[e['id']] = math.dist(*positions(after))/math.dist(*positions(before))
    for case in model['load_cases']:
        for load in case['loads']:
            if load.get('element') in ratios:
                for key in ('start', 'end', 'position'):
                    if key in load:
                        load[key] *= ratios[load['element']]
    for q in ref['requests']:
        loc = q['location']
        if loc['kind'] == 'member' and 'positionM' in loc:
            loc['positionM'] *= ratios[loc['id']]
        q.pop('value', None)
    for key in ('nativeReferenceBinding', 'referenceChecks'):
        ref.pop(key, None)
    # The independent authoring solver, never a model answer, supplies truth.
    if recompute:
        from scripts.research300_v3.support import legacy_refs
        return legacy_refs.reference(ref)
    return ref


def stage(source, selection, output, registration):
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    sel, reg = read(selection), read(registration)
    assert sel['registrationSha256'] == digest(Path(registration))
    assert sel['seed'] == reg['seed'] == SEED
    manifest = read(source/'manifest.json')
    bound = {f['path']: f for f in manifest['files']}
    originals = read(source/'catalogue.json')['cases']
    lookup = {c['id']: c for c in originals}

    def private(case):
        refs = []
        for turn in case['turns']:
            p = source/turn['private']
            assert digest(p) == bound[turn['private']]['sha256']
            refs.append(read(p))
        return refs

    reserved = {signature(private(c)[0]) for c in originals}
    cases = []
    inputs = {}
    for case_id in sel['sourceCaseIds']:
        c = deepcopy(lookup[case_id])
        for turn, ref in zip(c['turns'], private(c)):
            write(output/turn['private'], ref)
            inputs[turn['private']] = digest(source/turn['private'])
        c.update(humanReading=True, inputMode='engineering-commission-and-drawings',
                 sourceCaseId=case_id)
        cases.append(c)
    rng = random.Random(SEED)
    new_records = []
    for row in sel['newCases']:
        pool = sorted([c for c in originals if c['engine'] == 'OpenSees' and
                       all(c[k] == row[k] for k in ('level', 'family', 'language'))],
                      key=lambda c: c['id'])
        assert pool, 'No corresponding-level OpenSees template'
        template = rng.choice(pool)
        refs = private(template)
        while all(len({n[a] for r in refs for n in r['model']['nodes']}) == 1 for a in 'xy'):
            template = rng.choice(pool)
            refs = private(template)
        for attempt in range(10000):
            mapping = coordinate_map(refs, rng)
            changed = [transform(r, mapping, recompute=False) for r in refs]
            sig = signature(changed[0])
            if sig not in reserved:
                from scripts.research300_v3.support import legacy_refs
                changed = [legacy_refs.reference(r) for r in changed]
                break
        else:
            raise ValueError('Registered geometry proposals exhausted')
        reserved.add(sig)
        c = deepcopy(template)
        c.update(id=row['caseId'], origin='新编', legacyId=None,
                 baseModelGroup='authored:'+row['caseId'],
                 title=('新编静力结构' if row['language'] == 'zh' else 'New static structure'),
                 templateProvenance=template['id'], templateSeed=template.get('seed'), seed=SEED,
                 topologyFingerprint=sig,
                 humanReading=True, inputMode='engineering-commission-and-drawings')
        for turn, ref in zip(c['turns'], changed):
            turn['public'] = f'cases/{c["id"]}/public/{turn["id"]}'
            turn['private'] = f'cases/{c["id"]}/private/{turn["id"]}.json'
            write(output/turn['private'], ref)
        cases.append(c)
        print(json.dumps(dict(authored=c['id'], template=template['id'], turns=len(changed))), flush=True)
        new_records.append(dict(caseId=c['id'], templateId=template['id'], geometry=sig,
                                proposal=attempt+1,
                                coordinateMap={k:{str(a):str(b) for a,b in v.items()}
                                               for k,v in mapping.items()}))
    cases.sort(key=lambda c: (c['level'], c['family'], c['language'], c['id']))
    assert len(cases) == 150
    assert len({signature(read(output/c['turns'][0]['private'])) for c in cases}) == 150
    write(output/'catalogue.json', dict(schemaVersion=3, cases=cases))
    write(output/'AUTHORING.json', dict(seed=SEED, selectionSha256=digest(Path(selection)),
          registrationSha256=digest(Path(registration)), sourceInputs=inputs,
          newStructures=new_records, counts=dict(Counter(c['level'] for c in cases)),
          turns=sum(len(c['turns']) for c in cases), candidateCalls=0, readerCalls=0,
          acceptanceComplete=False))
    return cases


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'selection', 'output', 'registration'):
        p.add_argument('--'+name, required=True)
    a = p.parse_args()
    cases = stage(a.source, a.selection, a.output, a.registration)
    print(json.dumps(dict(cases=len(cases), turns=sum(len(c['turns']) for c in cases))))
