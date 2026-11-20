'use strict';
// Pinned 807f2bd linear static builder ignores these documentary fields.
// Axis vectors in model.metadata.elementReferenceVectors remain effective.
function mechanicalView(original){
 const m=structuredClone(original);
 for(const key of ['project','wind','site_seismic','structure_system'])delete m[key];
 const frameNodes=new Set(m.elements.filter(e=>['beam','column'].includes(e.type)).flatMap(e=>e.nodes.map(String)));
 for(const e of m.elements)delete e.extra;
 for(const n of m.nodes){
  delete n.extra;const r=[...(n.restraints||Array(6).fill(false))];
  if(m.coordinate_system.dimension==='2d')for(const i of [1,3,5])r[i]=false;
  if(!frameNodes.has(String(n.id)))for(const i of [3,4,5])r[i]=true;
  n.restraints=r;
 }
 return m;
}
module.exports={mechanicalView};
