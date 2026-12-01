'use strict';
// Trusted-reference preflight for a new candidate numerical revision.
// GB supplies the length/limit convention; the moving-root datum is explicit
// project policy. This module neither solves a model nor fabricates evidence.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const RULE='project-root-uz-cantilever-v1';
const REVISION='v3.13-project-root-uz-candidate-r2';
const SUMMARY='ordinary-original-endpoint-chord + '+RULE;
const STANDARDS={
 'S-Q0':{D:1,Q:1,W:0},'S-Qp':{D:1,Q:1,W:.6},'S-Qm':{D:1,Q:1,W:-.6},
 'S-Wp':{D:1,Q:.7,W:1},'S-Wm':{D:1,Q:.7,W:-1},
 'S-W0p':{D:1,Q:0,W:1},'S-W0m':{D:1,Q:0,W:-1},
};
const CASES={
 'V3-MM-071':{root:'J018',tip:'J019',member:'M026',rootXYZ:[10,0,16],tipXYZ:[12.2,0,16]},
 'V3-STD-072':{root:'J024',tip:'J025',member:'M036',rootXYZ:[15,0,16],tipXYZ:[17.2,0,16]},
};
function canonical(v){
 if(Array.isArray(v))return v.map(canonical);
 if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])]));
 return v;
}
const hash=v=>crypto.createHash('sha256').update(JSON.stringify(canonical(v))).digest('hex');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function codeBindingHash(){return hash(require('./code-closure-v313-rootuz-candidate-r2.cjs').codeBinding());}
function referencePolicy(ref){
 const scope=ref.normativeScope||{},config=scope.primaryCantileverDeflection;
 if(config===undefined||config===null){
  assert.notEqual(scope.primarySteelBeamDeflection,SUMMARY,'NEW_ROOTUZ_RULE_METADATA_MISSING');
  return {active:false,criterion:'historical-untagged-criterion-not-qualified-as-rootUZ',newRootUZQualification:false};
 }
 assert(ref.kind==='project'&&ref.humanReading&&ref.designRule==='code-cost-v6','NEW_ROOTUZ_ONLY_REVIEWED_HUMAN_PROJECT_DOMAIN');
 const c=CASES[config.caseId];assert(c,'NEW_ROOTUZ_CASE_OUTSIDE_REVIEWED_TWO_CASES');
 const expected={rule:RULE,caseId:config.caseId,datum:'same-combination-root-uz-retain-root-rotation',component:'global-uz',
  referenceLengthFactor:2,spans:[{root:c.root,tip:c.tip,members:[c.member]}],
  standardSelectionIds:Object.keys(STANDARDS),liveOnlySelectionId:'S-Qonly'};
 assert.deepEqual(config,expected,'NEW_ROOTUZ_RULE_METADATA_MISMATCH');assert.equal(scope.primarySteelBeamDeflection,SUMMARY);
 const model=ref.primaryTemplate,ns=new Map(model.nodes.map(n=>[n.id,n])),es=new Map(model.elements.map(e=>[e.id,e]));
 const root=ns.get(c.root),tip=ns.get(c.tip),member=es.get(c.member);assert(root&&tip&&member,'NEW_ROOTUZ_GEOMETRY_MISSING');
 for(const [n,xyz]of [[root,c.rootXYZ],[tip,c.tipXYZ]])for(let i=0;i<3;i++)assert(Number.isFinite(n['xyz'[i]])&&Math.abs(n['xyz'[i]]-xyz[i])<=1e-10,'NEW_ROOTUZ_ORIGINAL_NODE_CHANGED');
 assert.equal(member.type,'beam');assert.deepEqual([...member.nodes].sort(),[c.root,c.tip].sort());
 const incident=n=>model.elements.filter(e=>e.nodes.includes(n));
 assert(root.restraints[2]||incident(c.root).some(e=>e.type==='column'),'NEW_ROOTUZ_INVALID_ROOT');
 assert(!tip.restraints[2]&&incident(c.tip).length===1&&incident(c.tip)[0].id===c.member,'NEW_ROOTUZ_TIP_NOT_FREE');
 const sls=ref.codeValues.combinationRecords.filter(r=>['SLS','SLS-Q'].includes(r.limitState));assert.equal(sls.length,8);
 const factors={...STANDARDS,'S-Qonly':{Q:1}};assert.deepEqual(sls.map(r=>r.id).sort(),Object.keys(factors).sort());
 for(const r of sls){assert.deepEqual(r.factors,factors[r.id]);assert.equal(r.limitState,r.id==='S-Qonly'?'SLS-Q':'SLS');}
 return {active:true,criterion:RULE,caseId:config.caseId,datum:config.datum,component:'global-uz',referenceLengthFactor:2,
  originalRoot:c.root,originalTip:c.tip,originalMember:c.member,standardDenominator:400,liveOnlyDenominator:500,
  raw472ReusePermitted:false,newRootUZQualification:false};
}
const DERIVED=['truths','optimalDesigns','leastViolationDesigns','optimumCost','costLowerBound','minimumSectionWitness','optimizationProof','difficultyEvidence'];
function inputProjection(ref){return Object.fromEntries(Object.entries(ref).filter(([k])=>!DERIVED.includes(k)));}
function derivedProjection(ref){
 const out=Object.fromEntries(DERIVED.filter(k=>Object.hasOwn(ref,k)).map(k=>[k,structuredClone(ref[k])]));
 // Operator certificate is external, never serialized into a public corpus reference.
 return out;
}
function verifiedJSON(d){
 assert(d&&path.isAbsolute(d.path)&&/^[a-f0-9]{64}$/.test(d.sha256)&&Number.isInteger(d.bytes),'PINNED_NEW_REFERENCE_CERTIFICATE_REQUIRED');
 assert.equal(fs.statSync(d.path).size,d.bytes);assert.equal(sha(d.path),d.sha256);return JSON.parse(fs.readFileSync(d.path));
}
function certifyReference(ref,policy,referenceContext){
 if(!policy.active)return null;
 const p=ref.optimizationProof||{};
 assert(!Object.hasOwn(p,'rootUZReferenceCertificate'),'REFERENCE_CERTIFICATE_MUST_BE_OPERATOR_CONTEXT_NOT_CORPUS_FIELD');
 assert.equal(p.criterionRule,RULE,'OLD_REFERENCE_PROOF_CANNOT_QUALIFY_NEW_ROOTUZ');
 assert.equal(p.evaluationRevision,REVISION,'NEW_REFERENCE_REVISION_MISMATCH');
 const bindingHash=codeBindingHash();assert.equal(p.sourceCodeBindingSha256,bindingHash,'NEW_REFERENCE_SOURCE_BINDING_MISMATCH');
 assert(Number.isFinite(ref.optimumCost)&&ref.optimumCost>0&&ref.optimumCost===ref.costLowerBound,'NEW_ROOTUZ_FEASIBLE_EXACT_OPTIMUM_NOT_CERTIFIED');
 assert(Array.isArray(ref.truths)&&ref.truths.length>0,'NEW_ROOTUZ_TRUTHS_REQUIRED');
 assert(Array.isArray(ref.optimalDesigns)&&ref.optimalDesigns.length>0&&ref.optimalDesigns.every(id=>ref.truths.some(t=>t.id===id&&t.feasible===true)),'NEW_ROOTUZ_OPTIMAL_DESIGN_TRUTH_MISSING');
 for(const t of ref.truths){
  assert(t.feasible===true&&t.primaryCantileverProjectRule===RULE,'OLD_TRUTH_LABEL_IS_NOT_NEW_ROOTUZ_TRUTH');
  assert(t.utilizations&&Object.values(t.utilizations).every(v=>Number.isFinite(v)&&v<=1),'NEW_ROOTUZ_TRUTH_HAS_FAILED_UTILIZATION');
  assert(Number.isFinite(t.utilizations?.primaryCantileverDeflection)&&t.metrics?.primaryCantileverDeflection?.projectRule===RULE,'NEW_ROOTUZ_METRIC_NOT_IN_TRUTH');
  const fields=t.continuousChecks?.filter(r=>r.role==='primary'&&r.component==='continuous-cantilever-deflection'&&r.governingMember===CASES[policy.caseId].member)||[];
  assert.deepEqual([...new Set(fields.map(r=>r.selection.id))].sort(),[...Object.keys(STANDARDS),'S-Qonly'].sort(),'NEW_ROOTUZ_TRUTH_EIGHT_SLS_COVERAGE_MISSING');
 }
 if(ref.minimumSectionWitness!==undefined)assert.equal(ref.minimumSectionWitness.criterionRule,RULE,'OLD_MINIMUM_SECTION_WITNESS_MUST_BE_REBUILT_OR_RETIRED');
 const descriptor=referenceContext?.certificate,certificate=verifiedJSON(descriptor);
 assert.equal(certificate.kind,'research150-project-root-uz-reference-certificate-v1');
 assert.equal(certificate.rootQualified,true);assert.equal(certificate.caseId,policy.caseId);assert.equal(certificate.criterionRule,RULE);
 assert.equal(certificate.evaluationRevision,REVISION);assert.equal(certificate.sourceCodeBindingSha256,bindingHash);
 assert.equal(certificate.referenceInputsSha256,hash(inputProjection(ref)));assert.equal(certificate.derivedValuesSha256,hash(derivedProjection(ref)));
 assert.equal(certificate.certifiedOptimumCost,ref.optimumCost);assert.equal(certificate.completeFiniteDomainProof,true);
 verifiedJSON(certificate.fullDomainProof);
 assert.equal(certificate.fullDomainProof.sha256,p.fullReferenceCertificateSha256,'NEW_FULL_DOMAIN_PROOF_PIN_MISMATCH');
 // The approval descriptor exists only in the operator context.
 // The prior full-domain proof and both reference projections are already frozen;
 // no approval self hash is embedded into those inputs or the public corpus.
 return {descriptor,sourceCodeBindingSha256:bindingHash,referenceCanonicalSha256:hash(ref),criterionRule:RULE,
  certificateKind:certificate.kind,fullCaseCertificateRevalidated:true};
}
function assertReferenceAndSourceUnchanged(ref,certificate){
 if(certificate){verifiedJSON(certificate.descriptor);assert.equal(hash(ref),certificate.referenceCanonicalSha256);assert.equal(codeBindingHash(),certificate.sourceCodeBindingSha256);}
}
module.exports={RULE,REVISION,SUMMARY,STANDARDS,CASES,canonical,hash,codeBindingHash,referencePolicy,certifyReference,
 assertReferenceAndSourceUnchanged,inputProjection,derivedProjection};
