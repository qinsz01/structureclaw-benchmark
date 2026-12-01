"""DORMANT exact-rational postprocessing of protected native raw fields.
No structural kernel, NumPy, grader or SDK import; JSON input is emitted only by
our private CJS current-job capability. Standalone fixture use is math-only.
Raw wrench convention: GLOBAL node-on-member elastic end resisting actions.
Never accepts normalized cut/sample polynomials in place of raw native fields.
"""
import json,math,sys
from fractions import Fraction as F

def q(v):
    if isinstance(v,F):return v  # internal exact algebra, JSON never supplies this type
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError('NONFINITE_NATIVE_NUMBER')
    return F(v)
def trim(p):
    p=list(p)
    while len(p)>1 and p[-1]==0:p.pop()
    return p or [F(0)]
def add(a,b):return trim([(a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))])
def scale(p,c):return trim([x*c for x in p])
def integ(p,c=F(0)):return [c]+[v/F(i+1) for i,v in enumerate(p)]
def deriv(p):return trim([i*p[i] for i in range(1,len(p))])
def at(p,x):
    v=F(0)
    for c in reversed(p):v=v*x+c
    return v
def divmodp(a,b):
    a=trim(a);b=trim(b);assert b!=[0];out=[F(0)]*max(1,(len(a)-len(b)+1))
    while a!=[0] and len(a)>=len(b):
        j=len(a)-len(b);c=a[-1]/b[-1];out[j]+=c
        a=add(a,[F(0)]*j+scale(b,-c))
    return trim(out),a
def gcd(a,b):
    while trim(b)!=[0]:a,b=b,divmodp(a,b)[1]
    return scale(a,1/a[-1])
def sturm(p):
    seq=[p,deriv(p)]
    while seq[-1]!=[0]:
        r=divmodp(seq[-2],seq[-1])[1]
        if r==[0]:break
        seq.append(scale(r,-1))
    return seq
def variations(seq,x):
    s=[1 if at(p,x)>0 else -1 for p in seq if at(p,x)!=0]
    return sum(a!=b for a,b in zip(s,s[1:]))
def roots(p,lo,hi):
    """All distinct real open-interval roots, exact Sturm counts and brackets.
    No small-leading-coefficient truncation, complex-root tolerance or mesh.
    """
    p=trim(p)
    if len(p)<2:return []
    p=divmodp(p,gcd(p,deriv(p)))[0]
    for x in (lo,hi):
        if at(p,x)==0:p=divmodp(p,[-x,F(1)])[0]
    if len(p)<2:return []
    seq=sturm(p);todo=[(lo,hi,variations(seq,lo)-variations(seq,hi))];out=[]
    while todo:
        a,b,n=todo.pop()
        if n==0:continue
        if n==1 and b-a<=F(1,2**44):out.append((a,b));continue
        m=(a+b)/2
        if at(p,m)==0:return sorted([(m,m)]+roots(divmodp(p,[-m,F(1)])[0],lo,hi))
        left=variations(seq,a)-variations(seq,m);right=variations(seq,m)-variations(seq,b)
        assert left+right==n and left>=0 and right>=0
        todo.extend([(a,m,left),(m,b,right)])
    return sorted(out)
def compose_affine(p,a,b):
    out=[F(0)]
    for i,c in enumerate(p):
        term=[c*F(math.comb(i,j))*a**(i-j)*b**j for j in range(i+1)]
        out=add(out,term)
    return out
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def close(a,b,kind):
    absolute={'m':F(1,10**9),'rad':F(1,10**9),'force':F(1,10**7),'moment':F(1,10**7)}[kind]
    allowed=absolute+F(1,10**7)*max(abs(a),abs(b))
    if abs(a-b)>allowed:raise ValueError('NATIVE_CLOSURE_'+kind+': '+str((float(a),float(b),float(allowed))))
    return dict(kind=kind,actual=float(a),expected=float(b),residual=float(a-b),allowed=float(allowed))
def interval_at(p,lo,hi):
    # Exact rational Horner enclosure on a root bracket, not a sampled bound.
    a=b=F(0)
    for c in reversed(p):
        products=[a*lo,a*hi,b*lo,b*hi]
        a=min(products)+c;b=max(products)+c
    return a,b
