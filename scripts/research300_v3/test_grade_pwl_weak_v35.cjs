'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {collection,sha}=require('./test-support-v32.cjs'),{codeBinding}=require('./code-closure-v35.cjs');
const {grade}=require('./grade_pwl_weak_v35.cjs');
function fixture(t){
 const f=collection(t),edition=path.join(f.root,'edition');fs.mkdirSync(edition);
 fs.writeFileSync(path.join(edition,'ref.json'),JSON.stringify(f.ref));
 const cases=[];
 for(const family of ['STD','MM','INT'])for(let i=1;i<=100;i++){
  const count=family==='INT'?(i<=10?2:i<=30?3:4):1;
  cases.push({id:'V3-'+family+'-'+String(i).padStart(3,'0'),engine:'OpenSees',family,language:'en',level:i<=10?'L1':i<=30?'L2':i<=70?'L3':'L4',analysis:'static',turns:Array.from({length:count},(_,j)=>({id:'t'+(j+1),private:'ref.json'}))});
 }
 const manifest={cases,files:[{path:'ref.json',sha256:sha(fs.readFileSync(path.join(edition,'ref.json')))}]};
 fs.writeFileSync(path.join(edition,'manifest.json'),JSON.stringify(manifest));
 const ids=[f.caseId,'V3-STD-099'],original=f.index.turns[0];
 f.index.turns=[original,{caseId:ids[1],turnId:'t1',captureComplete:true,environmentStatus:'ready',candidateStatus:'candidate_failed',currentJobIds:[]}];
 const reg=f.put('preregistration.json',{models:['gpt-6.1-sol','gpt-6-luna','gpt-5.6-luna'],sampleCaseIds:ids,rerunCaseIds:ids});
 const runtime=f.put('runtime-pin.json',{commit:f.options.sutCommit});
 const authority=f.put('pilot-authority.json',{registrationSha256:reg.sha256,runtimePinSha256:runtime.sha256,caseIds:ids,model:'gpt-6-luna',sutCommit:f.options.sutCommit});
 const binding=f.put('binding.json',{sutCommit:f.options.sutCommit,evaluationCode:codeBinding(),controllerCode:{}});
 const spec={kind:'research300-v32-codex-full-specification',formalComparisonScore:false,scope:'v5-pwl-weak',inputProtocol:f.options.inputProtocol,sourceBinding:binding,sutCommit:f.options.sutCommit,editionManifestSha256:sha(fs.readFileSync(path.join(edition,'manifest.json'))),cases:ids,plannedTurns:2,model:'gpt-6-luna',reasoningEffort:'high',workers:4,modelConcurrency:4,pilotAuthority:authority,budget:{wallTimeSecondsPerTurn:1800,nativeAttemptsPerTurn:128,toolCallsPerTurn:200}};
 const pin={kind:'research300-v32-codex-full-operator-pin',formalComparisonScore:false,sourceBinding:binding},pinPath=f.root+'-pin.json',gatePath=f.root+'-gate.json';
 t.after(()=>{fs.rmSync(pinPath,{force:true});fs.rmSync(gatePath,{force:true});});
 const gate={allNewTurnsSealed:true,answersReadBeforeSeal:false,registrationSha256:reg.sha256};
 function seal(){
  pin.specification=f.put('specification.json',spec);f.index.editionManifestSha256=spec.editionManifestSha256;f.index.executionSpecificationSha256=pin.specification.sha256;
  pin.index=f.put('index.json',f.index);pin.inventory=f.put('inventory.json',{files:[...Object.values(f.entry.files),original.answer]});fs.writeFileSync(pinPath,JSON.stringify(pin));
  const pinSha256=sha(fs.readFileSync(pinPath));gate.scopes=[{operatorPinSha256:pinSha256}];fs.writeFileSync(gatePath,JSON.stringify(gate));
  return {edition,controlRoot:f.root,pinPath,pinSha256,inspectionGate:gatePath,inspectionGateSha256:sha(fs.readFileSync(gatePath))};
 }
 return {f,spec,gate,seal};
}
test('weaker-model scope preserves real numerical verification and failed denominator',t=>{const x=fixture(t),r=grade(x.seal());assert.equal(r.plannedTurns,2);assert.equal(r.counts.passed,1);assert.equal(r.counts.candidate_failure,1);assert.equal(r.formalComparisonScore,false);});
test('unsealed batch blocks inspection',t=>{const x=fixture(t);x.gate.allNewTurnsSealed=false;assert.throws(()=>grade(x.seal()));});
test('model cannot change after preregistration',t=>{const x=fixture(t);x.spec.model='gpt-5.6-luna';assert.throws(()=>grade(x.seal()));});
test('budget remains fixed for weaker models',t=>{const x=fixture(t);x.spec.budget.nativeAttemptsPerTurn=129;assert.throws(()=>grade(x.seal()),/FIXED_PILOT_CONFIGURATION_REQUIRED/);});
test('commercial and local models share four slots',t=>{const x=fixture(t);x.spec.modelConcurrency=5;assert.throws(()=>grade(x.seal()),/FOUR_MODEL_SLOTS_REQUIRED/);});
test('missing selected capture stays a coverage error',t=>{const x=fixture(t);x.f.index.turns.pop();assert.throws(()=>grade(x.seal()),/FULL_TURN_COVERAGE_REQUIRED/);});
