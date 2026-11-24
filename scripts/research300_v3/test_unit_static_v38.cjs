'use strict';
// Synthetic verifier fixtures only; never native execution or benchmark evidence.
const test=require('node:test'),assert=require('node:assert/strict');
const evaluator=require(process.env.SCLAW_TEST_EVALUATOR||'./evaluate-v38.cjs');
function fixture(engine,requested,actual,factors={D:1},rename=false){
 const x=require('./test-support-v32.cjs').example();
 x.ref.engine=engine;x.ref.engineeringPrecision=true;x.ref.model.metadata={humanReading:true};
 x.ref.model.load_cases.push({id:'L',type:'live',loads:[{type:'nodal',node:'B',fz:-2}]});
 x.ref.model.load_combinations=[{id:'UNIT',factors:{D:1}},{id:'FACTOR',factors},{id:'MULTI',factors:{D:1,L:1}}];
 x.ref.requests[0].selection={kind:requested,id:requested==='case'?'D':'UNIT'};
 const model=structuredClone(x.ref.model);let id=actual==='case'?'D':actual==='wrong-case'?'L':actual;
 if(rename){
  model.load_cases[0].id='DEAD';model.load_cases[1].id='LIVE';
  model.load_combinations=model.load_combinations.map(c=>({...c,id:'MODEL_'+c.id,factors:Object.fromEntries(Object.entries(c.factors).map(([k,v])=>[k==='D'?'DEAD':'LIVE',v]))}));
  id=actual==='case'?'DEAD':actual==='wrong-case'?'LIVE':'MODEL_'+actual;
 }
 const selection={kind:['case','wrong-case'].includes(actual)?'case':'combination',id};
 const data=structuredClone(x.jobs[0].state.analysisResult.results['case:D'].data);
 data.execution={executed:true,analysisReturnCode:0,constitutiveModel:'linear-elastic',solverConfiguration:{algorithm:'Linear',analysis:'Static'}};
 x.jobs[0]={...x.jobs[0],engine,state:{model,analysisResult:{meta:{engineId:'builtin-'+engine.toLowerCase()},results:{[selection.kind+':'+selection.id]:{success:true,selection,data}}}}};
 return x;
}
for(const engine of ['YJK','PKPM','OpenSees']){
 for(const rename of [false,true])test(`${engine}: case supplies unit combination, rename=${rename}`,()=>{
  const x=fixture(engine,'combination','case',{D:1},rename),before=structuredClone(x);
  const result=evaluator.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds);
  assert.equal(result.passed,true,JSON.stringify(result.metrics));
  assert.deepEqual(x,before,'Protected fixtures must remain unchanged');
 });
 test(`${engine}: unit combination supplies case`,()=>{const x=fixture(engine,'case','UNIT');assert.equal(evaluator.evaluate(x.ref,x.answer,x.jobs).passed,true);});
 for(const [label,actual,factors]of [['wrong case','wrong-case',{D:1}],['non-unit','FACTOR',{D:2}],['negative coefficient','FACTOR',{D:-1}],['multi-case','MULTI',{D:1}]]){
  test(`${engine}: rejects ${label} even when observed scalar is identical`,()=>{
   const x=fixture(engine,'case',actual,factors);assert.equal(evaluator.evaluate(x.ref,x.answer,x.jobs).passed,false);
  });
 }
 test(`${engine}: accepts existing exact selected result without changing behavior`,()=>{const x=fixture(engine,'combination','UNIT');assert.equal(evaluator.evaluate(x.ref,x.answer,x.jobs).passed,true);});
}
for(const engine of ['YJK','PKPM','OpenSees']){
 for(const factors of [{D:2},{D:-1},{D:1,L:1}])test(`${engine}: case cannot supply requested ${JSON.stringify(factors)}`,()=>{
  const x=fixture(engine,'combination','case');
  x.ref.model.load_combinations[0].factors=factors;
  x.jobs[0].state.model.load_combinations[0].factors=structuredClone(factors);
  assert.equal(evaluator.evaluate(x.ref,x.answer,x.jobs).passed,false);
 });
}
