'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {physical}=require('./physical-v36.cjs');
const fixture=()=>{
 const m=structuredClone(require('./test-support-v32.cjs').example().ref.model);
 m.analysis_control={self_weight:false,p_delta:false,rigid_floor:false,rigid_offsets:false,construction_stage:false};return m;
};
test('engineering precision accepts millimetre geometry and 0.1 percent section/load data',()=>{
 const b=fixture();
 for(const mutate of [m=>{m.nodes[0].x+=.0005;},m=>{m.sections[0].properties.Iy*=1.0008;},m=>{
  for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','wx','wy','wz'])if(l[k])l[k]*=1.0008;
 }]){const a=structuredClone(b);mutate(a);assert.equal(physical(a,b,{humanReading:true}).pass,true);}
});
test('engineering precision rejects wrong supports, dimensions, sections and action coefficients',()=>{
 const b=fixture();
 for(const mutate of [m=>{m.nodes[0].x+=.002;},m=>{m.nodes[0].restraints[0]=!m.nodes[0].restraints[0];},
  m=>{m.sections[0].properties.Iy*=1.002;},m=>{for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','wx','wy','wz'])if(l[k])l[k]*=1.002;}
 ]){const a=structuredClone(b);mutate(a);assert.equal(physical(a,b,{humanReading:true}).pass,false);}
});
test('coarsening accepts continuous uniform-loaded beams but preserves point loads and hinges',()=>{
 const {coarsen}=require('./human-geometry-v36.cjs');
 const coarse=fixture();coarse.coordinate_system={...coarse.coordinate_system,dimension:'2d',plane:'xz'};
 coarse.nodes=coarse.nodes.slice(0,2);coarse.nodes[0].x=0;coarse.nodes[0].y=0;coarse.nodes[0].z=0;
 coarse.nodes[1].x=6;coarse.nodes[1].y=0;coarse.nodes[1].z=0;
 coarse.nodes[0].restraints=[true,true,true,true,true,true];coarse.nodes[1].restraints=[false,true,true,true,false,true];
 coarse.elements=[{...coarse.elements[0],id:'long',nodes:coarse.nodes.map(n=>n.id),type:'beam'}];
 coarse.load_cases=[{id:'D',type:'dead',loads:[{id:'q',type:'distributed',element:'long',wz:-10}]}];coarse.load_combinations=[];
 const split=structuredClone(coarse),a=coarse.nodes[0].id,b=coarse.nodes[1].id;
 split.nodes.push({id:'mid',x:3,y:0,z:0,restraints:[false,true,false,true,false,true]});
 split.elements=[{...split.elements[0],id:'left',nodes:[a,'mid']},{...split.elements[0],id:'right',nodes:['mid',b]}];
 split.load_cases[0].loads=[{id:'ql',type:'distributed',element:'left',wz:-10},{id:'qr',type:'distributed',element:'right',wz:-10}];
 const representation=coarsen(split,coarse);assert.equal(representation.changed,true);
 const match=physical(coarse,representation.model,{humanReading:true});assert.equal(match.pass,true,JSON.stringify(match));
 assert.equal(representation.members.right.offset,3);assert.equal(representation.virtualNodes.mid.positionM,3);
 for(const mutate of [m=>m.nodes.at(-1).restraints[2]=true,m=>m.load_cases[0].loads.push({type:'nodal',node:'mid',fz:-1}),m=>m.elements[1].releases={i_ry:true}]){
  const broken=structuredClone(split);mutate(broken);assert.equal(coarsen(broken,coarse).changed,false);
  assert.equal(physical(coarse,coarsen(broken,coarse).model,{humanReading:true}).pass,false);
 }
});
