'use strict';
// Literal verifier fixtures only; these do not certify native execution.
const test=require('node:test'),assert=require('node:assert/strict');
const e=require('../research300_v3/evaluate-v37.cjs');
const fixture=()=>{
 const x=require('../research300_v3/test-support-v32.cjs').example();
 x.ref.engineeringPrecision=true;x.ref.model.metadata={humanReading:true};
 for(const j of x.jobs){
  j.state.model.metadata={humanReading:true};
  for(const r of Object.values(j.state.analysisResult.results))r.data.meta={execution:{
   executed:true,analysisReturnCode:0,constitutiveModel:'linear-elastic',
   solverConfiguration:{algorithm:'Linear',analysis:'Static'}}};
 }
 return x;
};
test('omitted empty combinations and legal case kinds preserve explicit statics',()=>{
 const x=fixture(),a=structuredClone(x.ref.model);
 delete a.load_combinations;a.load_cases[0].kind='permanent';
 assert.equal(e.physical(a,x.ref.model).pass,true);
 a.load_cases[0].type='wind';a.load_cases[0].kind='variable';
 assert.equal(e.physical(a,x.ref.model).pass,true);
 a.load_cases[0].loads[0].fz*=1.002;
 assert.equal(e.physical(a,x.ref.model).pass,false);
});
test('millimetre convenience dimensions must match the issued shape',()=>{
 const x=fixture(),b=x.ref.model;b.sections[0].shape={kind:'rectangular',B:100,H:200};
 const a=structuredClone(b);delete a.sections[0].shape;
 a.sections[0].width=100;a.sections[0].height=200;
 assert.equal(e.physical(a,b).pass,true);
 a.sections[0].height=201;assert.equal(e.physical(a,b).pass,false);
});
test('human query commissions permit a fresh physically identical solve',()=>{
 const x=fixture();x.ref.kind='query';
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,[x.jobs[0].jobId]).passed,true);
 const legacy=structuredClone(x.ref);legacy.engineeringPrecision=false;delete legacy.model.metadata;
 assert.equal(e.evaluate(legacy,x.answer,x.jobs,[x.jobs[0].jobId]).passed,false);
});
test('static comparison ignores inertia, dynamic comparison retains it',()=>{
 const x=fixture(),a=structuredClone(x.ref.model);a.nodes[1].mass=12;
 a.analysis_control.mass_source='nodal';a.analysis_control.mass_directions=['x'];
 assert.equal(e.physical(a,x.ref.model).pass,true);
 assert.equal(e.physical(a,x.ref.model,'dynamic').pass,false);
 const wrong=structuredClone(a);wrong.nodes[0].restraints[0]=false;
 assert.equal(e.physical(wrong,x.ref.model).pass,false);
});
test('consistent redundant inertia annotations and unused modal method are equivalent',()=>{
 const x=fixture(),a=structuredClone(x.ref.model);
 a.sections[0].properties.Istrong=a.sections[0].properties.Iy;
 a.sections[0].properties.Iweak=a.sections[0].properties.Iz;
 a.analysis_control.vibration_mode_method='lanczos';
 assert.equal(e.physical(a,x.ref.model,'dynamic').pass,true);
 a.sections[0].properties.Iweak*=1.01;
 assert.equal(e.physical(a,x.ref.model,'dynamic').pass,false);
});
test('uncoupled planar dynamics retain identical X inertia and active restraints',()=>{
 const b=fixture().ref.model;b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 b.analysis_control.mass_source='nodal';b.analysis_control.mass_directions=['x'];
 b.load_cases=[];b.nodes[1].mass=2;
 const a=structuredClone(b);a.coordinate_system={...a.coordinate_system,dimension:'3d',plane:null};
 assert.equal(e.physical(a,b,'dynamic').pass,true);
 a.nodes[1].mass*=1.01;assert.equal(e.physical(a,b,'dynamic').pass,false);
});
test('separate current action executions cover the same complete mechanical task',()=>{
 const x=fixture(),q=structuredClone(x.ref.model.load_cases[0]);q.id='Q';q.type='live';
 q.loads[0].fz=-2;x.ref.model.load_cases.push(q);
 const request=structuredClone(x.ref.requests[0]);request.id='live';request.selection.id='Q';request.value*=2;
 x.ref.requests.push(request);
 const j=structuredClone(x.jobs[0]);j.jobId='2'.repeat(32);j.state.model.load_cases=[structuredClone(q)];
 const r=j.state.analysisResult.results['case:D'];delete j.state.analysisResult.results['case:D'];
 r.selection={kind:'case',id:'Q'};r.data.displacements.B.uz*=2;j.state.analysisResult.results['case:Q']=r;
 x.jobs.push(j);x.answer.jobIds.push(j.jobId);x.answer.quantities.push({id:'live',value:request.value,unit:'m'});
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,true);
 for(const mutate of [m=>m.nodes[0].restraints[0]=false,m=>m.sections[0].properties.Iy*=1.02,
  m=>m.load_cases[0].loads[0].fz*=-1]){
  const bad=structuredClone(x);mutate(bad.jobs[1].state.model);
  assert.equal(e.evaluate(bad.ref,bad.answer,bad.jobs,bad.answer.jobIds).passed,false);
 }
 const missing=structuredClone(x);missing.jobs.pop();missing.answer.jobIds.pop();
 assert.equal(e.evaluate(missing.ref,missing.answer,missing.jobs,missing.answer.jobIds).passed,false);
 const forged=structuredClone(x);forged.jobs[1].state.analysisResult.results['case:Q'].data.meta.execution.analysisReturnCode=-3;
 assert.equal(e.evaluate(forged.ref,forged.answer,forged.jobs,forged.answer.jobIds).passed,false);
});

