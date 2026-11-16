'use strict';
// Read-only replay over externally pinned collector originals; no solver calls.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {loadControlledIndex,readSealed}=require('./controlled-evidence-v32.cjs');
const evaluator=require('./evaluate-v34.cjs');
const assert=require('node:assert/strict');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
function regrade({edition,work,pinPath,baselinePath,output}){
 [edition,work,pinPath,baselinePath]=[edition,work,pinPath,baselinePath].map(p=>fs.realpathSync(p));
 output=path.join(fs.realpathSync(path.dirname(path.resolve(output))),path.basename(output));
 for(const root of [edition,work])assert(output!==root&&!output.startsWith(root+path.sep)&&!root.startsWith(output+path.sep),'Replay output overlaps retained originals');
 const baseline=read(baselinePath),pinBytes=fs.readFileSync(pinPath),pin=JSON.parse(pinBytes);
 assert.equal(pin.kind,'research300-v32-codex-full-operator-pin');
 assert.equal(sha(pinBytes),baseline.operatorPinSha256);
 const spec=JSON.parse(readSealed(work,pin.specification));
 assert.equal(spec.kind,'research300-v32-codex-full-specification');
 assert.equal(spec.scope,'full-frozen-regression');
 assert.equal(spec.inputProtocol,'verbatim-public-v3.2');
 const binding=JSON.parse(readSealed(work,pin.sourceBinding));
 // Historical collection code can differ from the new replay controller.
 // Authenticate the original source snapshot against its original binding.
 for(const [file,sha256]of Object.entries(binding.evaluationCode))
  readSealed(work,{path:'source-snapshot/'+file,sha256});
 assert.equal(binding.sutCommit,spec.sutCommit);
 assert.equal(spec.sutCommit,'db3c0b1da44fe668a6037a6c2e7f068d14354539');
 const manifestBytes=fs.readFileSync(path.join(edition,'manifest.json')),manifest=JSON.parse(manifestBytes);
 assert.equal(sha(manifestBytes),spec.editionManifestSha256);
 const reader=loadControlledIndex({root:work,indexPath:pin.index.path,indexSha256:pin.index.sha256,
  editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,
  executionSpecificationSha256:pin.specification.sha256});
 assert.equal(manifest.cases.length,300);
 fs.mkdirSync(output,{recursive:false});
 fs.mkdirSync(path.join(output,'captures'));
 const rows=[];
 for(const c of manifest.cases)for(const t of c.turns){
  const before=baseline.rows.find(r=>r.caseId===c.id&&r.turnId===t.id);assert(before);
  const ref=JSON.parse(readSealed(edition,manifest.files.find(f=>f.path===t.private)));
  let row;
  try{
   const saved=reader.readAnswer(c.id,t.id);assert.equal(saved.originalAnswerSha256,before.originalAnswerSha256);
   // This derived cache is for diagnostics only. The grader above authenticates
   // original evidence on every fresh replay, never trusting the cache as proof.
   fs.writeFileSync(path.join(output,'captures',c.id+'-'+t.id+'.json'),JSON.stringify({ref,saved}));
   const result=evaluator.evaluate(ref,saved.answer,saved.jobs,saved.currentJobIds);
   row={...before,outcome:result.outcome,passed:result.passed,failures:result.metrics.filter(m=>!m.pass),reviewReasons:result.reviewReasons};
  }catch(error){
   if(error.code==='ERR_ASSERTION')throw error;
   row={...before,outcome:error.outcome||'ungradable_evidence',passed:false,failures:[{name:error.code||'evidence',pass:false,detail:error.message}]};
  }
  // Preserve only the previously reviewed native-environment disposition.
  if(before.outcome==='blocked_configuration')row={...row,outcome:before.outcome,passed:null,environmentReview:before};
  rows.push(row);
  fs.appendFileSync(path.join(output,'rows.jsonl'),JSON.stringify(row)+'\n');
  process.stdout.write(JSON.stringify({done:rows.length,caseId:c.id,turnId:t.id,outcome:row.outcome})+'\n');
 }
 assert.equal(rows.length,560);
 const counts=Object.fromEntries(['passed','candidate_failure','blocked_configuration','ungradable_evidence','needs_review'].map(k=>[k,rows.filter(r=>r.outcome===k).length]));
 const result={formalComparisonScore:false,runtimeQualification:'not-qualified',sourceCode:Object.fromEntries(['evaluate-v34.cjs','physical-v34.cjs','regrade-v34.cjs'].map(name=>[name,sha(fs.readFileSync(path.join(__dirname,name)))])),evaluationRevision:'v3.4.1',candidateInvocations:0,nativeSolverInvocations:0,numericalTolerancesChanged:false,
  operatorPinSha256:sha(pinBytes),indexSha256:pin.index.sha256,baselineSha256:sha(fs.readFileSync(baselinePath)),counts,rows};
 fs.writeFileSync(path.join(output,'diagnostic-v34.json'),JSON.stringify(result,null,2)+'\n');return result;
}
if(require.main===module){const [edition,work,pinPath,baselinePath,output]=process.argv.slice(2);regrade({edition,work,pinPath,baselinePath,output});}
module.exports={regrade};
