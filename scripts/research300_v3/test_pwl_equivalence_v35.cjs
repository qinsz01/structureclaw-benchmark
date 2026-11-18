'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {example}=require('./test-support-v32.cjs'),{liftPlanar}=require('../challenge/physical-view-v3.cjs');
const e=require('./evaluate_pwl_equivalence_v35.cjs');
function model(){const m=structuredClone(example().ref.model);m.coordinate_system={...m.coordinate_system,dimension:'2d',plane:'xz'};
 for(const n of m.nodes)for(const i of [1,3,5])n.restraints[i]=true;
 m.load_cases[0].loads=[{type:'distributed',element:m.elements[0].id,distribution:'piecewise_linear',reference_frame:'global',points:[{position:0,wz:0},{position:1,wz:-10}]}];return m;}
test('closed PWL planar lift preserves signed profile and both input objects',()=>{
 const b=model(),a=liftPlanar(b),before=structuredClone([a,b]);
 assert.equal(e.physical(a,b,{engine:'OpenSees'}).pass,true);assert.deepEqual([a,b],before);
 assert.equal(e.physical(b,a,{engine:'OpenSees'}).pass,true);
 for(const change of [m=>m.load_cases[0].loads[0].points[1].wz*=-1,m=>m.load_cases[0].loads[0].points[1].position=.9,
  m=>m.nodes[1].restraints[1]=false,m=>m.nodes[1].y=.1,m=>m.load_cases[0].loads[0].points[1].wy=1]){
  const wrong=structuredClone(a);change(wrong);assert.equal(e.physical(wrong,b,{engine:'OpenSees'}).pass,false);
 }
});
test('modal fixed mass view is limited to requested free vibration quantities',()=>{
 const m=model();m.analysis_control.mass_source='nodal';m.nodes[0].restraints=Array(6).fill(true);m.nodes[0].mass=2;m.nodes[1].mass=3;
 const ref={kind:'modal',engine:'OpenSees',parameters:{analysisType:'modal'},massRule:{},requests:[{path:['modes',0,'effectiveMass']}]};
 const v=e.modalView(m,ref);assert.equal(v.nodes[0].mass,undefined);assert.equal(v.nodes[1].mass,3);assert.equal(m.nodes[0].mass,2);
 for(const change of [r=>r.kind='transient',r=>r.requests[0].path=['modes',0,'massParticipationRatio'],r=>r.requests[0].path=['totalMass']]){
  const r=structuredClone(ref);change(r);assert.deepEqual(e.modalView(m,r),m);
 }
 const free=structuredClone(m);free.nodes[0].restraints[0]=false;assert.equal(e.modalView(free,ref).nodes[0].mass,2);
});
test('documented empty combinations, wind permanence and false release flags are equivalent',()=>{
 const b=model();b.load_combinations=[];b.load_cases[0].type='wind';b.elements[0].releases={i:{ry:true}};
 const a=structuredClone(b);delete a.load_combinations;a.load_cases[0].kind='variable';a.elements[0].releases.i.rx=false;
 a.structure_system={type:'frame'};a.analysis_control.mass_source='nodal';
 assert.equal(e.physical(a,b,{engine:'OpenSees',analysis:'static'}).pass,true);
 for(const change of [m=>m.load_cases[0].kind='permanent',m=>m.elements[0].releases.i.ry=false,
  m=>m.elements[0].releases.i.unknown=false,m=>m.load_combinations=null]){
  const wrong=structuredClone(a);change(wrong);assert.equal(e.physical(wrong,b,{engine:'OpenSees',analysis:'static'}).pass,false);
 }
 assert.equal(e.defaults(a,{engine:'PKPM',analysis:'static'}).structure_system.type,'frame');
 assert.equal(e.defaults(a,{engine:'OpenSees',analysis:'dynamic'}).analysis_control.mass_source,'nodal');
});
test('redundant rectangular dimensions and exact YJK natural-floor inference stay bounded',()=>{
 const m=model();m.sections[0].shape={kind:'rectangular',B:200,H:400};m.sections[0].width=200;m.sections[0].height=400;
 assert.equal(e.defaults(m,{engine:'OpenSees'}).sections[0].width,undefined);
 m.sections[0].width=201;assert.equal(e.defaults(m,{engine:'OpenSees'}).sections[0].width,201);
 m.stories=[{id:'floor',elevation:0,height:3}];Object.assign(m.nodes[1],{z:3,story:'floor'});
 assert.equal(e.defaults(m,{engine:'YJK'}).nodes[1].story,undefined);
 m.nodes[1].z=3.1;assert.equal(e.defaults(m,{engine:'YJK'}).nodes[1].story,'floor');
 m.nodes[1].story='unknown';assert.equal(e.defaults(m,{engine:'YJK'}).nodes[1].story,'unknown');
});
test('commercial nominal steel strength and matching member grade aliases preserve contradictions',()=>{
 const m=model();m.materials[0].grade='Q355';m.materials[0].fy=355;m.elements[0].steel_grade='Q355';
 const v=e.defaults(m,{engine:'YJK',analysis:'static'});assert.equal(v.materials[0].fy,undefined);assert.equal(v.elements[0].steel_grade,undefined);
 m.materials[0].fy=300;m.elements[0].steel_grade='Q235';const wrong=e.defaults(m,{engine:'YJK',analysis:'static'});
 assert.equal(wrong.materials[0].fy,300);assert.equal(wrong.elements[0].steel_grade,'Q235');
});
test('2D XZ inactive flags do not add or remove native DOFs; active and 3D constraints stay strict',()=>{
 const b=model(),a=structuredClone(b);for(const n of a.nodes)for(const i of [1,3,5])n.restraints[i]=false;
 assert.equal(e.physical(a,b,{engine:'OpenSees',analysis:'static'}).pass,true);
 a.nodes[1].restraints[4]=!b.nodes[1].restraints[4];assert.equal(e.physical(a,b,{engine:'OpenSees',analysis:'static'}).pass,false);
 const spatial=liftPlanar(b);spatial.nodes[1].restraints[3]=false;
 assert.equal(e.physical(spatial,b,{engine:'OpenSees',analysis:'static'}).pass,false);
});
