'use strict';
// Duplicate execution references are a representation, never new evidence.
// The caller resolves EVERY supplied family before any duplicate is omitted.
const FIELDS={jobIds:'jobIds',runIds:'jobIds',jobIdsByModel:'jobIdsByModel',runIdsByModel:'jobIdsByModel',jobIdsByScenario:'jobIdsByScenario',runIdsByScenario:'jobIdsByScenario'};
const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const own=(x,k)=>Object.prototype.hasOwnProperty.call(x,k);
function failure(code,message){const e=Error(message);e.code=code;e.outcome='candidate_failure';throw e;}
function fields(answer){return record(answer)?Object.keys(FIELDS).filter(k=>own(answer,k)&&answer[k]!==undefined):[];}
function primaryFamily(reference){return reference?.kind==='project'?'jobIdsByModel':reference?.kind==='analysis'?'jobIdsByScenario':'jobIds';}
function ids(answer,key){return key==='jobIds'?answer[key]:Object.values(answer[key]||{}).flat();}
const sameSet=(a,b)=>a.size===b.size&&[...a].every(x=>b.has(x));
function equivalentGroups(a,b,key){
 if(key==='jobIds')return sameSet(new Set(a[key]),new Set(b[key]));
 const ak=Object.keys(a[key]).sort(),bk=Object.keys(b[key]).sort();
 return JSON.stringify(ak)===JSON.stringify(bk)&&ak.every(k=>sameSet(new Set(a[key][k]),new Set(b[key][k])));
}
function canonicalize(original,reference,resolveFamily,fail=failure){
 const provided=fields(original);
 if(provided.length<=1)return {capture:resolveFamily(original,provided[0]),changed:false};
 if(!reference||typeof reference.kind!=='string')fail('ANSWER_REFERENCE_KIND_REQUIRED','Trusted reference kind is required to interpret duplicate evidence families');
 const expected=primaryFamily(reference),captures=[];
 // Validation precedes normalization, including unknown/cross-case/future IDs
 // in a redundant family and all original receipt/request/archive seals.
 for(const field of provided){
  const view=structuredClone(original);for(const key of Object.keys(FIELDS))delete view[key];view[field]=structuredClone(original[field]);
  captures.push({field,key:FIELDS[field],capture:resolveFamily(view,field)});
 }
 const primary=captures.find(x=>x.key===expected);
 if(!primary)fail('ANSWER_APPLICABLE_EVIDENCE_FAMILY_REQUIRED','The applicable evidence-reference family is missing');
 const requiredIds=new Set(ids(primary.capture.answer,expected));
 for(const c of captures){
  if(c.key===expected&&!equivalentGroups(primary.capture.answer,c.capture.answer,expected))
   fail('ANSWER_IDENTITY_AMBIGUOUS','Duplicate aliases disagree on their model/scenario groups or execution identities');
  if(ids(c.capture.answer,c.key).some(id=>!requiredIds.has(id)))
   fail('ANSWER_NON_DUPLICATE_EVIDENCE_FAMILY','A supplementary evidence family contains an execution absent from the applicable family');
 }
 return {capture:{...primary.capture,mapping:captures.flatMap(c=>(c.capture.mapping||[]).map(m=>({...m,sourceFamily:c.field})))},changed:true,
  normalization:{policy:'verified-duplicate-evidence-families-v316',applicableFamily:expected,originalFamilies:provided,
   allOriginalReferencesValidated:true,onlyDuplicateReferencesOmitted:true,numericAnswerFieldsChanged:false}};
}
function fromLoadedJobs(reference,original,jobs){
 if(fields(original).length<=1)return {answer:original,changed:false};
 const byId=new Map(),aliases=new Map();
 for(const job of jobs){
  if(typeof job?.jobId!=='string'||byId.has(job.jobId))failure('ANSWER_JOB_BINDING_INVALID','Loaded execution identities must be unique');
  byId.set(job.jobId,job);
  for(const alias of [job.jobId,job.origin?.runId,job.state?.analysisResult?.runId,job.state?.dynamicResult?.meta?.runId]){
   if(typeof alias!=='string'||!alias)continue;
   if(aliases.has(alias)&&aliases.get(alias)!==job.jobId)aliases.set(alias,null);else if(!aliases.has(alias))aliases.set(alias,job.jobId);
  }
 }
 const one=(view,field)=>{
  const key=FIELDS[field],mapping=[];
  const convert=values=>{
   if(!Array.isArray(values)||!values.every(v=>typeof v==='string'))failure('ANSWER_REFERENCES_INVALID','Execution references must be arrays of strings');
   return values.map(value=>{const id=aliases.get(value);if(!id)failure('ANSWER_UNLOADED_REFERENCE','Every original execution reference must identify a loaded protected job');mapping.push({reported:value,evidenceId:id});return id;});
  };
  const value=view[field];delete view[field];
  if(key==='jobIds')view[key]=convert(value);
  else{if(!record(value))failure('ANSWER_REFERENCES_INVALID','Model/scenario references must be a map');view[key]=Object.fromEntries(Object.entries(value).map(([k,v])=>[k,convert(v)]));}
  return {answer:view,jobs:[...new Set(mapping.map(m=>m.evidenceId))].map(id=>byId.get(id)),mapping};
 };
 const result=canonicalize(original,reference,one),required=new Set(ids(result.capture.answer,primaryFamily(reference)));
 if(jobs.some(j=>!required.has(j.jobId)))failure('ANSWER_JOB_BINDING_INVALID','Loaded jobs contain an execution absent from the applicable evidence family');
 return {answer:result.capture.answer,changed:result.changed,normalization:result.normalization};
}
module.exports={FIELDS,fields,primaryFamily,canonicalize,fromLoadedJobs};
