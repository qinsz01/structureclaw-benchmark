import csv
import io
from pathlib import Path
import tempfile
import unittest

from .languages import assign_languages,derive,english,render_text,recover_text,HAN
from .protocols import contract


class Languages(unittest.TestCase):
    def test_legacy_interface_audit_exempts_literals_but_checks_prose(self):
        from .text_audit import english_word_count
        text='读取 task.json，返回 jobId。\n```sh\npython3 TOOLS/analyze.py --request SCRATCH/request.json\n```'
        self.assertEqual(english_word_count(text,set(),True),0)
        self.assertEqual(english_word_count(text+'\n存在 unexpected prose。',set(),True),2)
        self.assertGreater(english_word_count('unexpected',set()),0)

    def test_prose_keeps_span_load_and_grid_scopes(self):
        for text in [
            '沿 X 方向的连续梁，3 跨，每跨 4 m，每跨 2 等分；左端 X = 0 m，Y = 0 m，标高 0 m。',
            '在 1 层 X 向梁及 2 层 X 向梁上作用全局坐标系下的均布线荷载：wz = -30 kN/m。',
            '1 层 1 轴柱记为 M001。',
            '沿 1 轴布置单柱，柱底 X = 0 m，Y = 0 m，标高 0 m；自下而上分为 1 段，段高依次为 3 m。',
        ]:
            result=english(text)
            self.assertEqual(derive(text).recover(result),text)
            self.assertNotRegex(result,r'~|m each|members at Level \d+ members|gridlines 1\b|1 segments')
        text='沿 X 方向的连续梁，3 跨，每跨 4 m，每跨 2 等分；左端 X = 0 m，Y = 0 m，标高 0 m。'
        self.assertEqual(derive(text).recover(english(text).replace('3 spans','5 spans')),text.replace('3 跨','5 跨'))

    def test_multiple_member_aliases_are_independent_clauses(self):
        text='下弦左端节点与上弦左端节点之间的桁架杆记为 M001，下弦第 1 节间右端节点与上弦第 1 节间右端节点之间的桁架杆记为 M002。'
        actual=english(text)
        self.assertEqual(derive(text).recover(actual),text)
        self.assertNotIn('The the',actual)
        self.assertEqual(actual.count(' is M'),2)
        self.assertIn('; ',actual)

    def test_new_prose_audit_detects_reported_failures(self):
        import re
        from .language_audit import ENGLISH_PROSE,SHARED_PROSE
        examples={'semicolon_capital_clause':'left; The column', 'tilde_range':'Levels 1~6', 'of_type':'All members are of type beam.', 'singular_span':'1 spans', 'repeated_node_word':'node S1, node S2', 'answer_card':'answer card', 'british_spelling':'storey', 'zero_force_component':'Fy = 0 kN', 'clip_zone':'Clip load zones', 'undefined_restraint_convention':'其余自由度按上述约定处理'}
        for key,text in examples.items():self.assertRegex(text,{**ENGLISH_PROSE,**SHARED_PROSE}[key])

    def test_english_typography_preserves_commands_and_field_names(self):
        text='```sh\npython /provided/tools/analyze.py --request request.json\n```\n\nUse `uz` and `~0`. transfers must retain its spelling.'
        self.assertEqual(render_text(text,'.md'),text)

    def test_stratified_assignment_is_order_independent(self):
        cases=[dict(id=f'{family}-{level}-{i}',family=family,level=level,engine=['A','B'][i%2],analysis='static',origin='original',split=['dev','test'][i%2],inputMode='prose') for family in ['STD','INT','MM'] for level in ['L1','L2','L3','L4'] for i in range(4)]
        actual=assign_languages(cases)
        self.assertEqual(actual,assign_languages(list(reversed(cases))))
        for family in ['STD','INT','MM']:
            for level in ['L1','L2','L3','L4']:self.assertEqual(sum(actual[c['id']]=='en' for c in cases if c['family']==family and c['level']==level),2)

    def test_member_union_and_named_positions_keep_their_scope(self):
        text='2 层全部柱及 1 层 2/B 轴柱采用材料 M1、截面 C1。'
        result=english(text)
        self.assertIn('all columns at Level 2 and the Level 1 column at gridlines 2/B',result)
        self.assertEqual(derive(text).recover(result),text)
        text='左端支座节点记为 J001，右端支座节点记为 J002。'
        result=english(text)
        self.assertEqual(derive(text).recover(result),text)
        self.assertEqual(result.count('The node'),2)

    def test_planar_truss_positions_are_chord_nodes(self):
        from .presentation import location
        from .support import factory
        model=factory.build_model('truss',0)
        for node in model['nodes']:
            self.assertNotIn('角点',location(node,model))

    def test_numbering_mentions_only_present_member_types(self):
        from .presentation import numbering
        from .support import factory
        model=factory.build_model('truss',0)
        for rule in numbering(model).values():
            text=english(rule['text'])
            self.assertNotRegex(text,r'\b(?:beam|column)s?\b')

    def test_reverse_reading_uses_actual_english_numbers(self):
        text='在全部梁上作用全局坐标系下的均布线荷载：wz = -10 kN/m。'
        result=english(text)
        self.assertEqual(derive(text).recover(result.replace('-10','-12')),text.replace('-10','-12'))
        with self.assertRaises(ValueError):derive(text).recover(result.replace('uniform line load','point load'))
        text='编号,支座\nJ001,约束 ux、uz\n'
        result=render_text(text,'.csv')
        self.assertEqual(list(csv.reader(io.StringIO(result)))[1][1],'restrained: ux, uz')
        self.assertEqual(recover_text(text,result,'.csv'),text)

    def test_english_drawings_roundtrip_and_low_protocol_has_current_carriers(self):
        from .drawings import geometry_pages
        from .packet_audit import graphic_graph,geometry_check
        from .wording import model_notes
        from .support import factory
        model=factory.build_model('beam',0)
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);geometry_pages(model,folder,'Example',audit=True,language='en')
            graph=graphic_graph(folder,model_notes(model));geometry_check(graph,model,{},True)
            import xml.etree.ElementTree as ET
            self.assertFalse(any(HAN.search(e.text) for p in folder.glob('*.svg') for e in ET.parse(p).getroot() if e.tag.endswith('text')))
        for language in ['zh','en']:
            text=contract('L1',language,'')
            self.assertNotIn('load-recipe.json',text);self.assertNotIn('change-order.json',text)
            self.assertIn('engineering-brief.md',text)
            if language=='en':self.assertFalse(HAN.search(text))
