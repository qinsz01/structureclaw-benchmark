"""Independent A-variant mechanics on the exact retained L4 structures."""
from copy import deepcopy
import itertools
import math
from . import norms_v6 as code
from .structures_v5 import resized,loaded,solutions,GROUPS
from .mechanics import add_load,combine_rigid,volume
from .metrics_v6 import envelope
from .model_states_v5 import compact


def prepare_a(old):
    r=deepcopy(old)
    for k in ('enumeration','enumerationColumns','truths','modelBases','optimalDesigns',
              'leastViolationDesigns','minimumWorstUtilization','combinedTemplate','combinedMapping'):
        r.pop(k,None)
    records=code.combinations()
    plain=[dict(id=c['id'],factors=c['factors']) for c in records]
    for role in ('primary','upper'):
        r[role+'Template']['load_combinations']=deepcopy(plain)
    source=r['loadSource']
    for rules in (r['loadRules'],source['rules']):
        for z in rules['zones']:
            z.update(Q=code.OFFICE_Q,W=0.)
    upper=r['upperTemplate']
    ground=-10.
    height=max(n['z'] for n in upper['nodes'])-ground
    condition=dict(standardVersions=['GB 55001-2021','GB 50009-2012',
                   'GB 50011-2010 (2016 edition)','GB 50017-2017'],
                   safetyGrade='II',designLifeYears=50,use='office',
                   liveLoadReduction=False,groundZ=ground,
                   basicWindPressureKNPerM2=.5,terrain='B',terrainShape='flat',
                   windObject='independent solid wall',wallAreaM2=6.,
                   referenceHeightM=height,windDynamicFactor=1.,
                   windSigns=[-1,1],heightInterpolation='linear in Table 8.2.1',
                   otherWindSurfaces='shielded; no wind pressure',
                   windOnPrimary='lever rule at original equipment X',
                   gravityAction='one correlated action',
                   liveAction='one fully correlated action; all loaded zones',
                   factorChoice='minimum adverse / maximum favorable permitted by GB 55001',
                   serviceChoice='characteristic combination for all displacement checks')
    force=condition['basicWindPressureKNPerM2']*condition['wallAreaM2']*code.WALL_SHAPE*code.mu_z(height)
    r['loadRules']['equipmentAction'].update(fxKN=force,fyKN=0.)
    source['rules']['equipmentAction']=deepcopy(r['loadRules']['equipmentAction'])
    r['codeConditions']=condition
    r['codeValues']=dict(muZ=code.mu_z(height),muS=code.WALL_SHAPE,
                        qKNPerM2=code.OFFICE_Q,psiQ=code.PSI_Q,psiW=code.PSI_W,
                        equipmentWindKN=force,combinationRecords=records)
    for name,spec in r['metricSpecifications'].items():
        state='ULS' if spec['kind']=='elastic-normal-stress' else 'SLS'
        spec['selectionIds']=[c['id'] for c in records if c['limitState']==state]
    sels=[dict(kind='combination',id=c['id']) for c in records]
    if r['integration']=='rigid':
        r['requirements'].update(combinedSelections=sels)
    else:
        r['requirements'].update(primarySelections=sels)
    return r


