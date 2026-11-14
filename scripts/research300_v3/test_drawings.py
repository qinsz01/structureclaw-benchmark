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
                geometry_pages(m,folder,'EXAMPLE');(folder/'structure-notes.md').write_text(model_notes(m))
                got=specifications(folder,m['coordinate_system']['dimension']=='3d')
                self.assertEqual({n['id'] for n in m['nodes']},{n['id'] for n in got['nodes']})
                expected={e['id']:e['nodes'] for e in m['elements']};self.assertEqual(expected,{e['id']:e['nodes'] for e in got['elements']})
                expected={n['id']:n['restraints'] for n in m['nodes']};self.assertEqual(expected,{n['id']:n['restraints'] for n in got['nodes']})
                before={p.name:p.read_bytes() for p in folder.glob('*.svg')};geometry_pages(m,folder,'EXAMPLE')
                self.assertEqual(before,{p.name:p.read_bytes() for p in folder.glob('*.svg')})
    def test_missing_dimension_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(factory.build_model('frame',0),folder,'EXAMPLE');p=next(folder.glob('*.svg'));tree=ET.parse(p);root=tree.getroot()
            dimension=next(e for e in root if e.tag.endswith('}text') and e.get('fill')==DIM and e.text[0].isdigit());root.remove(dimension);tree.write(p)
            with self.assertRaises((AssertionError,ValueError)):reconstruct(folder)

if __name__=='__main__':unittest.main()
