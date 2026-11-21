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
 const structured=structuredClone(a);structured.calculationNote=JSON.parse(a.calculationNote);run('structured-check-note',structured,jobs,true);
 const empty=structuredClone(a);empty.calculationNote={};run('empty-structured-check-note',empty);
 const annotated=structuredClone(jobs);
 for(const j of annotated){
  const m=j.state.model;m.project={name:'Drawing calculation',extra:{safety_grade:'II'}};
  m.wind={extra:{screen:'documentary'}};m.site_seismic={intensity:7};m.structure_system={type:'frame'};
  for(const e of m.elements){e.extra={drawing_group:'KL',effective_length_factor:1};e.seismic_grade='third';}
  const frameNodes=new Set(m.elements.filter(e=>['beam','column'].includes(e.type)).flatMap(e=>e.nodes));
  for(const n of m.nodes)if(!frameNodes.has(n.id)){n.restraints||=Array(6).fill(false);for(const i of [3,4,5])n.restraints[i]=!n.restraints[i];}
 }
 run('documentary-metadata-and-axial-gauges',a,annotated,true);
 const designed=structuredClone(jobs);
 for(const j of designed){
  for(const material of j.state.model.materials)material.design={basis:'Documentary resistance record'};
  for(const element of j.state.model.elements)element.design={calculationNote:'Independent issued-rule checks'};
 }
 run('documentary-design-records',a,designed,true);
 for(const [name,change]of [
  ['design-record-cannot-hide-wrong-stiffness',m=>{m.materials[0].E*=.8;}],
  ['design-record-cannot-hide-wrong-load',m=>{for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','mx','my','mz','wx','wy','wz'])if(l[k])l[k]*=1.02;}],
 ]){const js=structuredClone(designed);for(const j of js)change(j.state.model);run(name,a,js);}
 const moduli=structuredClone(jobs);
 for(const j of moduli)for(const s of j.state.model.sections){
  const H=s.shape?.H,B=s.shape?.B;if(!(H>0&&B>0))continue;
  s.properties.Wx=2*s.properties.Iy/(H/1000);s.properties.Wz=2*s.properties.Iz/(B/1000);
 }
 run('correct-derived-section-moduli',a,moduli,true);
 const wrongModuli=structuredClone(moduli);
 for(const j of wrongModuli)for(const s of j.state.model.sections)if(s.properties.Wx)s.properties.Wx*=1.002;
 run('wrong-derived-section-modulus',a,wrongModuli);
 const thickness=structuredClone(jobs);
 for(const j of thickness)for(const s of j.state.model.sections)if(s.shape?.tw>0)s.properties.tw=s.shape.tw/1000;
 run('correct-redundant-web-thickness',a,thickness,true);
 const roundedThickness=structuredClone(thickness);
 for(const j of roundedThickness)for(const s of j.state.model.sections)if(s.properties.tw)s.properties.tw*=1.0008;
 run('rounded-redundant-web-thickness',a,roundedThickness,true);
 const wrongThickness=structuredClone(thickness);
 for(const j of wrongThickness)for(const s of j.state.model.sections)if(s.properties.tw)s.properties.tw*=1.002;
 run('wrong-redundant-web-thickness',a,wrongThickness);
 const missing=structuredClone(a);
 for(const role of Object.keys(missing.jobIdsByModel))missing.jobIdsByModel[role]=missing.jobIdsByModel[role].filter(id=>!Object.values(jobs.find(j=>j.jobId===id).state.analysisResult.results).some(r=>r.selection?.kind==='case'&&r.selection.id==='Q'));
 const missingIds=new Set(Object.values(missing.jobIdsByModel).flat());
 run('missing-loaded-action',missing,jobs.filter(j=>missingIds.has(j.jobId)));
 if(a.jobIdsByModel.upper){
  const noZero=structuredClone(a),{carriesAction}=require('./human-evaluate-v36.cjs');
  noZero.jobIdsByModel.upper=noZero.jobIdsByModel.upper.filter(id=>{
   const j=jobs.find(j=>j.jobId===id),m=require('./human-gravity-v36.cjs').explicitSelfWeight(j.state.model);
   return Object.values(j.state.analysisResult.results).some(r=>{
    const s=r.selection,f=s.kind==='case'?{[s.id]:1}:m.load_combinations.find(c=>c.id===s.id).factors;
    return m.load_cases.some(c=>f[c.id]&&c.loads.some(carriesAction));
   });
  });
  const retainedIds=new Set(Object.values(noZero.jobIdsByModel).flat());
  run('unloaded-actions-without-native-jobs',noZero,jobs.filter(j=>retainedIds.has(j.jobId)),true);
 }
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
