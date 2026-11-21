"""Prepare review packets; no acceptance claim and no candidate dispatch."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import json
from pathlib import Path
import shutil

from .author import read, write
from .preflight import digest
from .public import render


def one(payload):
    staging, output, case = payload
    staging,output=Path(staging),Path(output)
    pages=[]
    for ordinal,turn in enumerate(case['turns'],1):
        ref=read(staging/turn['private'])
        ref,drawings=render(output/turn['public'],case,ref,ordinal)
        write(output/turn['private'],ref)
        pages.append(dict(caseId=case['id'],turnId=turn['id'],pages=drawings,
                          actualVisualReviewComplete=False))
    return pages


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--staging',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--case-ids')
    a=p.parse_args()
    out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    cases=read(Path(a.staging)/'catalogue.json')['cases']
    selected=[c for c in cases if c['level']!='L4' and (not a.case_ids or c['id'] in a.case_ids.split(','))]
    rows=[];errors=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures={pool.submit(one,(a.staging,a.output,c)):c for c in selected}
        for future in as_completed(futures):
            c=futures[future]
            try:
                rows.extend(future.result())
                print(json.dumps(dict(caseId=c['id'],passed=True)),flush=True)
            except Exception:
                import traceback
                error=dict(caseId=c['id'],error=traceback.format_exc())
                errors.append(error);print(json.dumps(error),flush=True)
    write(out/'RENDERING.json',dict(cases=len(selected),rows=rows,errors=errors,
                                   candidateCalls=0,readerCalls=0,acceptanceComplete=False))
    raise SystemExit(bool(errors))
