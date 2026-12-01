"""NAS-only C/M mechanics and reproducible finite-domain cost search."""
from copy import deepcopy
import heapq
import itertools
import math
import time
from .mechanics_v6 import prepare_a,design_a
from .mechanics import combine_rigid,volume
from .metrics_v5 import envelope
from .sections_v6 import steel_catalogue,concrete_catalogue
from .member_checks_v7 import (member_cuts,continuous_deflection,continuous_cantilever_deflection,steel_checks,concrete_dimensions,
                               concrete_column,frame_grade,COMPONENTS,REJECT)
from .floor_loads_v5 import independent_model

GROUPS=('G0','G1','G2','G3')
PRICES=dict(steelRMBPerKG=5.,concreteRMBPerM3=600.)
CANTILEVER_RULE='project-root-uz-cantilever-v1'
CANTILEVER_SUMMARY='ordinary-original-endpoint-chord + project-root-uz-cantilever-v1'
CANTILEVER_STANDARD_FACTORS={
    'S-Q0':dict(D=1.,Q=1.,W=0.),'S-Qp':dict(D=1.,Q=1.,W=.6),'S-Qm':dict(D=1.,Q=1.,W=-.6),
    'S-Wp':dict(D=1.,Q=.7,W=1.),'S-Wm':dict(D=1.,Q=.7,W=-1.),
    'S-W0p':dict(D=1.,Q=0.,W=1.),'S-W0m':dict(D=1.,Q=0.,W=-1.),
}


def concrete(ref):
    return any(m['type']=='concrete' for m in ref['primaryTemplate']['materials'])


