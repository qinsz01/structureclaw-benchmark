'use strict';
// Disposable comparison views only; protected requests/results are never changed.
// Defaults and field activation are documented in POLICY-V34.md (SUT db3c0b1).
const core=require('./fidelity.cjs');
const audit=require('./audit-metadata-v32.cjs');
const {closedPlanarDomain,liftPlanar}=require('../challenge/physical-view-v3.cjs');
const {comparisonView}=require('../challenge/physical-view-v2.cjs');
const finite=Number.isFinite;
const close=(a,b)=>finite(a)&&finite(b)&&Math.abs(a-b)<=Math.max(1e-12,Math.abs(b)*1e-6);
const inert=m=>['self_weight','rigid_floor','p_delta','rigid_offsets','construction_stage'].every(k=>m.analysis_control?.[k]===false);
const labels=['name','label','description','purpose','group'];
function normalize(original,{engine='OpenSees',analysis='static',parameters={}}={}){
 const auditInput=structuredClone(original);
 // The same validated audit records remain labels in planar/axial models.
 auditInput.coordinate_system.dimension='3d';
 auditInput.elements=auditInput.elements.map(e=>({...e,type:'beam'}));
 const m=audit.comparisonView(auditInput).model,open=engine==='OpenSees';
 m.coordinate_system=structuredClone(original.coordinate_system);
 m.elements.forEach((e,i)=>{e.type=original.elements[i].type;});
 const c=m.analysis_control||={};
 if(!open)for(const material of m.materials||[]){
  if(material.grade==null&&/^(?:C\d+|Q\d+[A-E]?|HRB\d+)$/.test(material.name||''))material.grade=material.name;
 }
 for(const [k,v]of Object.entries({consideration_torsion:true,design_params:{}}))if(c[k]==null)c[k]=v;
 if(open)for(const k of ['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'])if(c[k]==null)c[k]=false;
 if(c.gravity_m_s2===9.80665)delete c.gravity_m_s2;
 if(c.gravity_direction==='-z')delete c.gravity_direction;
 if(open&&analysis==='dynamic'&&c.modal_count!=null){
  if(!finite(parameters.numModes)||c.modal_count!==parameters.numModes)throw Error('analysis_control.modal_count conflicts with parameters.numModes');
  delete c.modal_count;
 }
 // SDK accepts these declarations, but numerical fields use canonical m/kN/MPa.
 if(m.unit_system==null||['SI','kN-m','N-mm'].includes(m.unit_system))m.unit_system='SI';
 for(const material of m.materials||[]){
  if(finite(material.E)&&finite(material.nu)){
   const g=material.E/(2*(1+material.nu));
   if(material.G==null)material.G=g;
   else if(!close(material.G,g))throw Error('material.G conflicts with E/(2(1+nu))');
   if(open)for(const k of ['type','category','grade','standard_steel_name'])delete material[k];
  }
  if(open&&c.self_weight===false&&(analysis==='static'||c.mass_source==='nodal'))delete material.rho;
 }
 for(const section of m.sections||[]){
  if(engine==='PKPM'&&section.type==='__pkpm_numeric__')throw Error('Reserved comparison section type');
  // db3c0b1 native_model_contract.pkpm_numeric_section_properties: these two
  // shapeless numeric-section names enter the very same compiler path.
  if(engine==='PKPM'&&['custom','general'].includes(String(section.type).toLowerCase())
    &&!Object.keys(section.shape||{}).length
    &&['A','Iy','Iz','J'].every(k=>finite(section.properties?.[k])&&section.properties[k]>0)
    &&!section.standard_steel_name&&['width','height','thickness','diameter','I','Iyy','Izz'].every(k=>section[k]==null)
    &&!Object.keys(section.extra||{}).length
    &&Object.keys(section.properties).every(k=>['A','Iy','Iz','J','Asy','Asz'].includes(k)))section.type='__pkpm_numeric__';
  if(open&&['A','Iy','Iz','J'].every(k=>finite(section.properties?.[k])))section.type='custom';
  if(section.shape){delete section.shape.description;if(open)section.shape.kind='custom';}
 }
 for(const story of m.stories||[]){
  if(story.is_basement===false)delete story.is_basement;
  if(story.extra&&Object.keys(story.extra).length===0)delete story.extra;
  for(const k of ['dead_load','live_load'])if(story[k]===0)delete story[k];
 }
 // Story grouping cannot change this explicit mechanical problem. Keep every
 // non-geometric story attribute (mass, diaphragm, floor loads, unknown fields).
 if(open&&inert(m)&&(m.stories||[]).every(s=>s.rigid_diaphragm===false
   &&Object.keys(s).every(k=>['id',...labels,'height','elevation','rigid_diaphragm','floor_loads'].includes(k))
   &&!(s.floor_loads||[]).length)){
  m.stories=[];for(const row of [...m.nodes,...m.elements])delete row.story;
 }
 for(const row of [m,m.project,...(m.nodes||[]),...(m.elements||[]),...(m.materials||[]),...(m.sections||[]),...(m.stories||[]),...(m.load_cases||[]),...(m.load_combinations||[])]){
  if(!row)continue;for(const k of labels)delete row[k];
  if(row.extra)for(const k of Object.keys(row.extra))if(typeof row.extra[k]==='string'
    &&(labels.includes(k)||/(?:note|purpose|description|label|source)$/i.test(k)))delete row.extra[k];
 }
 for(const loadCase of m.load_cases||[]){
  const alias={permanent:'dead',variable:'live',dead:'dead',live:'live',wind:'wind',other:'other'}[loadCase.kind];
  if(alias&&alias===loadCase.type)delete loadCase.kind;
 }
 for(const node of m.nodes||[])if(node.mass===0)delete node.mass;
 // Neither field is read by the pinned linear OpenSees execution path.
 // Commercial converters do consume them, so retain their effective values.
 if(open){delete c.consideration_torsion;delete c.design_params;}
 const visit=x=>{
  if(!x||typeof x!=='object')return;
  if(!Array.isArray(x)){
   for(const k of ['extra','extensions'])if(x[k]&&Object.keys(x[k]).length===0)delete x[k];
   for(const k of ['wall_openings','slab_openings'])if(Array.isArray(x[k])&&!x[k].length)delete x[k];
  }
  for(const value of Object.values(x))visit(value);
 };
 visit(m);return m;
}
function physical(actual,expected,options={}){
 try{
  let a=normalize(actual,options),b=normalize(expected,options);
  if(a.coordinate_system.dimension!==b.coordinate_system.dimension&&[a,b].every(closedPlanarDomain)){
   a=liftPlanar(a);b=liftPlanar(b);
  }
  // Canonical 2D mesh points carry implicit inactive DOF constraints.
  // Only new degree-two interior points are exempted; core still verifies
  // active restraints, mass, collinearity, connectivity and exact loads.
  if([a,b].every(m=>m.coordinate_system.dimension==='2d'&&m.coordinate_system.plane==='xz'
    &&m.nodes.every(n=>n.y===0&&[1,3,5].every(i=>n.restraints?.[i]===true)))){
   for(const node of a.nodes)if(!b.nodes.some(n=>Math.hypot(n.x-node.x,n.y-node.y,n.z-node.z)<=1e-8))
    for(const i of [1,3,5])node.restraints[i]=false;
  }
  const inactive=options.engine!=='PKPM'&&options.engine!=='YJK'&&[a,b].every(inert);
  a=comparisonView(a,inactive);b=comparisonView(b,inactive);
  return core.comparePhysicalModels(a,b,{coordinate:1e-8,property:1e-6,load:1e-6,
   explicitElasticProperties:true,staticTheory:'Euler-Bernoulli',openSeesStaticDefaults:inactive});
 }catch(error){return {pass:false,failures:[error.message],summary:error.message,diagnostics:{},metrics:{}};}
}
module.exports={physical,normalize};
