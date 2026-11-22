'use strict';
// Coarsen unrestrained collinear beam mesh joints, retaining all point actions.
// This disposable representation never changes a protected execution.
const {axesFor}=require('../../lib/physical-model-fidelity.cjs');
const xyz=n=>['x','y','z'].map(k=>n[k]);
const delta=(a,b)=>a.map((v,i)=>v-b[i]);
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
const distance=(a,b)=>Math.hypot(...delta(a,b));
function coarsen(original,actual){
 const model=structuredClone(original),originalNodes=new Map(original.nodes.map(n=>[n.id,n]));
 const actualCoordinates=new Set(actual.nodes.map(n=>JSON.stringify(xyz(n))));
 if(original.nodes.every(n=>actualCoordinates.has(JSON.stringify(xyz(n)))))
  return {model,members:{},virtualNodes:{},changed:false};
 const present=n=>actual.nodes.some(a=>distance(xyz(a),xyz(n))<=.001);
 const beams=e=>['beam','column'].includes(e.type);
 let changed=true;
 while(changed){changed=false;
  for(const node of model.nodes){
   if(present(node))continue;
   const planar=model.coordinate_system.dimension==='2d';
   if(node.restraints?.some((v,i)=>v&&(!planar||[0,2,4].includes(i))))continue;
   const atNode=model.load_cases.flatMap(c=>c.loads.filter(l=>l.node===node.id));
   if(atNode.some(l=>l.type!=='nodal'||!['global',undefined].includes(l.reference_frame)||
       Object.keys(l).some(k=>!['id','type','node','reference_frame','fx','fy','fz','mx','my','mz'].includes(k))))continue;
   const edges=model.elements.filter(e=>e.nodes.includes(node.id));
   if(edges.length!==2||!edges.every(beams))continue;
   let [a,b]=edges;
   // Orient the two original segments consistently; the opposite order is
   // tried without reversing either physical cross-section convention.
   if(a.nodes[0]===node.id&&b.nodes[1]===node.id)[a,b]=[b,a];
   if(a.nodes[1]!==node.id||b.nodes[0]!==node.id)continue;
   if(a.material!==b.material||a.section!==b.section||a.rotation_angle!==b.rotation_angle)continue;
   if(edges.some(e=>Object.keys(e).some(k=>!['id','name','label','description','nodes','type','material','section','rotation_angle'].includes(k)))||node.mass>0)continue;
   const nodes=new Map(model.nodes.map(n=>[n.id,n]));
   const A=xyz(nodes.get(a.nodes[0])),B=xyz(node),C=xyz(nodes.get(b.nodes[1]));
   const la=distance(A,B),lb=distance(B,C);
   if(Math.abs(distance(A,C)-la-lb)>1e-8)continue;
   const axesA=axesFor(model,a),axesB=axesFor(model,b);
   if(axesA.some((v,i)=>v.some((x,j)=>Math.abs(x-axesB[i][j])>1e-9)))continue;
   if(model.load_cases.some(c=>c.loads.some(l=>[a.id,b.id].includes(l.element)&&
       (!['distributed','point'].includes(l.type)||!['global',undefined].includes(l.reference_frame)))))continue;
   for(const c of model.load_cases)for(const load of c.loads){
    if(![a.id,b.id].includes(load.element))continue;
    const offset=load.element===a.id?0:la,L=load.element===a.id?la:lb;
    if(load.type==='point'){load.position+=offset;load.element=a.id;continue;}
    if(load.distribution==='piecewise_linear')for(const p of load.points)p.position=(offset+p.position*L)/(la+lb);
    load.start=offset+(load.start??0);load.end=offset+(load.end??L);load.element=a.id;
   }
   for(const load of atNode){delete load.node;Object.assign(load,{type:'point',element:a.id,position:la});}
   a.nodes=[a.nodes[0],b.nodes[1]];model.elements=model.elements.filter(e=>e.id!==b.id);
   model.nodes=model.nodes.filter(n=>n.id!==node.id);
   if(model.metadata?.elementReferenceVectors)delete model.metadata.elementReferenceVectors[b.id];
   changed=true;break;
  }
 }
 // Consumers consult member/virtual-node maps only after a real coarsening.
 if(model.nodes.length===original.nodes.length)return {model,members:{},virtualNodes:{},changed:false};
 const nodes=new Map(model.nodes.map(n=>[n.id,n])),members={},virtualNodes={};
 function containing(point,second=point){
  for(const e of model.elements){
   const a=xyz(nodes.get(e.nodes[0])),b=xyz(nodes.get(e.nodes[1])),v=delta(b,a),L=distance(a,b);
   const x=dot(delta(point,a),v)/L;
   const x2=dot(delta(second,a),v)/L;
   if(x>=-1e-8&&x<=L+1e-8&&x2>=-1e-8&&x2<=L+1e-8
    &&[point,second].every(p=>distance(p,a.map((q,i)=>q+dot(delta(p,a),v)*(b[i]-q)/L**2))<1e-8))return {id:e.id,positionM:x};
  }
 }
 for(const n of original.nodes)if(!nodes.has(n.id))virtualNodes[n.id]=containing(xyz(n));
 for(const e of original.elements){
  const a=xyz(originalNodes.get(e.nodes[0])),b=xyz(originalNodes.get(e.nodes[1]));
 const found=containing(a,b);
  if(!found)continue;
  const merged=model.elements.find(m=>m.id===found.id),start=xyz(nodes.get(merged.nodes[0]));
  members[e.id]={id:found.id,offset:distance(a,start)};
 }
 return {model,members,virtualNodes,changed:model.nodes.length!==original.nodes.length};
}
module.exports={coarsen};
