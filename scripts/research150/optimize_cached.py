"""Exact one-way cost search with shared upper solves and linear response maps.

The finite domain and full member checks are unchanged. Only necessary nodal
constraints are cached; every survivor still uses the independent full design.
"""
from copy import deepcopy, copy
import heapq
import itertools
import math
import time
import numpy as np

from scripts.research300_v3.batch_design_v6 import Sieve
from scripts.research300_v3.design_v6 import GROUPS, design, group_costs, resizer_for
from scripts.research300_v3.mechanics_v6 import design_a
from scripts.research300_v3.metrics_v5 import envelope


def functional(model, spec):
    """Rows of an exact original-node displacement functional, in SI units."""
    nodes=model.nodes;rows=[];components=1
    def row(terms,component,denominator):
        result=np.zeros(model.size)
        for nid,coefficient in terms:
            result[model.idx[nid]+model.dofs.index(component)]+=coefficient/denominator
        rows.append(result)
    if spec['kind']=='interstory-drift':
        axes=(0,1) if 1 in model.dofs else (0,);components=len(axes)
        for pair in spec['pairs']:
            a,b=pair['ends'];height=nodes[b]['z']-nodes[a]['z']
            for axis in axes:row([(b,1.),(a,-1.)],axis,height)
    elif spec['kind']=='reference-displacement':
        a,b=spec['referenceNodes'];axis=0 if spec['component']=='lateral' else 2
        axes=(0,1) if axis==0 and 1 in model.dofs else (axis,);components=len(axes)
        for nid in spec['nodes']:
            t=(nodes[nid]['x']-nodes[a]['x'])/(nodes[b]['x']-nodes[a]['x']) if nodes[b]['x']!=nodes[a]['x'] else 0.
            for component in axes:row([(nid,1.),(a,t-1.),(b,-t)],component,spec['referenceLengthM'])
    elif spec['kind']=='relative-deflection':
        for span in spec['spans']:
            a,b=span['ends'];length=math.dist([nodes[a][k] for k in 'xyz'],[nodes[b][k] for k in 'xyz'])
            for nid in span['points']:
                t=sum((nodes[nid][k]-nodes[a][k])*(nodes[b][k]-nodes[a][k]) for k in 'xyz')/length**2
                row([(nid,1.),(a,t-1.),(b,-t)],2,length)
    else:raise ValueError('Unsupported necessary nodal functional')
    return np.stack(rows),components


def transfer(sieve, reactions):
    upper,primary=sieve.models['upper'],sieve.models['primary']
    result=np.zeros((len(reactions),len(sieve.transfer_dofs),len(sieve.ref['primitiveCases'])))
    positions={d:i for i,d in enumerate(sieve.transfer_dofs)}
    for link in sieve.ref['interface']:
        for component in (0,2):
            d=primary.idx[link['primaryJoint']]+primary.dofs.index(component)
            if d in positions:
                result[:,positions[d]]-=reactions[:,upper.idx[link['upperSupport']]+upper.dofs.index(component)]
    return result


def primary_metrics(sieve, primary_index, forces):
    model=sieve.models['primary'];result={}
    for name,spec in sieve.ref['metricSpecifications'].items():
        if spec['role']!='primary':continue
        w,components=functional(model,spec);w=w[:,model.free]
        selected=[sieve.selections.index(s) for s in spec['selectionIds']]
        factors=sieve.factors[:,selected]
        base=(w@sieve.primary_base[primary_index]@factors).T
        influence=w@sieve.primary_influence[primary_index]
        f=forces@factors;n,_,ns=f.shape
        values=(f.transpose(0,2,1).reshape(-1,f.shape[1])@influence.T).reshape(n,ns,len(w))+base
        if components>1:values=np.sqrt(np.sum(values.reshape(n,ns,-1,components)**2,axis=3))
        result[name]=np.max(np.abs(values),axis=(1,2))
    return result


def member_sieve(sieve, member):
    """Use the unchanged end checker for one necessary original member."""
    primary=sieve.models['primary'];index=primary.eids.index(member)
    result=copy(sieve);result.models=dict(sieve.models);result.options=dict(sieve.options)
    model=copy(primary);model.eids=[member]
    model.local_external=primary.local_external[index:index+1]
    result.models['primary']=model
    ks,fs,operators,gravity=sieve.options['primary']['G3']
    result.options['primary']={'G3':(ks,fs,operators[:,index:index+1],gravity[:,index:index+1])}
    return result


