import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from .drawings import geometry_pages,DIM
from .drawing_reader import specifications,reconstruct
from .wording import model_notes
from .support import factory

class Drawings(unittest.TestCase):
    def test_visible_marks_roundtrip_and_repeat_bytes(self):
        for kind in ['beam','frame','space_frame']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as temp:
                m=factory.build_model(kind,0);folder=Path(temp)
                geometry_pages(m,folder,'EXAMPLE');self.assertFalse(list(folder.glob('*.svg')))
                geometry_pages(m,folder,'EXAMPLE',audit=True);(folder/'structure-notes.md').write_text(model_notes(m))
                got=specifications(folder,m['coordinate_system']['dimension']=='3d')
                self.assertEqual({n['id'] for n in m['nodes']},{n['id'] for n in got['nodes']})
                expected={e['id']:e['nodes'] for e in m['elements']};self.assertEqual(expected,{e['id']:e['nodes'] for e in got['elements']})
                expected={n['id']:n['restraints'] for n in m['nodes']};self.assertEqual(expected,{n['id']:n['restraints'] for n in got['nodes']})
                before={p.name:p.read_bytes() for p in folder.glob('*.png')};geometry_pages(m,folder,'EXAMPLE',audit=True)
                self.assertEqual(before,{p.name:p.read_bytes() for p in folder.glob('*.png')})
    def test_public_geometry_carriers_are_rejected(self):
        from .audit import public_drawing_check
        with tempfile.TemporaryDirectory() as temp:
            edition=Path(temp);folder=edition/'cases/V3-MM-001/public/t1';folder.mkdir(parents=True)
            (folder/'task.json').write_text('{}')
            self.assertTrue(public_drawing_check(edition)['passed'])
            (folder/'task.json').write_text('{"nodes": [{"x": 1}]}')
            with self.assertRaises(AssertionError):public_drawing_check(edition)
            (folder/'task.json').write_text('{}');(folder/'drawing.svg').write_text('<svg/>')
            with self.assertRaises(AssertionError):public_drawing_check(edition)

    def test_short_numeric_expressions_preserve_precision(self):
        from .wording import number
        from .drawing_reader import scalar
        for value in [0.0003292800000000001,0.0017391733333333333,1.2019990123456791e-5]:
            self.assertAlmostEqual(scalar(number(value))/value,1,delta=1e-12)
            for part in number(value).split(' / '):self.assertLessEqual(len(part.split('e')[0].replace('.','').lstrip('0')),12)

    def test_missing_dimension_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(factory.build_model('frame',0),folder,'EXAMPLE',audit=True);p=next(folder.glob('*.svg'));tree=ET.parse(p);root=tree.getroot()
            dimension=next(e for e in root if e.tag.endswith('}text') and e.get('fill')==DIM and e.text[0].isdigit());root.remove(dimension);tree.write(p)
            with self.assertRaises((AssertionError,ValueError)):reconstruct(folder)

if __name__=='__main__':unittest.main()
