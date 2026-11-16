'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {example}=require('./test-support-v32.cjs');
const {physical}=require('./physical-v34.cjs');
const {liftPlanar}=require('../challenge/physical-view-v3.cjs');
function model(){const m=structuredClone(example().ref.model);for(const s of m.sections){s.properties={A:.02,Iy:.0001,Iz:.0002,J:.00003};}return m;}
function pair(change,options={}){const b=model(),a=structuredClone(b);change(a,b);return physical(a,b,options);}
const pass=(change,options)=>assert.equal(pair(change,options).pass,true,JSON.stringify(pair(change,options).failures));
const fail=(change,options)=>assert.equal(pair(change,options).pass,false);
test('PKPM general/custom numeric-section aliases preserve properties and geometry boundaries',()=>{
 const b=model();for(const s of b.sections){s.type='general';delete s.shape;}
 const a=structuredClone(b);for(const s of a.sections)s.type='custom';
 const compare=x=>physical(x,b,{engine:'PKPM'}).pass;
 assert.equal(compare(a),true);
 for(const key of ['A','Iy','Iz','J']){const wrong=structuredClone(a);wrong.sections[0].properties[key]*=1.01;assert.equal(compare(wrong),false);}
 const shear=structuredClone(a);shear.sections[0].properties.Asy=.1;assert.equal(compare(shear),false);
 const shape=structuredClone(a);shape.sections[0].shape={kind:'rectangular',B:200,H:400};assert.equal(compare(shape),false);
 const unknown=structuredClone(a);unknown.sections[0].type='unknown-numeric';assert.equal(compare(unknown),false);
 unknown.sections[0].type='__pkpm_numeric__';assert.equal(compare(unknown),false);
 pass(x=>{for(const s of x.sections)s.type='__pkpm_numeric__';});
});
test('labels are immaterial; E/nu and explicit inconsistent G are physical',()=>{
 pass(a=>{for(const r of [...a.materials,...a.sections]){r.name='different';r.purpose='other';delete r.type;}});
 for(const k of ['E','nu'])fail(a=>{a.materials[0][k]*=1.1;});
 fail(a=>{a.materials[0].G=1;});
 fail((a,b)=>{a.materials[0].G=b.materials[0].G=1;});
});
test('G derives from E/nu, properties and both supplied dimensions remain strict',()=>{
 pass(a=>{delete a.materials[0].G;for(const s of a.sections)s.type='rectangular';});
 for(const k of ['A','Iy','Iz','J'])fail(a=>{a.sections[0].properties[k]*=1.1;});
 fail((a,b)=>{a.sections[0].shape={kind:'rectangular',B:400,H:200};b.sections[0].shape={kind:'rectangular',B:200,H:400};});
});
test('schema defaults, empty extra, zero mass; active controls stay strict',()=>{
 pass(a=>{for(const k of ['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'])delete a.analysis_control[k];});
 pass(a=>{a.analysis_control.consideration_torsion=true;a.analysis_control.design_params={};a.extra={};a.nodes[0].mass=0;});
 for(const k of ['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'])fail(a=>{a.analysis_control[k]=true;});
 fail(a=>{a.analysis_control.design_params={pkpm:{satwe_indices:{30:4}}};},{engine:'PKPM'});
 pass(a=>{a.analysis_control.consideration_torsion=false;a.analysis_control.design_params={unused:{setting:4}};});
 fail(a=>{a.analysis_control.consideration_torsion=false;},{engine:'PKPM'});
});
test('density activation depends on engine and mass source',()=>{
 pass(a=>{delete a.materials[0].rho;});
 fail((a,b)=>{a.analysis_control.self_weight=b.analysis_control.self_weight=true;a.materials[0].rho*=1.1;});
 fail(a=>{a.materials[0].rho*=1.1;},{engine:'PKPM'});
 fail((a,b)=>{a.analysis_control.mass_source=b.analysis_control.mass_source='density';a.materials[0].rho*=1.1;},{analysis:'dynamic'});
 fail((a,b)=>{a.materials[0].category='concrete';b.materials[0].category='steel';},{engine:'YJK'});
});
test('modal duplicate must agree with effective requested parameters',()=>{
 pass(a=>{a.analysis_control.modal_count=2;},{analysis:'dynamic',parameters:{numModes:2}});
 fail(a=>{a.analysis_control.modal_count=3;},{analysis:'dynamic',parameters:{numModes:2}});
 fail(a=>{a.nodes[0].mass=1;},{analysis:'dynamic',parameters:{numModes:2}});
});
test('closed planar lift and inert grouping; supports, offsets and releases stay strict',()=>{
 pass((a,b)=>{Object.assign(a,liftPlanar(b));});
 pass(a=>{a.stories=[{id:'s',height:3,elevation:0,rigid_diaphragm:false}];for(const n of a.nodes)n.story='s';});
 fail(a=>{a.nodes[0].x+=.001;});
 fail(a=>{a.nodes[0].restraints[0]=!a.nodes[0].restraints[0];});
 fail(a=>{a.elements[0].offsets={i_x:.1};});
 fail(a=>{a.elements[0].releases={i_ry:true};});
});
test('canonical numeric fields survive unit labels; loads, positions, factors stay strict',()=>{
 pass(a=>{a.unit_system='kN-m';});
 fail(a=>{a.nodes[1].x*=1000;a.unit_system='N-mm';});
 fail(a=>{a.load_cases[0].loads[0].fz*=1.1;});
 fail(a=>{a.load_cases[0].loads[0].node=a.nodes[0].id;});
 fail((a,b)=>{for(const m of [a,b])m.load_combinations=[{id:'C',factors:{D:1}}];a.load_combinations[0].factors.D=1.1;});
});

