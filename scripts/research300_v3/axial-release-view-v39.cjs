'use strict';
// A statically condensed two-hinge planar beam has the same axial EA operator
// as a bilateral truss. The reference/native records themselves are untouched.
const off=x=>[undefined,null,false].includes(x),record=x=>x&&typeof x==='object'&&!Array.isArray(x),dofs=['ux','uy','uz','rx','ry','rz'];
function modalAxialDomain(model,options){
 const c=model.analysis_control,p=options.parameters;
 // The protected dynamic entry supplies effective native parameters. Explicit
 // X-only nodal inertia is compared at every physical node after this view;
 // no member mass, vertical/rotational inertia or source-load lumping is added.
 return options.analysis==='dynamic'&&p?.analysisType==='modal'&&p.direction==='x'&&
  Number.isInteger(p.numModes)&&p.numModes>0&&c?.mass_source==='nodal'&&
  Array.isArray(c.mass_directions)&&c.mass_directions.length===1&&c.mass_directions[0]==='x'&&
  Array.isArray(model.nodes)&&model.nodes.every(n=>n.mass===undefined||Number.isFinite(n.mass)&&n.mass>=0)&&
  !(model.load_cases||[]).length&&!(model.load_combinations||[]).length;
}
function doublePlanarRelease(element){
 const r=element.releases;if(!record(r)||Object.keys(r).some(k=>!['i','j','releaseI','releaseJ','reference_frame'].includes(k))||![undefined,'element-local'].includes(r.reference_frame)||!Number.isInteger((element.rotation_angle||0)/90))return false;
 const key=Math.round((element.rotation_angle||0)/90)%2?'rz':'ry';
 for(const [end,alias]of [['i','releaseI'],['j','releaseJ']]){
  if(r[end]!==undefined&&r[alias]!==undefined&&JSON.stringify(r[end])!==JSON.stringify(r[alias]))return false;
  const f=r[end]??r[alias];if(!record(f)||Object.keys(f).some(k=>!dofs.includes(k)||typeof f[k]!=='boolean')||f[key]!==true||Object.entries(f).some(([k,v])=>v&&k!==key))return false;
 }
 return true;
}
function axialReleasedView(original,options={}){
 if(options.analysisOnly!==true||options.engine!==undefined&&options.engine!=='OpenSees'||!([undefined,'static'].includes(options.analysis)||modalAxialDomain(original,options))||original.coordinate_system?.dimension!=='2d'||original.coordinate_system.plane!=='xz'||!original.nodes?.every(n=>n.y===0)||!['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(original.analysis_control?.[k]))||['rigid_links','constraints','diaphragms'].some(k=>original[k]&&Object.keys(original[k]).length))return {model:original,changed:[]};
 const ids=original.elements.filter(e=>['beam','column'].includes(e.type)&&!e.offsets&&(!e.extra||Object.entries(e.extra).every(([k,v])=>['group','label','description','name','source'].includes(k)&&typeof v==='string'))&&doublePlanarRelease(e)&&!(original.load_cases||[]).some(c=>(c.loads||[]).some(l=>[l.element,l.elementId,l.element_id].includes(e.id)))).map(e=>e.id);if(!ids.length)return {model:original,changed:[]};
 const model=structuredClone(original);for(const e of model.elements)if(ids.includes(e.id)){e.type='truss';delete e.releases;}return {model,changed:ids};
}
module.exports={doublePlanarRelease,modalAxialDomain,axialReleasedView};
