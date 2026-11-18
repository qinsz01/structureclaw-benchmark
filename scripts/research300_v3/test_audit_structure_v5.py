from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from .audit_structure_v5 import audit


class PreserveStructures(unittest.TestCase):
    def run_audit(self, mutate=None):
        model = {'coordinate_system': {'dimension': '2d'}, 'materials': [{'id': 's', 'E': 206000.}],
                 'nodes': [{'id': 'a', 'x': 0., 'y': 0., 'z': 0., 'restraints': [True]*6},
                           {'id': 'b', 'x': 2., 'y': 0., 'z': 0., 'restraints': [False]*6}],
                 'elements': [{'id': 'e', 'nodes': ['a', 'b'], 'type': 'beam', 'material': 's', 'section': 'B'}]}
        case = {'id': 'V3-INT-031', 'origin': 'source-adapted', 'baseModelGroup': 'source-x', 'modelFamily': 'frame',
                'title': 'Original title', 'topologyFingerprint': 'original-hash', 'level': 'L3',
                'turns': [{'id': 't1', 'private': 't1.json'}, {'id': 't2', 'private': 't2.json'}]}
        refs = [{'kind': 'analysis', 'scenarios': [{'id': 'current', 'model': deepcopy(model)}]} for _ in range(2)]
        refs[1]['scenarios'][0]['model']['nodes'][1]['x'] = 3.  # Original INT geometry change.
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp)/name for name in ('source', 'edition')]
            for p in paths:
                p.mkdir(); (p/'manifest.json').write_text(json.dumps({'cases': [deepcopy(case)]}))
                for i, ref in enumerate(refs, 1): (p/f't{i}.json').write_text(json.dumps(ref))
            if mutate: mutate(paths[1])
            return audit(*paths)

    def test_original_int_geometry_changes_are_retained_per_turn(self):
        self.assertTrue(self.run_audit()['passed'])
        def stale(p): (p/'t2.json').write_bytes((p/'t1.json').read_bytes())
        self.assertFalse(self.run_audit(stale)['passed'])

    def test_source_title_change_is_rejected(self):
        def change(p):
            data = json.loads((p/'manifest.json').read_bytes()); data['cases'][0]['title'] = 'New frame'
            (p/'manifest.json').write_text(json.dumps(data))
        self.assertFalse(self.run_audit(change)['passed'])

    def test_supports_connectivity_segmentation_dimension_and_coordinates_are_immutable(self):
        for kind in ('support', 'connection', 'segment', 'dimension', 'coordinate'):
            def change(p):
                data = json.loads((p/'t1.json').read_bytes()); m = data['scenarios'][0]['model']
                if kind == 'support': m['nodes'][1]['restraints'][0] = True
                elif kind == 'connection': m['elements'][0]['nodes'].reverse()
                elif kind == 'segment': m['elements'].append({**m['elements'][0], 'id': 'extra'})
                elif kind == 'dimension': m['coordinate_system']['dimension'] = '3d'
                else: m['nodes'][1]['x'] += .001
                (p/'t1.json').write_text(json.dumps(data))
            with self.subTest(kind=kind): self.assertFalse(self.run_audit(change)['passed'])

    def test_loads_and_mass_are_allowed_changes(self):
        def change(p):
            data = json.loads((p/'t1.json').read_bytes()); m = data['scenarios'][0]['model']
            m['nodes'][1]['mass'] = 3.; m['load_cases'] = [{'id': 'D', 'loads': []}]
            (p/'t1.json').write_text(json.dumps(data))
        self.assertTrue(self.run_audit(change)['passed'])


if __name__ == '__main__': unittest.main()
