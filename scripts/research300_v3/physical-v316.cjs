'use strict';
// Comparison spellings only: protected models and native results are untouched.
const previous=require('./physical-v311.cjs');
const numeric=require('./commercial-numeric-view-v310.cjs');
const near=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-14+.001*Math.abs(b);
const off=v=>v===undefined||v===null||v===false;
const controls=m=>['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(m.analysis_control?.[k]));
const simple=m=>controls(m)&&!['rigid_links','constraints','diaphragms'].some(k=>m[k]&&Object.keys(m[k]).length);
function axialSpellings(original,counterpart,options={}){
 if(options.humanReading!==true||options.analysisOnly!==true||options.codeDesignInactiveTorsion===true||
  ![undefined,'OpenSees'].includes(options.engine)||![undefined,'static'].includes(options.analysis)||
  ![original,counterpart].every(m=>simple(m)&&m.elements?.length&&m.elements.every(e=>['truss','brace'].includes(e.type))))return {model:original,changed:false};
 const m=structuredClone(original);let changed=false;
 for(const s of m.sections){
  if(!m.elements.some(e=>e.section===s.id)||!s.properties)continue;
  const p=s.properties;
  // Existing explicit canonical fields prevail; aliases must agree, not overwrite.
  for(const [alias,key]of [['area','A'],['iy','Iy'],['iz','Iz'],['j','J']])
   if(p[alias]!==undefined&&near(p[alias],p[key])){delete p[alias];changed=true;}
  const candidate={...p,Iy:p.Iy??p.I_strong,Iz:p.Iz??p.I_weak};
  const nominal=counterpart.sections.find(t=>['A','Iy','Iz','J'].every(k=>near(candidate[k],t.properties?.[k])))||
   counterpart.sections.find(t=>Object.keys(p).length===1&&near(p.A,t.properties?.A)&&
    t.shape?.kind==='rectangular'&&near(s.extra?.b_mm,t.shape.B)&&near(s.extra?.h_mm,t.shape.H)&&
    near(p.A,s.extra.b_mm*s.extra.h_mm*1e-6));
  if(!nominal)continue;
  for(const [alias,key]of [['I_strong','Iy'],['I_weak','Iz']])if(p[alias]!==undefined&&near(p[alias],nominal.properties?.[key])&&
    (p[key]===undefined||near(p[key],p[alias]))){if(p[key]===undefined)p[key]=p[alias];delete p[alias];changed=true;}
  const B=nominal.shape?.B,H=nominal.shape?.H;
  for(const [key,value]of [['width',B],['height',H]])if(near(s[key],value)){delete s[key];changed=true;}
  if(s.extra){
   for(const [key,value]of [['b_mm',B],['h_mm',H]])if(near(s.extra[key],value)){delete s.extra[key];changed=true;}
   if(s.extra.axial_only===true){delete s.extra.axial_only;changed=true;}
   if(!Object.keys(s.extra).length)delete s.extra;
  }
 }
 return {model:changed?m:original,changed};
}
function commercialSpellings(actual,expected,options={}){
 if(options.humanReading!==true||options.analysisOnly!==true||options.codeDesignInactiveTorsion===true||
  options.engine!=='PKPM'||options.analysis!=='static'||![actual,expected].every(numeric.domain))return {actual,expected,changed:false};
 const a=structuredClone(actual);let changed=false;
 for(const s of a.sections){
  if(!actual.elements.some(e=>e.section===s.id)||!numeric.numeric(s))continue;
  const nominal=expected.sections.find(t=>['A','Iy','Iz','J'].every(k=>near(s.properties?.[k],t.properties?.[k]))&&
   (numeric.numeric(t)||t.type==='rectangular'&&t.shape?.kind==='rectangular'&&t.shape.B>0&&t.shape.H>0));
  if(!nominal)continue;
  const target=nominal.type==='rectangular'?'rectangular':'general';
  if(s.type!==target){s.type=target;changed=true;}
 }
 return {actual:changed?a:actual,expected,changed};
}
function physical(actual,expected,options={},rawPair){
 const aa=axialSpellings(actual,expected,options),bb=axialSpellings(expected,actual,options);
 const c=commercialSpellings(aa.model,bb.model,options);
 let result=previous.physical(c.actual,c.expected,options,rawPair);
 // A complete physical match still precedes every native-selection lookup.
 // Missing single-term unit combinations add no mechanical input; map them
 // to their verified actual basic case, never to an invented native result.
 if(!result.pass&&options.humanReading===true&&options.analysisOnly===true&&options.analysis==='static'&&
  ['PKPM','YJK'].includes(options.engine)&&[c.actual,c.expected].every(simple)){
  const without=m=>({...m,load_combinations:[]});
  const seed=previous.physical(without(c.actual),without(c.expected),options,rawPair);
  if(seed.pass){
   const aliases={},retained=[];
   for(const combination of c.expected.load_combinations||[]){
    const entries=Object.entries(combination.factors||{}),terms=entries.map(([id,f])=>[seed.diagnostics.caseMapping?.[id],f]);
    const present=(c.actual.load_combinations||[]).some(a=>Object.keys(a.factors||{}).length===terms.length&&terms.every(([id,f])=>id!==undefined&&a.factors[id]===f));
    if(!present&&entries.length===1&&entries[0][1]===1&&terms[0][0]!==undefined&&
      (c.actual.load_cases||[]).some(a=>a.id===terms[0][0]))aliases[combination.id]=terms[0][0];
    else retained.push(combination);
   }
   if(Object.keys(aliases).length){
    const unitResult=previous.physical(c.actual,{...c.expected,load_combinations:retained},options,rawPair);
    if(unitResult.pass)result={...unitResult,diagnostics:{...unitResult.diagnostics,
      combinationMapping:{...unitResult.diagnostics.combinationMapping,...aliases},verifiedUnitCombinationCaseAliases:aliases}};
   }
  }
 }
 return {...result,diagnostics:{...result.diagnostics,...(aa.changed||bb.changed?{verifiedAxialSectionSpellings:true}:{}),
  ...(c.changed?{mixedExplicitCommercialSectionSpellings:true}:{})}};
}
module.exports={...previous,physical,axialSpellings,commercialSpellings};