def prepare(old,variant):
    if variant not in ('C','M'):raise ValueError('C or M required')
    old_scope=old.get('normativeScope') or {}
    cantilever_rule=deepcopy(old_scope.get('primaryCantileverDeflection'))
    if cantilever_rule is None and old_scope.get('primarySteelBeamDeflection')==CANTILEVER_SUMMARY:
        raise ValueError('New cantilever summary is missing its required rule metadata')
    r=prepare_a(old) if variant=='M' else deepcopy(old)
    for key in ('enumeration','enumerationColumns','truths','modelBases','optimalDesigns',
                'leastViolationDesigns','minimumWorstUtilization','combinedTemplate','combinedMapping'):
        r.pop(key,None)
    r.update(probeVariant=variant,designRule='code-cost-v6',prices=deepcopy(PRICES),
             costAcceptanceFactor=1.03,primitiveCases=['D','Q','W'])
    # C supplies these action values; M derives them from the engineering
    # conditions. Both use code-consistent limit-state domains.
    if variant=='C':
        from .norms_v6 import combinations
        records=combinations()
        for role in ('primary','upper'):
            r[role+'Template']['load_combinations']=[dict(id=c['id'],factors=c['factors']) for c in records]
        r['codeValues']=dict(combinationRecords=records)
    combos=r['primaryTemplate']['load_combinations']
    records=r['codeValues']['combinationRecords']
    combos.append(dict(id='S-Qonly',factors=dict(Q=1.)))
    records.append(dict(id='S-Qonly',factors=dict(Q=1.),limitState='SLS-Q'))
    steel=steel_catalogue()
    from .human_sections_v6 import mixed_catalogue
    mixed=concrete(r) and any(m['type']=='steel' for m in r['primaryTemplate']['materials'])
    primary=mixed_catalogue(r['primaryTemplate']) if mixed else concrete_catalogue(r['primaryTemplate']) if concrete(r) else deepcopy(steel)
    r['designCatalogues']={g:deepcopy(primary if g=='G3' else steel) for g in GROUPS}
    r['catalog']=[]
    r['designSpaceSize']=math.prod(len(v) for v in r['designCatalogues'].values())
    for g in r['designGroups']:g['options']=[v['id'] for v in r['designCatalogues'][g['id']]]
    sls=[c['id'] for c in records if c['limitState']=='SLS']
    for key,spec in list(r['metricSpecifications'].items()):
        if key=='primaryEndAction':r['metricSpecifications'].pop(key)
        else:spec['selectionIds']=sls
    upper_live=deepcopy(r['metricSpecifications']['upperVertical']);upper_live['selectionIds']=['S-Qonly']
    r['metricSpecifications']['upperLiveVertical']=upper_live
    r['constraints']=[dict(id='upperVertical',absoluteLimit=1/400,unit='1'),
                      dict(id='upperLiveVertical',absoluteLimit=1/500,unit='1')]
    m=r['primaryTemplate'];ns={n['id']:n for n in m['nodes']}
    if concrete(r):
        zs=sorted({n['z'] for n in m['nodes']});height=zs[-1]-zs[0]
        # The supplied global-building action is a standard-value substructure
        # boundary input, independent of the selected substructure sections.
        eligible=[n for n in m['nodes'] if n['z']>zs[0]+1e-8 and not n['restraints'][0]]
        total=sum(n['z']-zs[0] for n in eligible)
        r['primitiveCases'].append('E')
        r['extraPrimaryActions']=[dict(case='E',load=dict(type='nodal',node=n['id'],
            fx=20.*(n['z']-zs[0])/total)) for n in eligible]
        # GB 55002-2021 4.1.3 / 4.3.2 supersedes the older combination
        # factors. The explicitly retained 2016 tables govern grade/drift
        # and gross-concrete section provisions, not obsolete action factors.
        quake=[dict(id='S-Ep',factors=dict(E=1.)),dict(id='S-Em',factors=dict(E=-1.)),
               *[dict(id=f'U-E{i}{sign}',factors=dict(D=g,Q=.5*g,E=e))
                 for i,g in enumerate((1.,1.3)) for sign,e in (('p',1.4),('m',-1.4))]]
        combos.extend(quake)
        records.extend(dict(**c,limitState='E-SLS' if c['id'].startswith('S') else 'ULS') for c in quake)
        # No gravity/wind combination is substituted for frequent-earthquake drift.
        r['metricSpecifications'].pop('primaryVertical',None)
        r['metricSpecifications']['primaryLateral']['selectionIds']=['S-Ep','S-Em']
        r['constraints'].append(dict(id='primaryLateral',absoluteLimit=1/550,unit='1'))
        span=max(abs(ns[s['ends'][1]]['x']-ns[s['ends'][0]]['x']) for s in primary_beam_spans(m))
        r['concreteConditions']=dict(grade='C30',fcMPa=14.3,intensity=7,
            basicAccelerationG=.1,site='II',earthquakeGroup=1,category='C',
            structure='cast-in-place moment frame',buildingHeightM=height,
            storeys=len({n['z'] for n in m['nodes'] if any(e['type']=='column' and n['id'] in e['nodes'] for e in m['elements'])})-1,
            largeSpanFrame=span>=18.,seismicGrade=frame_grade(7,height,span>=18.),
            effectiveCoverMM=50.,specialConfinementCredit=False,stiffness='elastic gross section')
    else:
        wind_only=[dict(id='S-Wonlyp',factors=dict(W=1.)),dict(id='S-Wonlym',factors=dict(W=-1.))]
        combos.extend(wind_only);records.extend(dict(**c,limitState='W-SLS') for c in wind_only)
        r['metricSpecifications']['primaryLateral']['selectionIds']=[c['id'] for c in wind_only]
        primary_live=deepcopy(r['metricSpecifications']['primaryVertical']);primary_live['selectionIds']=['S-Qonly']
        r['metricSpecifications']['primaryLiveVertical']=primary_live
        r['constraints'].append(dict(id='primaryVertical',absoluteLimit=1/400,unit='1'))
        r['constraints'].append(dict(id='primaryLiveVertical',absoluteLimit=1/500,unit='1'))
        r['constraints'].append(dict(id='primaryLateral',absoluteLimit=1/250,unit='1'))
    for role in ('primary','upper'):r[role+'Template']['load_combinations']=deepcopy(combos)
    sels=[dict(kind='combination',id=c['id']) for c in combos]
    r['requirements']={('combinedSelections' if r['integration']=='rigid' else 'primarySelections'):sels}
    if r['integration']=='one-way':r['requirements']['upperSelections']=[dict(kind='case',id=c) for c in r['primitiveCases']]
    if r['integration']=='rigid':r['combinedTemplate'],r['combinedMapping']=combine_rigid(r['primaryTemplate'],r['upperTemplate'],r['interface'])
    r['normativeScope']=dict(steelGrade='Q235',grossUnperforated=True,plasticReserve=False,
        betaM=1.,betaT=1.,momentEnvelope='uniform at maximum absolute value',
        effectiveLength='original member end-to-end in both axes',
        lateralSupport='original 2D node restraints provide fork ends; loads at centroids',
        beamLTB='GB 50017 C.0.1, beta_b=1, symmetric section; correction C.0.1-7',
        phi='Table 7.2.1-1 and note 1, Q235: B/H>0.8 uses b/c, otherwise a/b; printed a/b/c upper integer rows inside actual table ranges; outside, D.0.5 at actual slenderness with Table 4.4.1 thickness-dependent Q235 fy and math.pi',
        plateDomain='bending/beam-column S1 through S4; axial compression bars 7.3; no postbuckling/effective-width resistance',
        equivalentStress='6.1.5; coincident extreme normal and maximum elastic shear envelopes; beta1=1.1; no local bearing',
        primarySteelBeamDeflection='continuous bearing-to-bearing chain, characteristic L/400 and Q-only L/500',
        connections='adequate external connections and bearing stiffeners; not a design variable',
        excluded=['reinforcement','cracking','second order','fatigue','foundation','connection resistance'])
    if cantilever_rule is not None:
        r['normativeScope']['primaryCantileverDeflection']=cantilever_rule
        r['normativeScope']['primarySteelBeamDeflection']=CANTILEVER_SUMMARY
    r['groupCosts']=group_costs(r)
    return r


