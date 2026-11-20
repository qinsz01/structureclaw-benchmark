'use strict';
// The answer selects only catalogue IDs. Native responses are read exclusively
// from verified providers; independent Python mechanics cannot create evidence.
const {spawnSync}=require('node:child_process'),path=require('node:path'),crypto=require('node:crypto');
const engineering=require('./engineering-metrics-v36.cjs');
const cache=new Map(),root=path.resolve(__dirname,'../..');
const assert=(ok,message)=>{if(!ok)throw Error(message);};
const close=(a,b,absolute=1e-8)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=absolute+1e-6*Math.abs(b);
function resolve(reference,choice){
 assert(choice&&Object.keys(choice).sort().join(',')==='G0,G1,G2,G3','Exactly four issued design groups required');
 for(const [g,id]of Object.entries(choice))assert(reference.designCatalogues[g]?.some(o=>o.id===id),'Unissued design choice');
 const ref=structuredClone(reference);for(const key of ['truths','modelBases','optimizationProof','optimumCost','costLowerBound'])delete ref[key];
 const input=JSON.stringify({reference:ref,choice}),key=crypto.createHash('sha256').update(input).digest('hex');
 if(cache.has(key))return cache.get(key);
 const python=process.env.SCLAW_V36_REFERENCE_PYTHON;assert(python&&path.isAbsolute(python),'Pinned maintainer Python required for C/M scoring');
 const result=spawnSync(python,['-m','scripts.research300_v3.resolve_design_v6'],{cwd:root,input,encoding:'utf8',maxBuffer:256*1024*1024,
  env:{...process.env,OPENBLAS_NUM_THREADS:'1',OMP_NUM_THREADS:'1',PYTHONDONTWRITEBYTECODE:'1'}});
 assert(!result.error&&result.status===0,'Independent C/M design evaluation failed: '+(result.error?.message||result.stderr||'exit '+result.status));
 const truth=JSON.parse(result.stdout);cache.set(key,truth);return truth;
}
function providers(ref,truth,answer,jobs,helpers){
 const models=truth.models,roles=Object.keys(models),ps={};
 assert(Object.keys(answer.jobIdsByModel||{}).sort().join(',')===roles.sort().join(','),'Executed C/M model roles differ');
 for(const role of roles){
  if(ref.engineeringPrecision){models[role].metadata||={};models[role].metadata.humanReading=true;}
  const ids=answer.jobIdsByModel[role];assert(Array.isArray(ids)&&ids.length&&new Set(ids).size===ids.length,'Unique nonempty model job group required');
  const group=ids.map(id=>{const job=jobs.find(j=>j.jobId===id);assert(job,'Untrusted C/M evidence ID');return job;});
  ps[role]=require('./matching-providers-v36.cjs').matchingProviders(models[role],ref.requirements[role+'Selections'],group,helpers.provider);
  assert(new Set(ps[role].map(p=>p.job.jobId)).size===ids.length,'Extraneous C/M structural evidence');
 }
 const rigid=ref.integration==='rigid',roleProviders={};
 for(const role of ['primary','upper']){
  if(rigid){const map=ref.combinedMapping[role==='upper'?'U':'P'];
   roleProviders[role]=ps.combined.map(p=>({selection:p.selection,read(loc,c){return p.read({...loc,id:map[loc.kind==='node'?'nodes':'elements'][loc.id]},c);}}));
  }else if(role==='primary')roleProviders.primary=ps.primary;
  else roleProviders.upper=ref.primaryTemplate.load_combinations.map(combo=>({selection:{kind:'combination',id:combo.id},read(loc,c){
   return Object.entries(combo.factors).reduce((sum,[id,f])=>sum+f*ps.upper.find(p=>p.selection.id===id).read(loc,c),0);
  }}));
 }
 return {ps,roleProviders};
}
function observe(ref,answer,jobs,helpers){
 const truth=resolve(ref,answer.design);
 const nativeClose=ref.engineeringPrecision?((a,b,abs=1e-7)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=Math.max(abs,abs>=1e-6?1e-4:abs>=1e-8?1e-7:1e-8)+.005*Math.abs(b)):close;
 // Reject invalid declarations before expensive native station comparisons.
 // A passing answer still needs every protected observation below.
 assert(answer.feasible===true&&truth.feasible,'C/M requires a feasible code design');
 assert(answer.cost&&['CNY','RMB'].includes(answer.cost.unit)&&close(answer.cost.value,truth.cost,.0050001),'Cost differs from physical material quantities and issued prices');
 assert(Number.isFinite(ref.costLowerBound)&&ref.costLowerBound>0&&ref.optimumCost===ref.costLowerBound,'Missing exact finite-domain cost certificate');
 assert(truth.cost<=1.03*ref.costLowerBound+1e-7,'Design cost exceeds 1.03 times certified optimum');
 const {ps,roleProviders}=providers(ref,truth,answer,jobs,helpers),metrics={};
 const rigid=ref.integration==='rigid';
 for(const [key,spec]of Object.entries(ref.metricSpecifications)){
  const model=ref[spec.role+'Template'],all=engineering.rows(model,roleProviders[spec.role],spec),actual=engineering.maximum(all),expected=truth.metrics[key];
  assert(nativeClose(actual.value,expected.value,1e-10),'Native displacement constraint differs from independent mechanics');metrics[key]=actual;
 }
 const required=rigid?ps.combined:ps.upper;
 assert(Array.isArray(answer.transfers)&&answer.transfers.length===required.length,'Complete interface report required');
 for(const p of required){
  const block=answer.transfers.filter(b=>b.selection?.kind===p.selection.kind&&b.selection?.id===p.selection.id);
  assert(block.length===1&&Array.isArray(block[0].values)&&block[0].values.length===ref.interface.length,'Unique complete interfaces required per selection');
  for(const link of ref.interface){
   const row=block[0].values.filter(v=>v.upperSupport===link.upperSupport&&v.primaryJoint===link.primaryJoint);
   const expected=truth.transfer.find(t=>t.selection.kind===p.selection.kind&&t.selection.id===p.selection.id)?.values.find(v=>v.upperSupport===link.upperSupport&&v.primaryJoint===link.primaryJoint);
   assert(row.length===1&&expected,'Unique issued interface identity required');
   const loc={kind:'node',id:rigid?ref.combinedMapping.P.nodes[link.primaryJoint]:link.upperSupport};
   for(const c of rigid?['ux','uz']:['fx','fz']){
    const value=p.read(loc,rigid?c:c==='fx'?'Fx':'Fz');
    assert(nativeClose(value,expected[c],rigid?1e-8:1e-6)&&nativeClose(row[0][c],value,rigid?1e-8:1e-6),'Signed native interface report differs');
   }
  }
 }
 // Every norm/check station, including stationary points inside a member, is
 // compared with the independent calculation. No reported utilization can
 // override these actual native observations.
 for(const check of truth.nativeChecks){
  const p=roleProviders[check.role].find(p=>p.selection.id===check.selection.id&&p.selection.kind===check.selection.kind);
  assert(p,'Missing native checking selection');
  const member=ref[check.role+'Template'].elements.find(e=>e.id===check.location.id);
  assert(member,'Unissued native checking member');
  const axialOnly=['truss','brace'].includes(member.type);
  for(const [c,value]of Object.entries(check.values)){
   // The designated truss element reports only its axial action. Its other
   // constitutive actions vanish identically; do not request absent beam
   // response fields or manufacture native values for them.
   if(axialOnly&&c!=='N'){assert(close(value,0,1e-7),'Nonaxial reference action on an axial-only member');continue;}
   assert(nativeClose(p.read(check.location,c),value,1e-6),'Native member check differs: '+check.role+' '+check.location.id+' '+c);
  }
 }
 return {metrics,cost:truth.cost,utilizations:truth.utilizations};
}
function oracleAnswer(ref,jobs,groups,helpers){
 const truth=resolve(ref,ref.truths[0].choice),a={design:truth.choice,feasible:true,cost:{value:truth.cost,unit:'CNY'},jobIdsByModel:groups,transfers:[]};
 const {ps}=providers(ref,truth,a,jobs,helpers),rigid=ref.integration==='rigid';
 for(const p of rigid?ps.combined:ps.upper)a.transfers.push({selection:p.selection,values:ref.interface.map(link=>{
  const loc={kind:'node',id:rigid?ref.combinedMapping.P.nodes[link.primaryJoint]:link.upperSupport};
  return {...link,...Object.fromEntries((rigid?['ux','uz']:['fx','fz']).map(c=>[c,p.read(loc,rigid?c:c==='fx'?'Fx':'Fz')]))};
 })});return a;
}
module.exports={resolve,observe,oracleAnswer};
