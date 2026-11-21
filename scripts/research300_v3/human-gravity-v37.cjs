'use strict';
// Disposable SI load view of the pinned native automatic-gravity contract.
// The executed request, effective loads and response artifacts stay untouched.
function explicitSelfWeight(original){
 const m=structuredClone(original),c=m.analysis_control||{};
 if(c.self_weight!==true)return m;
 if(m.unit_system!==undefined&&m.unit_system!=='SI')throw Error('SI automatic gravity required');
 const g=c.gravity_m_s2??9.80665,direction=c.gravity_direction||'-z';
 if(!Number.isFinite(g)||g<=0||!['x','-x','y','-y','z','-z'].includes(direction))throw Error('Invalid native gravity');
 let id=c.self_weight_case_id;
 if(id==null){
  const dead=m.load_cases.filter(x=>x.type==='dead');
  if(dead.length===1)id=dead[0].id;
  else if(m.load_cases.length===1&&m.load_cases[0].type==='other')id=m.load_cases[0].id;
  else throw Error('Ambiguous automatic gravity source case');
 }
 const cases=m.load_cases.filter(x=>x.id===id);if(cases.length!==1)throw Error('Missing automatic gravity source case');
 const target=cases[0];target.loads||=[];
 const vector=['x','y','z'].map(k=>direction.at(-1)===k?(direction.startsWith('-')?-g:g):0);
 for(const e of m.elements){
  const material=m.materials.find(x=>x.id===e.material),section=m.sections.find(x=>x.id===e.section);
  const q=vector.map(a=>a*material?.rho*section?.properties?.A/1000);
  if(!q.every(Number.isFinite))throw Error('Explicit density and area required for automatic gravity');
  if(['beam','column'].includes(e.type))target.loads.push({id:'human-gravity-'+target.loads.length,type:'distributed',element:e.id,reference_frame:'global',...Object.fromEntries(['wx','wy','wz'].map((k,i)=>[k,q[i]]))});
  else if(['truss','brace'].includes(e.type)){
   const [a,b]=e.nodes.map(id=>m.nodes.find(x=>x.id===id)),L=Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
   for(const node of e.nodes)target.loads.push({id:'human-gravity-'+target.loads.length,type:'nodal',node,reference_frame:'global',...Object.fromEntries(['fx','fy','fz'].map((k,i)=>[k,q[i]*L/2]))});
  }else throw Error('Unsupported automatic gravity member');
 }
 c.self_weight=false;
 for(const key of ['self_weight_case_id','gravity_m_s2','gravity_direction'])delete c[key];
 return m;
}
module.exports={explicitSelfWeight};