def resizer_for(ref):
    indices={g:{o['id']:o for o in rows} for g,rows in ref['designCatalogues'].items()}
    def resize(template,choice,role,groups,catalog):
        m=deepcopy(template);original={s['id']:s for s in m['sections']}
        if role=='primary':
            opt=indices['G3'][choice['G3']]
            for s in m['sections']:
                if opt['material'] in ('concrete','mixed'):
                    if s['id'] in opt['sections']:s.update(deepcopy(opt['sections'][s['id']]))
                else:s.update(shape=deepcopy(opt['shape']),properties=deepcopy(opt['properties']),type='custom')
        else:
            m['sections']=[]
            for group in groups:
                if group['model']!=role:continue
                opt=indices[group['id']][choice[group['id']]]
                for sid in group['sectionFamilies']:
                    new=deepcopy(original[sid]);new.update(id=sid+'-'+group['id'],type='custom',
                        shape=deepcopy(opt['shape']),properties=deepcopy(opt['properties']))
                    m['sections'].append(new)
                for e in m['elements']:
                    if e['id'] in group['members']:e['section']+='-'+group['id']
        return m
    return resize


def group_costs(ref):
    if 'groupCosts' in ref:return ref['groupCosts']
    costs={}
    resize=resizer_for(ref)
    default={g:ref['designCatalogues'][g][0]['id'] for g in GROUPS}
    for group in ref['designGroups']:
        g=group['id'];role=group['model'];m=ref[role+'Template'];ns={n['id']:n for n in m['nodes']}
        lengths={e['id']:math.dist([ns[e['nodes'][0]][k] for k in 'xyz'],[ns[e['nodes'][1]][k] for k in 'xyz']) for e in m['elements']}
        costs[g]={}
        for opt in ref['designCatalogues'][g]:
            chosen=resize(m,{**default,g:opt['id']},role,ref['designGroups'],[])
            sections={s['id']:s for s in chosen['sections']}
            vol=sum(lengths[e['id']]*sections[e['section']]['properties']['A'] for e in chosen['elements'] if e['id'] in group['members'])
            mats={m['id']:m for m in chosen['materials']}
            costs[g][opt['id']]=sum(lengths[e['id']]*sections[e['section']]['properties']['A']*
                (600. if mats[e['material']]['type']=='concrete' else 7850.*5.)
                for e in chosen['elements'] if e['id'] in group['members'])
    return costs


