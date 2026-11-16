"""Public-only object selection regressions; fixtures are not benchmark evidence."""
import json
from pathlib import Path
import tempfile
import unittest
from .public_selection_v4 import parse_case,roof_sets,nearest,xyz

class PublicPredicates(unittest.TestCase):
    def test_roof_definition_and_strip_endpoint_definition_are_different(self):
        nodes=[dict(id='a',x=0,y=0,z=3),dict(id='b',x=4,y=0,z=3),dict(id='c',x=1.5,y=3,z=3)]
        roof,ends,pairs=roof_sets(nodes)
        self.assertEqual(len(roof),3);self.assertEqual(len(ends),2);self.assertEqual(len(pairs),1)
        self.assertEqual(nearest(roof,2.68,'')[0]['id'],'c')
        self.assertEqual(nearest(ends,2.68,'')[0]['id'],'b')
        nodes.append(dict(id='high-island',x=1.833333,y=1,z=20))
        roof,ends,_=roof_sets(nodes)
        self.assertEqual(nearest(roof,2.68,'')[0]['id'],'high-island')
        self.assertEqual(nearest(ends,2.68,'')[0]['id'],'b')

    def test_no_private_file_or_expected_node_is_available_to_the_parser(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);turns=[]
            for i in [1,2,3]:
                folder=root/f'public/t{i}';folder.mkdir(parents=True)
                text='At each X/Y position, take the highest node as a roof node.' if i==1 else ''
                if i==3:text='Add an equipment dead load of 26 kN vertically downward at the node nearest X = 2.68 m among the roof-strip endpoints, in D only.'
                (folder/('engineering-brief.md' if i==1 else 'engineering-revision.md')).write_text(text)
                (folder/'task.json').write_text(json.dumps({'instruction':text}))
                turns.append({'id':f't{i}','public':f'public/t{i}','private':'DOES-NOT-EXIST'})
            (root/'public/t1/nodes.csv').write_text('ID,X (m),Y (m),Z (m),Support\na,0,0,3,free\nb,4,0,3,free\nc,1.5,3,3,free\n')
            case={'id':'fixture','level':'L3','family':'INT','turns':turns}
            narrow=parse_case(case,root,root/'NO-OPTICAL-FACTS')
            self.assertEqual(narrow['sets']['equipmentNode'],[(4.,0.,3.)])
            for p in [root/'public/t3/task.json',root/'public/t3/engineering-revision.md']:
                text=p.read_text().replace('the node nearest X = 2.68 m among the roof-strip endpoints','the roof node nearest X = 2.68 m');p.write_text(text)
            broad=parse_case(case,root,root/'NO-OPTICAL-FACTS')
            self.assertEqual(broad['sets']['equipmentNode'],[(1.5,3.,3.)])
            self.assertTrue(all('/public/' not in f['path'] or 'private' not in f['path'] for f in narrow['inputs']))

    def test_ties_require_printed_tie_breakers(self):
        nodes=[dict(x=0,y=2,z=3),dict(x=4,y=1,z=5)]
        with self.assertRaisesRegex(AssertionError,'Ambiguous'):nearest(nodes,2,'')
        self.assertEqual(xyz(nearest(nodes,2,'break ties by greatest Z')[0]),(4,1,5))
