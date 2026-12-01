'use strict';
// Disposable views for the pinned, explicit-load, linear OpenSees path only.
// Native requests, results and the independent Q235 resistance checks persist.
const previous=require("./physical-v34.cjs");
const {closedPlanarDomain,liftPlanar}=require("../challenge/physical-view-v3.cjs");
const {axesFor}=require("../../lib/physical-model-fidelity.cjs");
function elasticLabels(original,{engine='OpenSees',analysis='static'}={}){
 const m=structuredClone(original),c=m.analysis_control||{};
 if(engine!=='OpenSees'||analysis!=='static'||
  !['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(c[k]))||
  !m.materials.every(s=>Number.isFinite(s.E)&&Number.isFinite(s.nu))||
  !m.sections.every(s=>['A','Iy','Iz','J'].every(k=>Number.isFinite(s.properties?.[k]))))return m;
 if(m.project&&typeof m.project==='object'&&!Array.isArray(m.project)){
  for(const key of ['name','code_standard','importance_class'])if(typeof m.project[key]==='string'||m.project[key]===null)delete m.project[key];
  if(Number.isInteger(m.project.design_life)&&m.project.design_life>0)delete m.project.design_life;
  if(m.project.extra&&typeof m.project.extra==='object'&&!Array.isArray(m.project.extra)){
   for(const key of ['sourceId','integration','role'])if(typeof m.project.extra[key]==='string')delete m.project.extra[key];
   if(!Object.keys(m.project.extra).length)delete m.project.extra;
  }
  if(!Object.keys(m.project).length)delete m.project;
 }
 for(const element of m.elements){
  const material=m.materials.find(s=>s.id===element.material);
  if(element.steel_grade==='Q235'&&material?.E===206000&&material?.nu===.3)delete element.steel_grade;
  if(element.concrete_grade==='C30'&&material?.E===30000&&material?.nu===.2)delete element.concrete_grade;
  const axis=element.extra?.local_axis_2;
  if(Array.isArray(axis)&&axis.length===3&&axis.every(Number.isFinite)&&
   axis.every((v,i)=>Math.abs(v-axesFor(m,element)[1][i])<=1e-12))delete element.extra.local_axis_2;
 }
 for(const material of m.materials)if(material.fy===235&&material.E===206000&&material.nu===.3)delete material.fy;
 for(const material of m.materials)if(material.fc===14.3&&material.E===30000&&material.nu===.2)delete material.fc;
 if(c.structure_importance_factor===1)delete c.structure_importance_factor;
 for(const s of m.sections)for(const key of ['designGroup','nominalSection','catalogueOption'])
  if(typeof s.extra?.[key]==='string')delete s.extra[key];
 if(m.wind&&Object.keys(m.wind).every(k=>['basic_pressure','terrain_roughness','shape_factor','height_variation_factor'].includes(k)))delete m.wind;
 if(m.structure_system&&Object.keys(m.structure_system).every(k=>['type','seismic_grade'].includes(k))&&m.structure_system.type==='frame')delete m.structure_system;
 return m;
}
function planarPwl(model){
 const probe=structuredClone(model);
 probe.analysis_control||={};for(const k of ['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'])if(probe.analysis_control[k]==null)probe.analysis_control[k]=false;
 for(const c of probe.load_cases||[])for(const load of c.loads||[])if(load.points!==undefined){
  if(load.distribution!=='piecewise_linear'||!Array.isArray(load.points)||!load.points.length||
   !load.points.every(p=>Object.keys(p).every(k=>['position','wx','wy','wz'].includes(k))&&
    Number.isFinite(p.position)&&(p.wy===undefined||p.wy===0)&&
    ['wx','wz'].every(k=>p[k]===undefined||Number.isFinite(p[k]))))return false;
  delete load.points;
 }
 return closedPlanarDomain(probe);
}
function physical(a,b,options={},eaSerialRawPair){
 const serialGuardRawA=eaSerialRawPair?.actual||structuredClone(a),serialGuardRawB=eaSerialRawPair?.expected||structuredClone(b);
 if(options.humanReading){
  if(a.load_combinations===undefined)a={...a,load_combinations:[]};
  if(b.load_combinations===undefined)b={...b,load_combinations:[]};
 }
 if(options.humanReading&&['PKPM','YJK'].includes(options.engine)){
  // Commercial adapters consume labels and design controls that the frozen
  // OpenSees elastic path ignores. Retain the old normalization domain and
  // change only the registered engineering input tolerances.
  try{
   const originalA=a,originalB=b;const view=require("./commercial-input-view-v37.cjs").commercialStaticView;a=view(originalA,originalB);b=view(originalB,originalA);a=previous.normalize(a,options);b=previous.normalize(b,options);
   for(const m of [a,b])if(m.metadata){delete m.metadata.humanReading;if(!Object.keys(m.metadata).length)delete m.metadata;}
   if(a.coordinate_system.dimension!==b.coordinate_system.dimension&&[a,b].every(closedPlanarDomain)){
    a=liftPlanar(a);b=liftPlanar(b);
   }
   const {comparisonView}=require("../challenge/physical-view-v2.cjs");
   a=comparisonView(a,false);b=comparisonView(b,false);
   return require("./fidelity.cjs").comparePhysicalModels(a,b,{coordinate:.001,property:.001,load:.001,
    explicitElasticProperties:true,staticTheory:'Euler-Bernoulli',openSeesStaticDefaults:false});
  }catch(error){return {pass:false,failures:[error.message],diagnostics:{}};}
 }
 if(options.humanReading){
  const {explicitSelfWeight}=require("./human-gravity-v37.cjs");
  a=explicitSelfWeight(a);b=explicitSelfWeight(b);
  if((options.engine===undefined||options.engine==='OpenSees')&&(options.analysis===undefined||options.analysis==='static')){
   const {staticInertia}=require("./human-ea-serial-v311.cjs");a=staticInertia(a);b=staticInertia(b);
  }
 }
 a=elasticLabels(a,options);b=elasticLabels(b,options);
 const xInertiaOnly=options.analysis==='dynamic'&&[a,b].every(m=>m.analysis_control?.mass_source==='nodal'&&
  m.analysis_control.mass_directions?.length===1&&m.analysis_control.mass_directions[0]==='x'&&!(m.load_cases||[]).length)&&
  [undefined,'x'].includes(options.parameters?.direction);
 if(options.humanReading&&(options.engine===undefined||options.engine==='OpenSees')&&
  (options.analysis===undefined||options.analysis==='static'||xInertiaOnly))[a,b]=require("./human-planar-v37.cjs").planarPair(a,b);
 if((options.engine===undefined||options.engine==='OpenSees')&&(options.analysis===undefined||options.analysis==='static')&&
  a.coordinate_system.dimension!==b.coordinate_system.dimension&&planarPwl(a)&&planarPwl(b)){
  a=liftPlanar(a);b=liftPlanar(b);
 }
 if(options.humanReading){
  a=require("./active-pwl-v35.cjs").activePwlModel(a);b=require("./active-pwl-v35.cjs").activePwlModel(b);
  const {mechanicalView,analysisElasticView,analysisAxialSections}=require("./human-ea-serial-v311.cjs");a=analysisElasticView(a,options);b=analysisElasticView(b,options);const originalA=a,originalB=b;
  a=mechanicalView(originalA,originalB,options,{original:serialGuardRawA,counterpart:serialGuardRawB});b=mechanicalView(originalB,originalA,options,{original:serialGuardRawB,counterpart:serialGuardRawA});
  a=analysisAxialSections(a,options);b=analysisAxialSections(b,options);
  let issuedAxes; if(options.sectionAxisEquivalence===true&&(options.analysis===undefined||options.analysis==='static')){const beforeB=b,axesView=require("./human-section-axes-v37.cjs").canonicalSectionAxes,aa=axesView(a),bb=axesView(b);a=aa.model;b=bb.model;if(bb.changed)issuedAxes=Object.fromEntries(beforeB.elements.map(e=>[e.id,axesFor(beforeB,e)]));}
  for(const m of [a,b])if(m.metadata){delete m.metadata.humanReading;if(!Object.keys(m.metadata).length)delete m.metadata;}
  a=previous.normalize(a,options);b=previous.normalize(b,options);
  for(const m of [a,b]){
   for(const e of m.elements)if(['beam','column'].includes(e.type))e.type='beam';
   for(const s of m.sections)if(['A','Iy','Iz','J'].every(k=>Number.isFinite(s.properties?.[k])))delete s.shape;
  }
  const {comparisonView}=require("../challenge/physical-view-v2.cjs");
  a=comparisonView(a,true);b=comparisonView(b,true);
  const result=require("./fidelity.cjs").comparePhysicalModels(a,b,{coordinate:.001,property:.001,load:.001,
   explicitElasticProperties:true,staticTheory:'Euler-Bernoulli',openSeesStaticDefaults:true});
  if(issuedAxes&&result.diagnostics)result.diagnostics.physicalAxes=issuedAxes;return result;
 }
 return previous.physical(a,b,options);
}
module.exports={physical,elasticLabels,planarPwl};
