'use strict';const {axesFor}=require('../../lib/physical-model-fidelity.cjs'),{axes}=require('../../lib/commercial-stations.cjs'),{selectAnalysisResult,selectionKey}=require('../../lib/result-selection.cjs'),{unitCase}=require('./unit-static-selection-v38.cjs');
const ALIGNED=Symbol('issued-physical-report'),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),xyz=n=>[n.x,n.y,n.z],sub=(a,b)=>a.map((x,i)=>x-b[i]),norm=a=>Math.hypot(...a),near=(a,b)=>Math.abs(a-b)<1e-9;
function planeComponents(model,element){if(model.coordinate_system.dimension!=='2d')return ['M2','M3'];const a=axesFor(model,element);const found=[1,2].filter(i=>Math.abs(Math.abs(a[i][1])-1)<1e-9);if(found.length!==1)throw Error('Planar physical bending direction is not a declared principal axis');return [found[0]===1?'M2':'M3'];}
function basis(data,id){const raw=data.memberResponses?.find(r=>r.id===id)?.axes||data.memberStations?.[id]?.[0]?.localAxes||data.forces?.[id]?.localAxes;return raw?axes(raw):null;}
function metricView(model,selections,report,jobs,e){
 if(!report||!['M2','M3'].includes(report.component)||model.metadata?.humanReading!==true)return {report,records:[],ambiguous:[]};
 const records=[],uncertain=[];
 if(report.jobId&&!jobs.some(j=>[j.jobId,j.state.analysisResult?.runId].includes(report.jobId)))return {report,records,ambiguous:[],invalid:['Untrusted declared source job']};
 for(const job of jobs){
  if(report.jobId&&![job.jobId,job.state.analysisResult?.runId].includes(report.jobId))continue;
  const ae=job.state.model.elements.find(el=>el.id===report.governingMember);if(!ae)continue;
  for(const sel of selections){let p;try{p=e.provider(model,sel,[job],{analysisOnly:true,sectionAxisEquivalence:true,unobservedTerminalRotations:true,endOnlyEquivalentNodal:true});}catch{continue;}
   const actualSel=p.mapping.selectionMapping[selectionKey(sel)],aCase=unitCase(job.state.model,actualSel),rCase=unitCase(job.state.model,report.selection);
   if(selectionKey(report.selection)!==selectionKey(actualSel)&&selectionKey(report.selection)!==selectionKey(sel)&&!(aCase!==null&&rCase===aCase))continue;
   const {data}=selectAnalysisResult(job.state.analysisResult,actualSel),a=basis(data,ae.id);if(!a)continue;const geom=axesFor(job.state.model,ae);if(!a.every((v,i)=>v.every((x,j)=>near(x,geom[i][j]))))continue;
   const ns=new Map(job.state.model.nodes.map(n=>[n.id,n])),[first,last]=ae.nodes.map(id=>xyz(ns.get(id))),L=norm(sub(last,first));if(!Number.isFinite(report.positionM)||!['left','right'].includes(report.side)||report.positionM<-.001||report.positionM>L+.001)continue;
   const t=report.positionM/L,origin=p.mapping.globalTranslation||[0,0,0],point=first.map((x,i)=>x+t*(last[i]-x)-origin[i]),axis=a[report.component==='M2'?1:2],ends=[];
   for(const el of model.elements){if(!['beam','column'].includes(el.type))continue;const en=new Map(model.nodes.map(n=>[n.id,n])),[ea,eb]=el.nodes.map(id=>xyz(en.get(id))),E=norm(sub(eb,ea)),refAxes=axesFor(model,el),direction=dot(refAxes[0],a[0]);if(Math.abs(Math.abs(direction)-1)>1e-9)continue;const reverse=direction<0,side=reverse?(report.side==='left'?'right':'left'):report.side;
    for(const [pos,endSide,end]of [[0,'right',ea],[E,'left',eb]])if(side===endSide&&norm(sub(point,end))<=.001){const comps=planeComponents(model,el),matches=comps.filter(c=>Math.abs(Math.abs(dot(refAxes[c==='M2'?1:2],axis))-1)<1e-9);if(matches.length===1){const c=matches[0],multiplier=(reverse?-1:1)*(dot(refAxes[c==='M2'?1:2],axis)<0?-1:1),loc={kind:'member',id:el.id,positionM:pos,side:endSide};ends.push({jobId:job.jobId,selection:sel,governingMember:el.id,positionM:pos,side:endSide,component:c,multiplier,canonicalNative:p.read(loc,c),actualMember:ae.id,actualComponent:report.component,actualAxes:a});}else uncertain.push({jobId:job.jobId,reason:'Eligible source uses a reported component outside the required physical bending direction',actualMember:ae.id,actualComponent:report.component});}
   }
   if(ends.length===1)records.push(ends[0]);else if(ends.length>1)uncertain.push({jobId:job.jobId,reason:'Reported end maps to several physical members'});
  }
 }
 const variants=new Set(records.map(r=>JSON.stringify([r.governingMember,r.positionM,r.side,r.component,r.multiplier])));
 if(records.length===0&&uncertain.length&&uncertain.every(x=>x.reason==='Eligible source uses a reported component outside the required physical bending direction'))return {report,records,ambiguous:[],invalid:uncertain};
 if(uncertain.length||variants.size>1)return {report,records,ambiguous:[...uncertain,{reason:'Inconsistent eligible source bases or physical locations require a source-job convention',variants:[...variants]}]};
 if(records.length===0)return {report,records,ambiguous:[]};const chosen=records[0],out={...report,value:report.value*chosen.multiplier,selection:chosen.selection,governingMember:chosen.governingMember,positionM:chosen.positionM,side:chosen.side,component:chosen.component};out[ALIGNED]=true;return {report:out,records,ambiguous:[]};
}
module.exports={ALIGNED,planeComponents,basis,metricView};
