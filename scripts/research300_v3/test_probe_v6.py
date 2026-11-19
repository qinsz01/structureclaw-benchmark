"""Code-value controls and drawing-contract regressions for the small probe."""
import math
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from .norms_v6 import mu_z,phi_table_value,combinations,PHI_A,PHI_B
from .probe_v6 import validate_packet,issued_attachments
from .audit_probe_v6 import preserved
from copy import deepcopy


class NormValues(unittest.TestCase):
    def test_wind_height_uses_the_adopted_printed_table_interpolation(self):
        self.assertEqual(mu_z(2),1.)
        self.assertEqual(mu_z(10),1.)
        self.assertEqual(mu_z(15),1.13)
        self.assertAlmostEqual(mu_z(22.8),1.2748)
        self.assertNotAlmostEqual(mu_z(22.8),(22.8/10)**.3,places=6)
        for bad in (-1,51,float('inf')):
            with self.assertRaises(ValueError):mu_z(bad)

    def test_phi_uses_printed_values_and_upper_neighbor_choice(self):
        self.assertEqual((len(PHI_A),len(PHI_B)),(250,251))
        self.assertEqual(phi_table_value(100,'a'),.637)
        self.assertEqual(phi_table_value(100,'b'),.555)
        self.assertEqual(phi_table_value(100.01,'a'),.630)
        # These entries differ in an online image transcription; the original
        # printed standard and separately transcribed table agree on them.
        for curve,lam,value in (('a',6,.998),('a',15,.989),('a',227,.157),('b',22,.963),('b',92,.607)):
            self.assertEqual(phi_table_value(lam,curve),value)
        self.assertEqual(phi_table_value(250,'b'),.123)
        self.assertEqual(phi_table_value(246,'c'),.123)
        self.assertEqual(phi_table_value(250,'c'),.119)
        for lam,curve in ((250,'a'),(251,'b'),(251,'c'),(-1,'a'),(20,'d'),(math.nan,'a')):
            with self.assertRaises(ValueError):phi_table_value(lam,curve)

    def test_code_action_domains_do_not_use_old_factors(self):
        c=combinations()
        self.assertEqual(len(c),21)
        self.assertEqual(len({r['id'] for r in c}),21)
        ultimate=[r['factors'] for r in c if r['limitState']=='ULS']
        service=[r['factors'] for r in c if r['limitState']=='SLS']
        self.assertEqual(len(ultimate),14)
        self.assertEqual(len(service),7)
        self.assertTrue(all(f['D'] in (1.,1.3) for f in ultimate))
        self.assertTrue(all(f['D']==1. for f in service))
        self.assertTrue(any(f['Q']==0. and f['W']==-1.5 for f in ultimate))
        self.assertFalse(any(f['D']==1.2 or abs(f['W'])==1.4 for f in ultimate))
        self.assertFalse(any(f['Q']==1.5 for f in service))


