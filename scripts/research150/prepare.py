"""Restartable preparation coordinator, intended for a detached process.

Completion records bind the inputs and generator. Only completed, byte-bound
work may be reused; partial public directories are never declared accepted.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time

from .author import read, write
from .build import one as render_one
from .preflight import digest
from scripts.research300_v3.optimize_human_v6 import one as optimize_one


def render_task(payload):
    staging,output,case=payload
    rows=render_one(payload)
    folder=Path(output)/'cases'/case['id']
    record=dict(caseId=case['id'],rows=rows,candidateCalls=0,
                files=[dict(path=p.relative_to(output).as_posix(),sha256=digest(p),bytes=p.stat().st_size)
                       for p in sorted(folder.rglob('*')) if p.is_file()])
    write(Path(output)/'completed'/f'{case["id"]}.json',record)
    return dict(caseId=case['id'],passed=True,turns=len(rows))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['render','render-l4','optimize'],required=True)
    p.add_argument('--input',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--exclude-case-ids',default='')
    a=p.parse_args()
    output=Path(a.output);output.mkdir(parents=True,exist_ok=True)
    started=time.time();rows=[];errors=[];tasks=[]
    if a.mode in ('render','render-l4'):
        staging=Path(a.input)
        cases=[c for c in read(staging/'catalogue.json')['cases'] if (c['level']=='L4')==(a.mode=='render-l4')]
        excluded=set(a.exclude_case_ids.split(','))
        cases=[c for c in cases if c['id'] not in excluded]
        code={str(p):digest(p) for p in [Path(__file__),Path(__file__).with_name('public.py'),
                Path(__file__).with_name('drawings.py'),Path(__file__).with_name('l4_public.py'),
                Path(__file__).with_name('l4_drawings.py'),Path(__file__).with_name('engineering_drawing.py'),
                Path(__file__).with_name('tool-contract.md')]}
        binding=dict(inputSha256=digest(staging/'catalogue.json'),code=code)
        existing=output/'binding.json'
        if existing.exists():
            assert read(existing)==binding,'Cannot resume after authoring changes; use new draft'
        else:write(existing,binding)
        for c in cases:
            complete=output/'completed'/f'{c["id"]}.json'
            if complete.exists():
                record=read(complete)
                assert all(digest(output/f['path'])==f['sha256'] for f in record['files'])
                rows.append(dict(caseId=c['id'],passed=True,reused=True))
            else:
                assert not (output/'cases'/c['id']).exists(),'Partial case requires a new output draft'
                tasks.append((a.input,a.output,c))
        if a.mode=='render-l4':
            from .l4_public import one
            function=one
        else:function=render_task
    else:
        sample=read(a.input);source=Path(sample['source'])
        cases=[c for c in read(source/'catalogue.json')['cases'] if c['id'] in sample['caseIds']]
        for c in cases:
            for t in c['turns']:
                key=c['id']+'-'+t['id'];status=output/(key+'.status.json');ref=output/(key+'.json')
                if status.exists() and ref.exists() and read(status)['passed']:
                    row=read(status);assert digest(ref)==row['sha256'];row['reused']=True;rows.append(row)
                else:tasks.append((str(source),c,t,str(output)))
        function=optimize_one
    write(output/f'coordinator-start-{time.time_ns()}.json',dict(startedAt=started,mode=a.mode,tasks=len(tasks),reused=len(rows),candidateCalls=0))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures={pool.submit(function,t):t for t in tasks}
        for f in as_completed(futures):
            try:row=f.result();rows.append(row)
            except Exception:
                import traceback
                row=dict(passed=False,error=traceback.format_exc(),task=str(futures[f][:2]));errors.append(row)
            print(json.dumps(row,ensure_ascii=False),flush=True)
    complete=dict(startedAt=started,finishedAt=time.time(),mode=a.mode,rows=rows,errors=errors,
                  allPassed=not errors and all(r['passed'] for r in rows),candidateCalls=0)
    if a.mode in ('render','render-l4'):
        complete['generatorUnchanged']=all(digest(Path(p))==h for p,h in code.items())
        complete['allPassed']=complete['allPassed'] and complete['generatorUnchanged']
    write(output/f'coordinator-finished-{time.time_ns()}.json',complete)
    return 0 if complete['allPassed'] else 1


if __name__=='__main__':raise SystemExit(main())