def reverse_for_known_anchor(s):
    # Keep raw global wrench and DOF semantics. Flip one transverse axis with
    # axial direction to keep a right-handed local frame; no joint value filled.
    L=q(s['lengthM']);r=dict(s)
    r['axes']=[[-v for v in s['axes'][0]],list(s['axes'][1]),[-v for v in s['axes'][2]]]
    for a,b in [('iGlobalSixDOF','jGlobalSixDOF'),('iGlobalRawWrench','jGlobalRawWrench'),('iGlobalRYUnavailable','jGlobalRYUnavailable')]:r[a],r[b]=s[b],s[a]
    r['distributed']=[dict(lo=L-q(d['hi']),hi=L-q(d['lo']),q0Global=d['q1Global'],q1Global=d['q0Global']) for d in s['distributed']]
    r['points']=[dict(d,x=L-q(d['x'])) for d in s['points']]
    return r

def native_rotations(values,axes):
    out=[]
    for axis in axes:
        missing=any(c!=0 and values[i] is None for i,c in enumerate(axis))
        out.append(None if missing else sum(c*values[i] for i,c in enumerate(axis) if c!=0))
    return out

def recover_segment(s):
    reverse=bool(s.get('iGlobalRYUnavailable'));s=reverse_for_known_anchor(s) if reverse else s
    assert not s.get('iGlobalRYUnavailable'),'KNOWN_NATIVE_ANCHOR_ROTATION_REQUIRED'
    axes=[[q(x) for x in r] for r in s['axes']];L=q(s['lengthM']);assert L>0
    E,A,Iy,Iz,G,J=[q(s[k]) for k in ['EKNPerM2','AM2','IyM4','IzM4','GKNPerM2','JM4']];assert min(E,A,Iy,Iz,G,J)>0
    ui=[q(v) for v in s['iGlobalSixDOF']];uj=[None if v is None else q(v) for v in s['jGlobalSixDOF']]
    assert all(v is not None for v in uj[:3])
    assert all(v is not None or (i==4 and s.get('jGlobalRYUnavailable')) for i,v in enumerate(uj))
    pi,pj=[[q(v) for v in s[k]] for k in ['iGlobalRawWrench','jGlobalRawWrench']]
    assert all(len(v)==6 for v in (ui,uj,pi,pj))
    # Transform actual global raw wrenches once. No normalized-cut sign table.
    pif=[dot(a,pi[:3]) for a in axes];pim=[dot(a,pi[3:]) for a in axes]
    pjf=[dot(a,pj[:3]) for a in axes];pjm=[dot(a,pj[3:]) for a in axes]
    vi=[dot(a,ui[:3]) for a in axes];vj=[dot(a,uj[:3]) for a in axes]
    ri=[dot(a,ui[3:]) for a in axes];rj=native_rotations(uj[3:],axes)
    ds=[];ps=[];knots={F(0),L}
    for d in s['distributed']:
        lo,hi=q(d['lo']),q(d['hi']);assert 0<=lo<hi<=L
        q0,q1=[[dot(a,[q(v) for v in d[k]]) for a in axes] for k in ['q0Global','q1Global']]
        ds.append((lo,hi,q0,q1));knots.update((lo,hi))
    for d in s['points']:
        x=q(d['x']);assert 0<x<L
        force,moment=[[dot(a,[q(v) for v in d[k]]) for a in axes] for k in ['forceGlobal','momentGlobal']]
        ps.append((x,force,moment));knots.add(x)
    force=[-x for x in pif];moment=[-x for x in pim]
    disp=list(vi);rot=list(ri);curves=[];audit=[];previous=None
    force_integral=[F(0)]*3;moment_about_i=[F(0)]*3
    for lo,hi in zip(sorted(knots),sorted(knots)[1:]):
        if lo:
            for x,p,m in ps:
                if x==lo:
                    force=[a-b for a,b in zip(force,p)];moment=[a-b for a,b in zip(moment,m)]
        load=[[F(0)] for _ in range(3)]
        for a,b,qa,qb in ds:
            if a< (lo+hi)/2 <b:
                for j in range(3):load[j]=add(load[j],[qa[j]+(qb[j]-qa[j])*(lo-a)/(b-a),(qb[j]-qa[j])/(b-a)])
        f=[add([force[j]],scale(integ(load[j]),-1)) for j in range(3)]
        # M'= -e1 x C_F: My'=Fz, Mz'=-Fy.
        m=[[moment[0]],add([moment[1]],integ(f[2])),add([moment[2]],scale(integ(f[1]),-1))]
        u=integ(scale(f[0],1/(E*A)),disp[0])
        v=add([disp[1],rot[2]],integ(integ(scale(m[2],1/(E*Iz)))))
        w=add([disp[2],-rot[1]],integ(integ(scale(m[1],-1/(E*Iy)))))
        components=[u,v,w];uz=[F(0)]
        for j in range(3):uz=add(uz,scale(components[j],axes[j][2]))
        if previous is not None:
            for j in range(3):audit.append(close(components[j][0],previous[j],'m'))
        h=hi-lo;disp=[at(v,h) for v in components];rot[2]=at(deriv(v),h);rot[1]=-at(deriv(w),h)
        # Actual Saint-Venant torsion is uncoupled from centroid UZ in the
        # fixed EB builder. Integrate its measured torque/GJ and validate Rx;
        # never classify arithmetic noise through exact-zero tests.
        twist=integ(scale(m[0],1/(G*J)),rot[0]);rot[0]=at(twist,h)
        force=[at(v,h) for v in f];moment=[at(v,h) for v in m]
        curves.append(dict(lo=lo,hi=hi,uz=uz));previous=disp[:]
    for a,b in zip(force,pjf):audit.append(close(a,b,'force'))
    for a,b in zip(moment,pjm):audit.append(close(a,b,'moment'))
    for a,b in zip(disp,vj):audit.append(close(a,b,'m'))
    for j in (0,1,2):
        if rj[j] is None:
            assert s.get('jGlobalRYUnavailable') and j in (1,2)
            audit.append(close(pjm[j],F(0),'moment'))
            audit.append(dict(kind='approved-terminal-release-beam-end-rotation',nativeJointRYUnavailable=True,recoveredBeamEndRotationRad=float(rot[j]),nativeRotationWasNotFilled=True))
        else:audit.append(close(rot[j],rj[j],'rad'))
    # All12 raw endpoint wrench scalars are retained for independent replay;
    # six propagated terminal equalities test whole-member equilibrium.
    if reverse:
        curves=[dict(lo=L-c['hi'],hi=L-c['lo'],uz=compose_affine(c['uz'],c['hi']-c['lo'],F(-1))) for c in reversed(curves)]
    return curves,audit

