"""Preserve PWL transport, isolate NAS temp locks, and recover unissued cases only."""
import argparse
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types

from . import run_pwl_weak_v35 as base
from .continue_codex_unissued_v35 import digest, read, sealed, never_dispatched


def authorize(root, pin_path, pin_sha):
    root, pin_path = Path(root).resolve(), Path(pin_path).resolve()
    assert not pin_path.is_relative_to(root) and digest(pin_path) == pin_sha
    pin = read(pin_path)
    spec, index, inventory = [sealed(root, pin[k]) for k in ('specification', 'index', 'inventory')]
    binding = sealed(root, pin['sourceBinding'])
    assert spec['sourceBinding'] == pin['sourceBinding'] and binding['sutCommit'] == spec['sutCommit']
    auth = sealed(root, spec['pilotAuthority'])
    assert spec['modelConcurrency'] == 4 and spec['workers'] == 4 and spec['reasoningEffort'] == 'high'
    assert tuple(spec['budget'][k] for k in ('wallTimeSecondsPerTurn','nativeAttemptsPerTurn','toolCallsPerTurn')) == (1800,128,200)
    assert sorted(spec['cases']) == sorted(auth['caseIds'])
    assert spec['scope'] == 'v5-pwl-weak' and spec['model'] == auth['model']
    reg = read(root/'preregistration.json')
    assert digest(root/'preregistration.json') == auth['registrationSha256']
    manifest = read(Path(reg['edition'])/'manifest.json')
    assert digest(Path(reg['edition'])/'manifest.json') == reg['manifestSha256']
    cases = [c for c in manifest['cases'] if c['id'] in spec['cases']]
    rows = {(t['caseId'], t['turnId']): t for t in index['turns']}
    paths = {x['path'] for x in inventory['files']}
    selected = [c for c in cases if never_dispatched(c, rows, paths, root)]
    summary = sealed(root, next(d for d in inventory['files'] if d['path'] == 'execution-summary.json'))
    assert summary['sourceUnchangedAfterRun'] and selected
    assert {c['id'] for c in selected} == {e['caseId'] for e in summary['harnessErrors']}
    errors = []
    for c in selected:
        d = next(d for d in inventory['files'] if d['path'] == 'case-errors/'+c['id']+'.json')
        error = sealed(root, d)
        expression = ast.parse(error['error'], mode='eval').body
        assert isinstance(expression, ast.Call) and expression.func.id == 'TimeoutExpired'
        command = ast.literal_eval(expression.args[0])
        assert command[:2] == ['codex', 'sandbox'] and '--model' not in command
        assert ast.literal_eval(expression.args[1]) == 30
        assert not any(e['caseId'] == c['id'] for e in index['entries'])
        assert not list((root/'solver-jobs'/c['id']).glob('*/broker-receipt.json'))
        errors.append({'caseId': c['id'], 'error': d, 'previousModelCalls': 0})
    return {'originalRoot': str(root), 'originalPin': str(pin_path), 'originalPinSha256': pin_sha,
            'caseIds': [c['id'] for c in selected], 'turns': sum(len(c['turns']) for c in selected),
            'registrationSha256': auth['registrationSha256'], 'model': spec['model'], 'errors': errors}


def isolated(function, method):
    """Use a unique NAS TMPDIR for each invocation; leave sandbox policy intact."""
    def call(*args, **kwargs):
        directory = tempfile.mkdtemp(prefix='isolated-cli-', dir=os.environ['TMPDIR'])
        original = getattr(subprocess, method)
        def invoke(*a, **kw):
            kw['env'] = {**os.environ, **kw.get('env', {}), 'TMPDIR': directory}
            return original(*a, **kw)
        class Proxy:
            def __getattr__(self, name):
                return invoke if name == method else getattr(subprocess, name)
        fn = types.FunctionType(function.__code__, {**function.__globals__, 'subprocess': Proxy()},
                                function.__name__, function.__defaults__, function.__closure__)
        return fn(*args, **kwargs)
    return call


DISPATCHES = {}


def tracked_dispatch(base_dispatch):
    class Tracked(base_dispatch):
        def __init__(self, work, *args, **kwargs):
            super().__init__(work, *args, **kwargs)
            DISPATCHES[str(Path(work).resolve())] = self
    return Tracked


def guarded_probe(function):
    def call(*args):
        output = Path(args[-1])
        controller = DISPATCHES[str(output.parents[3].resolve())]
        for attempt in range(1, 4):
            try:
                return isolated(function, 'run')(*args)
            except subprocess.TimeoutExpired:
                (output.parent/('isolation-timeout-'+str(attempt)+'.json')).write_text(json.dumps({
                    'phase':'before-model-dispatch','timeoutSeconds':30,'attempt':attempt,'modelCalls':0})+'\n')
                controller.pause(output.parents[1].name, output.parent.name,
                                 'PREDISPATCH_ISOLATION_TIMEOUT', None, True)
                if attempt == 3:
                    raise
                controller.wait()  # Only an explicit operator resume permits another probe.
    return call


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--unissued-root', type=Path)
    p.add_argument('--unissued-pin', type=Path)
    p.add_argument('--unissued-pin-sha256')
    p.add_argument('--verify-continuation', type=Path)
    a, rest = p.parse_known_args()
    if a.verify_continuation:
        expected = read(a.verify_continuation)
        assert authorize(expected['originalRoot'], expected['originalPin'], expected['originalPinSha256']) == expected
        print(json.dumps(expected)); return 0
    recovery = authorize(a.unissued_root, a.unissued_pin, a.unissued_pin_sha256) if a.unissued_root else None
    source = Path(base.__file__).read_text()
    source = base.replace_once(source, "'cliBinding':cli_binding,", "'cliBinding':cli_binding, 'runtimeMaintenance':'unique-NAS-temp-per-probe-and-invoke', 'unissuedContinuation':RECOVERY,")
    source = base.replace_once(source, "'grade_pwl_weak_v35.cjs'):", "'grade_pwl_weak_v35.cjs','run_pwl_safe_v35.py','grade_pwl_safe_v35.cjs'):")
    source = base.replace_once(source, "invoke, probe = ns['invoke'], ns['isolation_probe']", "ns['Dispatch'] = SAFE_DISPATCH(ns['Dispatch'])\n    invoke, probe = SAFE_INVOKE(ns['invoke']), SAFE_PROBE(ns['isolation_probe'])")
    namespace = {'__name__': 'scripts.research300_v3._pwl_safe', '__package__': 'scripts.research300_v3',
                 '__file__': base.__file__, 'RECOVERY': recovery,
                 'SAFE_INVOKE': lambda f: isolated(f, 'Popen'), 'SAFE_PROBE': guarded_probe, 'SAFE_DISPATCH': tracked_dispatch}
    exec(compile(source, base.__file__, 'exec'), namespace)
    if recovery:
        def selected(reg, model, phase):
            assert model == recovery['model'] and phase == 'all'
            assert digest(Path(rest[rest.index('--registration')+1])) == recovery['registrationSha256']
            assert set(recovery['caseIds']) <= set(reg['rerunCaseIds' if model == 'gpt-6.1-sol' else 'sampleCaseIds'])
            work = Path(rest[rest.index('--work')+1])
            claim = Path(recovery['originalPin']+'.unissued-claim.json')
            with claim.open('x') as f: json.dump({'work': str(work.resolve()), 'authority': recovery}, f, indent=2)
            return recovery['caseIds']
        namespace['selected'] = selected
    sys.argv = [str(Path(__file__)), *rest]
    return namespace['main']()


if __name__ == '__main__':
    raise SystemExit(main())
