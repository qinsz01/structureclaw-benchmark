from copy import deepcopy
from decimal import Decimal
import random
import unittest

from .author import coordinate_map,transform
from .preflight import signature


def fixture():
    return dict(kind='static',engine='OpenSees',model=dict(
        nodes=[dict(id='a',x=0,y=0,z=0),dict(id='b',x=4,y=0,z=0)],
        elements=[dict(id='beam',nodes=['a','b'])],
        load_cases=[dict(id='Q',loads=[dict(type='point',element='beam',position=1.48,fz=-7.5),
            dict(type='distributed',element='beam',start=1,end=3,wz=-2),
            dict(type='distributed',element='beam',distribution='piecewise_linear',
                 points=[dict(position=0,wz=0),dict(position=.5,wz=-2),dict(position=1,wz=0)])])]),
        requests=[dict(id='q',location=dict(kind='member',id='beam',positionM=4),value=3.5)],
        nativeReferenceBinding={'old':True},referenceChecks=[{'old':True}])


class AuthorTests(unittest.TestCase):
    def test_physical_positions_scale_but_fractional_stations_do_not(self):
        old=fixture();mapping={'x':{Decimal(0):Decimal(0),Decimal(4):Decimal(5)},
                               'y':{Decimal(0):Decimal(0)}}
        r=transform(old,mapping,recompute=False);loads=r['model']['load_cases'][0]['loads']
        self.assertAlmostEqual(loads[0]['position'],1.85)
        self.assertEqual((loads[1]['start'],loads[1]['end']),(1.25,3.75))
        self.assertEqual(loads[2]['points'],old['model']['load_cases'][0]['loads'][2]['points'])
        self.assertEqual(r['requests'][0]['location']['positionM'],5)
        self.assertNotIn('value',r['requests'][0])
        self.assertNotIn('nativeReferenceBinding',r)
        self.assertNotIn('referenceChecks',r)
        self.assertNotEqual(signature(old),signature(r))
        self.assertEqual(old,fixture())

    def test_seeded_grid_mapping_preserves_anchor_and_positive_intervals(self):
        refs=[fixture()]
        a=coordinate_map(refs,random.Random(20261121))
        b=coordinate_map(refs,random.Random(20261121))
        self.assertEqual(a,b)
        self.assertEqual(a['x'][Decimal(0)],Decimal(0))
        self.assertGreater(a['x'][Decimal(4)],Decimal(0))
        self.assertEqual(a['x'][Decimal(4)]%Decimal('.05'),0)


if __name__=='__main__':unittest.main()
