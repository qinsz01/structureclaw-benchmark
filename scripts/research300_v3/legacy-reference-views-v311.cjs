'use strict';
// Optional operator-owned legacy-public reference views. Never candidate flags.
// All actual observations/receipts and the strict evaluator remain unchanged.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const read=p=>JSON.parse(fs.readFileSync(p)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function verifyBytes(d){assert(d&&typeof d.path==='string'&&/^[a-f0-9]{64}$/.test(d.sha256),'Pinned trusted descriptor required');assert.equal(sha(d.path),d.sha256,'Legacy reference-view artifact changed: '+d.path);return d;}
function pinned(d){verifyBytes(d);return read(d.path);}
const key=s=>JSON.stringify([s.packetManifest.path,s.packetManifest.sha256,s.reference.path,s.reference.sha256]);
function create({authorityDescriptor}){
 const E=require('./evaluate-v310.cjs'),C=require('./code-closure-v310.cjs'),a=pinned(authorityDescriptor);
 assert.equal(a.kind,'research150-source-bound-finite-legacy-reference-views-authority');
 assert.equal(a.wrapper.path,fs.realpathSync(__filename));verifyBytes(a.wrapper);
 const code=pinned(a.sourceClosure).codeBinding;assert.deepEqual(C.codeBinding(),code);
 const canonicalAuthority=pinned(a.canonicalReportScopeAuthority);assert.deepEqual(canonicalAuthority.sourceClosure,a.sourceClosure);
 const canonical=E.createPublicReportScopeCompatibility({authorityDescriptor:a.canonicalReportScopeAuthority});
 assert(Array.isArray(a.entries));const entries=new Map(),viewCache=new Map(),effective=new WeakMap();
 function verifyView(entry,v){
  assert(typeof v.id==='string'&&v.id&&Array.isArray(v.rules)&&v.rules.length&&v.rules.every(n=>entry.rules.includes(n)));
  const reference=pinned(v.reference),generation=pinned(v.generationManifest),approval=pinned(v.referenceViewAcceptance);
  assert.equal(generation.kind,'research150-independent-legacy-reference-view-generation');
  assert.equal(approval.kind,'research150-legacy-reference-view-acceptance');
  assert.equal(approval.caseId,entry.caseId);assert.equal(approval.turnId,entry.turnId);assert.equal(generation.caseId,entry.caseId);assert.equal(generation.turnId,entry.turnId);
  assert(typeof approval.reviewer==='string'&&approval.reviewer.trim());
  assert.deepEqual(generation.mainReference,entry.mainSource.reference);assert.deepEqual(generation.actualIssuedPacket,entry.mainSource.packetManifest);
  assert.deepEqual(generation.outputReference,v.reference);assert.deepEqual(generation.sourceClosure,a.sourceClosure);
  assert.deepEqual(approval.generationManifest,v.generationManifest);assert.deepEqual(approval.outputReference,v.reference);
  assert.deepEqual(approval.mainReference,entry.mainSource.reference);assert.deepEqual(approval.actualIssuedPacket,entry.mainSource.packetManifest);assert.deepEqual(approval.sourceClosure,a.sourceClosure);
  assert.deepEqual(approval.rules,v.rules);assert.equal(generation.candidateObservedValuesUsed,false,'Candidate observations cannot generate expected truth');
  assert.equal(generation.noCandidateAnswerNumericValuesUsed,true);
  assert(Array.isArray(generation.inputFiles)&&generation.inputFiles.length);
  assert(Array.isArray(approval.oldPublicAdoptions)&&approval.oldPublicAdoptions.length);
  for(const d of [generation.generatorSource,generation.independentMathematicalProof,...generation.inputFiles,...approval.oldPublicAdoptions]){assert(d&&typeof d.path==='string');assert.equal(sha(d.path),d.sha256,'Independent view provenance changed');}
  assert(Array.isArray(approval.oldPublicAdoptions)&&approval.oldPublicAdoptions.length);
  const main=pinned(entry.mainSource.reference);assert.equal(reference.kind,main.kind);assert.equal(reference.engine,main.engine);
  assert.equal(generation.completeRequestedContract,true,'Partial-Q comparisons cannot be registered as complete views');
  assert.equal(approval.completeMechanicalAndRequestedContract,true);
  if(main.kind==='project'){
   assert(v.economicProof,'A changed design branch needs its own economic evidence');pinned(v.economicProof);
   assert(['exact-independent-optimum','exact-objective-invariance'].includes(approval.economicQualification),'Economic intervals/infeasibility require a separately reviewed decision predicate; they cannot be passed off as an exact core optimum');
   const economic=pinned(v.economicProof);assert.deepEqual(economic.outputReference,v.reference);assert.deepEqual(economic.mainReference,entry.mainSource.reference);assert.equal(economic.noCandidateObservedValuesUsed,true);assert(Array.isArray(economic.independentEvidence)&&economic.independentEvidence.length);economic.independentEvidence.forEach(verifyBytes);
  }
  const childAuthority=pinned(v.reportScopeAuthority);assert.deepEqual(childAuthority.sourceClosure,a.sourceClosure);
  assert(childAuthority.entries.some(e=>key({packetManifest:e.packetManifest,reference:e.reference})===key({packetManifest:entry.mainSource.packetManifest,reference:v.reference})),'Alternate ref needs an exactly bound branch report-scope authority');
  const wrapper=E.createPublicReportScopeCompatibility({authorityDescriptor:v.reportScopeAuthority});
  return {reference,generation,approval,wrapper};
 }
 for(const entry of a.entries){
  assert(typeof entry.caseId==='string'&&/^t[1-4]$/.test(entry.turnId));
  assert.deepEqual(entry.mainSource.sourceClosure,a.sourceClosure);
  assert(['complete-reviewed-finite-views','open-old-public-branch-family'].includes(entry.coverageStatus));
  assert(Array.isArray(entry.rules)&&entry.rules.length&&entry.rules.every(n=>Number.isInteger(n)&&n>=1&&n<=20));
  const k=key(entry.mainSource);assert(!entries.has(k),'Duplicate legacy-main source selector');entries.set(k,entry);
  const ca=canonicalAuthority.entries.filter(e=>key({packetManifest:e.packetManifest,reference:e.reference})===k);assert.equal(ca.length,1);
  assert.equal(ca[0].mode,'legacy-unscoped-report','Only trusted originally unclarified packets receive legacy branches');
  const packet=pinned(entry.mainSource.packetManifest);assert.equal(packet.kind,'research150-controlled-issued-public-packet');assert.equal(packet.caseId,entry.caseId);assert.equal(packet.turnId,entry.turnId);
  const {readSealed}=require('./controlled-evidence-v37.cjs'),op=pinned(packet.operatorPin),spec=JSON.parse(readSealed(packet.root,op.specification));
  assert.equal(entry.originalEditionManifestSha256,spec.editionManifestSha256);
  assert(a.allowedOriginalEditionManifestSha256.includes(spec.editionManifestSha256),'New explicit public edition is not an old-policy authority');
  assert(Array.isArray(entry.allowedViews)&&entry.allowedViews.length<=32,'Finite reviewed view list required');
  assert(Array.isArray(entry.oldPublicScopeEvidence)&&entry.oldPublicScopeEvidence.length,'Independently established original-public scope required');entry.oldPublicScopeEvidence.forEach(verifyBytes);
  if(entry.coverageStatus==='complete-reviewed-finite-views'){
   assert(entry.allowedViews.length,'A closed family requires an actual complete finite view');
   const proof=pinned(entry.coverageProof);assert.equal(proof.kind,'research150-independent-finite-public-view-exhaustiveness-proof');
   assert.deepEqual(proof.mainSource,entry.mainSource);assert.deepEqual(proof.rules,entry.rules);assert.deepEqual(proof.allowedViewIds,entry.allowedViews.map(v=>v.id));
   assert.equal(proof.allReasonableOldPhysicalViewsCovered,true);assert(typeof proof.reviewer==='string'&&proof.reviewer.trim());assert(Array.isArray(proof.independentEvidence)&&proof.independentEvidence.length);proof.independentEvidence.forEach(verifyBytes);
  }
  const seen=new Set();for(const v of entry.allowedViews){assert(!seen.has(v.id),'Duplicate reference-view id');seen.add(v.id);viewCache.set(k+'/'+v.id,verifyView(entry,v));}
 }
 function knownIndependentFailure(entry,actualAnswerSha256){
  if(!actualAnswerSha256)return null;
  for(const descriptor of entry.independentFailureReviews||[]){const r=pinned(descriptor);
   assert.equal(r.kind,'research150-source-bound-independent-candidate-failure-review');
   assert.deepEqual(r.mainSource,entry.mainSource);assert.deepEqual(r.sourceClosure,a.sourceClosure);
   if(r.originalAnswerSha256!==actualAnswerSha256)continue;
   assert.equal(r.verdict,'independent-candidate-failure');assert(typeof r.reviewer==='string'&&r.reviewer.trim());
   assert(Array.isArray(r.claims)&&r.claims.length&&r.claims.every(c=>c.comparisonPassed===false&&typeof c.requiredClaim==='string'&&c.requiredClaim.trim()&&c.requiredPublicClaim===true&&c.independentOfUnrequiredSupplementaryText===true&&c.allUnclosedReasonableBranchesPreserveFailure===true&&c.publicContract&&c.independentEvidence&&c.branchInvariantFailureEvidence&&c.registeredPolicyProof));
   assert.deepEqual(r.openBranchRules,entry.rules);assert.equal(r.originalEditionManifestSha256,entry.originalEditionManifestSha256);
   for(const c of r.claims){for(const d of [c.publicContract,c.independentEvidence,c.branchInvariantFailureEvidence,c.registeredPolicyProof])verifyBytes(d);const invariant=pinned(c.branchInvariantFailureEvidence);assert.equal(invariant.kind,'research150-independent-required-claim-branch-invariant-failure');assert.equal(invariant.originalAnswerSha256,r.originalAnswerSha256);assert.deepEqual(invariant.mainSource,entry.mainSource);assert.deepEqual(invariant.openBranchRules,entry.rules);assert.deepEqual(invariant.registeredPolicyProof,c.registeredPolicyProof);assert.equal(invariant.requiredClaim,c.requiredClaim);assert.equal(invariant.failurePersistsAcrossEveryReasonableRegisteredAndUnclosedBranch,true);assert.equal(invariant.comparisonUsesRegisteredEngineeringPrecision,true);assert(Array.isArray(invariant.independentDerivations)&&invariant.independentDerivations.length);invariant.independentDerivations.forEach(verifyBytes);}
   return {descriptor,record:r};
  }return null;
 }
 function finish(result,ref,source,chosen,attempts,controlled){
  assert.deepEqual(C.codeBinding(),code);
  const descriptor=chosen?.reference||source?.reference||null;
  const answerResult={...result,legacyPublicViewAudit:{authority:authorityDescriptor,actualIssuedPacket:source?.packetManifest||null,mainReference:source?.reference||null,effectiveReference:descriptor,chosenViewId:chosen?.id||null,wholeCoreAttempts:attempts,strictMainDiagnostic:attempts[0]||null,controlledOriginalCaptureRevalidated:controlled,strictMainFailureIsNotAloneFinalCandidateBlame:Boolean(source&&entries.has(key(source))),registeredLegacyCoverage:source?entries.get(key(source))?.coverageStatus||'not-registered':'strict-default'}};
  effective.set(answerResult,{reference:ref,referenceDescriptor:descriptor,mainReferenceDescriptor:source?.reference||null});
  return answerResult;
 }
 function choose(ref,answer,jobs,currentIds,source,initial,captured){
  const entry=source?entries.get(key(source)):null,originals=[ref,answer,jobs].map(x=>JSON.stringify(x)),attempts=[{id:'strict-main',reference:source?.reference||null,passed:initial.passed,outcome:initial.outcome,metrics:initial.metrics,publicReportScopeAudit:initial.publicReportScopeAudit||null}];
  function done(result,actualRef,chosen=null){[ref,answer,jobs].forEach((x,i)=>assert.equal(JSON.stringify(x),originals[i]));return finish(result,actualRef,source,chosen,attempts,Boolean(captured));}
  if(initial.passed||!entry)return done(initial,ref);
  assert.deepEqual(source,entry.mainSource,'Legacy caller source differs from the exact registered triple');
  let unresolved=initial.passed===null;
  for(const v of entry.allowedViews){const ctx=verifyView(entry,v),altSource={packetManifest:source.packetManifest,reference:v.reference,sourceClosure:a.sourceClosure};
   const r=captured?ctx.wrapper.evaluateCaptured(ctx.reference,captured,altSource):ctx.wrapper.evaluateNumerical(ctx.reference,answer,jobs,currentIds,altSource);
   attempts.push({id:v.id,reference:v.reference,generationManifest:v.generationManifest,referenceViewAcceptance:v.referenceViewAcceptance,passed:r.passed,outcome:r.outcome,metrics:r.metrics,publicReportScopeAudit:r.publicReportScopeAudit||null});
   if(r.passed===true)return done(r,ctx.reference,v);unresolved||=r.passed===null;
  }
  const independent=knownIndependentFailure(entry,captured?.originalAnswerSha256);
  if(independent)return done({...initial,passed:false,outcome:'candidate_failure',legacyIndependentFailureReview:independent},ref);
  if(unresolved||entry.coverageStatus!=='complete-reviewed-finite-views')return done({...initial,passed:null,outcome:'needs_review',reviewReasons:[...(initial.reviewReasons||[]),'Original public physical/report branch remains unresolved; strict new-reference mismatch is not a candidate-error verdict.']},ref);
  return done(initial,ref);
 }
 function evaluateNumerical(ref,answer,jobs,currentIds=[],source){assert.deepEqual(C.codeBinding(),code);return choose(ref,answer,jobs,currentIds,source,canonical.evaluateNumerical(ref,answer,jobs,currentIds,source),null);}
 function evaluateCaptured(ref,captured,source){assert.deepEqual(C.codeBinding(),code);return choose(ref,captured.answer,captured.jobs,captured.currentJobIds,source,canonical.evaluateCaptured(ref,captured,source),captured);}
 function assertCompleteCohortCoverage(plannedRows){
  assert.equal(a.completeOriginalCohortAuthority,true,'Partial prototypes cannot rescore the final historical cohort');
  const coverage=pinned(a.completeOriginalCohortCoverage);assert.equal(coverage.kind,'research150-independent-actual-issued-cohort-physical-branch-coverage');
  assert.deepEqual(coverage.sourceClosure,a.sourceClosure);assert.equal(coverage.objectiveAllPublicCasesAndTurnsReviewed,true);
  assert(Array.isArray(coverage.publicScopeAdoptions)&&coverage.publicScopeAdoptions.length);coverage.publicScopeAdoptions.forEach(verifyBytes);
  assert.equal(plannedRows.length,536,'Full original cohort has two actual models by 268 turns, including delivery-unavailable rows');
  assert(Array.isArray(coverage.rows));assert.equal(coverage.rows.length,536);const rowKey=r=>JSON.stringify([r.model,r.caseId,r.turnId]);
  const rows=new Map(coverage.rows.map(r=>[rowKey(r),r]));assert.equal(rows.size,536);
  const selected=new Set(),counts=new Map();
  for(const planned of plannedRows){const k=rowKey(planned);assert(!selected.has(k),'Duplicate actual cohort selector');selected.add(k);counts.set(planned.model,(counts.get(planned.model)||0)+1);const row=rows.get(k);assert(row,'Unclassified planned actual-issued row');
   if(planned.source){assert.deepEqual(row.mainSource,planned.source);assert(!row.deliveryOnlyUnavailablePacket);const entry=entries.get(key(planned.source));
    if(row.affectedRules.length){assert(entry,'An old physical branch family must remain registered even if no answer was delivered');assert.deepEqual(entry.rules,row.affectedRules);}
    else{assert.equal(row.disposition,'independently-unaffected-physical-contract');assert(Array.isArray(row.independentEvidence)&&row.independentEvidence.length);row.independentEvidence.forEach(verifyBytes);}
   }else{
    assert.equal(planned.deliveryOnlyUnavailablePacket,true);assert.equal(row.deliveryOnlyUnavailablePacket,true);assert.equal(row.disposition,'delivery-only-source-packet-unavailable-no-physical-verdict');
    const proof=pinned(row.deliveryOnlyEvidence);assert.equal(proof.kind,'research150-independent-actual-issued-packet-unavailable-delivery-proof');assert.equal(proof.model,planned.model);assert.equal(proof.caseId,planned.caseId);assert.equal(proof.turnId,planned.turnId);assert.deepEqual(proof.sourceClosure,a.sourceClosure);assert.equal(proof.noCandidatePhysicsVerdict,true);assert(Array.isArray(proof.independentEvidence)&&proof.independentEvidence.length);proof.independentEvidence.forEach(verifyBytes);
   }
  }
  assert.deepEqual([...selected].sort(),[...rows.keys()].sort(),'Authority must cover the exact entire planned cohort, not just successful readAnswer rows');
  assert.deepEqual([...counts].sort(),[['gpt-6-luna',268],['gpt-6.1-sol',268]].sort());
  return {authority:authorityDescriptor,coverage:a.completeOriginalCohortCoverage,uniquePlannedRows:selected.size,modelTurnCounts:Object.fromEntries(counts),deliveryOnlyPacketExceptions:plannedRows.filter(r=>!r.source).length};
 }
 function reportContext(result,actualSource){
  const context=effective.get(result);assert(context,'Report context must come from this actual evaluation result');
  const source={...actualSource,referenceSha256:context.referenceDescriptor?.sha256||actualSource.referenceSha256,mainReferenceSha256:context.mainReferenceDescriptor?.sha256||actualSource.referenceSha256,legacyPublicViewAudit:result.legacyPublicViewAudit};
  return {reference:context.reference,source};
 }
 return {evaluateNumerical,evaluateCaptured,sourceFor:canonical.sourceFor,reportContext,authorityDescriptor,assertCompleteCohortCoverage};
}

