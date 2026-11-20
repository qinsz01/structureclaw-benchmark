'use strict';
// Explicit full development regression. Never grants publication eligibility.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {isDeepStrictEqual}=require('node:util');
const {loadControlledIndex,readSealed}=require('./controlled-evidence-v36.cjs');
const evaluator=require('./evaluate-v36.cjs');
const {auditInventory}=require('./inventory-v35.cjs');
const {codeBinding}=require('./code-closure-v36.cjs');
const {verify:verifyReferenceRuntime}=require('./reference-runtime-v36.cjs');
const ROOT=path.resolve(__dirname,'../..'),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const assert=(ok,message)=>{if(!ok)throw Error(message);};
const outcomes=['passed','candidate_failure','blocked_configuration','ungradable_evidence','needs_review'];
function repairCases(reg,allCases){
 assert(reg.kind==='v3-v6-l4-human-repair-preregistration'&&reg.repair,'EXPLICIT_REPAIR_AUTHORITY_REQUIRED');
 const r=reg.repair,ids=reg.rerunCaseIds;
 assert(Array.isArray(ids)&&ids.length>0&&ids.length<=18&&new Set(ids).size===ids.length&&isDeepStrictEqual(ids,r.affectedCaseIds),'REPAIR_SCOPE_MISMATCH');
 const operator=d=>{assert(d&&path.isAbsolute(d.path)&&sha(fs.readFileSync(d.path))===d.sha256,'REPAIR_AUTHORITY_HASH_MISMATCH');return JSON.parse(fs.readFileSync(d.path));};
 const gate=operator(r.originalInspectionGate),pin=operator(r.originalOperatorPin),audit=operator(r.affectedEvidenceAudit);
 assert(gate.allNewTurnsSealed&&gate.answersReadBeforeSeal===false&&gate.registrationSha256===r.originalRegistrationSha256
  &&gate.scopes.some(s=>s.operatorPinSha256===r.originalOperatorPin.sha256&&s.turns===36),'ORIGINAL_36_SEAL_REQUIRED');
 assert(pin.kind==='research300-v32-codex-full-operator-pin'&&pin.formalComparisonScore===false,'ORIGINAL_PIN_REQUIRED');
 assert(isDeepStrictEqual(audit.affectedCaseIds,ids)&&isDeepStrictEqual([...audit.originalCaseIds].sort(),allCases.map(c=>c.id).sort()),'REPAIR_AUDIT_SCOPE_MISMATCH');
 const cases=allCases.filter(c=>ids.includes(c.id));assert(cases.length===ids.length,'REPAIR_CASE_OUTSIDE_EDITION');return cases;
}
function grade({edition,controlRoot,pinPath,pinSha256,inspectionGate,inspectionGateSha256}){
 edition=fs.realpathSync(edition);controlRoot=fs.realpathSync(controlRoot);pinPath=fs.realpathSync(pinPath);
 assert(!pinPath.startsWith(controlRoot+path.sep),'OPERATOR_PIN_MUST_BE_EXTERNAL');
 const pinBytes=fs.readFileSync(pinPath);
 assert(/^[a-f0-9]{64}$/.test(pinSha256||'')&&sha(pinBytes)===pinSha256,'OPERATOR_PIN_REQUIRED');
 const pin=JSON.parse(pinBytes);
 assert(pin.kind==='research300-v32-codex-full-operator-pin'&&pin.formalComparisonScore===false,'FULL_PIN_REQUIRED');
 const spec=JSON.parse(readSealed(controlRoot,pin.specification)),binding=JSON.parse(readSealed(controlRoot,pin.sourceBinding));
 assert(spec.kind==='research300-v32-codex-full-specification'&&spec.formalComparisonScore===false
  &&spec.scope==='v6-l4-human'&&spec.inputProtocol==='verbatim-public-v3.2','FULL_SPECIFICATION_REQUIRED');
 assert(isDeepStrictEqual(spec.sourceBinding,pin.sourceBinding)&&binding.sutCommit===spec.sutCommit,'SOURCE_BINDING_MISMATCH');
 assert(isDeepStrictEqual(binding.evaluationCode,codeBinding()),'SCORING_CODE_CHANGED');
 for(const [file,hash]of Object.entries(binding.controllerCode)){
  assert(!path.isAbsolute(file)&&file.split('/').every(x=>x&&x!=='.'&&x!=='..'),'CONTROLLER_SOURCE_PATH_INVALID');
  assert(sha(fs.readFileSync(path.join(ROOT,file)))===hash,'CONTROLLER_CODE_CHANGED: '+file);
 }
 const inventory=JSON.parse(readSealed(controlRoot,pin.inventory));
 assert(Array.isArray(inventory.files)&&new Set(inventory.files.map(f=>f.path)).size===inventory.files.length,'INVENTORY_INVALID');

 const manifestBytes=fs.readFileSync(path.join(edition,'manifest.json')),manifest=JSON.parse(manifestBytes),hash=sha(manifestBytes);
 assert(hash===spec.editionManifestSha256,'EDITION_CHANGED');
 for(const file of manifest.files)readSealed(edition,file);
 let cases=manifest.cases;
 assert(cases.length===18&&cases.reduce((n,c)=>n+c.turns.length,0)===36&&cases.every(c=>c.level==='L4'&&c.turns.length===(c.family==='INT'?4:1)),'FIXED_18_CASE_36_TURN_SCOPE_REQUIRED');
 const auth=JSON.parse(readSealed(controlRoot,spec.pilotAuthority));
 const regBytes=fs.readFileSync(path.join(controlRoot,'preregistration.json')),reg=JSON.parse(regBytes);
 assert(sha(regBytes)===auth.registrationSha256&&reg.manifestSha256===hash,'REGISTRATION_CHANGED');
 if(reg.repair||reg.kind==='v3-v6-l4-human-repair-preregistration')cases=repairCases(reg,cases);
 verifyReferenceRuntime(reg.referenceRuntime);
 assert(isDeepStrictEqual([...auth.caseIds].sort(),cases.map(c=>c.id).sort())&&isDeepStrictEqual(auth.caseIds,reg.rerunCaseIds),'PROBE_AUTHORITY_MISMATCH');
 assert(spec.model===auth.model&&auth.model==='gpt-6.1-sol'&&auth.phase==='all','FIXED_MODEL_REQUIRED');
 assert(sha(fs.readFileSync(path.join(controlRoot,'runtime-pin.json')))===auth.runtimePinSha256&&auth.sutCommit===spec.sutCommit,'RUNTIME_AUTHORITY_CHANGED');
 const gateBytes=fs.readFileSync(inspectionGate);assert(sha(gateBytes)===inspectionGateSha256,'INSPECTION_GATE_PIN_REQUIRED');
 const gate=JSON.parse(gateBytes);
 assert(gate.allNewTurnsSealed&&gate.answersReadBeforeSeal===false&&gate.registrationSha256===auth.registrationSha256,'ALL_NEW_TURNS_MUST_BE_SEALED_BEFORE_INSPECTION');
 if(reg.repair)assert(gate.repairOriginalInspectionGateSha256===reg.repair.originalInspectionGate.sha256,'REPAIR_PRIOR_SEAL_NOT_BOUND');
 assert(gate.scopes.some(s=>s.operatorPinSha256===pinSha256),'CURRENT_COLLECTION_NOT_IN_GATE');
 const expected=cases.flatMap(c=>c.turns.map(t=>c.id+'/'+t.id)).sort();
 assert(cases.every(c=>c.engine==='OpenSees')&&spec.plannedTurns===expected.length&&isDeepStrictEqual([...spec.cases].sort(),cases.map(c=>c.id).sort()),'FIXED_LEVEL_SCOPE_COVERAGE_REQUIRED');
 assert(spec.model==='gpt-6.1-sol'&&spec.reasoningEffort==='high'&&spec.workers===4&&spec.budget.wallTimeSecondsPerTurn===1800&&spec.budget.nativeAttemptsPerTurn===128&&spec.budget.toolCallsPerTurn===200,'FIXED_PILOT_CONFIGURATION_REQUIRED');
 const index=JSON.parse(readSealed(controlRoot,pin.index));
 assert(isDeepStrictEqual(index.turns.map(t=>t.caseId+'/'+t.turnId).sort(),expected),'FULL_TURN_COVERAGE_REQUIRED');
 const evidence=loadControlledIndex({root:controlRoot,indexPath:pin.index.path,indexSha256:pin.index.sha256,
  editionManifestSha256:hash,sutCommit:spec.sutCommit,inputProtocol:spec.inputProtocol,
  executionSpecificationSha256:pin.specification.sha256});
 const inventoryErrors=auditInventory(controlRoot,inventory,index);
 const rows=[];
 for(const c of cases)for(const t of c.turns){
  const base={caseId:c.id,turnId:t.id,level:c.level,family:c.family,engine:c.engine,kind:c.analysis,split:c.split,language:c.language};
  try{
   if(inventoryErrors.has(c.id+'/'+t.id))throw inventoryErrors.get(c.id+'/'+t.id);
   const captured=evidence.readAnswer(c.id,t.id);
   if(captured.jobs.some(j=>j.engine!==c.engine))throw Object.assign(Error('Wrong designated native engine'),{code:'DESIGNATED_ENGINE_MISMATCH',outcome:'candidate_failure'});
   const ref=JSON.parse(fs.readFileSync(path.join(edition,t.private)));
   const result=evaluator.evaluate(ref,captured.answer,captured.jobs,captured.currentJobIds);
   rows.push({...base,outcome:result.outcome,passed:result.outcome==='needs_review'?null:result.passed,
    originalAnswerSha256:captured.originalAnswerSha256,evidenceMapping:captured.mapping,
    nativeAttemptsThisTurn:captured.currentJobIds.length,reasonCodes:result.reviewReasons,
    failures:result.metrics.filter(m=>!m.pass)});
  }catch(error){rows.push({...base,outcome:error.outcome||'ungradable_evidence',passed:error.outcome==='candidate_failure'?false:null,
   reasonCodes:[error.code||'EVIDENCE_OR_INTEGRATION_UNRESOLVED'],detail:error.message});}
 }
 verifyReferenceRuntime(reg.referenceRuntime);
 assert(isDeepStrictEqual(binding.evaluationCode,codeBinding()),'SCORING_CODE_CHANGED_DURING_GRADING');
 const counts=Object.fromEntries(outcomes.map(k=>[k,rows.filter(r=>r.outcome===k).length]));
 const caseRows=cases.map(c=>{const turns=rows.filter(r=>r.caseId===c.id);return {caseId:c.id,engine:c.engine,level:c.level,family:c.family,
  turns:turns.length,allPassed:turns.every(r=>r.outcome==='passed'),unresolved:turns.some(r=>!['passed','candidate_failure'].includes(r.outcome))};});
 return {kind:'research300-v36-human-pilot-diagnostic',evaluationRevision:'v3.6',formalComparisonScore:false,
  runtimeQualification:'not-qualified',scope:spec.scope,manifestSha256:hash,
  indexSha256:pin.index.sha256,operatorPinSha256:pinSha256,executionSpecificationSha256:pin.specification.sha256,
  cases:cases.length,editionCases:manifest.cases.length,repairAuthority:reg.repair||null,plannedTurns:expected.length,counts,caseCounts:{passed:caseRows.filter(r=>r.allPassed).length,unresolved:caseRows.filter(r=>r.unresolved).length},
  scoreDenominatorPolicy:'All preselected turns retained; blocked or ungradable records never dropped',
  candidateInvocations:0,nativeSolverInvocations:0,numericalTolerancesChanged:true,evaluationCode:codeBinding(),caseRows,rows};
}
if(require.main===module){
 try{
  const options={},args=process.argv.slice(2),fields={'--edition':'edition','--control-root':'controlRoot','--pin':'pinPath','--pin-sha256':'pinSha256','--output':'output','--inspection-gate':'inspectionGate','--inspection-gate-sha256':'inspectionGateSha256'};
  for(let i=0;i<args.length;i++){assert(fields[args[i]]&&args[i+1],'Invalid options');options[fields[args[i]]]=args[++i];}
  assert(Object.values(fields).every(k=>options[k]),'Explicit paths and external pin required');
  const output=path.resolve(options.output),parent=fs.realpathSync(path.dirname(output));
  for(const root of [options.edition,options.controlRoot]){const actual=fs.realpathSync(root);assert(parent!==actual&&!parent.startsWith(actual+path.sep),'Output must be outside original inputs/evidence');}
  const result=grade(options);fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  process.stdout.write(JSON.stringify({output,counts:result.counts,caseCounts:result.caseCounts,formalComparisonScore:false})+'\n');
 }catch(e){process.stderr.write(JSON.stringify({status:'ungradable',message:e.message})+'\n');process.exitCode=2;}
}
module.exports={grade,repairCases};
