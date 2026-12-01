'use strict';
// Native action superposition permits engineering combination names and
// removes the former internal interface-report contract from the question.
const base=require('./evaluate-design-v310.cjs');
const engineering=require('./engineering-metrics-v37.cjs');
const assert=(ok,message)=>{if(!ok)throw Error(message);};
const close=(a,b,absolute=1e-7,relative=.005)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=absolute+relative*Math.abs(b);
const designation=s=>String(s).toLowerCase().replace(/[×*]/g,'x').replace(/[\s·_-]/g,'');
function notePresent(value,nested=false){
 if(typeof value==='string')return value.trim().length>0;
 if(nested&&(typeof value==='boolean'||typeof value==='number'&&Number.isFinite(value)))return true;
 return value!==null&&typeof value==='object'&&Object.values(value).some(v=>notePresent(v,true));
}
function carriesAction(load){
 const keys=['fx','fy','fz','mx','my','mz','wx','wy','wz','wx_start','wx_end','wy_start','wy_end','wz_start','wz_end','ux','uy','uz','rx','ry','rz'];
 return keys.some(k=>typeof load[k]==='number'&&load[k]!==0)||(load.points||[]).some(carriesAction);
}
function choice(ref,design){
 const result={};assert(design&&typeof design==='object','Section schedule required');
 for(const [group,mark]of Object.entries(ref.humanGroupNames)){
  const value=design[mark];assert(value!==undefined,'Missing section group '+mark);
  const rows=ref.designCatalogues[group];let matches;
  if(rows[0].material==='steel')matches=rows.filter(o=>designation(o.id)===designation(value));
  else if(value&&typeof value==='object')matches=rows.filter(o=>{
   const b=Number(value.b),h=Number(value.h);
   return o.material==='mixed'?o.widthMM===b&&o.depthMM===h&&designation(o.brace)===designation(value.brace):o.id===`RC-${b}x${h}`;
  });
  else matches=rows.filter(o=>o.id===value);
  assert(matches?.length===1,'Unissued or ambiguous section choice for '+mark);result[group]=matches[0].id;
 }
 assert(Object.keys(design).length===Object.keys(result).length,'Unexpected section group');return result;
}
function providers(ref,truth,answer,jobs,provider){
 const roles=Object.keys(truth.models),out={};
 assert(Object.keys(answer.jobIdsByModel||{}).sort().join(',')===roles.sort().join(','),'Report jobs for each calculation model');
 for(const role of roles){
  const ids=answer.jobIdsByModel[role];assert(Array.isArray(ids)&&ids.length&&new Set(ids).size===ids.length,'Actual unique final-design job IDs required');
  const group=ids.map(id=>{const j=jobs.find(j=>j.jobId===id);assert(j,'Unknown protected job');return j;});
  const model=structuredClone(truth.models[role]);model.metadata||={};model.metadata.humanReading=true;
  const cache=new Map();
  const get=selection=>{
   const key=selection.kind+':'+selection.id;
   if(!cache.has(key))cache.set(key,provider(model,selection,group));return cache.get(key);
  };
  const combinations=model.load_combinations||[];
  out[role]={get,combo(selection){
   try{return get(selection);}catch(error){
    if(selection.kind!=='combination')throw error;
    const combo=combinations.find(c=>c.id===selection.id);assert(combo,'Undeclared required combination');
    const terms=Object.entries(combo.factors).filter(([id,f])=>f!==0&&model.load_cases.find(c=>c.id===id)?.loads.some(carriesAction)).map(([id,f])=>[get({kind:'case',id}),f]);
    return {selection,read:(location,component)=>terms.reduce((sum,[p,f])=>sum+f*p.read(location,component),0)};
   }
  }};
 }
 const byRole={};
 for(const role of ['primary','upper']){
  const rigid=ref.integration==='rigid',pool=out[rigid?'combined':role];
  byRole[role]=ref.primaryTemplate.load_combinations.map(c=>{
   const p=pool.combo({kind:'combination',id:c.id});if(!rigid)return p;
   const map=ref.combinedMapping[role==='primary'?'P':'U'];
   return {selection:p.selection,read:(loc,comp)=>p.read({...loc,id:map[loc.kind==='node'?'nodes':'elements'][loc.id]},comp)};
  });
 }
 Object.defineProperty(byRole,'nativePrimary',{value:out.primary,enumerable:false});
 return byRole;
}
function observe(ref,answer,jobs,{provider,nativeRootUZ}){
 const selected=choice(ref,answer.design),truth=base.resolve(ref,selected);
 assert(truth.feasible,'Selected sections fail a required engineering check');
 assert(Number.isFinite(ref.costLowerBound)&&ref.costLowerBound>0&&ref.optimumCost===ref.costLowerBound,'Certified design optimum required');
 assert(truth.cost<=1.03*ref.costLowerBound+1e-7,'Cost exceeds 1.03 times the certified optimum');
 assert(answer.cost&&['CNY','RMB'].includes(answer.cost.unit)&&close(answer.cost.value,truth.cost,.005001,.001),'Reported cost differs from selected material quantities');
 assert(notePresent(answer.calculationNote),'Governing actions and principal calculation results required');
 const ps=providers(ref,truth,answer,jobs,provider);
 for(const [name,spec]of Object.entries(ref.metricSpecifications)){
  const observed=engineering.maximum(engineering.rows(ref[spec.role+'Template'],ps[spec.role],spec));
  assert(close(observed.value,truth.metrics[name].value,1e-8),'Native displacement check differs from independent mechanics: '+name);
 }
 const actionScales={};
 for(const check of truth.nativeChecks)for(const [component,value]of Object.entries(check.values)){
  const key=check.role+':'+(['N','V2','V3'].includes(component)?'force':'moment');
  actionScales[key]=Math.max(actionScales[key]||0,Math.abs(value));
 }
 for(const check of truth.nativeChecks){
  const p=ps[check.role].find(p=>p.selection.id===check.selection.id);
  const member=ref[check.role+'Template'].elements.find(e=>e.id===check.location.id);
  for(const [component,value]of Object.entries(check.values)){
   if(['truss','brace'].includes(member.type)&&component!=='N'){assert(Math.abs(value)<1e-7,'Nonaxial action on an axial-only bar');continue;}
   // Permitted input rounding moves zero-force stations and load jumps.
   // Use 0.1% of the role's same-dimension action envelope as an absolute
   // floor (at least 1 N / 1 N.m); retain the separate strict input checks.
   const observed=p.read(check.location,component);
   const scale=actionScales[check.role+':'+(['N','V2','V3'].includes(component)?'force':'moment')];
   assert(close(observed,value,Math.max(1e-3,.001*scale)),'Native member action differs: '+check.role+' '+check.location.id+' '+component+'; actual='+observed+', expected='+value);
  }
 }
 const nativeContinuous=ref.normativeScope?.primaryCantileverDeflection?(assert(typeof nativeRootUZ==='function','PROTECTED_NATIVE_ROOTUZ_CALLBACK_REQUIRED'),nativeRootUZ(ref,truth,ps.nativePrimary)):undefined;
 return {cost:truth.cost,utilizations:truth.utilizations,metrics:truth.metrics,nativeContinuous};
}
function oracleAnswer(ref,jobs,groups){
 const truth=ref.truths[0],design={};
 for(const [g,name]of Object.entries(ref.humanGroupNames)){
  const o=ref.designCatalogues[g].find(o=>o.id===truth.choice[g]);
  if(o.material==='steel')design[name]=o.id.replace('-','');
  else if(o.material==='mixed')design[name]={b:o.widthMM,h:o.depthMM,brace:o.brace.replace('-','')};
  else {const m=o.id.match(/^RC-(\d+)x(\d+)$/);design[name]={b:Number(m[1]),h:Number(m[2])};}
 }
 return {design,cost:{value:truth.cost,unit:'CNY'},jobIdsByModel:groups,
  calculationNote:JSON.stringify({governing:truth.metrics,utilizations:truth.utilizations})};
}
module.exports={choice,providers,observe,oracleAnswer,notePresent,carriesAction};
