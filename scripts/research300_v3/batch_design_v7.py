"""Batched necessary-constraint sieve for the cost-ordered maintainer search.

Every discarded leaf violates a necessary displacement, resistance or section
condition. Survivors still undergo the separate polynomial member checks. This uses
original-node consistent loads, and is cross-checked against the older sparse
reference before it can be used in an optimization certificate.
"""
from copy import deepcopy
import math
import numpy as np
from .design_v7 import GROUPS,resizer_for,concrete,clear_spans
from .mechanics_v6 import design_a
from .mechanics import combine_rigid,add_load
from .floor_loads_v5 import independent_model
from .member_checks_v7 import KERNEL,concrete_dimensions
from .norms_v6 import PHI_A,PHI_B,PHI_C
from .norms_v7 import phi_table_value
from .sections_v6 import h_section


def phi_array(slenderness, curve, fy):
    """Exact printed lookup inside its range; explicit raw/fy D.0.5 outside."""
    lam, yields = np.broadcast_arrays(np.asarray(slenderness, dtype=float), np.asarray(fy, dtype=float))
    if curve not in ('a', 'b', 'c') or np.any(~np.isfinite(lam)) or np.any(lam < 0):
        raise ValueError('Verified a/b/c nonnegative finite slenderness required')
    table = {'a': PHI_A, 'b': PHI_B, 'c': PHI_C}[curve]
    upper = np.ceil(lam - 1e-12).astype(int)
    values = np.asarray(np.asarray(table)[np.minimum(upper, len(table) - 1)]).copy()
    # Retain the exact original vector path for every printed table value.
    outside = upper >= len(table)
    for index in np.flatnonzero(outside):
        values.flat[index] = phi_table_value(float(lam.flat[index]), curve, fy=float(yields.flat[index]))
    return values


def consistent_interval(q0,q1,start,end,L):
    # Five-point Gauss integrates the cubic Hermite shape times a linear
    # load exactly, also when its limits are internal to the original member.
    points,weights=np.polynomial.legendre.leggauss(5)
    result=np.zeros(12)
    for t,w in zip(points,weights):
        x=(start+end)/2+t*(end-start)/2;s=x/L
        q=q0+(q1-q0)*(x-start)/(end-start);d=w*(end-start)/2
        result[[0,6]]+=d*q[0]*np.array([1-s,s])
        n=np.array([1-3*s*s+2*s**3,L*(s-2*s*s+s**3),3*s*s-2*s**3,L*(-s*s+s**3)])
        result[[1,5,7,11]]+=d*q[1]*n
        result[[2,4,8,10]]+=d*q[2]*n*np.array([1,-1,1,-1])
    return result