def validate(ref, count=128, critical_member=None):
    import random
    sieve=Sieve(ref);assert not sieve.rigid
    rng=random.Random(20261121)
    picks=[{g:rng.choice(rows)['id'] for g,rows in ref['designCatalogues'].items()} for _ in range(count)]
    observed=sieve.constraints(picks);_,reactions=sieve.solve('upper',picks);forces=transfer(sieve,reactions);maximum=0.
    for i,pick in enumerate(picks):
        values=primary_metrics(sieve,sieve.indices['G3'][pick['G3']],forces[i:i+1])
        for name,value in values.items():
            error=abs(float(value[0])-observed[name][i]);maximum=max(maximum,error)
            assert error<1e-11+abs(observed[name][i])*1e-8,'Linear-map mismatch'
    # This guard also compares against the separate sparse reference, rather
    # than relying only on algebra shared by two batched implementations.
    sparse_error=0.;action_error=0.;critical_controls=0
    if critical_member:
        early=member_sieve(sieve,critical_member);early.last_solutions=sieve.last_solutions
        partial=early.end_actions('primary',picks)
        complete=sieve.end_actions('primary',picks)
        index=sieve.models['primary'].eids.index(critical_member)
        assert np.allclose(partial[:,0],complete[:,index],rtol=1e-12,atol=1e-10)
        rejected=early.end_reject(picks,roles=('primary',))
        full_rejected=sieve.end_reject(picks,roles=('primary',))
        assert not np.any(rejected & ~full_rejected)
        critical_controls=count
    for i,pick in enumerate(picks[:5]):
        context=design_a(ref,pick,resizer_for(ref),return_context=True)
        for name,spec in ref['metricSpecifications'].items():
            providers=[(s,fn) for s,fn in context['providers'][spec['role']] if s['id'] in spec['selectionIds']]
            truth=abs(envelope(context[spec['role']],providers,spec)['value'])
            error=abs(float(observed[name][i])-truth);sparse_error=max(sparse_error,error)
            assert error<=1e-10+1e-7*truth,'Sparse-reference mismatch'
        if critical_member:
            model=sieve.models['primary'];element=model.elements[critical_member]
            length=model.data[critical_member][1]
            for selection,read in context['providers']['primary']:
                si=sieve.selections.index(selection['id'])
                for position,side,offset,sign in [(0.,'right',0,-1.),(length,'left',6,1.)]:
                    location=dict(kind='member',id=critical_member,positionM=position,side=side)
                    for component,j in [('N',0),('M2',4),('M3',5)]:
                        truth=read(location,component);observed_action=sign*partial[i,0,offset+j,si]
                        error=abs(observed_action-truth);action_error=max(action_error,error)
                        assert error<=1e-8+1e-7*abs(truth),'Independent member-action mismatch'
    return sieve,dict(controls=count,sparseControls=5,maximumLinearMapError=maximum,maximumSparseError=sparse_error,
                      criticalMemberControls=critical_controls,maximumIndependentActionError=action_error)


