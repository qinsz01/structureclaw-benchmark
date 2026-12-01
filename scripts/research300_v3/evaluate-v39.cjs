// v3.9: qualified physical representations, signed report bases and bound report review.
// All frozen v3.8 predicates remain in force outside that proven domain.
// v3.6: independent v3.5 copy; per-metric ULS/SLS selection domains.
// v3.4 dependency-aware linear-static reuse; v3.2 remains frozen for replay.
// v3.1 review of full-suite evidence; frozen predecessor evaluate.cjs SHA256 d4c23fa2f4832a712cfb2e18f11c5575c2d7a9aeb7dd4fca416f76cb8b4b543c.
'use strict';
// Protected native jobs are evidence. Independent truth is never used to
// synthesize the observed response or to repair a candidate's physical input.
const v2=require("../research300_v2/evaluate.cjs");
const pilot=require("../pilot30/evaluate.cjs");
const {readQuantity,UNITS}=require("../../lib/requested-quantities.cjs");
const {selectAnalysisResult,selectionKey}=require("../../lib/result-selection.cjs");
const {readNativeStation,axes,samePosition}=require("../../lib/commercial-stations.cjs");
const {axesFor}=require("../../lib/physical-model-fidelity.cjs");
const engineering=require("./engineering-metrics-v37.cjs");
const {endCutView}=require("./end-cut-v35.cjs");
const {activePwlModel}=require("./active-pwl-v35.cjs");
const clone=structuredClone,finite=x=>typeof x==='number'&&Number.isFinite(x);
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),util=require('node:util');
const assert=(pass,message)=>{if(!pass)throw Error(message);};
const close=(a,b,absolute=1e-8,relative=1e-6)=>finite(a)&&finite(b)&&Math.abs(a-b)<=absolute+relative*Math.abs(b);
const units={'1':['ratio',1],'%':['ratio',.01],MPa:['stress',1],m:['length',1],mm:['length',.001],kN:['force',1],N:['force',.001],
 'kN.m':['moment',1],'kN*m':['moment',1],'kN·m':['moment',1],'N.m':['moment',.001],
 'kN.mm':['moment',.001],'N.mm':['moment',1e-6],'m^3':['volume',1],m3:['volume',1],tonne:['mass',1],kg:['mass',.001]};
function convert(row,to){assert(row&&finite(row.value)&&units[row.unit]&&units[to]&&units[row.unit][0]===units[to][0],'Finite, dimensionally correct value/unit required');return row.value*units[row.unit][1]/units[to][1];}
function emptyDefaults(model){
 const m={...model};for(const key of ['wall_openings','slab_openings'])if(Array.isArray(m[key])&&m[key].length===0)delete m[key];
 if(m.extensions&&typeof m.extensions==='object'&&!Array.isArray(m.extensions)&&Object.keys(m.extensions).length===0)delete m.extensions;return m;
}
function physical(actual,expected,analysis='static',engine='OpenSees',parameters={}){
 return require("./physical-v39.cjs").physical(engine==='OpenSees'?activePwlModel(actual):actual,engine==='OpenSees'?activePwlModel(expected):expected,{analysis,engine,parameters,humanReading:expected.metadata?.humanReading===true,analysisOnly:true});
}
const explicitZeroOffsets=e=>e.offsets&&typeof e.offsets==='object'&&!Array.isArray(e.offsets)
 &&Object.keys(e.offsets).every(k=>['i_x','i_y','i_z','j_x','j_y','j_z'].includes(k)&&e.offsets[k]===0);
const interiorRecoveryCache=new WeakMap();

