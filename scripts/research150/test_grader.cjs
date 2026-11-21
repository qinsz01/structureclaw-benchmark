'use strict';
const {jointGate}=require('../research300_v3/grade_research150_v37.cjs');
const test=require('node:test'),assert=require('node:assert/strict');
const e=require('../research300_v3/evaluate-v37.cjs');
const example=require('../research300_v3/test-support-v32.cjs').example;
const model=()=>{const m=example().ref.model;m.metadata={humanReading:true};return m;};
test('human geometry gate accepts submillimetre rounding and rejects 2 mm',()=>{
 const expected=model(),a=structuredClone(expected),b=structuredClone(expected);
 for(const n of a.nodes)n.x+=.0005;
 for(const n of b.nodes)n.x+=.002;
 assert.equal(e.physical(a,expected).pass,true);
 assert.equal(e.physical(b,expected).pass,false);
});
test('section and load engineering tolerance retains material wrong-answer controls',()=>{
 const expected=model();
 for(const [factor,pass]of [[1.0008,true],[1.002,false]]){
  const a=structuredClone(expected);a.sections[0].properties.A*=factor;
  assert.equal(e.physical(a,expected).pass,pass,'area factor '+factor);
  const b=structuredClone(expected);let changed=false;
  for(const c of b.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','wx','wy','wz'])if(l[k]){l[k]*=factor;changed=true;}
  assert.equal(changed,true);assert.equal(e.physical(b,expected).pass,pass,'action factor '+factor);
 }
 const changed=structuredClone(expected);changed.materials[0].E*=1.02;changed.materials[0].G*=1.02;
 assert.equal(e.physical(changed,expected).pass,false);
});
test('support and connectivity changes remain physical errors',()=>{
 const expected=model(),a=structuredClone(expected),b=structuredClone(expected);
 a.nodes[0].restraints[0]=!a.nodes[0].restraints[0];
 b.elements=[];
 assert.equal(e.physical(a,expected).pass,false);
 assert.equal(e.physical(b,expected).pass,false);
});
test('commercial human precision preserves consumed material labels and controls',()=>{
 for(const engine of ['PKPM','YJK']){
  const expected=model(),a=structuredClone(expected),b=structuredClone(expected);
  a.materials[0].type='concrete';b.analysis_control.consideration_torsion=false;
  assert.equal(e.physical(expected,expected,'static',engine).pass,true);
  assert.equal(e.physical(a,expected,'static',engine).pass,false);
  assert.equal(e.physical(b,expected,'static',engine).pass,false);
 }
});
test('aggregate report infers the action from a public observation without hiding a wrong claim',()=>{
 const ref={engineeringPrecision:true,model:model(),requests:[{id:'Q2',selection:{kind:'case',id:'D'}}],
  derived:[{id:'R1',operation:'max_abs',operands:['Q2']}]};
 const a={derived:[{id:'R1',governingOperand:'Q2',value:1,unit:'m'}]};
 assert.deepEqual(e.engineeringReport(ref,a,[]).derived[0].governingSelection,{kind:'case',id:'D'});
 const b=structuredClone(a);b.derived[0].governingSelection={kind:'case',id:'wrong'};
 assert.equal(e.engineeringReport(ref,b,[]).derived[0].governingSelection.id,'wrong');
 assert.equal(a.derived[0].governingSelection,undefined);
});
test('inspection requires both complete model collections at the same edition',()=>{
 const expected={registrationSha256:'registration',manifestSha256:'edition',turns:267,caseIds:['A','B'],pinSha256:'sol-pin'};
 const gate={allNewTurnsSealed:true,answersReadBeforeSeal:false,registrationSha256:'registration',scopes:[
  {model:'gpt-6.1-sol',operatorPinSha256:'sol-pin',turns:267,manifestSha256:'edition',caseIds:['A','B']},
  {model:'gpt-6-luna',operatorPinSha256:'luna-pin',turns:267,manifestSha256:'edition',caseIds:['B','A']},
 ]};
 assert.doesNotThrow(()=>jointGate(gate,expected));
 for(const mutate of [g=>g.scopes.pop(),g=>g.scopes[1].turns--,g=>g.scopes[1].manifestSha256='other',g=>g.scopes[1].caseIds.pop(),g=>g.answersReadBeforeSeal=true]){
  const bad=structuredClone(gate);mutate(bad);assert.throws(()=>jointGate(bad,expected));
 }
});
