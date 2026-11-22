'use strict';
const near=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-14+.001*Math.abs(b);
function commercialStaticView(original,counterpart){
 const m=structuredClone(original);m.analysis_control||={};
 // Pinned native_defaults.py applies exactly these defaults for both adapters.
 for(const key of ['self_weight','rigid_offsets','construction_stage','p_delta','rigid_floor']){
  if(key==='rigid_floor'&&(m.stories||[]).some(s=>s.rigid_diaphragm===true))continue;
  if(m.analysis_control[key]===undefined||m.analysis_control[key]===null)m.analysis_control[key]=false;
 }
 if(!['self_weight','rigid_offsets','construction_stage','p_delta','rigid_floor'].every(k=>m.analysis_control[k]===false))return m;
 for(const material of m.materials){
  const grade=String(material.grade||material.name||'').toUpperCase();
  if(material.E===206000&&material.nu===.3&&['Q235','Q355'].includes(grade)&&material.fy===Number(grade.slice(1)))delete material.fy;
 }
 for(const s of m.sections){
  const nominal=counterpart.sections.find(t=>['A','Iy','Iz','J'].every(k=>near(s.properties?.[k],t.properties?.[k])));
  if(!nominal)continue;
  for(const [key,value]of Object.entries({width:nominal.shape?.B,height:nominal.shape?.H}))if(near(s[key],value))delete s[key];
  if(nominal.shape?.kind==='rectangular')for(const key of ['Asy','Asz'])
   if(nominal.properties?.[key]===undefined&&near(s.properties?.[key],5*s.properties.A/6))delete s.properties[key];
 }
 return m;
}
module.exports={commercialStaticView};