def design_a(ref,choice,resizer=resized,return_context=False,assemble_only=False):
    combos=ref['primaryTemplate']['load_combinations']
    selections=[dict(kind='combination',id=c['id']) for c in combos]
    p=loaded(resizer(ref['primaryTemplate'],choice,'primary',ref['designGroups'],ref['catalog']),
             dict(kind='member-gravity',rules={}))
    u=loaded(resizer(ref['upperTemplate'],choice,'upper',ref['designGroups'],ref['catalog']),ref['loadSource'])
    for m in (p,u):
        m['load_combinations']=deepcopy(combos)
        for cid in ref.get('primitiveCases',[]):
            if cid not in {c['id'] for c in m['load_cases']}:
                m['load_cases'].append(dict(id=cid,type='other',loads=[]))
    for row in ref.get('extraPrimaryActions',[]):
        add_load(p,row['case'],**row['load'])
    ns={n['id']:n for n in p['nodes']}
    a=ref['loadRules']['equipmentAction']
    targets=sorted([ns[r['primaryJoint']] for r in ref['interface']],key=lambda n:n['x'])
    left,right=next((x,y) for x,y in zip(targets,targets[1:]) if x['x']<=a['positionX']<=y['x'])
    for n,f in ((left,(right['x']-a['positionX'])/(right['x']-left['x'])),
                (right,(a['positionX']-left['x'])/(right['x']-left['x']))):
        add_load(p,'W',type='nodal',node=n['id'],fx=f*a['fxKN'])
    if assemble_only:
        return dict(primary=p,upper=u)
    transfer=[]
    if ref['integration']=='one-way':
        primitive=[dict(kind='case',id=c) for c in ref.get('primitiveCases',('D','Q','W'))]
        us=solutions(u,primitive)
        for sel,(fn,_) in zip(primitive,us):
            values=[]
            for link in ref['interface']:
                fx,fz=[fn(dict(kind='node',id=link['upperSupport']),c) for c in ('Fx','Fz')]
                values.append({**link,'fx':fx,'fz':fz})
                add_load(p,sel['id'],type='nodal',node=link['primaryJoint'],fx=-fx,fz=-fz)
            transfer.append(dict(selection=sel,values=values))
        ps=solutions(p,selections)
        providers=dict(primary=[(s,fn) for s,(fn,_) in zip(selections,ps)],upper=[])
        for c in combos:
            def read(loc,comp,c=c):
                return sum(c['factors'].get(s['id'],0)*fn(loc,comp) for s,(fn,_) in zip(primitive,us))
            providers['upper'].append((dict(kind='combination',id=c['id']),read))
        models=dict(primary=p,upper=u)
    else:
        combined,mapping=combine_rigid(p,u,ref['interface'])
        combined['load_combinations']=deepcopy(combos)
        for cid in ref.get('primitiveCases',[]):
            if cid not in {c['id'] for c in combined['load_cases']}:
                combined['load_cases'].append(dict(id=cid,type='other',loads=[]))
        for label,original in (('P',p),('U',u)):
            for case in original['load_cases']:
                for load in case['loads']:
                    row=deepcopy(load)
                    row.pop('id');row.pop('reference_frame',None)
                    for key,field in (('node','nodes'),('element','elements')):
                        if key in row:row[key]=mapping[label][field][row[key]]
                    add_load(combined,case['id'],**row)
        solved=solutions(combined,selections)
        providers={}
        for role,label in (('primary','P'),('upper','U')):
            providers[role]=[]
            for sel,(fn,_) in zip(selections,solved):
                def read(loc,comp,fn=fn,label=label):
                    q=dict(loc)
                    q['id']=mapping[label]['nodes' if q['kind']=='node' else 'elements'][q['id']]
                    return fn(q,comp)
                providers[role].append((sel,read))
        for sel,fn in providers['primary']:
            transfer.append(dict(selection=sel,values=[{**link,**{
                c:fn(dict(kind='node',id=link['primaryJoint']),c) for c in ('ux','uz')}} for link in ref['interface']]))
        models=dict(combined=combined)
    if return_context:
        return dict(primary=p,upper=u,models=models,providers=providers,transfer=transfer)
    metrics={name:envelope(u if spec['role']=='upper' else p,
                           [(s,fn) for s,fn in providers[spec['role']] if 'selectionIds' not in spec or s['id'] in spec['selectionIds']],spec)
             for name,spec in ref['metricSpecifications'].items()}
    util={c['id']:abs(metrics[c['id']]['value'])/c['absoluteLimit'] for c in ref['constraints']}
    return dict(id='-'.join(choice[g] for g in GROUPS),choice=deepcopy(choice),
                volume=sum(volume(m) for m in models.values()),models=models,metrics=metrics,
                transfer=transfer,utilizations=util,feasible=max(util.values())<=1.)


def reference_a(old):
    return enumerate_reference(prepare_a(old))


def enumerate_reference(ref):
    ref=deepcopy(ref)
    for key in ('truths','modelBases','enumeration','optimalDesigns','leastViolationDesigns'):
        ref.pop(key,None)
    all_rows=[];optimal=[];witnesses=[]
    best_mass=best_util=math.inf
    for options in itertools.product('ABCDE',repeat=4):
        row=design_a(ref,dict(zip(GROUPS,options)))
        worst=max(row['utilizations'].values())
        all_rows.append([row['id'],row['volume'],*[row['metrics'][c['id']]['value'] for c in ref['constraints']]])
        if row['feasible']:
            if row['volume']<best_mass and not math.isclose(row['volume'],best_mass,rel_tol=1e-9):
                best_mass=row['volume'];optimal=[]
            if math.isclose(row['volume'],best_mass,rel_tol=1e-9):optimal.append(row)
        if worst<best_util and not math.isclose(worst,best_util,rel_tol=1e-9):
            best_util=worst;witnesses=[]
        if math.isclose(worst,best_util,rel_tol=1e-9):witnesses.append(row)
    ref.update(enumerationColumns=['designId','volume',*[c['id'] for c in ref['constraints']]],
               enumeration=all_rows,truths=list({t['id']:t for t in optimal+witnesses}.values()),
               optimalDesigns=[t['id'] for t in optimal],leastViolationDesigns=[t['id'] for t in witnesses],
               minimumWorstUtilization=best_util)
    ref['difficultyEvidence']['noFeasibleDesign']=not bool(optimal)
    if ref['integration']=='rigid':
        ref['combinedTemplate'],ref['combinedMapping']=combine_rigid(ref['primaryTemplate'],ref['upperTemplate'],ref['interface'])
    return compact(ref)
