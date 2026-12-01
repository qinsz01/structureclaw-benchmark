'use strict';
// Offline scoring of an operator-selected, sealed cohort. No model or solver calls.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {loadControlledIndex,readSealed}=require('./controlled-evidence-v37.cjs');
const e=require('./evaluate-v310.cjs'),report=require('./report-review-v310.cjs'),{codeBinding}=require('./code-closure-v310.cjs'),{loadCohort}=require('./cohort-input-v39.cjs');
const ROOT=path.resolve(__dirname,'../..'),read=p=>JSON.parse(fs.readFileSync(p)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function loadReviews({reviewsPath,reviewsSha256,cases}){
 assert(Boolean(reviewsPath)===Boolean(reviewsSha256),'External report review needs both path and SHA');
 const reviews=new Map();if(reviewsPath){
  assert.equal(sha(reviewsPath),reviewsSha256,'External report-review manifest must be pinned');const all=read(reviewsPath);
  assert.equal(all.kind,'research150-l4-report-review-manifest');assert(Array.isArray(all.reviews));
  for(const r of all.reviews){assert.equal(r.kind,'research150-l4-report-review');const c=cases.get(r.binding?.caseId);assert(c?.turns.some(t=>t.id===r.binding.turnId),'Report review case/turn is outside edition');assert(/^[a-f0-9]{64}$/.test(r.binding.answerSha256),'Report review must identify a sealed answer');const key=r.binding.caseId+'/'+r.binding.turnId+'/'+r.binding.answerSha256;assert(!reviews.has(key),'Duplicate report review');reviews.set(key,r);}
 }
 return reviews;
}
// Bind what this controlled collection actually issued, including its generic
// tools and prompts. The grading edition's documents are a separate identity.
function actualIssuedPublicSource(ctx,caseId,turnId){
 const inventory=JSON.parse(readSealed(ctx.root,ctx.pin.inventory)),spec=JSON.parse(readSealed(ctx.root,ctx.pin.specification));
 const all=new Map(inventory.files.map(f=>[f.path,f]));assert.equal(all.size,inventory.files.length);
 for(const d of [ctx.pin.specification,ctx.pin.sourceBinding,ctx.pin.index])assert.deepEqual(all.get(d.path),d);
 const prefix='runs/'+caseId+'/'+turnId+'/',sort=rows=>rows.slice().sort((a,b)=>a.path.localeCompare(b.path));
 const issuedFiles=sort(inventory.files.filter(f=>f.path.startsWith(prefix+'issued-packet/'))),promptFiles=sort(inventory.files.filter(f=>f.path===prefix+'prompt.txt'||f.path.startsWith(prefix+'attempts/')&&f.path.endsWith('/prompt.txt'))),toolFiles=sort(inventory.files.filter(f=>f.path.startsWith('issued-public-tools/')));
 assert(issuedFiles.length&&promptFiles.some(f=>f.path===prefix+'prompt.txt')&&toolFiles.length,'Complete actually issued packet, prompts and generic TOOLS required');
 for(const d of [...issuedFiles,...promptFiles,...toolFiles])readSealed(ctx.root,d);
 assert.equal(all.get('issued-public-tools/manifest.json')?.sha256,spec.publicToolManifestSha256);
 const materials={issuedFiles,promptFiles,toolFiles};
 return {publicMaterialsSha256:report.hash(materials),publicMaterialsDefinition:'actual controlled inventory packet+all captured prompts+issued generic TOOLS, collection-relative paths',actualIssuedPublic:{root:ctx.root,caseId,turnId,operatorPin:ctx.pinDescriptor||ctx.source?.pin,specification:ctx.pin.specification,inventory:ctx.pin.inventory,index:ctx.pin.index,sourceBinding:ctx.pin.sourceBinding,editionManifestSha256:spec.editionManifestSha256,...materials}};
}
function rescore({baselineRoot,edition,output,reviewsPath,reviewsSha256,cohortPath,cohortSha256,reportScopeAuthorityPath,reportScopeAuthoritySha256}){
 baselineRoot=fs.realpathSync(baselineRoot);edition=fs.realpathSync(edition);output=path.resolve(output);
 assert(!output.startsWith(edition+path.sep),'Output may not modify corpus');
 assert(Boolean(reviewsPath)===Boolean(reviewsSha256),'External report review needs both path and SHA');
 assert(Boolean(cohortPath)===Boolean(cohortSha256),'Explicit cohort needs both path and SHA');
 assert(Boolean(reportScopeAuthorityPath)===Boolean(reportScopeAuthoritySha256),'Public report-scope authority needs both path and SHA');
 const reportScopes=reportScopeAuthorityPath?e.createPublicReportScopeCompatibility({authorityDescriptor:{path:reportScopeAuthorityPath,sha256:reportScopeAuthoritySha256}}):null;
 const before=codeBinding(),manifestPath=path.join(edition,'manifest.json'),manifest=read(manifestPath),manifestSha256=sha(manifestPath),frozen=read(path.join(baselineRoot,'brief6/SCORING-FROZEN-v38-r1.json')).codeBinding;
 for(const [file,h]of Object.entries(frozen))assert.equal(sha(path.join(ROOT,file)),h,'Frozen scoring changed: '+file);
 for(const f of manifest.files)assert.equal(sha(path.join(edition,f.path)),f.sha256,'Current edition file changed');
 assert.equal(manifest.cases.length,150);const cases=new Map(manifest.cases.map(c=>[c.id,c]));
 const cohort=cohortPath?loadCohort({cohortPath,cohortSha256,manifest,manifestSha256}):null;
 const reviews=loadReviews({reviewsPath,reviewsSha256,cases});
 fs.mkdirSync(output,{recursive:true});const contexts=new Map(),models=[],changes=[],templates=[];
 function context(root){
  if(contexts.has(root))return contexts.get(root);const pinPath=root+'-operator-pin.json',pin=read(pinPath),spec=JSON.parse(readSealed(root,pin.specification));
  const index=JSON.parse(readSealed(root,pin.index)),reader=loadControlledIndex({root,indexPath:pin.index.path,indexSha256:pin.index.sha256,editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256});
  const value={root,reader,pinPath,pin,pinDescriptor:{path:pinPath,sha256:sha(pinPath)},turns:new Map(index.turns.map(t=>[t.caseId+'/'+t.turnId,t]))};contexts.set(root,value);return value;
 }
 for(const [short,model]of [['sol','gpt-6.1-sol'],['luna','gpt-6-luna']]){
  const oldPath=path.join(baselineRoot,'brief6/rescore-r1',short+'-grade-final-v38.json'),old=read(oldPath),oldRows=new Map(old.rows.map(r=>[r.caseId+'/'+r.turnId,r])),rows=[];
  const planned=cohort?cohort.rows.filter(r=>r.model===model):old.rows;
  for(const selected of planned){
   const row=oldRows.get(selected.caseId+'/'+selected.turnId);assert(row,'Retained comparison row missing');
   const c=cases.get(row.caseId),t=c?.turns.find(t=>t.id===row.turnId);assert(t,'Unissued case/turn');
   const referencePath=path.join(edition,t.private),ref=read(referencePath);let numerical,result,source,captured,ctx;
   try{
    if(cohort){ctx=cohort.contexts.get(selected.sourceId);if(ctx.source.phase==='retained'){assert.equal(ctx.root,fs.realpathSync(row.sourceControlRoot),'Retained row changed its preregistered historical source');assert.equal(ctx.source.pin.sha256,row.sealedSourcePin.sha256,'Retained row changed its frozen source pin');if(row.originalAnswerSha256)assert.equal(selected.answerSha256,row.originalAnswerSha256,'Retained row changed its original answer');}const loaded=cohort.readRow(selected);ctx=loaded.context;if(loaded.error)throw loaded.error;captured=loaded.captured;}
    else{ctx=context(fs.realpathSync(row.sourceControlRoot));captured=ctx.reader.readAnswer(c.id,t.id);if(row.originalAnswerSha256)assert.equal(captured.originalAnswerSha256,row.originalAnswerSha256);}
    assert(captured.jobs.every(j=>j.engine===c.engine),'Designated native engine mismatch');
    if(!cohort&&row.sealedSourcePin)assert.equal(ctx.pinDescriptor.sha256,row.sealedSourcePin.sha256,'Historical source operator pin changed');
    const actualPublic=actualIssuedPublicSource(ctx,c.id,t.id),gradingPublicMaterialsSha256=report.hash(manifest.files.filter(f=>f.path.startsWith(t.public+'/')).map(f=>({path:f.path.slice(t.public.length+1),sha256:f.sha256})).sort((a,b)=>a.path.localeCompare(b.path)));
    source={caseId:c.id,turnId:t.id,answerSha256:captured.originalAnswerSha256,referenceSha256:sha(referencePath),...actualPublic,gradingEditionManifestSha256:manifestSha256,gradingPublicMaterialsSha256};
    const reportScopeSource=reportScopes?.sourceFor({root:ctx.root,caseId:c.id,turnId:t.id,reference:{path:referencePath,sha256:source.referenceSha256}});
    numerical=reportScopeSource?reportScopes.evaluateCaptured(ref,captured,reportScopeSource):e.evaluateNumerical(ref,captured.answer,captured.jobs,captured.currentJobIds);
    const record=reviews.get(c.id+'/'+t.id+'/'+source.answerSha256);result=report.apply(ref,captured.answer,numerical,{source,record});
    if(ref.humanReading&&numerical.passed){const binding=report.binding(ref,captured.answer,source);templates.push({kind:'research150-l4-report-review',binding,reviewer:'',verdict:'needs_review',coverage:'all-required-principal-check-claims',claims:[],limitations:['Pending independent review of required principal checks'],reason:'',model});}
   }catch(error){if(!error.outcome)throw error;numerical=result={outcome:error.outcome,passed:error.outcome==='candidate_failure'?false:null,metrics:[],reviewReasons:[error.code],detail:error.message};}
   let provenance={};if(cohort){
    const status=ctx.turns.get(c.id+'/'+t.id),s=ctx.source;
    provenance={originalAnswerSha256:selected.answerSha256,evidenceMapping:captured?.mapping||[],nativeAttemptsThisTurn:status.currentJobIds.length,sourceControlRoot:ctx.root,evidenceStage:s.phase,sourceGrade:null,sealedSourcePin:s.pin,cohortSourceId:s.id,cohortSourcePhase:s.phase,previousGrade:{scoringVersion:row.scoringVersion,passed:row.passed,outcome:row.outcome,sourceControlRoot:row.sourceControlRoot,originalAnswerSha256:row.originalAnswerSha256}};
   }
   const fresh={...row,...provenance,scoringVersion:'v3.10',numericalPassed:numerical.passed,outcome:result.outcome,passed:result.passed,failures:result.metrics.filter(m=>!m.pass),reasonCodes:result.reviewReasons||[],detail:result.detail,reportReview:result.reportReview,reviewSource:source,publicReportScopeAudit:numerical.publicReportScopeAudit||null};rows.push(fresh);
   if(fresh.outcome!==row.outcome||fresh.passed!==row.passed||fresh.numericalPassed!==row.passed)changes.push({model,caseId:c.id,turnId:t.id,before:{outcome:row.outcome,passed:row.passed},after:{outcome:fresh.outcome,passed:fresh.passed,numericalPassed:fresh.numericalPassed},failures:fresh.failures,reportReview:fresh.reportReview});
   if(rows.length%10===0)console.log(JSON.stringify({model,completed:rows.length,total:planned.length}));
  }
  const counts={};for(const r of rows)counts[r.outcome]=(counts[r.outcome]||0)+1;
  const caseRows=manifest.cases.map(c=>{const ts=rows.filter(r=>r.caseId===c.id);assert.equal(ts.length,c.turns.length);assert.equal(new Set(ts.map(t=>t.turnId)).size,ts.length);return {caseId:c.id,level:c.level,family:c.family,turns:ts.length,allPassed:ts.every(r=>r.passed===true),unresolved:ts.some(r=>r.passed===null),allNumericalPassed:ts.every(r=>r.numericalPassed===true)};});
  const result={kind:cohort?'research150-v310-selected-cohort-rescore':'research150-v310-retained-cohort-rescore',at:new Date().toISOString(),model,cases:manifest.cases.length,plannedTurns:rows.length,manifestSha256,evaluationCode:before,reportScopeAuthority:reportScopeAuthorityPath?{path:reportScopeAuthorityPath,sha256:reportScopeAuthoritySha256}:null,cohort:cohort?.bindings,counts,caseRows,rows,newCandidateCalls:0,newNativeCalls:0,reportPolicy:'Required principal-check reports need trusted independent source-bound review; unreviewed reports remain needs_review. This score is not wholly automatic.'};
  fs.writeFileSync(path.join(output,short+'-grade-final-v310.json'),JSON.stringify(result,null,2)+'\n');models.push({model,counts,numericalPassed:rows.filter(r=>r.numericalPassed===true).length,passed:rows.filter(r=>r.passed===true).length});
 }
 assert.deepEqual(codeBinding(),before,'Scoring source changed during rescore');
 fs.writeFileSync(path.join(output,'REPORT-REVIEW-TEMPLATES.json'),JSON.stringify({kind:'research150-l4-report-review-manifest',reviews:templates},null,2)+'\n');
 const summary={at:new Date().toISOString(),edition,manifestSha256,reportScopeAuthority:reportScopeAuthorityPath?{path:reportScopeAuthorityPath,sha256:reportScopeAuthoritySha256}:null,evaluationCode:before,cohort:cohort?.bindings,models,changes,reviews:reviewsPath?{path:reviewsPath,sha256:reviewsSha256}:null,newCandidateCalls:0,newNativeCalls:0};
 fs.writeFileSync(path.join(output,'RESCORE-v310.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify({done:true,models,changes:changes.length,pendingReviewTemplates:templates.length}));return summary;
}
if(require.main===module){const args={};for(let i=2;i<process.argv.length;i+=2){const k={'--baseline-root':'baselineRoot','--edition':'edition','--output':'output','--reviews':'reviewsPath','--reviews-sha256':'reviewsSha256','--cohort':'cohortPath','--cohort-sha256':'cohortSha256','--report-scope-authority':'reportScopeAuthorityPath','--report-scope-authority-sha256':'reportScopeAuthoritySha256'}[process.argv[i]];assert(k&&process.argv[i+1]);args[k]=process.argv[i+1];}assert(args.baselineRoot&&args.edition&&args.output);rescore(args);}
module.exports={rescore,loadReviews,actualIssuedPublicSource};
