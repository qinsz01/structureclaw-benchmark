// Retarget the immutable human v3.6 regression suite to the copied v3.7 scorer.
'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {physical}=require('../research300_v3/physical-v37.cjs');
const fixture=()=>{
 const m=structuredClone(require('../research300_v3/test-support-v32.cjs').example().ref.model);
 m.analysis_control={self_weight:false,p_delta:false,rigid_floor:false,rigid_offsets:false,construction_stage:false};return m;
};
test('human notes accept structured checks, and action detection distinguishes explicit zero loads',()=>{
 const {notePresent,carriesAction}=require('../research300_v3/human-evaluate-v37.cjs');
 for(const n of ['governing wind',{checks:{stability:.98},governing:'ULS'},[{shear:0}]])assert.equal(notePresent(n),true);
 for(const n of ['',{},[],{checks:[]},null,1])assert.equal(notePresent(n),false);
 assert.equal(carriesAction({type:'distributed',wz:0,points:[{position:1,wz:0}]}),false);
 assert.equal(carriesAction({type:'distributed',points:[{position:0,wz:0},{position:1,wz:-.01}]}),true);
});
test('human documentary fields do not change a linear model; stiffness remains strict',()=>{
 const b=fixture(),a=structuredClone(b);
 a.project={name:'Issued design',extra:{safety_grade:'II'}};a.wind={extra:{screen_area:6}};
 a.site_seismic={intensity:7};a.structure_system={type:'frame'};
 for(const e of a.elements){e.extra={physical_member:'KL1',effective_length_factor:1};e.seismic_grade='third';}
 for(const n of a.nodes)n.extra={drawing_note:'grid intersection'};
 const before=structuredClone(a);assert.equal(physical(a,b,{humanReading:true}).pass,true);
 assert.deepEqual(a,before,'Comparison must not rewrite the original model');
 a.materials[0].E*=.9;if(a.materials[0].G)a.materials[0].G*=.9;
 assert.equal(physical(a,b,{humanReading:true}).pass,false);
});
test('correct optional section moduli are equivalent; wrong table values remain strict',()=>{
 const b=fixture();b.sections[0].shape={kind:'H',H:200,B:100,tw:6,tf:10};
 const a=structuredClone(b),p=a.sections[0].properties;
 p.Wx=2*p.Iy/.2;p.Wz=2*p.Iz/.1;
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 p.Wx*=1.0008;assert.equal(physical(a,b,{humanReading:true}).pass,true);
 p.Wx=2*p.Iy/.2*1.002;assert.equal(physical(a,b,{humanReading:true}).pass,false);
});
test('documentary material and element design records do not change the elastic operator',()=>{
 const b=fixture(),a=structuredClone(b);
 for(const m of a.materials)m.design={fc:14.3,basis:'Post-processing record'};
 for(const e of a.elements)e.design={l0:1500,deflectionLimitN:400};
 const original=structuredClone(a);
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 assert.deepEqual(a,original,'Comparison must retain submitted records');
 assert.equal(physical(a,b).pass,false,'Legacy comparison stays unchanged');
 for(const mutate of [m=>{m.materials[0].E*=.8;if(m.materials[0].G)m.materials[0].G*=.8;},m=>{m.nodes[0].restraints[0]=!m.nodes[0].restraints[0];},m=>{m.sections[0].properties.Iy*=1.02;}]){
  const wrong=structuredClone(a);mutate(wrong);assert.equal(physical(wrong,b,{humanReading:true}).pass,false);
 }
});
test('redundant web thickness must agree with the issued shape in metres',()=>{
 const b=fixture();b.sections[0].shape={kind:'H',H:200,B:100,tw:6,tf:10};
 const a=structuredClone(b);a.sections[0].properties.tw=.006;
 const original=structuredClone(a);
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 assert.deepEqual(a,original,'Submitted properties remain unchanged');
 assert.equal(physical(a,b).pass,false,'Legacy comparison stays unchanged');
 a.sections[0].properties.tw*=1.0008;
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 for(const tw of [.006*1.002,6,0]){
  a.sections[0].properties.tw=tw;
  assert.equal(physical(a,b,{humanReading:true}).pass,false);
 }
 const wrong=structuredClone(original);wrong.sections[0].properties.A*=1.01;
 assert.equal(physical(wrong,b,{humanReading:true}).pass,false);
});
test('axial-bar rotational gauges are inactive, while translational supports stay strict',()=>{
 const b=fixture();for(const e of b.elements)e.type='truss';const a=structuredClone(b);
 for(const n of a.nodes){n.restraints||=Array(6).fill(false);for(const i of [3,4,5])n.restraints[i]=!n.restraints[i];}
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 a.nodes[0].restraints[0]=!b.nodes[0].restraints[0];
 assert.equal(physical(a,b,{humanReading:true}).pass,false);
});
test('uncoupled spatial beam mesh may leave out-of-plane coordinates free; coupling stays strict',()=>{
 const b=fixture();b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 for(const n of b.nodes){n.y=0;for(const i of [1,3,5])n.restraints[i]=true;}
 const a=require('../challenge/physical-view-v3.cjs').liftPlanar(b);
 a.metadata.frameDimension='3d';b.metadata={frameDimension:'2d'};
 for(const n of a.nodes)for(const i of [1,3,5])n.restraints[i]=false;
 assert.equal(physical(a,b,{humanReading:true}).pass,true);
 for(const mutate of [m=>m.load_cases[0].loads[0].fy=1,m=>m.elements[0].rotation_angle=30,
  m=>m.nodes[0].restraints[0]=false,m=>m.nodes[1].y=.01]){
  const bad=structuredClone(a);mutate(bad);assert.equal(physical(bad,b,{humanReading:true}).pass,false);
 }
});
test('engineering precision accepts millimetre geometry and 0.1 percent section/load data',()=>{
 const b=fixture();
 for(const mutate of [m=>{m.nodes[0].x+=.0005;},m=>{m.sections[0].properties.Iy*=1.0008;},m=>{
  for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','wx','wy','wz'])if(l[k])l[k]*=1.0008;
 }]){const a=structuredClone(b);mutate(a);assert.equal(physical(a,b,{humanReading:true}).pass,true);}
});
test('spatial planar columns may use the default reversed transverse axes',()=>{
 const b=fixture();b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 b.sections[0].properties.Iy=4e-5;b.sections[0].properties.Iz=1e-5;
 for(const n of b.nodes){n.y=0;for(const i of [1,3,5])n.restraints[i]=true;}
 b.nodes[0].x=0;b.nodes[0].z=0;b.nodes[1].x=0;b.nodes[1].z=3;
 b.elements=b.elements.slice(0,1);b.elements[0].nodes=[b.nodes[0].id,b.nodes[1].id];b.elements[0].type='column';
 b.load_cases=[{id:'D',type:'dead',loads:[{id:'horizontal',type:'nodal',node:b.nodes[1].id,fx:1}]}];b.load_combinations=[];
 for(const angle of [0,90,180]){
  const planar=structuredClone(b);planar.elements[0].rotation_angle=angle;
  const spatial=structuredClone(planar);spatial.coordinate_system={...spatial.coordinate_system,dimension:'3d',plane:null};
  if(spatial.metadata?.frameDimension)spatial.metadata.frameDimension='3d';
  delete spatial.metadata?.elementReferenceVectors;
  assert.equal(physical(spatial,planar,{humanReading:true}).pass,true);
  const coupled=structuredClone(spatial);coupled.elements[0].rotation_angle=angle+30;
  assert.equal(physical(coupled,planar,{humanReading:true}).pass,false);
  const loaded=structuredClone(spatial);loaded.load_cases[0].loads[0].fy=1;
  assert.equal(physical(loaded,planar,{humanReading:true}).pass,false);
 }
});
test('engineering precision rejects wrong supports, dimensions, sections and action coefficients',()=>{
 const b=fixture();
 for(const mutate of [m=>{m.nodes[0].x+=.002;},m=>{m.nodes[0].restraints[0]=!m.nodes[0].restraints[0];},
  m=>{m.sections[0].properties.Iy*=1.002;},m=>{for(const c of m.load_cases)for(const l of c.loads)for(const k of ['fx','fy','fz','wx','wy','wz'])if(l[k])l[k]*=1.002;}
 ]){const a=structuredClone(b);mutate(a);assert.equal(physical(a,b,{humanReading:true}).pass,false);}
});
test('coarsening preserves continuous beams, interior point actions, supports and hinges',()=>{
 const {coarsen}=require('../research300_v3/human-geometry-v37.cjs');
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
 assert.equal(physical(split,coarse,{humanReading:true}).pass,true,'Inactive flags on a refinement node are not supports');
 const representation=coarsen(split,coarse);assert.equal(representation.changed,true);
 const match=physical(coarse,representation.model,{humanReading:true});assert.equal(match.pass,true,JSON.stringify(match));
 assert.equal(representation.members.right.offset,3);assert.equal(representation.virtualNodes.mid.positionM,3);
 const loaded=structuredClone(split);loaded.load_cases[0].loads.push({id:'equipment',type:'nodal',node:'mid',fz:-1});
 const point=structuredClone(coarse);point.load_cases[0].loads.push({id:'equipment',type:'point',element:'long',position:3,fz:-1});
 const loadedView=coarsen(loaded,point);assert.equal(loadedView.changed,true);
 assert.equal(physical(point,loadedView.model,{humanReading:true}).pass,true);
 assert.equal(physical(coarse,loadedView.model,{humanReading:true}).pass,false,'A point action cannot disappear');
 const misplaced=structuredClone(point);misplaced.load_cases[0].loads.at(-1).position+=.01;
 assert.equal(physical(misplaced,loadedView.model,{humanReading:true}).pass,false);
 for(const mutate of [m=>m.nodes.at(-1).restraints[2]=true,m=>m.elements[1].releases={i_ry:true}]){
  const broken=structuredClone(split);mutate(broken);assert.equal(coarsen(broken,coarse).changed,false);
  assert.equal(physical(coarse,coarsen(broken,coarse).model,{humanReading:true}).pass,false);
 }
});
test('automatic self weight equals explicit beam and axial-bar gravity, without double counting',()=>{
 for(const type of ['beam','truss']){
  const auto=fixture();auto.coordinate_system={...auto.coordinate_system,dimension:'2d',plane:'xz'};
  auto.nodes=auto.nodes.slice(0,2);auto.nodes[0].x=0;auto.nodes[1].x=6;
  for(const n of auto.nodes){n.y=0;n.z=0;}
  const e={...auto.elements[0],type,nodes:auto.nodes.map(n=>n.id)};auto.elements=[e];
  auto.sections=auto.sections.filter(s=>s.id===e.section);auto.sections[0].properties.A=.01;
  auto.materials=auto.materials.filter(m=>m.id===e.material);auto.materials[0].rho=1000;
  auto.load_cases=[{id:'D',type:'dead',loads:[]},{id:'Q',type:'live',loads:[{id:'live',type:'nodal',node:auto.nodes[1].id,fx:1}]}];auto.load_combinations=[];
  auto.analysis_control.self_weight=true;auto.analysis_control.gravity_m_s2=10;
  const manual=structuredClone(auto);manual.analysis_control.self_weight=false;delete manual.analysis_control.gravity_m_s2;
  manual.load_cases[0].loads=type==='beam'?[{id:'gravity',type:'distributed',element:e.id,wz:-.1}]:auto.nodes.map(n=>({id:'gravity-'+n.id,type:'nodal',node:n.id,fz:-.3}));
  assert.equal(physical(auto,manual,{humanReading:true}).pass,true);
  assert.equal(physical(auto,manual).pass,false,'Legacy comparison is unchanged');
  for(const mutate of [m=>{m.load_cases[0].loads=structuredClone(manual.load_cases[0].loads);},m=>{m.analysis_control.self_weight_case_id='Q';},m=>{m.analysis_control.gravity_direction='z';}]){
   const wrong=structuredClone(auto);mutate(wrong);assert.equal(physical(wrong,manual,{humanReading:true}).pass,false);
  }
 }
});
