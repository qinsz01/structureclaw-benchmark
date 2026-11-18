'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {readSealed,loadControlledIndex}=require('./controlled-evidence-v35.cjs');
const {auditInventory}=require('./inventory-v35.cjs');
const e=require('./evaluate-v35.cjs'),{codeBinding}=require('./code-closure-v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),read=p=>JSON.parse(fs.readFileSync(p));
function grade(authorityPath,authoritySha){
 const bytes=fs.readFileSync(authorityPath);assert.equal(sha(bytes),authoritySha);
 const a=JSON.parse(bytes),regBytes=fs.readFileSync(a.registration);assert.equal(sha(regBytes),a.registrationSha256);
 const reg=JSON.parse(regBytes),manifestBytes=fs.readFileSync(path.join(a.edition,'manifest.json')),m=JSON.parse(manifestBytes);
 assert.equal(sha(manifestBytes),reg.manifestSha256);
 const oldBytes=fs.readFileSync(a.r13);assert.equal(sha(oldBytes),a.r13Sha256);const old=JSON.parse(oldBytes);
 const deliveryBytes=fs.readFileSync(a.delivery);assert.equal(sha(deliveryBytes),a.deliverySha256);const delivery=JSON.parse(deliveryBytes);
 assert(delivery.passed);assert.deepEqual(delivery.selectedCaseIds,reg.retainedCaseIds.toSorted());
 assert.equal(delivery.newManifestSha256,reg.manifestSha256);
 const selected=new Set(reg.retainedCaseIds),cases=m.cases.filter(c=>selected.has(c.id)),readers=new Map();
 for(const cid of reg.retainedCaseIds){
  const s=a.sources[cid];assert(s);assert.equal(path.resolve(delivery.sources[cid]),path.resolve(s.root));
  if(readers.has(s.root))continue;
  const pinBytes=fs.readFileSync(s.pinPath);assert.equal(sha(pinBytes),s.pinSha256);const pin=JSON.parse(pinBytes);
  const spec=JSON.parse(readSealed(s.root,pin.specification)),binding=JSON.parse(readSealed(s.root,pin.sourceBinding));
  assert.equal(spec.sutCommit,binding.sutCommit);assert.equal(spec.sutCommit,'db3c0b1da44fe668a6037a6c2e7f068d14354539');
  assert.deepEqual(spec.sourceBinding,pin.sourceBinding);
  for(const [file,sha256] of Object.entries({...binding.controllerCode,...binding.evaluationCode}))readSealed(s.root,{path:'source-snapshot/'+file,sha256});
  const index=JSON.parse(readSealed(s.root,pin.index)),inventory=JSON.parse(readSealed(s.root,pin.inventory));
  const owned=new Set(reg.retainedCaseIds.filter(cid=>a.sources[cid].root===s.root));
  const relevant={files:inventory.files.filter(f=>!['runs','solver-jobs'].includes(f.path.split('/')[0])||owned.has(f.path.split('/')[1]))};
  const errors=auditInventory(s.root,relevant,index);
  const evidence=loadControlledIndex({root:s.root,indexPath:pin.index.path,indexSha256:pin.index.sha256,editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256});
  readers.set(s.root,{errors,evidence});
 }
 const rows=[];
 for(const c of cases)for(const t of c.turns){
  const before=old.rows.find(r=>r.caseId===c.id&&r.turnId===t.id);assert(before);
  const reader=readers.get(a.sources[c.id].root),base={...before,originalControlRoot:a.sources[c.id].root};
  try{
   if(reader.errors.has(c.id+'/'+t.id))throw reader.errors.get(c.id+'/'+t.id);
   const saved=reader.evidence.readAnswer(c.id,t.id);assert.equal(saved.originalAnswerSha256,before.originalAnswerSha256);
   const ref=JSON.parse(readSealed(a.edition,m.files.find(f=>f.path===t.private)));
   const result=e.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds);
   assert.equal(result.outcome,before.outcome,'Unexpected retained result change');
   rows.push({...base,outcome:result.outcome,passed:result.passed,failures:result.metrics.filter(m=>!m.pass),answerAuthenticated:true});
  }catch(error){
   if(error.code==='ERR_ASSERTION')throw error;
   const outcome=error.outcome||'ungradable_evidence';assert.equal(outcome,before.outcome,'Retained evidence failed authentication');
   rows.push({...base,outcome,passed:false,detail:error.message});
  }
  console.log(JSON.stringify({caseId:c.id,turnId:t.id,outcome:rows.at(-1).outcome}));
 }
 assert.equal(rows.length,delivery.turns);
 return {kind:'v35-pwl-authenticated-retained-regrade',formalComparisonScore:false,candidateInvocations:0,nativeSolverInvocations:0,
  authoritySha256:authoritySha,gradingControllerSha256:sha(fs.readFileSync(__filename)),allIssuedDeliveryBytesEqual:true,originalAnswersChanged:false,allOutcomesEquivalent:true,
  manifestSha256:reg.manifestSha256,cases:cases.length,turns:rows.length,evaluationCode:codeBinding(),
  counts:Object.fromEntries(['passed','candidate_failure','ungradable_evidence','blocked_configuration','needs_review'].map(k=>[k,rows.filter(r=>r.outcome===k).length])),rows};
}
if(require.main===module){const [authority,authoritySha,output]=process.argv.slice(2);try{const result=grade(authority,authoritySha);fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});}catch(error){console.error(error.stack);process.exitCode=2;}}
module.exports={grade};
