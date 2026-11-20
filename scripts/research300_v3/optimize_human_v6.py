"""NAS-only cost certificates for all preselected human-reading turns."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
import hashlib
import json
from pathlib import Path
import time
from .human_project_v6 import human_reference,marks
from .design_v6 import optimize,design


def one(task):
    source,case,turn,folder=task;folder=Path(folder);key=case['id']+'-'+turn['id']
    old=json.loads((Path(source)/turn['private']).read_bytes());ref=human_reference(old,int(turn['id'][1:]));ref['humanMarks']=marks(ref)
    start=time.time();last=[0.]
    def progress(row):
        if time.time()-last[0]>3:
            (folder/(key+'.progress.json')).write_text(json.dumps(dict(at=time.time(),caseId=case['id'],turnId=turn['id'],**row))+'\n');last[0]=time.time()
    try:
        minimum={g:min(ref['groupCosts'][g],key=ref['groupCosts'][g].get) for g in ref['designCatalogues']}
        low=design(ref,minimum,evidence=True)
        assert not low['feasible'],'Minimum-section design must be infeasible'
        result=optimize(ref,progress);ref.update(result)
        ref['minimumSectionWitness']=dict(choice=minimum,feasible=False,utilizations=low['utilizations'])
        path=folder/(key+'.json');path.write_text(json.dumps(ref,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
        status=dict(caseId=case['id'],turnId=turn['id'],passed=True,seconds=time.time()-start,
            optimumCost=ref['optimumCost'],sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            domain=ref['designSpaceSize'],proof=ref['optimizationProof'],utilizations=ref['truths'][0]['utilizations'])
    except Exception as e:
        import traceback
        status=dict(caseId=case['id'],turnId=turn['id'],passed=False,error=traceback.format_exc(),seconds=time.time()-start)
    (folder/(key+'.status.json')).write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
    return status


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('sample','output'):p.add_argument('--'+k,required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args();out=Path(a.output);out.mkdir(exist_ok=False)
    sample=json.loads(Path(a.sample).read_bytes());source=Path(sample['source']);cat=json.loads((source/'catalogue.json').read_bytes())
    tasks=[(str(source),c,t,str(out)) for c in cat['cases'] if c['id'] in sample['caseIds'] for t in c['turns']]
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for future in as_completed([pool.submit(one,t) for t in tasks]):
            row=future.result();rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
    result=dict(turns=len(rows),passed=sum(r['passed'] for r in rows),candidateCalls=0,rows=rows)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return 0 if all(r['passed'] for r in rows) else 1


if __name__=='__main__':raise SystemExit(main())
