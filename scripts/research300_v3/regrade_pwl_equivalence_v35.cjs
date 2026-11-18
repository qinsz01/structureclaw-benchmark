'use strict';
// Reauthenticate every original answer; rerun only scoring, never the candidate.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {readSealed,loadControlledIndex}=require('./controlled-evidence-v35.cjs');
const {auditInventory}=require('./inventory-v35.cjs'),e=require('./evaluate_pwl_equivalence_v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function grade(authorityPath,authoritySha){
 const bytes=fs.readFileSync(authorityPath);assert.equal(sha(bytes),authoritySha);const a=JSON.parse(bytes);
 const gateBytes=fs.readFileSync(a.gate.path);assert.equal(sha(gateBytes),a.gate.sha256);assert(JSON.parse(gateBytes).allNewTurnsSealed);
 const manifest=JSON.parse(readSealed(a.edition,a.manifest));for(const f of manifest.files)readSealed(a.edition,f);
 for(const [file,hash]of Object.entries(a.code))assert.equal(sha(fs.readFileSync(path.join(__dirname,file))),hash);
 for(const [file,hash]of Object.entries(a.frozenCode))assert.equal(sha(fs.readFileSync(path.resolve(__dirname,'../..',file))),hash);
 const readers=new Map(),output={kind:'v35-pwl-equivalence-regrade',formalComparisonScore:false,candidateInvocations:0,nativeSolverInvocations:0,
  authoritySha256:authoritySha,numericalTolerancesChanged:false,originalAnswersChanged:false,code:a.code,models:{},changes:[]};
 for(const [model,input]of Object.entries(a.models)){
  const b=fs.readFileSync(input.path);assert.equal(sha(b),input.sha256);const before=JSON.parse(b),rows=[];
  for(const row of before.rows){
   const key=row.caseId+'/'+row.turnId,s=input.sources[row.caseId];assert(s);let reader=readers.get(s.root);
   if(!reader){
    const pinBytes=fs.readFileSync(s.pinPath);assert.equal(sha(pinBytes),s.pinSha256);const pin=JSON.parse(pinBytes);
    const spec=JSON.parse(readSealed(s.root,pin.specification)),binding=JSON.parse(readSealed(s.root,pin.sourceBinding));
    assert.equal(spec.sutCommit,binding.sutCommit);
    for(const [file,sha256]of Object.entries({...binding.controllerCode,...binding.evaluationCode}))readSealed(s.root,{path:'source-snapshot/'+file,sha256});
    const index=JSON.parse(readSealed(s.root,pin.index)),inventory=JSON.parse(readSealed(s.root,pin.inventory));
    const owned=new Set(Object.values(a.models).flatMap(i=>Object.entries(i.sources).filter(([,v])=>v.root===s.root).map(([cid])=>cid)));
    const relevant={files:inventory.files.filter(f=>!['runs','solver-jobs'].includes(f.path.split('/')[0])||owned.has(f.path.split('/')[1]))};
    reader={errors:auditInventory(s.root,relevant,index),evidence:loadControlledIndex({root:s.root,indexPath:pin.index.path,indexSha256:pin.index.sha256,
     editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256})};
    readers.set(s.root,reader);
   }
   let next;
   try{
    if(reader.errors.has(key))throw reader.errors.get(key);
    const saved=reader.evidence.readAnswer(row.caseId,row.turnId);assert.equal(saved.originalAnswerSha256,row.originalAnswerSha256);
    const c=manifest.cases.find(c=>c.id===row.caseId),t=c.turns.find(t=>t.id===row.turnId),ref=JSON.parse(readSealed(a.edition,manifest.files.find(f=>f.path===t.private)));
    assert(saved.jobs.every(j=>j.engine===c.engine));const r=e.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds);
    next={...row,passed:r.passed,outcome:r.outcome,failures:r.metrics.filter(m=>!m.pass),answerAuthenticated:true};
   }catch(error){
    if(error.code==='ERR_ASSERTION')throw error;
    next={...row,passed:error.outcome==='candidate_failure'?false:null,outcome:error.outcome||'ungradable_evidence',reasonCodes:[error.code||'EVIDENCE_OR_INTEGRATION_UNRESOLVED'],detail:error.message};
    assert.equal(next.outcome,row.outcome,'Regrade evidence authentication changed');
   }
   if(next.outcome!==row.outcome){assert.equal(row.outcome,'candidate_failure');assert.equal(next.outcome,'passed');output.changes.push({model,caseId:row.caseId,turnId:row.turnId,before:row.failures});}
   rows.push(next);console.log(JSON.stringify({model,key,outcome:next.outcome}));
  }
  output.models[model]={rows,counts:Object.fromEntries(['passed','candidate_failure','ungradable_evidence','blocked_configuration','needs_review'].map(k=>[k,rows.filter(r=>r.outcome===k).length]))};
 }
 return output;
}
if(require.main===module){const [authority,hash,output]=process.argv.slice(2);try{const r=grade(authority,hash);fs.writeFileSync(output,JSON.stringify(r,null,2)+'\n',{flag:'wx'});}catch(error){console.error(error.stack);process.exitCode=2;}}
module.exports={grade};
