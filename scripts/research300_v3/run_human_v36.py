"""Fixed 18-case / 36-turn human-reading pilot on the frozen, isolated four-slot transport.

Only the edition scope, new scoring binding and unique NAS temporary directory
are adapted. Candidate budgets, native adapters and sealing remain inherited.
"""
import json
from pathlib import Path
import subprocess
import sys
import types
from . import run_pwl_weak_v35 as frozen
from .run_pwl_safe_v35 import isolated,guarded_probe,tracked_dispatch
from .public_delivery_human_v36 import public_delivery,packet


def human_install(base,sut,commit):
    from .pwl_runtime_v35 import install,digest
    from .human_project_v6 import tool_contract
    manifest=install(base,sut,commit);folder=Path(base)/'public-tools'
    for name in ('tool-contract.md','quantity-contract.md'):
        (folder/name).write_text(tool_contract('zh')+'\n'+tool_contract('en'))
    manifest['files']=[dict(path=p.relative_to(folder).as_posix(),sha256=digest(p),bytes=p.stat().st_size)
        for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json']
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def human_controller(source):
    """Issue one generic tool preamble, with no inherited answer contract."""
    start=source.index("                prompt = f'''你是结构工程评测的候选智能体。")
    end=source.index("{message}'''",start)+len("{message}'''")
    prompt="""                prompt = f'''独立完成本次结构设计委托。当前题 {c['id']}，第 {ordinal} 轮；公开资料在 {public}，保留此前本题已签发资料和会话。图纸须实际阅读。只读取本题已签发资料和公开工具，文件写入 SCRATCH，不访问其他题、未签发资料、私参或外网。
TOOLS={tools}，SESSION={session}，SCRATCH={scratch}。唯一原生分析接口为：{PYTHON} {tools}/analyze.py --request YOUR_REQUEST_JSON --session {session} --turn {t['id']} --timeout 1500 --output YOUR_REPLY_JSON。指定引擎为 {c['engine']}，由控制端选择。schema 在 TOOLS/structure_protocol；提交内容与格式按本轮 tool-contract.md。{PYTHON} 提供 Pillow、numpy、pydantic，不安装依赖。最终计算模型须有实际原生作业，jobId使用工具回执。
每轮预算 {a.timeout} 秒、{a.native_limit} 次原生请求、{a.tool_limit} 次工具调用，失败请求也计数。将答案保存为 {answer}，完成后简短说明交付路径。不会收到反馈，不询问是否继续。

{message}'''"""
    return source[:start]+prompt+source[end:]


def human_probe(function):
    """Keep the frozen boundary probe; its current input is the commission."""
    constants=function.__code__.co_consts
    assert constants.count('task.json')==1
    code=function.__code__.replace(co_consts=tuple('engineering-brief.md' if c=='task.json' else c for c in constants))
    return types.FunctionType(code,function.__globals__,function.__name__,function.__defaults__,function.__closure__)


def repair_scope(reg,full_ids):
    repair=reg['repair'];ids=reg['rerunCaseIds']
    assert reg['kind']=='v3-v6-l4-human-repair-preregistration'
    assert ids==repair['affectedCaseIds'] and 0<len(ids)<=18 and len(ids)==len(set(ids)) and set(ids)<=set(full_ids)
    for key in ('originalInspectionGate','originalOperatorPin','affectedEvidenceAudit'):
        descriptor=repair[key]
        assert frozen.digest(Path(descriptor['path']))==descriptor['sha256']
    gate=json.loads(Path(repair['originalInspectionGate']['path']).read_bytes())
    assert gate['allNewTurnsSealed'] and gate['answersReadBeforeSeal'] is False
    assert gate['registrationSha256']==repair['originalRegistrationSha256']
    assert any(s['operatorPinSha256']==repair['originalOperatorPin']['sha256'] and s['turns']==36 for s in gate['scopes'])
    pin=json.loads(Path(repair['originalOperatorPin']['path']).read_bytes())
    assert pin['kind']=='research300-v32-codex-full-operator-pin' and pin['formalComparisonScore'] is False
    audit=json.loads(Path(repair['affectedEvidenceAudit']['path']).read_bytes())
    assert audit['affectedCaseIds']==ids and set(audit['originalCaseIds'])==set(full_ids)
    return ids


def selected(reg,model,phase='all'):
    assert model=='gpt-6.1-sol' and phase=='all'
    manifest=json.loads((Path(reg['edition'])/'manifest.json').read_bytes())
    cases=manifest['cases'];assert len(cases)==18 and sum(len(c['turns']) for c in cases)==36
    assert all(c['level']=='L4' and len(c['turns'])==(4 if c['family']=='INT' else 1) for c in cases)
    sample=json.loads(Path(reg['sample']['path']).read_bytes())
    assert frozen.digest(reg['sample']['path'])==reg['sample']['sha256'] and sample['samplingScopeDecision']['policy']=='mandatory mixed pair is the sole duplicate exception; all other structures deduplicated'
    assert all(c['baseCaseId'] in sample['caseIds'] for c in cases)
    ids=reg['rerunCaseIds'];assert len(set(ids))==len(ids) and set(ids)<={c['id'] for c in cases}
    acceptance=Path(reg['acceptance']['path']);assert frozen.digest(acceptance)==reg['acceptance']['sha256']
    report=json.loads(acceptance.read_bytes())
    assert report['all36Accepted'] and report['actualVisualReviewComplete'] and report['independentReaderReviewComplete']
    assert report['normativeReviewComplete'] and report['candidateCalls']==0
    assert reg['kind'] in ('v3-v6-l4-human-preregistration','v3-v6-l4-human-repair-preregistration')
    if reg.get('repair'):assert ids==repair_scope(reg,[c['id'] for c in cases])
    subprocess.check_call(['node','-e',"require('./scripts/research300_v3/reference-runtime-v36.cjs').verify(JSON.parse(process.argv[1]))",json.dumps(reg['referenceRuntime'])],cwd=Path(__file__).resolve().parents[2])
    return ids


def main():
    source=Path(frozen.__file__).read_text()
    once=frozen.replace_once
    source=once(source,"    source = Path(frozen.__file__).read_text()", """    source = Path(frozen.__file__).read_text()
    source = replace_once(source, "if len(cases) != 300 or sum(len(c['turns']) for c in cases) != 560:", "if len(cases) != 18 or sum(len(c['turns']) for c in cases) != 36 or any(c['level'] != 'L4' for c in cases):")""")
    source=source.replace("'v5-pwl-weak'","'v6-l4-human'")
    source=once(source,"'cliBinding':cli_binding,", "'cliBinding':cli_binding, 'runtimeMaintenance':'unique-NAS-temp-per-probe-and-invoke',")
    source=once(source,"invoke, probe = ns['invoke'], ns['isolation_probe']", "ns['Dispatch'] = TRACK_DISPATCH(ns['Dispatch'])\n    invoke, probe = ISOLATE_INVOKE(ns['invoke']), guarded_probe(HUMAN_PROBE(ns['isolation_probe']))")
    source=once(source,"        result = binding(sut)","""        result = binding(sut)
        result['evaluationCode'] = json.loads(subprocess.check_output(['node','-e',"process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v36.cjs').codeBinding()))"],cwd=frozen.ROOT))
        for name in ('run_human_v36.py','public_delivery_human_v36.py','grade_human_v36.cjs','run_pwl_safe_v35.py','human_project_v6.py','human_drawings_v6.py','human_sections_v6.py','inspect_human_v36.cjs','check_human_v36.cjs'):
            file=frozen.HERE/name
            result['controllerCode'][file.relative_to(frozen.ROOT).as_posix()]=digest(file)""")
    source=once(source,"    exec(compile(source, frozen.__file__, 'exec'), ns)","""    source = replace_once(source, '范围为线弹性杆系，不要求规范承载力认证。', '范围为线弹性杆系，须完成本轮公开资料规定的规范验算与设计目标。')
    source = replace_once(source, '以下为本轮 v3.2 原始用户资料投递文本：', '以下为本轮 v3.6 原始用户资料投递文本：')
    source = replace_once(source, "answer = scratch / ('answer-' + t['id'] + '.json')", "answer = scratch / 'answer.json'\\n                answer.unlink(missing_ok=True)")
    source = HUMAN_CONTROLLER(source)
    exec(compile(source, frozen.__file__, 'exec'), ns)
    ns['public_delivery'], ns['packet'] = PROBE_DELIVERY, PROBE_PACKET""")
    namespace=dict(__name__='scripts.research300_v3._probe_v36',__package__='scripts.research300_v3',
                   __file__=frozen.__file__,TRACK_DISPATCH=tracked_dispatch,
                   ISOLATE_INVOKE=lambda f:isolated(f,'Popen'),guarded_probe=guarded_probe,
                   PROBE_DELIVERY=public_delivery,PROBE_PACKET=packet,HUMAN_PROBE=human_probe,
                   HUMAN_CONTROLLER=human_controller,HUMAN_INSTALL=human_install)
    exec(compile(source,frozen.__file__,'exec'),namespace)
    namespace['selected']=selected
    namespace['install']=human_install
    return namespace['main']()


if __name__=='__main__':
    raise SystemExit(main())
