from copy import deepcopy
import unittest

from .languages import english,derive
from .wording import load_notes,model_notes
from .literal_inputs import apply_revision,combinations,normalized_loads
from .pilot_audit import load_sentences,wind_nodes
from .drawing_reader import loads
from .packet_audit import decode_support,physical_model
from .presentation import restraint_description
from .drawings import support_kind
from .scope_audit import check_scope
from .support import factory


class PilotRegressions(unittest.TestCase):
    def test_ranges_cannot_swallow_load_clauses(self):
        text='全局坐标系下的均布线荷载：全部梁：wz = -8 kN/m；X = 0~4 m、Z = 7.2 m 范围内的梁：wz = -4 kN/m。'
        actual=english(text)
        self.assertIn('Apply a uniform line load wz = -8 kN/m in global coordinates to all beams. Apply a uniform line load wz = -4 kN/m in global coordinates to beams within X = 0–4 m, Z = 7.2 m',actual)
        self.assertEqual(derive(text).recover(actual),text)
        self.assertTrue(load_sentences(actual,True))
        for broken in [actual.replace('kN/m','kN/ms'),actual.replace('wz = -4','value -4'),actual.replace('global','unknown')]:
            with self.assertRaises(AssertionError):load_sentences(broken,True)

    def test_identifier_lists_share_the_noun_and_recover(self):
        from .packets import public_wording
        from .language_audit import SHARED_PROSE
        import re
        text=public_wording('全局坐标系下的均布线荷载：构件 x0-0-1及构件 x0-2-1及构件 x0-2-3：wz = -25 kN/m。')
        actual=english(text)
        self.assertIn('to members x0-0-1, x0-2-1, and x0-2-3.',actual)
        self.assertEqual(derive(text).recover(actual),text)
        for bad in ['Apply a uniform line load to (all beams)', '线荷载作用于（全部梁）', 'member a and member b', 'members a and member b', '构件 a 及构件 b']:
            self.assertTrue(any(re.search(p,bad) for p in SHARED_PROSE.values()),bad)
        for good in [actual,text]:
            for key in ['awkward_load_target','repeated_target_noun']:self.assertNotRegex(good,SHARED_PROSE[key])
        from .drawing_reader import member_selector
        model=factory.build_model('space_frame',0);ids=[e['id'] for e in model['elements'][:3]]
        self.assertEqual(member_selector(model)('构件 '+'、'.join(ids)),set(ids))
        self.assertEqual(public_wording('除构件 a、构件 b 外的梁'),'除构件 a、b 外的梁')

    def test_load_parser_rejects_missing_direction_and_glued_units(self):
        prefix='工况 D 为恒载工况。\n\n在构件 M001上作用全局坐标系下的均布线荷载：'
        for value in ['wz = -8 kN/ms','8 kN/m','wz = -8 kN']:
            with self.assertRaises(AssertionError):loads(prefix+value+'。')
        self.assertEqual(loads(prefix+'wz = -8 kN/m。')[0]['loads'][0]['wz'],-8)

    def test_coordinate_point_is_one_object_in_a_nodal_load_list(self):
        text='在 1 层 1 轴节点、1 层 2 轴节点、标高 3.2 m、X = 12.2 m 处各作用全局坐标系下的集中荷载：Fx = 6 kN。'
        actual=english(text)
        self.assertIn('; the point at elevation 3.2 m, X = 12.2 m:',actual)
        self.assertNotIn('and the point at X',actual)
        self.assertEqual(derive(text).recover(actual),text)

    def test_all_support_masks_are_explicit_and_exact(self):
        for i in range(64):
            mask=[bool(i&(1<<j)) for j in range(6)]
            for spatial in [False,True]:
                kind=support_kind({'restraints':mask},spatial)
                text=restraint_description(mask,kind)
                self.assertEqual(decode_support(text,spatial),mask)
                self.assertEqual(derive(text).recover(english(text)),text)
        self.assertIsNone(support_kind({'restraints':[False,True,True,False,False,False]},False))
        with self.assertRaises(AssertionError):decode_support('约束 uz，放开 ux、ry',False)

    def test_density_is_required_even_without_self_weight(self):
        m=factory.build_model('beam',0);m['analysis_control']['self_weight']=False
        text=model_notes(m)
        self.assertIn('ρ = 7850 kg/m³',text)
        bad=deepcopy(m);bad['materials'][0].pop('rho')
        with self.assertRaises(AssertionError):physical_model(bad,m,'missing density')

    def test_literal_revision_reads_the_published_load_and_material_values(self):
        m=factory.build_model('beam',0)
        c=m['load_cases'][0];cid=c['id'];old=c['loads'][0]['wz']
        text=f'将 {cid} 工况中的外加荷载乘以 1.7。'
        got=apply_revision(m,text,{'t1':m})
        self.assertAlmostEqual(got['load_cases'][0]['loads'][0]['wz'],old*1.7)
        changed=apply_revision(m,text.replace('1.7','2.2'),{'t1':m})
        self.assertAlmostEqual(changed['load_cases'][0]['loads'][0]['wz'],old*2.2)
        mid=m['materials'][0]['id'];got=apply_revision(m,f'将材料 {mid} 的 E 改为 180000 MPa。',{'t1':m})
        self.assertEqual(got['materials'][0]['E'],180000)
        self.assertAlmostEqual(got['materials'][0]['G'],180000/(2*(1+m['materials'][0]['nu'])))
        self.assertEqual(combinations('荷载组合 REVERSE：1.0D − 0.5W。'),[{'id':'REVERSE','factors':{'D':1.,'W':-.5}}])

    def test_isolated_high_node_is_not_a_roof_strip_endpoint(self):
        m={'nodes':[{'id':'a','x':0.,'y':0.,'z':5.},{'id':'b','x':5.,'y':0.,'z':5.},{'id':'isolated','x':0.,'y':4.,'z':5.}]}
        self.assertEqual(wind_nodes(m),['a','b'])
        m['nodes'][-1]['z']=9.
        self.assertEqual(wind_nodes(m),['a','b'])

    def test_load_comparison_orders_by_target_before_rounded_values(self):
        from .packet_audit import compare
        a=[{'id':'Q','loads':[{'type':'nodal','node':'a','fz':-1.0000000000001},{'type':'nodal','node':'b','fz':-1.}]}]
        b=[{'id':'Q','loads':[{'type':'nodal','node':'a','fz':-1.},{'type':'nodal','node':'b','fz':-1.0000000000001}]}]
        compare(normalized_loads(a),normalized_loads(b))
        b[0]['loads'][0]['node']='wrong'
        with self.assertRaises(AssertionError):compare(normalized_loads(a),normalized_loads(b))

    def test_conflicting_type_prose_is_detected_even_with_a_schedule(self):
        m=factory.build_model('frame',0)
        next(e for e in m['elements'] if e['type']=='column')['type']='truss'
        result=check_scope('## 结构概况\n\n竖直杆件为柱，其余杆件为梁。',{'structure':m})
        self.assertFalse(result['passed'])
        self.assertEqual(result['hits'][0]['check'],'member_type_prose')
