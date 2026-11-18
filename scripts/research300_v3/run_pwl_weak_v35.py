"""Pre-registered PWL repair / stratified-model pilot over the frozen transport."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

from .pwl_runtime_v35 import verify, digest, install

SMOKE = {'V3-INT-031', 'V3-MM-074', 'V3-STD-071'}


def limit_model_turns(base):
    """Share four model slots across both engine pools; queue before turn timing."""
    class LimitedBroker(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.model_slots = threading.BoundedSemaphore(4)

        def open_turn(self, case_id, turn_id):
            self.model_slots.acquire()
            try:
                return super().open_turn(case_id, turn_id)
            except BaseException:
                self.model_slots.release()
                raise

        def close_turn(self, case_id, turn_id):
            try:
                return super().close_turn(case_id, turn_id)
            finally:
                self.model_slots.release()
    return LimitedBroker


def selected(registration, model, phase='all'):
    assert model in ('gpt-6.1-sol', 'gpt-6-luna', 'gpt-5.6-luna')
    assert phase in ('all', 'smoke', 'remaining')
    assert model == 'gpt-6.1-sol' or phase == 'all'
    ids = registration['rerunCaseIds' if model == 'gpt-6.1-sol' else 'sampleCaseIds']
    if phase == 'all': return ids
    assert SMOKE <= set(ids)
    return [cid for cid in ids if (cid in SMOKE) == (phase == 'smoke')]


def replace_once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('registration', 'runtime-pin', 'edition', 'work', 'base', 'sut', 'boundary-files'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--registration-sha256', required=True)
    p.add_argument('--runtime-pin-sha256', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--phase', choices=('all','smoke','remaining'), default='all')
    p.add_argument('--remote-state', type=Path)
    p.add_argument('--remote-sut', type=Path)
    a = p.parse_args()
    assert digest(a.registration) == a.registration_sha256
    reg = json.loads(a.registration.read_bytes())
    pin = verify(a.sut, a.runtime_pin, a.runtime_pin_sha256)
    assert digest(a.edition/'manifest.json') == reg['manifestSha256']
    ids = selected(reg, a.model, a.phase)
    from . import run_codex_corpus_v3v5 as frozen
    cli = Path(subprocess.check_output(['which', 'codex'], text=True).strip()).resolve()
    cli_binding = json.loads((a.runtime_pin.parent/'cli-binding.json').read_bytes())
    assert str(cli) == cli_binding['files'][0]['path']

    def check_cli():
        for d in cli_binding['files']:
            assert digest(d['path']) == d['sha256'], 'Fixed CLI runtime changed'

    check_cli()
    source = Path(frozen.__file__).read_text()
    start, end = source.index('    high = [c for c in cases'), source.index('    if a.whole_level:')
    source = source[:start]+"    high = cases\n    cases = [c for c in cases if c['id'] in APPROVED_IDS]\n    assert {c['id'] for c in cases} == APPROVED_IDS\n"+source[end:]
    source = replace_once(source, "('gpt-6.1-sol', 4, 1800, 128, 200)", '(EXPECTED_MODEL, 4, 1800, 128, 200)')
    source = replace_once(source, "    work.mkdir(parents=True)", "    work.mkdir(parents=True)\n    prepare_authority(work)")
    source = replace_once(source, "    write(work / 'remote-setup.json', {'nativeHostUsed': False, 'scope': 'OpenSees-only diagnostic; 246 reserved for qualification'})", '    prepare_remote(work, cases)')
    source = replace_once(source, "    write(work / 'execution-specification.json', spec)", "    spec.update(scope='v5-pwl-weak', pilotAuthority=descriptor(work, work/'pilot-authority.json'), remoteNativeUsed=REMOTE_USED, commercialWorkers=int(REMOTE_USED), modelConcurrency=4, modelQueueOutsideTurnBudget=True)\n    write(work / 'execution-specification.json', spec)")
    source = replace_once(source, "    remote_post = {'allPassed': True, 'executed': False, 'nativeHostUsed': False, 'checks': [], 'scope': '246 excluded from pilot'}", '    remote_post = check_remote(work)')
    source = source.replace("'remoteNativeUsed': False", "'remoteNativeUsed': REMOTE_USED")
    authority = {'registrationSha256':a.registration_sha256, 'runtimePinSha256':a.runtime_pin_sha256,
                 'caseIds':ids, 'model':a.model, 'phase':a.phase, 'sutCommit':pin['commit'],
                 'cliBinding':cli_binding, 'executedControllerSha256':__import__('hashlib').sha256(source.encode()).hexdigest()}

    def prepare(work):
        (work/'pilot-authority.json').write_text(json.dumps(authority, indent=2)+'\n')
        (work/'executed-controller.py').write_text(source)
        (work/'preregistration.json').write_bytes(a.registration.read_bytes())
        (work/'runtime-pin.json').write_bytes(a.runtime_pin.read_bytes())

    remote_used = False
    def remote_setup(work, cases):
        nonlocal remote_used
        remote_used = any(c['engine'] != 'OpenSees' for c in cases)
        ns['REMOTE_USED'] = remote_used
        if not remote_used:
            frozen.write(work/'remote-setup.json', {'nativeHostUsed':False})
            return
        assert a.remote_state and a.remote_sut
        import shutil
        for name in ('remote-setup.json','remote-source-manifest.json','pkpm-native-preflight.json','yjk-native-preflight.json'):
            shutil.copyfile(a.remote_state/name, work/name)
        proof = frozen.verify_commercial(work, a.remote_sut)
        assert proof['allPassed']
        proof.update(remoteSutCommit=frozen.git(a.remote_sut,'rev-parse','HEAD'),
                     localReplacementCommit=pin['commit'], remoteSourcesUnmodified=True)
        frozen.write(work/'remote-source-reverification-pre.json',proof)

    def check_remote(work):
        if not remote_used: return {'allPassed':True, 'executed':False, 'nativeHostUsed':False}
        return frozen.verify_commercial(work, a.remote_sut)

    ns = {'__name__':'scripts.research300_v3._pwl_weak_runtime','__package__':'scripts.research300_v3',
          '__file__':frozen.__file__, 'APPROVED_IDS':set(ids), 'EXPECTED_MODEL':a.model,
          'prepare_authority':prepare,'prepare_remote':remote_setup,'check_remote':check_remote,'REMOTE_USED':False}
    exec(compile(source, frozen.__file__, 'exec'), ns)
    ns['HISTORICAL'] = pin['commit']
    ns['FullBroker'] = limit_model_turns(ns['FullBroker'])
    ns['install'] = lambda base,sut: install(base,sut,pin['commit'])
    binding = ns['full_binding']
    def full_binding(sut):
        result = binding(sut)
        for name in ('pwl_runtime_v35.py','run_pwl_weak_v35.py','grade_pwl_weak_v35.cjs'):
            file = frozen.HERE/name
            result['controllerCode'][file.relative_to(frozen.ROOT).as_posix()] = digest(file)
        return result
    ns['full_binding'] = full_binding
    invoke, probe = ns['invoke'], ns['isolation_probe']
    def checked_invoke(*args):
        check_cli()
        return invoke(*args)
    def checked_probe(*args):
        check_cli()
        return probe(*args)
    ns['invoke'], ns['isolation_probe'] = checked_invoke, checked_probe
    sys.argv = [str(Path(__file__)), '--edition',str(a.edition),'--work',str(a.work),'--base',str(a.base),
                '--sut',str(a.sut),'--boundary-files',str(a.boundary_files),'--scope','levels','--model',a.model]
    return ns['main']()


if __name__ == '__main__':
    raise SystemExit(main())
