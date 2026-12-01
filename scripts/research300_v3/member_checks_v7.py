"""Elastic H-section and gross-concrete checks for the declared probe scope.

The reference uses equilibrium polynomials between distributed-load knots,
including stress and moment stationary points. No candidate/native solver is
imported. All dimensional quantities below are SI, forces kN, stresses MPa.
"""
import math
import numpy as np
from numpy.polynomial import Polynomial as Poly
from .norms_v7 import phi_table_value
from .sections_v6 import h_section
from .floor_loads_v5 import independent_model
from .support import legacy_refs

KERNEL=legacy_refs.static_ref
COMPONENTS=('N','V2','V3','T','M2','M3')
REJECT=1e12


def roots(poly,lo,hi):
    return [float(x.real) for x in poly.trim(1e-12).roots()
            if abs(x.imag)<1e-8 and lo+1e-10<x.real<hi-1e-10]


def member_cuts(model,element,read,factors,profile=None):
    """Exact stationary points of every elastic extreme-fiber stress."""
    ns={n['id']:n for n in model['nodes']}
    a,b=[np.array([ns[n][k] for k in 'xyz']) for n in element['nodes']]
    L=float(np.linalg.norm(b-a))
    def loc(x,side):return dict(kind='member',id=element['id'],positionM=x,side=side)
    start=np.array([read(loc(0.,'right'),c) for c in COMPONENTS])
    if element['type'] in ('truss','brace'):
        return [dict(positionM=x,side=side,actions=start.tolist()) for x,side in ((0.,'right'),(L,'left'))]
    R=KERNEL.axes(model,element,a,b)
    pieces=[];knots={0.,L}
    for case in model['load_cases']:
        factor=factors.get(case['id'],0.)
        if not factor:continue
        for load in case['loads']:
            if load.get('element')!=element['id']:continue
            if load['type']!='distributed':raise ValueError('Only issued distributed member loads are supported')
            for lo,hi,q0,q1 in KERNEL._load_pieces(load,L):
                if load.get('reference_frame','global')=='global':q0,q1=R@q0,R@q1
                pieces.append((lo,hi,factor*q0,factor*q1));knots.update((lo,hi))
    section=next(s for s in model['sections'] if s['id']==element['section'])
    p=section['properties'];shape=section['shape']
    wz=2*p['Iy']/(shape['H']/1000);wy=2*p['Iz']/(shape['B']/1000)
    current=[Poly([x]) for x in start];out=[]
    for lo,hi in zip(sorted(knots),sorted(knots)[1:]):
        q=[Poly([0.]) for _ in range(3)]
        for x0,x1,q0,q1 in pieces:
            if x0<(lo+hi)/2<x1:
                for j in range(3):q[j]+=Poly([q0[j]+(q1[j]-q0[j])*(lo-x0)/(x1-x0),(q1[j]-q0[j])/(x1-x0)])
        N=current[0]-q[0].integ()
        V2=current[1]+q[1].integ();V3=current[2]+q[2].integ()
        M2=current[4]-V3.integ();M3=current[5]+V2.integ()
        polynomials=[N,V2,V3,current[3],M2,M3]
        if profile is not None:
            material=next(m for m in model['materials'] if m['id']==element['material'])
            E=material['E']*1000
            curvature=R[0,2]*N.deriv()/(E*p['A'])+R[1,2]*M3/(E*p['Iz'])-R[2,2]*M2/(E*p['Iy'])
            profile.append((lo,hi,curvature))
        points={0.,hi-lo}
        for polynomial in (N,V2,V3,M2,M3):points.update(roots(polynomial.deriv(),0.,hi-lo))
        for s1 in (-1,1):
            for s2 in (-1,1):
                sigma=N/p['A']+s1*M2/wz+s2*M3/wy
                points.update(roots(sigma.deriv(),0.,hi-lo))
                if element['type'] not in ('truss','brace') and 'tw' in shape:
                    # Conservative section envelope for 6.1.5: combine the
                    # extreme-fiber normal stress and maximum elastic shears.
                    H,B,tw,tf,r=(shape[k] for k in ('H','B','tw','tf','r'))
                    q3=h_section(H,B,tw,tf,r)['firstMomentM3']
                    tau3=V3*q3/(p['Iy']*tw/1000)
                    tau2=V2*(tf*B*B/4/1e9)/(p['Iz']*2*tf/1000)
                    equivalent=sigma*sigma+3*(tau2*tau2+tau3*tau3)
                    points.update(roots(equivalent.deriv(),0.,hi-lo))
                    tau_t=abs(current[3](0.))*max(shape['tw'],shape['tf'])/1000/p['J']
                    if tau_t:
                        for a2 in (-1,1):
                            for a3 in (-1,1):
                                combined=sigma*sigma+3*((tau2+a2*tau_t)**2+(tau3+a3*tau_t)**2)
                                points.update(roots(combined.deriv(),0.,hi-lo))
                        points.update(roots(tau2,0.,hi-lo));points.update(roots(tau3,0.,hi-lo))
        for x in sorted(points):
            position=lo+x
            out.append(dict(positionM=position,side='left' if position==L else 'right',
                            actions=[float(v(x)) for v in polynomials]))
        current=[Poly([float(v(hi-lo))]) for v in polynomials]
    end=np.array([read(loc(L,'left'),c) for c in COMPONENTS])
    if not np.allclose(current_values:=[p(0.) for p in current],end,rtol=1e-7,atol=1e-7):
        raise ValueError(f'Member equilibrium recovery mismatch {element["id"]}: {current_values} != {end.tolist()}')
    unique={round(v['positionM'],11):v for v in out}
    return list(unique.values())


