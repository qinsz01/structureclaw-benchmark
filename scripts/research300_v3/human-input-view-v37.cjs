'use strict';
// Pinned 807f2bd linear static builder ignores these documentary fields.
// Axis vectors in model.metadata.elementReferenceVectors remain effective.
const elasticKeys=['A','Iy','Iz','J'];
const near=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-14+.001*Math.abs(b);
function mechanicalView(original,counterpart){
 const m=structuredClone(original);
 for(const key of ['project','wind','site_seismic','structure_system'])delete m[key];
 const frameNodes=new Set(m.elements.filter(e=>['beam','column'].includes(e.type)).flatMap(e=>e.nodes.map(String)));
 // The pinned elastic builder does not consume post-processing design records.
 // Resistance checks remain independently bound to the issued project rules.
 for(const material of m.materials)delete material.design;
 for(const e of m.elements){delete e.extra;delete e.seismic_grade;delete e.design;}
 for(const s of m.sections){
  // Wx/Wz and redundant web thickness are resistance-report annotations here.
  // Accept them only when they agree with a matched issued section, so a
  // wrongly transcribed modulus remains a section-property error.
  const nominal=counterpart?.sections.find(t=>elasticKeys.every(k=>near(s.properties?.[k],t.properties?.[k])));
  const H=nominal?.shape?.H,B=nominal?.shape?.B;
  if(!(H>0&&B>0))continue;
  for(const [key,value]of Object.entries({Wx:2*nominal.properties.Iy/(H/1000),Wz:2*nominal.properties.Iz/(B/1000),tw:nominal.shape.tw/1000}))
   if(near(s.properties?.[key],value))delete s.properties[key];
 }
 for(const n of m.nodes){
  delete n.extra;const r=[...(n.restraints||Array(6).fill(false))];
  if(m.coordinate_system.dimension==='2d')for(const i of [1,3,5])r[i]=false;
  if(!frameNodes.has(String(n.id)))for(const i of [3,4,5])r[i]=true;
  n.restraints=r;
 }
 return m;
}
module.exports={mechanicalView};
