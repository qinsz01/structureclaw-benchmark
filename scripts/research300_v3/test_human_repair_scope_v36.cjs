'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),os=require('os'),path=require('path'),crypto=require('crypto');
const {repairCases}=require('./grade_human_v36.cjs');
test('repair grading accepts only a pinned subset after the original 36-turn seal',()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'v36-repair-scope-'));
 try{
  const write=(name,value)=>{const p=path.join(root,name),bytes=JSON.stringify(value);fs.writeFileSync(p,bytes);return {path:p,sha256:crypto.createHash('sha256').update(bytes).digest('hex')};};
  const cases=Array.from({length:18},(_,i)=>'V3-STD-'+String(i+1).padStart(3,'0')).map(id=>({id:id+'-M'})),ids=[cases[2].id,cases[5].id];
  const pin=write('pin.json',{kind:'research300-v32-codex-full-operator-pin',formalComparisonScore:false});
  const gate={allNewTurnsSealed:true,answersReadBeforeSeal:false,registrationSha256:'a'.repeat(64),scopes:[{operatorPinSha256:pin.sha256,turns:36}]};
  const repair={affectedCaseIds:ids,originalRegistrationSha256:'a'.repeat(64),originalOperatorPin:pin,originalInspectionGate:write('gate.json',gate),affectedEvidenceAudit:write('audit.json',{originalCaseIds:cases.map(c=>c.id),affectedCaseIds:ids})};
  const reg={kind:'v3-v6-l4-human-repair-preregistration',rerunCaseIds:ids,repair};
  assert.deepEqual(repairCases(reg,cases).map(c=>c.id),ids);
  repair.originalInspectionGate=write('gate.json',{...gate,allNewTurnsSealed:false});assert.throws(()=>repairCases(reg,cases),/ORIGINAL_36_SEAL_REQUIRED/);
  repair.originalInspectionGate=write('gate.json',gate);reg.rerunCaseIds=[...ids,cases[8].id];repair.affectedCaseIds=reg.rerunCaseIds;assert.throws(()=>repairCases(reg,cases),/REPAIR_AUDIT_SCOPE_MISMATCH/);
 }finally{fs.rmSync(root,{recursive:true});}
});