def continuous_deflection(model,element,read,span,profile):
    """Continuous elastic displacement from equilibrium curvature, no mesh fit."""
    if element['type'] in ('truss','brace'):return []
    ns={n['id']:n for n in model['nodes']}
    a,b=[ns[n] for n in element['nodes']]
    L=math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])
    first,last=[ns[n] for n in span['ends']]
    chord=np.array([last[k]-first[k] for k in 'xyz']);length=float(np.linalg.norm(chord))
    ua,ub=[read(dict(kind='node',id=n),'uz') for n in element['nodes']]
    ufirst,ulast=[read(dict(kind='node',id=n),'uz') for n in span['ends']]
    value,slope=ua,0.;segments=[]
    for lo,hi,curvature in profile:
        disp=curvature.integ().integ()+Poly([value,slope]);segments.append((lo,hi,disp))
        value=float(disp(hi-lo));slope=float(disp.deriv()(hi-lo))
    correction=(ub-value)/L
    t0=sum((a[k]-first[k])*chord[j] for j,k in enumerate('xyz'))/length**2
    td=sum((b[k]-a[k])*chord[j] for j,k in enumerate('xyz'))/(L*length**2)
    result=[]
    for lo,hi,disp in segments:
        relative=disp+Poly([correction*lo,correction])-Poly([ufirst+(ulast-ufirst)*(t0+td*lo),(ulast-ufirst)*td])
        for x in [0.,hi-lo,*roots(relative.deriv(),0.,hi-lo)]:
            position=lo+x
            result.append(dict(value=float(relative(x))/length,unit='1',scopeId=span['id'],
                               governingMember=element['id'],positionM=position,side='left' if position==L else 'right',
                               component='continuous-relative-deflection'))
    return result


