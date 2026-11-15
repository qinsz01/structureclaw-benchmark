from copy import deepcopy
import unittest

from .languages import derive,english,polish
from .scope_audit import check_scope
from .support import factory
from .wording_audit import check_wording,TRANSFER


class WordingAudit(unittest.TestCase):
    def test_numbering_categories_are_checked_against_geometry(self):
        model=factory.build_model('beam',0)
        model['nodes'][1]['restraints'][2]=True
        for text in ['先对悬挑端点编号。','先将屋脊节点编号。','构件先柱、再梁，依次编号。','先编下弦、再上弦，依次编号。']:
            self.assertGreater(check_wording(text,{'structure':model})['counts']['numbering_categories'],0)
        self.assertTrue(check_wording('梁从左到右，依次编号。',{'structure':model})['passed'])

    def test_scope_and_case_order_are_literal(self):
        ms={'primary':factory.build_model('space_frame',0),'upper':factory.build_model('beam',0)}
        text='## 支座与连接\n\n### 上部梁\n\n所有节点均约束 uy、rx、rz，平面内约束按图示支座采用。'
        self.assertEqual(check_wording(text,ms)['counts']['upper_beam_restraint_object'],1)
        text=text.replace('所有节点','上部梁各节点')
        self.assertTrue(check_wording(text,ms)['passed'])
        self.assertTrue(check_scope(text,ms)['passed'])
        loads='工况 D 为恒载工况。\n\n工况 W 为风荷载工况。\n\n工况 Q 为活载工况。'
        self.assertEqual(check_wording(loads,ms)['counts']['load_case_order'],1)
        self.assertTrue(check_wording('工况 D 为恒载工况。\n\n工况 Q 为活载工况。\n\n工况 W 为风荷载工况。',ms)['passed'])

    def test_colon_and_transfer_wording_roundtrip(self):
        text='西区（X = 0~8.6 m）：Y 向受荷宽度为 3 m，D、Q、W 面荷载分别为 2、3、4 kN/m²。'
        actual=english(text)
        self.assertNotIn(': The',actual)
        self.assertEqual(polish('Moment: My = 2 kN·m. Source: Luoyang.'),'Moment: My = 2 kN·m. Source: Luoyang.')
        self.assertEqual(derive(text).recover(actual),text)
        self.assertEqual(check_wording('',{},english_text='West zone: The width is 3 m.')['counts']['colon_lowercase'],1)
        self.assertTrue(check_wording('',{},english_text='Force: Fx = 3 kN.\nRun:\n```sh\npython3 analyze.py\n```\nBuild the model.')['passed'])
        text='主体另受独立的 W 工况设备力，位置 X = 5 m，Fx = 10 kN；'+TRANSFER+'，保持合力和一阶矩。'
        self.assertEqual(derive(text).recover(english(text)),text)
        ref={'kind':'project','primaryTemplate':{'nodes':[{'id':'a','x':0},{'id':'b','x':10}]},'interface':[{'primaryJoint':'a'},{'primaryJoint':'b'}],'loadRules':{'equipmentAction':{'positionX':5}}}
        self.assertTrue(check_wording(text,{},ref)['passed'])
        for x in [-1,11]:
            changed=deepcopy(ref);changed['loadRules']['equipmentAction']['positionX']=x
            self.assertEqual(check_wording(text,{},changed)['counts']['transfer_joint_wording'],1)
        self.assertEqual(check_wording(text.replace(TRANSFER,'按到相邻两个接口的线性距离权重分配'),{},ref)['counts']['transfer_joint_wording'],1)
