'use strict';
// Keep the frozen sealed reader, including every ownership/hash/path/budget
// guard. Normalize only references proven to duplicate the applicable family.
const previous=require('./controlled-evidence-v37.cjs');
const families=require('./evidence-families-v316.cjs');
const fs=require('node:fs'),crypto=require('node:crypto');
function loadControlledIndex(options){
 const root=fs.realpathSync(options.root),old=previous.loadControlledIndex({...options,root});
 function resolveAnswer(original,caseId,turnId,reference){
  const result=families.canonicalize(original,reference,view=>old.resolveAnswer(view,caseId,turnId),
   (code,message)=>{throw new previous.EvidenceError(code,message,'candidate_failure');});
  return {...result.capture,...(result.changed?{evidenceFamilyNormalization:result.normalization}:{})};
 }
 function readAnswer(caseId,turnId,reference){
  const status=old.turnStatus(caseId,turnId);
  if(!status.answer)throw new previous.EvidenceError('ANSWER_NOT_SUBMITTED','Complete capture has no structured candidate answer','candidate_failure');
  const bytes=previous.readSealed(root,status.answer);let original;
  try{original=JSON.parse(bytes);}catch{throw new previous.EvidenceError('ANSWER_JSON_INVALID','Original candidate answer is not JSON','candidate_failure');}
  return {...resolveAnswer(original,caseId,turnId,reference),originalAnswerSha256:crypto.createHash('sha256').update(bytes).digest('hex')};
 }
 return {...old,resolveAnswer,readAnswer};
}
module.exports={...previous,loadControlledIndex};
