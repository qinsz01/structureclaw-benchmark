'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {grade}=require('./grade_probe_v36.cjs'),{codeBinding}=require('./code-closure-v36.cjs');
const runtime=require('./reference-runtime-v36.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function fixture(){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'v36-seal-control-')),control=path.join(root,'control'),edition=path.join(root,'edition');
 fs.mkdirSync(control);fs.mkdirSync(edition);
 const write=(dir,name,obj)=>{const bytes=Buffer.from(JSON.stringify(obj)+'\n');fs.writeFileSync(path.join(dir,name),bytes);return {path:name,sha256:sha(bytes)};};
 const cases=Array.from({length:12},(_,i)=>'V3-STD-'+String(i+1).padStart(3,'0')).flatMap(base=>[...'ABCM'].map(v=>({id:base+'-'+v,level:'L4',engine:'OpenSees',turns:[{id:'t1'}]})));
 const manifest=write(edition,'manifest.json',{cases,files:[]}),ids=cases.map(c=>c.id);
 const file={path:process.execPath,sha256:sha(fs.readFileSync(process.execPath))};
 const rt=write(root,'runtime.json',{kind:'v36-independent-reference-runtime',python:process.execPath,files:[file]});rt.path=path.join(root,rt.path);
 const reg=write(control,'preregistration.json',{manifestSha256:manifest.sha256,rerunCaseIds:ids,referenceRuntime:rt});
 const runtimePin=write(control,'runtime-pin.json',{}),sourceBinding=write(control,'source.json',{sutCommit:'test-sut',evaluationCode:codeBinding(),controllerCode:{}});
 const auth=write(control,'authority.json',{registrationSha256:reg.sha256,runtimePinSha256:runtimePin.sha256,caseIds:ids,model:'gpt-6.1-sol',phase:'all',sutCommit:'test-sut'});
 const specification=write(control,'spec.json',{kind:'research300-v32-codex-full-specification',formalComparisonScore:false,scope:'v6-l4-probe',inputProtocol:'verbatim-public-v3.2',sourceBinding,sutCommit:'test-sut',editionManifestSha256:manifest.sha256,pilotAuthority:auth,model:'gpt-6.1-sol',reasoningEffort:'high',workers:4,budget:{wallTimeSecondsPerTurn:1800,nativeAttemptsPerTurn:128,toolCallsPerTurn:200},plannedTurns:48,cases:ids});
 const inventory=write(control,'inventory.json',{files:[]});
 // Deliberately absent: touching this before the seal gate is a test failure.
 const pin=write(root,'pin.json',{kind:'research300-v32-codex-full-operator-pin',formalComparisonScore:false,specification,sourceBinding,inventory,index:{path:'answers-must-remain-unread.json',sha256:'0'.repeat(64)}});
 function options(gate){const d=write(root,'gate.json',{registrationSha256:reg.sha256,scopes:[{operatorPinSha256:pin.sha256}],...gate});return {edition,controlRoot:control,pinPath:path.join(root,pin.path),pinSha256:pin.sha256,inspectionGate:path.join(root,d.path),inspectionGateSha256:d.sha256};}
 return {root,rt,file,options,write};
}
test('48-turn grading rejects incomplete sealing or prior answer inspection before accessing answers',()=>{
 const f=fixture(),old=process.env.SCLAW_V36_REFERENCE_PYTHON;process.env.SCLAW_V36_REFERENCE_PYTHON=process.execPath;
 try{
  assert.throws(()=>grade(f.options({allNewTurnsSealed:false,answersReadBeforeSeal:false})),/ALL_48_MUST_BE_SEALED_BEFORE_INSPECTION/);
  assert.throws(()=>grade(f.options({allNewTurnsSealed:true,answersReadBeforeSeal:true})),/ALL_48_MUST_BE_SEALED_BEFORE_INSPECTION/);
  assert.throws(()=>grade(f.options({allNewTurnsSealed:true,answersReadBeforeSeal:false})),/answers-must-remain-unread/);
 }finally{if(old===undefined)delete process.env.SCLAW_V36_REFERENCE_PYTHON;else process.env.SCLAW_V36_REFERENCE_PYTHON=old;fs.rmSync(f.root,{recursive:true});}
});
test('independent runtime rejects changed interpreter or numerical-library bytes',()=>{
 const f=fixture(),old=process.env.SCLAW_V36_REFERENCE_PYTHON;process.env.SCLAW_V36_REFERENCE_PYTHON=process.execPath;
 try{
  assert.equal(runtime.verify(f.rt).python,process.execPath);
  const library=path.join(f.root,'library.so');fs.writeFileSync(library,'original');
  const d=f.write(f.root,'library-runtime.json',{kind:'v36-independent-reference-runtime',python:process.execPath,files:[f.file,{path:library,sha256:sha(Buffer.from('original'))}]});d.path=path.join(f.root,d.path);
  runtime.verify(d);fs.writeFileSync(library,'changed');assert.throws(()=>runtime.verify(d),/REFERENCE_RUNTIME_FILE_CHANGED/);
  process.env.SCLAW_V36_REFERENCE_PYTHON=library;assert.throws(()=>runtime.verify(f.rt),/REFERENCE_PYTHON_CHANGED/);
 }finally{if(old===undefined)delete process.env.SCLAW_V36_REFERENCE_PYTHON;else process.env.SCLAW_V36_REFERENCE_PYTHON=old;fs.rmSync(f.root,{recursive:true});}
});
