import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from .drawings import geometry_pages,DIM,INK
from .drawing_reader import specifications,reconstruct
from .wording import model_notes
from .support import factory

class Drawings(unittest.TestCase):
    def test_unequal_base_elevations_do_not_add_a_floor(self):
        from .packet_audit import graphic_graph,geometry_check
        model=factory.build_model('space_frame',12)
        right=max(n['x'] for n in model['nodes'])
        for n in model['nodes']:
            if n['z']==0 and n['x']==right:n['z']=.5
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp);geometry_pages(model,path,'',audit=True,visible={'nodes':set(),'elements':set()})
            captions=[e.text for p in path.glob('*.svg') for e in ET.parse(p).getroot() if e.tag.endswith('}text') and e.get('fill')==INK]
            self.assertTrue(any('1~3 层平面图' in text for text in captions))
            for page in path.glob('*.svg'):
                elevations=sorted((float((e.text or '').split()[-1].replace('±','')),float(e.get('y'))) for e in ET.parse(page).getroot() if e.tag.endswith('}text') and (e.text or '').startswith('标高 '))
                self.assertTrue(all(a[1]>b[1] for a,b in zip(elevations,elevations[1:])))
            geometry_check(graphic_graph(path,model_notes(model)),model,{},True)

    def test_smaller_roof_retains_grid_and_drawing_scale(self):
        from .drawings import INK,NODE
        model=factory.build_model('space_frame',6)
        roof=max(n['z'] for n in model['nodes']);right=max(n['x'] for n in model['nodes'])
        removed={n['id'] for n in model['nodes'] if n['z']==roof and n['x']==right}
        model['nodes']=[n for n in model['nodes'] if n['id'] not in removed]
        model['elements']=[e for e in model['elements'] if not set(e['nodes'])&removed]
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp);geometry_pages(model,path,'',audit=True,visible={'nodes':set(),'elements':set()})
            plans=[]
            for p in path.glob('*.svg'):
                root=ET.parse(p).getroot();texts=[e for e in root if e.tag.endswith('}text')]
                if not any('平面图' in (e.text or '') for e in texts):continue
                labels=[(e.text,e.get('x')) for e in texts if e.get('fill')=='#777777' and e.text.isdigit()]
                plans.append(labels)
            self.assertGreater(len(plans),1)
            self.assertTrue(all(labels==plans[0] for labels in plans))

    def test_visible_marks_roundtrip_and_repeat_bytes(self):
        for kind in ['beam','frame','space_frame']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as temp:
                m=factory.build_model(kind,0);folder=Path(temp)
                geometry_pages(m,folder,'EXAMPLE');self.assertFalse(list(folder.glob('*.svg')))
                geometry_pages(m,folder,'EXAMPLE',audit=True);(folder/'engineering-brief.md').write_text(model_notes(m))
                got=specifications(folder,m['coordinate_system']['dimension']=='3d')
                self.assertTrue(all(s['type']=='rectangular' for s in got['sections']))
                self.assertTrue(all(v['type']=='steel' for v in got['materials']))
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

    def test_plain_numbers_and_dimension_derived_properties(self):
        from .wording import number
        for value in [0.0003292800000000001,0.0017391733333333333,1.2019990123456791e-5]:
            self.assertNotIn('/',number(value))
            self.assertLessEqual(len(number(value).split('e')[0].replace('.','').lstrip('0')),12)
        with tempfile.TemporaryDirectory() as temp:
            m=factory.build_model('space_frame',0);folder=Path(temp)
            geometry_pages(m,folder,'EXAMPLE',audit=True);(folder/'engineering-brief.md').write_text(model_notes(m))
            got=specifications(folder,True)
            for section in got['sections']:
                expected=next(s for s in m['sections'] if s['id']==section['id'])
                for key,value in section['properties'].items():self.assertAlmostEqual(value/expected['properties'][key],1,delta=1e-12)

    def test_endpoint_exceptions_and_irregular_floor_numbers(self):
        from copy import deepcopy
        from .drawings import forward,plan_groups
        m=factory.build_model('space_frame',0);ns={n['id']:n for n in m['nodes']}
        e=m['elements'][0];e['nodes'].reverse();self.assertFalse(forward(e,ns))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(m,folder,'EXAMPLE',audit=True);(folder/'engineering-brief.md').write_text(model_notes(m))
            got=reconstruct(folder);self.assertEqual(next(x for x in got['elements'] if x['id']==e['id'])['nodes'],e['nodes'])
        original={'coordinate_system':{'dimension':'3d'},
                  'nodes':[{'id':f'J{2*z+x+1:03}','x':x,'y':0,'z':z,'restraints':[False]*6} for z in range(3) for x in range(2)],
                  'elements':[{'id':f'M{z+1:03}','nodes':[f'J{2*z+1:03}',f'J{2*z+2:03}'],'type':'beam'} for z in range(3)]}
        groups=plan_groups(original)
        shared=next(g for g in groups if len(g['views'])>1)
        changed=deepcopy(original);member=shared['views'][1][0][5][0]['id']
        next(e for e in changed['elements'] if e['id']==member)['id']='IRREGULAR'
        self.assertGreater(len(plan_groups(changed)),len(groups))

    def test_dimension_and_inertia_multiplier_roundtrip_rejects_wrong_orientation(self):
        from copy import deepcopy
        from .packet_audit import orientation_check
        m=factory.build_model('space_frame',0);base=next(s for s in m['sections'] if s['id']==m['elements'][0]['section'])
        modified=deepcopy(base);modified.update(id='EDGE');modified.pop('shape')
        for key in ['Iy','Iz']:modified['properties'][key]*=1.5
        m['sections'].append(modified);m['elements'][0]['section']='EDGE'
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(m,folder,'EXAMPLE',audit=True);text=model_notes(m);(folder/'engineering-brief.md').write_text(text)
            self.assertNotIn('参考向量',text);self.assertNotIn('截面转角为',text);self.assertNotIn('A（m²）',text)
            got=specifications(folder,True);orientation_check(got,m)
            p=next(s for s in got['sections'] if s['id']=='EDGE')['properties']
            for key,value in modified['properties'].items():self.assertAlmostEqual(p[key]/value,1,delta=1e-12)
            anisotropic=next(e for e in got['elements'] if next(s for s in got['sections'] if s['id']==e['section'])['properties']['Iy']!=next(s for s in got['sections'] if s['id']==e['section'])['properties']['Iz'])
            anisotropic['rotation_angle']=90
            with self.assertRaisesRegex(AssertionError,'Section stiffness orientation'):orientation_check(got,m)

    def test_regular_geometry_and_numbering_cannot_drop_connections(self):
        from .mechanics import rename
        from .presentation import regular_geometry,expand_geometry,numbering
        from .packet_audit import geometry_check
        model=rename(factory.build_model('frame',23));facts=regular_geometry(model)
        self.assertIsNotNone(facts)
        graph=expand_geometry(facts);rules=numbering(model)
        geometry_check(graph,model,rules,False)
        graph['elements'].pop()
        with self.assertRaisesRegex(AssertionError,'Member connectivity'):geometry_check(graph,model,rules,False)
        graph=expand_geometry(facts);rules['nodes']['sequence'][1]+=1
        with self.assertRaisesRegex(AssertionError,'Numbering expansion'):geometry_check(graph,model,rules,False)

    def test_merged_views_expand_all_floors_and_axes(self):
        from .mechanics import rename
        from .presentation import numbering
        from .packet_audit import graphic_graph,geometry_check
        model=rename(factory.build_model('space_frame',30))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);files=geometry_pages(model,folder,'',audit=True,visible={'nodes':set(),'elements':set()})
            self.assertEqual(len(files),2)
            prose=model_notes(model);graph=graphic_graph(folder,prose)
            geometry_check(graph,model,numbering(model),False)
            elevation=next(p for p in folder.glob('*.svg') if '各轴相同' in p.read_text())
            elevation.unlink()
            with self.assertRaises(AssertionError):geometry_check(graphic_graph(folder,prose),model,numbering(model),False)

    def test_tower_side_dimensions_recover_spatial_diagonals(self):
        from .mechanics import rename
        from .presentation import numbering
        from .packet_audit import graphic_graph,geometry_check
        model=rename(factory._space_truss((6,3)))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(model,folder,'',audit=True,visible={'nodes':set(),'elements':set()})
            self.assertEqual(len(list(folder.glob('*.png'))),4)
            graph=graphic_graph(folder,model_notes(model));geometry_check(graph,model,numbering(model),False)
            for p in folder.glob('*.svg'):
                text=p.read_text()
                if '侧面立面' in text:
                    self.assertNotIn('S =',text)
                    self.assertNotIn('3.90512483795',text)
            side=next(p for p in folder.glob('*.svg') if '平面图' in p.read_text());tree=ET.parse(side);root=tree.getroot()
            root.remove(next(e for e in root if e.tag.endswith('}text') and e.get('fill')==DIM and e.text[0].isdigit()));tree.write(side)
            with self.assertRaises(AssertionError):graphic_graph(folder,model_notes(model))

    def test_missing_dimension_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);m=factory.build_model('frame',0);geometry_pages(m,folder,'EXAMPLE',audit=True);(folder/'engineering-brief.md').write_text(model_notes(m));p=next(folder.glob('*.svg'));tree=ET.parse(p);root=tree.getroot()
            dimension=next(e for e in root if e.tag.endswith('}text') and e.get('fill')==DIM and e.text[0].isdigit());root.remove(dimension);tree.write(p)
            with self.assertRaises((AssertionError,ValueError)):reconstruct(folder)

if __name__=='__main__':unittest.main()