class PublicPackets(unittest.TestCase):
    def test_image_only_delivery_preserves_the_issued_message_and_excludes_private(self):
        from .public_delivery_v36 import public_delivery,packet
        from .probe_v6 import sha
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);edition=root/'edition';public=edition/'cases/TEST/public/t1'
            public.mkdir(parents=True)
            (public/'sheet.png').write_bytes(b'public pixels')
            message='Original issued text\n数值仅见图纸。\n'
            (public/'user-message.txt').write_text(message)
            (public/'task.json').write_text(json.dumps(dict(attachments=['sheet.png'])))
            (edition/'private.json').write_text('protected reference')
            files=[dict(path=p.relative_to(edition).as_posix(),sha256=sha(p)) for p in edition.rglob('*') if p.is_file()]
            manifest=dict(cases=[dict(id='TEST',turns=[dict(id='t1',public='cases/TEST/public/t1')])],files=files)
            (edition/'manifest.json').write_text(json.dumps(manifest))
            delivery=public_delivery(edition,manifest);dest=root/'packet'
            packet(edition,delivery,'TEST','t1',dest)
            self.assertEqual((dest/'t1/user-message.txt').read_text(),message)
            self.assertEqual({p.relative_to(dest/'t1').as_posix() for p in (dest/'t1').rglob('*') if p.is_file()},
                             {'sheet.png','user-message.txt','task.json'})
            (public/'sheet.png').write_bytes(b'changed pixels')
            with self.assertRaisesRegex(AssertionError,'Public input changed'):
                packet(edition,delivery,'TEST','t1',root/'second')

    def test_source_structure_is_retained_while_section_properties_can_change(self):
        model={'nodes':[{'id':'a','x':0.,'y':0.,'z':0.,'restraints':[True]*6}],
               'elements':[],'materials':[{'id':'S','E':206000.}],
               'sections':[{'id':'B','properties':{'A':.01}}]}
        before={'kind':'project','integration':'one-way','primaryTemplate':model,'upperTemplate':deepcopy(model)}
        after=deepcopy(before)
        after['primaryTemplate']['sections'][0]['properties']['A']=.02
        self.assertEqual(preserved(before,after),[])
        after['primaryTemplate']['nodes'][0]['x']=.001
        self.assertIn('primary: geometry/support/material/axes',preserved(before,after))
        after=deepcopy(before);after['upperTemplate']['materials'][0]['E']=30000.
        self.assertIn('upper: geometry/support/material/axes',preserved(before,after))

    def test_drawing_packet_requires_existing_attachments_and_no_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'sheet.png').touch()
            task={'attachments':['sheet.png']}
            (p/'task.json').write_text(json.dumps(task))
            validate_packet(p,'B')
            task['constraints']=[dict(id='stress',absoluteLimit=160,unit='MPa')]
            (p/'task.json').write_text(json.dumps(task))
            validate_packet(p,'B')
            with self.assertRaisesRegex(ValueError,'checking geometry'):validate_packet(p,'M')
            task.pop('constraints')
            task['attachments']=['nodes.csv']
            (p/'task.json').write_text(json.dumps(task))
            with self.assertRaisesRegex(ValueError,'Attachment'):validate_packet(p,'B')
            (p/'nodes.csv').touch()
            task['attachments']=issued_attachments(p)
            (p/'task.json').write_text(json.dumps(task))
            with self.assertRaisesRegex(ValueError,'only in drawing'):validate_packet(p,'B')
            (p/'nodes.csv').unlink()
            task.update(attachments=issued_attachments(p),metricScopes={})
            (p/'task.json').write_text(json.dumps(task))
            with self.assertRaisesRegex(ValueError,'checking geometry'):validate_packet(p,'B')

    def test_code_packet_rejects_the_obsolete_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'tool-contract.md').write_text('Use the issued task.json requirements.')
            (p/'task.json').write_text(json.dumps({'attachments':issued_attachments(p)}))
            validate_packet(p,'A')
            (p/'tool-contract.md').write_text('SERVICE/WIND/REVERSE; with all three combinations')
            with self.assertRaisesRegex(ValueError,'obsolete'):validate_packet(p,'A')


class DispatchScope(unittest.TestCase):
    def test_dispatch_requires_all_48_accepted_before_selecting_any_turn(self):
        from .run_probe_v36 import selected
        from .probe_v6 import sha
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'acceptance.json'
            accepted=dict(all48Accepted=True,actualVisualReviewComplete=True,
                          normativeReviewComplete=True,candidateCalls=0)
            p.write_text(json.dumps(accepted))
            ids=[f'V3-STD-{i:03}-{v}' for i in range(1,13) for v in 'ABCM']
            edition=Path(tmp)/'edition';edition.mkdir();(edition/'manifest.json').write_text(json.dumps({'cases':[{'id':cid} for cid in ids]}))
            reg=dict(edition=str(edition),rerunCaseIds=ids,acceptance=dict(path=str(p),sha256=sha(p)),referenceRuntime={})
            with patch('subprocess.check_call') as checked:
                self.assertEqual(selected(reg,'gpt-6.1-sol'),ids)
                checked.assert_called_once()
                for field,value in [('all48Accepted',False),('actualVisualReviewComplete',False),
                                    ('normativeReviewComplete',False),('candidateCalls',1)]:
                    p.write_text(json.dumps({**accepted,field:value}));reg['acceptance']['sha256']=sha(p)
                    with self.assertRaises(AssertionError):selected(reg,'gpt-6.1-sol')
                p.write_text(json.dumps(accepted));reg['acceptance']['sha256']=sha(p)
                for model,phase in [('gpt-6-luna','all'),('gpt-6.1-sol','smoke')]:
                    with self.assertRaises(AssertionError):selected(reg,model,phase)
                reg['rerunCaseIds']=ids[:-1]
                with self.assertRaises(AssertionError):selected(reg,'gpt-6.1-sol')


if __name__=='__main__':unittest.main()
