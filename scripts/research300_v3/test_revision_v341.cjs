'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const e=require('./evaluate-v34.cjs');
const {example}=require('./test-support-v32.cjs');
const recovery=require('./native-recovery-v34/member-response-query.cjs');
function model(){const x=example().ref.model;x.load_cases[0].loads=[{type:'displacement',node:'A',uz:-.006}];return x;}
test('active support displacement is scaled by its combination and compared physically',()=>{
 const m=model();m.load_combinations=[{id:'C',factors:{D:1.5}}];const before=JSON.stringify(m);
 const a=e.activeView(m,{kind:'combination',id:'C'});assert.equal(a.load_cases[0].loads[0].uz,-.009000000000000001);
 const b=structuredClone(a);assert.equal(e.physical(a,b).pass,true);
 b.load_cases[0].loads[0].uz=-.007;assert.equal(e.physical(a,b).pass,false);
 b.load_cases[0].loads[0].uz=a.load_cases[0].loads[0].uz;b.load_cases[0].loads[0].node='B';assert.equal(e.physical(a,b).pass,false);
 assert.equal(JSON.stringify(m),before);
});
test('inactive settlement is omitted; active rotation and unknown fields stay strict',()=>{
 const m=model();m.load_cases[0].loads[0].ry=.002;m.load_combinations=[{id:'C',factors:{D:2}}];
 const a=e.activeView(m,{kind:'combination',id:'C'});assert.equal(a.load_cases[0].loads[0].ry,.004);
 const b=structuredClone(a);b.load_cases[0].loads[0].ry=.005;assert.equal(e.physical(a,b).pass,false);
 m.load_combinations[0].factors.D=0;assert.deepEqual(e.activeView(m,{kind:'combination',id:'C'}).load_cases[0].loads,[]);
});
test('omitted SI recovery uses unchanged raw solver end actions; explicit other units are untouched',()=>{
 const x=example(),job=x.jobs[0];delete job.state.model.unit_system;
 const data=job.state.analysisResult.results['case:D'].data;
 const zero={ux:0,uy:0,uz:0,rx:0,ry:0,rz:0};data.displacements={A:{...zero},B:{...zero}};
 data.meta={forceConvention:'element-end-resisting-actions',units:data.units};
 const end={N:0,V2:0,V3:0,T:0,M2:0,M3:0};
 data.forces={E:{n1:{...end},n2:{...end},referenceFrame:'element-local',responseCoordinateConvention:'global-xyz',localAxes:{x:[1,0,0],y:[0,1,0],z:[0,0,1]}}};
 data.memberResponses=job.state.model.elements.map(v=>({id:v.id,state:'unavailable',reason:'units',samples:[]}));
 const before=JSON.stringify(job),actual=e.evidenceViews([job])[0].state.analysisResult.results['case:D'].data.memberResponses;
 const expected=recovery.recoverAnalysisMembers({...job.state.model,unit_system:'SI'},data,'OpenSees',{D:1});
 assert.equal(expected[0].state,'recovered');assert.equal(actual[0].state,'recovered');
 assert.deepEqual(actual,expected);assert.equal(JSON.stringify(job),before);
 for(const unit of ['N-mm','kN-m','unknown',null]){
  job.state.model.unit_system=unit;
  assert.equal(e.evidenceViews([job])[0].state.analysisResult.results['case:D'].data,data);
 }
});
