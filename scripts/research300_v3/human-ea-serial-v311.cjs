'use strict';
// NAS proposal only. Delegate every existing view, then normalize only the
// nonphysical rotations of a verified, extra, unloaded EA serial point.
const old=require('./human-input-view-v37.cjs');
const off=x=>x===undefined||x===null||x===false;
const xyz=n=>[n.x,n.y,n.z],sub=(a,b)=>a.map((x,i)=>x-b[i]);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a);
const finitePoint=n=>xyz(n).every(Number.isFinite);
function qualifyingExtraSerialPoints(original,counterpart,options={}){
 if(!options.humanReading||options.analysisOnly!==true||![undefined,'OpenSees'].includes(options.engine)||![undefined,'static'].includes(options.analysis))return[];
 if(![original,counterpart].every(m=>m&&m.unit_system==='SI'&&m.coordinate_system?.dimension==='3d'&&m.nodes?.length&&m.elements?.length&&m.nodes.every(finitePoint)&&m.elements.every(e=>['truss','brace'].includes(e.type)&&!e.releases&&!e.offsets&&!e.rigid_offsets&&!e.tension_only&&!e.compression_only&&!e.nonlinear&&!e.taper)&&['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(m.analysis_control?.[k]))&&['rigid_links','constraints','diaphragms','springs','elastic_links'].every(k=>!m[k]||Object.keys(m[k]).length===0)))return[];
 const nodes=new Map(original.nodes.map(n=>[String(n.id),n])),otherNodes=new Map(counterpart.nodes.map(n=>[String(n.id),n])),incident=new Map(original.nodes.map(n=>[String(n.id),[]]));
 for(const e of original.elements){if(!Array.isArray(e.nodes)||e.nodes.length!==2||e.nodes.some(id=>!nodes.has(String(id))))return[];for(const id of e.nodes)incident.get(String(id)).push(e);}
 const allLoads=(original.load_cases||[]).flatMap(c=>c.loads||[]),out=[];
 for(const n of original.nodes){
  if(counterpart.nodes.some(p=>norm(sub(xyz(n),xyz(p)))<=1e-9))continue;
  if(Object.keys(n).some(k=>!['id','x','y','z','restraints','mass','story','name','label'].includes(k)))continue;
  const r=n.restraints||Array(6).fill(false);if(r.length!==6||!r.every(v=>typeof v==='boolean')||r.slice(0,3).some(Boolean))continue;
  if(n.mass!==undefined&&n.mass!==null&&n.mass!==0)continue;
  const pair=incident.get(String(n.id));if(pair.length!==2||pair[0].material!==pair[1].material||pair[0].section!==pair[1].section)continue;
  if(allLoads.some(l=>[l.node,l.nodeId,l.node_id].some(id=>String(id)===String(n.id))||[l.element,l.elementId,l.element_id].some(id=>pair.some(e=>String(e.id)===String(id)))))continue;
  const endpoints=pair.map(e=>nodes.get(String(e.nodes.find(id=>String(id)!==String(n.id)))));if(endpoints.some(p=>!p)||endpoints[0].id===endpoints[1].id)continue;
  const v=endpoints.map(p=>sub(xyz(p),xyz(n))),length=v.map(norm);if(length.some(L=>L<=1e-9)||Math.abs(dot(v[0],v[1])/(length[0]*length[1])+1)>1e-12)continue;
  // The point must lie strictly within exactly one real reference EA member.
  // This does not merge or delete any reference node or physical incidence.
  const parents=counterpart.elements.filter(e=>{const a=otherNodes.get(String(e.nodes[0])),b=otherNodes.get(String(e.nodes[1]));if(!a||!b)return false;const d=sub(xyz(b),xyz(a)),L=norm(d);if(!(L>1e-9))return false;const u=d.map(x=>x/L),s=dot(sub(xyz(n),xyz(a)),u);return s>1e-9&&s<L-1e-9&&[n,...endpoints].every(p=>{const q=sub(xyz(p),xyz(a)),t=dot(q,u);return t>=-1e-9&&t<=L+1e-9&&norm(q.map((x,i)=>x-t*u[i]))<=1e-9;});});
  if(parents.length!==1)continue;
  out.push({id:String(n.id),parent:String(parents[0].id),incident:pair.map(e=>String(e.id))});
 }
 return out;
}
function mechanicalView(original,counterpart,options={},rawPair){
 const view=old.mechanicalView(original,counterpart,options),eligible=qualifyingExtraSerialPoints(rawPair?.original||original,rawPair?.counterpart||counterpart,options);
 // Never clear any translation restraint, physical property, incidence, load,
 // mass, spring, original-node condition or frame rotation. Subsequent frozen
 // physical-mapping guards still inspect every one of those attributes.
 for(const point of eligible){const n=view.nodes.find(n=>String(n.id)===point.id);for(const k of [3,4,5])n.restraints[k]=false;}
 return view;
}
// This lexical capability belongs to one public numerical invocation. No shared
// module state, metadata tags, cleaned jobs or asynchronous ambient context.
function captureRawEvidence(jobs){
 const snapshots=new Map(),ambiguous=new Set();
 for(const job of Array.isArray(jobs)?jobs:[]){
  const id=job?.jobId;
  if(typeof id!=='string'||!job?.state?.model){if(id!==undefined)ambiguous.add(id);continue;}
  try{
   const model=structuredClone(job.state.model),serialized=JSON.stringify(model);
   if(snapshots.has(id)&&snapshots.get(id).serialized!==serialized)ambiguous.add(id);
   else if(!snapshots.has(id))snapshots.set(id,{model,serialized});
  }catch{ambiguous.add(id);}
 }
 return Object.freeze({pair(job,expected){
  // Missing or conflicting protected identity disables only the new special
  // representation. It cannot turn an edited/diagnostic model into raw input.
  const row=snapshots.get(job?.jobId);
  return {actual:row&&!ambiguous.has(job?.jobId)?structuredClone(row.model):{},expected:structuredClone(expected)};
 }});
}
function rawPair(job,expected,rawEvidence){
 return rawEvidence?rawEvidence.pair(job,expected):{actual:structuredClone(job.state.model),expected:structuredClone(expected)};
}
module.exports={...old,mechanicalView,qualifyingExtraSerialPoints,captureRawEvidence,rawPair};