def clear_spans(model):
    """Original continuous beam chains; intermediate mesh joints are not bearings."""
    ns={n['id']:n for n in model['nodes']};es={e['id']:e for e in model['elements']}
    incident={n:[e for e in es.values() if n in e['nodes']] for n in ns}
    sections={s['id']:s for s in model['sections']}
    result={}
    for e in es.values():
        if e['type']!='beam':continue
        endpoints=[]
        for n in e['nodes']:
            current=e;seen={e['id']}
            while True:
                cols=[v for v in incident[n] if v['type']=='column']
                others=[v for v in incident[n] if v['id'] not in seen and v['type']=='beam' and v['section']==e['section']]
                if cols or len(others)!=1:break
                current=others[0];seen.add(current['id']);n=next(x for x in current['nodes'] if x!=n)
            face=max([sections[v['section']]['shape']['H']/2000 for v in cols] or [0.])
            endpoints.append((n,face))
        (a,fa),(b,fb)=endpoints
        result[e['id']]=math.dist([ns[a][k] for k in 'xyz'],[ns[b][k] for k in 'xyz'])-fa-fb
    return result


def primary_beam_spans(model):
    """Beam bearing-to-bearing chains, retaining the original mesh joints."""
    ns={n['id']:n for n in model['nodes']}
    incident={n:[e for e in model['elements'] if n in e['nodes']] for n in ns}
    spans={}
    for e in model['elements']:
        if e['type']!='beam':continue
        ends=[];members={e['id']}
        for start in e['nodes']:
            n=start;seen={e['id']}
            while True:
                others=[v for v in incident[n] if v['id'] not in seen and v['type']=='beam']
                bearing=ns[n]['restraints'][2] or any(v['type']=='column' for v in incident[n])
                if bearing or len(others)!=1:break
                other=others[0];seen.add(other['id']);members.add(other['id'])
                n=next(v for v in other['nodes'] if v!=n)
            ends.append(n)
        if ends[0]!=ends[1]:
            pair=tuple(sorted(ends));spans[pair]=dict(id='primary-beam-'+ '-'.join(pair),ends=list(pair),members=sorted(members))
    return list(spans.values())


