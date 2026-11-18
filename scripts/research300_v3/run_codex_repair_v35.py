"""Collect every case changed by an authenticated, uniform prompt repair."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from .continue_codex_unissued_v35 import raw, read, digest, sealed, SMOKE

def derive_changes(old, new):
    assert old['cases'] == new['cases'], 'Case identities and state sequence must stay fixed'
    before={f['path']:f['sha256'] for f in old['files']};after={f['path']:f['sha256'] for f in new['files']}
    assert len(before)==len(old['files']) and len(after)==len(new['files']) and set(before)==set(after)
    private={t['private'] for c in old['cases'] for t in c['turns']}
    assert all(before[p]==after[p] for p in private), 'Prompt repair cannot alter private mechanics'
    changed=[];ids=[]
    for c in old['cases']:
        prefix='cases/'+c['id']+'/public/'
        rows=[{'path':p,'before':before[p],'after':after[p]} for p in before if p.startswith(prefix) and before[p]!=after[p]]
        if not rows:continue
        assert c['level'] in ('L3','L4'), 'Low levels cannot change'
        assert all(Path(x['path']).name in ('engineering-brief.md','tool-contract.md') for x in rows), 'Only declared prompt repairs are allowed'
        ids.append(c['id']);changed.extend(rows)
    assert ids and {c['id'] for c in old['cases'] if c['level']=='L4'} <= set(ids), 'The complete L4 contract is repaired uniformly'
    return ids,changed

def active_pwl_aliases(model, selections):
    """Identify only aliases inactive in an actually executed static selection."""
    active=set()
    for sel in selections:
        if sel['kind']=='case':active.add(sel['id'])
        elif sel['kind']=='combination':
            combo=next((c for c in model.get('load_combinations',[]) if c['id']==sel['id']),None)
            if combo:active.update(k for k,v in combo['factors'].items() if v)
    fields=('wx_start','wx_end','wy_start','wy_end','wz_start','wz_end')
    return [{'caseId':c['id'],'loadIndex':i,'fields':[k for k in fields if k in load]}
            for c in model.get('load_cases',[]) if c['id'] in active
            for i,load in enumerate(c['loads'])
            if load.get('type')=='distributed' and load.get('distribution')=='piecewise_linear'
            and isinstance(load.get('points'),list) and len(load['points'])>=2 and any(k in load for k in fields)]

def evaluation_binding():
    from .run_codex_corpus_v3v5 import ROOT
    return json.loads(subprocess.check_output(['node','-e',"process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v35.cjs').codeBinding()))"],cwd=ROOT))

def audit_scoring_scope(old_edition, seal_path, seal_sha, output):
    old_edition,seal_path,output=map(lambda p:Path(p).resolve(),(old_edition,seal_path,output))
    assert digest(seal_path)==seal_sha
    proof=read(seal_path);assert proof['allActual420Collected'] and proof['actualModelCalls']==420
    manifest=read(old_edition/'manifest.json');manifest_sha=digest(old_edition/'manifest.json');closure=evaluation_binding()
    expected={(c['id'],t['id']) for c in manifest['cases'] if c['level'] in ('L3','L4') for t in c['turns']}
    def strings(value):
        if isinstance(value,str):return [value]
        if isinstance(value,list):return [x for v in value for x in strings(v)]
        if isinstance(value,dict):return [x for v in value.values() for x in strings(v)]
        return []
    rows=[];cache={};pins=[]
    for scope in proof['scopes']:
        pin_path=Path(scope['operatorPin']);assert digest(pin_path)==scope['operatorPinSha256'];pin=read(pin_path);root=pin_path.parent/scope['scope']
        spec=sealed(root,pin['specification']);assert spec['editionManifestSha256']==manifest_sha
        index=sealed(root,pin['index']);entries={e['evidenceId']:e for e in index['entries']};pins.append({'path':str(pin_path),'sha256':scope['operatorPinSha256']})
        for turn in index['turns']:
            if not turn['captureComplete']:continue
            answer=sealed(root,turn['answer']);refs={k:answer[k] for k in ('jobIds','jobIdsByModel','jobIdsByScenario') if k in answer};matches=[]
            for identity in dict.fromkeys(strings(refs)):
                if identity not in entries:continue
                entry=entries[identity];assert entry['caseId']==turn['caseId'];key=(str(root),identity)
                if key not in cache:
                    model=sealed(root,entry['files']['model']);all_selections=[{'kind':'case','id':c['id']} for c in model.get('load_cases',[])]
                    found=[]
                    if active_pwl_aliases(model,all_selections):
                        request=sealed(root,entry['files']['request'])
                        if request.get('analysis')=='static':
                            state=sealed(root,entry['files']['state']);selections=[]
                            for k,v in state.get('analysisResult',{}).get('results',{}).items():
                                sel=v.get('selection') or dict(zip(('kind','id'),k.split(':',1)))
                                if sel.get('kind') in ('case','combination') and sel.get('id'):selections.append(sel)
                            found=active_pwl_aliases(model,selections)
                    cache[key]={'evidenceId':identity,'model':entry['files']['model'],'inactiveAliases':found}
                if cache[key]['inactiveAliases']:matches.append(cache[key])
            rows.append({'caseId':turn['caseId'],'turnId':turn['turnId'],'sourceRoot':str(root),'answer':turn['answer'],'matchingExecutedModels':matches})
    assert len(rows)==len(expected)==420 and {(x['caseId'],x['turnId']) for x in rows}==expected
    assert closure==evaluation_binding()
    ids=sorted({x['caseId'] for x in rows if x['matchingExecutedModels']})
    result={'kind':'research300-v35-scoring-repair-footprint','formalComparisonScore':False,'originalManifestSha256':manifest_sha,
      'originalSeal':str(seal_path),'originalSealSha256':seal_sha,'all420InputsAudited':True,'gradingOutcomesRead':False,'candidateCalls':0,'nativeCalls':0,
      'caseIds':ids,'wholeCaseTurns':sum(len(c['turns']) for c in manifest['cases'] if c['id'] in ids),'rule':'Every reported successful static model with active explicit PWL endpoint aliases, independently of grading outcome',
      'evaluationCode':closure,'auditSourceSha256':digest(Path(__file__)),'originalPins':pins,'rows':rows}
    with output.open('x') as f:json.dump(result,f,indent=2)
    return result


def authorize(old_edition, edition, seal_path, seal_sha, phase, scoring_pin, scoring_sha):
    old_edition,edition,seal_path=[Path(p).resolve() for p in (old_edition,edition,seal_path)]
    assert digest(seal_path)==seal_sha
    proof=read(seal_path)
    assert proof['allActual420Collected'] and proof['actualModelCalls']==420 and proof['candidateAnswersRetried']==0
    assert proof['answersReadBeforeSeal'] is False and proof['scoresReadBeforeSeal'] is False
    old=read(old_edition/'manifest.json');new=read(edition/'manifest.json');old_sha=digest(old_edition/'manifest.json');new_sha=digest(edition/'manifest.json')
    ids,changes=derive_changes(old,new)
    expected=set()
    for c in old['cases']:
        if c['level']=='L4':expected.add(c['id'])
        if c['level']=='L3':
            t=c['turns'][0];descriptor=next(f for f in old['files'] if f['path']==t['private']);ref=sealed(old_edition,descriptor)
            src=ref.get('loadSource',ref.get('scenarios',[{}])[0].get('loadSource'))
            if src['kind']!='panel-edges':expected.add(c['id'])
    assert set(ids)==expected, 'Repair all original-strip L3 and all L4, independently of candidate outcomes'
    public_ids=list(ids)
    scoring_pin=Path(scoring_pin).resolve();assert digest(scoring_pin)==scoring_sha
    scoring=read(scoring_pin)
    assert scoring['kind']=='research300-v35-scoring-repair-footprint' and scoring['all420InputsAudited'] and scoring['gradingOutcomesRead'] is False
    assert scoring['originalSealSha256']==seal_sha and scoring['originalManifestSha256']==old_sha
    assert scoring['auditSourceSha256']==digest(Path(__file__)) and scoring['evaluationCode']==evaluation_binding()
    high={c['id'] for c in new['cases'] if c['level'] in ('L3','L4')}
    assert set(scoring['caseIds'])<=high
    ids=[c['id'] for c in new['cases'] if c['id'] in set(ids)|set(scoring['caseIds'])]
    retained=[c for c in new['cases'] if c['id'] in high-set(ids)]

    originals=[]
    for row in proof['scopes']:
        pin_path=Path(row['operatorPin']).resolve();assert digest(pin_path)==row['operatorPinSha256']
        pin=read(pin_path);root=pin_path.parent/row['scope']
        assert pin['kind']=='research300-v32-codex-full-operator-pin' and pin['formalComparisonScore'] is False
        spec=sealed(root,pin['specification']);binding=sealed(root,pin['sourceBinding']);sealed(root,pin['index']);inventory=sealed(root,pin['inventory'])
        assert spec['editionManifestSha256']==old_sha and spec['sourceBinding']==pin['sourceBinding']
        assert binding['sutCommit']==spec['sutCommit']=='db3c0b1da44fe668a6037a6c2e7f068d14354539'
        assert (spec['model'],spec['reasoningEffort'],spec['workers'])==('gpt-6.1-sol','high',4)
        assert tuple(spec['budget'][k] for k in ('wallTimeSecondsPerTurn','nativeAttemptsPerTurn','toolCallsPerTurn'))==(1800,128,200)
        summary=sealed(root,next(f for f in inventory['files'] if f['path']=='execution-summary.json'));assert summary['sourceUnchangedAfterRun'] and summary['candidateCalls']==row['actualModelCalls']
        originals.append({'pin':str(pin_path),'sha256':row['operatorPinSha256'],'sourceBinding':pin['sourceBinding']})
    selected=[c for c in new['cases'] if c['id'] in ids and ((c['id'] in SMOKE)==(phase=='smoke'))]
    assert phase in ('smoke','remaining') and selected
    claim=seal_path.parent/'prompt-repair-claims'/(hashlib.sha256((old_sha+new_sha+phase).encode()).hexdigest()+'.json')
    return {'kind':'research300-v35-uniform-prompt-repair','originalEdition':str(old_edition),'edition':str(edition),'originalManifestSha256':old_sha,'editionManifestSha256':new_sha,
      'originalSeal':str(seal_path),'originalSealSha256':seal_sha,'originalPins':originals,'phase':phase,'allChangedCaseIds':public_ids,'allRepairCaseIds':ids,'retainedHighCaseIds':[c['id'] for c in retained],'retainedHighTurns':sum(len(c['turns']) for c in retained),'allRepairTurns':sum(len(c['turns']) for c in new['cases'] if c['id'] in ids),'scoringRepairPin':str(scoring_pin),'scoringRepairPinSha256':scoring_sha,'caseIds':[c['id'] for c in selected],
      'turns':sum(len(c['turns']) for c in selected),'changedPublicFiles':changes,'all560PrivateBytesUnchanged':True,'difficultyCalibration':False,
      'repairBasis':'Explicit strip-bearing scope for every original-strip L3; self-contained L4 reporting contract for every L4; exact mapped native-end reading and native inactive PWL alias handling in v3.5',
      'claimPath':str(claim)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--edition',type=Path,required=True);p.add_argument('--original-edition',type=Path);p.add_argument('--original-seal',type=Path);p.add_argument('--original-seal-sha256');p.add_argument('--phase',choices=('smoke','remaining'))
    p.add_argument('--verify',action='store_true');p.add_argument('--describe-scope',action='store_true');p.add_argument('--audit-scoring-fields',action='store_true');p.add_argument('--scope-output',type=Path);p.add_argument('--scoring-repair-pin',type=Path);p.add_argument('--scoring-repair-pin-sha256')
    for name in ('control-root','pin','work','base','sut','boundary-files'):p.add_argument('--'+name,type=Path)
    p.add_argument('--pin-sha256');a=p.parse_args()
    if a.audit_scoring_fields:
        assert a.original_edition and a.original_seal and a.original_seal_sha256 and a.scope_output
        result=audit_scoring_scope(a.original_edition,a.original_seal,a.original_seal_sha256,a.scope_output)
        print(json.dumps({'caseIds':result['caseIds'],'wholeCaseTurns':result['wholeCaseTurns'],'auditedTurns':len(result['rows'])}));return 0
    if a.verify:
        assert a.control_root and a.pin and digest(a.pin)==a.pin_sha256
        pin=read(a.pin);spec=sealed(a.control_root,pin['specification']);auth=sealed(a.control_root,spec['promptRepair'])
        actual=authorize(auth['originalEdition'],a.edition,auth['originalSeal'],auth['originalSealSha256'],auth['phase'],auth['scoringRepairPin'],auth['scoringRepairPinSha256'])
        assert spec['scope']=='v5-prompt-repair' and actual==auth
        claim=read(auth['claimPath']);assert claim=={'work':str(a.control_root.resolve()),'caseIds':auth['caseIds'],'editionManifestSha256':auth['editionManifestSha256']}
        assert sorted(spec['cases'])==sorted(auth['caseIds']) and spec['plannedTurns']==auth['turns']
        print(json.dumps({'caseIds':auth['caseIds'],'turns':auth['turns'],'phase':auth['phase']}));return 0
    assert all((a.original_edition,a.original_seal,a.original_seal_sha256,a.phase,a.scoring_repair_pin,a.scoring_repair_pin_sha256))
    auth=authorize(a.original_edition,a.edition,a.original_seal,a.original_seal_sha256,a.phase,a.scoring_repair_pin,a.scoring_repair_pin_sha256)
    if a.describe_scope:
        print(json.dumps(auth));return 0
    assert all((a.work,a.base,a.sut,a.boundary_files))
    assert not Path(auth['claimPath']).exists(), 'Repair phase is already claimed; never replay an issued repair turn'
    from . import run_codex_corpus_v3v5 as frozen
    source=Path(frozen.__file__).read_text()
    changes={
      '    planned_turns = sum(':"    cases = [c for c in cases if c['id'] in REPAIR_IDS]\n    assert {c['id'] for c in cases} == REPAIR_IDS\n    planned_turns = sum(",
      '    work.mkdir(parents=True)':'    work.mkdir(parents=True)\n    prepare_repair(work)',
      "    write(work / 'execution-specification.json', spec)":"    spec.update(scope='v5-prompt-repair', promptRepair=descriptor(work,work/'prompt-repair.json'))\n    write(work / 'execution-specification.json', spec)"}
    for old,new in changes.items():assert source.count(old)==1;source=source.replace(old,new)
    namespace={'__name__':'scripts.research300_v3._repair_runtime','__package__':'scripts.research300_v3','__file__':frozen.__file__,'REPAIR_IDS':set(auth['caseIds'])}
    def prepare(work):
        claim=Path(auth['claimPath']);claim.parent.mkdir(parents=True,exist_ok=True)
        with claim.open('x') as f:json.dump({'work':str(work.resolve()),'caseIds':auth['caseIds'],'editionManifestSha256':auth['editionManifestSha256']},f)
        (work/'prompt-repair.json').write_text(json.dumps(auth,indent=2)+'\n');(work/'executed-controller.py').write_text(source)
    namespace['prepare_repair']=prepare;exec(compile(source,frozen.__file__,'exec'),namespace)
    original_binding=namespace['full_binding']
    def binding(sut):
        result=original_binding(sut)
        for name in ('run_codex_repair_v35.py','grade_codex_repair_v35.cjs','continue_codex_unissued_v35.py','grade_codex_unissued_v35.cjs'):
            file=frozen.HERE/name;result['controllerCode'][file.relative_to(frozen.ROOT).as_posix()]=digest(file)
        return result
    namespace['full_binding']=binding;probe=namespace['isolation_probe']
    def retry_probe(*args):
        for attempt in range(3):
            try:return probe(*args)
            except subprocess.TimeoutExpired:
                output=Path(args[-1]);(output.parent/('isolation-timeout-'+str(attempt+1)+'.json')).write_text(json.dumps({'phase':'before-model-dispatch','timeoutSeconds':30,'attempt':attempt+1,'modelCalls':0})+'\n')
                if attempt==2:raise
    namespace['isolation_probe']=retry_probe
    sys.argv=[str(Path(__file__)),'--edition',str(a.edition),'--work',str(a.work),'--base',str(a.base),'--sut',str(a.sut),'--boundary-files',str(a.boundary_files),'--scope','smoke' if a.phase=='smoke' else 'levels',*(['--exclude-smoke'] if a.phase=='remaining' else [])]
    return namespace['main']()

if __name__=='__main__':sys.exit(main())
