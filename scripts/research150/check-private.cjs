'use strict';
// Self, independent equivalence rewrite, and physical mutations for each turn.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const e=require('../research300_v3/evaluate-v37.cjs');
const {rewrite}=require('../research300_v3/check-corpus-v36.cjs');
const read=p=>JSON.parse(fs.readFileSync(p)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function compare(a,b,ref){
 try{return e.physical(a,b,['modal','transient'].includes(ref.kind)?'dynamic':'static',ref.engine,ref.parameters);}
 catch(error){return {pass:false,failures:[error.message]};}
}
function models(ref){
 if(ref.model)return [ref.model];
 if(ref.scenarios)return ref.scenarios.map(s=>s.model);
 if(ref.truths?.length)return Object.values(e.selectedModels(ref,ref.truths[0]));
 throw Error('A certified full reference is required');
}
function check(edition){
 const manifest=read(path.join(edition,'manifest.json')),rows=[];
 for(const c of manifest.cases)for(const t of c.turns){
  const ref=read(path.join(edition,t.private)),pool=models(ref),details=[];
  for(const [i,m]of pool.entries()){
   const self=compare(m,m,ref),equivalent=compare(rewrite(m,ref),m,ref),mutations=[];
   for(const [name,change]of [
    ['stiffness',a=>{a.materials[0].E*=1.01;if(a.materials[0].G)a.materials[0].G*=1.01;}],
    ['area',a=>{a.sections.find(s=>s.id===a.elements[0].section).properties.A*=1.01;}],
    ['geometry',a=>{a.nodes[0].x+=.002;}],
    ['support',a=>{a.nodes[0].restraints[0]=!a.nodes[0].restraints[0];}],
   ]){
    const a=structuredClone(m);change(a);const result=compare(a,m,ref);
    mutations.push({name,rejected:!result.pass,failures:result.failures});
   }
   details.push({model:i,self:self.pass,equivalent:equivalent.pass,selfFailures:self.failures,
    equivalentFailures:equivalent.failures,mutations});
  }
  rows.push({caseId:c.id,turnId:t.id,passed:details.every(r=>r.self&&r.equivalent&&r.mutations.every(m=>m.rejected)),details});
 }
 return {turns:rows.length,passed:rows.filter(r=>r.passed).length,allPassed:rows.every(r=>r.passed),
  manifestSha256:sha(path.join(edition,'manifest.json')),candidateCalls:0,nativeCalls:0,rows};
}
if(require.main===module){const result=check(process.argv[2]);fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify({...result,rows:result.rows.filter(r=>!r.passed)}));process.exitCode=result.allPassed?0:1;}
module.exports={check,models,compare};