def recover_primitive(p):
    a=q(p['actualSpanLengthM']);assert a>0
    segments=sorted(p['segments'],key=lambda s:min(q(s['rootCoordinateI']),q(s['rootCoordinateJ'])))
    out=[];audit=[];last=F(0);last_endpoint=None
    for s in segments:
        xi,xj=q(s['rootCoordinateI']),q(s['rootCoordinateJ']);lo,hi=min(xi,xj),max(xi,xj)
        close(lo,last,'m');close(hi-lo,q(s['lengthM']),'m')
        curves,checks=recover_segment(s);audit+=checks
        # Current segment endpoints are real native DOFs; original root is
        # physical, independent of element i/j order.
        near=s['iGlobalSixDOF'] if xi<xj else s['jGlobalSixDOF'];far=s['jGlobalSixDOF'] if xi<xj else s['iGlobalSixDOF']
        if last_endpoint is not None:
            for j,(v,w) in enumerate(zip(near,last_endpoint)):audit.append(close(q(v),q(w),'m' if j<3 else 'rad'))
        for c in curves:
            if xi<xj:out.append(dict(lo=xi+c['lo'],hi=xi+c['hi'],poly=c['uz']))
            else:
                # local t = xj + L - x; coefficients are converted at the
                # ascending original-root coordinate interval's own origin.
                orig_lo=xi-c['hi'];orig_hi=xi-c['lo']
                out.append(dict(lo=orig_lo,hi=orig_hi,poly=compose_affine(c['uz'],c['hi']-c['lo'],F(-1))))
        last=hi;last_endpoint=far
    audit.append(close(last,a,'m'));out.sort(key=lambda c:c['lo'])
    root_uz=q(p['rootGlobalSixDOF'][2]);audit.append(close(at(out[0]['poly'],0),root_uz,'m'))
    # Native cross-segment wrench jump checks are supplied in root-oriented
    # global vectors by the protected view; they include point/nodal actions.
    for link in p['interfaces']:
        for j,(v,w) in enumerate(zip(link['sumRawGlobalEndWrenches'],link['externalGlobalWrench'])):audit.append(close(q(v),q(w),'force' if j<3 else 'moment'))
    return out,root_uz,a,audit

