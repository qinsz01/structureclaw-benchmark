'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const e=require('./evaluate-v36.cjs');
const read=p=>JSON.parse(fs.readFileSync(p)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function controls(ref,a,jobs,current){
 const rows=[],run=(name,b,js=jobs,expected=false,reference=ref)=>{const r=e.evaluate(reference,b,js,current);rows.push({name,expected,actual:r.passed,passed:r.passed===expected,failures:r.metrics.filter(m=>!m.pass)});};
 run('missing-native-evidence',a,[]);
 for(const [name,change]of [
  ['wrong-cost',b=>{b.cost.value*=1.1;}],['wrong-cost-unit',b=>{b.cost.unit='m3';}],
  ['illegal-section',b=>{b.design.GL1='UNISSUED';}],['missing-primary-group',b=>{delete b.design.ZT1;}],
  ['missing-role-evidence',b=>{delete b.jobIdsByModel;}],['missing-check-note',b=>{b.calculationNote='';}],
 ]){const b=structuredClone(a);change(b);run(name,b);}
 const cents=structuredClone(a);cents.cost.value=Math.round(cents.cost.value*100)/100;run('cost-rounded-to-cents',cents,jobs,true);
 for(const [name,ratio,expected]of [['within-three-percent',1.029,true],['beyond-three-percent',1.031,false]]){
  const bound=structuredClone(ref);bound.optimumCost=bound.costLowerBound=a.cost.value/ratio;run(name,a,jobs,expected,bound);
 }
 for(const [name,change]of [
  ['wrong-executed-stiffness',m=>{m.materials[0].E*=.8;}],
  ['wrong-executed-support',m=>{m.nodes[0].restraints[0]=!m.nodes[0].restraints[0];}],
  ['wrong-executed-area',m=>{m.sections.find(s=>s.id===m.elements[0].section).properties.A*=1.1;}],
  ['automatic-gravity-added',m=>{m.analysis_control.self_weight=true;}],
  ['wrong-active-load',m=>{for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','mx','my','mz','wx','wy','wz'])if(l[k])l[k]*=1.02;}],
 ]){const js=structuredClone(jobs);for(const j of js)change(j.state.model);run(name,a,js);}
 return rows;
}
function main(){
 const [edition,work,output]=process.argv.slice(2,5).map(p=>path.resolve(p)),m=read(path.join(edition,'manifest.json'));
 const selected=process.argv[5]?.split(','),cases=selected?m.cases.filter(c=>selected.includes(c.id)):m.cases;
 if(selected&&cases.length!==new Set(selected).size)throw Error('Unknown or duplicate case selection');
 const expectedTurns=cases.reduce((n,c)=>n+c.turns.length,0);
 fs.mkdirSync(output,{recursive:false});const before=require('./code-closure-v36.cjs').codeBinding(),rows=[];
 for(const f of m.files)if(sha(path.join(edition,f.path))!==f.sha256)throw Error('Edition changed');
 for(const c of cases)for(const t of c.turns){
  const dir=path.join(work,'runs',c.id,t.id),ref=read(path.join(edition,t.private));let row;
  try{
   const capture=read(path.join(dir,'capture.json')),jobs=e.loadJobs(work,c.id,capture.jobIds),groups=read(path.join(dir,'job-groups.json'));
   const a=e.oracleAnswer(ref,jobs,groups),result=e.evaluate(ref,a,jobs,capture.currentJobIds),cs=controls(ref,a,jobs,capture.currentJobIds);
   row={caseId:c.id,turnId:t.id,positive:result.passed,controls:cs.length,controlFailures:cs.filter(x=>!x.passed),failures:result.metrics.filter(x=>!x.pass)};
   const dest=path.join(output,c.id,t.id);fs.mkdirSync(dest,{recursive:true});for(const [n,v]of Object.entries({answer:a,evaluation:result,controls:cs}))fs.writeFileSync(path.join(dest,n+'.json'),JSON.stringify(v,null,2)+'\n');
  }catch(error){row={caseId:c.id,turnId:t.id,positive:false,error:error.stack};}
  rows.push(row);console.log(JSON.stringify(row));
 }
 if(JSON.stringify(before)!==JSON.stringify(require('./code-closure-v36.cjs').codeBinding()))throw Error('Checking code changed');
 const result={turns:rows.length,positivePassed:rows.filter(r=>r.positive).length,positiveFailed:rows.filter(r=>!r.positive).length,controls:rows.reduce((s,r)=>s+(r.controls||0),0),controlFailed:rows.reduce((s,r)=>s+(r.controlFailures?.length||0),0),candidateCalls:0,manifestSha256:sha(path.join(edition,'manifest.json')),codeBinding:before,rows};
 result.expectedTurns=expectedTurns;result.allPassed=result.turns===expectedTurns&&result.positivePassed===expectedTurns&&result.controlFailed===0;
 fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(result,null,2)+'\n');process.exitCode=result.allPassed?0:1;
}
if(require.main===module)main();module.exports={controls};
