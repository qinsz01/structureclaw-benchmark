"""Continue only entire cases proved never dispatched; never retry an answer."""
import argparse, ast, hashlib, json, os, subprocess, sys
from pathlib import Path

LIMIT = 256 * 1024 * 1024
SMOKE = {'V3-STD-041','V3-MM-046','V3-STD-071','V3-MM-074','V3-INT-086','V3-INT-031','V3-STD-035'}

def raw(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError('Invalid bounded metadata file')
    return path.read_bytes()

def digest(path): return hashlib.sha256(raw(path)).hexdigest()
def read(path): return json.loads(raw(path))
def sealed(root, descriptor):
    root = Path(root).resolve(); path = root / descriptor['path']
    if not path.resolve().is_relative_to(root) or digest(path) != descriptor['sha256']:
        raise ValueError('Metadata seal differs')
    return read(path)

def never_dispatched(case, index_rows, paths, root):
    root = Path(root)
    for turn in case['turns']:
        key = (case['id'], turn['id']); row = index_rows[key]
        prefix = 'runs/'+case['id']+'/'+turn['id']+'/'
        if row.get('candidateStatus') != 'interrupted' or row.get('currentJobIds') or row.get('answer') or row.get('threadId'):
            return False
        if any(p.startswith(prefix) and (p.endswith('/dispatch.json') or p.endswith('/execution.json') or p.endswith('/answer.json')) for p in paths):
            return False
        folder = root/prefix
        if (folder/'dispatch.json').exists() or (folder/'execution.json').exists() or (folder/'prompt.txt').exists() or list(folder.glob('attempts/*')):
            return False
    return True

def authorize(edition, original, pin_path, pin_sha):
    edition, original, pin_path = map(lambda p: Path(p).resolve(), (edition, original, pin_path))
    if pin_path.is_relative_to(original) or digest(pin_path) != pin_sha:
        raise ValueError('External original pin required')
    pin = read(pin_path)
    assert pin['formalComparisonScore'] is False
    metadata_only=pin['kind']=='research300-v35-unissued-metadata-authority'
    assert metadata_only or pin['kind']=='research300-v32-codex-full-operator-pin'
    proof_root=Path(pin['proofRoot']).resolve() if metadata_only else original
    if metadata_only:assert Path(pin['originalRoot']).resolve()==original
    spec=sealed(proof_root,pin['specification']); index=sealed(proof_root,pin['index']); inventory=sealed(proof_root,pin['inventory']); binding=sealed(proof_root,pin['sourceBinding'])
    if metadata_only:
        for field in ('specification','index','sourceBinding'):
            d=pin[field];assert digest(original/d['path'])==d['sha256']
        for d in inventory['files']:
            assert digest(original/d['path'])==d['sha256']
    assert spec['sourceBinding']==pin['sourceBinding']
    assert index['executionSpecificationSha256']==pin['specification']['sha256'] and index['sutCommit']==spec['sutCommit'] and index['inputProtocol']==spec['inputProtocol']
    assert index['editionManifestSha256']==spec['editionManifestSha256']
    assert spec['scope']=='v5-levels-pilot' and spec['excludeSmoke'] and spec['plannedTurns']==407
    assert spec['model']=='gpt-6.1-sol' and spec['reasoningEffort']=='high' and spec['workers']==4
    assert (spec['budget']['wallTimeSecondsPerTurn'],spec['budget']['nativeAttemptsPerTurn'],spec['budget']['toolCallsPerTurn'])==(1800,128,200)
    assert spec['editionManifestSha256']==digest(edition/'manifest.json')
    manifest=read(edition/'manifest.json'); cases=[c for c in manifest['cases'] if c['level'] in ('L3','L4') and c['id'] not in SMOKE]
    assert len(cases)==203 and sum(len(c['turns']) for c in cases)==407
    assert sorted(spec['cases'])==sorted(c['id'] for c in cases)
    rows={(t['caseId'],t['turnId']):t for t in index['turns']}
    assert len(rows)==len(index['turns'])==407
    assert set(rows)=={(c['id'],t['id']) for c in cases for t in c['turns']}
    paths=set(inventory['observedRunPaths']) if metadata_only else {f['path'] for f in inventory['files']}
    assert len(paths)==len(inventory['observedRunPaths'] if metadata_only else inventory['files'])
    selected=[c for c in cases if never_dispatched(c,rows,paths,original)]
    assert selected, 'Nothing unissued may be replayed'
    errors=[]
    for c in selected:
        error_path='case-errors/'+c['id']+'.json'
        descriptor=next(f for f in inventory['files'] if f['path']==error_path)
        error=sealed(proof_root,descriptor)
        expression=ast.parse(error['error'],mode='eval').body
        assert isinstance(expression,ast.Call) and isinstance(expression.func,ast.Name) and expression.func.id=='TimeoutExpired'
        command=ast.literal_eval(expression.args[0]); timeout=ast.literal_eval(expression.args[1])
        assert command[:2]==['codex','sandbox'] and timeout==30 and '--model' not in command
        assert not any(e['caseId']==c['id'] for e in index['entries'])
        assert not list((original/'solver-jobs'/c['id']).glob('*/broker-receipt.json'))
        errors.append({'caseId':c['id'],'error':descriptor,'modelCallsBeforeContinuation':0,'nativeJobsBeforeContinuation':0})
    summary=sealed(proof_root,next(f for f in inventory['files'] if f['path']=='execution-summary.json'))
    assert summary['sourceUnchangedAfterRun'] and len(summary['harnessErrors'])==len(selected)
    assert {x['caseId'] for x in summary['harnessErrors']}=={c['id'] for c in selected}
    return {'kind':'research300-v35-unissued-capture-continuation','originalRoot':str(original),'originalPin':str(pin_path),'originalPinSha256':pin_sha,'caseIds':[c['id'] for c in selected],'turns':sum(len(c['turns']) for c in selected),'errors':errors,'sameEditionAndBudgets':True,'claimPath':str(pin_path.parent/'unissued-continuation-claims'/(hashlib.sha256((str(original)+'\0'+pin['specification']['sha256']).encode()).hexdigest()+'.json')),'probeTimeoutRecovery':{'attemptTimeoutSeconds':30,'maxAttempts':3,'onlyBeforeAnyModelCall':True},'originalControllerBinding':binding}

def claim_scope(auth, work):
    path=Path(auth['claimPath']);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:f.write(json.dumps({'controlRoot':str(Path(work).resolve()),'caseIds':auth['caseIds'],'originalPinSha256':auth['originalPinSha256']})+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');p.add_argument('--original-work',type=Path);p.add_argument('--original-pin',type=Path);p.add_argument('--original-pin-sha256');p.add_argument('--control-root',type=Path);p.add_argument('--pin',type=Path);p.add_argument('--pin-sha256');p.add_argument('--edition',type=Path,required=True)
    a,rest=p.parse_known_args()
    if a.verify:
        assert not rest and a.control_root and a.pin and digest(a.pin)==a.pin_sha256
        pin=read(a.pin);spec=sealed(a.control_root,pin['specification']);auth=sealed(a.control_root,spec['unissuedContinuation'])
        assert spec['scope']=='v5-unissued-continuation'
        actual=authorize(a.edition,auth['originalRoot'],auth['originalPin'],auth['originalPinSha256'])
        claim=read(auth['claimPath']);assert claim['controlRoot']==str(a.control_root.resolve()) and claim['caseIds']==auth['caseIds'] and claim['originalPinSha256']==auth['originalPinSha256']
        assert actual==auth and sorted(spec['cases'])==sorted(auth['caseIds']) and spec['plannedTurns']==auth['turns']
        print(json.dumps({'caseIds':auth['caseIds'],'turns':auth['turns']}));return 0
    assert a.original_work and a.original_pin and a.original_pin_sha256
    auth=authorize(a.edition,a.original_work,a.original_pin,a.original_pin_sha256)
    assert not Path(auth['claimPath']).exists(), 'A continuation already claims this original capture; never replay it'
    from . import run_codex_corpus_v3v5 as frozen
    source=Path(frozen.__file__).read_text()
    replacements={
      '    planned_turns = sum(':"    cases = [c for c in cases if c['id'] in CONTINUATION_IDS]\n    planned_turns = sum(",
      '    work.mkdir(parents=True)':'    work.mkdir(parents=True)\n    prepare_continuation(work)',
      "    write(work / 'execution-specification.json', spec)":"    spec.update(scope='v5-unissued-continuation', unissuedContinuation=descriptor(work, work/'unissued-continuation.json'))\n    write(work / 'execution-specification.json', spec)"}
    for old,new in replacements.items():
        assert source.count(old)==1;source=source.replace(old,new)
    namespace={'__name__':'scripts.research300_v3._unissued_runtime','__package__':'scripts.research300_v3','__file__':frozen.__file__,'CONTINUATION_IDS':set(auth['caseIds'])}
    def prepare(work):
        claim_scope(auth, work)
        (work/'unissued-continuation.json').write_text(json.dumps(auth,indent=2)+'\n')
        (work/'executed-controller.py').write_text(source)
    namespace['prepare_continuation']=prepare
    exec(compile(source,frozen.__file__,'exec'),namespace)
    base_binding=namespace['full_binding']
    def binding(sut):
        result=base_binding(sut)
        for name in ('continue_codex_unissued_v35.py','grade_codex_unissued_v35.cjs'):
            path=frozen.HERE/name;result['controllerCode'][path.relative_to(frozen.ROOT).as_posix()]=digest(path)
        return result
    namespace['full_binding']=binding;probe=namespace['isolation_probe']
    def retry_probe(*args):
        for attempt in range(3):
            try:return probe(*args)
            except subprocess.TimeoutExpired:
                output=Path(args[-1]);(output.parent/('isolation-timeout-'+str(attempt+1)+'.json')).write_text(json.dumps({'phase':'before-model-dispatch','timeoutSeconds':30,'attempt':attempt+1,'modelCalls':0})+'\n')
                if attempt==2:raise
    namespace['isolation_probe']=retry_probe
    sys.argv=[str(Path(__file__)), '--edition',str(a.edition),*rest]
    return namespace['main']()

if __name__=='__main__':sys.exit(main())
