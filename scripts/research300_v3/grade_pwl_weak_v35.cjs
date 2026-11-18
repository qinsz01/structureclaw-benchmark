'use strict';
// Adapt only pilot selection/model guards; preserve the v3.5 numerical evaluator.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {readSealed}=require('./controlled-evidence-v35.cjs');
const {compiledGrade}=require('./grade_codex_unissued_v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function once(source,before,after){assert.equal(source.split(before).length,2,before);return source.replace(before,after);}
function grade(options){
 const bytes=fs.readFileSync(options.pinPath);assert.equal(sha(bytes),options.pinSha256);
 const pin=JSON.parse(bytes),spec=JSON.parse(readSealed(options.controlRoot,pin.specification));
 assert.equal(spec.modelConcurrency,4,'FOUR_MODEL_SLOTS_REQUIRED');
 const auth=JSON.parse(readSealed(options.controlRoot,spec.pilotAuthority));
 const regBytes=fs.readFileSync(path.join(options.controlRoot,'preregistration.json'));
 assert.equal(sha(regBytes),auth.registrationSha256);
 const reg=JSON.parse(regBytes);let ids=spec.model==='gpt-6.1-sol'?reg.rerunCaseIds:reg.sampleCaseIds;
 const phase=auth.phase||'all';assert(['all','smoke','remaining'].includes(phase));
 if(phase!=='all'){assert.equal(spec.model,'gpt-6.1-sol');const smoke=new Set(['V3-INT-031','V3-MM-074','V3-STD-071']);ids=ids.filter(cid=>smoke.has(cid)===(phase==='smoke'));}
 assert(reg.models.includes(spec.model));assert.equal(spec.model,auth.model);
 assert.deepEqual(auth.caseIds,ids);assert.deepEqual([...spec.cases].sort(),[...ids].sort());
 assert.equal(sha(fs.readFileSync(path.join(options.controlRoot,'runtime-pin.json'))),auth.runtimePinSha256);
 assert.equal(spec.sutCommit,auth.sutCommit);
 const gateBytes=fs.readFileSync(options.inspectionGate);assert.equal(sha(gateBytes),options.inspectionGateSha256);
 const gate=JSON.parse(gateBytes);assert(gate.allNewTurnsSealed&&gate.answersReadBeforeSeal===false);
 assert.equal(gate.registrationSha256,auth.registrationSha256);
 assert(gate.scopes.some(s=>s.operatorPinSha256===options.pinSha256));
 let source=fs.readFileSync(path.join(__dirname,'grade_codex_corpus_v3v5.cjs'),'utf8');
 source=once(source,"const high=manifest.cases.filter(c=>['L3','L4'].includes(c.level));",'const high=manifest.cases;');
 source=once(source,"assert(high.length===210&&high.reduce((n,c)=>n+c.turns.length,0)===420,'LEVEL_SCOPE_REQUIRED');", "assert(high.length===300&&high.reduce((n,c)=>n+c.turns.length,0)===560,'FULL_EDITION_REQUIRED');");
 source=once(source,"cases.every(c=>c.engine==='OpenSees')","cases.every(c=>['OpenSees','PKPM','YJK'].includes(c.engine))");
 source=once(source,"spec.model==='gpt-6.1-sol'",'spec.model==='+JSON.stringify(spec.model));
 return {...compiledGrade(ids,source,'v5-pwl-weak')(options),pilotAuthority:auth,inspectionGateSha256:options.inspectionGateSha256};
}
if(require.main===module){
 try{
  const fields={'--edition':'edition','--control-root':'controlRoot','--pin':'pinPath','--pin-sha256':'pinSha256','--inspection-gate':'inspectionGate','--inspection-gate-sha256':'inspectionGateSha256','--output':'output'},o={},args=process.argv.slice(2);
  for(let i=0;i<args.length;i++){assert(fields[args[i]]&&args[i+1]);o[fields[args[i]]]=args[++i];}
  assert(Object.values(fields).every(k=>o[k]));
  for(const root of [o.edition,o.controlRoot])assert(!path.resolve(o.output).startsWith(path.resolve(root)+path.sep));
  const result=grade(o);fs.writeFileSync(o.output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({output:o.output,counts:result.counts,turns:result.plannedTurns}));
 }catch(error){console.error(JSON.stringify({status:'ungradable',message:error.stack}));process.exitCode=2;}
}
module.exports={grade,once};
