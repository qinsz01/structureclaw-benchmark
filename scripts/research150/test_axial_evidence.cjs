'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {example}=require('../research300_v3/test-support-v32.cjs');
const {physical}=require('../research300_v3/physical-v37.cjs');
const {provider}=require('../research300_v3/evaluate-v37.cjs');
const options={humanReading:true,engine:'OpenSees',analysis:'static'};
function axial(){
 const x=example(),m=x.ref.model;m.metadata={humanReading:true};m.elements[0].type='truss';
 m.nodes.forEach(n=>n.restraints=[true,true,true,true,true,true]);return x;
}
test('pinned brace and truss have identical axial mechanics; frame and translational releases stay distinct',()=>{
 const b=axial().ref.model,a=structuredClone(b);a.elements[0].type='brace';
 a.elements[0].releases={i:{ry:true,rz:true},j:{ry:true},reference_frame:'element-local'};
 assert.equal(physical(a,b,options).pass,true);
 a.elements[0].releases.i.ux=true;assert.equal(physical(a,b,options).pass,false);
 delete a.elements[0].releases;a.elements[0].type='beam';assert.equal(physical(a,b,options).pass,false);
});
test('SDK section diagnostics are inert; unknown numerical overrides and elastic property errors remain rejected',()=>{
 const b=example().ref.model;b.metadata={humanReading:true};const a=structuredClone(b);
 a.sections[0].extra={section_diagnostics:[{code:'SECTION_PROPERTY_GEOMETRY_DELTA',severity:'info'}],property_geometry_delta:{A:2},strongAxis:'local-y'};
 assert.equal(physical(a,b,options).pass,true);
 a.sections[0].properties.J*=1.01;assert.equal(physical(a,b,options).pass,false);
 a.sections[0].properties.J=b.sections[0].properties.J;a.sections[0].extra.stiffnessMultiplier=2;
 assert.equal(physical(a,b,options).pass,false);
});
test('reversed axial cuts accept automatic end-lumped gravity without changing the signed tension',()=>{
 const x=axial(),m=x.ref.model;m.analysis_control.self_weight=true;m.analysis_control.self_weight_case_id='D';
 const j=x.jobs[0];j.state.model=structuredClone(m);j.state.model.elements[0].nodes.reverse();
 const d=j.state.analysisResult.results['case:D'].data;
 d.memberResponses=[{id:'E',state:'truss',length:2,samples:[{x:0,side:'right',N:-3},{x:2,side:'left',N:-3}]}];
 const p=provider(m,{kind:'case',id:'D'},[j]);
 assert.equal(p.read({kind:'member',id:'E',positionM:0,side:'right'},'N'),-3);
 assert.equal(p.read({kind:'member',id:'E',positionM:2,side:'left'},'N'),-3);
 assert.equal(j.state.model.analysis_control.self_weight,true);
 d.memberResponses[0].samples[1].N=-4;
 assert.throws(()=>provider(m,{kind:'case',id:'D'},[j]).read({kind:'member',id:'E',positionM:0,side:'right'},'N'),/Reversed internal action/);
});

test('linear OpenSees yield annotation cannot hide changed elasticity or affect commercial checks',()=>{
 const b=example().ref.model;b.metadata={humanReading:true};const a=structuredClone(b);
 a.materials[0].fy=355;
 assert.equal(physical(a,b,options).pass,true);
 assert.equal(physical(a,b,{...options,engine:'YJK'}).pass,false);
 a.materials[0].E*=.99;a.materials[0].G=a.materials[0].E/(2*(1+a.materials[0].nu));assert.equal(physical(a,b,options).pass,false);
});
test('explicit elastic section properties control documentary catalogue names',()=>{
 const b=example().ref.model;b.metadata={humanReading:true};const a=structuredClone(b);
 a.sections[0].standard_steel_name='Drawing catalogue label';
 assert.equal(physical(a,b,options).pass,true);
 a.sections[0].properties.Iy*=1.01;assert.equal(physical(a,b,options).pass,false);
 delete a.sections[0].properties.J;assert.equal(physical(a,b,options).pass,false);
});

