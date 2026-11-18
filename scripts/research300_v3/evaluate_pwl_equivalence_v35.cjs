'use strict';
// Opt-in post-capture review. Frozen evaluators and protected evidence stay intact.
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module'),assert=require('node:assert/strict');
const planar=require('../challenge/physical-view-v3.cjs');
function closedPwlPlanar(model){
 const view=structuredClone(model);
 for(const c of view.load_cases||[])for(const load of c.loads||[])if(load.points!==undefined){
  if(load.type!=='distributed'||load.distribution!=='piecewise_linear'||!Array.isArray(load.points)||load.points.length<2)return false;
  if(!load.points.every(p=>Object.keys(p).every(k=>['position','wx','wy','wz'].includes(k))
   &&Number.isFinite(p.position)&&p.position>=0&&p.position<=1
   &&['wx','wy','wz'].every(k=>p[k]===undefined||Number.isFinite(p[k]))&&(p.wy??0)===0))return false;
  if(load.points.some((p,i)=>i&&p.position<=load.points[i-1].position))return false;
  delete load.points;
 }
 return planar.closedPlanarDomain(view);
}
function physical(actual,expected,options){
 actual=defaults(actual,options);expected=defaults(expected,options);
 if(options.engine==='OpenSees'&&actual.coordinate_system.dimension!==expected.coordinate_system.dimension
  &&closedPwlPlanar(actual)&&closedPwlPlanar(expected)){
  actual=planar.liftPlanar(actual);expected=planar.liftPlanar(expected);
 }
 return require('./physical-v34.cjs').physical(actual,expected,options);
}
function defaults(model,options){
 const m=structuredClone(model);
 if(m.load_combinations===undefined)m.load_combinations=[];
 // 'kind' classifies permanence, whereas 'type' identifies the action.
 for(const c of m.load_cases||[])if(c.type==='wind'&&c.kind==='variable')delete c.kind;
 if(['PKPM','YJK'].includes(options.engine)){
  for(const mat of m.materials||[]){const grade=mat.grade||mat.name;
   if(/^Q\d+[A-E]?$/.test(grade||'')&&mat.fy===Number(grade.match(/\d+/)[0]))delete mat.fy;
  }
  for(const el of m.elements||[]){const mat=m.materials?.find(v=>v.id===el.material),grade=mat?.grade||mat?.name;
   if(el.steel_grade===grade)delete el.steel_grade;
  }
  if(options.analysis==='static'&&m.structure_system?.type==='frame')for(const k of ['direction_x_system','direction_y_system'])
   if(m.structure_system[k]==='moment frame')delete m.structure_system[k];
 }
 if(options.engine==='OpenSees'){
  // The pinned 2D XZ builder reads only ux, uz and ry. Preserve all active
  // flags; spatial models never receive this projection.
  if(m.coordinate_system?.dimension==='2d'&&m.coordinate_system.plane==='xz')for(const n of m.nodes||[])
   if(n.restraints?.length===6&&n.restraints.every(v=>typeof v==='boolean'))for(const i of [1,3,5])n.restraints[i]=true;
  for(const s of m.sections||[])if(s.shape?.B&&s.shape?.H){
   for(const [legacy,canonical]of [['width','B'],['height','H']])if(s[legacy]===s.shape[canonical])delete s[legacy];
  }
  if(m.structure_system&&Object.keys(m.structure_system).every(k=>k==='type')
   &&['frame','braced-frame','truss','shear-wall','frame-shear-wall'].includes(m.structure_system.type))delete m.structure_system;
  if(options.analysis==='static'&&['nodal','member-density','floor-seismic'].includes(m.analysis_control?.mass_source))delete m.analysis_control.mass_source;
  for(const el of m.elements||[])for(const end of ['i','j'])if(el.releases?.[end]){
   for(const key of ['ux','uy','uz','rx','ry','rz'])if(el.releases[end][key]===false)delete el.releases[end][key];
  }
 }
 if(['PKPM','YJK'].includes(options.engine)){
  const c=m.analysis_control||={};for(const k of ['rigid_offsets','construction_stage'])if(c[k]===undefined)c[k]=false;
  if(options.engine==='YJK'&&options.analysis==='static'&&['nodal','member-density','floor-seismic'].includes(c.mass_source))delete c.mass_source;
  // An explicit natural-floor label at its exact top equals native inference.
  // Sloping/offset nodes and inconsistent labels remain fully checked.
  for(const n of m.nodes||[]){const s=m.stories?.find(s=>s.id===n.story);
   if(s&&Number.isFinite(s.elevation)&&Number.isFinite(s.height)&&n.z===s.elevation+s.height)delete n.story;
  }
 }
 return m;
}
function modalView(model,ref){
 const allowed=new Set(['period','frequency','effectiveMass']);
 if(ref.kind!=='modal'||ref.engine!=='OpenSees'||ref.parameters?.analysisType!=='modal'
  ||!ref.massRule||!ref.requests?.length||!ref.requests.every(q=>q.path?.length===3&&q.path[0]==='modes'&&allowed.has(q.path[2]))
  ||model.analysis_control?.mass_source!=='nodal'
  ||!['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>(model.analysis_control?.[k]??false)===false))return model;
 const view=structuredClone(model);
 // Scalar translational inertia on six fixed DOFs cannot enter free modal K/M.
 // Native totalMass/participation-ratio bookkeeping is NOT rewritten or qualified.
 for(const n of view.nodes)if(n.restraints?.length===6&&n.restraints.every(v=>v===true)&&Number.isFinite(n.mass)&&n.mass>=0)delete n.mass;
 return view;
}
// Export helpers before compilation, since the compiled evaluator calls them later.
module.exports={physical,modalView,closedPwlPlanar,defaults};
function compile(revision){
 let source=fs.readFileSync(path.join(__dirname,'evaluate-'+revision+'.cjs'),'utf8');
 const replace=(before,after)=>{assert.equal(source.split(before).length,2);source=source.replace(before,after);};
 replace("require('./physical-v34.cjs').physical(","require('./evaluate_pwl_equivalence_v35.cjs').physical(");
 replace("physical(dynamicPhysicalView(job.state.model),dynamicPhysicalView(ref.model),'dynamic'",
  "physical(dynamicPhysicalView(require('./evaluate_pwl_equivalence_v35.cjs').modalView(job.state.model,ref)),dynamicPhysicalView(require('./evaluate_pwl_equivalence_v35.cjs').modalView(ref.model,ref)),'dynamic'");
 if(revision==='v35')replace("require('./evaluate-v34.cjs').evaluate(","require('./evaluate_pwl_equivalence_v35.cjs').legacy.evaluate(");
 const compiled=new Module(path.join(__dirname,'evaluate-pwl-equivalence-'+revision+'-compiled.cjs'),module);
 compiled.filename=compiled.id;compiled.paths=module.paths;compiled._compile(source,compiled.filename);return compiled.exports;
}
module.exports.legacy=compile('v34');
Object.assign(module.exports,compile('v35'),{physical,modalView,closedPwlPlanar,defaults});
