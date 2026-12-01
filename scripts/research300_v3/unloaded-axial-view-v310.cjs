'use strict';
// A solve-coordinate reduction for a straight, unloaded axial block. This is
// closed to the actual linear vertical-only family; original physical axial
// anchors must remain present. No original object or native field is changed.
const finite=Number.isFinite,off=v=>v===undefined||v===null||v===false;
function eligible(m){
 try{
  if(m.unit_system!=='SI'||m.coordinate_system?.dimension!=='2d'||m.coordinate_system.plane!=='xz'||
   !['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(m.analysis_control?.[k]))||
   ['rigid_links','constraints','diaphragms'].some(k=>m[k]&&Object.keys(m[k]).length)||
   (m.stories||[]).some(s=>(s.floor_loads||[]).length)||!m.nodes?.length||!m.elements?.length)return false;
  const ns=new Map(m.nodes.map(n=>[String(n.id),n])),smap=new Map((m.sections||[]).map(s=>[String(s.id),s])),mmap=new Map((m.materials||[]).map(s=>[String(s.id),s]));
  if(ns.size!==m.nodes.length||!m.nodes.every(n=>
   Object.keys(n).every(k=>['id','name','x','y','z','restraints','story','mass'].includes(k))&&
   ['x','y','z'].every(k=>finite(n[k]))&&n.y===0&&n.z===m.nodes[0].z&&
   Array.isArray(n.restraints)&&n.restraints.length===6&&n.restraints.every(v=>typeof v==='boolean')))return false;
  const neighbours=new Map(m.nodes.map(n=>[String(n.id),new Set()]));
  for(const e of m.elements){
   if(!['beam','column'].includes(e.type)||!Array.isArray(e.nodes)||e.nodes.length!==2||
    ['releases','release','end_releases','offsets','rigid_offsets','taper','nonlinear','tension_only','compression_only'].some(k=>![undefined,null,false].includes(e[k]))||
    e.rotation_angle!==undefined&&!finite(e.rotation_angle))return false;
   const a=ns.get(String(e.nodes[0])),b=ns.get(String(e.nodes[1])),s=smap.get(String(e.section)),mat=mmap.get(String(e.material));
   if(!a||!b||a.id===b.id||a.x===b.x||!s||!mat||!finite(mat.E)||mat.E<=0||
    !['A','Iy','Iz','J'].every(k=>finite(s.properties?.[k])&&s.properties[k]>0)||
    Object.keys(s.properties).some(k=>!['A','Iy','Iz','J'].includes(k)))return false;
   neighbours.get(String(a.id)).add(String(b.id));neighbours.get(String(b.id)).add(String(a.id));
  }
  // Every connected component needs an existing original axial datum, so this
  // never gauges an actually indeterminate rigid translation or drops a datum.
  const visited=new Set();
  for(const n of m.nodes){
   if(visited.has(String(n.id)))continue;
   const stack=[String(n.id)];let anchor=false;
   while(stack.length){const id=stack.pop();if(visited.has(id))continue;visited.add(id);anchor||=ns.get(id).restraints[0];for(const next of neighbours.get(id))stack.push(next);}
   if(!anchor)return false;
  }
  if(!(m.load_cases||[]).length)return false;
  for(const c of m.load_cases)for(const l of c.loads||[]){
   if(!['nodal','distributed','point'].includes(l.type)||![undefined,'global'].includes(l.reference_frame)||
    ['direction','axis','magnitude','value','q','w','segments','eccentricity','offset','ux'].some(k=>l[k]!==undefined)||
    ['fx','wx','wx_start','wx_end'].some(k=>l[k]!==undefined&&l[k]!==0))return false;
   if(l.forces!==undefined&&!(l.type==='nodal'&&Array.isArray(l.forces)&&l.forces.length===6&&l.forces.every(finite)&&l.forces[0]===0))return false;
   if(l.points!==undefined&&!(l.type==='distributed'&&l.distribution==='piecewise_linear'&&Array.isArray(l.points)&&l.points.length>=2&&l.points.every(p=>
     Object.keys(p).every(k=>['position','wx','wy','wz'].includes(k))&&finite(p.position)&&p.position>=0&&p.position<=1&&[undefined,0].includes(p.wx)&&['wy','wz'].every(k=>p[k]===undefined||finite(p[k])))))return false;
  }
  return true;
 }catch{return false;}
}
function unloadedAxialPair(actual,expected,options={}){
 if(options.humanReading!==true||options.nativeLinearStatic!==true||![undefined,'static'].includes(options.analysis)||!eligible(actual)||!eligible(expected)||actual.nodes.length!==expected.nodes.length)return {actual,expected,changed:false};
 const mapping=new Map(),used=new Set();
 for(const n of expected.nodes){
  const hits=actual.nodes.filter(a=>['x','y','z'].every(k=>Math.abs(a[k]-n[k])<=1e-9));
  if(hits.length!==1||used.has(hits[0].id))return {actual,expected,changed:false};
  mapping.set(n.id,hits[0]);used.add(hits[0].id);
  if(n.restraints[0]&&!hits[0].restraints[0])return {actual,expected,changed:false};
 }
 const a=structuredClone(actual),b=structuredClone(expected);let changed=false;
 for(const m of [a,b])for(const n of m.nodes){changed||=!n.restraints[0];n.restraints[0]=true;}
 return {actual:a,expected:b,changed};
}
module.exports={eligible,unloadedAxialPair};
