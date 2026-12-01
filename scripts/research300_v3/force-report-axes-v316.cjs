'use strict';
// Resolve a reported physical parent only through a complete executed straight
// subdivision. The frozen mapper still verifies the original model, native
// basis, signed section action, governing end and selection.
const old=require('./force-report-axes-v39.cjs');
const xyz=n=>[n.x,n.y,n.z],sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=v=>Math.hypot(...v);
function parentEnd(model,report){
 if(model.elements.some(e=>e.id===report.governingMember))return null;
 const pieces=model.elements.filter(e=>e.extra?.physicalMember===report.governingMember);
 if(pieces.length<2||!Number.isFinite(report.positionM)||!['left','right'].includes(report.side))return null;
 const nodes=new Map(model.nodes.map(n=>[n.id,n])),degree=new Map();
 for(const e of pieces){
  if(!['beam','column'].includes(e.type)||e.nodes?.length!==2||e.nodes.some(id=>!nodes.has(id)))return null;
  for(const id of e.nodes)degree.set(id,(degree.get(id)||0)+1);
 }
 const ends=[...degree].filter(([,n])=>n===1).map(([id])=>id);
 if(ends.length!==2||[...degree.values()].some(n=>n>2))return null;
 // Parent stations follow the submitted first-to-last directed chain. Mixed
 // directions have no declared parent coordinate system and remain unresolved.
 const first=pieces.find(e=>ends.includes(e.nodes[0])),last=pieces.find(e=>ends.includes(e.nodes[1]));
 if(!first||!last||first===last)return null;
 const a=xyz(nodes.get(first.nodes[0])),b=xyz(nodes.get(last.nodes[1])),v=sub(b,a),L=norm(v);
 if(!(L>0))return null;const u=v.map(x=>x/L),ordered=[];
 for(const e of pieces){
  if(e.material!==first.material||e.section!==first.section||e.type!==first.type)return null;
  const p=e.nodes.map(id=>sub(xyz(nodes.get(id)),a)),s=p.map(x=>dot(x,u));
  if(p.some((x,i)=>norm(x.map((y,j)=>y-s[i]*u[j]))>1e-9)||s[1]<=s[0])return null;
  ordered.push({element:e,start:s[0],end:s[1]});
 }
 ordered.sort((x,y)=>x.start-y.start);
 if(Math.abs(ordered[0].start)>1e-9||Math.abs(ordered.at(-1).end-L)>1e-9)return null;
 for(let i=1;i<ordered.length;i++)if(Math.abs(ordered[i].start-ordered[i-1].end)>1e-9||ordered[i-1].element.nodes[1]!==ordered[i].element.nodes[0])return null;
 let chosen,position;
 if(Math.abs(report.positionM)<=1e-9&&report.side==='right'){chosen=ordered[0];position=0;}
 else if(Math.abs(report.positionM-L)<=1e-9&&report.side==='left'){chosen=ordered.at(-1);position=chosen.end-chosen.start;}
 else return null;
 return {...report,governingMember:chosen.element.id,positionM:position};
}
function metricView(model,selections,report,jobs,e){
 const direct=old.metricView(model,selections,report,jobs,e);
 if(direct.records.length||direct.ambiguous.length||direct.invalid?.length||!report||!['M2','M3'].includes(report.component)||model.metadata?.humanReading!==true)return direct;
 const alternatives=[];
 for(const job of jobs){
  if(report.jobId&&![job.jobId,job.state.analysisResult?.runId].includes(report.jobId))continue;
  const row=parentEnd(job.state.model,report);if(!row)continue;
  const result=old.metricView(model,selections,{...row,jobId:job.jobId},[job],e);
  if(result.invalid?.length||result.ambiguous.length)return result;
  if(result.records.length)alternatives.push(result);
 }
 if(!alternatives.length)return direct;
 const keys=new Set(alternatives.map(r=>JSON.stringify([r.report.governingMember,r.report.positionM,r.report.side,r.report.component,r.report.value,r.report.selection])));
 if(keys.size!==1)return {report,records:alternatives.flatMap(r=>r.records),ambiguous:[{reason:'Physical parent has inconsistent executed end representations'}]};
 return {...alternatives[0],records:alternatives.flatMap(r=>r.records),physicalParentResolved:true};
}
module.exports={...old,parentEnd,metricView};