def continuous_cantilever_deflection(model,element,read,span,profile):
    """Project root-UZ datum, root rotation retained, reference length 2a.

    This helper is selected only by a validated explicit new-reference tag.
    It is not a reinterpretation of historical original-endpoint chords.
    """
    if element['type']!='beam':raise ValueError('Cantilever rule requires a steel beam')
    ns={n['id']:n for n in model['nodes']}
    root,tip=span['root'],span['tip']
    a,b=[ns[n] for n in element['nodes']]
    L=math.dist([a[k] for k in 'xyz'],[b[k] for k in 'xyz'])
    physical_length=math.dist([ns[root][k] for k in 'xyz'],[ns[tip][k] for k in 'xyz'])
    if set(element['nodes'])!={root,tip} or not math.isclose(L,physical_length,rel_tol=0.,abs_tol=1e-10):
        raise ValueError('Declared single original cantilever span does not match element')
    if physical_length<=0:raise ValueError('Invalid cantilever length')
    reference_length=2.*physical_length
    ua,ub=[read(dict(kind='node',id=n),'uz') for n in element['nodes']]
    root_uz=read(dict(kind='node',id=root),'uz')
    if not all(math.isfinite(v) for v in (ua,ub,root_uz)):
        raise ValueError('Nonfinite cantilever displacement data')
    value,slope=ua,0.;segments=[];previous=0.
    for lo,hi,curvature in profile:
        if not all(math.isfinite(v) for v in (lo,hi,*curvature.coef)):
            raise ValueError('Nonfinite cantilever curvature data')
        if not math.isclose(lo,previous,rel_tol=0.,abs_tol=1e-10) or hi<=lo or hi>L+1e-10:
            raise ValueError('Missing or overlapping cantilever curvature segment')
        disp=curvature.integ().integ()+Poly([value,slope]);segments.append((lo,hi,disp))
        value=float(disp(hi-lo));slope=float(disp.deriv()(hi-lo));previous=hi
    if not segments or not math.isclose(previous,L,rel_tol=0.,abs_tol=1e-10):
        raise ValueError('Incomplete cantilever curvature coverage')
    correction=(ub-value)/L
    result=[]
    for lo,hi,disp in segments:
        relative=disp+Poly([correction*lo-root_uz,correction])
        for x in [0.,hi-lo,*roots(relative.deriv(),0.,hi-lo)]:
            position=lo+x;dimensional=float(relative(x))
            if not math.isfinite(dimensional):raise ValueError('Nonfinite cantilever metric')
            result.append(dict(value=dimensional/reference_length,unit='1',scopeId=span['id'],
                               governingMember=element['id'],positionM=position,
                               side='left' if x==hi-lo else 'right',
                               component='continuous-cantilever-deflection',
                               datum='same-combination-root-uz-retain-root-rotation',
                               root=root,tip=tip,physicalSpanLengthM=physical_length,
                               referenceLengthM=reference_length,relativeDeflectionM=dimensional))
    return result


def plate_class(shape,compression,m2,m3,properties):
    """GB 50017 Table 3.5.1, nominal Q235; no S5/effective-width design."""
    H,B,tw,tf,r=(shape[k] for k in ('H','B','tw','tf','r'))
    flange=(B-tw)/(2*tf)
    normal=compression/properties['A']/1000
    bending=abs(m2)*(H/2-tf-r)/1000/properties['Iy']/1000
    # Weak-axis bending does not create a web stress gradient through its depth.
    normal+=abs(m3)*tw/2000/properties['Iz']/1000
    alpha=2*bending/(normal+bending) if normal+bending>1e-12 else 2.
    limits=((9.,33+13*alpha**1.3),(11.,38+13*alpha**1.39),
            (13.,40+18*alpha**1.5),(15.,45+25*alpha**1.66))
    for i,(fl,web) in enumerate(limits,1):
        if flange<=fl+1e-10 and (H-2*tf-2*r)/tw<=web+1e-10:return i
    return 5


