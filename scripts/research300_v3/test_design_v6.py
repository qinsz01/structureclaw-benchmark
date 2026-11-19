"""Independent mechanics and code-boundary controls for the C/M experiment."""
from copy import deepcopy
import math
import unittest
from .sections_v6 import steel_catalogue,rectangle,h_section
from .member_checks_v6 import (KERNEL,member_cuts,continuous_deflection,frame_grade,
                               concrete_column,concrete_dimensions,steel_checks)


def beam():
    return dict(schema_version='2.2.0',unit_system='SI',coordinate_system={'dimension':'2d','plane':'xz'},
        nodes=[dict(id='a',x=0.,y=0.,z=0.,restraints=[True]*6),
               dict(id='b',x=6.,y=0.,z=0.,restraints=[False,True,True,True,False,True])],
        elements=[dict(id='e',nodes=['a','b'],material='s',section='s',type='beam')],
        materials=[dict(id='s',E=206000.,G=79230.76923076923,nu=.3,rho=7850.)],
        sections=[dict(id='s',shape=dict(B=100.,H=200.,kind='rectangular'),properties=rectangle(100,200))],
        load_cases=[dict(id='D',loads=[dict(id='q',type='distributed',element='e',wz=-10.)])],
        load_combinations=[],analysis_control={k:False for k in ('self_weight','rigid_floor','p_delta','rigid_offsets','construction_stage')})


