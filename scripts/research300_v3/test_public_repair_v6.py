import tempfile
import unittest
import json
from pathlib import Path
from .probe_cm_v6 import csv_file,validate_c_equipment,conditions,contract,report_example,validate_cm_contract,validate_equipment_path
from .probe_v6 import drawing_text,reference_lateral_definition,validate_b_lateral_definition


class PublicRepair(unittest.TestCase):
    def test_equipment_primary_load_path_is_explicit_in_both_languages(self):
        ref={'probeVariant':'C','primaryTemplate':{'materials':[{'type':'steel'}]}}
        with tempfile.TemporaryDirectory() as root:
            for language in ['en','zh']:
                text=conditions(ref,language)
                clause='nearest primary interface joints on either side' if language=='en' else '两侧最近的主体接口节点'
                for name in ['engineering-brief.md','user-message.txt']:(Path(root)/name).write_text(text)
                validate_equipment_path(root,language)
                for name in ['engineering-brief.md','user-message.txt']:
                    p=Path(root)/name;p.write_text(text.replace(clause,''))
                    with self.assertRaises(ValueError):validate_equipment_path(root,language)
                    p.write_text(text)

    def test_equipment_action_case_is_required_and_matches_the_issued_force(self):
        ref={'loadRules':{'equipmentAction':{'positionX':1.25,'fxKN':13.6}}}
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'equipment.csv'
            csv_file(p,['Action case','X (m)','Fx (kN)'],[['W',1.25,13.6]])
            validate_c_equipment(root,ref)
            for header,row in [(['X (m)','Fx (kN)'],[1.25,13.6]),
                               (['Action case','X (m)','Fx (kN)'],['Q',1.25,13.6]),
                               (['Action case','X (m)','Fx (kN)'],['W',1.25,13.7])]:
                csv_file(p,header,[row])
                with self.assertRaises(ValueError):validate_c_equipment(root,ref)

    def test_b_reference_horizontal_magnitude_is_explicit_in_both_languages(self):
        ref={'primaryTemplate':{'materials':[]},'upperTemplate':{'materials':[]},
             'metricSpecifications':{'primaryLateral':{'kind':'reference-displacement'}}}
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'engineering-brief.md'
            for language in ['en','zh']:
                text=drawing_text(ref,language)
                self.assertIn(reference_lateral_definition(language),text)
                p.write_text(text);validate_b_lateral_definition(root,ref,language)
                p.write_text(text.replace(reference_lateral_definition(language),''))
                with self.assertRaises(ValueError):validate_b_lateral_definition(root,ref,language)

    def test_c_case_assignment_does_not_change_m_wind_derivation(self):
        ref={'probeVariant':'C','primaryTemplate':{'materials':[{'type':'steel'}]}}
        for language,clause in [('en','The equipment horizontal resultant belongs to W'),('zh','设备水平合力归入 W')]:
            self.assertIn(clause,conditions(ref,language))
            self.assertNotIn(clause,conditions({**ref,'probeVariant':'M'},language))

    def test_repair_subset_requires_the_original_full_seal_and_immutable_scope(self):
        from .run_probe_v36 import repair_scope
        from .probe_v6 import sha
        full=[f'V3-STD-{i:03}-{v}' for i in range(1,13) for v in 'ABCM'];ids=[full[2],full[5]]
        with tempfile.TemporaryDirectory() as root:
            def write(name,obj):
                p=Path(root)/name;p.write_text(json.dumps(obj));return {'path':str(p),'sha256':sha(p)}
            pin=write('pin.json',{'kind':'research300-v32-codex-full-operator-pin','formalComparisonScore':False})
            gate={'allNewTurnsSealed':True,'answersReadBeforeSeal':False,'registrationSha256':'a'*64,
                  'scopes':[{'operatorPinSha256':pin['sha256'],'turns':48}]}
            repair={'affectedCaseIds':ids,'originalRegistrationSha256':'a'*64,'originalOperatorPin':pin,
                    'originalInspectionGate':write('gate.json',gate),
                    'affectedEvidenceAudit':write('audit.json',{'originalCaseIds':full,'affectedCaseIds':ids})}
            reg={'kind':'v3-v6-l4-probe-repair-preregistration','repair':repair,'rerunCaseIds':ids}
            self.assertEqual(repair_scope(reg,full),ids)
            repair['originalInspectionGate']=write('gate.json',{**gate,'allNewTurnsSealed':False})
            with self.assertRaises(AssertionError):repair_scope(reg,full)
            repair['originalInspectionGate']=write('gate.json',gate)
            expanded=[*ids,full[8]];reg['rerunCaseIds']=expanded;repair['affectedCaseIds']=expanded
            with self.assertRaises(AssertionError):repair_scope(reg,full)

    def test_cm_contract_defines_array_selection_scope_and_force_direction(self):
        with tempfile.TemporaryDirectory() as root:
            for integration in ['one-way','rigid']:
                ref={'integration':integration,'primitiveCases':['D','Q','W']}
                for language in ['en','zh']:
                    text=contract(ref,language);p=Path(root)/'tool-contract.md';p.write_text(text);validate_cm_contract(root,ref,language)
                    example=json.loads(report_example(ref,language).split('```json\n')[1].split('```')[0])
                    self.assertIsInstance(example['transfers'],list)
                    self.assertIsInstance(example['transfers'][0]['values'],list)
                    self.assertEqual(set(example['jobIdsByModel']),{'combined'} if integration=='rigid' else {'upper','primary'})
                    p.write_text(text.replace(report_example(ref,language),''))
                    with self.assertRaises(ValueError):validate_cm_contract(root,ref,language)


if __name__=='__main__':unittest.main()