def steel_checks(element,section,L,cuts,E=206000.):
    """Declared elastic design, beta_m=beta_t=1 conservative moment envelope.

    Effective lengths and lateral fork spacing are the issued original member
    length. Loads act at the centroid. Full section, no holes. Plastic reserve
    is not used. LTB uses uniform-moment C.0.1, not its short-member approximation.
    """
    shape=section['shape'];p=section['properties']
    H,B,tw,tf,r=(shape[k] for k in ('H','B','tw','tf','r'))
    t=max(tw,tf);f=215. if t<=16 else 205.
    # Q235, fixed issued catalogue t<=36 mm: Table 4.4.1 yield strength
    # fy differs from both nominal grade 235 and design resistance f=205.
    if not 0 < t <= 40:
        raise ValueError('Q235 thickness outside the verified issued-catalogue yield-strength domain')
    fy=235. if t<=16 else 225.
    fv=125. if tw<=16 else 120.;fv_flange=125. if tf<=16 else 120.
    A=p['A'];Wx=2*p['Iy']/(H/1000);Wy=2*p['Iz']/(B/1000)
    lamx=L/math.sqrt(p['Iy']/A);lamy=L/math.sqrt(p['Iz']/A)
    def phi(lam,curve):
        try:return phi_table_value(lam,curve,fy=fy)
        except ValueError:return 1/REJECT
    # Table 7.2.1-1 note 1: a*/b* are b/c for Q235, not a/b.
    strong,weak=('b','c') if B/H>.8 else ('a','b')
    px,py=phi(lamx,strong),phi(lamy,weak)
    raw=4320/lamy**2*(A*1e6*H/(Wx*1e9))*math.sqrt(1+(lamy*tf/(4.4*H))**2)
    pb=min(1.,1.07-.282/raw) if raw>.6 else raw
    rows=[]
    axial_only=element['type'] in ('truss','brace')
    N=max(0.,max(-c['actions'][0] for c in cuts))
    mx=max(abs(c['actions'][4]) for c in cuts)
    my=max(abs(c['actions'][5]) for c in cuts)
    nEx=math.pi**2*E*1000*A/(1.1*lamx**2)
    nEy=math.pi**2*E*1000*A/(1.1*lamy**2)
    denx=1-.8*N/nEx;deny=1-.8*N/nEy
    if axial_only:
        stability=N/(min(px,py)*A*f*1000)
    elif denx<=0 or deny<=0:
        stability=REJECT
    else:
        # GB 50017 8.2.5, with eta=1 for H sections and the declared beta=1.
        stability=max(N/(px*A*f*1000)+mx/(Wx*denx*f*1000)+my/(Wy*f*1000),
                      N/(py*A*f*1000)+mx/(pb*Wx*f*1000)+my/(Wy*deny*f*1000))
    for cut in cuts:
        n,v2,v3,tors,m2,m3=cut['actions']
        stress=abs(n)/A/1000+(0. if axial_only else (abs(m2)/Wx+abs(m3)/Wy)/1000)
        klass=plate_class(shape,max(0.,-n),m2,m3,p)
        if axial_only and N>0:
            lam=min(100.,max(30.,lamx,lamy))
            local=max((H-2*tf-2*r)/tw/(25+.5*lam),(B-tw)/(2*tf)/(10+.1*lam))
        else:local=0. if klass<=4 else REJECT
        # Free warping, Saint-Venant thin-wall torsion. A conservative strip
        # maximum is added to each shear component before reduced stress.
        tau_t=0. if axial_only else abs(tors)*(max(tw,tf)/1000)/p['J']/1000
        first=h_section(H,B,tw,tf,r)['firstMomentM3']
        tau3=0. if axial_only else abs(v3)*first/(p['Iy']*(tw/1000))/1000
        shear=tau3/fv
        # For weak-axis shear, elastic maximum occurs in the two flanges.
        weak_first=tf*B*B/4/1e9
        tau2=0. if axial_only else abs(v2)*weak_first/(p['Iz']*(2*tf/1000))/1000
        shear=max(shear,tau2/fv_flange)
        torsion=tau_t/min(fv,fv_flange)
        equivalent=0. if axial_only else math.sqrt(stress*stress+3*((tau2+tau_t)**2+(tau3+tau_t)**2))/(1.1*f)
        rows.append(dict(**{k:v for k,v in cut.items() if k!='actions'},
                         strength=stress/f,shear=shear,torsion=torsion,equivalent=equivalent,stability=stability,
                         local=local,sectionClass='S'+str(klass),phiStrong=px,phiWeak=py,phiB=pb))
    return rows


def concrete_dimensions(element,section,L,grade,stories,clear_span=None):
    B,H=(section['shape'][k] for k in ('B','H'))
    if element['type']=='column':
        minimum=300. if grade==4 or stories<=2 else 400.
        return max(minimum/B,minimum/H,max(B,H)/(3*min(B,H)))
    if element['type']=='beam':
        return max(200/B,H/(4*B),4*H/1000/(clear_span if clear_span is not None else L))
    raise ValueError('Concrete axial bars are outside the retained frame sample')


def frame_grade(intensity,height,large_span=False):
    if intensity not in (6,7,8) or height>40:raise ValueError('Outside verified frame-grade domain')
    if large_span:return {6:3,7:2,8:1}[intensity]
    return {6:(4,3),7:(3,2),8:(2,1)}[intensity][height>24]


def concrete_column(cuts,section,grade,effective_cover_mm=50.):
    """6.2.9-3 shear-span definition; h0 is an explicit fixed input, not designed."""
    p=section['properties'];H=section['shape']['H']/1000
    h0=H-effective_cover_mm/1000
    ends=(min(cuts,key=lambda c:c['positionM']),max(cuts,key=lambda c:c['positionM']))
    ratios=[abs(c['actions'][4]/c['actions'][2])/h0 if abs(c['actions'][2])>1e-9 else math.inf for c in ends]
    lam=max(ratios)
    # Short-column specialist provisions are excluded explicitly from the
    # issued feasible domain, rather than inventing their reinforcement.
    dimension_util=0. if lam>2 else REJECT
    limit={1:.65,2:.75,3:.85,4:.90}[grade]-(.05 if lam<=2 else 0.)
    axial=max(0.,max(-c['actions'][0] for c in cuts))/(p['A']*14.3*1000)/limit
    return axial,dimension_util,lam
