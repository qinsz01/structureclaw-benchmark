'use strict';
// Reviews are trusted operator inputs, never fields read from a candidate answer.
// Original answers remain immutable. Their required engineering report is a
// separate, explicitly manual assertion with exact content/source bindings.
const crypto=require('node:crypto');
const rootUZContract=require('./project-root-uz-contract-native-candidate-r2.cjs');
const assert=(ok,message)=>{if(!ok)throw Error(message);};
function canonical(value){
 if(Array.isArray(value))return value.map(canonical);
 if(value&&typeof value==='object')return Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonical(value[k])]));
 return value;
}
const hash=value=>crypto.createHash('sha256').update(JSON.stringify(canonical(value))).digest('hex');
function pointer(value,p){
 assert(typeof p==='string'&&(p===''||p.startsWith('/')),'Report source pointer required');
 for(const k of p===''?[]:p.slice(1).split('/').map(k=>k.replace(/~1/g,'/').replace(/~0/g,'~'))){assert(value&&typeof value==='object'&&Object.hasOwn(value,k),'Report source pointer missing');value=value[k];}
 return value;
}
function binding(ref,answer,source){
 const closure=require('./code-closure-v313-rootuz-native-candidate-r2.cjs').codeBinding();
 const fields=['caseId','turnId','answerSha256','referenceSha256','publicMaterialsSha256'];
 for(const k of fields)assert(typeof source?.[k]==='string'&&source[k],'Trusted report source binding missing: '+k);
 for(const k of fields.slice(2))assert(/^[a-f0-9]{64}$/.test(source[k]),'Invalid trusted source hash');
 return Object.fromEntries([...fields.map(k=>[k,source[k]]),['answerCanonicalSha256',hash(answer)],['referenceCanonicalSha256',hash(ref)],['designSha256',hash(answer.design)],['evaluationCodeSha256',hash(closure)],['evaluationRevision',rootUZContract.REVISION],['deflectionCriterion',rootUZContract.referencePolicy(ref).criterion]]);
}
function review(ref,answer,context){
 if(!context?.source||!context?.record)return {status:'needs_review',reason:'Required governing conditions and principal checks need an independently bound report review'};
 try{
  const expected=binding(ref,answer,context.source),r=context.record;
  assert(r.kind==='research150-l4-report-review','Wrong report-review kind');
  for(const [k,v]of Object.entries(expected))assert(r.binding?.[k]===v,'Report review binding mismatch: '+k);
  assert(typeof r.reviewer==='string'&&r.reviewer.trim(),'Named independent maintainer review required');
  assert(['verified','contradicted','needs_review'].includes(r.verdict),'Invalid report-review verdict');
  assert(Array.isArray(r.claims)&&Array.isArray(r.limitations),'Explicit report claims/limitations required');
  if(r.verdict==='needs_review')return {status:'needs_review',reason:r.reason||'Maintainer review remains incomplete',binding:expected};
  assert(r.claims.length>0,'Actual principal-check claim review required');
  for(const c of r.claims){
   const excerpt=pointer(answer.calculationNote,c.sourcePointer);
   assert(c.sourceSha256===hash(excerpt),'Reviewed report excerpt changed');
   assert(c.normalized&&typeof c.normalized==='object'&&!Array.isArray(c.normalized)&&Object.keys(c.normalized).length,'Normalized engineering claim required');
   assert(['native','independent','native-and-independent'].includes(c.comparison?.source)&&typeof c.comparison?.passed==='boolean'&&typeof c.comparison?.detail==='string'&&c.comparison.detail.trim(),'Explicit engineering comparison required');
  }
  if(r.verdict==='verified'){
   assert(r.coverage==='all-required-principal-check-claims'&&r.claims.every(c=>c.comparison.passed)&&r.limitations.length===0,'Complete verified principal-check report required');
  }else assert(r.claims.some(c=>!c.comparison.passed),'Contradiction requires an identified false engineering claim');
  return {status:r.verdict,reason:r.reason||'Explicit bound maintainer engineering review',binding:expected,reviewer:r.reviewer,claimCount:r.claims.length};
 }catch(error){return {status:'needs_review',reason:error.message};}
}
function apply(ref,answer,numerical,context){
 if(!ref.humanReading||ref.kind!=='project'||!numerical.passed)return numerical;
 const r=review(ref,answer,context),metric={name:'required_principal_check_report',pass:r.status==='verified',detail:r.reason,reviewStatus:r.status};
 return {...numerical,passed:r.status==='needs_review'?null:r.status==='verified',outcome:r.status==='needs_review'?'needs_review':r.status==='verified'?'passed':'candidate_failure',
  metrics:[...numerical.metrics,metric],reportReview:r,numericalPassed:true,reviewReasons:r.status==='needs_review'?[r.reason]:[]};
}
module.exports={canonical,hash,pointer,binding,review,apply};
