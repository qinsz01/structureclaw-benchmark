'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {grade,codeBinding}=require('./grade_candidate_v35.cjs');
const {collection,sha}=require('./test-support-v32.cjs');
function setup(t){
 const f=collection(t),edition=path.join(f.root,'edition');fs.mkdirSync(edition);
 const ref=Buffer.from(JSON.stringify(f.ref));fs.writeFileSync(path.join(edition,'reference.json'),ref);
 const c={id:f.caseId,engine:'OpenSees',family:'STD',level:'L1',analysis:'static',turns:[{id:'t1',private:'reference.json'}]};
 const manifest={cases:[c],files:[{path:'reference.json',sha256:sha(ref)}]};
 function manifestSeal(){
  const bytes=Buffer.from(JSON.stringify(manifest));fs.writeFileSync(path.join(edition,'manifest.json'),bytes);
  f.index.editionManifestSha256=sha(bytes);f.options.editionManifestSha256=sha(bytes);f.pin();
  return sha(bytes);
 }
 const hash=manifestSeal(),readiness={kind:'research300-v3-static-readiness',schemaVersion:1,editionManifestSha256:hash,
  sutCommit:f.options.sutCommit,inputProtocol:f.options.inputProtocol,executionSpecificationSha256:f.options.executionSpecificationSha256,
  evaluationCode:codeBinding(),cases:[{caseId:f.caseId,status:'conditional',reasonCodes:['SCORING_REVISION_NOT_RUNTIME_QUALIFIED']}],
  formalExperimentReady:false,runtimeQualification:null};
 function run(provisional=false){
  const pin=f.put('readiness.json',readiness);
  return grade({edition,controlRoot:f.root,indexPath:f.options.indexPath,indexSha256:f.options.indexSha256,
   readinessPath:path.join(f.root,pin.path),readinessSha256:pin.sha256,provisional});
 }
 return {...f,edition,manifest,manifestSeal,readiness,run};
}
test('unqualified revision cannot produce a formal score, even with a static readiness flag',t=>{
 const f=setup(t);f.readiness.formalExperimentReady=true;f.readiness.cases[0].status='ready';
 const r=f.run();assert.equal(r.counts.needs_review,1);assert.equal(r.qualifiedPassRate,null);assert.equal(r.formalComparisonScore,false);
});
test('provisional successful evaluation retains the issued denominator without granting qualification',t=>{
 const f=setup(t),r=f.run(true);assert.equal(r.counts.passed,1);assert.equal(r.issuedTurns,1);
 assert.equal(r.formalComparisonScore,false);assert.equal(r.qualifiedPassRate,null);
});
test('blocked and ungradable issued turns stay in the denominator',t=>{
 const f=setup(t);f.manifest.cases[0].turns.push({id:'t2',private:'reference.json'});
 f.readiness.editionManifestSha256=f.manifestSeal();
 const r=f.run(true);assert.equal(r.issuedTurns,2);assert.equal(r.counts.passed,1);assert.equal(r.counts.ungradable_evidence,1);
 f.readiness.cases[0].reasonCodes.push('DESIGNATED_ENGINE_AVAILABILITY_NOT_ATTESTED');
 const blocked=f.run(true);assert.equal(blocked.issuedTurns,2);assert.equal(blocked.counts.blocked_configuration,2);
 assert.equal(blocked.qualifiedPassRate,null);
});
test('a changed frozen reference or scoring dependency invalidates the prepared run',t=>{
 const f=setup(t);f.readiness.evaluationCode['evaluate-v35.cjs']='0'.repeat(64);
 assert.throws(()=>f.run(true),/READINESS_SCORING_CODE_CHANGED/);
 f.readiness.evaluationCode=codeBinding();fs.appendFileSync(path.join(f.edition,'reference.json'),' ');
 assert.throws(()=>f.run(true),/FROZEN_EDITION_CHANGED/);
});
test('index corruption is evidence loss and never charged as candidate failure',t=>{
 const f=setup(t);fs.appendFileSync(path.join(f.root,'index.json'),' ');const r=f.run(true);
 assert.equal(r.counts.ungradable_evidence,1);assert.equal(r.counts.candidate_failure,0);
});
test('a completed malformed answer is an attributable candidate failure',t=>{
 const f=setup(t);f.index.turns[0].answer=f.put('answer.json',Buffer.from('invalid JSON'));f.pin();
 const r=f.run(true);assert.equal(r.counts.candidate_failure,1);assert.equal(r.counts.ungradable_evidence,0);
});
test('old qualification totals cannot qualify modified scorer code',t=>{
 const f=setup(t);f.readiness.runtimeQualification=f.put('old-qualification.json',{
  kind:'research300-v3-policy-qualification',revision:'v3.2',allPassed:true,manifestSha256:f.readiness.editionManifestSha256,
  inputProtocol:f.options.inputProtocol,positiveTurns:560,positivePassed:560,controls:6591,controlsPassed:6591,evaluationCode:{}});
 const r=f.run();assert.equal(r.runtimeQualification,'not-run');assert.equal(r.formalComparisonScore,false);
});