def main(payload):
    assert payload['kind']=='protected-current-native-rootuz-input-v1'
    assert payload['rawWrenchQuantity']=='elastic-element-end-resisting-actions'
    assert payload['datum']=='same-combination-root-uz-retain-root-rotation'
    assert payload['referenceLengthFactor']==2
    originals={};audit=[]
    for p in payload['primitives']:
        assert p['id'] not in originals
        originals[p['id']]=recover_primitive(p);audit+=originals[p['id']][3]
    rows=[];total=0
    for selection in payload['selections']:
        active=[(originals[k],q(f)) for k,f in selection['factors'].items() if q(f)!=0]
        assert active
        length=active[0][0][2]
        for (pieces,r,a,checks),factor in active:close(a,length,'m')
        knots=sorted({x for (pieces,r,a,checks),factor in active for c in pieces for x in (c['lo'],c['hi'])})
        root=sum(r*factor for (pieces,r,a,checks),factor in active);candidates=[];field_pieces=[]
        for lo,hi in zip(knots,knots[1:]):
            poly=[-root]
            for (pieces,r,a,checks),factor in active:
                matches=[c for c in pieces if c['lo']< (lo+hi)/2 <c['hi']];assert len(matches)==1
                c=matches[0];poly=add(poly,scale(compose_affine(c['poly'],lo-c['lo'],F(1)),factor))
            assert len(poly)<=6,'UNREVIEWED_NATIVE_POLYNOMIAL_DEGREE'
            field_pieces.append(dict(loM=float(lo),hiM=float(hi),relativeDeflectionCoefficientsM=[float(v) for v in poly],exactBinaryInputDerivedRationals=[str(v) for v in poly]))
            rs=roots(deriv(poly),F(0),hi-lo)
            for x,y in [(F(0),F(0)),(hi-lo,hi-lo),*rs]:
                t=(x+y)/2;value=at(poly,t);total+=1
                if total>384:raise ValueError('NATIVE_METRIC_CANDIDATE_CAP')
                lower,upper=interval_at(poly,x,y)
                abs_lower=F(0) if lower<=0<=upper else min(abs(lower),abs(upper));abs_upper=max(abs(lower),abs(upper))
                candidates.append(dict(positionM=float(lo+t),relativeDeflectionM=float(value),rootBracketM=[str(lo+x),str(lo+y)],relativeDeflectionRationalEnclosureM=[str(lower),str(upper)],absoluteLowerM=float(abs_lower),absoluteUpperM=float(abs_upper),isInteriorRoot=0<x<=y<hi-lo))
        best=max(candidates,key=lambda c:abs(c['relativeDeflectionM']));reference=2*q(payload['issuedSpanLengthM']);denominator=500 if selection['id']=='S-Qonly' else 400
        rows.append(dict(selection=selection,referenceLengthM=float(reference),limitM=float(reference/denominator),maximum=best,utilization=abs(best['relativeDeflectionM'])/float(reference/denominator),candidateCount=len(candidates),candidates=candidates,fieldPieces=field_pieces,actualSpanLengthM=float(length),maximumAbsoluteDeflectionLowerM=max(c['absoluteLowerM'] for c in candidates),maximumAbsoluteDeflectionUpperM=max(c['absoluteUpperM'] for c in candidates)))
    return dict(kind='native-rootuz-pure-algebra-result-not-whole-case-qualification',rows=rows,closureAudit=audit,metricCandidates=total,structuralSolves=0)
if __name__=='__main__':json.dump(main(json.load(sys.stdin)),sys.stdout,allow_nan=False,ensure_ascii=False,separators=(',',':'));sys.stdout.write('\n')
