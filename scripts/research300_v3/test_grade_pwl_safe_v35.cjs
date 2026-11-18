'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {collection,sha}=require('./test-support-v32.cjs'),{codeBinding}=require('./code-closure-v35.cjs');
const {grade}=require('./grade_pwl_safe_v35.cjs');
function fixture(t){
 const f=collection(t),edition=path.join(f.root,'edition');fs.mkdirSync(edition);fs.writeFileSync(path.join(edition,'ref.json'),JSON.stringify(f.ref));
 const cases=[];
 for(const family of ['STD','MM','INT'])for(let i=1;i<=100;i++){
  const count=family==='INT'?(i<=10?2:i<=30?3:4):1;
  cases.push({id:'V3-'+family+'-'+String(i).padStart(3,'0'),engine:'OpenSees',family,language:'en',level:i<=10?'L1':i<=30?'L2':i<=70?'L3':'L4',analysis:'static',turns:Array.from({length:count},(_,j)=>({id:'t'+(j+1),private:'ref.json'}))});
 }
 const manifest={cases,files:[{path:'ref.json',sha256:sha(fs.readFileSync(path.join(edition,'ref.json')))}]};fs.writeFileSync(path.join(edition,'manifest.json'),JSON.stringify(manifest));
 const ids=[f.caseId,'V3-STD-099'],original=f.index.turns[0],manifestSha=sha(fs.readFileSync(path.join(edition,'manifest.json')));
 const registration={edition,models:['gpt-6.1-sol','gpt-6-luna','gpt-5.6-luna'],sampleCaseIds:[...ids,'V3-STD-098'],rerunCaseIds:[...ids,'V3-STD-098'],manifestSha256:manifestSha};
 const reg=f.put('preregistration.json',registration),runtime=f.put('runtime-pin.json',{commit:f.options.sutCommit});
 const old=f.root+'-original',oldPin=old+'-pin.json';fs.mkdirSync(old);
 const put=(name,data)=>{const file=path.join(old,name);fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,JSON.stringify(data));return {path:name,sha256:sha(fs.readFileSync(file))};};
 fs.copyFileSync(path.join(f.root,'preregistration.json'),path.join(old,'preregistration.json'));
 const oldAuth=put('authority.json',{caseIds:ids,model:'gpt-6-luna',registrationSha256:reg.sha256});
 const oldBinding=put('binding.json',{sutCommit:f.options.sutCommit});
 const budget={wallTimeSecondsPerTurn:1800,nativeAttemptsPerTurn:128,toolCallsPerTurn:200};
 const oldSpec=put('spec.json',{scope:'v5-pwl-weak',model:'gpt-6-luna',sourceBinding:oldBinding,sutCommit:f.options.sutCommit,pilotAuthority:oldAuth,modelConcurrency:4,workers:4,reasoningEffort:'high',budget,cases:ids});
 const oldIndex=put('index.json',{turns:ids.map(caseId=>({caseId,turnId:'t1',candidateStatus:'interrupted',currentJobIds:[]})),entries:[]});
 const errors=ids.map(caseId=>({caseId,error:put('case-errors/'+caseId+'.json',{error:"TimeoutExpired(['codex', 'sandbox'], 30)"}),previousModelCalls:0}));
 const summary=put('execution-summary.json',{sourceUnchangedAfterRun:true,harnessErrors:ids.map(caseId=>({caseId}))});
 const oldInventory=put('inventory.json',{files:[...errors.map(e=>e.error),summary]});fs.writeFileSync(oldPin,JSON.stringify({specification:oldSpec,index:oldIndex,inventory:oldInventory,sourceBinding:oldBinding}));
 const recovery={originalRoot:old,originalPin:oldPin,originalPinSha256:sha(fs.readFileSync(oldPin)),caseIds:ids,turns:2,registrationSha256:reg.sha256,model:'gpt-6-luna',errors};
 const claim=oldPin+'.unissued-claim.json';fs.writeFileSync(claim,JSON.stringify({work:f.root,authority:recovery}));
 f.index.turns=[original,{caseId:ids[1],turnId:'t1',captureComplete:true,environmentStatus:'ready',candidateStatus:'candidate_failed',currentJobIds:[]}];
 const authority=f.put('pilot-authority.json',{registrationSha256:reg.sha256,runtimePinSha256:runtime.sha256,caseIds:ids,model:'gpt-6-luna',sutCommit:f.options.sutCommit,unissuedContinuation:recovery});
 const binding=f.put('binding.json',{sutCommit:f.options.sutCommit,evaluationCode:codeBinding(),controllerCode:{}});
 const spec={kind:'research300-v32-codex-full-specification',formalComparisonScore:false,scope:'v5-pwl-weak',inputProtocol:f.options.inputProtocol,sourceBinding:binding,sutCommit:f.options.sutCommit,editionManifestSha256:manifestSha,cases:ids,plannedTurns:2,model:'gpt-6-luna',reasoningEffort:'high',workers:4,modelConcurrency:4,pilotAuthority:authority,budget};
 const pin={kind:'research300-v32-codex-full-operator-pin',formalComparisonScore:false,sourceBinding:binding},pinPath=f.root+'-pin.json',gatePath=f.root+'-gate.json',output=f.root+'-grade.json';
 pin.specification=f.put('specification.json',spec);f.index.editionManifestSha256=manifestSha;f.index.executionSpecificationSha256=pin.specification.sha256;pin.index=f.put('index.json',f.index);pin.inventory=f.put('inventory.json',{files:[...Object.values(f.entry.files),original.answer]});fs.writeFileSync(pinPath,JSON.stringify(pin));
 const pinSha256=sha(fs.readFileSync(pinPath));fs.writeFileSync(gatePath,JSON.stringify({allNewTurnsSealed:true,answersReadBeforeSeal:false,registrationSha256:reg.sha256,scopes:[{operatorPinSha256:pinSha256}]}));
 const verify=path.join(path.dirname(output),'verify-'+path.basename(f.root)+'.json');
 t.after(()=>{fs.rmSync(old,{recursive:true,force:true});for(const p of [oldPin,claim,pinPath,gatePath,verify,output])fs.rmSync(p,{force:true});});
 process.env.SCLAW_BENCH_PYTHON??='python3';
 return {old,claim,options:{edition,controlRoot:f.root,pinPath,pinSha256,inspectionGate:gatePath,inspectionGateSha256:sha(fs.readFileSync(gatePath)),output}};
}
test('sealed unissued subset preserves numerical result and failed denominator',t=>{const x=fixture(t),r=grade(x.options);assert.equal(r.plannedTurns,2);assert.equal(r.counts.passed,1);assert.equal(r.counts.candidate_failure,1);assert.equal(r.numericalTolerancesChanged,false);});
test('an issued original turn cannot become a continuation',t=>{const x=fixture(t),dir=path.join(x.old,'runs','V3-STD-099','t1');fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(path.join(dir,'dispatch.json'),'{}');assert.throws(()=>grade(x.options));});
test('continuation cannot reuse another capture claim',t=>{const x=fixture(t),c=JSON.parse(fs.readFileSync(x.claim));c.work+='-other';fs.writeFileSync(x.claim,JSON.stringify(c));assert.throws(()=>grade(x.options));});