test('authenticated v3.5 policy can qualify; v3.2 with identical current hashes cannot',t=>{
 const f=setup(t);f.readiness.cases[0].status='ready';f.readiness.cases[0].reasonCodes=[];f.readiness.formalExperimentReady=true;
 const names=['audit-metadata-equivalence','unknown-audit-fields','physical-input-strictness','controlled-capture-identity','native-execution-bindings','failure-attribution','verbatim-public-delivery'];
 const qualify=revision=>{f.readiness.runtimeQualification=f.put('policy-'+revision+'.json',{
  kind:'research300-v3-policy-qualification',revision,allPassed:true,manifestSha256:f.readiness.editionManifestSha256,
  inputProtocol:f.options.inputProtocol,positiveTurns:560,positivePassed:560,controls:6591,controlsPassed:6591,evaluationCode:codeBinding(),
  controlFamilies:Object.fromEntries(names.map(name=>[name,{executed:1,failed:0}]))});};
 qualify('v3.5');let r=f.run();assert.equal(r.runtimeQualification,'qualified');assert.equal(r.counts.passed,1);assert.equal(r.formalComparisonScore,true);
 qualify('v3.2');r=f.run();assert.equal(r.runtimeQualification,'not-run');assert.equal(r.counts.needs_review,1);assert.equal(r.formalComparisonScore,false);
});

test('oversized evidence affects its turn only; the next issued turn is graded',t=>{
 const f=setup(t),answer=f.index.turns[0].answer;
 const fd=fs.openSync(path.join(f.root,'too-large.json'),'w');fs.ftruncateSync(fd,256*1024*1024+1);fs.closeSync(fd);
 const bad={path:'too-large.json',sha256:'a'.repeat(64)};
 f.index.turns[0].answer=bad;
 f.index.turns.push({...f.index.turns[0],turnId:'t2',answer,currentJobIds:[]});
 f.manifest.cases[0].turns.push({id:'t2',private:'reference.json'});
 f.readiness.editionManifestSha256=f.manifestSeal();
 const r=f.run(true);
 assert.equal(r.issuedTurns,2);assert.equal(r.counts.ungradable_evidence,1);assert.equal(r.counts.passed,1);
 assert.deepEqual(r.rows[0].reasonCodes,['EVIDENCE_TOO_LARGE']);
 const {auditInventory}=require('./inventory-v35.cjs');
 const errors=auditInventory(f.root,{files:[bad,answer]},f.index);
 assert.deepEqual([...errors.keys()],[f.caseId+'/t1']);
});

test('bounded reader authenticates small evidence and rejects changed seals',t=>{
 const f=setup(t),{readSealed}=require('./controlled-evidence-v35.cjs');
 const d=f.put('small.json',Buffer.from('{}'));
 assert.equal(readSealed(f.root,d).toString(),'{}');
 assert.throws(()=>readSealed(f.root,{...d,sha256:'0'.repeat(64)}),e=>e.code==='EVIDENCE_HASH_MISMATCH');
});

test('oversized attempt logs belong to their issued turn without a job or answer identity',t=>{
 const f=setup(t),{auditInventory}=require('./inventory-v35.cjs');
 const name=`runs/${f.caseId}/t1/attempts/a01/events.jsonl`,file=path.join(f.root,name);
 fs.mkdirSync(path.dirname(file),{recursive:true});
 const fd=fs.openSync(file,'w');fs.ftruncateSync(fd,256*1024*1024+1);fs.closeSync(fd);
 const good=f.put(`runs/${f.caseId}/t2/attempts/a01/events.jsonl`,Buffer.from('{}\n'));
 f.index.turns.push({...f.index.turns[0],turnId:'t2',currentJobIds:[]});
 const errors=auditInventory(f.root,{files:[{path:name,sha256:'a'.repeat(64)},good]},f.index);
 assert.deepEqual([...errors.keys()],[f.caseId+'/t1']);
 assert.equal(errors.get(f.caseId+'/t1').code,'EVIDENCE_TOO_LARGE');
});

test('corrupt global or unissued capture artifacts still reject the inventory',t=>{
 const f=setup(t),{auditInventory}=require('./inventory-v35.cjs');
 for(const name of ['global-controller.json',`runs/${f.caseId}/t9/attempts/a01/events.jsonl`]){
  const d=f.put(name,Buffer.from('{}'));
  assert.throws(()=>auditInventory(f.root,{files:[{...d,sha256:'0'.repeat(64)}]},f.index),
   e=>e.code==='EVIDENCE_HASH_MISMATCH');
 }
});
