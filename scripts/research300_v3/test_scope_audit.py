from copy import deepcopy
import unittest

from .scope_audit import check_scope,scoped_text
from .wording import load_notes
from .drawing_reader import loads
from .support import factory
from .languages import english,derive


class LiteralScope(unittest.TestCase):
    def setUp(self):
        self.primary=factory.build_model('space_frame',0)
        self.upper=factory.build_model('beam',0)
        self.models={'primary':self.primary,'upper':self.upper}

    def test_common_restraints_reach_spatial_nodes(self):
        rule='所有节点均约束 uy、rx、rz，平面内约束按节点表采用。'
        self.assertIn('restraint_scope',{h['check'] for h in check_scope('## 支座与连接\n\n'+rule,self.models)['hits']})
        text='## 支座与连接\n\n### 上部梁\n\n'+rule
        self.assertTrue(check_scope(text,self.models)['passed'])
        self.assertNotIn(rule,scoped_text(text,'primary'))
        self.assertIn(rule,scoped_text(text,'upper'))
        # A new shared section resets the previous substructure heading.
        self.assertFalse(check_scope(text+'\n\n## 分析要求\n\n'+rule,self.models)['passed'])

    def test_common_section_assignment_cannot_borrow_primary_scope(self):
        primary=deepcopy(self.primary);upper=deepcopy(self.upper)
        for e in primary['elements']:e.update(material='S',section='P')
        for e in upper['elements']:e.update(material='S',section='U')
        rule='全部梁采用材料 S、截面 P。';models={'primary':primary,'upper':upper}
        self.assertFalse(check_scope('## 材料与截面\n\n'+rule,models)['passed'])
        self.assertTrue(check_scope('## 材料与截面\n\n### 主体\n\n'+rule,models)['passed'])

    def test_grouped_nodal_loads_keep_each_target_and_value(self):
        model=self.upper;ids=[n['id'] for n in model['nodes']][:2]
        cases=[{'id':'Q','type':'live','loads':[{'type':'nodal','node':nid,'fz':-12,'reference_frame':'global'} for nid in ids]}]
        text=load_notes(cases,model)
        self.assertEqual(text.count('集中荷载'),1)
        self.assertEqual(sorted(loads(text,model)[0]['loads'],key=lambda x:x['node']),cases[0]['loads'])
        changed=loads(text.replace('-12','-15'),model)[0]['loads']
        self.assertTrue(all(l['fz']==-15 for l in changed))

    def test_equal_loads_in_different_cases_are_retained(self):
        from .packets import public_wording
        items=[{'type':'nodal','node':self.upper['nodes'][0]['id'],'fz':-10}]
        cases=[{'id':'D','type':'dead','loads':items},{'id':'Q','type':'live','loads':deepcopy(items)}]
        text=public_wording(load_notes(cases,self.upper))
        self.assertIn('本工况的外加荷载与工况 D 相同',text)
        actual=loads(text,self.upper)
        self.assertEqual(actual[0]['loads'],actual[1]['loads'])
        raw='## 荷载与组合\n\n工况 D 为恒载工况。\n\n相同荷载。\n\n工况 Q 为活载工况。\n\n相同荷载。'
        self.assertEqual(public_wording(raw).count('相同荷载。'),2)

    def test_support_ordinal_and_compact_edits_roundtrip(self):
        for text in ['从左起第 2 个支座','将 Q 工况中的外加荷载乘以 1.2','将矩形截面 B 的高度乘以 1.08，宽度不变，按新尺寸重算截面性质','D 工况楼面面荷载：1、2 层为 12 kN/m²，3 层为 6 kN/m²；沿全局 -Z 作用，只分配给 X 向梁，受荷宽度为相邻保留 Y 向跨宽的一半之和']:
            self.assertEqual(derive(text).recover(english(text)),text)
        self.assertEqual(english('从左起第 2 个支座'),'The second support from the left')
