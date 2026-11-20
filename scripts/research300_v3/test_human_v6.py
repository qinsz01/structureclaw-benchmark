"""Independent engineering controls for the new 3D and mixed-material scope."""
from copy import deepcopy
import math
import unittest
from .sections_v6 import steel_catalogue,rectangle
from .human_sections_v6 import mixed_catalogue
from .member_checks_v6 import KERNEL,steel_checks,member_cuts
from .batch_design_v6 import Model
from .test_design_v6 import beam


class HumanEngineering(unittest.TestCase):
    def test_saint_venant_torsion_matches_cantilever_rotation_and_has_failure_control(self):
        m=beam();m['coordinate_system']={'dimension':'3d'};m['metadata']={'elementReferenceVectors':{'e':[0.,0.,1.]}}
        m['nodes'][1]['restraints']=[False]*6
        section=next(s for s in steel_catalogue() if s['id']=='HW-200x200x8x12')
        m['sections']=[dict(id='s',shape=section['shape'],properties=section['properties'])]
        torque=1.;m['load_cases'][0]['loads']=[dict(id='t',type='nodal',node='b',mx=torque)]
        read,_=KERNEL.solve_many(m,[{'D':1.}],[])[0]
        self.assertAlmostEqual(read(dict(kind='node',id='b'),'rx'),torque*6/(m['materials'][0]['G']*1000*section['properties']['J']))
        cuts=member_cuts(m,m['elements'][0],read,{'D':1.})
        self.assertTrue(all(abs(abs(c['actions'][3])-torque)<1e-9 for c in cuts))
        def result(ratio):
            t=ratio*125*1000*section['properties']['J']/(section['shape']['tf']/1000)
            return steel_checks(dict(type='beam'),section,.5,[dict(positionM=0.,side='right',actions=[0.,0.,0.,t,0.,0.])])[0]
        self.assertLess(result(.4)['equivalent'],1.)
        self.assertGreater(result(1.1)['torsion'],1.)
        self.assertGreater(result(1.1)['equivalent'],1.)

    def test_biaxial_bending_cannot_be_replaced_by_separate_uniaxial_checks(self):
        s=next(s for s in steel_catalogue() if s['id']=='HW-200x200x8x12');p=s['properties'];shape=s['shape']
        mx=.6*215*1000*2*p['Iy']/(shape['H']/1000)
        my=.6*215*1000*2*p['Iz']/(shape['B']/1000)
        calc=lambda a,b:steel_checks(dict(type='beam'),s,.2,[dict(positionM=0.,side='right',actions=[0.,0.,0.,0.,a,b])])[0]
        self.assertLess(calc(mx,0.)['strength'],1.)
        self.assertLess(calc(0.,my)['strength'],1.)
        self.assertAlmostEqual(calc(mx,my)['strength'],1.2)

    def test_mixed_options_preserve_concrete_and_steel_and_are_independent(self):
        template=dict(materials=[dict(id='c',type='concrete'),dict(id='s',type='steel')],
            sections=[dict(id='b'),dict(id='c'),dict(id='a')],elements=[
                dict(id='b',type='beam',section='b',material='c'),
                dict(id='c',type='column',section='c',material='c'),
                dict(id='a',type='truss',section='a',material='s')])
        rows=mixed_catalogue(template);self.assertEqual(len(rows),64)
        self.assertEqual(len({(o['widthMM'],o['depthMM'],o['brace']) for o in rows}),64)
        a,b=rows[0],rows[1]
        self.assertEqual(a['sections']['b'],b['sections']['b'])
        self.assertNotEqual(a['sections']['a']['properties']['A'],b['sections']['a']['properties']['A'])
        self.assertEqual(a['sections']['c']['properties'],rectangle(300,400))

    def test_batched_space_stiffness_matches_six_dof_cantilever_solution(self):
        m=beam();m['coordinate_system']={'dimension':'3d'};m['metadata']={'elementReferenceVectors':{'e':[0.,0.,1.]}};m['nodes'][1]['restraints']=[False]*6
        # Model extracts the gravity prefix: supply one zero uniform entry.
        m['load_cases'][0]['loads']=[dict(id='g',type='distributed',element='e',wz=0.),
            dict(id='f',type='nodal',node='b',fx=1.,fy=2.,fz=-3.,mx=4.,my=5.,mz=6.)]
        compiler=Model(m,{'e':'G3'});k,gravity,_,_=compiler.option(m,'G3')
        # Use compiler nongravity load to compare against an independent solve.
        f=compiler.external;free=compiler.free
        import numpy as np
        u=np.zeros_like(f);u[free]=np.linalg.solve(k[np.ix_(free,free)],f[free])
        independent=deepcopy(m);independent['load_cases'][0]['loads']=m['load_cases'][0]['loads'][1:]
        read,_=KERNEL.solve_many(independent,[{'D':1.}],[])[0]
        for j,c in enumerate(('ux','uy','uz','rx','ry','rz')):
            self.assertAlmostEqual(u[compiler.idx['b']+j,0],read(dict(kind='node',id='b'),c))


if __name__=='__main__':unittest.main()