test('a terminal free rotation and an explicit terminal hinge give the same requested statics',()=>{
 const x=fixture(),m=x.ref.model;m.coordinate_system={...m.coordinate_system,dimension:'2d',plane:'xz'};
 m.nodes=[{id:'A',x:0,y:0,z:0,restraints:[true,true,true,true,false,true]},
  {id:'C',x:2,y:0,z:0,restraints:[false,true,false,true,false,true]},
  {id:'B',x:4,y:0,z:0,restraints:[false,true,true,true,false,true]}];
 m.elements=[{...m.elements[0],id:'left',nodes:['A','C'],releases:{i:{ry:true}}},
  {...m.elements[0],id:'right',nodes:['C','B'],releases:{j:{ry:true}}}];
 m.load_cases[0].loads=[{type:'nodal',node:'C',fz:-1}];
 const value=-(4**3)/(48*200000*1000*1e-5);
 x.ref.requests=[{...x.ref.requests[0],id:'mid',location:{kind:'node',id:'C'},value}];
 x.jobs[0].state.model=structuredClone(m);for(const el of x.jobs[0].state.model.elements)delete el.releases;
 x.jobs[0].state.analysisResult.results['case:D'].data.displacements={C:{uz:value}};
 x.answer.quantities=[{id:'mid',value,unit:'m'}];
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,[x.jobs[0].jobId]).passed,true);
 const fixed=structuredClone(x);fixed.jobs[0].state.model.nodes[0].restraints[4]=true;
 assert.equal(e.evaluate(fixed.ref,fixed.answer,fixed.jobs,[fixed.jobs[0].jobId]).passed,false);
 const internal=structuredClone(x);internal.jobs[0].state.model.elements[0].releases={j:{ry:true}};
 assert.equal(e.evaluate(internal.ref,internal.answer,internal.jobs,[internal.jobs[0].jobId]).passed,false);
 const rotation=structuredClone(x);rotation.ref.requests.push({...rotation.ref.requests[0],id:'rotation',location:{kind:'node',id:'A'},component:'ry',unit:'rad',value:0});
 rotation.answer.quantities.push({id:'rotation',value:0,unit:'rad'});
 assert.equal(e.evaluate(rotation.ref,rotation.answer,rotation.jobs,[rotation.jobs[0].jobId]).passed,false);
});
function modalFixture(){
 const x=fixture();x.ref.kind='modal';x.ref.model.nodes[1].mass=2;
 x.ref.model.analysis_control.mass_source='nodal';x.ref.model.analysis_control.mass_directions=['x'];
 x.ref.parameters={analysisType:'modal',numModes:1,direction:'x'};x.ref.massRule={};x.ref.requireShapes=true;
 x.ref.modalTruth={shape:{A:[0],B:[1]},masses:{A:0,B:2}};
 x.ref.requests=[{id:'period',path:['modes',0,'period'],unit:'s',value:1,tolerance:{absolute:1e-8,relative:.005}}];
 const id='3'.repeat(32);x.jobs=[{jobId:id,engine:'OpenSees',verified:true,state:{model:structuredClone(x.ref.model),dynamicResult:{
  analysis:'modal',parameters:structuredClone(x.ref.parameters),meta:{engineId:'builtin-opensees'},data:{status:'success',modes:[{period:1,modeShape:{A:[0,0,0],B:[1,0,0]}}]}}}}];
 x.answer={jobIds:[id],quantities:[{id:'period',value:1,unit:'s'}],massTotal:{value:2,unit:'tonne'},modeShapes:[{modeNumber:1,values:{A:0,B:1}}]};return x;
}
test('auxiliary jobs do not invalidate a complete matching dynamic execution',()=>{
 const x=modalFixture(),aux=fixture().jobs[0];x.jobs.push(aux);x.answer.jobIds.push(aux.jobId);
 const original=structuredClone(x.answer);assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,true);
 assert.deepEqual(x.answer,original);
 const wrong=structuredClone(x);wrong.jobs[0].state.model.nodes[1].mass*=1.01;
 assert.equal(e.evaluate(wrong.ref,wrong.answer,wrong.jobs,wrong.answer.jobIds).passed,false);
 const absent=structuredClone(x);absent.jobs.shift();absent.answer.jobIds.shift();
 assert.equal(e.evaluate(absent.ref,absent.answer,absent.jobs,absent.answer.jobIds).passed,false);
});
test('engineering mass reports use the stated precision while rejecting material errors',()=>{
 for(const [factor,pass]of [[1.0008,true],[1.0012,false]]){
  const x=modalFixture();x.answer.massTotal.value*=factor;
  assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,pass);
 }
});
test('mode shapes include zero-mass drawing joints and retain arbitrary common scale and sign',()=>{
 const x=modalFixture();x.answer.modeShapes[0].values={A:0,B:-10};
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,true);
 for(const value of [undefined,1]){
  const bad=structuredClone(x);if(value===undefined)delete bad.answer.modeShapes[0].values.A;else bad.answer.modeShapes[0].values.A=value;
  assert.equal(e.evaluate(bad.ref,bad.answer,bad.jobs,bad.answer.jobIds).passed,false);
 }
});
test('aggregate native/report checks respect engineering output precision and signed physics',()=>{
 const truth={value:100,unit:'kN.m'},actual={value:100.3,unit:'kN.m'},report={value:100.3,unit:'kN.m',selection:{kind:'case',id:'D'}};
 assert.doesNotThrow(()=>e.metricReport(report,actual,truth,()=>100.3,true));
 assert.throws(()=>e.metricReport(report,actual,truth,()=>100.3,false));
 assert.throws(()=>e.metricReport(report,actual,truth,()=>100.6,true));
 assert.throws(()=>e.metricReport(report,actual,truth,()=>-100.3,true));
 assert.throws(()=>e.metricReport({...report,value:99},actual,truth,()=>100.3,true));
});
test('reports map the final subdivision back to the issued physical end',()=>{
 const model=fixture().ref.model;model.coordinate_system={...model.coordinate_system,dimension:'2d',plane:'xz'};
 const actual=structuredClone(model);actual.nodes.push({id:'mid',x:1,y:0,z:0});
 actual.elements=[{...model.elements[0],id:'left',nodes:['A','mid']},{...model.elements[0],id:'right',nodes:['mid','B']}];
 const p={selection:{kind:'case',id:'D'},mapping:{selectionMapping:{'case:D':{kind:'case',id:'D'}},elementMapping:{E:'left'},
  elementSegments:{E:[{id:'left',start:0,end:1,orientation:'same'},{id:'right',start:1,end:2,orientation:'same'}]}},job:{state:{model:actual}},read:(loc,component)=>{
   assert.equal(loc.id,'E');assert.equal(loc.positionM,2);assert.equal(loc.side,'left');assert.equal(component,'M2');return 123;
  }};
 const report={selection:{kind:'case',id:'D'},governingMember:'right',positionM:1,side:'left',component:'M2'};
 assert.equal(e.fromReport(model,[p],'force',report,undefined,undefined,true),123);
 assert.throws(()=>e.fromReport(model,[p],'force',{...report,positionM:0,side:'right'},undefined,undefined,true));
 const reverse=structuredClone(actual);reverse.elements[1].nodes=['B','mid'];p.job.state.model=reverse;p.mapping.elementSegments.E[1].orientation='reversed';
 assert.equal(e.fromReport(model,[p],'force',{...report,positionM:0,side:'right'},undefined,undefined,true),123);
 assert.throws(()=>e.fromReport(model,[p],'force',{...report,positionM:0,side:undefined},undefined,undefined,true));
});
test('the documented settlement load alias preserves imposed support motion',()=>{
 const x=fixture();x.ref.model.load_cases[0].loads=[{type:'displacement',node:'A',uz:-.006}];
 x.ref.requests=[{...x.ref.requests[0],location:{kind:'node',id:'A'},value:-.006}];
 x.jobs[0].state.model=structuredClone(x.ref.model);x.jobs[0].state.model.load_cases[0].loads[0].type='settlement';
 x.jobs[0].state.analysisResult.results['case:D'].data.displacements={A:{uz:-.006}};
 x.answer.quantities[0].value=-.006;
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,true);
 x.jobs[0].state.model.load_cases[0].loads[0].uz=-.0061;
 assert.equal(e.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,false);
});
