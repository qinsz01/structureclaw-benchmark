"""Quality-filtered human corpus on the unchanged pinned candidate transport."""
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

from . import run_human_v36 as legacy
from .public_delivery_research150_v37 import public_delivery,packet
from .pwl_runtime_v35 import digest,install


def scope(cases):
    assert 120 <= len(cases) <= 150 and len({c['id'] for c in cases}) == len(cases)
    cells=Counter((c['level'],c['family'],c['language']) for c in cases)
    for level,minimum in [('L1',4),('L2',4),('L3',5),('L4',5)]:
        for family in ('STD','MM','INT'):
            for language in ('zh','en'):
                assert cells[level,family,language] >= minimum,'Quality-drop cell floor violated'
    for c in cases:
        assert c['humanReading'] and c['engine'] in ('OpenSees','PKPM','YJK')
        assert len(c['turns']) == (dict(L1=2,L2=3,L3=4,L4=4)[c['level']] if c['family']=='INT' else 1)
    return sum(len(c['turns']) for c in cases)


def selected(reg,model,phase='all'):
    assert model in ('gpt-6.1-sol','gpt-6-luna') and phase=='all'
    assert reg['kind']=='research150-human-preregistration' and reg['models']==['gpt-6.1-sol','gpt-6-luna']
    edition=Path(reg['edition']);manifest=json.loads((edition/'manifest.json').read_bytes())
    cases=manifest['cases'];turns=scope(cases)
    assert digest(edition/'manifest.json')==reg['manifestSha256'] and turns==reg['plannedTurnsPerModel']
    assert sorted(c['id'] for c in cases)==reg['caseIds']
    selection_path=Path(reg['selection']['path']);assert digest(selection_path)==reg['selection']['sha256']
    selection=json.loads(selection_path.read_bytes())
    original=set(selection['sourceCaseIds'])|{c['caseId'] for c in selection['newCases']}
    dropped=reg['qualityDrops'];assert digest(dropped['path'])==dropped['sha256']
    drop_record=json.loads(Path(dropped['path']).read_bytes());drop_ids={d['caseId'] for d in drop_record['dropped']}
    assert original-drop_ids==set(reg['caseIds']) and all(d['reason'] and d['replacement'] is None for d in drop_record['dropped'])
    assert drop_record['candidateCalls']==0,'Selection may not use model outcomes'
    acceptance=reg['acceptance'];assert digest(acceptance['path'])==acceptance['sha256']
    report=json.loads(Path(acceptance['path']).read_bytes())
    assert report['allRetainedAccepted'] and report['manifestSha256']==reg['manifestSha256']
    assert report['actualVisualReviewComplete'] and report['independentReaderReviewComplete']
    assert report['normativeReviewComplete'] and report['nativeAcceptedTurns']==turns
    assert report['privateSelfEquivalentMutationAcceptedTurns']==turns
    subprocess.check_call(['node','-e',"require('./scripts/research300_v3/reference-runtime-v36.cjs').verify(JSON.parse(process.argv[1]))",json.dumps(reg['referenceRuntime'])],cwd=Path(__file__).resolve().parents[2])
    ids=reg.get('rerunCaseIds',reg['caseIds'])
    assert len(ids)==len(set(ids)) and set(ids)<=set(reg['caseIds'])
    if ids!=reg['caseIds']:
        repair=reg['repair'];assert ids==repair['affectedCaseIds']
        for name in ('originalInspectionGate','originalOperatorPin','affectedEvidenceAudit'):
            descriptor=repair[name];assert digest(descriptor['path'])==descriptor['sha256']
        gate=json.loads(Path(repair['originalInspectionGate']['path']).read_bytes())
        assert gate['allNewTurnsSealed'] and gate['answersReadBeforeSeal'] is False
    return ids


def install_tools(base,sut,commit):
    manifest=install(base,sut,commit);folder=Path(base)/'public-tools'
    contract=Path(__file__).parents[1]/'research150/tool-contract.md'
    for name in ('tool-contract.md','quantity-contract.md'):
        (folder/name).write_bytes(contract.read_bytes())
    shutil.copyfile(Path(__file__).with_name('analyze_codex_v32.py'),folder/'analyze.py')
    manifest['files']=[dict(path=p.relative_to(folder).as_posix(),sha256=digest(p),bytes=p.stat().st_size)
                       for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json']
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def main():
    reg=json.loads(Path(sys.argv[sys.argv.index('--registration')+1]).read_bytes())
    manifest=json.loads((Path(reg['edition'])/'manifest.json').read_bytes())
    turns=scope(manifest['cases'])
    source=Path(legacy.__file__).read_text()
    old="if len(cases) != 18 or sum(len(c['turns']) for c in cases) != 36 or any(c['level'] != 'L4' for c in cases):"
    assert source.count(old)==1
    source=source.replace(old,f"if len(cases) != {len(manifest['cases'])} or sum(len(c['turns']) for c in cases) != {turns}:")
    source=source.replace("'v6-l4-human'","'research150-human'").replace('code-closure-v36.cjs','code-closure-v37.cjs')
    source=source.replace("'run_human_v36.py','public_delivery_human_v36.py'", "'run_research150_v37.py','public_delivery_research150_v37.py','grade_research150_v37.cjs','seal_research150_v37.py','run_human_v36.py','public_delivery_human_v36.py'")
    ns=dict(__name__='scripts.research300_v3._research150_adapter',__package__='scripts.research300_v3',__file__=legacy.__file__)
    exec(compile(source,legacy.__file__,'exec'),ns)
    original_controller=ns['human_controller']
    ns['human_controller']=lambda text:original_controller(text).replace('独立完成本次结构设计委托。','独立完成本轮结构分析或设计委托。')
    ns['selected']=selected;ns['human_install']=install_tools
    ns['public_delivery']=public_delivery;ns['packet']=packet
    return ns['main']()


if __name__=='__main__':raise SystemExit(main())
