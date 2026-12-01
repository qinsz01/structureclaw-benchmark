'use strict';
// Run the byte-identical v3.15 source in an isolated CommonJS module with three
// explicitly versioned dependencies. No require.cache/global loader mutation,
// copied source tree, edited evidence or changed reference is involved.
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module');
const filename=path.join(__dirname,'evaluate-v313-rootuz-native-candidate-r2.cjs');
const scoped=new Module(filename,module);scoped.filename=filename;scoped.paths=Module._nodeModulePaths(__dirname);
const replacements=new Map([
 ['./physical-v311.cjs','./physical-v316.cjs'],
 ['./force-report-axes-v39.cjs','./force-report-axes-v316.cjs'],
 ['./unit-static-selection-v38.cjs','./unit-static-selection-v316.cjs'],
]);
scoped.require=id=>require(replacements.get(id)||id);
scoped._compile(fs.readFileSync(filename,'utf8'),filename);
const base=scoped.exports;
const revision='v3.16-research150-v14';
const evidenceFamilies=require('./evidence-families-v316.cjs');
function evaluateNumerical(ref,answer,jobs,currentJobIds=[],referenceContext){
 let view,normalization,error;
 try{const r=evidenceFamilies.fromLoadedJobs(ref,answer,jobs);view=r.answer;normalization=r.changed?r.normalization:undefined;}
 catch(e){error=e;view=answer;}
 // The frozen entry still performs its reference/certificate preflight. Even
 // if it ignores an unrecognised runIds alias, an invalid redundant reference
 // found above can never award a pass.
 const original=base.evaluateNumerical(ref,view,jobs,currentJobIds,referenceContext);
 const result=error?{...original,passed:false,outcome:'candidate_failure',metrics:[...(original.metrics||[]),{name:'complete_valid_evidence',pass:false,detail:error.message}],evidenceFamilyErrorCode:error.code}:original;
 return {...result,evaluationRevision:revision,inheritedEvaluationRevision:original.evaluationRevision,
  ...(normalization?{evidenceFamilyNormalization:normalization}:{}),
  representationPolicy:'physical-v316 + force-report-axes-v316 + unit-static-selection-v316 + verified duplicate evidence families; unchanged original jobs and references'};
}
function evaluate(ref,answer,jobs,currentJobIds=[],reportReviewContext,referenceContext){
 const numerical=evaluateNumerical(ref,answer,jobs,currentJobIds,referenceContext);
 return require('./report-review-v313-rootuz-native-candidate-r2.cjs').apply(ref,answer,numerical,reportReviewContext);
}
module.exports={...base,evaluateNumerical,evaluate};
