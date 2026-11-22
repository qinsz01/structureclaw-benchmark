'use strict';
// Pinned 807f2bd linear static builder ignores these documentary fields.
// Axis vectors in model.metadata.elementReferenceVectors remain effective.
const elasticKeys=['A','Iy','Iz','J'];
const near=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-14+.001*Math.abs(b);
function staticInertia(original){
 const m=structuredClone(original);
 if(!['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(m.analysis_control?.[k])))return m;
 for(const n of m.nodes)delete n.mass;
 for(const k of ['mass_source','mass_directions','vibration_mode_method'])if(m.analysis_control)delete m.analysis_control[k];
 return m;
}
function terminalHinges(original){
 const m=structuredClone(original);
 if(m.coordinate_system.dimension!=='2d'||m.coordinate_system.plane!=='xz'||
  !['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(m.analysis_control?.[k]))||
  ['rigid_links','constraints','diaphragms'].some(k=>m[k]&&Object.keys(m[k]).length))return m;
 const incident=new Map(m.nodes.map(n=>[n.id,m.elements.filter(e=>e.nodes.includes(n.id)).length]));
 for(const e of m.elements){
  if(!['beam','column'].includes(e.type)||!e.releases||e.offsets&&Object.values(e.offsets).some(v=>v!==0))continue;
  if(Object.keys(e.releases).some(k=>!['i','j','releaseI','releaseJ','reference_frame'].includes(k))||
   ![undefined,'element-local'].includes(e.releases.reference_frame)||!Number.isInteger((e.rotation_angle||0)/90))continue;
  const key=Math.round((e.rotation_angle||0)/90)%2?'rz':'ry';let changed=false;
  for(const [index,end,alias]of [[0,'i','releaseI'],[1,'j','releaseJ']]){
   const node=m.nodes.find(n=>n.id===e.nodes[index]),flags=e.releases[end]||e.releases[alias];
   if(!flags||incident.get(node.id)!==1||node.restraints?.[4]||
    Object.entries(flags).some(([k,v])=>!['ux','uy','uz','rx','ry','rz'].includes(k)||typeof v!=='boolean'||v&&k!==key)||flags[key]!==true)continue;
   if(e.releases[end]&&e.releases[alias]&&JSON.stringify(e.releases[end])!==JSON.stringify(e.releases[alias]))continue;
   const action=(m.load_cases||[]).some(c=>(c.loads||[]).some(l=>
    l.node===node.id&&(['mx','my','mz'].some(k=>l[k]!==undefined&&l[k]!==0)||l.ry!==undefined)||
    l.element===e.id&&['mx','my','mz'].some(k=>l[k]!==undefined&&l[k]!==0)));
   if(action)continue;
   delete e.releases[end];delete e.releases[alias];changed=true;
  }
  if(changed&&Object.keys(e.releases).every(k=>k==='reference_frame'))delete e.releases;
 }
 return m;
}
function mechanicalView(original,counterpart,options={}){
 const m=structuredClone(original);
 if(m.load_combinations===undefined)m.load_combinations=[];
 if(['ritz','subspace','lanczos'].includes(m.analysis_control?.vibration_mode_method))delete m.analysis_control.vibration_mode_method;
 const controls=['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'];
 if((options.analysis===undefined||options.analysis==='static')&&controls.every(k=>[false,null,undefined].includes(m.analysis_control?.[k]))&&
  !(m.stories||[]).some(s=>(s.floor_loads||[]).length)&&
  (m.load_cases||[]).every(c=>(c.loads||[]).every(l=>['nodal','distributed','point','displacement','settlement'].includes(l.type))))
  for(const c of m.load_cases||[]){
   if(['permanent','variable','accidental'].includes(c.kind))delete c.kind;
   if(['dead','live','wind','seismic','temperature','settlement','crane','snow','other'].includes(c.type))delete c.type;
  }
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
  for(const [key,canonical]of [['Istrong','Iy'],['Iweak','Iz'],['I_strong','Iy'],['I_weak','Iz'],['I_y','Iy'],['I_z','Iz']])
   if(near(s.properties?.[key],nominal?.properties?.[canonical]))delete s.properties[key];
  for(const [key,value]of Object.entries({width:B,height:H}))
   if(near(s[key],value))delete s[key];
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
module.exports={mechanicalView,staticInertia,terminalHinges};
