"""Nominal GB/T 11263-2017 H sections and explicit gross-section geometry.

Dimensions are catalogue facts, not rounded section-property transcriptions.
The issued analysis convention integrates the four circular root fillets; J
uses the explicitly adopted thin-wall expression without a fillet correction.
"""
import math

# H, B, web, flange, root radius, mm. Table 1, HW/HM/HN.
DIMENSIONS = {
 'HW': '''100 100 6 8 8;125 125 6.5 9 8;150 150 7 10 8;
175 175 7.5 11 13;200 200 8 12 13;244 252 11 11 13;
250 250 9 14 13;294 302 12 12 13;300 300 10 15 13;
338 351 13 13 13;344 348 10 16 13;350 350 12 19 13;
388 402 15 15 22;394 398 11 18 22;400 400 13 21 22;
414 405 18 28 22;428 407 20 35 22;492 465 15 20 22;
502 465 15 25 22;502 470 20 25 22''',
 'HM': '''148 100 6 9 8;194 150 6 9 8;244 175 7 11 13;
294 200 8 12 13;298 201 9 14 13;340 250 9 14 13;
390 300 10 16 13;440 300 11 18 13;482 300 11 15 13;
488 300 11 18 13;544 300 11 15 13;550 300 11 18 13;
582 300 12 17 13;588 300 12 20 13;594 302 14 23 13''',
 'HN': '''100 50 5 7 8;125 60 6 8 8;150 75 5 7 8;
175 90 5 8 8;198 99 4.5 7 8;200 100 5.5 8 8;
248 124 5 8 8;250 125 6 9 8;298 149 5.5 8 13;
300 150 6.5 9 13;346 174 6 9 13;350 175 7 11 13;
396 199 7 11 13;400 200 8 13 13;446 199 8 12 13;
450 200 9 14 13;496 199 9 14 13;500 200 10 16 13;
546 199 9 14 13;550 200 10 16 13;596 199 10 15 13;
600 200 11 17 13;646 299 12 18 18;650 300 13 20 18;
692 300 13 20 18;700 300 13 24 18;750 300 13 24 18;
800 300 14 26 18;1000 300 19 36 18''',
}


def h_section(H, B, tw, tf, r):
    assert min(H,B,tw,tf,r)>0 and 2*(tf+r)<H and tw+2*r<B
    a0=r*r*(1-math.pi/4)
    a1=r**3*(5/6-math.pi/4)
    a2=r**4*(1-5*math.pi/16)
    z=H/2-tf; x=tw/2
    area=2*B*tf+(H-2*tf)*tw+4*a0
    strong=(B*H**3-(B-tw)*(H-2*tf)**3)/12+4*(z*z*a0-2*z*a1+a2)
    weak=2*tf*B**3/12+(H-2*tf)*tw**3/12+4*(x*x*a0+2*x*a1+a2)
    first=B*tf*(H-tf)/2+tw*z*z/2+2*(z*a0-a1)
    return dict(A=area/1e6,Iy=strong/1e12,Iz=weak/1e12,
                J=(2*B*tf**3+(H-2*tf)*tw**3)/3e12,
                firstMomentM3=first/1e9)


def steel_catalogue():
    rows=[]
    for family,text in DIMENSIONS.items():
        for line in text.split(';'):
            H,B,tw,tf,r=map(float,line.split())
            identifier=family+'-'+('x'.join(format(v,'g') for v in (H,B,tw,tf)))
            props=h_section(H,B,tw,tf,r)
            rows.append(dict(id=identifier,family=family,material='steel',
                shape=dict(kind='H',H=H,B=B,tw=tw,tf=tf,r=r),
                properties={k:v for k,v in props.items() if k!='firstMomentM3'},
                firstMomentM3=props['firstMomentM3']))
    assert len(rows)==64 and len({r['id'] for r in rows})==64
    return sorted(rows,key=lambda s:(s['properties']['A'],s['id']))


def rectangle(b,h):
    b,h=b/1000,h/1000
    a,c=max(b,h),min(b,h)
    return dict(A=b*h,Iy=b*h**3/12,Iz=h*b**3/12,
                J=a*c**3*(1/3-.21*c/a*(1-c**4/(12*a**4))))


def concrete_catalogue(template):
    rows=[]
    used={e['section'] for e in template['elements']}
    kinds={s:{e['type'] for e in template['elements'] if e['section']==s} for s in used}
    assert all(v<=set(('beam','column')) for v in kinds.values())
    for b in range(200,551,50):
        for h in range(300,651,50):
            sections={}
            for sid,types in sorted(kinds.items()):
                # One option per original primary group, maintaining its
                # beam/column section families. Every dimension is modular.
                B,H=(max(300,b),max(400,h)) if types=={'column'} else (b,h)
                sections[sid]=dict(shape=dict(kind='rectangular',B=B,H=H),properties=rectangle(B,H))
            rows.append(dict(id=f'RC-{b}x{h}',material='concrete',sections=sections))
    assert len(rows)==64
    return rows
