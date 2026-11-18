'use strict';
// A verified physical mapping identifies a member end topologically. Read that
// exact native end rather than comparing two independently subtracted lengths.
// Interior cuts retain the unchanged strict station/side rules.
function endCutView(q,mapping){
 const loc=q.location,reference=mapping.referenceModel,actual=mapping.model;
 if(loc?.kind!=='member'||!reference||!actual)return {q,mapping};
 const member=reference.elements.find(e=>e.id===loc.id),segments=mapping.elementSegments?.[loc.id];
 if(!member||!segments?.length)return {q,mapping};
 const distance=(model,e)=>{
  const points=e.nodes.map(id=>model.nodes.find(n=>n.id===id));
  if(points.some(n=>!n))throw Error('Mapped end lacks its physical nodes');
  return Math.hypot(...['x','y','z'].map(k=>points[1][k]-points[0][k]));
 };
 const L=distance(reference,member);
 const first=loc.positionM===0&&loc.side==='right';
 const last=loc.positionM===L&&loc.side==='left';
 if(!first&&!last)return {q,mapping};
 const ordered=[...segments].sort((a,b)=>a.start-b.start),segment=first?ordered[0]:ordered.at(-1);
 const native=actual.elements.find(e=>e.id===segment.id);
 if(!native)throw Error('Mapped end lacks its native member');
 const nativeL=distance(actual,native);
 if(!(nativeL>0))throw Error('Positive mapped native member length required');
 return {q:{...q,location:{...loc,positionM:first?0:nativeL}},
  mapping:{...mapping,elementSegments:{...mapping.elementSegments,
   [loc.id]:[{...segment,start:0,end:nativeL}]}}};
}
module.exports={endCutView};
