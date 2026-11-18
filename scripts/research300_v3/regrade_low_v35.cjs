'use strict';
// Authenticate retained originals, then replay only the byte-identical low levels.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {loadControlledIndex,readSealed}=require('./controlled-evidence-v32.cjs');
const current=require('./evaluate-v35.cjs'),previous=require('./evaluate-v34.cjs');
const {codeBinding}=require('./code-closure-v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),read=p=>JSON.parse(fs.readFileSync(p));
function regrade({oldEdition,newEdition,work,pinPath,baselinePath,deliveryProof,output}){
 [oldEdition,newEdition,work,pinPath,baselinePath,deliveryProof]=[oldEdition,newEdition,work,pinPath,baselinePath,deliveryProof].map(p=>fs.realpathSync(p));
 output=path.join(fs.realpathSync(path.dirname(path.resolve(output))),path.basename(output));
 for(const root of [oldEdition,newEdition,work])assert(output!==root&&!output.startsWith(root+path.sep),'Replay output overlaps originals');
 const baseline=read(baselinePath),pinBytes=fs.readFileSync(pinPath),pin=JSON.parse(pinBytes);
 assert.equal(pin.kind,'research300-v32-codex-full-operator-pin');assert.equal(sha(pinBytes),baseline.operatorPinSha256);
 const spec=JSON.parse(readSealed(work,pin.specification)),binding=JSON.parse(readSealed(work,pin.sourceBinding));
 assert.equal(spec.scope,'full-frozen-regression');assert.equal(spec.inputProtocol,'verbatim-public-v3.2');
 assert.equal(binding.sutCommit,'db3c0b1da44fe668a6037a6c2e7f068d14354539');assert.equal(spec.sutCommit,binding.sutCommit);
 for(const [file,sha256]of Object.entries({...binding.controllerCode,...binding.evaluationCode}))readSealed(work,{path:'source-snapshot/'+file,sha256});
 const oldBytes=fs.readFileSync(path.join(oldEdition,'manifest.json')),old=JSON.parse(oldBytes),freshBytes=fs.readFileSync(path.join(newEdition,'manifest.json')),fresh=JSON.parse(freshBytes);
 assert.equal(sha(oldBytes),spec.editionManifestSha256);
 const proof=read(deliveryProof);assert.equal(proof.passed,true);assert.equal(proof.turns,140);
 assert.equal(proof.newManifestSha256,sha(freshBytes));
 const reader=loadControlledIndex({root:work,indexPath:pin.index.path,indexSha256:pin.index.sha256,editionManifestSha256:spec.editionManifestSha256,
  sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256});
 const rows=[];
 for(const c of fresh.cases.filter(c=>['L1','L2'].includes(c.level)))for(const t of c.turns){
  const original=old.cases.find(x=>x.id===c.id),oldTurn=original.turns.find(x=>x.id===t.id),before=baseline.rows.find(r=>r.caseId===c.id&&r.turnId===t.id);assert(before);
  const oldRef=readSealed(oldEdition,old.files.find(f=>f.path===oldTurn.private)),newRef=readSealed(newEdition,fresh.files.find(f=>f.path===t.private));
  assert.deepEqual(oldRef,newRef,'Low-level private bytes changed');
  const ref=JSON.parse(newRef);
  try{
   const saved=reader.readAnswer(c.id,t.id);assert.equal(saved.originalAnswerSha256,before.originalAnswerSha256);
   const result=current.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds),oldResult=previous.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds);
   assert.deepEqual(result,oldResult,'v3.5 delegation changed a low-level result');assert.equal(result.outcome,before.outcome);
   rows.push({...before,outcome:result.outcome,passed:result.passed,failures:result.metrics.filter(m=>!m.pass),newPrivateSha256:sha(newRef),equivalent:true});
  }catch(error){
   if(error.code==='ERR_ASSERTION')throw error;
   const outcome=error.outcome||'ungradable_evidence';assert.equal(outcome,before.outcome);
   rows.push({...before,outcome,passed:false,equivalent:true,detail:error.message,newPrivateSha256:sha(newRef)});
  }
  process.stdout.write(JSON.stringify({caseId:c.id,turnId:t.id,outcome:rows.at(-1).outcome})+'\n');
 }
 assert.equal(rows.length,140);
 const counts=Object.fromEntries(['passed','candidate_failure','blocked_configuration','ungradable_evidence','needs_review'].map(k=>[k,rows.filter(r=>r.outcome===k).length]));
 const result={kind:'v35-retained-low-level-regrade',formalComparisonScore:false,evaluationRevision:'v3.5',candidateInvocations:0,nativeSolverInvocations:0,
  oldManifestSha256:sha(oldBytes),newManifestSha256:sha(freshBytes),operatorPinSha256:sha(pinBytes),deliveryProofSha256:sha(fs.readFileSync(deliveryProof)),
  originalAnswersChanged:false,allOutcomesEquivalent:true,codeBinding:codeBinding(),counts,rows};
 fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});return result;
}
if(require.main===module){const [oldEdition,newEdition,work,pinPath,baselinePath,deliveryProof,output]=process.argv.slice(2);regrade({oldEdition,newEdition,work,pinPath,baselinePath,deliveryProof,output});}
module.exports={regrade};