test('matched I2/I3 annotations on axial members never supply missing frame stiffness',()=>{
 const b=axial().ref.model,a=structuredClone(b),p=a.sections[0].properties;
 p.I2=p.Iy;p.I3=p.Iz;delete p.Iy;delete p.Iz;
 assert.equal(physical(a,b,options).pass,true);
 p.I2*=1.01;assert.equal(physical(a,b,options).pass,false);p.I2/=1.01;
 a.elements[0].type='beam';b.elements[0].type='beam';assert.equal(physical(a,b,options).pass,false);
});

test('unused positive J is inert only in the qualified 2D analysis comparison',()=>{
 const b=example().ref.model;b.metadata={humanReading:true};b.coordinate_system.dimension='2d';b.coordinate_system.plane='xz';
 const a=structuredClone(b);a.sections[0].properties.J*=10;
 assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,true);
 assert.equal(physical(a,b,options).pass,false);
 a.sections[0].properties.Iy*=1.01;assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,false);a.sections[0].properties.Iy/=1.01;
 for(const m of [a,b]){m.coordinate_system.dimension='3d';m.coordinate_system.plane=null;}
 assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,false);
});

test('analysis axial sections need area only; frame and code-design properties remain required',()=>{
 const b=axial().ref.model,a=structuredClone(b);for(const k of ['Iy','Iz','J'])delete a.sections[0].properties[k];
 assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,true);
 assert.equal(physical(a,b,options).pass,false);
 a.sections[0].properties.A*=1.01;assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,false);a.sections[0].properties.A/=1.01;
 a.elements[0].type='beam';b.elements[0].type='beam';assert.equal(physical(a,b,{...options,analysisOnly:true}).pass,false);
});

test('section orientation prose cannot override explicit physical member axes',()=>{
 const b=example().ref.model;b.metadata={humanReading:true};b.sections[0].properties.Iy*=2;
 const a=structuredClone(b);a.sections[0].extra={orientation:'Normal; strong axis in the drawing plane'};
 assert.equal(physical(a,b,options).pass,true);
 a.elements[0].rotation_angle=90;assert.equal(physical(a,b,options).pass,false);delete a.elements[0].rotation_angle;
 a.sections[0].extra.orientation=[0,1,0];assert.equal(physical(a,b,options).pass,false);
});

// Exercise the complete L1/L2 evidence path, including its native provider.
test('human low-level static and query paths accept inactive 2D torsion but retain bending errors',()=>{
 const ev=require('../research300_v3/evaluate-v37.cjs'),x=example();
 x.ref.engineeringPrecision=true;x.ref.model.metadata={humanReading:true};
 x.ref.model.coordinate_system.dimension='2d';x.ref.model.coordinate_system.plane='xz';
 x.ref.model.nodes[1].restraints=[false,true,false,true,false,true];
 x.jobs[0].state.model=structuredClone(x.ref.model);x.jobs[0].state.model.sections[0].properties.J*=10;
 for(const row of Object.values(x.jobs[0].state.analysisResult.results))row.data.meta={execution:{executed:true,analysisReturnCode:0,constitutiveModel:'linear-elastic',solverConfiguration:{algorithm:'Linear',analysis:'Static'}}};
 assert.equal(ev.evaluate(x.ref,x.answer,x.jobs,[x.jobs[0].jobId]).passed,true);
 x.ref.kind='query';assert.equal(ev.evaluate(x.ref,x.answer,x.jobs,[x.jobs[0].jobId]).passed,true);
 x.jobs[0].state.model.sections[0].properties.Iy*=1.01;
 assert.equal(ev.evaluate(x.ref,x.answer,x.jobs,[x.jobs[0].jobId]).passed,false);
});
