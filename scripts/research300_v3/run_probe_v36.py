"""Fixed 48-turn probe on the frozen, isolated four-slot transport.

Only the edition scope, new scoring binding and unique NAS temporary directory
are adapted. Candidate budgets, native adapters and sealing remain inherited.
"""
import json
from pathlib import Path
import subprocess
import sys
from . import run_pwl_weak_v35 as frozen
from .run_pwl_safe_v35 import isolated,guarded_probe,tracked_dispatch
from .public_delivery_v36 import public_delivery,packet


def selected(reg,model,phase='all'):
    assert model=='gpt-6.1-sol' and phase=='all'
    ids=reg['rerunCaseIds']
    assert len(ids)==len(set(ids))==48
    bases={cid[:-2] for cid in ids}
    assert len(bases)==12 and set(ids)=={base+'-'+v for base in bases for v in 'ABCM'}
    acceptance=Path(reg['acceptance']['path'])
    assert frozen.digest(acceptance)==reg['acceptance']['sha256']
    report=json.loads(acceptance.read_bytes())
    assert report['all48Accepted'] and report['actualVisualReviewComplete']
    assert report['normativeReviewComplete'] and report['candidateCalls']==0
    subprocess.check_call(['node','-e',
        "require('./scripts/research300_v3/reference-runtime-v36.cjs').verify(JSON.parse(process.argv[1]))",
        json.dumps(reg['referenceRuntime'])],cwd=Path(__file__).resolve().parents[2])
    return ids


def main():
    source=Path(frozen.__file__).read_text()
    once=frozen.replace_once
    source=once(source,"    source = Path(frozen.__file__).read_text()", """    source = Path(frozen.__file__).read_text()
    source = replace_once(source, "if len(cases) != 300 or sum(len(c['turns']) for c in cases) != 560:", "if len(cases) != 48 or any(c['level'] != 'L4' or len(c['turns']) != 1 for c in cases):")""")
    source=source.replace("'v5-pwl-weak'","'v6-l4-probe'")
    source=once(source,"'cliBinding':cli_binding,", "'cliBinding':cli_binding, 'runtimeMaintenance':'unique-NAS-temp-per-probe-and-invoke',")
    source=once(source,"invoke, probe = ns['invoke'], ns['isolation_probe']", "ns['Dispatch'] = TRACK_DISPATCH(ns['Dispatch'])\n    invoke, probe = ISOLATE_INVOKE(ns['invoke']), guarded_probe(ns['isolation_probe'])")
    source=once(source,"        result = binding(sut)","""        result = binding(sut)
        result['evaluationCode'] = json.loads(subprocess.check_output(['node','-e',"process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v36.cjs').codeBinding()))"],cwd=frozen.ROOT))
        for name in ('run_probe_v36.py','public_delivery_v36.py','grade_probe_v36.cjs','run_pwl_safe_v35.py'):
            file=frozen.HERE/name
            result['controllerCode'][file.relative_to(frozen.ROOT).as_posix()]=digest(file)""")
    source=once(source,"    exec(compile(source, frozen.__file__, 'exec'), ns)","""    source = replace_once(source, '范围为线弹性杆系，不要求规范承载力认证。', '范围为线弹性杆系，须完成本轮公开资料规定的规范验算与设计目标。')
    source = replace_once(source, '以下为本轮 v3.2 原始用户资料投递文本：', '以下为本轮 v3.6 原始用户资料投递文本：')
    source = replace_once(source, "answer = scratch / ('answer-' + t['id'] + '.json')", "answer = scratch / 'answer.json'")
    exec(compile(source, frozen.__file__, 'exec'), ns)
    ns['public_delivery'], ns['packet'] = PROBE_DELIVERY, PROBE_PACKET""")
    namespace=dict(__name__='scripts.research300_v3._probe_v36',__package__='scripts.research300_v3',
                   __file__=frozen.__file__,TRACK_DISPATCH=tracked_dispatch,
                   ISOLATE_INVOKE=lambda f:isolated(f,'Popen'),guarded_probe=guarded_probe,
                   PROBE_DELIVERY=public_delivery,PROBE_PACKET=packet)
    exec(compile(source,frozen.__file__,'exec'),namespace)
    namespace['selected']=selected
    return namespace['main']()


if __name__=='__main__':
    raise SystemExit(main())
