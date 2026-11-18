"""Compare actual old delivered bytes with new L1/L2 delivery, including messages."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from .prepare_readiness_v32 import public_delivery, packet


def verify(edition, retained, output, temporary, selected=None, sources=None):
    edition, retained, output = Path(edition), Path(retained), Path(output)
    manifest = json.loads((edition/'manifest.json').read_bytes())
    delivery = public_delivery(edition, manifest)
    cases = [c for c in manifest['cases'] if c['id'] in selected] if selected is not None else [c for c in manifest['cases'] if c['level'] in ('L1', 'L2')]
    if selected is not None and {c['id'] for c in cases} != set(selected): raise ValueError('Unknown retained case')
    rows = []
    with tempfile.TemporaryDirectory(dir=temporary) as temp:
        for case in cases:
            folder = Path(temp)/case['id']
            packet(edition, delivery, case['id'], case['turns'][-1]['id'], folder)
            for turn in case['turns']:
                source = Path(sources[case['id']]) if sources is not None else retained
                old = source/'runs'/case['id']/turn['id']/'issued-packet'/turn['id']
                new = folder/turn['id']
                before = {p.relative_to(old).as_posix(): p for p in old.rglob('*') if p.is_file()}
                after = {p.relative_to(new).as_posix(): p for p in new.rglob('*') if p.is_file()}
                if before.keys() != after.keys():
                    raise ValueError('Delivered file set changed: '+case['id']+'/'+turn['id'])
                files = []
                for name in sorted(before):
                    a, b = before[name].read_bytes(), after[name].read_bytes()
                    if a != b:
                        raise ValueError('Delivered bytes changed: '+case['id']+'/'+turn['id']+'/'+name)
                    files.append({'path': name, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)})
                rows.append({'caseId': case['id'], 'turnId': turn['id'], 'level': case['level'],
                             'allIssuedBytesEqual': True, 'files': files})
    expected = sum(len(c['turns']) for c in cases)
    if len(rows) != expected or selected is None and (len(rows), len(cases)) != (140, 90):
        raise ValueError('Retained turn coverage differs')
    result = {'passed': True, 'cases': len(cases), 'turns': len(rows), 'candidateInvocations': 0, 'nativeSolverInvocations': 0,
              'newManifestSha256': hashlib.sha256((edition/'manifest.json').read_bytes()).hexdigest(),
              'includes': 'Every public file, original PNG and actual user-message.txt; no regenerated answers', 'rows': rows}
    if selected is not None:
        result['selectedCaseIds'] = sorted(selected)
        result['sources'] = {k: str(v) for k, v in sources.items()} if sources else {}
        result['proofCodeSha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with output.open('x') as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('edition', 'retained', 'output', 'temporary'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.edition.resolve(), args.retained.resolve(), args.output.resolve(), args.temporary.resolve())
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}))
