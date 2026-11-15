import csv
import io
from pathlib import Path
import tempfile
import unittest

from .languages import assign_languages,derive,english,render_text,recover_text,HAN
from .protocols import contract


class Languages(unittest.TestCase):
    def test_stratified_assignment_is_order_independent(self):
        cases=[dict(id=f'{family}-{level}-{i}',family=family,level=level,engine=['A','B'][i%2],analysis='static',origin='original',split=['dev','test'][i%2],inputMode='prose') for family in ['STD','INT','MM'] for level in ['L1','L2','L3','L4'] for i in range(4)]
        actual=assign_languages(cases)
        self.assertEqual(actual,assign_languages(list(reversed(cases))))
        for family in ['STD','INT','MM']:
            for level in ['L1','L2','L3','L4']:self.assertEqual(sum(actual[c['id']]=='en' for c in cases if c['family']==family and c['level']==level),2)

    def test_member_union_and_named_positions_keep_their_scope(self):
        text='2 层全部柱及 1 层 2/B 轴柱采用材料 M1、截面 C1。'
        result=english(text)
        self.assertIn('all column members at Level 2 and the Level 1 column at gridlines 2/B',result)
        self.assertEqual(derive(text).recover(result),text)
        text='左端支座节点记为 J001，右端支座节点记为 J002。'
        result=english(text)
        self.assertEqual(derive(text).recover(result),text)
        self.assertEqual(result.count('Label the node'),2)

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
