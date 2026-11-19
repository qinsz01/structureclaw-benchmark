"""Check retained source fields, structure and issued files in probe editions."""
import argparse
import json
from pathlib import Path
from .audit_structure_v5 import SOURCE_FIELDS,geometry,models
from .model_states_v5 import materialize
from .probe_v6 import read,sha,verify_source,validate_packet,validate_b_lateral_definition


def preserved(before,after):
    previous,current=models(before),models(after)
    errors=[]
    if set(previous)!=set(current):errors.append('model roles')
    for role,model in current.items():
        if role not in previous or geometry(model)!=geometry(previous[role]):
            errors.append(role+': geometry/support/material/axes')
        if role in previous and {e['id']:e['section'] for e in model['elements']}!={e['id']:e['section'] for e in previous[role]['elements']}:
            errors.append(role+': nominal section partition')
    for truth in after.get('truths',[]):
        for role,model in materialize(after,truth).items():
            if role not in previous or geometry(model)!=geometry(previous[role]):
                errors.append(role+': executed geometry '+truth['id'])
    return errors


def audit(sample,edition):
    source,edition=Path(sample['source']),Path(edition)
    verify_source(source,sample)
    old={c['id']:c for c in read(source/'manifest.json')['cases']}
    manifest=read(edition/'manifest.json')
    rows=[];errors=[]
    if len(manifest['cases']) not in (12,48):errors.append('expected 12 preparation cases or all 48 probe cases')
    if {c.get('baseCaseId') for c in manifest['cases']}!=set(sample['caseIds']):
        errors.append('fixed sample coverage')
    if len(manifest['cases'])==48 and {c['id'] for c in manifest['cases']}!={base+'-'+v for base in sample['caseIds'] for v in 'ABCM'}:
        errors.append('fixed four-variant coverage')
    for f in manifest['files']:
        if sha(edition/f['path'])!=f['sha256']:errors.append('file binding: '+f['path'])
    for case in manifest['cases']:
        base=case['baseCaseId'];variant=case['probeVariant'];baseline=old[base]
        local=[]
        if case['id']!=base+'-'+variant:local.append('variant identity')
        if variant not in ('A','B','C','M'):local.append('unknown probe variant')
        if len(case['turns'])!=1 or case['turns'][0]['id']!='t1':local.append('single t1 scope')
        for field in SOURCE_FIELDS:
            if (field in case,case.get(field))!=(field in baseline,baseline.get(field)):
                local.append('source field: '+field)
        for turn in case['turns']:
            previous=source/baseline['turns'][0]['private'];current=edition/turn['private']
            local+=preserved(read(previous),read(current))
            if variant=='B' and sha(previous)!=sha(current):
                before,after=read(previous),read(current)
                response_keys={'truths','modelBases','enumeration','enumerationColumns','optimalDesigns',
                               'leastViolationDesigns','minimumWorstUtilization','difficultyEvidence'}
                same_inputs={k:v for k,v in before.items() if k not in response_keys}=={k:v for k,v in after.items() if k not in response_keys}
                corrected=case.get('referenceCorrection')=='v36-retained-member-roll-biaxial-project-stress'
                rolled=any(e.get('rotation_angle') for role in ('primary','upper') for e in before[role+'Template']['elements'])
                if not (corrected and rolled and same_inputs):local.append('B private inputs changed without scoped stress correction')
            try:validate_packet(edition/turn['public'],variant)
            except (ValueError,OSError) as exc:local.append(str(exc))
            if variant=='C':
                from .probe_cm_v6 import validate_c_equipment
                try:validate_c_equipment(edition/turn['public'],read(current))
                except (ValueError,OSError,KeyError) as exc:local.append(str(exc))
            if variant=='B':
                try:validate_b_lateral_definition(edition/turn['public'],read(current),case['language'])
                except (ValueError,OSError,KeyError) as exc:local.append(str(exc))
            if variant in ('C','M'):
                from .probe_cm_v6 import validate_cm_contract,validate_equipment_path
                try:validate_cm_contract(edition/turn['public'],read(current),case['language'])
                except (ValueError,OSError,KeyError) as exc:local.append(str(exc))
                try:validate_equipment_path(edition/turn['public'],case['language'])
                except (ValueError,OSError,KeyError) as exc:local.append(str(exc))
        rows.append(dict(caseId=case['id'],passed=not local,errors=local))
    return dict(passed=not errors and all(r['passed'] for r in rows),cases=len(rows),
                sourceManifestSha256=sample['sourceManifestSha256'],
                manifestSha256=sha(edition/'manifest.json'),errors=errors,rows=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('sample','edition','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();result=audit(read(a.sample),a.edition)
    with a.output.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}))
    raise SystemExit(not result['passed'])
