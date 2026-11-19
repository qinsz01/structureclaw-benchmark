'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {physical,elasticLabels}=require('./physical-v36.cjs');
function model(){const m=structuredClone(require('./test-support-v32.cjs').example().ref.model);
 m.materials[0].E=206000;m.materials[0].nu=.3;delete m.materials[0].G;
 m.analysis_control={self_weight:false,p_delta:false,rigid_floor:false,rigid_offsets:false,construction_stage:false};return m;}
function labels(m){m.materials[0].fy=235;m.analysis_control.structure_importance_factor=1;
 m.wind={basic_pressure:.5,terrain_roughness:'B',shape_factor:1.3,height_variation_factor:1.1};
 m.structure_system={type:'frame',seismic_grade:'third'};
 m.sections[0].extra={designGroup:'G0',nominalSection:'B',catalogueOption:'issued-label'};return m;}
test('issued Q235 and inert linear labels preserve protected physics and original bytes',()=>{
 const a=labels(model()),before=structuredClone(a);assert.equal(physical(a,model()).pass,true);assert.deepEqual(a,before);
 const defaults=labels(model());delete defaults.analysis_control;assert.equal(physical(defaults,model()).pass,true);
});
test('wrong strength declaration, stiffness, loads, unknown extensions and active controls stay visible',()=>{
 for(const mutate of [m=>m.materials[0].fy=345,m=>m.materials[0].E*=.9,m=>m.sections[0].properties.A*=.9,
  m=>{const load=m.load_cases[0].loads[0],key=Object.keys(load).find(k=>['fx','fy','fz','wx','wy','wz'].includes(k)&&load[k]);load[key]*=1.1;},
  m=>m.sections[0].extra.spring=1,m=>m.analysis_control.structure_importance_factor=1.1,
  m=>m.analysis_control.p_delta=true]){
  const a=labels(model());mutate(a);assert.equal(physical(a,model()).pass,false);
 }
});
test('normalization cannot apply to commercial, dynamic or implicit-property execution',()=>{
 const m=labels(model());assert.deepEqual(elasticLabels(m,{engine:'PKPM'}),m);assert.deepEqual(elasticLabels(m,{analysis:'modal'}),m);
 delete m.sections[0].properties.J;assert.deepEqual(elasticLabels(m),m);
});
test('issued concrete design strength is an inert elastic declaration',()=>{
 const b=model();b.materials[0].E=30000;b.materials[0].nu=.2;
 const a=structuredClone(b);a.materials[0].fc=14.3;assert.equal(physical(a,b).pass,true);
 a.materials[0].fc=20;assert.equal(physical(a,b).pass,false);
});
test('closed planar PWL can be lifted without dropping transverse loads or rotations',()=>{
 const b=model();b.coordinate_system.dimension='2d';b.coordinate_system.plane='xz';
 for(const n of b.nodes)for(const i of [1,3,5])n.restraints[i]=true;
 b.elements[0].rotation_angle=90;b.sections[0].properties.Iy*=2;
 b.load_cases[0].loads.push({type:'distributed',element:b.elements[0].id,distribution:'piecewise_linear',reference_frame:'global',points:[{position:0,wz:-1},{position:1,wz:-2}]});
 const a=require('../challenge/physical-view-v3.cjs').liftPlanar(b);assert.equal(physical(a,b).pass,true);
 const transverse=structuredClone(a);transverse.load_cases[0].loads.at(-1).points[0].wy=1;assert.equal(physical(transverse,b).pass,false);
 a.elements[0].rotation_angle=0;assert.equal(physical(a,b).pass,false);
});
test('known project records are inert only in the explicit linear OpenSees path',()=>{
 const a=model();a.project={name:'project',code_standard:'GB 55001-2021',design_life:50,importance_class:'II',extra:{sourceId:'source',integration:'one-way',role:'upper'}};
 const before=structuredClone(a);assert.equal(physical(a,model()).pass,true);assert.deepEqual(a,before);
 a.project.extra.spring=1;assert.equal(physical(a,model()).pass,false);
 assert.deepEqual(elasticLabels(before,{engine:'PKPM'}),before);
 const stiffness=structuredClone(before);stiffness.materials[0].E*=.9;assert.equal(physical(stiffness,model()).pass,false);
});
test('redundant local axis labels must equal the actual rotated member axis',()=>{
 const b=model();b.sections[0].properties.Iy*=2;
 const a=structuredClone(b);a.elements[0].extra={local_axis_2:[0,1,0]};assert.equal(physical(a,b).pass,true);
 const before=structuredClone(a);a.elements[0].extra.local_axis_2=[0,0,1];assert.equal(physical(a,b).pass,false);
 a.elements[0].rotation_angle=90;assert.equal(physical(a,b).pass,false);
 before.elements[0].extra.unknown=1;assert.equal(physical(before,b).pass,false);
});
test('issued per-element grades do not override explicit elastic properties',()=>{
 for(const [key,value,E,nu]of [['steel_grade','Q235',206000,.3],['concrete_grade','C30',30000,.2]]){
  const b=model();Object.assign(b.materials[0],{E,nu});const a=structuredClone(b);a.elements[0][key]=value;
  assert.equal(physical(a,b).pass,true);a.elements[0][key]='other';assert.equal(physical(a,b).pass,false);
  a.elements[0][key]=value;a.materials[0].E*=.9;assert.equal(physical(a,b).pass,false);
 }
});
