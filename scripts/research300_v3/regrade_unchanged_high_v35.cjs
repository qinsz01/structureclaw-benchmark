'use strict';
// Authenticate unchanged second-round delivery and protected original answers;
// apply the corrected scoring code without any candidate or native invocation.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {readSealed,loadControlledIndex}=require('./controlled-evidence-v35.cjs');
const {auditInventory}=require('./inventory-v35.cjs');
const {codeBinding}=require('./code-closure-v35.cjs');
const evaluator=require('./evaluate-v35.cjs');
const {execFileSync}=require('node:child_process');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),read=f=>JSON.parse(fs.readFileSync(f));
function grade({oldEdition,edition,sealPath,sealSha256,deliveryPath,deliverySha256,scoringPin,scoringSha256}){
 const closure=codeBinding(),proofBytes=fs.readFileSync(sealPath),deliveryBytes=fs.readFileSync(deliveryPath);
 assert.equal(sha(proofBytes),sealSha256);assert.equal(sha(deliveryBytes),deliverySha256);
 const proof=JSON.parse(proofBytes),delivery=JSON.parse(deliveryBytes);
 assert(proof.allActual420Collected&&proof.actualModelCalls===420&&proof.candidateAnswersRetried===0);
 const oldBytes=fs.readFileSync(path.join(oldEdition,'manifest.json')),newBytes=fs.readFileSync(path.join(edition,'manifest.json')),old=JSON.parse(oldBytes),fresh=JSON.parse(newBytes);
 assert.deepEqual(old.cases,fresh.cases);
 const before=new Map(old.files.map(f=>[f.path,f])),after=new Map(fresh.files.map(f=>[f.path,f]));
 for(const c of fresh.cases)for(const t of c.turns)assert.equal(before.get(t.private).sha256,after.get(t.private).sha256,'Private mechanics changed');
 const authority=JSON.parse(execFileSync(process.env.SCLAW_BENCH_PYTHON||'python3',['-m','scripts.research300_v3.run_codex_repair_v35','--edition',edition,'--original-edition',oldEdition,'--original-seal',sealPath,'--original-seal-sha256',sealSha256,'--phase','smoke','--scoring-repair-pin',scoringPin,'--scoring-repair-pin-sha256',scoringSha256,'--describe-scope'],{cwd:path.resolve(__dirname,'../..'),encoding:'utf8',maxBuffer:8*1024*1024}));
 const approved=new Set(authority.retainedHighCaseIds),cases=fresh.cases.filter(c=>approved.has(c.id));
 assert.equal(cases.length,approved.size);assert(cases.every(c=>c.level==='L3'));
 for(const c of cases)for(const [file,row]of before)if(file.startsWith('cases/'+c.id+'/public/'))assert.equal(after.get(file)?.sha256,row.sha256,'Retained delivery changed');
 const selected=new Set(cases.map(c=>c.id)),expected=cases.flatMap(c=>c.turns.map(t=>c.id+'/'+t.id)).sort();
 assert.equal(expected.length,authority.retainedHighTurns);assert(delivery.passed);assert.equal(delivery.newManifestSha256,sha(newBytes));
 assert.deepEqual([...delivery.selectedCaseIds].sort(),[...selected].sort());assert.deepEqual(delivery.rows.map(t=>t.caseId+'/'+t.turnId).sort(),expected);
 assert.equal(delivery.proofCodeSha256,sha(fs.readFileSync(path.join(__dirname,'retained_delivery_v5.py'))));
 const readers=new Map(),sourcePins=[];
 for(const row of proof.scopes){
  const pinBytes=fs.readFileSync(row.operatorPin);assert.equal(sha(pinBytes),row.operatorPinSha256);
  const pin=JSON.parse(pinBytes),root=path.join(path.dirname(row.operatorPin),row.scope),spec=JSON.parse(readSealed(root,pin.specification)),binding=JSON.parse(readSealed(root,pin.sourceBinding)),index=JSON.parse(readSealed(root,pin.index)),inventory=JSON.parse(readSealed(root,pin.inventory));
  assert.equal(spec.editionManifestSha256,sha(oldBytes));assert.deepEqual(spec.sourceBinding,pin.sourceBinding);
  for(const [file,hash]of Object.entries({...binding.controllerCode,...binding.evaluationCode}))readSealed(root,{path:'source-snapshot/'+file,sha256:hash});
  const relevant={files:inventory.files.filter(f=>{const parts=f.path.split('/');return !['runs','solver-jobs'].includes(parts[0])||selected.has(parts[1]);})};
  const errors=auditInventory(root,relevant,index);
  const evidence=loadControlledIndex({root,indexPath:pin.index.path,indexSha256:pin.index.sha256,editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256});
  for(const cid of spec.cases.filter(id=>selected.has(id))){
   assert(!readers.has(cid));assert.equal(path.resolve(delivery.sources[cid]),path.resolve(root));readers.set(cid,{evidence,errors,root});
  }
  sourcePins.push({path:row.operatorPin,sha256:row.operatorPinSha256,archivedSourceAuthenticated:true});
 }
 const rows=[];
 for(const c of cases)for(const t of c.turns){
  const base={caseId:c.id,turnId:t.id,level:c.level,family:c.family,engine:c.engine,kind:c.analysis,split:c.split,language:c.language},entry=readers.get(c.id);assert(entry);
  try{
   if(entry.errors.has(c.id+'/'+t.id))throw entry.errors.get(c.id+'/'+t.id);
   const saved=entry.evidence.readAnswer(c.id,t.id),ref=JSON.parse(readSealed(edition,after.get(t.private))),result=evaluator.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds);
   rows.push({...base,outcome:result.outcome,passed:result.passed,originalAnswerSha256:saved.originalAnswerSha256,evidenceMapping:saved.mapping,reasonCodes:result.reviewReasons||[],nativeAttemptsThisTurn:saved.currentJobIds.length,failures:result.metrics.filter(m=>!m.pass),originalControlRoot:entry.root});
  }catch(error){rows.push({...base,outcome:error.outcome||'ungradable_evidence',passed:error.outcome==='candidate_failure'?false:null,reasonCodes:[error.code||'EVIDENCE_OR_INTEGRATION_UNRESOLVED'],detail:error.message});}
 }
 assert.deepEqual(closure,codeBinding());
 const counts=Object.fromEntries(['passed','candidate_failure','blocked_configuration','ungradable_evidence','needs_review'].map(k=>[k,rows.filter(r=>r.outcome===k).length]));
 return {kind:'v35-authenticated-unchanged-high-regrade',formalComparisonScore:false,evaluationRevision:'v3.5',runtimeQualification:'not-qualified',cases:cases.length,plannedTurns:expected.length,scoringRepairPinSha256:scoringSha256,manifestSha256:sha(newBytes),originalManifestSha256:sha(oldBytes),sourcePins,deliveryProofSha256:deliverySha256,candidateInvocations:0,nativeSolverInvocations:0,answersChanged:false,allIssuedDeliveryBytesEqual:true,evaluationCode:closure,gradingControllerSha256:sha(fs.readFileSync(__filename)),counts,rows};
}
if(require.main===module){
 const [oldEdition,edition,sealPath,sealSha256,deliveryPath,deliverySha256,scoringPin,scoringSha256,output]=process.argv.slice(2);
 try{
  assert(output);for(const root of [oldEdition,edition])assert(!path.resolve(output).startsWith(path.resolve(root)+path.sep));
  const result=grade({oldEdition,edition,sealPath,sealSha256,deliveryPath,deliverySha256,scoringPin,scoringSha256});
  fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify({output,counts:result.counts,turns:result.plannedTurns}));
 }catch(error){console.error(JSON.stringify({status:'ungradable',message:error.message}));process.exitCode=2;}
}
module.exports={grade};
