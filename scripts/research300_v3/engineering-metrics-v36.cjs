'use strict';
// Observations come exclusively from protected native providers. This module
// does not read reference values, authoring functions or candidate reports.
const assert=(ok,message)=>{if(!ok)throw Error(message);};
const length=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
function rows(model,providers,spec){
 const nodes=new Map(model.nodes.map(n=>[n.id,n])),elements=new Map(model.elements.map(e=>[e.id,e])),sections=new Map(model.sections.map(s=>[s.id,s]));
 const out=[];
 for(const p of providers){
  if(spec.selectionIds&&!spec.selectionIds.includes(p.selection.id))continue;
  if(spec.kind==='relative-deflection')for(const span of spec.spans){
   const [a,b]=span.ends.map(id=>nodes.get(id)),L=length(a,b);assert(L>0,'Positive chord length required');
   const [ua,ub]=span.ends.map(id=>p.read({kind:'node',id},'uz'));
   for(const id of span.points){const n=nodes.get(id),t=((n.x-a.x)*(b.x-a.x)+(n.y-a.y)*(b.y-a.y)+(n.z-a.z)*(b.z-a.z))/L**2;
    out.push({value:(p.read({kind:'node',id},'uz')-(1-t)*ua-t*ub)/L,unit:'1',scopeId:span.id,governingJoint:id,selection:p.selection});
   }
  }else if(spec.kind==='interstory-drift')for(const pair of spec.pairs){
   const [a,b]=pair.ends.map(id=>nodes.get(id)),h=b.z-a.z;
   assert(h>0&&Math.abs(b.x-a.x)<=1e-8&&Math.abs(b.y-a.y)<=1e-8,'Drift pair must be vertical and bottom first');
   const delta=(model.coordinate_system.dimension==='3d'?['ux','uy']:['ux']).map(c=>p.read({kind:'node',id:b.id},c)-p.read({kind:'node',id:a.id},c));
   out.push({value:Math.hypot(...delta)/h,unit:'1',scopeId:pair.id,governingJoint:b.id,selection:p.selection});
  }else if(spec.kind==='reference-displacement'){
   const L=spec.referenceLengthM,[a,b]=spec.referenceNodes.map(id=>nodes.get(id));assert(L>0,'Positive reference length required');
   for(const id of spec.nodes){const n=nodes.get(id),t=b.x!==a.x?(n.x-a.x)/(b.x-a.x):0;
    const components=spec.component==='lateral'?(model.coordinate_system.dimension==='3d'?['ux','uy']:['ux']):['uz'];
    const delta=components.map(c=>p.read({kind:'node',id},c)-(1-t)*p.read({kind:'node',id:a.id},c)-t*p.read({kind:'node',id:b.id},c));
    out.push({value:(spec.component==='lateral'?Math.hypot(...delta):delta[0])/L,unit:'1',scopeId:'primary-reference',governingJoint:id,selection:p.selection});
   }
  }else if(spec.kind==='elastic-normal-stress')for(const id of spec.members){
   const e=elements.get(id),s=sections.get(e.section),L=length(...e.nodes.map(n=>nodes.get(n))),prop=s.properties;
   for(const [positionM,side]of [[0,'right'],[L,'left']]){
    const loc={kind:'member',id,positionM,side};let value=Math.abs(p.read(loc,'N'))/prop.A;
    if(!['truss','brace'].includes(e.type)){
     value+=Math.abs(p.read(loc,'M2'))*s.shape.H/1000/(2*prop.Iy);
     if(model.coordinate_system.dimension==='3d')value+=Math.abs(p.read(loc,'M3'))*s.shape.B/1000/(2*prop.Iz);
    }
    out.push({value:value/1000,unit:'MPa',governingMember:id,positionM,side,component:'elastic-normal-stress',selection:p.selection});
   }
  }else throw Error('Unknown engineering metric');
 }
 assert(out.length&&out.every(r=>Number.isFinite(r.value)),'Complete finite engineering metric scope required');return out;
}
function maximum(all){return all.reduce((a,b)=>Math.abs(b.value)>Math.abs(a.value)?b:a);}
function at(all,row){
 assert(row&&row.selection?.kind&&typeof row.selection.id==='string','Explicit governing selection required');
 const matches=all.filter(r=>r.selection.kind===row.selection.kind&&r.selection.id===row.selection.id
  &&(r.scopeId===undefined||r.scopeId===row.scopeId)
  &&(r.governingJoint===undefined||r.governingJoint===row.governingJoint)
  &&(r.governingMember===undefined||r.governingMember===row.governingMember&&Math.abs(r.positionM-row.positionM)<=1e-9&&r.side===row.side&&r.component===row.component));
 assert(matches.length===1,'Unique issued engineering checking location required');return matches[0].value;
}
module.exports={rows,maximum,at};
