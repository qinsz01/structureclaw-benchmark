'use strict';
// v3.12: retain the frozen all-frame domain and add bounded XZ frame/EA carriers.
// Complete consistent nodal loading and exact physical member-end recovery only.
// This does not solve a model or read independent truth values.
const {axesFor}=require('../../lib/physical-model-fidelity.cjs');
const finite=x=>typeof x==='number'&&Number.isFinite(x),xyz=n=>[n.x,n.y,n.z],sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),scale=(a,f)=>a.map(x=>x*f),mul=(a,v)=>a.map(r=>dot(r,v)),transposeMul=(a,v)=>[0,1,2].map(i=>a.reduce((s,r,j)=>s+r[i]*v[j],0));
const assert=(b,m)=>{if(!b)throw Error(m);};
const fields=['fx','fy','fz','mx','my','mz'],gpoints=[-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526],gweights=[.3478548451374538,.6521451548625461,.6521451548625461,.3478548451374538];
function frameClosed(model){return model.coordinate_system?.dimension==='2d'&&model.coordinate_system.plane==='xz'&&model.nodes?.every(n=>n.y===0&&xyz(n).every(finite))&&model.elements?.every(el=>['beam','column'].includes(el.type)&&!el.releases&&!el.offsets)&&['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>[false,null,undefined].includes(model.analysis_control?.[k]))&&['rigid_links','constraints','diaphragms'].every(k=>!model[k]||!Object.keys(model[k]).length)&&(model.load_cases||[]).length===1&&(model.load_cases[0].loads||[]).every(l=>['nodal','distributed'].includes(l.type));}
// The original all-frame predicate is retained above without changing its domain.
// New mixed carriers use the pinned zero-roll 2D EB frame and joint-loaded EA
// subset. All geometry, restraints and stiffness still require the independent
// zero-load physical comparison below; no EA load is integrated as an EB beam.
function mixedFrameEAClosed(model){
 const frame=e=>['beam','column'].includes(e.type),elements=model.elements;
 if(!Array.isArray(elements)||!elements.some(frame)||!elements.some(e=>e.type==='truss'))return false;
 if(!elements.every(e=>(frame(e)||e.type==='truss')&&!e.releases&&!e.offsets))return false;
 if(!frameClosed({...model,elements:elements.filter(frame)}))return false;
 if(!elements.filter(frame).every(e=>(e.rotation_angle??0)===0))return false;
 const extra=model.analysis_control?.extra;
 if(extra?.beam_theory!=null&&extra.beam_theory!=='Euler-Bernoulli'||extra?.analysis_type!=null&&extra.analysis_type!=='linear_static'||extra?.shear_area_rule!=null)return false;
 const frames=new Set(elements.filter(frame).map(e=>e.id));
 return model.load_cases[0].loads.every(l=>l.type!=='distributed'||frames.has(l.element));
}
function closed(model){return frameClosed(model)||mixedFrameEAClosed(model);}
function nodeVector(load){assert([undefined,'global'].includes(load.reference_frame),'Global nodal vectors required');assert(load.forces===undefined||Array.isArray(load.forces)&&load.forces.length===6&&load.forces.every(finite),'Six finite nodal forces required');return fields.map((k,i)=>{const v=load[k]??load.forces?.[i]??0;assert(finite(v),'Finite nodal action required');if(load[k]!==undefined&&load.forces?.[i]!==undefined)assert(Math.abs(load[k]-load.forces[i])<1e-12,'Conflicting nodal components');return v;});}
function pieces(load,L){
 assert(!['direction','axis','segments','magnitude','value','q','w'].some(k=>load[k]!==undefined),'Unsupported load notation');
 const kind=load.distribution??load.variation??'uniform';assert(['uniform','linear','piecewise_linear'].includes(kind),'Explicit uniform/linear/PWL distributed input required');
 const start=load.start??0,end=load.end??L;let p;
 if(kind==='piecewise_linear'){
  assert(Array.isArray(load.points)&&load.points.length>=2,'Ordered PWL data required');p=load.points.map(x=>{assert(Object.keys(x).every(k=>['position','wx','wy','wz'].includes(k))&&finite(x.position),'Explicit whole-member PWL positions required');return [x.position*L,['wx','wy','wz'].map(k=>x[k]??0)];});
  assert(Math.abs(p[0][0]-start)<1e-9*Math.max(1,L)&&Math.abs(p.at(-1)[0]-end)<1e-9*Math.max(1,L),'PWL interval conflict');p[0][0]=start;p.at(-1)[0]=end;
 }else{p=[[start,[]],[end,[]]];for(const k of ['wx','wy','wz']){const ends=load[k+'_start']!==undefined||load[k+'_end']!==undefined;assert(!ends||load[k]===undefined&&finite(load[k+'_start'])&&finite(load[k+'_end']),'Conflicting intensity fields');p[0][1].push(ends?load[k+'_start']:load[k]??0);p[1][1].push(ends?load[k+'_end']:load[k]??0);}}
 assert(p.every(x=>finite(x[0])&&x[0]>=-1e-9&&x[0]<=L+1e-9&&x[1].every(finite)),'Invalid load extent/intensity');assert(p.every((x,i)=>i===0||x[0]>p[i-1][0]),'Increasing load stations required');return p.slice(1).map((x,i)=>[p[i][0],x[0],p[i][1],x[1]]);
}
function segmentFE(physical,element,load,actual,segment){
 assert(['beam','column'].includes(element.type)&&['beam','column'].includes(segment.type),'Hermite consistent loading requires frame members, never EA bars');
 const pn=new Map(physical.nodes.map(n=>[n.id,n])),an=new Map(actual.nodes.map(n=>[n.id,n])),[a,b]=element.nodes.map(id=>xyz(pn.get(id))),[aa,bb]=segment.nodes.map(id=>xyz(an.get(id))),d=sub(b,a),L=norm(d),v=sub(bb,aa),len=norm(v),direction=dot(scale(v,1/len),scale(d,1/L)),start=dot(sub(aa,a),scale(d,1/L)),P=axesFor(physical,element),A=axesFor(actual,segment),out=Array(12).fill(0);
 assert(len>0&&Math.abs(Math.abs(direction)-1)<1e-9,'Collinear full segment required');
 for(let [lo,hi,q0,q1]of pieces(load,L)){
  const left=Math.max(Math.min(start,start+direction*len),lo),right=Math.min(Math.max(start,start+direction*len),hi);if(right<=left)continue;
  assert([undefined,'global','element-local'].includes(load.reference_frame),'Known distributed frame required');if(load.reference_frame==='element-local'){q0=transposeMul(P,q0);q1=transposeMul(P,q1);}
  const [u,w]=[(left-start)/direction,(right-start)/direction].sort((a,b)=>a-b),mid=(u+w)/2,half=(w-u)/2;
  for(let j=0;j<4;j++){
   const s=mid+half*gpoints[j],x=start+direction*s,q=mul(A,q0.map((z,i)=>z+(q1[i]-z)*(x-lo)/(hi-lo))),t=s/len,h0=1-t,hj=t,h1=1-3*t*t+2*t*t*t,h2=s-2*s*s/len+s*s*s/(len*len),h3=3*t*t-2*t*t*t,h4=-s*s/len+s*s*s/(len*len),weight=half*gweights[j];
   for(const [i,value]of [[0,q[0]*h0],[6,q[0]*hj],[1,q[1]*h1],[5,q[1]*h2],[7,q[1]*h3],[11,q[1]*h4],[2,q[2]*h1],[4,-q[2]*h2],[8,q[2]*h3],[10,-q[2]*h4]])out[i]+=weight*value;
  }
 }
 return out;
}
function qualify(actual,expected,physical){
 try{
  if(!closed(actual)||!closed(expected)||!expected.load_cases[0].loads.some(l=>l.type==='distributed'))return null;
  const zero=m=>({...m,load_cases:[{id:'ACTIVE',type:'other',loads:[]}],load_combinations:[]}),match=physical(zero(actual),zero(expected),{humanReading:true,analysisOnly:true});if(!match.pass)return null;
  const mapping=match.diagnostics,an=new Map(actual.nodes.map(n=>[n.id,n])),aels=new Map(actual.elements.map(el=>[el.id,el])),eels=new Map(expected.elements.map(el=>[el.id,el]));if(expected.nodes.some(n=>!mapping.nodeMapping?.[n.id]))return null;
  const E=Object.fromEntries([...an.keys()].map(id=>[id,Array(6).fill(0)])),A=structuredClone(E),efe=Object.fromEntries([...aels.keys()].map(id=>[id,Array(12).fill(0)])),afe=structuredClone(efe);
  const add=(fe,el,dst)=>{const axes=axesFor(actual,el);for(let end=0;end<2;end++){const i=end*6,global=[...transposeMul(axes,fe.slice(i,i+3)),...transposeMul(axes,fe.slice(i+3,i+6))];for(let k=0;k<6;k++)dst[el.nodes[end]][k]+=global[k];}};
  for(const l of expected.load_cases[0].loads){
   if(l.type==='nodal'){const v=nodeVector(l),id=mapping.nodeMapping[l.node];assert(id,'Expected joint must be an actual mesh node');v.forEach((x,i)=>E[id][i]+=x);}
   else{const el=eels.get(l.element);assert(el,'Known physical distributed member required');for(const s of mapping.elementSegments[el.id]){const ae=aels.get(s.id),fe=segmentFE(expected,el,l,actual,ae);fe.forEach((x,i)=>efe[ae.id][i]+=x);add(fe,ae,E);}}
  }
  for(const l of actual.load_cases[0].loads){
   if(l.type==='nodal'){const v=nodeVector(l);assert(A[l.node],'Known submitted joint required');v.forEach((x,i)=>A[l.node][i]+=x);}
   else{const el=aels.get(l.element);assert(el,'Known submitted distributed member required');const fe=segmentFE(actual,el,l,actual,el);fe.forEach((x,i)=>afe[el.id][i]+=x);add(fe,el,A);}
  }
  let maxDifference=0;for(const id of an.keys())for(let i=0;i<6;i++){const error=Math.abs(A[id][i]-E[id][i]);maxDifference=Math.max(error,maxDifference);if(error>Math.max(1e-9,.001*Math.abs(E[id][i])))return null;}
  const delta=Object.fromEntries([...aels.keys()].map(id=>[id,efe[id].map((v,i)=>v-afe[id][i])]));
  return {match,maxDifference,nodeComponents:an.size*6,delta,correction(location,component){
   if(location.kind==='node'){assert(mapping.nodeMapping[location.id],'Only real mesh-node observations are qualified');return 0;}
   assert(location.kind==='member'&&['M2','M3'].includes(component),'Only physical member-end bending observations are qualified');const el=eels.get(location.id);assert(el,'Known physical member required');const ens=new Map(expected.nodes.map(n=>[n.id,n])),len=norm(sub(xyz(ens.get(el.nodes[1])),xyz(ens.get(el.nodes[0]))));assert(Math.abs(location.positionM)<1e-9&&location.side==='right'||Math.abs(location.positionM-len)<1e-9&&location.side==='left','Interior section queries are outside nodal equivalence qualification');const ss=mapping.elementSegments[el.id],s=location.side==='right'?ss[0]:ss.at(-1),ae=aels.get(s.id),reverse=s.orientation==='reversed',atStart=(location.side==='right')!==reverse,moments=atStart?delta[ae.id].slice(3,6):delta[ae.id].slice(9,12).map(x=>-x),global=transposeMul(axesFor(actual,ae),moments),axis=axesFor(expected,el)[component==='M2'?1:2];return (reverse?-1:1)*dot(global,axis);
  }};
 }catch{return null;}
}
module.exports={closed,frameClosed,mixedFrameEAClosed,nodeVector,pieces,segmentFE,qualify};