class Model:
    def __init__(self,model,membership):
        self.model=independent_model(model);self.membership=membership
        self.nodes={n['id']:n for n in model['nodes']};self.ids=list(self.nodes)
        self.dofs=(0,2,4) if model['coordinate_system']['dimension']=='2d' else tuple(range(6))
        self.ndof=len(self.dofs);self.idx={n:self.ndof*i for i,n in enumerate(self.ids)};self.size=self.ndof*len(self.ids)
        self.materials={m['id']:m for m in model['materials']}
        self.elements={e['id']:e for e in model['elements']}
        self.data={}
        self.eids=list(self.elements);self.eindex={eid:i for i,eid in enumerate(self.eids)}
        frame_nodes={n for e in model['elements'] if e['type'] not in ('truss','brace') for n in e['nodes']}
        self.free=np.array([self.idx[n['id']]+j for n in model['nodes'] for j,k in enumerate(self.dofs)
                           if not n['restraints'][k] and (k<3 or n['id'] in frame_nodes)])
        for eid,e in self.elements.items():
            a,b=[np.array([self.nodes[n][k] for k in 'xyz']) for n in e['nodes']]
            L=float(np.linalg.norm(b-a));R=KERNEL.axes(model,e,a,b);T=np.kron(np.eye(4),R)
            local=[j+offset for offset in (0,6) for j in self.dofs];S=T[:,local]
            indices=np.array([self.idx[n]+j for n in e['nodes'] for j in range(self.ndof)])
            self.data[eid]=(e,L,R,S,indices)
        self.caseIds=[c['id'] for c in model['load_cases']]
        self.external=self.loads(self.model)
        # The compiler receives the untransferred primary, so the first D
        # records are exactly the gravity records authored by self_weight.
        gravity_count=sum(2 if e['type'] in ('truss','brace') else 1 for e in model['elements'])
        no_gravity=deepcopy(self.model)
        next(c for c in no_gravity['load_cases'] if c['id']=='D')['loads']=next(c for c in no_gravity['load_cases'] if c['id']=='D')['loads'][gravity_count:]
        self.external=self.loads(no_gravity)

    def loads(self,model):
        out=np.zeros((self.size,len(self.caseIds)))
        self.local_external=np.zeros((len(self.eids),12,len(self.caseIds)))
        for ci,case in enumerate(model['load_cases']):
            for load in case['loads']:
                if load['type']=='nodal':
                    i=self.idx[load['node']]
                    out[i:i+self.ndof,ci]+=[load.get(('fx','fy','fz','mx','my','mz')[j],0.) for j in self.dofs]
                elif load['type']=='distributed':
                    e,L,R,S,indices=self.data[load['element']];f=np.zeros(12)
                    for a,b,q0,q1 in KERNEL._load_pieces(load,L):
                        if load.get('reference_frame','global')=='global':q0,q1=R@q0,R@q1
                        f+=consistent_interval(q0,q1,a,b,L)
                    out[indices,ci]+=S.T@f
                    self.local_external[self.eindex[e['id']],:,ci]+=f
                else:raise ValueError('Unqualified batch load type')
        return out

    def option(self,model,group):
        sections={s['id']:s for s in model['sections']}
        K=np.zeros((self.size,self.size));gravity=np.zeros_like(self.external)
        operators=np.zeros((len(self.eids),12,2*self.ndof));local_gravity=np.zeros_like(self.local_external)
        ci=self.caseIds.index('D')
        for eid,(e,L,R,S,indices) in self.data.items():
            if self.membership[eid]!=group:continue
            mat=self.materials[e['material']];section=sections[e['section']]
            k=KERNEL.local_stiffness(e,mat,section,L)
            K[np.ix_(indices,indices)]+=S.T@k@S
            operators[self.eindex[eid]]=k@S
            q=mat['rho']*section['properties']['A']*9.80665/1000
            if e['type'] in ('truss','brace'):
                gravity[indices[[self.dofs.index(2),self.ndof+self.dofs.index(2)]],ci]-=q*L/2
            else:
                vector=R@np.array([0.,0.,-q])
                local=KERNEL._consistent_load(vector,vector,L)
                gravity[indices,ci]+=S.T@local
                local_gravity[self.eindex[eid],:,ci]+=local
        return K,gravity,operators,local_gravity