def declared_primary_cantilevers(ref,model,spans):
    """Only explicit new-version metadata activates the two reviewed spans.

    Untagged v9/v10/legacy references retain their historical chord operator.
    Such legacy evaluation is not qualification under the new project rule.
    """
    scope=ref.get('normativeScope') or {};rule=scope.get('primaryCantileverDeflection')
    if rule is None:
        if scope.get('primarySteelBeamDeflection')==CANTILEVER_SUMMARY:
            raise ValueError('New cantilever summary is missing its required rule metadata')
        return {}
    if concrete(ref):raise ValueError('Project steel cantilever rule is not an RC rule')
    bindings={
        'V3-MM-071':('J018','J019','M026',(10.,0.,16.),(12.2,0.,16.)),
        'V3-STD-072':('J024','J025','M036',(15.,0.,16.),(17.2,0.,16.)),
    }
    case=rule.get('caseId')
    if case not in bindings:raise ValueError('Cantilever rule is outside the two reviewed public cases')
    root,tip,member,root_xyz,tip_xyz=bindings[case]
    expected=dict(rule=CANTILEVER_RULE,caseId=case,
                  datum='same-combination-root-uz-retain-root-rotation',component='global-uz',
                  referenceLengthFactor=2.,spans=[dict(root=root,tip=tip,members=[member])],
                  standardSelectionIds=list(CANTILEVER_STANDARD_FACTORS),liveOnlySelectionId='S-Qonly')
    if rule!=expected or scope.get('primarySteelBeamDeflection')!=CANTILEVER_SUMMARY:
        raise ValueError('Unqualified cantilever rule metadata')
    service=[c for c in ref['codeValues']['combinationRecords'] if c['limitState'] in ('SLS','SLS-Q')]
    factors={**CANTILEVER_STANDARD_FACTORS,'S-Qonly':dict(Q=1.)}
    if len(service)!=8 or {c['id'] for c in service}!=set(factors):
        raise ValueError('Cantilever rule requires all seven standard combinations and pure Q')
    for c in service:
        if c['factors']!=factors[c['id']] or c['limitState']!=('SLS-Q' if c['id']=='S-Qonly' else 'SLS'):
            raise ValueError('Unqualified cantilever service factors')
    ns={n['id']:n for n in model['nodes']};es={e['id']:e for e in model['elements']}
    if root not in ns or tip not in ns or member not in es:raise ValueError('Missing declared cantilever geometry')
    for nid,xyz in ((root,root_xyz),(tip,tip_xyz)):
        if any(not math.isclose(ns[nid][k],v,rel_tol=0.,abs_tol=1e-10) for k,v in zip('xyz',xyz)):
            raise ValueError('Declared cantilever node differs from the reviewed public original')
    e=es[member]
    if e['type']!='beam' or set(e['nodes'])!={root,tip}:raise ValueError('Invalid cantilever member identity')
    incident={n:[v for v in model['elements'] if n in v['nodes']] for n in (root,tip)}
    if not (ns[root]['restraints'][2] or any(v['type']=='column' for v in incident[root])):
        raise ValueError('Declared cantilever root is not a bearing/frame column joint')
    if ns[tip]['restraints'][2] or {v['id'] for v in incident[tip]}!={member}:
        raise ValueError('Declared cantilever tip is not the reviewed free topology end')
    matched=[s for s in spans if set(s['ends'])=={root,tip}]
    if len(matched)!=1 or matched[0]['members']!=[member]:raise ValueError('Incomplete original cantilever span')
    span=dict(matched[0],root=root,tip=tip,kind='project-root-uz-cantilever')
    return {span['id']:span}


def published_slenderness_check(ref, models):
    """Enforce only an explicit published project cap, never a generic150/200."""
    cap = (ref.get('publishedApplicability') or {}).get('maximumMemberSlenderness')
    if cap is None:
        return None
    if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(cap) or cap <= 0:
        raise ValueError('Positive finite published project slenderness limit required')
    worst = dict(value=0.0, limit=float(cap), ratio=0.0)
    for role in ('primary', 'upper'):
        model = models[role]
        nodes = {n['id']: n for n in model['nodes']}
        sections = {v['id']: v for v in model['sections']}
        materials = {v['id']: v for v in model['materials']}
        for element in model['elements']:
            material = materials[element['material']]
            if material.get('type') != 'steel' and material.get('category') != 'steel':
                continue
            a, b = [nodes[n] for n in element['nodes']]
            length = math.dist([a[k] for k in 'xyz'], [b[k] for k in 'xyz'])
            properties = sections[element['section']]['properties']
            for axis in ('Iy', 'Iz'):
                slenderness = length / math.sqrt(properties[axis] / properties['A'])
                ratio = slenderness / cap
                if ratio > worst['ratio']:
                    worst = dict(value=slenderness, limit=float(cap), ratio=ratio,
                                 role=role, governingMember=element['id'], principalAxis=axis,
                                 originalPhysicalLengthM=length, unit='1')
    return worst


