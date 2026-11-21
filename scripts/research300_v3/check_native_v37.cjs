'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const e=require('./evaluate-v37.cjs');
const read=p=>JSON.parse(fs.readFileSync(p)),clone=structuredClone;
function controls(ref,a,jobs,current){
 if(ref.humanReading)return require('./check_human_v37.cjs').controls(ref,a,jobs,current);
 const rows=[],run=(name,b,js=jobs,expected=false,reference=ref)=>{const r=e.evaluate(reference,b,js,current);rows.push({name,scope:'full-evaluator',expected,actual:r.passed,passed:r.passed===expected,failures:r.metrics.filter(m=>!m.pass)});};
 if(ref.designRule==='code-cost-v6'){
  run('missing-native-evidence',a,[]);
  for(const [name,change]of [
   ['wrong-cost',b=>{b.cost.value*=1.1;}],['wrong-cost-unit',b=>{b.cost.unit='m^3';}],
   ['missing-cost',b=>{delete b.cost;}],['wrong-feasibility',b=>{b.feasible=false;}],
   ['illegal-section',b=>{b.design.G0='UNISSUED';}],['missing-group',b=>{delete b.design.G3;}],
   ['missing-role-evidence',b=>{delete b.jobIdsByModel;}],
   ['wrong-interface-value',b=>{b.transfers[0].values[0][ref.integration==='rigid'?'uz':'fz']+=1;}],
   ['missing-interface-block',b=>{b.transfers.pop();}],
   ['wrong-interface-selection',b=>{b.transfers[0].selection.id='UNISSUED';}],
  ]){const b=clone(a);change(b);run(name,b);}
  const currency=clone(a);currency.cost.unit='RMB';run('equivalent-currency-name',currency,jobs,true);
  const cents=clone(a);cents.cost.value=Math.round(cents.cost.value*100)/100;run('cost-rounded-to-cents',cents,jobs,true);
  // Boundary controls use a synthetic certified cost level with the same
  // physical design and original native observations; only the cap changes.
  for(const [name,ratio,expected]of [['within-three-percent',1.029,true],['beyond-three-percent',1.031,false]]){
   const bound=clone(ref);bound.optimumCost=bound.costLowerBound=a.cost.value/ratio;
   run(name,a,jobs,expected,bound);
  }
  for(const [name,change]of [
   ['wrong-executed-stiffness',m=>{m.materials[0].E*=.8;}],
   ['wrong-executed-support',m=>{m.nodes[0].restraints[0]=!m.nodes[0].restraints[0];}],
   ['wrong-executed-area',m=>{m.sections.find(s=>s.id===m.elements[0].section).properties.A*=1.1;}],
   ['automatic-gravity-added',m=>{m.analysis_control.self_weight=true;}],
  ]){const js=clone(jobs);for(const job of js)change(job.state.model);run(name,a,js);}
  const signs=clone(jobs),reported=clone(a);
  for(const job of signs)for(const record of Object.values(job.state.analysisResult.results||{}))for(const node of Object.values(record.data.displacements||{}))for(const c of ['ux','uz'])if(typeof node[c]==='number')node[c]*=-1;
  if(ref.integration==='rigid')for(const block of reported.transfers)for(const row of block.values){row.ux*=-1;row.uz*=-1;}
  run('correlated-native-displacement-sign-error',reported,signs);
  return rows;
 }
 run('missing-native-evidence',a,[]);
 const groupKey=ref.kind==='project'?'jobIdsByModel':'jobIdsByScenario';
 if(['project','analysis'].includes(ref.kind)){
  let b=clone(a);delete b[groupKey];run('missing-job-groups',b);
  b=clone(a);const metric=ref.kind==='project'?Object.values(b.metrics)[0]:Object.values(Object.values(b.metrics)[0])[0];metric.value+=Math.max(Math.abs(metric.value),1e-4);run('wrong-signed-global-value',b);
  b=clone(a);const metric2=ref.kind==='project'?Object.values(b.metrics)[0]:Object.values(Object.values(b.metrics)[0])[0];delete metric2.governingJoint;delete metric2.governingMember;run('missing-governing-location',b);
  b=clone(a);const metric3=ref.kind==='project'?Object.values(b.metrics)[0]:Object.values(Object.values(b.metrics)[0])[0];metric3.selection.id='UNISSUED';run('wrong-governing-selection',b);
  b=clone(a);const metric4=ref.kind==='project'?Object.values(b.metrics)[0]:Object.values(Object.values(b.metrics)[0])[0];if(metric4.unit==='1'){metric4.value*=100;metric4.unit='%';}else{metric4.value*=1000;metric4.unit='mm';}run('legal-unit-conversion',b,jobs,true);
  b=clone(a);const metric5=ref.kind==='project'?Object.values(b.metrics)[0]:Object.values(Object.values(b.metrics)[0])[0];metric5.unit='kN';run('dimensionally-wrong-unit',b);
  // A coordinated native/report sign error used to preserve the absolute
  // envelope. Independent signed checks must reject it even when they agree.
  const nativeSign=clone(jobs),signAnswer=clone(a);
  for(const j of nativeSign)for(const entry of Object.values(j.state.analysisResult.results||{}))for(const d of Object.values(entry.data.displacements||{}))for(const key of ['ux','uy','uz'])if(typeof d[key]==='number')d[key]*=-1;
  if(ref.kind==='analysis')for(const scenario of Object.values(signAnswer.metrics))scenario.uz.value*=-1;
  else{signAnswer.metrics.upperVertical.value*=-1;signAnswer.metrics.primaryVertical.value*=-1;
   if(ref.integration==='rigid')for(const block of signAnswer.transfers)for(const v of block.values){v.ux*=-1;v.uz*=-1;}}
  run('correlated-native-and-reported-displacement-sign',signAnswer,nativeSign);
  if(ref.kind==='project'){
   b=clone(a);b.feasible=!b.feasible;run('wrong-feasibility',b);
   b=clone(a);b.volume.value*=1.2;run('wrong-geometric-objective',b);
   b=clone(a);b.transfers[0].values[0][ref.integration==='rigid'?'uz':'fz']+=10;run('wrong-interface-value',b);
   b=clone(a);b.design.G0='UNISSUED';run('illegal-design',b);
   b=clone(a);delete b.design.G3;run('missing-fourth-design-group',b);
   for(const name of ['upperVertical','primaryVertical','primaryLateral']){
    b=clone(a);b.metrics[name].scopeId='UNISSUED';run('wrong-engineering-scope:'+name,b);
   }
   const changedProfile=clone(jobs);let foundProfile=false;
   for(const j of changedProfile)for(const c of j.state.model.load_cases||[])for(const l of c.loads||[])if(l.points?.length){l.points[0].wz=(l.points[0].wz||0)-1;foundProfile=true;}
   if(foundProfile)run('changed-tributary-profile',a,changedProfile);

   if(ref.integration==='one-way'){
    const nativeReaction=clone(jobs),reactionAnswer=clone(a),ids=new Set(a.jobIdsByModel.upper);
    for(const j of nativeReaction)if(ids.has(j.jobId))for(const entry of Object.values(j.state.analysisResult.results||{}))for(const r of Object.values(entry.data.reactions||{}))for(const key of ['fx','fz'])if(typeof r[key]==='number')r[key]*=-1;
    for(const block of reactionAnswer.transfers)for(const v of block.values){v.fx*=-1;v.fz*=-1;}
    run('correlated-native-and-reported-transfer-sign',reactionAnswer,nativeReaction);
   }
  }
 }else if(a.quantities?.length){
  let b=clone(a);b.quantities[0].value+=Math.max(Math.abs(b.quantities[0].value),1);run('wrong-reported-quantity',b);
  b=clone(a);delete b.quantities;run('missing-quantity-report',b);
  if(ref.massRule){b=clone(a);delete b.massTotal;run('missing-derived-mass',b);}
 }
 // These mutations are evaluator controls, never new native executions.
 if(jobs.length){
  const corrupted=clone(jobs);for(const j of corrupted)j.state.model.materials[0].E*=.8;run('wrong-executed-stiffness',a,corrupted);
  const support=clone(jobs);for(const j of support)j.state.model.nodes[0].restraints[0]=!j.state.model.nodes[0].restraints[0];run('wrong-executed-support',a,support);
  const loads=clone(jobs);let changed=false;for(const j of loads)for(const c of j.state.model.load_cases)if(c.id==='D')for(const l of c.loads)for(const k of ['fx','fy','fz','mx','my','mz','wx','wy','wz'])if(l[k]){l[k]*=1.3;changed=true;}
  if(changed&&['analysis','project','static','query'].includes(ref.kind))run('wrong-active-dead-load',a,loads);
  const gravity=clone(jobs);for(const j of gravity)j.state.model.analysis_control.self_weight=!j.state.model.analysis_control.self_weight;run('duplicate-or-missing-automatic-gravity',a,gravity);
 }
 return rows;
}
function main(){
 const beforeBinding=require('./code-closure-v37.cjs').codeBinding();
 const argv=process.argv.slice(2),args={};if(argv[0]?.startsWith('--'))for(let i=0;i<argv.length;i+=2)args[argv[i]]=argv[i+1];
 const [edition,work,output]=(argv[0]?.startsWith('--')?[args['--edition'],args['--work'],args['--output']]:argv).map(p=>path.resolve(p));const manifest=read(path.join(edition,'manifest.json'));fs.mkdirSync(output,{recursive:false});let positives=0,failed=0,controlCount=0,controlFailed=0;const rows=[];
 for(const row of manifest.files){const file=path.resolve(edition,row.path);if(!file.startsWith(edition+path.sep)||crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==row.sha256)throw Error('Edition bytes changed: '+row.path);}
 const selected=args['--cases']?new Set(args['--cases'].split(',')):null;
 if(selected&&[...selected].some(id=>!manifest.cases.some(c=>c.id===id)))throw Error('Unknown selected case');
 const cases=manifest.cases.filter(c=>!selected||selected.has(c.id));
 for(const c of cases)for(const t of c.turns){
  const dir=path.join(work,'runs',c.id,t.id),ref=read(path.join(edition,t.private));
  try{
   const capture=read(path.join(dir,'capture.json')),jobs=e.loadJobs(work,c.id,capture.jobIds),groupFile=path.join(dir,'job-groups.json'),groups=fs.existsSync(groupFile)?read(groupFile):{};
   const a=e.oracleAnswer(ref,jobs,groups),result=e.evaluate(ref,a,jobs,capture.currentJobIds),cs=controls(ref,a,jobs,capture.currentJobIds),dest=path.join(output,c.id,t.id);fs.mkdirSync(dest,{recursive:true});
   fs.writeFileSync(path.join(dest,'answer.json'),JSON.stringify(a,null,2)+'\n');fs.writeFileSync(path.join(dest,'evaluation.json'),JSON.stringify(result,null,2)+'\n');fs.writeFileSync(path.join(dest,'controls.json'),JSON.stringify(cs,null,2)+'\n');positives+=result.passed;failed+=!result.passed;controlCount+=cs.length;controlFailed+=cs.filter(c=>!c.passed).length;
   const row={caseId:c.id,turnId:t.id,kind:ref.kind,positive:result.passed,controls:cs.length,controlFailures:cs.filter(c=>!c.passed).map(c=>c.name),failures:result.metrics.filter(m=>!m.pass)};rows.push(row);console.log(JSON.stringify(row));
  }catch(error){failed++;const row={caseId:c.id,turnId:t.id,positive:false,error:error.stack};rows.push(row);console.log(JSON.stringify(row));}
 }
 const codeBinding=require('./code-closure-v37.cjs').codeBinding();
 if(JSON.stringify(beforeBinding)!==JSON.stringify(codeBinding))throw Error('Maintenance checking code changed during this run');
 const result={cases:cases.length,editionCases:manifest.cases.length,turns:rows.length,passedTurns:positives,failedControls:controlFailed,fullEditionCoverage:rows.length===manifest.cases.reduce((s,c)=>s+c.turns.length,0),selectedCoverage:rows.length===cases.reduce((s,c)=>s+c.turns.length,0),positivePassed:positives,positiveFailed:failed,controls:controlCount,controlFailed,allPassed:failed===0&&controlFailed===0,candidateCalls:0,codeBinding,manifestSha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(edition,'manifest.json'))).digest('hex'),rows};fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({...result,rows:undefined}));process.exitCode=result.allPassed?0:1;
}
if(require.main===module)main();module.exports={controls};
