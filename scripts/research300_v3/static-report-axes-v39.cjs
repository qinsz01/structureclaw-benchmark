'use strict';
// A disposable signed report view; protected native records remain unchanged.
const {axesFor}=require('../../lib/physical-model-fidelity.cjs'),{axes}=require('../../lib/commercial-stations.cjs'),{selectAnalysisResult,selectionKey}=require('../../lib/result-selection.cjs');
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),near=(a,b)=>Math.abs(a-b)<=1e-9;
function staticProvider(ref,q,job,e){
 if(ref.engine==='OpenSees')return e.provider(ref.model,q.selection,[job],{analysisOnly:true,sectionAxisEquivalence:true,unobservedTerminalRotations:!(ref.requests||[]).some(x=>x.component?.startsWith('r'))});
 if(!job.verified||job.engine!==ref.engine||job.state.analysisResult?.meta?.engineId!=='builtin-'+ref.engine.toLowerCase())throw Error('Verified designated-engine static job required');
 const result=e.physical(job.state.model,ref.model,'static',ref.engine);if(!result.pass)throw Error('Physical commercial model differs');
 const selection={kind:q.selection.kind,id:(q.selection.kind==='case'?result.diagnostics.caseMapping:result.diagnostics.combinationMapping)?.[q.selection.id]||q.selection.id},alternatives=require('./unit-static-selection-v38.cjs').equivalentUnitSelections(job.state.model,selection,job.state.analysisResult.results);
 let chosen;for(const s of [selection,...alternatives])try{selectAnalysisResult(job.state.analysisResult,s);chosen=s;break;}catch{}if(!chosen)throw Error('No matching commercial native selection');
 const mapping={...result.diagnostics,model:job.state.model,referenceModel:ref.model,selectionMapping:{[selectionKey(q.selection)]:chosen}};
 return {mapping,read(location,component){const item=require('./end-cut-v35.cjs').endCutView({selection:q.selection,location,component,unit:require('../../lib/requested-quantities.cjs').UNITS[component]},mapping);return require('../../lib/requested-quantities.cjs').readQuantity(job.state.analysisResult,item.q,item.mapping);}};
}
function reportView(ref,answer,jobs,e){
 const out=structuredClone(answer),records=[],ambiguous=[],invalid=[],transforms=new Map();
 if(!['OpenSees','PKPM','YJK'].includes(ref.engine)||!['static','query'].includes(ref.kind)||!ref.engineeringPrecision||!ref.model.metadata?.humanReading)return {answer:out,records,ambiguous,invalid};
 for(const q of ref.requests||[]){if(q.location?.kind!=='member'||!['M2','M3'].includes(q.component))continue;const row=out.quantities?.find(r=>r.id===q.id);if(!row||!Number.isFinite(row.value))continue;
 if(row.jobId&&!jobs.some(j=>[j.jobId,j.state.analysisResult?.runId].includes(row.jobId))){invalid.push({id:q.id,reason:'Untrusted declared source job'});continue;}
 const target=ref.model.elements.find(x=>x.id===q.location.id),referenceAxis=axesFor(ref.model,target)[q.component==='M2'?1:2],possibilities=[];
 for(const job of jobs){try{
  if(row.jobId&&![job.jobId,job.state.analysisResult?.runId].includes(row.jobId))continue;
  const p=staticProvider(ref,q,job,e);
  const issued=p.mapping.issuedMemberRepresentation?.[q.location.id],member=issued?.id||q.location.id,position=q.location.positionM+(issued?.offset||0),segments=p.mapping.elementSegments?.[member];if(!segments)continue;
  const match=segments.filter(s=>position>=s.start-1e-9&&position<=s.end+1e-9),seg=q.location.side==='left'?match[0]:match.at(-1);if(!seg)continue;
  const selection=p.mapping.selectionMapping[selectionKey(q.selection)],{data}=selectAnalysisResult(job.state.analysisResult,selection),nativeAxes=data.memberResponses?.find(r=>r.id===seg.id)?.axes||data.memberStations?.[seg.id]?.[0]?.localAxes;if(!nativeAxes)continue;
  const actualAxes=axes(nativeAxes),actualElement=job.state.model.elements.find(el=>el.id===seg.id),modelAxes=axesFor(job.state.model,actualElement);
  if(!actualAxes.every((v,i)=>v.every((x,j)=>near(x,modelAxes[i][j]))))continue;
  const candidates=[1,2].filter(i=>Math.abs(Math.abs(dot(referenceAxis,actualAxes[i]))-1)<1e-9);if(candidates.length!==1)continue;
  const i=candidates[0],component=i===1?'M2':'M3';if(row.component&&row.component!==component)continue;
  const orientation=seg.orientation==='reversed'?-1:1,multiplier=orientation*(dot(referenceAxis,actualAxes[i])<0?-1:1),canonicalNative=p.read(q.location,q.component);
  possibilities.push({jobId:job.jobId,actualMember:seg.id,orientation:seg.orientation,actualComponent:component,actualAxis:actualAxes[i],referenceAxis,multiplier,canonicalNative,ownNative:canonicalNative/multiplier});
 }catch{/* This job does not supply the required protected physical result. */}}
 if(!possibilities.length)continue;
 const signs=[...new Set(possibilities.map(p=>p.multiplier))];if(signs.length!==1&&row.value!==0){ambiguous.push({id:q.id,reason:'Several eligible executed jobs use inconsistent signed bases; the report does not identify one source',sources:possibilities});continue;}
 const factor=signs.length===1?signs[0]:1;row.value*=factor;transforms.set(q.id,factor);records.push({id:q.id,multiplier:factor,sources:possibilities});
 }
 for(const d of ref.derived||[]){const r=out.derived?.find(x=>x.id===d.id);if(!r||!d.operands.some(id=>transforms.get(id)===-1))continue;if(d.operation==='max_abs'&&transforms.has(r.governingOperand)){r.value*=transforms.get(r.governingOperand);}else ambiguous.push({id:d.id,reason:'A signed derived expression spans transformed report bases and needs an explicit convention review'});}
 return {answer:out,records,ambiguous,invalid};
}
module.exports={reportView};