def design(ref,choice,evidence=False):
    if set(choice)!=set(GROUPS):raise ValueError('Exactly four issued groups required')
    ctx=design_a(ref,choice,resizer_for(ref),return_context=True)
    metrics={key:envelope(ctx[spec['role']],[(s,fn) for s,fn in ctx['providers'][spec['role']] if s['id'] in spec['selectionIds']],spec)
             for key,spec in ref['metricSpecifications'].items()}
    utils={c['id']:abs(metrics[c['id']]['value'])/c['absoluteLimit'] for c in ref['constraints']}
    costs=group_costs(ref)
    cost=sum(costs[g][choice[g]] for g in GROUPS)
    base=dict(id='|'.join(choice[g] for g in GROUPS),choice=deepcopy(choice),cost=cost,
              volume=sum(volume(m) for m in ctx['models'].values()),metrics=metrics,
              utilizations=utils,feasible=False)
    applicability = published_slenderness_check(ref, ctx)
    if applicability is not None:
        utils['publishedMemberSlenderness'] = applicability['ratio']
        metrics['publishedMemberSlenderness'] = applicability
        # The public cap is an applicability test before coefficient lookup,
        # including on members with no current compression or bending.
        if applicability['ratio'] > 1.0:
            return base
    # A failed mandatory displacement constraint certifies infeasibility; the
    # optimizer need not spend time computing the remaining resistance checks.
    if not evidence and max(utils.values())>1:return base
    combos={c['id']:c['factors'] for c in ref['primaryTemplate']['load_combinations']}
    ultimate={c['id'] for c in ref['codeValues']['combinationRecords'] if c['limitState']=='ULS'}
    service={c['id'] for c in ref['codeValues']['combinationRecords'] if c['limitState'] in ('SLS','SLS-Q')}
    checks=[];native=[];deflections=[]
    expected_cantilever=set();covered_cantilever=set()
    for role in ('primary','upper'):
        model=ctx[role];adapted=independent_model(model)
        ns={n['id']:n for n in model['nodes']};sections={s['id']:s for s in model['sections']}
        concrete_role=role=='primary' and concrete(ref)
        spans=clear_spans(model) if concrete_role else {}
        beam_spans=primary_beam_spans(model) if role=='primary' and not concrete_role else []
        cantilevers=declared_primary_cantilevers(ref,model,beam_spans) if role=='primary' else {}
        expected_cantilever.update((sid,span['id'],eid) for sid in service for span in cantilevers.values() for eid in span['members'])
        for selection,read in ctx['providers'][role]:
            is_uls=selection['id'] in ultimate
            sls_upper=role=='upper' and selection['id'] in service
            sls_primary=bool(beam_spans) and selection['id'] in service
            if not is_uls and not sls_upper and not sls_primary:continue
            for element in model['elements']:
                eid=element['id'];section=sections[element['section']]
                L=math.dist([ns[element['nodes'][0]][k] for k in 'xyz'],[ns[element['nodes'][1]][k] for k in 'xyz'])
                profile=[]
                continuous=sls_upper or sls_primary and element['type']=='beam'
                cuts=member_cuts(adapted,element,read,combos[selection['id']],profile if continuous else None)
                if sls_upper:
                    span=next(s for s in ref['metricSpecifications']['upperVertical']['spans'] if eid in s['members'])
                    deflections.extend(dict(**row,role=role,selection=selection,limit=1/500 if selection['id']=='S-Qonly' else 1/400)
                                       for row in continuous_deflection(adapted,element,read,span,profile))
                elif sls_primary and element['type']=='beam':
                    span=next(s for s in beam_spans if eid in s['members'])
                    if span['id'] in cantilevers:
                        key=(selection['id'],span['id'],eid)
                        if key in covered_cantilever:raise ValueError('Duplicate cantilever field coverage')
                        field_rows=continuous_cantilever_deflection(adapted,element,read,cantilevers[span['id']],profile)
                        if not field_rows:raise ValueError('Missing continuous cantilever field')
                        covered_cantilever.add(key)
                    else:field_rows=continuous_deflection(adapted,element,read,span,profile)
                    deflections.extend(dict(**row,role=role,selection=selection,limit=1/500 if selection['id']=='S-Qonly' else 1/400)
                                       for row in field_rows)
                if evidence:
                    native.extend(dict(role=role,selection=selection,location=dict(kind='member',id=eid,positionM=cut['positionM'],side=cut['side']),
                                       values=dict(zip(COMPONENTS,cut['actions']))) for cut in cuts)
                if not is_uls:continue
                identity=dict(role=role,selection=selection,governingMember=eid)
                material=next(m for m in model['materials'] if m['id']==element['material'])
                if concrete_role and material['type']=='concrete':
                    c=ref['concreteConditions']
                    dim=concrete_dimensions(element,section,L,c['seismicGrade'],c['storeys'],spans.get(eid))
                    axial=shearspan=0.
                    if element['type']=='column' and selection['id'].startswith('U-E'):
                        axial,shearspan,_=concrete_column(cuts,section,c['seismicGrade'],c['effectiveCoverMM'])
                    checks.append(dict(**identity,dimension=dim,axial=axial,shearspan=shearspan))
                else:
                    checks.extend(dict(**identity,**row) for row in steel_checks(element,section,L,cuts))
    if covered_cantilever!=expected_cantilever:
        raise ValueError('Incomplete new-rule cantilever span/combination/member coverage')
    for name in ('strength','shear','torsion','equivalent','stability','local','dimension','axial','shearspan'):
        pool=[row for row in checks if name in row]
        if not pool:continue
        maximum=max(pool,key=lambda row:row[name]);utils[name]=maximum[name]
        metrics[name]=dict(value=maximum[name],unit='1',**{k:v for k,v in maximum.items() if k in ('role','selection','governingMember','positionM','side')})
    for role in ('primary','upper'):
        pool=[row for row in deflections if row['role']==role and row['component']=='continuous-relative-deflection']
        if pool:
            largest=max(pool,key=lambda row:abs(row['value'])/row['limit']);name=role+'ContinuousDeflection'
            utils[name]=abs(largest['value'])/largest['limit']
            metrics[name]={**largest,'value':utils[name],'unit':'1'}
    cantilever_pool=[r for r in deflections if r['component']=='continuous-cantilever-deflection']
    if expected_cantilever:
        if not cantilever_pool:raise ValueError('New cantilever metric cannot default to zero')
        largest=max(cantilever_pool,key=lambda r:abs(r['value'])/r['limit'])
        name='primaryCantileverDeflection';utils[name]=abs(largest['value'])/largest['limit']
        metrics[name]={**largest,'value':utils[name],'unit':'1','projectRule':CANTILEVER_RULE}
    elif cantilever_pool:raise ValueError('Unexpected cantilever metrics on a legacy reference')
    row=dict(id='|'.join(choice[g] for g in GROUPS),choice=deepcopy(choice),cost=cost,
             volume=sum(volume(m) for m in ctx['models'].values()),metrics=metrics,
             utilizations=utils,feasible=max(utils.values())<=1.)
    if expected_cantilever:row['primaryCantileverProjectRule']=CANTILEVER_RULE
    if evidence:row.update(models=ctx['models'],transfer=ctx['transfer'],nativeChecks=native,codeChecks=checks,
                           continuousChecks=deflections)
    return row


