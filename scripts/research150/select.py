"""Outcome-blind, globally deduplicated selection with minimal new authoring."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from .preflight import digest

SEED = 20261121
QUOTAS = dict(zip(('L1', 'L2', 'L3', 'L4'), (5, 6, 7, 7)))


def select(audit):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    rows = sorted(audit['rows'], key=lambda r: r['caseId'])
    n = len(rows)
    matrix, low, high = [], [], []

    def constraint(indices, lo, hi):
        matrix.append([int(i in indices) for i in range(n)])
        low.append(lo)
        high.append(hi)

    # The smaller numeric source number wins, with full ID as a tie-break.
    mandatory = {r['caseId'] for r in rows if r['mandatoryPilot']}
    removed = []
    for ids in audit['mandatoryPilotDuplicates']:
        keep = min(ids, key=lambda x: (int(x.rsplit('-', 1)[1]), x))
        for case_id in ids:
            if case_id != keep:
                mandatory.remove(case_id)
                removed.append(case_id)
    for geom in sorted({r['geometry'] for r in rows}):
        constraint({i for i, r in enumerate(rows) if r['geometry'] == geom}, 0, 1)
    for level, quota in QUOTAS.items():
        for family in ('STD', 'MM', 'INT'):
            for language in ('zh', 'en'):
                ix = {i for i, r in enumerate(rows) if
                      (r['level'], r['family'], r['language']) == (level, family, language)}
                constraint(ix, quota if level in ('L3', 'L4') else 0, quota)
    for analysis, count in [('static', 32), ('modal', 7), ('transient', 3)]:
        constraint({i for i, r in enumerate(rows) if
                    r['level'] == 'L3' and
                    ('static' if r['analysis'] == 'scenario' else r['analysis']) == analysis}, count, count)
    for i, row in enumerate(rows):
        if row['caseId'] in mandatory:
            constraint({i}, 1, 1)
        if row['caseId'] in removed:
            constraint({i}, 0, 0)

    def solve(objective):
        result = milp(np.array(objective, dtype=float), integrality=np.ones(n),
                      bounds=Bounds(np.zeros(n), np.ones(n)),
                      constraints=LinearConstraint(np.array(matrix), low, high),
                      options={'mip_rel_gap': 0})
        if not result.success:
            raise ValueError('Registered source selection is infeasible: ' + result.message)
        return [i for i, x in enumerate(result.x) if x > .5]

    lower = {i for i, r in enumerate(rows) if r['level'] in ('L1', 'L2')}
    first = solve([-int(i in lower) for i in range(n)])
    maximum = len(set(first) & lower)
    constraint(lower, maximum, maximum)
    # Seeded priorities break ties only after proving maximal source reuse.
    rng = random.Random(SEED)
    priorities = [rng.random() for _ in rows]
    chosen = solve(priorities)
    selected = [rows[i] for i in chosen]
    assert len({r['geometry'] for r in selected}) == len(selected)
    counts = Counter((r['level'], r['family'], r['language']) for r in selected)
    supplements = []
    for level in ('L1', 'L2'):
        for family in ('STD', 'MM', 'INT'):
            for language in ('zh', 'en'):
                for ordinal in range(QUOTAS[level] - counts[level, family, language]):
                    supplements.append(dict(caseId=f'R150-{family}-{level}-{language}-{ordinal+1:02}',
                                            level=level, family=family, language=language))
    return dict(seed=SEED, sourceCaseIds=sorted(r['caseId'] for r in selected),
                selectedRows=selected, newCases=supplements,
                retainedPilotIds=sorted(mandatory), removedPilotIds=sorted(removed),
                maximumLowerLevelSourceCases=maximum,
                sourceCounts=dict(Counter(r['level'] for r in selected)),
                newCounts=dict(Counter(r['level'] for r in supplements)),
                scipyVersion=__import__('scipy').__version__)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audit', required=True)
    p.add_argument('--registration', required=True)
    p.add_argument('--output', required=True)
    a = p.parse_args()
    reg = json.loads(Path(a.registration).read_bytes())
    assert reg['seed'] == SEED and reg['candidateCalls'] == reg['readerCalls'] == 0
    assert digest(Path(a.audit)) == reg['sourceAuditSha256']
    result = select(json.loads(Path(a.audit).read_bytes()))
    result.update(registrationSha256=digest(Path(a.registration)),
                  selectorSha256=digest(Path(__file__)), candidateCalls=0, readerCalls=0)
    with Path(a.output).open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({k: result[k] for k in ('sourceCounts', 'newCounts', 'removedPilotIds')}))
