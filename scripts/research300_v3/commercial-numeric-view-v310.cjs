'use strict';
// Disposable comparison spelling only. The fixed PKPM native contract compiles
// a shape-free numeric section using the same A/Iy/Iz/J and Asy=Asz=5A/6 as an
// explicit rectangle. Never erase an actual shape, extra field or property.
const finitePositive=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
function numeric(section){
 if(!['custom','general'].includes(section.type)||section.shape!=null||section.standard_steel_name||Object.keys(section.extra||{}).length)return false;
 if(['width','height','thickness','diameter','I','Iyy','Izz','A','Iy','Iz','J','Asy','Asz'].some(k=>section[k]!=null))return false;
 const p=section.properties;
 return p&&Object.keys(p).every(k=>['A','Iy','Iz','J','Asy','Asz'].includes(k))&&['A','Iy','Iz','J'].every(k=>finitePositive(p[k]))&&['Asy','Asz'].every(k=>p[k]===undefined||finitePositive(p[k])&&Math.abs(p[k]-5*p.A/6)<=1e-12*Math.abs(5*p.A/6));
}
function domain(model){
 return model&&['2d','3d'].includes(model.coordinate_system?.dimension)&&Array.isArray(model.sections)&&Array.isArray(model.elements)&&model.elements.length>0&&model.elements.every(e=>['beam','column'].includes(e.type)&&!e.offsets&&!e.releases)&&['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>model.analysis_control?.[k]===false)&&!['rigid_links','constraints','diaphragms'].some(k=>model[k]&&Object.keys(model[k]).length);
}
function numericCommercialPair(actual,expected,options={}){
 const unchanged=()=>({actual,expected,changed:false});
 // Only PKPM has the source-level calibration and actual compiler proof in
 // this proposal. Do not extend to YJK, OpenSees, dynamic or code-design tasks.
 if(options.humanReading!==true||options.engine!=='PKPM'||options.analysis!=='static'||options.analysisOnly!==true||options.codeDesignInactiveTorsion===true||!domain(actual)||!domain(expected))return unchanged();
 const expectedUsed=new Set(expected.elements.map(e=>e.section));
 if(!expected.sections.filter(s=>expectedUsed.has(s.id)).every(s=>s.type==='rectangular'&&s.shape?.kind==='rectangular'&&finitePositive(s.shape.B)&&finitePositive(s.shape.H)&&['A','Iy','Iz','J'].every(k=>finitePositive(s.properties?.[k]))))return unchanged();
 const actualUsed=new Set(actual.elements.map(e=>e.section)),indices=[];
 for(let i=0;i<actual.sections.length;i++)if(actualUsed.has(actual.sections[i].id)&&numeric(actual.sections[i]))indices.push(i);
 if(!indices.length)return unchanged();
 const a=structuredClone(actual);for(const i of indices)a.sections[i].type='rectangular';
 return {actual:a,expected,changed:true,sections:indices.map(i=>actual.sections[i].id)};
}
module.exports={numericCommercialPair,numeric,domain};
