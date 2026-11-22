'use strict';
// A principal-axis XZ elastic member has independent in-plane/out-of-plane
// stiffness blocks. Extra free out-of-plane mesh coordinates cannot alter the
// in-plane solution. This view is restricted to the human static comparison;
// protected native models and responses remain untouched.
const {axesFor}=require("../../lib/physical-model-fidelity.cjs");
function uncoupled(model){
 if(!['2d','3d'].includes(model.coordinate_system?.dimension)||
   model.coordinate_system.dimension==='2d'&&model.coordinate_system.plane!=='xz')return false;
 if(!['self_weight','rigid_floor','p_delta','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(model.analysis_control?.[k])))return false;
 if(['rigid_links','constraints','diaphragms'].some(k=>model[k]&&Object.keys(model[k]).length))return false;
 if(!model.nodes?.length||!model.nodes.every(n=>n.y===0))return false;
 if(model.metadata?.frameDimension!==undefined&&model.metadata.frameDimension!==model.coordinate_system.dimension)return false;
 for(const e of model.elements||[]){
  if(!['beam','column','truss','brace'].includes(e.type)||e.releases||e.offsets)return false;
  if(['beam','column'].includes(e.type)){
   const actual=axesFor(model,e);
   // Either principal transverse axis may be normal to XZ. Reversing both
   // transverse axes is a 180-degree section rotation and leaves diagonal
   // Euler-Bernoulli stiffness unchanged. The projected element must retain
   // the same axes up to that paired sign, rather than swapping its inertias.
   if(![actual[1],actual[2]].some(v=>Math.abs(Math.abs(v[1])-1)<=1e-12))return false;
   const projected=axesFor({...model,coordinate_system:{...model.coordinate_system,dimension:'2d',plane:'xz'}},e);
   if(![1,-1].some(sign=>[1,2].every(j=>actual[j].every((v,i)=>Math.abs(v-sign*projected[j][i])<=1e-12))))return false;
   const s=model.sections.find(s=>s.id===e.section);if(s?.properties?.Iyz)return false;
  }
 }
 return model.load_cases?.every(c=>c.loads?.every(l=>
  ['nodal','point','distributed','displacement','settlement'].includes(l.type)&&[undefined,'global'].includes(l.reference_frame)&&
  ['fy','mx','mz','wy','wy_start','wy_end','uy','rx','rz'].every(k=>l[k]===undefined||l[k]===0)&&
  !['direction','axis','segments','forces'].some(k=>l[k]!==undefined)&&
  (l.points===undefined||l.distribution==='piecewise_linear'&&Array.isArray(l.points)&&l.points.every(p=>
   Object.keys(p).every(k=>['position','wx','wy','wz'].includes(k))&&Number.isFinite(p.position)&&
   [undefined,0].includes(p.wy)&&['wx','wz'].every(k=>p[k]===undefined||Number.isFinite(p[k]))))));
}
function planarPair(a,b){
 if(a.coordinate_system.dimension===b.coordinate_system.dimension||!uncoupled(a)||!uncoupled(b))return [a,b];
 return [a,b].map(original=>{
  const m=structuredClone(original);m.coordinate_system={...m.coordinate_system,dimension:'2d',plane:'xz'};
  if(m.metadata?.frameDimension!==undefined)m.metadata.frameDimension='2d';
  for(const n of m.nodes){n.restraints||=Array(6).fill(false);for(const i of [1,3,5])n.restraints[i]=false;}
  return m;
 });
}
module.exports={uncoupled,planarPair};
