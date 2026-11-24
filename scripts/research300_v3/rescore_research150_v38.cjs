'use strict';
// Read the retained, externally pinned answer cohort. Never execute a solver.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {loadControlledIndex,readSealed}=require('./controlled-evidence-v37.cjs');
const previous=require('./evaluate-v37.cjs'),current=require('./evaluate-v38.cjs');
const {codeBinding}=require('./code-closure-v38.cjs');
const ROOT=path.resolve(__dirname,'../..'),read=p=>JSON.parse(fs.readFileSync(p)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const descriptor=p=>({path:p,sha256:sha(p)});
function write(p,value){fs.writeFileSync(p,JSON.stringify(value,null,2)+'\n',{flag:'wx'});}
function rescore({baselineRoot,edition,output}){
 baselineRoot=fs.realpathSync(baselineRoot);edition=fs.realpathSync(edition);output=path.resolve(output);
 assert(!output.startsWith(edition+path.sep),'Output may not modify corpus');fs.mkdirSync(output,{recursive:true});
 const completion=read(path.join(baselineRoot,'FINAL-COMPLETION-r5.json'));
 const before=codeBinding(),manifest=read(path.join(edition,'manifest.json'));
 assert.equal(manifest.cases.length,150);assert.equal(manifest.cases.flatMap(c=>c.turns).length,268);
 const contexts=new Map(),changes=[],summaries=[],bridges=[];
 const frozen=read(path.join(baselineRoot,'brief5/SCORING-FROZEN-POSTSEAL-R6G-r1.json')).codeBinding;
 for(const [f,h]of Object.entries(frozen))assert.equal(sha(path.join(ROOT,f)),h,'Old scoring changed: '+f);
 function context(root){
  if(contexts.has(root))return contexts.get(root);
  const pinPath=path.join(path.dirname(root),path.basename(root)+'-operator-pin.json'),pin=read(pinPath);
  const spec=JSON.parse(readSealed(root,pin.specification)),binding=JSON.parse(readSealed(root,pin.sourceBinding));
  let priorAmendment;
  try{assert.deepEqual(binding.evaluationCode,frozen);}catch{
   const short=path.basename(root).startsWith('sol-')?'sol':'luna';
   const stage=path.basename(root).includes('-repair-')?'repair':'original';
   const p=path.join(baselineRoot,short+'-SCORING-AMENDMENT-'+stage+'-postseal-r6g.json'),a=read(p);
   assert.equal(a.kind,'research150-scoring-amendment');assert.equal(a.originalOperatorPinSha256,sha(pinPath));
   assert.deepEqual(a.originalEvaluationCode,binding.evaluationCode);assert.deepEqual(a.newEvaluationCode,frozen);
   assert.equal(a.newCandidateCalls,0);assert.equal(a.newNativeCalls,0);priorAmendment=descriptor(p);
  }
  assert.equal(binding.sutCommit,spec.sutCommit);
  const index=JSON.parse(readSealed(root,pin.index)),inventory=JSON.parse(readSealed(root,pin.inventory));
  const items=new Map(inventory.files.map(f=>[f.path,f]));assert.equal(items.size,inventory.files.length);
  const authority=JSON.parse(readSealed(root,spec.pilotAuthority));
  const registration=JSON.parse(readSealed(root,items.get('preregistration.json')));
  assert.equal(sha(path.join(root,'preregistration.json')),authority.registrationSha256);
  assert.equal(registration.manifestSha256,spec.editionManifestSha256);
  const editionPath=registration.edition;
  assert(editionPath,'Sealed edition path required');
  const oldManifest=read(path.join(editionPath,'manifest.json'));
  assert.equal(sha(path.join(editionPath,'manifest.json')),spec.editionManifestSha256);
  const reader=loadControlledIndex({root,indexPath:pin.index.path,indexSha256:pin.index.sha256,
   editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,
   executionSpecificationSha256:pin.specification.sha256});
  const ctx={pinPath,pin,spec,index,items,reader,oldManifest,priorAmendment};contexts.set(root,ctx);return ctx;
 }
 for(const short of ['sol','luna']){
  const oldPath=path.join(baselineRoot,short+'-grade-final-r5.json');
  assert(completion.artifacts.some(a=>a.path===oldPath&&a.sha256===sha(oldPath)),'Final-r5 source must be pinned');
  const old=read(oldPath),rows=[];assert.equal(old.rows.length,268);
  const cases=new Map(manifest.cases.map(c=>[c.id,c]));
  for(const row of old.rows){
   const c=cases.get(row.caseId),t=c.turns.find(t=>t.id===row.turnId);assert(t);
   const root=fs.realpathSync(row.sourceControlRoot),ctx=context(root);
   const oldCase=ctx.oldManifest.cases.find(c=>c.id===row.caseId),oldTurn=oldCase.turns.find(t=>t.id===row.turnId);
   const referencePath=path.join(edition,t.private),oldFile=ctx.oldManifest.files.find(f=>f.path===oldTurn.private);
   assert.equal(sha(referencePath),oldFile.sha256,'Reference must be byte-identical to issued source');
   const turn=ctx.index.turns.find(x=>x.caseId===row.caseId&&x.turnId===row.turnId);assert(turn?.captureComplete);
   const ex='runs/'+row.caseId+'/'+row.turnId+'/execution.json';readSealed(root,ctx.items.get(ex));
   if(turn.answer)readSealed(root,turn.answer);
   let captured,oldResult,newResult;
   try{
    captured=ctx.reader.readAnswer(row.caseId,row.turnId);
    assert(captured.jobs.every(j=>j.engine===c.engine),'Designated native engine mismatch');
    if(row.originalAnswerSha256)assert.equal(captured.originalAnswerSha256,row.originalAnswerSha256);
    const ref=read(referencePath);
    oldResult=previous.evaluate(structuredClone(ref),structuredClone(captured.answer),captured.jobs,captured.currentJobIds);
    newResult=current.evaluate(structuredClone(ref),structuredClone(captured.answer),captured.jobs,captured.currentJobIds);
   }catch(error){
    if(!error.outcome)throw error;
    oldResult=newResult={outcome:error.outcome,passed:error.outcome==='candidate_failure'?false:null,reviewReasons:[error.code],metrics:[],detail:error.message};
   }
   assert.equal(oldResult.outcome,row.outcome,'Frozen replay differs: '+short+'/'+row.caseId+'/'+row.turnId);
   assert.equal(oldResult.passed,row.passed,'Frozen pass replay differs');
   const fresh={...row,outcome:newResult.outcome,passed:newResult.outcome==='needs_review'?null:newResult.passed,
    reasonCodes:newResult.reviewReasons||[],failures:newResult.metrics.filter(m=>!m.pass),
    scoringVersion:'v3.8',previousGrade:descriptor(oldPath),sealedSourcePin:descriptor(ctx.pinPath)};
   if(newResult.detail)fresh.detail=newResult.detail;else delete fresh.detail;
   if(captured){fresh.originalAnswerSha256=captured.originalAnswerSha256;fresh.evidenceMapping=captured.mapping;}
   rows.push(fresh);
   if(fresh.outcome!==row.outcome||fresh.passed!==row.passed)changes.push({model:old.model,short,caseId:row.caseId,turnId:row.turnId,before:{outcome:row.outcome,passed:row.passed,failures:row.failures},after:{outcome:fresh.outcome,passed:fresh.passed,failures:fresh.failures},answerSha256:fresh.originalAnswerSha256,sourceControlRoot:root});
   bridges.push({short,caseId:row.caseId,turnId:row.turnId,referenceSha256:oldFile.sha256,sourceControlRoot:root,sourcePinSha256:sha(ctx.pinPath),answerSha256:turn.answer?.sha256||null});
   if(rows.length%20===0)console.log(JSON.stringify({model:short,completed:rows.length,planned:268}));
  }
  const caseRows=manifest.cases.map(c=>{const rs=rows.filter(r=>r.caseId===c.id);assert.equal(rs.length,c.turns.length);return {caseId:c.id,engine:c.engine,level:c.level,family:c.family,turns:rs.length,allPassed:rs.every(r=>r.passed===true),unresolved:rs.some(r=>r.passed===null)};});
  const counts={};for(const r of rows)counts[r.outcome]=(counts[r.outcome]||0)+1;
  const result={kind:'research150-v38-retained-cohort-rescore',at:Date.now()/1000,model:old.model,cases:150,plannedTurns:268,
   manifestSha256:sha(path.join(edition,'manifest.json')),evaluationCode:before,counts,caseCounts:{passed:caseRows.filter(c=>c.allPassed).length,unresolved:caseRows.filter(c=>c.unresolved).length},rows,caseRows,
   previousGrade:descriptor(oldPath),newCandidateCalls:0,newNativeCalls:0};
  const p=path.join(output,short+'-grade-final-v38.json');write(p,result);summaries.push({model:old.model,grade:descriptor(p),counts,caseCounts:result.caseCounts});
 }
 assert.deepEqual(codeBinding(),before,'Source changed during scoring');
 write(path.join(output,'RESCORE-v38.json'),{at:Date.now()/1000,oldScoringFilesUnchanged:true,all536FrozenOutcomesReproduced:true,
  referenceByteBridges:bridges,sourceCohorts:[...contexts].map(([root,c])=>({root,pin:descriptor(c.pinPath),priorScoringAmendment:c.priorAmendment})),models:summaries,changes,evaluationCode:before,previousCompletion:descriptor(path.join(baselineRoot,'FINAL-COMPLETION-r5.json')),newCandidateCalls:0,newNativeCalls:0});
 console.log(JSON.stringify({completed:true,turns:536,changedTurns:changes.length,models:summaries}));
}
if(require.main===module){const a={};for(let i=2;i<process.argv.length;i+=2){const key={'--baseline-root':'baselineRoot','--edition':'edition','--output':'output'}[process.argv[i]];assert(key&&process.argv[i+1]);a[key]=process.argv[i+1];}assert(a.baselineRoot&&a.edition&&a.output);rescore(a);}
module.exports={rescore};
