'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {commercialStaticView:view}=require('../research300_v3/commercial-input-view-v37.cjs'),physical=require('../research300_v3/physical-v37.cjs').physical;
const model=()=>{const m=require('../research300_v3/test-support-v32.cjs').example().ref.model;m.metadata={humanReading:true};return m;};
test('pinned omitted commercial controls equal explicit off, preserving true controls',()=>{
 const b=model(),a=structuredClone(b);a.analysis_control={};
 assert.equal(physical(a,b,{engine:'YJK',analysis:'static',humanReading:true}).pass,true);
 a.analysis_control.rigid_offsets=true;
 assert.equal(physical(a,b,{engine:'YJK',analysis:'static',humanReading:true}).pass,false);
 assert.equal(view(a,b).analysis_control.rigid_offsets,true);
});
test('explicit false story diaphragms resolve off, true story declarations remain',()=>{
 const b=model();b.stories=[{id:'S',height:3,elevation:0,rigid_diaphragm:false}];
 const a=structuredClone(b);delete a.analysis_control.rigid_floor;
 assert.equal(view(a,b).analysis_control.rigid_floor,false);
 a.stories[0].rigid_diaphragm=true;
 assert.equal(view(a,b).analysis_control.rigid_floor,undefined);
});
test('canonical grade strengths are documentary under matched explicit elasticity',()=>{
 const b=model();b.materials[0].grade='Q355';b.materials[0].E=206000;b.materials[0].nu=.3;
 const a=structuredClone(b);a.materials[0].fy=355;
 assert.equal(view(a,b).materials[0].fy,undefined);
 a.materials[0].fy=235;assert.equal(view(a,b).materials[0].fy,235);
 a.materials[0].fy=355;a.materials[0].E=205000;assert.equal(view(a,b).materials[0].fy,355);
});
test('rectangle default shear and millimetre notes require matching elastic section',()=>{
 const b=model(),s=b.sections[0];s.shape={kind:'rectangular',B:100,H:200};
 const a=structuredClone(b),as=a.sections[0];delete as.shape;as.type='custom';as.width=100;as.height=200;
 as.properties.Asy=Number((5*as.properties.A/6).toPrecision(10));as.properties.Asz=as.properties.Asy;
 const v=view(a,b).sections[0];assert.equal(v.width,undefined);assert.equal(v.properties.Asy,undefined);
 as.properties.Asy*=1.01;assert.equal(view(a,b).sections[0].properties.Asy,as.properties.Asy);
 as.properties.J*=1.01;assert.equal(view(a,b).sections[0].width,100);
});
test('required static evidence may be accompanied by a verified auxiliary selection',()=>{
 const ev=require('../research300_v3/evaluate-v37.cjs');
 const x=require('../research300_v3/test-support-v32.cjs').example();x.ref.engineeringPrecision=true;x.ref.model.metadata={humanReading:true};
 for(const j of x.jobs){j.state.model.metadata={humanReading:true};for(const r of Object.values(j.state.analysisResult.results))r.data.meta={execution:{executed:true,analysisReturnCode:0,constitutiveModel:'linear-elastic',solverConfiguration:{algorithm:'Linear',analysis:'Static'}}};}
 const j=structuredClone(x.jobs[0]);j.jobId='a'.repeat(32);j.state.model.load_cases[0].loads[0].fz*=2;
 for(const r of Object.values(j.state.analysisResult.results))r.data.displacements.B.uz*=2;
 x.jobs.push(j);x.answer.jobIds.push(j.jobId);
 assert.equal(ev.evaluate(x.ref,x.answer,x.jobs,x.answer.jobIds).passed,true);
 assert.equal(ev.evaluate(x.ref,x.answer,[j],[j.jobId]).passed,false);
});
test('analysis principal-property interchange preserves global tensor and issued axes',()=>{
 const {canonicalSectionAxes}=require('../research300_v3/human-section-axes-v37.cjs'),{axesFor}=require('../../lib/physical-model-fidelity.cjs');
 const b=model();b.coordinate_system.dimension='3d';delete b.coordinate_system.plane;b.elements=b.elements.filter(e=>['beam','column'].includes(e.type));
 const s=b.sections[0];s.properties={A:.02,Iy:2e-5,Iz:8e-5,J:1e-5};s.shape={kind:'rectangular',B:200,H:100};
 const a=canonicalSectionAxes(b);assert.equal(a.changed,true);
 for(const e of b.elements.filter(e=>e.section===s.id)){
  const ea=a.model.elements.find(t=>t.id===e.id),x=axesFor(b,e),y=axesFor(a.model,ea),p=s.properties,q=a.model.sections[0].properties;
  for(let i=0;i<3;i++)for(let j=0;j<3;j++)assert.ok(Math.abs(p.Iy*x[1][i]*x[1][j]+p.Iz*x[2][i]*x[2][j]-q.Iy*y[1][i]*y[1][j]-q.Iz*y[2][i]*y[2][j])<1e-16);
 }
 const r=physical(a.model,b,{humanReading:true,sectionAxisEquivalence:true});assert.equal(r.pass,true);
 for(const e of b.elements)assert.deepEqual(r.diagnostics.physicalAxes[e.id],axesFor(b,e));
 a.model.sections[0].properties.Iy*=1.01;assert.equal(physical(a.model,b,{humanReading:true,sectionAxisEquivalence:true}).pass,false);
 const local=structuredClone(b);local.load_cases[0].loads[0].reference_frame='element-local';assert.equal(canonicalSectionAxes(local).changed,false);
});
test('consistent underscore inertia annotations preserve the same canonical property',()=>{
 const {mechanicalView}=require('../research300_v3/human-input-view-v37.cjs'),b=model(),a=structuredClone(b);
 for(const [key,canonical]of [['I_strong','Iy'],['I_weak','Iz'],['I_y','Iy'],['I_z','Iz']])a.sections[0].properties[key]=b.sections[0].properties[canonical];
 const v=mechanicalView(a,b);for(const k of ['I_strong','I_weak','I_y','I_z'])assert.equal(v.sections[0].properties[k],undefined);
 a.sections[0].properties.I_y*=1.01;assert.equal(mechanicalView(a,b).sections[0].properties.I_y,a.sections[0].properties.I_y);
});
test('uncoupled XZ support motion permits equivalent dimensional representation',()=>{
 const {uncoupled}=require('../research300_v3/human-planar-v37.cjs');
 const b=model();b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 b.nodes.forEach(n=>{n.y=0;n.restraints||=Array(6).fill(false);for(const i of [1,3,5])n.restraints[i]=true;});
 b.load_cases[0].loads=[{type:'displacement',node:b.nodes[0].id,uz:-.006}];
 const a=structuredClone(b);a.coordinate_system={...a.coordinate_system,dimension:'3d',plane:null};
 assert.equal(uncoupled(a),true);assert.equal(physical(a,b,{humanReading:true}).pass,true);
 a.load_cases[0].loads[0].uy=.001;assert.equal(uncoupled(a),false);assert.equal(physical(a,b,{humanReading:true}).pass,false);
});
