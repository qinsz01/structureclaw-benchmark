'use strict';
// Disposable views for the pinned, explicit-load, linear OpenSees path only.
// Native requests, results and the independent Q235 resistance checks persist.
const previous=require('./physical-v34.cjs');
const {closedPlanarDomain,liftPlanar}=require('../challenge/physical-view-v3.cjs');
function elasticLabels(original,{engine='OpenSees',analysis='static'}={}){
 const m=structuredClone(original),c=m.analysis_control||{};
 if(engine!=='OpenSees'||analysis!=='static'||
  !['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(c[k]))||
  !m.materials.every(s=>Number.isFinite(s.E)&&Number.isFinite(s.nu))||
  !m.sections.every(s=>['A','Iy','Iz','J'].every(k=>Number.isFinite(s.properties?.[k]))))return m;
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
function physical(a,b,options={}){
 a=elasticLabels(a,options);b=elasticLabels(b,options);
 if((options.engine===undefined||options.engine==='OpenSees')&&(options.analysis===undefined||options.analysis==='static')&&
  a.coordinate_system.dimension!==b.coordinate_system.dimension&&planarPwl(a)&&planarPwl(b)){
  a=liftPlanar(a);b=liftPlanar(b);
 }
 return previous.physical(a,b,options);
}
module.exports={physical,elasticLabels,planarPwl};