test('IDs may be consistently renamed, while connectivity remains bound',()=>{
 pass(a=>{
  for(const n of a.nodes){const old=n.id;n.id='renamed-'+old;for(const e of a.elements)e.nodes=e.nodes.map(id=>id===old?n.id:id);for(const c of a.load_cases)for(const l of c.loads)if(l.node===old)l.node=n.id;}
  for(const r of a.materials){const old=r.id;r.id='renamed-'+old;for(const e of a.elements)if(e.material===old)e.material=r.id;}
  for(const r of a.sections){const old=r.id;r.id='renamed-'+old;for(const e of a.elements)if(e.section===old)e.section=r.id;}
 });
 fail(a=>{a.elements[0].nodes[1]=a.elements[0].nodes[0];});
});

test('nontrivial planar lift and inverse keep axes; a free out-of-plane DOF is rejected',()=>{
 const b=model();b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 for(const n of b.nodes)for(const i of [1,3,5])n.restraints[i]=true;
 const a=liftPlanar(b);assert.notEqual(a.coordinate_system.dimension,b.coordinate_system.dimension);
 assert.equal(physical(a,b).pass,true);assert.equal(physical(b,a).pass,true);
 a.nodes[1].restraints[1]=false;assert.equal(physical(a,b).pass,false);
});
test('planar mesh restraints are implicit only in inactive DOFs, with no added inertia',()=>{
 const b=model();b.coordinate_system={...b.coordinate_system,dimension:'2d',plane:'xz'};
 for(const n of b.nodes)for(const i of [1,3,5])n.restraints[i]=true;
 const a=structuredClone(b);a.nodes.push({id:'mesh',x:1,y:0,z:0,restraints:[false,true,false,true,false,true]});
 a.elements=[{...a.elements[0],id:'left',nodes:['A','mesh']},{...a.elements[0],id:'right',nodes:['mesh','B']}];
 assert.equal(physical(a,b).pass,true);
 a.nodes[2].restraints[0]=true;assert.equal(physical(a,b).pass,false);
 a.nodes[2].restraints[0]=false;a.nodes[2].mass=1;assert.equal(physical(a,b).pass,false);
});

test('textual extension notes are labels; numeric overrides remain physical',()=>{
 pass(a=>{a.materials[0].extra={densityNote:'authored annotation',rhoPurpose:'explanatory label'};},{engine:'YJK'});
 fail(a=>{a.materials[0].extra={densityOverride:1};},{engine:'YJK'});
 pass(a=>{a.load_cases[0].kind='permanent';},{engine:'PKPM'});
 fail(a=>{a.load_cases[0].kind='variable';},{engine:'PKPM'});
});

test('validated planar audit annotations cannot hide a changed numerical property',()=>{
 const change=(a,b)=>{
  for(const m of [a,b]){m.coordinate_system={...m.coordinate_system,dimension:'2d',plane:'xz'};for(const n of m.nodes)for(const i of [1,3,5])n.restraints[i]=true;m.sections[0].shape={kind:'rectangular',B:200,H:400};}
  a.sections[0].extra={derived_properties:{method:'section-geometry-v1',fields:['A','Iy','Iz','J'],shape:structuredClone(a.sections[0].shape)}};
 };
 pass(change);fail((a,b)=>{change(a,b);a.sections[0].properties.Iy*=1.1;});
 pass(a=>{delete a.unit_system;});
});
