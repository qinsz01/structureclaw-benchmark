'use strict';
// A quarter turn plus paired principal-property interchange preserves the
// same global elastic tensor. Raw model and result axes remain untouched.
function canonicalSectionAxes(original){
 const model=structuredClone(original);
 if(!(model.coordinate_system?.dimension==='3d'||model.coordinate_system?.dimension==='2d'&&model.coordinate_system?.plane==='xz')||
  !['self_weight','rigid_floor','p_delta','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(model.analysis_control?.[k]))||
  !(model.load_cases||[]).every(c=>(c.loads||[]).every(l=>[undefined,'global'].includes(l.reference_frame))))return {model,changed:false};
 let changed=false;
 for(const s of model.sections){
  const p=s.properties,assigned=model.elements.filter(e=>e.section===s.id);
  if(!p||!['A','Iy','Iz','J'].every(k=>Number.isFinite(p[k])&&p[k]>0)||p.Iy>=p.Iz||
   Object.keys(p).some(k=>!['A','Iy','Iz','J','Asy','Asz'].includes(k))||
   !assigned.length||assigned.some(e=>!['beam','column'].includes(e.type)||e.releases||e.offsets)||
   s.shape&&s.shape.kind!=='rectangular')continue;
  [p.Iy,p.Iz]=[p.Iz,p.Iy];
  if(p.Asy!==undefined||p.Asz!==undefined)[p.Asy,p.Asz]=[p.Asz,p.Asy];
  if(s.shape)[s.shape.B,s.shape.H]=[s.shape.H,s.shape.B];
  for(const e of assigned)e.rotation_angle=(e.rotation_angle||0)+90;
  changed=true;
 }
 return {model,changed};
}
module.exports={canonicalSectionAxes};