class Mechanics(unittest.TestCase):
    def test_weak_axis_shear_uses_the_flange_strength_in_a_mixed_thickness_section(self):
        section=next(s for s in steel_catalogue() if s['id']=='HW-350x350x12x19')
        p=section['properties'];s=section['shape'];tau=122.
        v2=tau*1000*p['Iz']*(2*s['tf']/1000)/(s['tf']*s['B']**2/4/1e9)
        v3=tau*1000*p['Iy']*(s['tw']/1000)/section['firstMomentM3']
        def check(a,b):return steel_checks(dict(type='beam'),section,.5,[dict(positionM=0.,side='right',actions=[0.,a,b,0.,0.,0.])])[0]['shear']
        self.assertAlmostEqual(check(v2,0.),122/120)
        self.assertGreater(check(v2,0.),1.)
        self.assertAlmostEqual(check(0.,v3),122/125)
        self.assertLess(check(0.,v3),1.)

    def test_project_stress_retains_weak_axis_after_a_member_is_rolled(self):
        from .metrics_v6 import envelope
        model=beam();model['elements'][0]['rotation_angle']=90.
        spec=dict(kind='elastic-normal-stress',members=['e'])
        def read(loc,component):return 20. if component=='M3' else 0.
        value=envelope(model,[({'kind':'case','id':'D'},read)],spec)['value']
        self.assertAlmostEqual(value,20*.1/(2*model['sections'][0]['properties']['Iz'])/1000)
        self.assertGreater(value,0.)
        self.assertEqual(envelope(model,[({'kind':'case','id':'D'},lambda loc,c:0.)],spec)['value'],0.)

    def test_combined_normal_and_shear_can_govern_below_individual_limits(self):
        section=steel_catalogue()[0];p=section['properties'];s=section['shape']
        f=215.;fv=125.;wx=2*p['Iy']/(s['H']/1000)
        q=h_section(*(s[k] for k in ('H','B','tw','tf','r')))['firstMomentM3']
        moment=.9*f*1000*wx;shear=.9*fv*1000*p['Iy']*(s['tw']/1000)/q
        def check(v):return steel_checks(dict(type='beam'),section,.5,[dict(positionM=0.,side='right',actions=[0.,0.,v,0.,moment,0.])])[0]
        combined=check(shear)
        self.assertLess(combined['strength'],1.);self.assertLess(combined['shear'],1.)
        self.assertGreater(combined['equivalent'],1.)
        self.assertLess(check(0.)['equivalent'],1.)

    def test_nominal_geometry_includes_root_fillets_without_table_rounding(self):
        props=h_section(100.,100.,6.,8.,8.)
        self.assertAlmostEqual(props['A']*1e4,21.58938070170253)
        self.assertEqual(len(steel_catalogue()),64)
        self.assertEqual(len({s['id'] for s in steel_catalogue()}),64)
        self.assertGreater(props['A'],(2*100*8+(100-16)*6)/1e6)
        self.assertGreater(props['Iy'],(100*100**3-94*84**3)/12e12)

    def test_continuous_deflection_recovers_an_interior_extremum(self):
        model=beam();stations=[dict(kind='member',id='e',positionM=x,side='right' if x<6 else 'left') for x in (0.,6.)]
        read,_=KERNEL.solve_many(model,[{'D':1.}],stations)[0]
        profile=[];cuts=member_cuts(model,model['elements'][0],read,{'D':1.},profile)
        rows=continuous_deflection(model,model['elements'][0],read,dict(id='span',ends=['a','b']),profile)
        maximum=max(rows,key=lambda r:abs(r['value']))
        self.assertTrue(0.<maximum['positionM']<6.)
        self.assertLess(maximum['value'],0.)
        self.assertGreater(abs(maximum['value']),1e-4)
        # A second sparse solve inserts the stationary point as a real free
        # observation node. It is independent of the curvature integration.
        loc=dict(kind='member',id='e',positionM=maximum['positionM'],side='right')
        observed,_=KERNEL.solve_many(model,[{'D':1.}],[*stations,loc])[0]
        self.assertAlmostEqual(observed(loc,'uz')/6,maximum['value'],places=11)
        self.assertTrue(any(0.<c['positionM']<6. for c in cuts))
        changed=deepcopy(model);changed['load_cases'][0]['loads'][0]['wz']*=1.1
        altered,_=KERNEL.solve_many(changed,[{'D':1.}],[loc])[0]
        self.assertGreater(abs(altered(loc,'uz')/6-maximum['value']),1e-5)

    def test_h_section_stability_does_not_reduce_to_elastic_strength(self):
        section=next(s for s in steel_catalogue() if s['id']=='HW-100x100x6x8')
        element=dict(type='truss')
        tension=[dict(positionM=0.,side='right',actions=[200.,0.,0.,0.,0.,0.])]
        compression=[dict(positionM=0.,side='right',actions=[-200.,0.,0.,0.,0.,0.])]
        a=steel_checks(element,section,4.,tension)[0]
        b=steel_checks(element,section,4.,compression)[0]
        self.assertLess(a['strength'],1.)
        self.assertEqual(a['stability'],0.)
        self.assertEqual(a['strength'],b['strength'])
        self.assertGreater(b['stability'],1.)
        from .norms_v6 import phi_table_value
        p=section['properties']
        self.assertEqual(b['phiStrong'],phi_table_value(4/math.sqrt(p['Iy']/p['A']),'b'))
        self.assertEqual(b['phiWeak'],phi_table_value(4/math.sqrt(p['Iz']/p['A']),'c'))
        narrow=steel_catalogue()[0];p=narrow['properties']
        c=steel_checks(element,narrow,1.,compression)[0]
        self.assertEqual(c['phiStrong'],phi_table_value(1/math.sqrt(p['Iy']/p['A']),'a'))
        self.assertEqual(c['phiWeak'],phi_table_value(1/math.sqrt(p['Iz']/p['A']),'b'))

    def test_code_frame_grade_and_geometric_limits_have_boundary_controls(self):
        self.assertEqual(frame_grade(7,23.4),3)
        self.assertEqual(frame_grade(7,24.),3)
        self.assertEqual(frame_grade(7,24.01),2)
        self.assertEqual(frame_grade(7,19.,True),2)
        e=dict(type='column');section=dict(shape=dict(B=350.,H=450.))
        self.assertGreater(concrete_dimensions(e,section,3.8,3,5),1.)
        self.assertLessEqual(concrete_dimensions(e,section,3.8,4,5),1.)
        section['shape']['B']=400.
        self.assertLessEqual(concrete_dimensions(e,section,3.8,3,5),1.)
        from .design_v6 import primary_beam_spans
        m=beam();m['nodes'][1]['x']=20.
        m['nodes'].append(dict(id='mid',x=10.,y=0.,z=0.,restraints=[False,True,False,True,False,True]))
        m['elements'][0]['nodes']=['a','mid'];m['elements'].append({**m['elements'][0],'id':'e2','nodes':['mid','b']})
        spans=primary_beam_spans(m)
        self.assertEqual(len(spans),1);self.assertEqual(set(spans[0]['ends']),{'a','b'})
        self.assertEqual(set(spans[0]['members']),{'e','e2'})

    def test_axial_ratio_does_not_claim_a_reinforcement_design(self):
        section=dict(shape=dict(B=400.,H=400.),properties=rectangle(400,400))
        def cuts(n,m,v):return [dict(positionM=x,actions=[n,0.,v,0.,m,0.]) for x in (0.,3.8)]
        axial,short,lam=concrete_column(cuts(-100.,30.,10.),section,3)
        self.assertLess(axial,1.);self.assertEqual(short,0.);self.assertGreater(lam,2.)
        self.assertGreater(concrete_column(cuts(-3000.,30.,10.),section,3)[0],1.)
        self.assertGreater(concrete_column(cuts(-100.,3.,10.),section,3)[1],1.)
        self.assertGreater(concrete_column(cuts(-100.,2*10*(.4-.05),10.),section,3)[1],1.)
        self.assertEqual(concrete_column(cuts(-100.,0.,0.),section,3)[1],0.)


if __name__=='__main__':unittest.main()
