'use strict';
// Comparison-only exact endpoint force view. Does not rewrite native results.
const {axesFor}=require('../../lib/physical-model-fidelity.cjs');
const fields=['fx','fy','fz','mx','my','mz'],off=v=>[undefined,null,false].includes(v);
function endpointPointView(original){
 if(!original||original.unit_system!=='SI'||!['2d','3d'].includes(original.coordinate_system?.dimension)||
  !['p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(original.analysis_control?.[k]))||
  !Array.isArray(original.nodes)||!Array.isArray(original.elements)||!Array.isArray(original.load_cases))return {model:original,changed:false,proof:[]};
 const model=structuredClone(original),proof=[],nodes=new Map(model.nodes.map(n=>[n.id,n]));
 for(const c of model.load_cases)for(let i=0;i<(c.loads||[]).length;i++){
  const l=c.loads[i];if(l.type!=='point'||l.node!==undefined||!Number.isFinite(l.position)||
   ![undefined,'global','element-local'].includes(l.reference_frame)||
   Object.keys(l).some(k=>!['id','type','element','position','reference_frame',...fields].includes(k))||
   !fields.every(k=>l[k]===undefined||Number.isFinite(l[k])))continue;
  const el=model.elements.find(e=>e.id===l.element);if(!el||!['beam','column'].includes(el.type)||el.releases||el.offsets||!Array.isArray(el.nodes)||el.nodes.length!==2)continue;
  const ns=el.nodes.map(id=>nodes.get(id));if(ns.some(n=>!n||!['x','y','z'].every(k=>Number.isFinite(n[k]))))continue;
  const L=Math.hypot(ns[1].x-ns[0].x,ns[1].y-ns[0].y,ns[1].z-ns[0].z);if(!(L>0))continue;
  // Exact endpoint only: no coordinate tolerance rounds any interior force.
  const end=l.position===0?0:l.position===L?1:null;if(end===null)continue;
  const old=structuredClone(l),v=fields.map(k=>l[k]??0),axes=l.reference_frame==='element-local'?axesFor(model,el):[[1,0,0],[0,1,0],[0,0,1]],global=[0,1,2].map(k=>axes.reduce((s,a,j)=>s+a[k]*v[j],0)).concat([0,1,2].map(k=>axes.reduce((s,a,j)=>s+a[k]*v[j+3],0)));
  c.loads[i]={...(l.id!==undefined?{id:l.id}:{}),type:'nodal',node:el.nodes[end],reference_frame:'global',...Object.fromEntries(fields.map((k,j)=>[k,global[j]]))};proof.push({caseId:c.id,original:old,normalized:c.loads[i],physicalEndpoint:ns[end],element:el.id,end:end?'j':'i',lengthM:L,fullGlobalGeneralizedForce:global});
 }
 return {model:proof.length?model:original,changed:proof.length>0,proof};
}
module.exports={endpointPointView};
