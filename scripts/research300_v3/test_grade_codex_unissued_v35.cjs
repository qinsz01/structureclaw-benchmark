'use strict';
// Synthetic verifier fixtures; no model calls, native runs, or benchmark scores.
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {collection,sha}=require('./test-support-v32.cjs');const {codeBinding}=require('./code-closure-v35.cjs');
const {compiledGrade}=require('./grade_codex_unissued_v35.cjs');
function fixture(t){
 const f=collection(t),edition=path.join(f.root,'edition');fs.mkdirSync(edition);fs.writeFileSync(path.join(edition,'ref.json'),JSON.stringify(f.ref));
 const cases=[];
 for(const family of ['STD','MM','INT'])for(let i=1;i<=100;i++){
  const count=family==='INT'?(i<=10?2:i<=30?3:4):1;
  cases.push({id:'V3-'+family+'-'+String(i).padStart(3,'0'),engine:'OpenSees',family,split:'test',language:'en',level:i<=30?'L1':'L3',analysis:'static',turns:Array.from({length:count},(_,j)=>({id:'t'+(j+1),private:'ref.json'}))});
 }
 cases.find(c=>c.id===f.caseId).level='L3';cases.find(c=>c.id==='V3-STD-031').level='L1';
 const manifest={cases,files:[{path:'ref.json',sha256:sha(fs.readFileSync(path.join(edition,'ref.json')))}]};fs.writeFileSync(path.join(edition,'manifest.json'),JSON.stringify(manifest));
 const ids=[f.caseId,'V3-STD-099'],original=f.index.turns[0];f.index.turns=[original,{caseId:ids[1],turnId:'t1',captureComplete:true,environmentStatus:'ready',candidateStatus:'candidate_failed',currentJobIds:[]}];
 const binding=f.put('binding.json',{sutCommit:f.options.sutCommit,evaluationCode:codeBinding(),controllerCode:{}});
 const spec={kind:'research300-v32-codex-full-specification',formalComparisonScore:false,scope:'v5-unissued-continuation',inputProtocol:f.options.inputProtocol,sourceBinding:binding,sutCommit:f.options.sutCommit,editionManifestSha256:sha(fs.readFileSync(path.join(edition,'manifest.json'))),cases:ids,plannedTurns:2,model:'gpt-6.1-sol',reasoningEffort:'high',workers:4,budget:{wallTimeSecondsPerTurn:1800,nativeAttemptsPerTurn:128,toolCallsPerTurn:200}};
 const pin={kind:'research300-v32-codex-full-operator-pin',formalComparisonScore:false,sourceBinding:binding},pinPath=f.root+'-pin.json';t.after(()=>fs.rmSync(pinPath,{force:true}));
 function seal(){pin.specification=f.put('specification.json',spec);f.index.editionManifestSha256=spec.editionManifestSha256;f.index.executionSpecificationSha256=pin.specification.sha256;pin.index=f.put('index.json',f.index);pin.inventory=f.put('inventory.json',{files:[...Object.values(f.entry.files),original.answer]});fs.writeFileSync(pinPath,JSON.stringify(pin));return{edition,controlRoot:f.root,pinPath,pinSha256:sha(fs.readFileSync(pinPath))};}
 return {f,spec,ids,seal};
}
test('scope adaptation preserves real numerical verification and both issued denominators',t=>{const x=fixture(t),r=compiledGrade(x.ids)(x.seal());assert.equal(r.plannedTurns,2);assert.equal(r.counts.passed,1);assert.equal(r.counts.candidate_failure,1);assert.equal(r.formalComparisonScore,false);});
test('adapted scope still rejects altered budgets',t=>{const x=fixture(t);x.spec.budget.nativeAttemptsPerTurn=129;assert.throws(()=>compiledGrade(x.ids)(x.seal()),/FIXED_PILOT_CONFIGURATION_REQUIRED/);});
test('adapted scope still rejects missing capture records',t=>{const x=fixture(t);x.f.index.turns.pop();assert.throws(()=>compiledGrade(x.ids)(x.seal()),/FULL_TURN_COVERAGE_REQUIRED/);});
test('unapproved cases cannot be added to the selected specification',t=>{const x=fixture(t);x.spec.cases.push('V3-STD-098');assert.throws(()=>compiledGrade(x.ids.slice(0,2))(x.seal()),/FIXED_LEVEL_SCOPE_COVERAGE_REQUIRED/);});

test('uniform repair scope preserves both real numerical outcomes',t=>{
 const x=fixture(t);x.spec.scope='v5-prompt-repair';
 const r=compiledGrade(x.ids,undefined,'v5-prompt-repair')(x.seal());
 assert.equal(r.counts.passed,1);assert.equal(r.counts.candidate_failure,1);assert.equal(r.plannedTurns,2);
});
test('repair adaptation does not authorize another capture scope',t=>{
 const x=fixture(t);
 assert.throws(()=>compiledGrade(x.ids,undefined,'v5-prompt-repair')(x.seal()),/FULL_SPECIFICATION_REQUIRED/);
});