def optimize(ref, progress=None, batch=512, primary_exclusions=(), critical_member=None):
    start=time.monotonic();sieve,checks=validate(ref,critical_member=critical_member);assert not sieve.geometry_reject,'This transport requires a pure steel primary'
    costs=group_costs(ref);options=[sorted(costs[g],key=lambda x:(costs[g][x],x)) for g in GROUPS]
    exclusions=set(primary_exclusions);assert exclusions<=set(options[3])
    retained=[];transfers=[];upper_rejects=0;triples=itertools.product(*options[:3]);done=0
    while True:
        block=list(itertools.islice(triples,batch))
        if not block:break
        picks=[dict(zip(GROUPS,(*triple,options[3][0]))) for triple in block]
        values=sieve.constraints(picks,upper_only=True)
        rejected=np.logical_or.reduce([values[c['id']]>c['absoluteLimit']*(1+1e-7)+1e-12 for c in ref['constraints'] if c['id'] in values])
        active=np.flatnonzero(~rejected)
        if len(active):rejected[active]|=sieve.end_reject([picks[i] for i in active],roles=('upper',),solution_indices=active)
        # constraints stored the exact upper solution; reconstruct its reaction
        # once for the retained entries, rather than for each of 64 primaries.
        active=np.flatnonzero(~rejected)
        if len(active):
            chosen=[picks[i] for i in active];_,reactions=sieve.solve('upper',chosen)
            retained.extend(block[i] for i in active);transfers.append(transfer(sieve,reactions))
        done+=len(block);upper_rejects+=int(np.sum(rejected))
        if progress:progress(dict(phase='shared-upper',upperTriples=done,retained=len(retained),seconds=time.monotonic()-start))
    assert retained,'No upper choice satisfies the necessary constraints'
    forces=np.concatenate(transfers);upper_costs=np.array([sum(costs[g][v] for g,v in zip(GROUPS[:3],triple)) for triple in retained])
    order=sorted(range(len(retained)),key=lambda i:(upper_costs[i],retained[i]));forces=forces[order];retained=[retained[i] for i in order];upper_costs=upper_costs[order]
    lists=[];nodal_rejects=0
    for option in options[3]:
        if critical_member:
            # Universal exclusions require an external complete-domain proof.
            # Remaining leaves retain every nodal check in the full sieve.
            lists.append([] if option in exclusions else range(len(retained)))
            continue
        assert not exclusions,'Primary exclusions require a bound member'
        index=sieve.indices['G3'][option];survivors=[]
        for offset in range(0,len(retained),4096):
            values=primary_metrics(sieve,index,forces[offset:offset+4096]);rejected=np.logical_or.reduce([values[c['id']]>c['absoluteLimit']*(1+1e-6)+1e-11 for c in ref['constraints'] if c['id'] in values])
            survivors.extend((np.flatnonzero(~rejected)+offset).tolist());nodal_rejects+=int(np.sum(rejected))
        lists.append(survivors)
        if progress:progress(dict(phase='linear-primary',primaryOptions=len(lists),retainedLeaves=sum(map(len,lists)),seconds=time.monotonic()-start))
    def leaf(j,k):
        i=lists[j][k];pick=dict(zip(GROUPS,(*retained[i],options[3][j])))
        return sum(costs[g][pick[g]] for g in GROUPS),j,k,pick
    heap=[leaf(j,0) for j,rows in enumerate(lists) if rows];heapq.heapify(heap);visited=0;full=0;end_rejects=0
    early=member_sieve(sieve,critical_member) if critical_member else None
    while heap:
        block=[]
        for _ in range(128):
            if not heap:break
            item=heapq.heappop(heap);block.append(item);_,j,k,_=item
            if k+1<len(lists[j]):heapq.heappush(heap,leaf(j,k+1))
        picks=[item[3] for item in block]
        if early:
            primary=sieve.models['primary'];extra=np.zeros((len(block),*primary.external.shape))
            extra[:,sieve.transfer_dofs]=forces[[lists[j][k] for _,j,k,_ in block]]
            sieve.solve('primary',picks,extra);early.last_solutions=sieve.last_solutions
            rejects=early.end_reject(picks,roles=('primary',))
            active=np.flatnonzero(~rejects)
            if len(active):rejects[active]|=sieve.reject([picks[i] for i in active])
        else:rejects=sieve.reject(picks)
        for (lower,j,k,pick),rejected in zip(block,rejects):
            visited+=1
            if rejected:end_rejects+=1;continue
            full+=1;truth=design(ref,pick)
            if progress:progress(dict(phase='full-check',evaluatedLeaves=visited,fullChecks=full,lowerBound=lower,worst=max(truth['utilizations'].values()),seconds=time.monotonic()-start))
            if truth['feasible']:
                truth=design(ref,pick,evidence=True)
                method='complete finite upper enumeration; certified complete-domain primary member exclusions; complete cost-ordered merge; unchanged necessary sieve and first independently feasible full design' if early else 'complete finite upper enumeration; exact linear primary necessary constraints; complete cost-ordered merge of remaining disjoint primary lists; first independently feasible leaf'
                return dict(optimumCost=truth['cost'],costLowerBound=lower,truths=[truth],optimalDesigns=[truth['id']],leastViolationDesigns=[],optimizationProof=dict(method=method,domain=ref['designSpaceSize'],upperTriples=done,certifiedPrimaryRejectedDomain=len(exclusions)*done,upperRejectedDomain=upper_rejects*(len(options[3])-len(exclusions)),nodalRejectedDomain=nodal_rejects,costOrderedLeaves=visited,endRejectedLeaves=end_rejects,fullChecks=full,seconds=time.monotonic()-start,monotoneFeasibilityAssumed=False,**checks))
        if progress:progress(dict(phase='cost-ordered',costOrderedLeaves=visited,fullChecks=full,lowerBound=block[-1][0],seconds=time.monotonic()-start))
    raise ValueError('No feasible design in the entire issued finite domain')