class Sieve:
    def __init__(self,ref):
        self.ref=ref;self.indices={g:{o['id']:i for i,o in enumerate(v)} for g,v in ref['designCatalogues'].items()}
        resize=resizer_for(ref);default={g:v[0]['id'] for g,v in ref['designCatalogues'].items()}
        self.defaults=default
        self.geometry_reject=set()
        if concrete(ref):
            c=ref['concreteConditions']
            for opt in ref['designCatalogues']['G3']:
                model=resize(ref['primaryTemplate'],{**default,'G3':opt['id']},'primary',ref['designGroups'],[])
                spans=clear_spans(model);sections={s['id']:s for s in model['sections']};ns={n['id']:n for n in model['nodes']}
                if any(concrete_dimensions(e,sections[e['section']],math.dist([ns[e['nodes'][0]][k] for k in 'xyz'],[ns[e['nodes'][1]][k] for k in 'xyz']),
                                          c['seismicGrade'],c['storeys'],spans.get(e['id']))>1+1e-9 for e in model['elements'] if next(m for m in model['materials'] if m['id']==e['material'])['type']=='concrete'):
                    self.geometry_reject.add(opt['id'])
        original=design_a(ref,default,resize,assemble_only=True)
        self.rigid=ref['integration']=='rigid';self.mapping=None
        if self.rigid:
            base,self.mapping=combine_rigid(original['primary'],original['upper'],ref['interface'])
            for cid in ref['primitiveCases']:
                if cid not in {c['id'] for c in base['load_cases']}:base['load_cases'].append(dict(id=cid,type='other',loads=[]))
            # Preserve per-role gravity prefix during compiler extraction by
            # extracting nongravity from the two standalone models first.
            def assembled(choice):
                models=design_a(ref,choice,resize,assemble_only=True)
                joined,mapping=combine_rigid(models['primary'],models['upper'],ref['interface'])
                for cid in ref['primitiveCases']:
                    if cid not in {c['id'] for c in joined['load_cases']}:joined['load_cases'].append(dict(id=cid,type='other',loads=[]))
                for role,label in (('primary','P'),('upper','U')):
                    for case in models[role]['load_cases']:
                        for load in case['loads']:
                            row=deepcopy(load);row.pop('id');row.pop('reference_frame',None)
                            for key,field in (('node','nodes'),('element','elements')):
                                if key in row:row[key]=mapping[label][field][row[key]]
                            add_load(joined,case['id'],**row)
                return joined
            base=assembled(default)
            membership={('U-' if group['model']=='upper' else 'P-')+eid:group['id'] for group in ref['designGroups'] for eid in group['members']}
            compiled=Model(base,membership)
            # combine_rigid loads are primary D followed by upper D, exactly
            # the same per-element gravity prefix as Model's element order.
            self.models={'combined':compiled};self.options={'combined':{}}
            for g in GROUPS:
                values=[compiled.option(assembled({**default,g:opt['id']}),g) for opt in ref['designCatalogues'][g]]
                self.options['combined'][g]=tuple(np.stack([x[j] for x in values]) for j in range(4))
        else:
            self.models={};self.options={}
            for role in ('primary','upper'):
                groups=[g for g in ref['designGroups'] if g['model']==role]
                membership={eid:g['id'] for g in groups for eid in g['members']}
                model=Model(original[role],membership);self.models[role]=model;self.options[role]={}
                for group in groups:
                    g=group['id'];values=[]
                    for opt in ref['designCatalogues'][g]:
                        chosen=resize(ref[role+'Template'],{**default,g:opt['id']},role,ref['designGroups'],[])
                        values.append(model.option(chosen,g))
                    self.options[role][g]=tuple(np.stack([x[j] for x in values]) for j in range(4))
        combos=ref['primaryTemplate']['load_combinations']
        self.selections=[c['id'] for c in combos]
        self.factors=np.array([[c['factors'].get(cid,0.) for c in combos] for cid in ref['primitiveCases']])
        # In one-way transfer the primary stiffness depends only on G3. Factor
        # its 64 matrices once; no load, response or design is omitted.
        self.primary_inverses=None
        self.primary_base=None
        if not self.rigid:
            model=self.models['primary'];free=model.free
            matrices=self.options['primary']['G3'][0][:,free[:,None],free]
            self.primary_inverses=np.linalg.solve(matrices,np.broadcast_to(np.eye(len(free)),matrices.shape))
            # The four upper bearings apply only horizontal and vertical
            # forces. Superpose those eight influence columns on the complete
            # primary gravity/external-load response, rather than multiplying
            # a dense inverse by hundreds of identically zero force entries.
            forces=np.broadcast_to(model.external,(len(matrices),*model.external.shape)).copy()
            for group,(_,loads,_,_) in self.options['primary'].items():
                assert group=='G3'
                forces+=loads
            self.primary_base=self.primary_inverses@forces[:,free]
            self.transfer_dofs=sorted({model.idx[link['primaryJoint']]+model.dofs.index(d)
                for link in ref['interface'] for d in (0,2)} & set(free))
            positions=[list(free).index(d) for d in self.transfer_dofs]
            self.primary_influence=self.primary_inverses[:,:,positions]

    def solve(self,role,picks,extra=None):
        model=self.models[role];n=len(picks)
        if role=='primary' and self.primary_inverses is not None:
            indices=[self.indices['G3'][p['G3']] for p in picks];free=model.free
            U=np.zeros((n,*model.external.shape));U[:,free]=self.primary_base[indices]
            if extra is not None:
                active=np.flatnonzero(np.any(extra!=0,axis=(0,2)))
                assert set(active)<=set(self.transfer_dofs)|set(range(model.size))-set(free)
                U[:,free]+=self.primary_influence[indices]@extra[:,self.transfer_dofs]
            if not hasattr(self,'last_solutions'):self.last_solutions={}
            self.last_solutions[role]=U
            return U,None
        K=np.zeros((n,model.size,model.size));F=np.broadcast_to(model.external,(n,*model.external.shape)).copy()
        for group,(ks,fs,_,_) in self.options[role].items():
            indices=[self.indices[group][p[group]] for p in picks]
            K+=ks[indices];F+=fs[indices]
        if extra is not None:F+=extra
        U=np.zeros_like(F);free=model.free
        reduced=K[:,free[:,None],free]
        if role=='primary' and self.primary_inverses is not None:
            indices=[self.indices['G3'][p['G3']] for p in picks]
            U[:,free]=self.primary_inverses[indices]@F[:,free]
        else:U[:,free]=np.linalg.solve(reduced,F[:,free])
        if not hasattr(self,'last_solutions'):self.last_solutions={}
        self.last_solutions[role]=U
        return U,K@U-F

    def end_actions(self,role,picks,solution_indices=None):
        model=self.models[role];U=self.last_solutions[role];n=len(picks)
        if solution_indices is not None:U=U[solution_indices]
        operators=np.zeros((n,len(model.eids),12,2*model.ndof))
        forces=np.broadcast_to(model.local_external,(n,*model.local_external.shape)).copy()
        for group,(_,_,ops,gravity) in self.options[role].items():
            indices=[self.indices[group][p[group]] for p in picks]
            operators+=ops[indices];forces+=gravity[indices]
        dofs=np.stack([model.data[eid][4] for eid in model.eids])
        actions=(operators@U[:,dofs]-forces)@self.factors
        return actions

    def end_reject(self,picks,roles=None,solution_indices=None):
        """Necessary resistance checks at real original member ends only."""
        rejected=np.zeros(len(picks),dtype=bool)
        selections=[i for i,c in enumerate(self.ref['codeValues']['combinationRecords']) if c['limitState']=='ULS']
        for role,model in self.models.items():
            if roles is not None and role not in roles:continue
            actions=self.end_actions(role,picks,solution_indices)[...,selections]
            for ei,eid in enumerate(model.eids):
                e,L,_,_,_=model.data[eid];group=model.membership[eid]
                opts=[self.ref['designCatalogues'][group][self.indices[group][p[group]]] for p in picks]
                end=actions[:,ei]
                Ni,Nj=-end[:,0],end[:,6];mx_i,mx_j=-end[:,4],end[:,10];my_i,my_j=-end[:,5],end[:,11]
                N=np.maximum(0.,np.maximum(-Ni,-Nj));mx=np.maximum(np.abs(mx_i),np.abs(mx_j));my=np.maximum(np.abs(my_i),np.abs(my_j))
                if next(m for m in model.model['materials'] if m['id']==e['material'])['type']=='concrete':
                    seismic=[j for j,i in enumerate(selections) if self.selections[i].startswith('U-E')]
                    N=N[:,seismic];mx_i=mx_i[:,seismic];mx_j=mx_j[:,seismic];end=end[...,seismic]
                    sid=e['section'].removeprefix('P-')
                    A=np.array([o['sections'][sid]['properties']['A'] for o in opts])[:,None]
                    H=np.array([o['sections'][sid]['shape']['H']/1000 for o in opts])[:,None]
                    c=self.ref['concreteConditions'];h0=H-c['effectiveCoverMM']/1000
                    if e['type']=='column':
                        vi,vj=end[:,2],-end[:,8]
                        li=np.divide(np.abs(mx_i),np.abs(vi)*h0,out=np.full_like(mx_i,np.inf),where=np.abs(vi)>1e-9)
                        lj=np.divide(np.abs(mx_j),np.abs(vj)*h0,out=np.full_like(mx_j,np.inf),where=np.abs(vj)>1e-9)
                        lam=np.maximum(li,lj)
                        lim={1:.65,2:.75,3:.85,4:.90}[c['seismicGrade']]-.05*(lam<=2.)
                        rejected|=np.any(N/(A*14.3*1000)/lim>1+1e-7,axis=1)
                        rejected|=np.any(lam<2.-1e-7,axis=1)
                    continue
                if opts[0]['material']=='mixed':
                    sid=e['section'].removeprefix('P-')
                    opts=[dict(**o['sections'][sid],firstMomentM3=h_section(*(o['sections'][sid]['shape'][k] for k in ('H','B','tw','tf','r')))['firstMomentM3']) for o in opts]
                A=np.array([o['properties']['A'] for o in opts])[:,None]
                Iy=np.array([o['properties']['Iy'] for o in opts])[:,None]
                Iz=np.array([o['properties']['Iz'] for o in opts])[:,None]
                H,B,tw,tf,r=[np.array([o['shape'][k] for o in opts])[:,None] for k in ('H','B','tw','tf','r')]
                Wx=2*Iy/(H/1000);Wy=2*Iz/(B/1000)
                f=np.where(np.maximum(tw,tf)<=16.,215.,205.);fv=np.where(tw<=16.,125.,120.);fv_flange=np.where(tf<=16.,125.,120.)
                lamx=L/np.sqrt(Iy/A);lamy=L/np.sqrt(Iz/A)
                if np.any(np.maximum(tw,tf) > 40.):
                    raise ValueError('Q235 thickness outside the verified issued-catalogue yield-strength domain')
                fy=np.where(np.maximum(tw,tf)<=16.,235.,225.)
                wide=B/H>.8
                px=np.where(wide,phi_array(lamx,'b',fy),phi_array(lamx,'a',fy))
                py=np.where(wide,phi_array(lamy,'c',fy),phi_array(lamy,'b',fy))
                raw=4320/lamy**2*(A*1e6*H/(Wx*1e9))*np.sqrt(1+(lamy*tf/(4.4*H))**2)
                pb=np.where(raw>.6,np.minimum(1.,1.07-.282/raw),raw)
                dx=1-.8*N/(math.pi**2*206000*1000*A/(1.1*lamx**2))
                dy=1-.8*N/(math.pi**2*206000*1000*A/(1.1*lamy**2))
                axial=e['type'] in ('truss','brace')
                if axial:
                    strength=np.maximum(np.abs(Ni),np.abs(Nj))/(A*f*1000)
                    stability=N/(np.minimum(px,py)*A*f*1000)
                    lam=np.minimum(100.,np.maximum(30.,np.maximum(lamx,lamy)))
                    local=np.maximum((H-2*tf-2*r)/tw/(25+.5*lam),(B-tw)/(2*tf)/(10+.1*lam))
                    rejected|=np.any((N>0)&(local>1+1e-7),axis=1)
                else:
                    strength=np.maximum(np.abs(Ni)/A+np.abs(mx_i)/Wx+np.abs(my_i)/Wy,
                                        np.abs(Nj)/A+np.abs(mx_j)/Wx+np.abs(my_j)/Wy)/(f*1000)
                    stability=np.maximum(N/(px*A*f*1000)+mx/(Wx*np.maximum(dx,1e-30)*f*1000)+my/(Wy*f*1000),
                                         N/(py*A*f*1000)+mx/(pb*Wx*f*1000)+my/(Wy*np.maximum(dy,1e-30)*f*1000))
                    rejected|=np.any((dx<=0)|(dy<=0),axis=1)
                    for axial_force,m2,m3 in ((Ni,mx_i,my_i),(Nj,mx_j,my_j)):
                        normal=np.maximum(0.,-axial_force)/A/1000+np.abs(m3)*tw/2000/Iz/1000
                        bending=np.abs(m2)*(H/2-tf-r)/1000/Iy/1000
                        alpha=np.divide(2*bending,normal+bending,out=np.full_like(bending,2.),where=normal+bending>1e-12)
                        rejected|=np.any(((H-2*tf-2*r)/tw>45+25*alpha**1.66+1e-7)|((B-tw)/(2*tf)>15+1e-7),axis=1)
                    first=np.array([o['firstMomentM3'] for o in opts])[:,None]
                    v3=np.maximum(np.abs(end[:,2]),np.abs(end[:,8]));v2=np.maximum(np.abs(end[:,1]),np.abs(end[:,7]))
                    shear=np.maximum(v3*first/(Iy*tw/1000)/1000/fv,v2*(tf*B*B/4/1e9)/(Iz*2*tf/1000)/1000/fv_flange)
                    rejected|=np.any(shear>1+1e-7,axis=1)
                rejected|=np.any((strength>1+1e-7)|(stability>1+1e-7),axis=1)
        return rejected

    def nodal(self,picks):
        if self.rigid:
            solved,_=self.solve('combined',picks);compiled=self.models['combined']
            values={role:{nid:solved[:,compiled.idx[self.mapping[label]['nodes'][nid]]:compiled.idx[self.mapping[label]['nodes'][nid]]+compiled.ndof]@self.factors
                          for nid in (n['id'] for n in self.ref[role+'Template']['nodes'])}
                    for role,label in (('primary','P'),('upper','U'))}
        else:
            u,reactions=self.solve('upper',picks);upper=self.models['upper'];primary=self.models['primary']
            force=np.zeros((len(picks),primary.size,len(self.ref['primitiveCases'])))
            for link in self.ref['interface']:
                i,j=primary.idx[link['primaryJoint']],upper.idx[link['upperSupport']]
                force[:,i+primary.dofs.index(0)]-=reactions[:,j+upper.dofs.index(0)]
                force[:,i+primary.dofs.index(2)]-=reactions[:,j+upper.dofs.index(2)]
            p,_=self.solve('primary',picks,force)
            values={role:{nid:solved[:,compiled.idx[nid]:compiled.idx[nid]+compiled.ndof]@self.factors for nid in compiled.ids}
                    for role,solved,compiled in (('primary',p,primary),('upper',u,upper))}
        return values

    def constraints(self,picks,upper_only=False):
        if upper_only:
            assert not self.rigid,'Rigid interfaces cannot use an independent upper bound'
            solved,_=self.solve('upper',picks);model=self.models['upper']
            values={'upper':{nid:solved[:,model.idx[nid]:model.idx[nid]+model.ndof]@self.factors for nid in model.ids}}
        else:values=self.nodal(picks)
        results={}
        for key,spec in self.ref['metricSpecifications'].items():
            if upper_only and spec['role']!='upper':continue
            role=spec['role'];nodes={n['id']:n for n in self.ref[role+'Template']['nodes']}
            selected=[self.selections.index(s) for s in spec['selectionIds']];rows=[]
            dofs=self.models['combined' if self.rigid else role].dofs
            get=lambda n,c:values[role][n][:,dofs.index(c),selected]
            if spec['kind']=='relative-deflection':
                for span in spec['spans']:
                    a,b=[nodes[n] for n in span['ends']]
                    L=math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])
                    for nid in span['points']:
                        t=sum((nodes[nid][k]-a[k])*(b[k]-a[k]) for k in 'xyz')/L**2
                        rows.append((get(nid,2)-(1-t)*get(a['id'],2)-t*get(b['id'],2))/L)
            elif spec['kind']=='interstory-drift':
                for pair in spec['pairs']:
                    a,b=[nodes[n] for n in pair['ends']]
                    delta=(get(b['id'],0)-get(a['id'],0))**2
                    if 1 in dofs:delta+=(get(b['id'],1)-get(a['id'],1))**2
                    rows.append(np.sqrt(delta)/(b['z']-a['z']))
            elif spec['kind']=='reference-displacement':
                a,b=[nodes[n] for n in spec['referenceNodes']];c=0 if spec['component']=='lateral' else 2
                for nid in spec['nodes']:
                    t=(nodes[nid]['x']-a['x'])/(b['x']-a['x']) if b['x']!=a['x'] else 0.
                    delta=get(nid,c)-(1-t)*get(a['id'],c)-t*get(b['id'],c)
                    if spec['component']=='lateral' and 1 in dofs:
                        delta=np.hypot(delta,get(nid,1)-(1-t)*get(a['id'],1)-t*get(b['id'],1))
                    rows.append(delta/spec['referenceLengthM'])
            else:raise ValueError('Unqualified nodal sieve metric')
            results[key]=np.max(np.abs(np.stack(rows)),axis=(0,2))
        return results

    def upper_reject(self,picks):
        """One-way upper infeasibility rejects every G3 in that disjoint list."""
        values=self.constraints(picks,upper_only=True)
        constraints=[c for c in self.ref['constraints'] if c['id'] in values]
        rejected=np.logical_or.reduce([values[c['id']]>c['absoluteLimit']*(1+1e-7)+1e-12 for c in constraints])
        return rejected|self.end_reject(picks,roles=('upper',))

    def reject(self,picks):
        rejected=np.array([p['G3'] in self.geometry_reject for p in picks]);active=np.flatnonzero(~rejected)
        if len(active):
            chosen=[picks[i] for i in active]
            values=self.constraints(chosen)
            rejected[active]=np.logical_or.reduce([values[c['id']]>c['absoluteLimit']*(1+1e-7)+1e-12 for c in self.ref['constraints']])
            survivors=np.flatnonzero(~rejected[active])
            if len(survivors):
                rejected[active[survivors]]|=self.end_reject([chosen[i] for i in survivors],solution_indices=survivors)
        return rejected