def optimize(ref,progress=None,batch_size=128):
    """Exact best-first search in additive cost order, with a complete frontier.

    Stopping at the first feasible leaf proves global optimality without a
    monotonic-feasibility assumption. The leaf count and frontier cost are
    recorded. The >=10^6 domain is never reduced to redundant labels.
    """
    from .batch_design_v7 import Sieve
    import random
    import numpy as np
    start=time.monotonic()
    costs=group_costs(ref)
    sieve=Sieve(ref)
    rng=random.Random(20261119)
    controls=[{g:rng.choice(rows)['id'] for g,rows in ref['designCatalogues'].items()} for _ in range(5)]
    observed=sieve.constraints(controls)
    maximum_error=0.
    for i,pick in enumerate(controls):
        ctx=design_a(ref,pick,resizer_for(ref),return_context=True)
        for name,spec in ref['metricSpecifications'].items():
            truth=abs(envelope(ctx[spec['role']],[(s,fn) for s,fn in ctx['providers'][spec['role']] if s['id'] in spec['selectionIds']],spec)['value'])
            error=abs(float(observed[name][i])-truth);maximum_error=max(maximum_error,error)
            if error>1e-10+1e-7*truth:raise ValueError('Batch sieve did not match independent sparse mechanics')
    options=[sorted(costs[g],key=lambda x:(costs[g][x],x)) for g in GROUPS]
    def choice(indices):return {g:options[j][i] for j,(g,i) in enumerate(zip(GROUPS,indices))}
    def cost(indices):return sum(costs[g][options[j][i]] for j,(g,i) in enumerate(zip(GROUPS,indices)))
    # Merge all cost-sorted G3 lists, one for every upper triple. This is a
    # complete partition of the Cartesian domain, with no duplicate leaves or
    # memory proportional to the number already visited.
    geometric_options=[v for v in options[3] if v not in sieve.geometry_reject]
    geometry_rejected=(len(options[3])-len(geometric_options))*math.prod(len(v) for v in options[:3])
    options[3]=geometric_options
    if not options[3]:raise ValueError('No primary section satisfies the issued geometric conditions')
    triples=list(itertools.product(*(range(len(v)) for v in options[:3])))
    upper_triple_checks=len(triples) if not sieve.rigid else 0
    upper_rejected=0;filter_start=time.monotonic()
    if not sieve.rigid:
        retained=[]
        for offset in range(0,len(triples),batch_size):
            block=triples[offset:offset+batch_size]
            rejected=sieve.upper_reject([choice((*triple,0)) for triple in block])
            retained.extend(triple for triple,reject in zip(block,rejected) if not reject)
        upper_rejected=(len(triples)-len(retained))*len(options[3])
        triples=retained
    heap=[(cost((*triple,0)),(*triple,0)) for triple in triples]
    heapq.heapify(heap)
    upper_filter_seconds=time.monotonic()-filter_start
    n=0;full=0;sieved=0
    while heap:
        batch=[]
        for _ in range(batch_size):
            if not heap:break
            lower,indices=heapq.heappop(heap);batch.append((lower,choice(indices)))
            if indices[3]+1<len(options[3]):
                child=(*indices[:3],indices[3]+1);heapq.heappush(heap,(cost(child),child))
        rejects=sieve.reject([pick for _,pick in batch])
        for (lower,pick),reject in zip(batch,rejects):
            n+=1
            if reject:sieved+=1;continue
            full+=1;row=design(ref,pick)
            if progress and (full<=5 or full%100==0):progress(dict(evaluated=n,fullChecks=full,sieved=sieved,lowerBound=lower,seconds=time.monotonic()-start,worst=max(row['utilizations'].values()),choice=pick))
            if row['feasible']:
                truth=design(ref,pick,evidence=True)
                return dict(optimumCost=truth['cost'],costLowerBound=lower,truths=[truth],
                            optimalDesigns=[truth['id']],leastViolationDesigns=[],
                            optimizationProof=dict(method='complete cost-ordered merge of disjoint upper-triple/G3 lists; first feasible leaf',
                                evaluatedLeaves=n,fullChecks=full,sieved=sieved,domain=ref['designSpaceSize'],
                                geometryRejectedDomain=geometry_rejected,
                                upperRejectedDomain=upper_rejected,
                                upperTripleChecks=upper_triple_checks,
                                upperFilterSeconds=upper_filter_seconds,
                                sieveControls=len(controls),maximumAbsoluteSieveError=maximum_error,
                                seconds=time.monotonic()-start,monotoneFeasibilityAssumed=False))
        if progress:progress(dict(evaluated=n,fullChecks=full,sieved=sieved,lowerBound=lower,seconds=time.monotonic()-start))
    raise ValueError('No feasible C/M design in the complete issued domain')