const {loadControlledIndex,readSealed}=require('./controlled-evidence-v37.cjs');
const e=require('./evaluate-v310.cjs'),report=require('./report-review-v310.cjs'),{codeBinding}=require('./code-closure-v310.cjs'),{loadCohort}=require('./cohort-input-v39.cjs');
const {loadReviews,actualIssuedPublicSource}=require('./rescore_research150_v310.cjs');
const ROOT=path.resolve(__dirname,'../..');
function rescoreLegacy({baselineRoot,edition,output,reviewsPath,reviewsSha256,cohortPath,cohortSha256,legacyReferenceAuthorityPath,legacyReferenceAuthoritySha256}){
 baselineRoot=fs.realpathSync(baselineRoot);edition=fs.realpathSync(edition);output=path.resolve(output);
 assert(!output.startsWith(edition+path.sep),'Output may not modify corpus');
 assert(!fs.existsSync(output),'New exclusive output directory required');
 assert(Boolean(reviewsPath)===Boolean(reviewsSha256),'External report review needs both path and SHA');
 assert(!cohortPath&&!cohortSha256,'Legacy-physical entry is retained-original-only; fresh/selected cohorts use unchanged strict96 rescore');
 assert(legacyReferenceAuthorityPath&&legacyReferenceAuthoritySha256,'Final old-cohort entry requires the operator legacy-reference authority');
 const authority=pinned({path:legacyReferenceAuthorityPath,sha256:legacyReferenceAuthoritySha256});assert.equal(authority.completeOriginalCohortAuthority,true,'Partial view prototypes cannot launch the final retained rescore');
 assert(Array.isArray(authority.outputRoots)&&authority.outputRoots.length,'Operator-owned output roots required');assert(authority.outputRoots.some(r=>typeof r==='string'&&path.isAbsolute(r)&&fs.realpathSync(r)===r&&output.startsWith(r+path.sep)),'Output is outside the independently trusted operator roots');
 const reportScopes=create({authorityDescriptor:{path:legacyReferenceAuthorityPath,sha256:legacyReferenceAuthoritySha256}});
 const before=codeBinding(),manifestPath=path.join(edition,'manifest.json'),manifest=read(manifestPath),manifestSha256=sha(manifestPath),frozen=read(path.join(baselineRoot,'brief6/SCORING-FROZEN-v38-r1.json')).codeBinding;
 for(const [file,h]of Object.entries(frozen))assert.equal(sha(path.join(ROOT,file)),h,'Frozen scoring changed: '+file);
 for(const f of manifest.files)assert.equal(sha(path.join(edition,f.path)),f.sha256,'Current edition file changed');
 assert.equal(manifest.cases.length,150);const cases=new Map(manifest.cases.map(c=>[c.id,c]));
 const cohort=cohortPath?loadCohort({cohortPath,cohortSha256,manifest,manifestSha256}):null;
 const coverageSelectors=[],preclassified=new Map();
 const reviews=loadReviews({reviewsPath,reviewsSha256,cases});
 fs.mkdirSync(output,{recursive:true});const contexts=new Map(),models=[],changes=[],templates=[];
 function context(root){
  if(contexts.has(root))return contexts.get(root);const pinPath=root+'-operator-pin.json',pin=read(pinPath),spec=JSON.parse(readSealed(root,pin.specification));
  const index=JSON.parse(readSealed(root,pin.index)),reader=loadControlledIndex({root,indexPath:pin.index.path,indexSha256:pin.index.sha256,editionManifestSha256:spec.editionManifestSha256,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,executionSpecificationSha256:pin.specification.sha256});
  const value={root,reader,pinPath,pin,pinDescriptor:{path:pinPath,sha256:sha(pinPath)},turns:new Map(index.turns.map(t=>[t.caseId+'/'+t.turnId,t]))};contexts.set(root,value);return value;
 }
 // Enumerate every planned issued row before readAnswer, including the 64
 // historical unavailable deliveries. No successful-answer subset can satisfy
 // the final coverage gate. Exceptional missing packet evidence is external,
 // independently pinned and can only yield a delivery outcome.
 for(const [short,model]of [['sol','gpt-6.1-sol'],['luna','gpt-6-luna']]){
  const old=read(path.join(baselineRoot,'brief6/rescore-r1',short+'-grade-final-v38.json')),byId=new Map(old.rows.map(r=>[r.caseId+'/'+r.turnId,r]));
  const planned=cohort?cohort.rows.filter(r=>r.model===model):old.rows;
  for(const selected of planned){const oldRow=byId.get(selected.caseId+'/'+selected.turnId),c=cases.get(selected.caseId),t=c?.turns.find(t=>t.id===selected.turnId);assert(oldRow&&t);const reference={path:path.join(edition,t.private),sha256:sha(path.join(edition,t.private))},k=model+'/'+c.id+'/'+t.id;
   try{const ctx=cohort?cohort.contexts.get(selected.sourceId):context(fs.realpathSync(oldRow.sourceControlRoot));
    const issued=actualIssuedPublicSource(ctx,c.id,t.id);const source=reportScopes.sourceFor({root:ctx.root,caseId:c.id,turnId:t.id,reference});assert(source,'Actual planned issued packet/ref/source must be registered, before reading its answer');
    const row={model,caseId:c.id,turnId:t.id,source};coverageSelectors.push(row);preclassified.set(k,{row,ctx,issued});
   }catch(error){const authority=pinned({path:legacyReferenceAuthorityPath,sha256:legacyReferenceAuthoritySha256}),coverage=pinned(authority.completeOriginalCohortCoverage),exception=coverage.rows.find(r=>r.model===model&&r.caseId===c.id&&r.turnId===t.id&&r.deliveryOnlyUnavailablePacket===true);if(!exception)throw error;
    const proof=pinned(exception.deliveryOnlyEvidence);assert.equal(error.code,'ENOENT','Only a real missing path may be an independently certified missing-packet exception; hash/source/authority/program errors must stop');assert.equal(proof.observedErrorCode,'ENOENT');assert.equal(proof.observedMissingAbsolutePath,path.resolve(error.path));assert.equal(proof.observedMissingAbsolutePath,exception.observedMissingAbsolutePath);assert.equal(proof.exceptionReason,'original-issued-packet-or-collector-source-file-absent');
    const row={model,caseId:c.id,turnId:t.id,source:null,deliveryOnlyUnavailablePacket:true};coverageSelectors.push(row);preclassified.set(k,{row,deliveryError:error.message,deliveryMissingPath:proof.observedMissingAbsolutePath});
   }
  }
 }
 const completeLegacyCoverage=reportScopes.assertCompleteCohortCoverage(coverageSelectors);
 for(const [short,model]of [['sol','gpt-6.1-sol'],['luna','gpt-6-luna']]){
  const oldPath=path.join(baselineRoot,'brief6/rescore-r1',short+'-grade-final-v38.json'),old=read(oldPath),oldRows=new Map(old.rows.map(r=>[r.caseId+'/'+r.turnId,r])),rows=[];
  const planned=cohort?cohort.rows.filter(r=>r.model===model):old.rows;
  for(const selected of planned){
   const row=oldRows.get(selected.caseId+'/'+selected.turnId);assert(row,'Retained comparison row missing');
   const c=cases.get(row.caseId),t=c?.turns.find(t=>t.id===row.turnId);assert(t,'Unissued case/turn');
   const referencePath=path.join(edition,t.private),ref=read(referencePath);let numerical,result,source,captured,ctx;
   try{
    const classified=preclassified.get(model+'/'+c.id+'/'+t.id);assert(classified);if(!classified.row.source){const error=Error(classified.deliveryError);error.outcome='delivery_failure';error.code='source_packet_unavailable_independently_recorded';throw error;}
    if(cohort){ctx=cohort.contexts.get(selected.sourceId);if(ctx.source.phase==='retained'){assert.equal(ctx.root,fs.realpathSync(row.sourceControlRoot),'Retained row changed its preregistered historical source');assert.equal(ctx.source.pin.sha256,row.sealedSourcePin.sha256,'Retained row changed its frozen source pin');if(row.originalAnswerSha256)assert.equal(selected.answerSha256,row.originalAnswerSha256,'Retained row changed its original answer');}const loaded=cohort.readRow(selected);ctx=loaded.context;if(loaded.error)throw loaded.error;captured=loaded.captured;}
    else{ctx=context(fs.realpathSync(row.sourceControlRoot));captured=ctx.reader.readAnswer(c.id,t.id);if(row.originalAnswerSha256)assert.equal(captured.originalAnswerSha256,row.originalAnswerSha256);}
    assert(captured.jobs.every(j=>j.engine===c.engine),'Designated native engine mismatch');
    if(!cohort&&row.sealedSourcePin)assert.equal(ctx.pinDescriptor.sha256,row.sealedSourcePin.sha256,'Historical source operator pin changed');
    const actualPublic=actualIssuedPublicSource(ctx,c.id,t.id),gradingPublicMaterialsSha256=report.hash(manifest.files.filter(f=>f.path.startsWith(t.public+'/')).map(f=>({path:f.path.slice(t.public.length+1),sha256:f.sha256})).sort((a,b)=>a.path.localeCompare(b.path)));
    source={caseId:c.id,turnId:t.id,answerSha256:captured.originalAnswerSha256,referenceSha256:sha(referencePath),...actualPublic,gradingEditionManifestSha256:manifestSha256,gradingPublicMaterialsSha256};
    const reportScopeSource=classified.row.source;
    assert(reportScopeSource,'Every retained row needs its actual-issued/ref/source identity classified before final grading');
    numerical=reportScopeSource?reportScopes.evaluateCaptured(ref,captured,reportScopeSource):e.evaluateNumerical(ref,captured.answer,captured.jobs,captured.currentJobIds);
    const effectiveContext=reportScopes.reportContext(numerical,source);source=effectiveContext.source;const effectiveRef=effectiveContext.reference;
    const record=reviews.get(c.id+'/'+t.id+'/'+source.answerSha256);result=report.apply(effectiveRef,captured.answer,numerical,{source,record});
    if(ref.humanReading&&numerical.passed){const binding=report.binding(effectiveRef,captured.answer,source);templates.push({kind:'research150-l4-report-review',binding,reviewer:'',verdict:'needs_review',coverage:'all-required-principal-check-claims',claims:[],limitations:['Pending independent review of required principal checks'],reason:'',model});}
   }catch(error){if(!error.outcome)throw error;numerical=result={outcome:error.outcome,passed:error.outcome==='candidate_failure'?false:null,metrics:[],reviewReasons:[error.code],detail:error.message};}
   let provenance={};if(cohort){
    const status=ctx.turns.get(c.id+'/'+t.id),s=ctx.source;
    provenance={originalAnswerSha256:selected.answerSha256,evidenceMapping:captured?.mapping||[],nativeAttemptsThisTurn:status.currentJobIds.length,sourceControlRoot:ctx.root,evidenceStage:s.phase,sourceGrade:null,sealedSourcePin:s.pin,cohortSourceId:s.id,cohortSourcePhase:s.phase,previousGrade:{scoringVersion:row.scoringVersion,passed:row.passed,outcome:row.outcome,sourceControlRoot:row.sourceControlRoot,originalAnswerSha256:row.originalAnswerSha256}};
   }
   const fresh={...row,...provenance,scoringVersion:'v3.10',numericalPassed:numerical.passed,outcome:result.outcome,passed:result.passed,failures:result.metrics.filter(m=>!m.pass),reasonCodes:result.reviewReasons||[],detail:result.detail,reportReview:result.reportReview,reviewSource:source,publicReportScopeAudit:numerical.publicReportScopeAudit||null,legacyPublicViewAudit:numerical.legacyPublicViewAudit||null};rows.push(fresh);
   if(fresh.outcome!==row.outcome||fresh.passed!==row.passed||fresh.numericalPassed!==row.passed)changes.push({model,caseId:c.id,turnId:t.id,before:{outcome:row.outcome,passed:row.passed},after:{outcome:fresh.outcome,passed:fresh.passed,numericalPassed:fresh.numericalPassed},failures:fresh.failures,reportReview:fresh.reportReview});
   if(rows.length%10===0)console.log(JSON.stringify({model,completed:rows.length,total:planned.length}));
  }
  const counts={};for(const r of rows)counts[r.outcome]=(counts[r.outcome]||0)+1;
  const caseRows=manifest.cases.map(c=>{const ts=rows.filter(r=>r.caseId===c.id);assert.equal(ts.length,c.turns.length);assert.equal(new Set(ts.map(t=>t.turnId)).size,ts.length);return {caseId:c.id,level:c.level,family:c.family,turns:ts.length,allPassed:ts.every(r=>r.passed===true),unresolved:ts.some(r=>r.passed===null),allNumericalPassed:ts.every(r=>r.numericalPassed===true)};});
  const result={kind:cohort?'research150-v310-selected-cohort-rescore':'research150-v310-retained-cohort-rescore',at:new Date().toISOString(),model,cases:manifest.cases.length,plannedTurns:rows.length,manifestSha256,evaluationCode:before,legacyReferenceAuthority:{path:legacyReferenceAuthorityPath,sha256:legacyReferenceAuthoritySha256},cohort:cohort?.bindings,counts,caseRows,rows,newCandidateCalls:0,newNativeCalls:0,reportPolicy:'Required principal-check reports need trusted independent source-bound review; unreviewed reports remain needs_review. This score is not wholly automatic.'};
  reportScopes.assertCompleteCohortCoverage(coverageSelectors);
  fs.writeFileSync(path.join(output,short+'-grade-final-v310.json'),JSON.stringify(result,null,2)+'\n');models.push({model,counts,numericalPassed:rows.filter(r=>r.numericalPassed===true).length,passed:rows.filter(r=>r.passed===true).length});
 }
 assert.deepEqual(codeBinding(),before,'Scoring source changed during rescore');
 fs.writeFileSync(path.join(output,'REPORT-REVIEW-TEMPLATES.json'),JSON.stringify({kind:'research150-l4-report-review-manifest',reviews:templates},null,2)+'\n');
 reportScopes.assertCompleteCohortCoverage(coverageSelectors);
 const summary={completeLegacyCoverage,at:new Date().toISOString(),edition,manifestSha256,legacyReferenceAuthority:{path:legacyReferenceAuthorityPath,sha256:legacyReferenceAuthoritySha256},evaluationCode:before,cohort:cohort?.bindings,models,changes,reviews:reviewsPath?{path:reviewsPath,sha256:reviewsSha256}:null,newCandidateCalls:0,newNativeCalls:0};
 fs.writeFileSync(path.join(output,'RESCORE-v310.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify({done:true,models,changes:changes.length,pendingReviewTemplates:templates.length}));return summary;
}
module.exports={create,rescoreLegacy};
if(require.main===module){const args={};for(let i=2;i<process.argv.length;i+=2){const k={'--baseline-root':'baselineRoot','--edition':'edition','--output':'output','--reviews':'reviewsPath','--reviews-sha256':'reviewsSha256','--cohort':'cohortPath','--cohort-sha256':'cohortSha256','--legacy-reference-authority':'legacyReferenceAuthorityPath','--legacy-reference-authority-sha256':'legacyReferenceAuthoritySha256'}[process.argv[i]];assert(k&&process.argv[i+1]);args[k]=process.argv[i+1];}assert(args.baselineRoot&&args.edition&&args.output);rescoreLegacy(args);}

