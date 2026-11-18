"""Regression for panel pressure versus original sloped-strip wind."""
import json
from pathlib import Path
import unittest
from .structures_v5 import loaded, source_for, minimum_primary_sections
from .support import legacy_tasks


class PanelWind(unittest.TestCase):
    def test_sloping_upper_keeps_its_complete_original_strip_loading(self):
        edition = Path(__file__).resolve().parents[2]/'corpora/research300-v3-v4'
        case = next(c for c in json.loads((edition/'manifest.json').read_bytes())['cases'] if c['id'] == 'V3-INT-076')
        ref = json.loads((edition/case['turns'][0]['private']).read_bytes())
        source = source_for(ref['upperTemplate'], case, ref['loadRules'], 'upper')
        self.assertEqual(source['kind'], 'original-upper-strips')
        self.assertEqual(source['panels'], [])

    def test_primary_dimension_floor_preserves_section_family_proportions(self):
        edition = Path(__file__).resolve().parents[2]/'corpora/research300-v3-v4'
        model = json.loads((edition/'cases/V3-INT-076/private/t1.json').read_bytes())['primaryTemplate']
        for section in model['sections']: legacy_tasks.resize(model, section['id'], .05, .05)
        before = {s['id']: (s['shape']['B'], s['shape']['H']) for s in model['sections']}
        self.assertTrue(any(s['shape']['B'] < 40 for s in model['sections']))
        factor = minimum_primary_sections(model)
        self.assertGreater(factor, 1)
        for section in model['sections']:
            for key, old in zip(('B', 'H'), before[section['id']]): self.assertAlmostEqual(section['shape'][key], old*factor, delta=.001)
        sections = {s['id']: s for s in model['sections']}
        for element in model['elements']:
            b, h = [sections[element['section']]['shape'][k] for k in ('B', 'H')]
            lo_b, lo_h = {'column': (160, 240), 'beam': (120, 200), 'truss': (40, 60)}[element['type']]
            self.assertGreaterEqual(b+.001, lo_b); self.assertGreaterEqual(h+.001, lo_h)
        self.assertAlmostEqual(minimum_primary_sections(model), 1., delta=1e-5)

    def test_panel_pressure_retains_only_the_separately_stated_horizontal_action(self):
        edition = Path(__file__).resolve().parents[2]/'corpora/research300-v3-v4'
        case = next(c for c in json.loads((edition/'manifest.json').read_bytes())['cases'] if c['id'] == 'V3-INT-040')
        ref = json.loads((edition/case['turns'][0]['private']).read_bytes())
        source = source_for(ref['model'], case, ref['loadRules'], 'primary')
        self.assertEqual(source['kind'], 'panel-edges')
        model = loaded(ref['model'], source)
        top_z = max(n['z'] for n in model['nodes'])
        top = {n['id'] for n in model['nodes'] if abs(n['z']-top_z) < 1e-9}
        expected = source['rules']['horizontalAction']['fxKN']/len(top)
        fx = dict.fromkeys([n['id'] for n in model['nodes']], 0.)
        for case_load in model['load_cases']:
            if case_load['id'] == 'W':
                for load in case_load['loads']:
                    if load['type'] == 'nodal': fx[load['node']] += load.get('fx', 0.)
        for node, value in fx.items(): self.assertAlmostEqual(value, expected if node in top else 0.)
        old_fx = {n: 0. for n in fx}
        for case_load in ref['model']['load_cases']:
            if case_load['id'] == 'W':
                for load in case_load['loads']:
                    if load['type'] == 'nodal': old_fx[load['node']] += load.get('fx', 0.)
        self.assertTrue(any(abs(old_fx[n]-fx[n]) > 1e-8 for n in fx))


if __name__ == '__main__': unittest.main()
