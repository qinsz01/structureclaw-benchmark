"""Keep canonical gold inputs in the corpus and full calculation traces on NAS.

The resolver already removes truths/modelBases/optimizationProof/cost bounds
from its calculation payload. Oracle answer fields and selected model states
remain byte-equivalent after removal of unused, precomputed check arrays.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

from .author import read, write

TRACE_FIELDS=('nativeChecks','codeChecks','continuousChecks')
RESOLVER_EXCLUDED=('truths','modelBases','optimizationProof','optimumCost','costLowerBound')
CONSUMER_PINS={
    'evaluate-design-v37.cjs':'79f358d18a421bbc3ae5498d375fe96a9e24184ef2e691fec955136245cc2b19',
    'human-evaluate-v37.cjs':'38514e3308672b52b6ba7f71c7652d85389ed1797c470469925f883b7b04a617',
    'model_states_v5.py':'6065de6f8e48a714b981110607c4912f4c053e5072243162edf080377308fc4a',
    'run_oracle_v5.py':'da033b0ba5a1bf5fc84b92e1d4a1fa09942576a8ae9af5416f650f251dda925c',
}
LEVEL_DEFINITIONS={
    'L1':'Elementary static members',
    'L2':'More involved static systems and actions',
    'L3':'Structural static, modal or transient analysis',
    'L4':'Code-based section design with a certified cost bound',
}


def encoded(value):
    return (json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()


def digest(raw):return hashlib.sha256(raw).hexdigest()


def consumer_projection(ref):
    payload=deepcopy(ref)
    for key in RESOLVER_EXCLUDED:payload.pop(key,None)
    truths=deepcopy(ref.get('truths',[]))
    for truth in truths:
        for key in TRACE_FIELDS:truth.pop(key,None)
    return dict(calculationReference=payload,oracleTruths=truths,modelBases=ref.get('modelBases'),
                optimumCost=ref.get('optimumCost'),costLowerBound=ref.get('costLowerBound'))


def core_reference(raw):
    original=json.loads(raw)
    if not original.get('truths'):return raw,dict(changed=False,removedFields=[])
    ref=deepcopy(original);removed=[]
    for i,truth in enumerate(ref['truths']):
        for key in TRACE_FIELDS:
            if key in truth:del truth[key];removed.append(f'truths/{i}/{key}')
    if 'optimizationProof' in ref:
        proof=ref['optimizationProof']
        ref['optimizationProof']=dict(method=proof['method'],domain=ref['designSpaceSize'],
                                      fullReferenceCertificateSha256=digest(raw))
        removed.append('optimizationProof/calculation-record-details')
    before=encoded(consumer_projection(original));after=encoded(consumer_projection(ref))
    assert before==after,'A consumed reference field changed'
    result=encoded(ref)
    return result,dict(changed=result!=raw,removedFields=removed,consumerProjectionSha256=digest(before),
                       fullReferenceSha256=digest(raw),coreReferenceSha256=digest(result),
                       fullBytes=len(raw),coreBytes=len(result),allConsumerInputsUnchanged=True)


def assemble_core(source,output,report):
    consumers=Path(__file__).parents[1]/'research300_v3'
    assert all(digest((consumers/name).read_bytes())==sha for name,sha in CONSUMER_PINS.items()),'Reference consumers changed; review the projection before exporting'
    source,output=Path(source),Path(output);manifest=read(source/'manifest.json');output.mkdir()
    private={t['private']:(c['id'],t['id']) for c in manifest['cases'] for t in c['turns']}
    def one(row):
        path=source/row['path'];raw=path.read_bytes();assert digest(raw)==row['sha256']
        target=output/row['path'];target.parent.mkdir(parents=True,exist_ok=True)
        if row['path'] in private:
            raw,binding=core_reference(raw);target.write_bytes(raw)
            case,turn=private[row['path']];binding.update(caseId=case,turnId=turn,path=row['path'])
        else:
            os.link(path,target);binding=None
        return dict(path=row['path'],sha256=digest(raw),bytes=len(raw)),binding
    with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(one,manifest['files']))
    documentation=Path(__file__).with_name('corpus-readme.md').read_bytes()
    metadata={'README.md':documentation,'.gitattributes':
              b'# The manifest binds exact bytes, including CSV CRLF records.\n* -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol\n'}
    for name,raw in metadata.items():
        target=output/name
        if target.exists():target.unlink()
        target.write_bytes(raw)
    files=[r[0] for r in results if r[0]['path'] not in metadata]+[
        dict(path=name,sha256=digest(raw),bytes=len(raw)) for name,raw in metadata.items()]
    core=deepcopy(manifest)
    for case in core['cases']:
        case['difficultyStatus']='defined-by-task-content'
        case['difficultyEvidence']={'definition':LEVEL_DEFINITIONS[case['level']]}
    assert all({k:v for k,v in before.items() if k not in ('difficultyStatus','difficultyEvidence')}==
               {k:v for k,v in after.items() if k not in ('difficultyStatus','difficultyEvidence')}
               for before,after in zip(manifest['cases'],core['cases']))
    catalogue=read(source/'catalogue.json');catalogue['cases']=core['cases'];raw=encoded(catalogue)
    # The copied catalogue is an immutable-source hardlink until this point.
    # Unlink it before writing the new version's descriptive metadata.
    target=output/'catalogue.json';target.unlink();target.write_bytes(raw)
    files=[dict(path=f['path'],sha256=digest(raw),bytes=len(raw)) if f['path']=='catalogue.json' else f for f in files]
    core.update(edition='research150-core-staging',publishable=False,files=files);write(output/'manifest.json',core)
    bindings=[r[1] for r in results if r[1] is not None]
    assert len(bindings)==sum(len(c['turns']) for c in manifest['cases'])
    result=dict(candidateCalls=0,nativeCalls=0,allConsumerInputsUnchanged=True,caseScoringFieldsUnchanged=True,
                descriptiveMetadataUpdated=['difficultyStatus','difficultyEvidence'],turns=len(bindings),
                consumerSourcePins=CONSUMER_PINS,implementationSha256=digest(Path(__file__).read_bytes()),
                sourceManifestSha256=digest((source/'manifest.json').read_bytes()),
                coreManifestSha256=digest((output/'manifest.json').read_bytes()),bindings=bindings,
                sourceBytes=sum(f['bytes'] for f in manifest['files']),coreBytes=sum(f['bytes'] for f in core['files']))
    write(report,result);return result
