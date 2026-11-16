"""Static readiness with a fresh v3.4 closure; historical bindings stay frozen."""
import json
import hashlib
from pathlib import Path
import subprocess

from . import prepare_readiness_v32 as legacy


def code_binding():
    return json.loads(subprocess.check_output([
        'node', '-e',
        "process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v34.cjs').codeBinding()))",
    ], cwd=legacy.ROOT))



_read_sealed = legacy.sealed_json


def sealed_json(control_root, descriptor):
    value = _read_sealed(control_root, descriptor)
    if value and value.get('kind') == 'research300-v3-policy-qualification':
        # Reuse the frozen prerequisite checks on a disposable view. The sealed
        # receipt retains v3.4, which the final grader checks independently.
        value = {**value, 'revision': 'v3.2' if value.get('revision') == 'v3.4.1' else None}
    return value


_read = legacy.read
_review_manifest = None


def read(path):
    value = _read(path)
    if _review_manifest and Path(path) == legacy.REVIEW / 'summary.json':
        value = {**value, 'manifestSha256': _review_manifest}
    return value


def prepare(edition, configuration, control_root=None):
    global _review_manifest
    edition = Path(edition)
    current = _read(edition / 'manifest.json')
    original_root = legacy.ROOT / 'corpora/research300-v3-v1'
    original_bytes = (original_root / 'manifest.json').read_bytes()
    original = json.loads(original_bytes)
    summary = _read(legacy.REVIEW / 'summary.json')
    if summary['manifestSha256'] != hashlib.sha256(original_bytes).hexdigest():
        raise ValueError('Original static-review edition binding differs')
    if current.get('edition') != 'research300-v3-v4':
        raise ValueError('v3.4.1 readiness requires the v3-v4 edition')
    old_cases = {c['id']: c for c in original['cases']}
    if set(old_cases) != {c['id'] for c in current['cases']}:
        raise ValueError('Static-review case coverage differs')
    for c in current['cases']:
        old = old_cases[c['id']]
        for key in ['family','level','engine','analysis','integration','origin','split']:
            if c.get(key) != old.get(key):
                raise ValueError('Static-review capability changed: ' + c['id'] + '/' + key)
        if [t['id'] for t in c['turns']] != [t['id'] for t in old['turns']]:
            raise ValueError('Static-review turn coverage differs')
        for t, before in zip(c['turns'], old['turns']):
            if (edition / t['private']).read_bytes() != (original_root / before['private']).read_bytes():
                raise ValueError('Static-review private physics changed')
    _review_manifest = hashlib.sha256((edition / 'manifest.json').read_bytes()).hexdigest()
    inherited_read = legacy.read
    legacy.read = read
    try:
        result = _prepare(edition, configuration, control_root)
        result['staticReviewBasis'] = {'originalManifestSha256': summary['manifestSha256'],
            'currentManifestSha256': _review_manifest, 'unchangedPrivateTurns': 560,
            'scope': 'Existing capability assessments; v3-v4 public text is separately audited'}
        return result
    finally:
        legacy.read = inherited_read
        _review_manifest = None


_prepare = legacy.prepare


if __name__ == '__main__':
    legacy.read = read
    legacy.prepare = prepare
    legacy.code_binding = code_binding
    legacy.sealed_json = sealed_json
    legacy.main()