function evidenceViews(jobs){return jobs.map(job=>{
 const model=emptyDefaults(job.state.model),result=job.state.analysisResult;
 if(!result)return {...job,state:{...job.state,model}};
 const results={};for(const [key,record]of Object.entries(result.results||{})){
  let data=record.data;
  // Repair only the omitted schema default in a disposable postprocessing view.
  // Raw solver output, protected model and declared non-SI behavior stay intact.
  if(!Object.hasOwn(model,'unit_system')&&job.engine==='OpenSees'
   &&data.memberResponses?.some(r=>r.state==='unavailable'&&['units','mesh'].includes(r.reason))){
   const selection=record.selection||{kind:key.slice(0,key.indexOf(':')),id:key.slice(key.indexOf(':')+1)};
   const factors=selection.kind==='case'?{[selection.id]:1}:model.load_combinations?.find(c=>c.id===selection.id)?.factors;
   data={...data,memberResponses:require("./native-recovery-v34/member-response-query.cjs").recoverAnalysisMembers({...model,unit_system:'SI'},data,'OpenSees',factors)};
  }
  const affected=model.elements.some(e=>explicitZeroOffsets(e)&&data.memberResponses?.some(r=>r.id===e.id&&r.state==='interpolated'&&r.reason==='consistency'));
  if(affected&&!data.memberStations){
   assert(data.meta?.forceConvention==='element-end-resisting-actions','Explicit native end-action convention required');
   const stations={},lengths={};
   for(const element of model.elements){
    const row=data.memberResponses?.find(r=>r.id===element.id);if(!row||!['recovered','interpolated'].includes(row.state))continue;const localAxes=axes(row.axes),expectedAxes=axesFor(model,element);
    assert(localAxes.every((a,i)=>a.every((v,j)=>Math.abs(v-expectedAxes[i][j])<1e-9)),'Native end cut axes differ');
    lengths[element.id]=length(model,element);
    if(row.state==='recovered')stations[element.id]=row.samples.filter(s=>['left','right','continuous'].includes(s.side)).map(s=>({positionM:s.x,side:s.side,referenceFrame:'element-local',localAxes,components:{N:s.N,Vy:s.V2,Vz:s.V3,T:s.T,My:s.M2,Mz:s.M3}}));
    else if(explicitZeroOffsets(element)&&row.state==='interpolated'&&row.reason==='consistency'){
     const force=data.forces?.[element.id];assert(force?.responseCoordinateConvention==='global-xyz'&&force.referenceFrame==='element-local'&&force.source?.kind==='solver-direct','Direct, explicitly framed solver end actions required');
     const end=(values,sign)=>{const names={N:'N',Vy:'V2',Vz:'V3',T:'T',My:'M2',Mz:'M3'},out={};for(const [to,from]of Object.entries(names)){assert(finite(values?.[from]),'Complete native end vector required');out[to]=sign*values[from];}return out;};
     stations[element.id]=[{positionM:0,side:'right',referenceFrame:'element-local',localAxes,components:end(force.n1,-1)},
      {positionM:lengths[element.id],side:'left',referenceFrame:'element-local',localAxes,components:end(force.n2,1)}];
    }
   }
   // These are exact solver end cuts, not a recovered/interpolated curve.
   // The protected original state and its checksum are never modified.
   const execution=data.meta?.execution;
   assert(execution?.executed===true&&execution.analysisReturnCode===0&&execution.constitutiveModel==='linear-elastic'&&execution.solverConfiguration?.algorithm==='Linear','Verified completed linear static native execution required');
   assert(typeof record.meta?.modelHash==='string'&&typeof record.meta?.settingsHash==='string','Protected physical/settings identity required');
   data={...data,memberStations:stations,memberLengths:lengths,forceSemantics:'simultaneous-signed-stations',
    nativeContext:{engine:'OpenSees',engineVersion:data.meta.solverVersion,physicalModelHash:record.meta.modelHash,
     stiffnessHash:crypto.createHash('sha256').update(JSON.stringify([model.materials,model.sections,model.elements])).digest('hex'),settingsHash:record.meta.settingsHash,
     effectiveSettingsVerified:true,stationConventionsVerified:true,linearStatic:true},
    endCutEvidence:'solver-direct end resisting vector; i face negated, j face retained; empty offsets only'};
  }
  results[key]={...record,data};
 }
 return {...job,state:{...job.state,model,analysisResult:{...result,results}}};
});}
function activeView(model,selection,allowPoint=false){
 const m=clone(model),factors=selection.kind==='case'?{[selection.id]:1}:m.load_combinations.find(c=>c.id===selection.id)?.factors;
 assert(factors,'Undeclared executed selection');
 const loads=[];for(const [id,factor]of Object.entries(factors)){
  assert(finite(factor),'Invalid combination factor');const c=m.load_cases.find(c=>c.id===id);assert(c,'Missing selected load case');
  if(!factor)continue;
  for(const load of c.loads){
   assert(['nodal','distributed','displacement',...(allowPoint?['point','settlement']:[])].includes(load.type),'Issued nodal, distributed or support-displacement mechanical loads required');
   const row=clone(load);for(const k of ['fx','fy','fz','mx','my','mz','wx','wy','wz','wx_start','wx_end','wy_start','wy_end','wz_start','wz_end','ux','uy','uz','rx','ry','rz'])if(row[k]!==undefined)row[k]*=factor;
   if(row.distribution==='piecewise_linear')for(const p of row.points||[])for(const k of ['wx','wy','wz'])if(p[k]!==undefined)p[k]*=factor;
   if(Array.isArray(row.forces))row.forces=row.forces.map(v=>v*factor);
   row.id='active-'+loads.length;loads.push(row);
  }
 }
 m.load_cases=[{id:'ACTIVE',type:'other',loads}];m.load_combinations=[];return m;
}
function readMapped(job,q,mapping){
 if(q.location.kind!=='member')return readQuantity(job.state.analysisResult,q,mapping);
 if(mapping.humanReading){
  const e=mapping.referenceModel.elements.find(e=>e.id===q.location.id);
  if(e){const L=length(mapping.referenceModel,e);let x=q.location.positionM;
   if(Math.abs(x-L)<1e-9)x=L;else if(Math.abs(x)<1e-9)x=0;
   q={...q,location:{...q.location,positionM:x}};
  }
 }
 ({q,mapping}=endCutView(q,mapping));
 const selected=mapping.selectionMapping[selectionKey(q.selection)];
 const {data,record}=selectAnalysisResult(job.state.analysisResult,selected);
 if(data.memberStations)return readQuantity(job.state.analysisResult,q,mapping);
 let id=mapping.elementMapping?.[q.location.id]||q.location.id;
 const segments=mapping.elementSegments?.[q.location.id];
 if(segments?.length){
  const x=q.location.positionM,matching=segments.filter(s=>(x>=s.start||samePosition(x,s.start))&&(x<=s.end||samePosition(x,s.end)));
  const segment=q.location.side==='left'?matching[0]:matching.at(-1);assert(segment,'No physical member at cut');id=segment.id;
 }
 const row=data.memberResponses?.find(r=>r.id===id);
 if(row?.state==='truss'&&q.component==='N'&&mapping.humanReading){
  // Automatic axial-member gravity is applied at its two end nodes by the
  // pinned builder. Expand it before the existing constant-tension proof;
  // preserve the protected model and the strict signed station reader.
  const model=require('./human-gravity-v37.cjs').explicitSelfWeight(mapping.model);
  model.analysis_control||={};if(model.analysis_control.self_weight==null)model.analysis_control.self_weight=false;
  return readQuantity(job.state.analysisResult,q,{...mapping,model});
 }
 if(row?.state!=='recovered')return readQuantity(job.state.analysisResult,q,mapping);
 const e=job.state.model.elements.find(e=>e.id===id);assert(e,'Recovered cut lacks executed member');
 const actualAxes=axes(row.axes),modelAxes=axesFor(job.state.model,e);
 assert(actualAxes.every((a,i)=>a.every((v,j)=>Math.abs(v-modelAxes[i][j])<1e-9)),'Recovered cut axes differ from executed convention');
 let nativeSamples=row.samples.filter(s=>['left','right','continuous'].includes(s.side));
 let x=q.location.positionM,nativeSide=q.location.side;
 if(segments?.length){
  const matching=segments.filter(s=>(x>=s.start||samePosition(x,s.start))&&(x<=s.end||samePosition(x,s.end))),segment=nativeSide==='left'?matching[0]:matching.at(-1);
  const reverse=segment.orientation==='reversed';x=reverse?segment.end-x:x-segment.start;if(reverse)nativeSide=nativeSide==='left'?'right':'left';
 }else if(mapping.elementOrientation?.[q.location.id]==='reversed'){x=row.length-x;nativeSide=nativeSide==='left'?'right':'left';}
 const mappedPosition=x;
 if(mapping.humanReading&&mapping.referenceModel.load_cases.some(c=>c.loads.some(l=>l.type==='point'&&l.element===q.location.id&&samePosition(l.position,q.location.positionM)))){
  // A permitted millimetre change of an interior force position must retain
  // its left/right face. Sampling the old coordinate would cross the jump.
  const factors=selected.kind==='case'?{[selected.id]:1}:job.state.model.load_combinations.find(c=>c.id===selected.id)?.factors;
  const points=[...new Set(job.state.model.load_cases.filter(c=>factors?.[c.id]).flatMap(c=>c.loads.filter(l=>l.type==='point'&&l.element===id&&Math.abs(l.position-x)<=.001+1e-9).map(l=>l.position)))];
  if(points.length===1)x=points[0];
 }
 if(!nativeSamples.some(s=>samePosition(s.x,x)&&(s.side===nativeSide||s.side==='continuous'))){
  let cached=interiorRecoveryCache.get(data);if(!cached)interiorRecoveryCache.set(data,cached=new Map());
  const key=JSON.stringify([id,x,nativeSide]);let recovered=cached.get(key);
  if(!recovered){
   const factors=selected.kind==='case'?{[selected.id]:1}:job.state.model.load_combinations.find(c=>c.id===selected.id)?.factors;
   assert(factors,'Executed selection has no declared action factors');
   const query=mapping.humanReading?require("./human-native-query-v37.cjs").query:require("./native-recovery-v34/member-response-query.cjs").queryMemberResponse;
   recovered=query({... (mapping.humanReading?require("./physical-v39.cjs").zeroDefaults(job.state.model):job.state.model),unit_system:job.state.model.unit_system||'SI'},data,'OpenSees',id,x,nativeSide,factors);
   assert(recovered?.state==='recovered'&&recovered.method==='sampled','Exact interior native recovery unavailable; interpolation is not evidence');cached.set(key,recovered);
  }
  nativeSamples=[{...recovered.sample,x,side:nativeSide}];
 }
 if(x!==mappedPosition)nativeSamples=nativeSamples.filter(s=>samePosition(s.x,x)).map(s=>({...s,x:mappedPosition}));
 const samples=nativeSamples.map(s=>({positionM:s.x,side:s.side,referenceFrame:'element-local',localAxes:actualAxes,
  components:{N:s.N,Vy:s.V2,Vz:s.V3,T:s.T,My:s.M2,Mz:s.M3}}));
 const cut=readNativeStation({memberStations:{[id]:samples},memberLengths:{[id]:row.length}},q.location.id,q.location.positionM,q.location.side,mapping);
 const value=cut[{N:'N',V2:'Vy',V3:'Vz',T:'T',M2:'My',M3:'Mz'}[q.component]];
 const publicData={units:data.units||data.meta?.units||record.meta?.units,memberResponses:[{id:q.location.id,state:'recovered',samples:[{x:q.location.positionM,side:q.location.side,[q.component]:value}]}]};
 return readQuantity({results:{[selectionKey(q.selection)]:{selection:q.selection,data:publicData}}},q);
}
function strictStaticViews(ref,jobs){
 assert(jobs.length,'Actual static jobs missing');const maps=jobs.map(job=>{
  assert(job.verified&&job.engine===ref.engine&&job.state.analysisResult?.meta?.engineId==='builtin-'+ref.engine.toLowerCase(),'Verified designated-engine static job required');
  const result=physical(job.state.model,ref.model,'static',ref.engine);assert(result.pass,'Physical model differs: '+result.failures.join('; '));
  const selectionMapping=Object.fromEntries(ref.requests.map(q=>[selectionKey(q.selection),{kind:q.selection.kind,id:(q.selection.kind==='case'?result.diagnostics.caseMapping:result.diagnostics.combinationMapping)?.[q.selection.id]||q.selection.id}]));
  return {...result.diagnostics,model:job.state.model,referenceModel:ref.model,selectionMapping};
 });
 const views=jobs.map(job=>({...job,state:{...job.state,model:ref.model,analysisResult:{...job.state.analysisResult,results:{}}}})),groups=new Map();
 for(const q of ref.requests){const key=selectionKey(q.selection);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(q);}
 for(const [key,requests]of groups){let chosen=-1,values,last;
  for(let i=0;i<jobs.length;i++)try{
   const required=maps[i].selectionMapping[key];
   const alternatives=require('./unit-static-selection-v38.cjs').equivalentUnitSelections(jobs[i].state.model,required,jobs[i].state.analysisResult.results);
   let observed,selectionError;
   for(const selection of [required,...alternatives.filter(s=>selectionKey(s)!==selectionKey(required))]){
    const mapping={...maps[i],selectionMapping:{...maps[i].selectionMapping,[key]:selection}};
    try{observed=requests.map(q=>readMapped(jobs[i],{...q,unit:UNITS[q.component]},mapping));break;}catch(error){selectionError=error;}
   }
   if(!observed)throw selectionError||Error('No matching native static selection');
   chosen=i;values=observed;break;
  }catch(error){last=error;}
  assert(chosen>=0,'No actual job supplies '+key+': '+last?.message);
  const data={units:{displacement:'m',rotation:'rad',force:'kN',moment:'kN.m'},displacements:{},reactions:{},memberResponses:[]};
  for(let i=0;i<requests.length;i++){
   const q=requests[i],loc=q.location;if(loc.kind==='node'){
    const table=/^[ur]/.test(q.component)?data.displacements:data.reactions;(table[loc.id]||={})[q.component.toLowerCase()]=values[i];
   }else{
    let row=data.memberResponses.find(r=>r.id===loc.id);if(!row)data.memberResponses.push(row={id:loc.id,state:'recovered',samples:[]});
    let sample=row.samples.find(s=>s.x===loc.positionM&&s.side===loc.side);if(!sample)row.samples.push(sample={x:loc.positionM,side:loc.side});sample[q.component]=values[i];
   }
  }
  views[chosen].state.analysisResult.results[key]={selection:requests[0].selection,data};
 }
 return views;
}
// Reuse is limited to completed linear OpenSees runs. A complete current
// model must still occur among the protected reported executions. Each cached
// execution is checked against the actual active mechanical problem it serves.
function humanStaticViews(ref,jobs){
 assert(jobs.length,'Actual static jobs missing');
 const groups=new Map();
 for(const q of ref.requests){const key=selectionKey(q.selection);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(q);}
 const eligible=jobs.map(job=>{
  assert(job.verified&&job.engine==='OpenSees'&&job.state.analysisResult?.meta?.engineId==='builtin-opensees','Verified native OpenSees static job required');
  for(const record of Object.values(job.state.analysisResult.results||{})){
   const execution=record.data?.meta?.execution||record.data?.execution;
   assert(execution?.executed===true&&execution.analysisReturnCode===0&&execution.constitutiveModel==='linear-elastic'&&execution.solverConfiguration?.algorithm==='Linear'&&execution.solverConfiguration?.analysis==='Static','Completed linear static execution proof required');
  }
  const bySelection=new Map(),failures=[];for(const [key,requests]of groups)try{bySelection.set(key,provider(ref.model,requests[0].selection,[job],{unobservedTerminalRotations:!ref.requests.some(q=>q.location.kind==='node'&&q.component.startsWith('r')),sectionAxisEquivalence:true,analysisOnly:true}));}catch(error){failures.push(key+': '+error.message);}
  bySelection.failures=failures;return bySelection;
 });
 const views=jobs.map(job=>({...job,state:{...job.state,model:ref.model,analysisResult:{...job.state.analysisResult,results:{}}}}));
 for(const [key,requests]of groups){let chosen=-1,values,last;
  for(let i=0;i<jobs.length;i++)if(eligible[i].has(key))try{const p=eligible[i].get(key);values=requests.map(q=>p.read(q.location,q.component));chosen=i;break;}catch(error){last=error;}
  assert(chosen>=0,'No physically valid native execution supplies '+key+': '+(last?.message||eligible.flatMap(m=>m.failures).filter(s=>s.startsWith(key+':')).slice(0,3).join(' | ')||'active problem differs'));
  const data={units:{displacement:'m',rotation:'rad',force:'kN',moment:'kN.m'},displacements:{},reactions:{},memberResponses:[]};
  for(let i=0;i<requests.length;i++){const q=requests[i],loc=q.location;
   if(loc.kind==='node'){const table=/^[ur]/.test(q.component)?data.displacements:data.reactions;(table[loc.id]||={})[q.component.toLowerCase()]=values[i];}
   else{let row=data.memberResponses.find(r=>r.id===loc.id);if(!row)data.memberResponses.push(row={id:loc.id,state:'recovered',samples:[]});let sample=row.samples.find(s=>s.x===loc.positionM&&s.side===loc.side);if(!sample)row.samples.push(sample={x:loc.positionM,side:loc.side});sample[q.component]=values[i];}
  }
  views[chosen].state.analysisResult.results[key]={selection:requests[0].selection,data};
 }
 return views;
}
function staticViews(ref,jobs){
 if(ref.engine==='OpenSees'&&ref.model.metadata?.humanReading)return humanStaticViews(ref,jobs);
 const complete=jobs.map(job=>physical(job.state.model,ref.model,'static',ref.engine));
 if(complete.every(r=>r.pass))return strictStaticViews(ref,jobs);
 assert(jobs.length&&complete.some(r=>r.pass),'No protected execution carries the complete current model');
 assert(ref.engine==='OpenSees','Cross-version static reuse is only qualified for linear OpenSees');
 const controls=['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'];
 assert(controls.every(k=>(ref.model.analysis_control?.[k]??false)===false),'Static reuse requires explicit inactive automatic/nonlinear controls');
 const groups=new Map();
 for(const q of ref.requests){const key=selectionKey(q.selection);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(q);}
 const candidates=new Map([...groups.keys()].map(key=>[key,[]])),bindings=[];
 for(let i=0;i<jobs.length;i++){
  const job=jobs[i];
  assert(job.verified&&job.engine===ref.engine&&job.state.analysisResult?.meta?.engineId==='builtin-opensees','Verified designated-engine static job required');
  assert(controls.every(k=>(job.state.model.analysis_control?.[k]??false)===false),'Cached execution has active or unspecified controls');
  let supported=false;
  for(const [nativeKey,record]of Object.entries(job.state.analysisResult.results||{})){
   const separator=nativeKey.indexOf(':'),selection={kind:nativeKey.slice(0,separator),id:nativeKey.slice(separator+1)};
   assert(['case','combination'].includes(selection.kind)&&selection.id,'Invalid native static selection');
   assert(!record.selection||selectionKey(record.selection)===nativeKey,'Native selection identity differs');
   const execution=record.data?.meta?.execution||record.data?.execution;
   assert(execution?.executed===true&&execution.analysisReturnCode===0&&execution.constitutiveModel==='linear-elastic'
    &&execution.solverConfiguration?.algorithm==='Linear'&&execution.solverConfiguration?.analysis==='Static','Completed linear static execution proof required for reuse');
   for(const [key,requests]of groups){
    const result=physical(activeView(job.state.model,selection),activeView(ref.model,requests[0].selection));
    if(!result.pass)continue;
    const mapping={...result.diagnostics,model:job.state.model,referenceModel:ref.model,selectionMapping:{[key]:selection}};
    candidates.get(key).push({index:i,mapping});supported=true;
    bindings.push({jobId:job.jobId,nativeSelection:selection,requestedSelection:requests[0].selection,completeCurrentModel:complete[i].pass});
   }
  }
  assert(supported,'Reported cached execution does not match any requested active physical problem');
 }
 const views=jobs.map(job=>({...job,state:{...job.state,model:ref.model,analysisResult:{...job.state.analysisResult,results:{}}}}));
 for(const [key,requests]of groups){let chosen=-1,values,last;
  for(const candidate of candidates.get(key))try{
   const observed=requests.map(q=>readMapped(jobs[candidate.index],{...q,unit:UNITS[q.component]},candidate.mapping));
   chosen=candidate.index;values=observed;break;
  }catch(error){last=error;}
  assert(chosen>=0,'No physically valid native execution supplies '+key+': '+(last?.message||eligible.flatMap(m=>m.failures).filter(s=>s.startsWith(key+':')).slice(0,3).join(' | ')||'active problem differs'));
  const data={units:{displacement:'m',rotation:'rad',force:'kN',moment:'kN.m'},displacements:{},reactions:{},memberResponses:[]};
  for(let i=0;i<requests.length;i++){
   const q=requests[i],loc=q.location;if(loc.kind==='node'){
    const table=/^[ur]/.test(q.component)?data.displacements:data.reactions;(table[loc.id]||={})[q.component.toLowerCase()]=values[i];
   }else{
    let row=data.memberResponses.find(r=>r.id===loc.id);if(!row)data.memberResponses.push(row={id:loc.id,state:'recovered',samples:[]});
    let sample=row.samples.find(s=>s.x===loc.positionM&&s.side===loc.side);if(!sample)row.samples.push(sample={x:loc.positionM,side:loc.side});sample[q.component]=values[i];
   }
  }
  views[chosen].state.analysisResult.results[key]={selection:requests[0].selection,data};
 }
 // Reference identifiers are used only after complete-state and active-physics
 // checks. Every observed scalar above comes from unchanged protected output.
 return views;
}
function dynamicPhysicalView(model){
 const m=clone(model),c=m.analysis_control;
 // Explicit nodal inertia and linear base excitation do not execute static
 // source cases. Their D/Q conversion is checked through every nodal mass.
 if(c?.mass_source==='nodal'&&['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>(c[k]??false)===false)){m.load_cases=[];m.load_combinations=[];}
 return m;
}
function dynamicViews(ref,jobs){
 assert(jobs.length===1,'One protected dynamic execution required');const job=jobs[0];
 assert(job.verified&&job.engine===ref.engine&&job.state.dynamicResult?.meta?.engineId==='builtin-opensees','Verified designated-engine dynamic job required');
 assert(job.state.dynamicResult.parameters?.numModes===ref.parameters?.numModes,'Effective parameters.numModes differs');
 const result=physical(dynamicPhysicalView(job.state.model),dynamicPhysicalView(ref.model),'dynamic',ref.engine,job.state.dynamicResult.parameters);assert(result.pass,'Dynamic physical model differs: '+result.failures.join('; '));
 const inverse=Object.fromEntries(Object.entries(result.diagnostics.nodeMapping).map(([publicId,actualId])=>[actualId,publicId]));
 const data=clone(job.state.dynamicResult.data),rename=rows=>Object.fromEntries(Object.entries(rows||{}).map(([id,row])=>[inverse[id]||id,row]));
 for(const mode of data.modes||[])if(mode.modeShape)mode.modeShape=rename(mode.modeShape);
 for(const row of data.timeHistory||[])if(row.nodes)row.nodes=rename(row.nodes);
 const parameters=clone(job.state.dynamicResult.parameters);
 const elementInverse=Object.fromEntries(Object.entries(result.diagnostics.elementMapping||{}).map(([a,b])=>[b,a]));
 for(const key of ['monitorNodeIds','monitorSupportNodeIds'])if(Array.isArray(parameters[key]))parameters[key]=parameters[key].map(id=>inverse[id]||id);
 if(Array.isArray(parameters.monitorElementIds))parameters.monitorElementIds=parameters.monitorElementIds.map(id=>elementInverse[id]||id);
 return [{...job,state:{...job.state,model:ref.model,dynamicResult:{...job.state.dynamicResult,parameters,data}}}];
}
function engineeringReport(ref,answer,jobs){
 if(!ref.engineeringPrecision||!answer||typeof answer!=='object')return answer;
 const out=clone(answer);
 if(ref.model&&Array.isArray(out.derived))for(const row of out.derived){
  const definition=ref.derived?.find(d=>d.id===row.id),q=ref.requests.find(q=>q.id===row.governingOperand);
  if(!q||!definition?.operands.includes(q.id)||!['max_abs','max','min'].includes(definition.operation))continue;
  if(row.governingSelection===undefined)row.governingSelection=clone(q.selection);
  else if(row.governingSelection&&selectionKey(row.governingSelection)!==selectionKey(q.selection)){
   for(const job of jobs){
    const result=physical(job.state.model,ref.model,'static',ref.engine);
    const mappedId=result.pass&&(q.selection.kind==='case'?result.diagnostics.caseMapping?.[q.selection.id]:result.diagnostics.combinationMapping?.[q.selection.id]);
    const actual=result.pass&&(result.diagnostics.selectionMapping?.[selectionKey(q.selection)]||
     mappedId!==undefined&&{kind:q.selection.kind,id:mappedId});
    const unitCase=require('./unit-static-selection-v38.cjs').unitCase;
    const actualCase=actual&&unitCase(job.state.model,actual),reportedCase=unitCase(job.state.model,row.governingSelection);
    if(actual&&(selectionKey(actual)===selectionKey(row.governingSelection)||actualCase!==null&&actualCase!==undefined&&reportedCase===actualCase)){
     // Exactly-unit aliases may cite the basic-case execution permitted by
     // v3.8. The unchanged response gate still qualifies the native evidence.
     row.governingSelection=clone(q.selection);break;
    }
   }
  }
 }
 if(ref.kind==='modal'&&Array.isArray(out.modeShapes)&&jobs.length===1){
  const result=physical(dynamicPhysicalView(jobs[0].state.model),dynamicPhysicalView(ref.model),'dynamic',ref.engine,jobs[0].state.dynamicResult?.parameters);
  if(result.pass){
   const inverse=Object.fromEntries(Object.entries(result.diagnostics.nodeMapping).map(([a,b])=>[b,a]));
   for(const row of out.modeShapes)if(row.values&&typeof row.values==='object')row.values=Object.fromEntries(Object.entries(row.values).map(([id,v])=>[inverse[id]||id,v]));
  }
 }
 return out;
}
function provider(model,selection,jobs,options={unobservedTerminalRotations:true}){
 const human=model.metadata?.humanReading,explicit=require("./human-gravity-v37.cjs").explicitSelfWeight;
 const comparison=original=>{
  if(!human)return original;
  const view=require("./human-input-view-v37.cjs");let m=view.staticInertia(explicit(require("./physical-v39.cjs").comparisonDefaults(original)));
  if(options.unobservedTerminalRotations)m=view.terminalHinges(m);return m;
 };
 const expected=activeView(comparison(model),selection,Boolean(human));let last='No jobs';
 for(const job of jobs){
  try{
   assert(job.verified&&job.engine==='OpenSees'&&job.state.analysisResult?.meta?.engineId==='builtin-opensees','Verified native OpenSees static job required');
   for(const key of Object.keys(job.state.analysisResult.results||{})){
    const [kind,...tail]=key.split(':'),actualSelection={kind,id:tail.join(':')};if(!['case','combination'].includes(kind))continue;
    const proof=job.state.analysisResult.results[key].data?.meta?.execution||job.state.analysisResult.results[key].data?.execution;const nativeLinearStatic=proof?.executed===true&&proof.analysisReturnCode===0&&proof.constitutiveModel==='linear-elastic'&&proof.solverConfiguration?.algorithm==='Linear'&&proof.solverConfiguration?.analysis==='Static';
    let actual=activeView(comparison(job.state.model),actualSelection,Boolean(human));
    const datum=human?require("./global-datum-v39.cjs").align(actual,expected):{model:actual,translation:null};actual=datum.model;
    let representation=human?require("./human-geometry-v37.cjs").coarsen(expected,actual):null;
    let result=human
     ?require("./physical-v39.cjs").physical(actual,representation.model,{humanReading:true,sectionAxisEquivalence:options.sectionAxisEquivalence===true,analysisOnly:options.analysisOnly===true,codeDesignInactiveTorsion:options.codeDesignInactiveTorsion===true,nativeLinearStatic})
     :physical(actual,expected);
    let equivalentNodal;
    if(!result.pass&&human&&options.endOnlyEquivalentNodal===true){
     const record=job.state.analysisResult.results[key],execution=record.data?.meta?.execution||record.data?.execution;
     if(execution?.executed===true&&execution.analysisReturnCode===0&&execution.constitutiveModel==='linear-elastic'&&execution.solverConfiguration?.algorithm==='Linear'&&execution.solverConfiguration?.analysis==='Static'){
      equivalentNodal=require("./equivalent-nodal-v39.cjs").qualify(actual,expected,require('./physical-v39.cjs').physical);
      if(equivalentNodal){result=equivalentNodal.match;representation={model:expected,members:{},virtualNodes:{},changed:false};}
     }
    }
    if(!result.pass){last=result.failures.join('; ');continue;}
    selectAnalysisResult(job.state.analysisResult,actualSelection);
    const mapping={...result.diagnostics,humanReading:Boolean(human),globalTranslation:datum.translation,issuedMemberRepresentation:representation?.changed?representation.members:undefined,model:job.state.model,referenceModel:representation?.model||model,selectionMapping:{[selectionKey(selection)]:actualSelection}};
    const cache=new Map();return {job,mapping,selection,read(loc,component){
     const key=JSON.stringify([loc,component]);if(!cache.has(key)){
      let location=loc,value;
      if(representation?.changed&&loc.kind==='member'){
       const m=representation.members[loc.id];assert(m,'Unmapped original physical member');
       location={...loc,id:m.id,positionM:m.offset+loc.positionM};
      }
      const virtual=representation?.changed&&loc.kind==='node'&&representation.virtualNodes[loc.id];
      if(virtual){
       const segments=mapping.elementSegments[virtual.id],x=virtual.positionM;
       const segment=segments.find(s=>x>=s.start-1e-9&&x<=s.end+1e-9);assert(segment,'Missing native segment at virtual mesh point');
       const reverse=segment.orientation==='reversed',position=reverse?segment.end-x:x-segment.start;
       const {data}=selectAnalysisResult(job.state.analysisResult,actualSelection);
       const factors=actualSelection.kind==='case'?{[actualSelection.id]:1}:job.state.model.load_combinations.find(c=>c.id===actualSelection.id).factors;
       const recovered=require("./human-native-query-v37.cjs").query({... (mapping.humanReading?require("./physical-v39.cjs").zeroDefaults(job.state.model):job.state.model),unit_system:job.state.model.unit_system||'SI'},data,'OpenSees',segment.id,position,'right',factors);
       assert(recovered?.state==='recovered'&&recovered.method==='sampled','Native displacement at coarsened mesh point unavailable');
       const index=['ux','uy','uz'].indexOf(component);assert(index>=0,'Only translations are queried at a removed free mesh joint');
       value=recovered.sample.displacement[index];assert(finite(value),'Finite native mesh displacement required');
      }else value=readMapped(job,{selection,location,component,unit:UNITS[component]},mapping);
      if(equivalentNodal)value+=equivalentNodal.correction(location,component);
      cache.set(key,value);
     }return cache.get(key);
    }};
   }
  }catch(error){last=error.message;}
 }
 throw Error('No physically correct executed '+selectionKey(selection)+': '+last);
}
function length(model,e){const [a,b]=e.nodes.map(id=>model.nodes.find(n=>n.id===id));return Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);}
function envelope(model,providers,type,ids){
 const rows=[];
 for(const p of providers){
  if(type==='force'){
   const bending=model.elements.some(e=>(!ids||ids.has(e.id))&&!['truss','brace'].includes(e.type));
   for(const e of model.elements){
    if(ids&&!ids.has(e.id)||bending&&['truss','brace'].includes(e.type))continue;
    for(const component of bending?require("./force-report-axes-v39.cjs").planeComponents(model,e):['N'])for(const [positionM,side]of [[0,'right'],[length(model,e),'left']]){
     const value=p.read({kind:'member',id:e.id,positionM,side},component);
     rows.push({value,unit:bending?'kN.m':'kN',governingMember:e.id,positionM,side,component,selection:p.selection});
    }
   }
  }else for(const n of model.nodes){
   if(ids&&!ids.has(n.id))continue;const loc={kind:'node',id:n.id};
   const value=type==='lateral'?Math.hypot(p.read(loc,'ux'),model.coordinate_system.dimension==='3d'?p.read(loc,'uy'):0):p.read(loc,'uz');
   rows.push({value,unit:'m',governingJoint:n.id,selection:p.selection});
  }
 }
 assert(rows.length&&rows.every(r=>finite(r.value)),'Complete finite global envelope required');return rows.reduce((a,b)=>Math.abs(b.value)>Math.abs(a.value)?b:a);
}
function modelGroup(jobs,ids){
 assert(Array.isArray(ids)&&ids.length&&new Set(ids).size===ids.length,'Nonempty unique job group required');
 return ids.map(id=>{const j=jobs.find(j=>j.jobId===id);assert(j,'Untrusted job in group');return j;});
}
function selectedModels(ref,truth){
 if(truth.models)return clone(truth.models);
 if(truth.modelChanges){
  const models={};for(const [role,changes]of Object.entries(truth.modelChanges)){
   let model=clone(ref.modelBases[role]);for(const [keys,value]of changes){
    if(!keys.length){model=clone(value);continue;}
    let parent=model;for(const key of keys.slice(0,-1)){assert(Object.hasOwn(parent,key),'Invalid reference model-state path');parent=parent[key];}
    assert(Object.hasOwn(parent,keys.at(-1)),'Invalid reference model-state field');parent[keys.at(-1)]=clone(value);
   }models[role]=model;
  }return models;
 }
 if(ref.integration==='rigid')return {combined:{...clone(ref.combinedTemplate),sections:clone(truth.combinedSections),load_cases:clone(truth.combinedLoadCases)}};
 return Object.fromEntries(['upper','primary'].map(k=>[k,{...clone(ref[k+'Template']),sections:clone(truth[k+'Sections']),load_cases:clone(truth[k+'LoadCases'])}]));
}
function metricReport(report,actual,truth,readAt,engineeringPrecision=false){
 const base=actual.unit==='1'?1e-10:actual.unit==='m'?1e-8:1e-6;
 const absolute=engineeringPrecision&&!['1','m'].includes(actual.unit)?Math.max(base,1e-3):base;
 const equivalent=(a,b)=>close(a,b,absolute,engineeringPrecision ? .005 : 1e-6);
 assert(equivalent(readAt(truth),truth.value),'Signed native response at independent governing location differs from independent mechanics');
 assert(equivalent(Math.abs(actual.value),Math.abs(truth.value)),'Native global envelope differs from independent mechanics');
 assert(report&&report.selection?.kind&&typeof report.selection.id==='string','Explicit governing selection required');
 const observed=readAt(report);
 assert(equivalent(Math.abs(observed),Math.abs(actual.value)),'Reported location/selection is not globally governing');
 assert(equivalent(convert(report,actual.unit),observed),'Reported signed response differs from native governing location');
}
function fromReport(model,providers,type,row,ids,idMap,candidateReport=false){
 const canonicalRow=Boolean(row[require("./force-report-axes-v39.cjs").ALIGNED]);
 const p=(candidateReport&&!canonicalRow&&providers.find(p=>selectionKey(p.mapping?.selectionMapping?.[selectionKey(p.selection)]||p.selection)===selectionKey(row.selection)))
  ||providers.find(p=>selectionKey(p.selection)===selectionKey(row.selection));assert(p,'Unissued governing selection');
 if(model.metadata?.humanReading&&candidateReport&&!canonicalRow){
  row={...row,selection:p.selection};
  const inverse=kind=>Object.fromEntries(Object.entries(p.mapping?.[kind]||{}).map(([a,b])=>[b,a]));
  if(row.governingJoint!==undefined)row.governingJoint=inverse('nodeMapping')[row.governingJoint]||row.governingJoint;
  if(row.governingMember!==undefined){
   assert(finite(row.positionM)&&['left','right'].includes(row.side),'Explicit finite member position and cut face required');
   const actualId=row.governingMember,segments=Object.entries(p.mapping?.elementSegments||{})
    .flatMap(([id,rows])=>rows.filter(s=>s.id===actualId).map(s=>({id,segment:s})));
   const expectedId=inverse('elementMapping')[actualId]||(segments.length===1?segments[0].id:undefined);
   if(expectedId){
    const actual=p.job.state.model.elements.find(e=>e.id===actualId),L=length(p.job.state.model,actual),segment=segments.find(s=>s.id===expectedId)?.segment;
    row.governingMember=expectedId;
    if(segment){
     const x=Math.abs(row.positionM)<=.001?0:Math.abs(row.positionM-L)<=.001?L:row.positionM;
     row.positionM=segment.orientation==='reversed'?segment.end-x/L*(segment.end-segment.start):segment.start+x/L*(segment.end-segment.start);
     if(segment.orientation==='reversed')row.side=row.side==='left'?'right':'left';
    }else if(p.mapping.elementOrientation?.[expectedId]==='reversed'){
     row.positionM=L-row.positionM;row.side=row.side==='left'?'right':'left';
    }
   }
  }
 }
 if(type==='force'){
  const id=idMap?.[row.governingMember]||row.governingMember,e=model.elements.find(e=>e.id===id);assert(e&&(!ids||ids.has(id)),'Governing member outside issued scope');
  const bending=model.elements.some(e=>(!ids||ids.has(e.id))&&!['truss','brace'].includes(e.type));assert(bending?['beam','column'].includes(e.type)&&require("./force-report-axes-v39.cjs").planeComponents(model,e).includes(row.component):row.component==='N','Wrong end-action component');
  const L=length(model,e);assert(close(row.positionM,0,1e-9,0)&&row.side==='right'||close(row.positionM,L,1e-9,0)&&row.side==='left','Issued end cut and face required');
  return p.read({kind:'member',id,positionM:row.positionM,side:row.side},row.component);
 }
 const id=idMap?.[row.governingJoint]||row.governingJoint;assert(model.nodes.some(n=>n.id===id)&&(!ids||ids.has(id)),'Governing joint outside issued scope');
 const loc={kind:'node',id};return type==='lateral'?Math.hypot(p.read(loc,'ux'),model.coordinate_system.dimension==='3d'?p.read(loc,'uy'):0):p.read(loc,'uz');
}
function observe(ref,answer,jobs){
 if(ref.humanReading)return require("./human-evaluate-v37.cjs").observe(ref,answer,jobs,{provider:(model,selection,group)=>provider(model,selection,group,{unobservedTerminalRotations:true,codeDesignInactiveTorsion:true})});
 if(ref.designRule==='code-cost-v6')return require("./evaluate-design-v37.cjs").observe(ref,answer,jobs,{provider});
 const metrics={},transfers=[];
 if(ref.kind==='analysis'){
  assert(ref.scenarios.every(s=>Array.isArray(answer.jobIdsByScenario?.[s.id])&&answer.jobIdsByScenario[s.id].length),'Every issued scenario group is required');
  // Optional comparison appendices do not replace any commissioned scenario.
  // evaluateCore still checks all cited IDs are unique protected native jobs;
  // their complete original turn budget is retained outside this score view.
  for(const scenario of ref.scenarios){
   const group=modelGroup(jobs,answer.jobIdsByScenario?.[scenario.id]),ps=scenario.selections.map(s=>provider(scenario.model,s,group,{unobservedTerminalRotations:true,sectionAxisEquivalence:true,analysisOnly:true,endOnlyEquivalentNodal:true}));
   assert(new Set(ps.map(p=>p.job.jobId)).size===group.length,'Extraneous or duplicate scenario evidence');
   metrics[scenario.id]={};for(const type of ['uz','lateral','force']){
    const actual=envelope(scenario.model,ps,type);metrics[scenario.id][type]=actual;
    let report=answer.metrics?.[scenario.id]?.[type];
    if(type==='force'){
     const view=require("./force-report-axes-v39.cjs").metricView(scenario.model,scenario.selections,report,group,{provider});
     if(view.ambiguous?.length){const error=Error('Ambiguous actual member-end report basis; identify a source job or obtain engineering review');error.outcome='needs_review';throw error;}
     assert(!view.invalid?.length,'Reported component/source is outside the requested physical bending quantity');report=view.report;
    }
    metricReport(report,actual,scenario.metrics[type],row=>fromReport(scenario.model,ps,type,row,undefined,undefined,row!==scenario.metrics[type]),Boolean(ref.engineeringPrecision));
   }
  }
  if(ref.scenarios.length===2)for(const type of ['uz','lateral','force']){
   const [a,b]=ref.scenarios.map(s=>Math.abs(metrics[s.id][type].value)),delta=(b-a)/a;
   assert(close(answer.relativeChangeWhenRequested?.[type],delta,1e-7,ref.engineeringPrecision ? .005 : 1e-6),'Relative scenario change differs');
  }
 }else{
  assert(answer.design&&Object.keys(answer.design).sort().join(',')==='G0,G1,G2,G3','Exactly four design groups required');
  const id=['G0','G1','G2','G3'].map(g=>answer.design[g]).join('-'),truth=ref.truths.find(t=>t.id===id);assert(truth,'Unissued design choice');
  const models=selectedModels(ref,truth),roles=Object.keys(models),ps={};
  assert(Object.keys(answer.jobIdsByModel||{}).sort().join(',')===roles.sort().join(','),'Executed structural roles differ');
  for(const role of roles)ps[role]=(ref.requirements[role+'Selections']||[]).map(s=>provider(models[role],s,modelGroup(jobs,answer.jobIdsByModel?.[role])));
  for(const role of roles)assert(new Set(ps[role].map(p=>p.job.jobId)).size===answer.jobIdsByModel[role].length,'Extraneous or duplicate structural evidence');
  const rigid=ref.integration==='rigid',combined=ps.combined;
  const upperP=rigid?combined:ref.primaryTemplate.load_combinations.map(c=>{
   const selection={kind:'combination',id:c.id};return {selection,read(loc,comp){return Object.entries(c.factors).reduce((sum,[id,f])=>sum+f*ps.upper.find(p=>p.selection.id===id).read(loc,comp),0);}};
  });
  const model=rigid?models.combined:null,map=ref.combinedMapping;
  for(const [name,spec]of Object.entries(ref.metricSpecifications)){
   const role=spec.role,roleModel=clone(ref[role+'Template']);
   const chosen=rigid?models.combined:models[role];
   roleModel.sections=rigid?roleModel.sections.map(section=>{
    const id=(role==='upper'?'U-':'P-')+section.id;return {...chosen.sections.find(s=>s.id===id),id:section.id};
   }):chosen.sections;
   const active=rigid?combined.map(p=>({selection:p.selection,read(loc,c){const q={...loc};q.id=map[role==='upper'?'U':'P'][q.kind==='node'?'nodes':'elements'][q.id];return p.read(q,c);}})):role==='upper'?upperP:ps.primary;
   const all=engineering.rows(roleModel,active,spec),actual=engineering.maximum(all);metrics[name]=actual;
   metricReport(answer.metrics?.[name],actual,truth.metrics[name],row=>engineering.at(all,row));
  }
  const required=rigid?combined:ps.upper;assert(Array.isArray(answer.transfers)&&answer.transfers.length===required.length,'Complete interface report required');
  for(const p of required){
   const block=answer.transfers.find(t=>selectionKey(t.selection)===selectionKey(p.selection));assert(block&&Array.isArray(block.values)&&block.values.length===4,'Four unique issued interfaces required per selection');
   const values=[];for(const link of ref.interface){
    const rows=block.values.filter(v=>v.upperSupport===link.upperSupport&&v.primaryJoint===link.primaryJoint);assert(rows.length===1,'Duplicate/missing interface identity');const row=rows[0];
    const loc={kind:'node',id:rigid?map.P.nodes[link.primaryJoint]:link.upperSupport},value={...link};
    const expectedBlock=truth.transfer.find(t=>selectionKey(t.selection)===selectionKey(p.selection));
    const expected=expectedBlock?.values.find(v=>v.upperSupport===link.upperSupport&&v.primaryJoint===link.primaryJoint);assert(expected,'Independent interface reference missing');
    for(const c of rigid?['ux','uz']:['fx','fz']){const native=p.read(loc,rigid?c:c==='fx'?'Fx':'Fz');assert(close(native,expected[c],rigid?1e-8:1e-6),'Signed native interface value differs from independent mechanics');assert(close(row[c],native,rigid?1e-8:1e-6),'Interface signed value differs from native result');value[c]=native;}
    values.push(value);
   }
   transfers.push({selection:p.selection,values});
  }
  assert(answer.feasible===truth.feasible,'Incorrect constraint feasibility');
  assert(close(convert(answer.volume,'m^3'),truth.volume,1e-10,1e-7),'Material volume differs from selected physical sections');
  const valid=ref.optimalDesigns.length?ref.optimalDesigns:ref.leastViolationDesigns;assert(valid.includes(id),'Not a globally optimal feasible design or minimum-violation witness');
 }
 return {metrics,transfers};
}
function drawnJointShapes(ref,answer,job){
 const ids=ref.model.nodes.map(n=>n.id);
 return Array.from({length:ref.parameters.numModes},(_,i)=>{
  const report=answer.modeShapes?.find(r=>r.modeNumber===i+1),native=job.state.dynamicResult.data.modes[i]?.modeShape;
  const a=ids.map(id=>report?.values?.[id]),b=ids.map(id=>native?.[id]?.[0]);
  if(!a.every(finite)||!b.every(finite))return false;
  const normA=Math.max(...a.map(Math.abs)),normB=Math.max(...b.map(Math.abs));
  if(!(normA>0&&normB>0))return false;
  const orientation=ids.reduce((sum,id,j)=>sum+(ref.modalTruth.masses[id]||0)*a[j]*b[j],0)>=0?1:-1;
  return a.every((v,j)=>Math.abs(v/normA-orientation*b[j]/normB)<=.005);
 }).every(Boolean);
}
function evaluateCore(ref,answer,jobs,currentJobIds=[]){
 const families=['jobIds','jobIdsByModel','jobIdsByScenario'].filter(k=>answer?.[k]!==undefined);
 if(families.length!==1)return {passed:false,metrics:[{name:'complete_valid_evidence',pass:false,detail:'Exactly one evidence-reference family is required'}]};
 if(ref.engineeringPrecision&&ref.model?.metadata?.humanReading&&['modal','transient'].includes(ref.kind)&&jobs.length>1){
  const valid=Array.isArray(answer?.jobIds)&&new Set(answer.jobIds).size===answer.jobIds.length&&
   answer.jobIds.length===jobs.length&&jobs.every(j=>answer.jobIds.includes(j.jobId));
  if(!valid)return {passed:false,metrics:[{name:'complete_valid_evidence',pass:false,detail:'Reported job binding differs'}]};
  const candidates=jobs.filter(j=>j.state.dynamicResult?.analysis===ref.kind),results=[];
  for(const job of candidates){
   const result=evaluateCore(ref,{...answer,jobIds:[job.jobId]},[job],currentJobIds);
   if(result.passed)return {...result,diagnostics:{...result.diagnostics,requiredDynamicJobId:job.jobId,
    auxiliaryReportedJobIds:jobs.filter(j=>j.jobId!==job.jobId).map(j=>j.jobId)}};
   results.push({jobId:job.jobId,result});
  }
  return results.length?{...results[0].result,diagnostics:{...results[0].result.diagnostics,
   dynamicCandidates:results.map(r=>({jobId:r.jobId,failures:r.result.metrics.filter(m=>!m.pass)}))}}:
   {passed:false,metrics:[{name:'complete_valid_evidence',pass:false,detail:'No protected execution of the requested dynamic analysis'}]};
 }

 try{jobs=evidenceViews(jobs);}catch(error){return {passed:false,metrics:[{name:'complete_valid_evidence',pass:false,detail:error.message}]};}
 try{const view=require("./static-report-axes-v39.cjs").reportView(ref,answer,jobs,{provider,physical});assert(!view.invalid?.length,'Untrusted declared static report source');if(view.ambiguous?.length){const error=Error('Ambiguous static member report basis; identify a source job or obtain engineering review');error.outcome='needs_review';throw error;}answer=engineeringReport(ref,view.answer,jobs);}catch(error){return {passed:false,reportAxisNeedsReview:error.outcome==='needs_review'?error.message:undefined,metrics:[{name:'complete_valid_report',pass:false,detail:error.message}]};}
 if(!['analysis','project'].includes(ref.kind)){
  let result;try{
   if(['static','query'].includes(ref.kind)){
    const issuedHuman=ref.engineeringPrecision&&ref.model.metadata?.humanReading;
    result=pilot.evaluate(issuedHuman&&ref.kind==='query'?{...ref,kind:'static'}:ref,answer,staticViews(ref,jobs),currentJobIds);
    if(ref.derived?.length){const rows=answer?.derived;result.metrics.push({name:'required_derived_report',pass:Array.isArray(rows)&&rows.length===ref.derived.length&&new Set(rows.map(r=>r?.id)).size===rows.length&&ref.derived.every(d=>rows.some(r=>r?.id===d.id))});}
    if(ref.requireFreshExecution&&!issuedHuman){const current=new Set(currentJobIds);result.metrics.push({name:'required_fresh_execution',pass:jobs.length>0&&jobs.every(j=>current.has(j.jobId))});}
    assert(ref.expectedIssuePaths===undefined,'V3 low-level inputs do not contain review/audit drafts');
   }else if(['modal','transient'].includes(ref.kind)){
    const views=dynamicViews(ref,jobs);result=v2.evaluate(ref,answer,views,currentJobIds);
    if(ref.engineeringPrecision&&ref.requireShapes)result.metrics.push({name:'required_drawing_joint_shapes',pass:drawnJointShapes(ref,answer,views[0]),detail:'Finite X components at every drawing joint; one common sign/normalization, including zero-mass joints'});
   }
   else result=v2.evaluate(ref,answer,jobs,currentJobIds);
  }catch(error){result={passed:false,metrics:[{name:'complete_valid_evidence',pass:false,detail:error.message}]};}
  if(ref.massRule){const total=ref.model.nodes.reduce((s,n)=>s+(n.mass||0),0);let pass=false;try{pass=close(convert(answer.massTotal,'tonne'),total,1e-8,ref.engineeringPrecision ? .001 : 1e-6);}catch{}result.metrics.push({name:'derived_participating_mass',pass});result.passed=result.metrics.every(m=>m.pass);}
  result.passed=result.metrics.every(m=>m.pass);result.diagnostics||={};delete result.diagnostics.fullInputReconstruction;result.diagnostics.originalInputPolicy='Complete current-model evidence is required; cached linear-static jobs additionally require matching active physics and native execution settings before observed values/IDs are normalized. Original state is unchanged.';
  return result;
 }
 const metrics=[];try{
  assert(jobs.length&&jobs.every(j=>j.verified&&j.engine===ref.engine),'Actual protected broker jobs required');
  const groups=Object.values(answer[ref.kind==='project'?'jobIdsByModel':'jobIdsByScenario']||{}).flat();
  assert(groups.length&&new Set(groups).size===groups.length&&groups.length===jobs.length&&jobs.every(j=>groups.includes(j.jobId)),'Exact unique reported job binding required');
  observe(ref,answer,jobs);metrics.push({name:'physical_input_native_global_metrics_governors_and_decision',pass:true});
 }catch(error){metrics.push({name:'complete_valid_evidence',pass:false,detail:error.message});if(error.outcome==='needs_review')return {passed:false,reportAxisNeedsReview:error.message,metrics};}
 return {passed:metrics.every(m=>m.pass),metrics};
}
function evaluateNumerical(ref,answer,jobs,currentJobIds=[]){
 if(!ref.engineeringPrecision&&!ref.metricSpecifications&&!ref.loadSource&&!ref.scenarios?.some(s=>s.loadSource))return require("./evaluate-v34.cjs").evaluate(ref,answer,jobs,currentJobIds);
 const result=evaluateCore(ref,answer,jobs,currentJobIds);
 const audit=require("./audit-metadata-v32.cjs");
 let unhandled=[],reviewOnlyJobs;
 try{
  reviewOnlyJobs=jobs.map(job=>{
   const view=audit.reviewOnlyView(job.state.model);unhandled.push(...view.unhandled);
   return {...job,state:{...job.state,model:view.model}};
  });
 }catch{
  // Invalid original model evidence has already failed evaluateCore. Do not
  // let optional metadata diagnostics throw and reclassify it as integration loss.
  unhandled=[];
 }
 let metadataOnly=false,auditAttribution;
 if(!result.passed&&unhandled.length&&reviewOnlyJobs){
  const diagnostic=evaluateCore(ref,answer,reviewOnlyJobs,currentJobIds);
  metadataOnly=diagnostic.passed;
  const independentFailures=diagnostic.metrics.filter(m=>!m.pass);
  auditAttribution={diagnosticOnly:true,passesWithoutMalformedLabels:metadataOnly,independentFailures};
  // Preserve the original rejection and its evidence. This counterfactual can
  // establish an independent failure, but can never award a pass.
  result.metrics.push(...independentFailures.map(m=>({...m,name:'audit_independent:'+m.name,diagnosticOnly:true})));
 }
 return {...result,passed:(result.reportAxisNeedsReview||metadataOnly)?null:result.passed,evaluationRevision:'v3.9',runtimeQualification:'not-run',
  outcome:result.passed?'passed':result.reportAxisNeedsReview||metadataOnly?'needs_review':'candidate_failure',
  reviewReasons:result.reportAxisNeedsReview?[result.reportAxisNeedsReview]:metadataOnly?['Unsupported audit metadata requires an explicit equivalence decision']:[],
  unhandledAuditFields:unhandled,auditAttribution,numericalTolerancesChanged:false,inheritedEngineeringPrecisionApplied:Boolean(ref.humanReading||ref.engineeringPrecision),numericalTolerancePolicy:'Registered v3.7/v3.8 engineering precision and per-request limits are unchanged in v3.9'};
}
function evaluate(ref,answer,jobs,currentJobIds=[],reportReviewContext){
 return require('./report-review-v39.cjs').apply(ref,answer,evaluateNumerical(ref,answer,jobs,currentJobIds),reportReviewContext);
}
function oracleAnswer(ref,jobs,groups={}){
 jobs=evidenceViews(jobs);
 if(ref.humanReading)return require("./human-evaluate-v37.cjs").oracleAnswer(ref,jobs,groups);
 if(ref.designRule==='code-cost-v6')return require("./evaluate-design-v37.cjs").oracleAnswer(ref,jobs,groups,{provider});
 if(!['analysis','project'].includes(ref.kind)){
  const a=['static','query'].includes(ref.kind)?pilot.oracleAnswer(ref,staticViews(ref,jobs)):['modal','transient'].includes(ref.kind)?v2.oracleAnswer(ref,dynamicViews(ref,jobs)):v2.oracleAnswer(ref,jobs);if(ref.massRule)a.massTotal={value:ref.model.nodes.reduce((s,n)=>s+(n.mass||0),0),unit:'tonne'};return a;
 }
 // Bootstrap only labels/independent expectations. Replace values with actual
 // native observations below; positives must still pass independent checks.
 if(ref.kind==='analysis'){
  const a={jobIdsByScenario:groups,metrics:{},relativeChangeWhenRequested:{}};
  for(const s of ref.scenarios){const ps=s.selections.map(sel=>provider(s.model,sel,modelGroup(jobs,groups[s.id])));a.metrics[s.id]=Object.fromEntries(['uz','lateral','force'].map(t=>[t,envelope(s.model,ps,t)]));}
  if(ref.scenarios.length===2)for(const t of ['uz','lateral','force']){const [a0,b]=ref.scenarios.map(s=>Math.abs(a.metrics[s.id][t].value));a.relativeChangeWhenRequested[t]=(b-a0)/a0;}return a;
 }
 const truth=ref.truths.find(t=>t.id===(ref.optimalDesigns[0]||ref.leastViolationDesigns[0])),models=selectedModels(ref,truth),ps={};
 for(const role of Object.keys(models))ps[role]=(ref.requirements[role+'Selections']||[]).map(s=>provider(models[role],s,modelGroup(jobs,groups[role])));
 const a={design:truth.choice,feasible:truth.feasible,volume:{value:truth.volume,unit:'m^3'},jobIdsByModel:groups,metrics:{},transfers:[]},rigid=ref.integration==='rigid',map=ref.combinedMapping;
 const upperP=rigid?ps.combined:ref.primaryTemplate.load_combinations.map(c=>({selection:{kind:'combination',id:c.id},read(loc,comp){return Object.entries(c.factors).reduce((sum,[id,f])=>sum+f*ps.upper.find(p=>p.selection.id===id).read(loc,comp),0);}}));
 for(const [name,spec]of Object.entries(ref.metricSpecifications)){
  const role=spec.role,roleModel=clone(ref[role+'Template']),chosen=rigid?models.combined:models[role];
  roleModel.sections=rigid?roleModel.sections.map(section=>({...chosen.sections.find(s=>s.id===(role==='upper'?'U-':'P-')+section.id),id:section.id})):chosen.sections;
  const active=rigid?ps.combined.map(p=>({selection:p.selection,read(loc,c){const q={...loc};q.id=map[role==='upper'?'U':'P'][q.kind==='node'?'nodes':'elements'][q.id];return p.read(q,c);}})):role==='upper'?upperP:ps.primary;
  a.metrics[name]=engineering.maximum(engineering.rows(roleModel,active,spec));
 }
 for(const p of rigid?ps.combined:ps.upper)a.transfers.push({selection:p.selection,values:ref.interface.map(link=>{
  const loc={kind:'node',id:rigid?map.P.nodes[link.primaryJoint]:link.upperSupport};return {...link,...Object.fromEntries((rigid?['ux','uz']:['fx','fz']).map(c=>[c,p.read(loc,rigid?c:c==='fx'?'Fx':'Fz')]))};
 })});return a;
}
function numericJSON(value){
 if(typeof value==='number')return value===0?0:value;
 if(Array.isArray(value))return value.map(numericJSON);
 if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,numericJSON(v)]));return value;
}
function loadJobs(work,caseId,ids){
 assert(Array.isArray(ids)&&new Set(ids).size===ids.length,'Unique evidence IDs required');
 return ids.map(id=>{
  assert(/^[a-f0-9]{32}$/.test(id),'Unsafe job ID');const dir=path.join(work,'solver-jobs',caseId,id),read=name=>JSON.parse(fs.readFileSync(path.join(dir,name)));
  const receipt=read('broker-receipt.json');assert(receipt.ok&&receipt.caseId===caseId&&['oracle','candidate'].includes(receipt.role)&&receipt.stateSha256,'Sealed successful same-case broker receipt required');
  const raw=fs.readFileSync(path.join(dir,'state.json'));assert(crypto.createHash('sha256').update(raw).digest('hex')===receipt.stateSha256,'Broker state changed');
  const state=JSON.parse(raw),model=read('model.json');
  // Python preserves -0.0; JavaScript JSON.stringify emits 0. This sole IEEE
  // representation equivalence is exact, never a numerical tolerance bypass.
  assert(util.isDeepStrictEqual(numericJSON(state.model),numericJSON(model)),'State/model identity differs');
  return {jobId:id,engine:receipt.engine,verified:true,state};
 });
}
module.exports={...v2,evaluate,evaluateNumerical,oracleAnswer,loadJobs,dynamicPhysicalView,numericJSON,activeView,provider,envelope,selectedModels,observe,physical,evidenceViews,emptyDefaults,engineeringReport,metricReport,fromReport};
