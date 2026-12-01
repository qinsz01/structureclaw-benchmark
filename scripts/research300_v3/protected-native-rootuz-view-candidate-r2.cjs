'use strict';
// Trusted operator capability. Never accepts answer coefficients/certificates.
// New entry supplies a lexical WeakMap populated ONLY by its broker loadJobs.
const fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {selectAnalysisResult,selectionKey}=require('../../lib/result-selection.cjs');
const {axesFor}=require('../../lib/physical-model-fidelity.cjs');
const {spawnSync}=require('node:child_process');const path=require('node:path');
const six=['N','V2','V3','T','M2','M3'],dof=['ux','uy','uz','rx','ry','rz'];
const xyz=n=>[n.x,n.y,n.z],dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),minus=(a,b)=>a.map((v,i)=>v-b[i]);
const hash=v=>crypto.createHash('sha256').update(JSON.stringify(v)).digest('hex');
const filePin=p=>({path:p,sha256:crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'),bytes:fs.statSync(p).size});
const noActiveFlag=v=>v===undefined||v===null||v===false||v===0||(typeof v==='object'&&!Array.isArray(v)&&Object.values(v).every(noActiveFlag));
const zeroOffsets=v=>v===undefined||v===null||(typeof v==='object'&&!Array.isArray(v)&&Object.entries(v).every(([k,x])=>['i_x','i_y','i_z','j_x','j_y','j_z'].includes(k)&&Number.isFinite(x)&&Math.abs(x)<=1e-12));
const allFinite=v=>Array.isArray(v)&&v.every(Number.isFinite);
const close=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-9+1e-8*Math.max(Math.abs(a),Math.abs(b));
function deepFreeze(x){if(x&&typeof x==='object'){for(const v of Object.values(x))deepFreeze(v);Object.freeze(x);}return x;}
function verifyPin(d){assert.deepEqual(filePin(d.path),d,'BROKER_ARTIFACT_BYTES_CHANGED');}
function vector(v,keys){const out=keys.map(k=>v?.[k]);assert(allFinite(out),'MISSING_FINITE_NATIVE_VECTOR');return out;}
function checkedAxes(model,e,f){
 assert(f.referenceFrame==='element-local'&&f.responseCoordinateConvention==='global-xyz','RAW_WRENCH_EXPLICIT_FRAME_REQUIRED');
 assert(f.source?.kind==='solver-direct'&&f.source.quantity==='elastic-element-end-resisting-actions','RAW_SOLVER_DIRECT_END_WRENCH_REQUIRED_NOT_NORMALIZED_CUT');
 const a=['x','y','z'].map(k=>f.localAxes?.[k]);assert(a.length===3&&a.every(v=>v?.length===3&&allFinite(v)),'RAW_WRENCH_AXES_MISSING');
 const wanted=axesFor(model,e);for(let i=0;i<3;i++)for(let j=0;j<3;j++)assert(close(a[i][j],wanted[i][j]),'RAW_AXES_SECTION_ROTATION_MISMATCH');
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)assert(close(dot(a[i],a[j]),i===j?1:0),'NON_ORTHONORMAL_RAW_AXES');
 return a;
}
function globalVector(local,axes){return [0,1,2].map(i=>local.reduce((s,x,j)=>s+x*axes[j][i],0));}
function wrench(f,end,axes){const v=vector(f[end],six);return [...globalVector(v.slice(0,3),axes),...globalVector(v.slice(3),axes)];}
function toGlobal(load,v,axes){assert(allFinite(v),'NONFINITE_EFFECTIVE_LOAD');assert([undefined,'global','element-local'].includes(load.reference_frame),'UNKNOWN_EFFECTIVE_LOAD_FRAME');return load.reference_frame==='element-local'?globalVector(v,axes):v;}
function forceMoment(load,axes){
 assert(!['direction','axis','magnitude','value','offset','eccentricity'].some(k=>load[k]!==undefined),'UNREVIEWED_POINT_LOAD_ALIAS_OR_ECCENTRICITY');
 const fields=['fx','fy','fz','mx','my','mz'];let v;
 if(load.forces!==undefined){assert(load.type==='nodal'&&load.forces.length===6&&allFinite(load.forces)&&fields.every((k,i)=>load[k]===undefined||load[k]===load.forces[i]),'CONFLICTING_NORMALIZED_NODAL_VECTOR');v=load.forces;}
 else v=fields.map(k=>load[k]??0);
 return [...toGlobal(load,v.slice(0,3),axes),...toGlobal(load,v.slice(3),axes)];
}
function distributed(load,L,axes){
 assert(!['direction','axis','magnitude','value','offset','eccentricity'].some(k=>load[k]!==undefined),'UNREVIEWED_DISTRIBUTED_LOAD_ALIAS');
 const fields=['wx','wy','wz'],out=[];
 if(load.distribution==='piecewise_linear'){
  const ps=load.points;assert(Array.isArray(ps)&&ps.length>=2,'MISSING_PIECEWISE_ORDINATES');
  for(let i=0;i<ps.length-1;i++){
   const a=ps[i],b=ps[i+1];assert(Number.isFinite(a.position)&&Number.isFinite(b.position)&&0<=a.position&&a.position<b.position&&b.position<=1,'INVALID_PIECEWISE_ORDINATES');
   out.push({lo:a.position*L,hi:b.position*L,q0Global:toGlobal(load,fields.map(k=>a[k]??0),axes),q1Global:toGlobal(load,fields.map(k=>b[k]??0),axes)});
  }
  assert(Math.abs(ps[0].position*L-(load.start??0))<=1e-9&&Math.abs(ps.at(-1).position*L-(load.end??L))<=1e-9,'PIECEWISE_DECLARED_INTERVAL_COVERAGE_MISMATCH');return out;
 }
 assert([undefined,'uniform','linear'].includes(load.distribution),'UNKNOWN_DISTRIBUTION');
 const lo=load.start??0,hi=load.end??L;assert(!load.gradient||lo===0,'GRADIENT_ORIGIN_NOT_REVIEWED');assert(Number.isFinite(lo)&&Number.isFinite(hi)&&0<=lo&&lo<hi&&hi<=L,'INVALID_EFFECTIVE_LOAD_INTERVAL');
 const endpoints=fields.some(k=>load[k+'_start']!==undefined||load[k+'_end']!==undefined);
 const a=fields.map(k=>endpoints?(load[k+'_start']??load[k]??0):(load[k]??0));
 const b=fields.map((k,i)=>endpoints?(load[k+'_end']??load[k]??0):a[i]+(load.gradient?.[k]??0)*(hi-lo));
 out.push({lo,hi,q0Global:toGlobal(load,a,axes),q1Global:toGlobal(load,b,axes)});return out;
}
function approvedTerminalRelease(model,e,tipId,data){
 const r=e.releases||{};assert(typeof r==='object'&&!Array.isArray(r)&&Object.keys(r).every(k=>['i','j','releaseI','releaseJ','reference_frame'].includes(k))&&[undefined,'element-local'].includes(r.reference_frame),'UNREVIEWED_NATIVE_RELEASE_SCHEMA');
 const allowed={i:false,j:false};
 for(const [end,alias,index]of [['i','releaseI',0],['j','releaseJ',1]]){
  if(r[end]&&r[alias])assert.deepEqual(r[end],r[alias],'CONFLICTING_RELEASE_ALIASES');
  const flags=r[end]||r[alias]||{};assert(typeof flags==='object'&&!Array.isArray(flags)&&Object.entries(flags).every(([k,v])=>['ux','uy','uz','rx','ry','rz'].includes(k)&&typeof v==='boolean'),'UNREVIEWED_NATIVE_RELEASE_FLAGS');
  const active=Object.keys(flags).filter(k=>flags[k]);if(!active.length)continue;
  assert(model.coordinate_system.dimension==='2d'&&model.coordinate_system.plane==='xz'&&Number.isInteger((e.rotation_angle||0)/90),'RELEASE_DOMAIN_IS_CANONICAL_2D_ONLY');
  const axis=Math.abs(Math.round((e.rotation_angle||0)/90))%2?'rz':'ry',node=model.nodes.find(n=>n.id===e.nodes[index]);
  assert(active.length===1&&active[0]===axis&&node.id===tipId&&!node.restraints?.[4]&&model.elements.filter(v=>v.nodes.includes(node.id)).length===1,'ONLY_REDUNDANT_FREE_TIP_BENDING_RELEASE_SUPPORTED');
  // Selection/current-state binding is established by capture + primitive:
  // this data is the SAME selectAnalysisResult data holding execution, units,
  // raw ends and effectiveLoads/solverMesh from the pinned worker. Raw model
  // load_cases may contain inactive cases; they are not current applied loads.
  const effective=data.effectiveLoads;assert(Array.isArray(effective),'ACTUAL_RELEASE_EFFECTIVE_LOADS_REQUIRED');
  const loaded=effective.some(l=>{
   const keys={nodal:['type','node','reference_frame','fx','fy','fz','mx','my','mz','forces'],point:['type','element','reference_frame','position','fx','fy','fz','mx','my','mz'],displacement:['type','node','reference_frame','ux','uy','uz','rx','ry','rz'],distributed:['type','element','reference_frame','wx','wy','wz','start','end','distribution','points','source']};
   assert(l&&typeof l==='object'&&!Array.isArray(l)&&keys[l.type]&&Object.keys(l).every(k=>keys[l.type].includes(k)),'UNREVIEWED_RELEASE_EFFECTIVE_LOAD_ALIAS_OR_SCHEMA');
   if(l.type==='distributed'){assert(typeof l.element==='string','CANONICAL_RELEASE_MEMBER_TARGET_REQUIRED');return false;}
   if(l.type==='nodal'||l.type==='displacement'){
    assert(typeof l.node==='string'&&[undefined,'global'].includes(l.reference_frame),'CANONICAL_RELEASE_NODE_TARGET_AND_FRAME_REQUIRED');
    if(l.node!==node.id)return false;
    if(l.type==='displacement'){
     assert(dof.filter(k=>l[k]!==undefined).every(k=>Number.isFinite(l[k])),'NONFINITE_RELEASE_IMPOSED_DOF');
     return ['rx','ry','rz'].some(k=>l[k]!==undefined); // zero is still imposed
    }
    return forceMoment(l,[[1,0,0],[0,1,0],[0,0,1]]).slice(3).some(v=>v!==0);
   }
   assert(typeof l.element==='string','CANONICAL_RELEASE_MEMBER_TARGET_REQUIRED');
   if(l.element!==e.id)return false;
   const moment=forceMoment(l,axesFor(model,e)).slice(3);if(!moment.some(v=>v!==0))return false;
   const ns=e.nodes.map(id=>model.nodes.find(n=>n.id===id)),L=Math.hypot(...minus(xyz(ns[1]),xyz(ns[0])));
   // Complete worker ingress additionally requires nonnegative point.position;
   // member point position is metres FROM i, never a full-length fraction.
   assert(Number.isFinite(l.position)&&l.position>=0&&l.position<=L+1e-10,'RELEASE_POINT_POSITION_METRES_CONTRACT_REQUIRED');
   const x=Math.max(0,Math.min(L,l.position)),mesh=data.solverMesh;
   assert(mesh?.schemaVersion===1&&mesh.positionUnit==='m'&&Array.isArray(mesh.nodes),'ACTUAL_RELEASE_SOLVER_MESH_METRES_REQUIRED');
   const records=mesh.physicalElements?.[e.id];assert(Array.isArray(records)&&records.length>0,'ACTUAL_RELEASE_MEMBER_MESH_REQUIRED');
   const cuts=new Map();let previous=0,previousNode=e.nodes[0];
   for(const r of records){
    assert(r.physicalElementId===e.id&&Number.isFinite(r.start)&&Number.isFinite(r.end)&&r.start===previous&&r.start<r.end&&r.end<=L+1e-10&&Array.isArray(r.nodes)&&r.nodes.length===2&&r.nodes[0]===previousNode&&r.nodes.every(id=>mesh.nodes.some(n=>n.id===id)),'UNREVIEWED_RELEASE_MESH_CHAIN');
    for(const [position,id]of [[r.start,r.nodes[0]],[r.end,r.nodes[1]]]){assert(!cuts.has(position)||cuts.get(position)===id,'CONFLICTING_RELEASE_MESH_CUT_ALIAS');cuts.set(position,id);}
    previous=r.end;previousNode=r.nodes[1];
   }
   assert(previousNode===e.nodes[1],'RELEASE_MESH_PHYSICAL_END_NODE_MISMATCH');
   // Exact MemberMesh raw_cut -> cut_nodes alias rule: bisect_left retained
   // cuts, take adjacent predecessor/successor, min distance (lower on tie).
   // Use actual retained cuts, including a coalesced last cut naming tip.
   const positions=[...cuts.keys()].sort((a,b)=>a-b);let k=positions.findIndex(p=>p>=x);if(k<0)k=positions.length;
   const adjacent=positions.slice(Math.max(0,k-1),k+1);assert(adjacent.length,'MISSING_RELEASE_POINT_NODE_ALIAS');
   const canonical=adjacent.reduce((a,b)=>Math.abs(b-x)<Math.abs(a-x)?b:a);
   return cuts.get(canonical)===node.id;
  });
  assert(!loaded,'RELEASED_TIP_HAS_MOMENT_OR_IMPOSED_ROTATION');
  const available=data.nodalResponseAvailability?.[node.id];assert(available?.ry===false&&data.displacements?.[node.id]?.ry===undefined,'UNDETERMINED_TERMINAL_JOINT_RY_MUST_NOT_BE_FABRICATED');allowed[end]=true;
 }
 return allowed;
}
function endpointDOF(data,id,allowUnavailableRY){
 const values=dof.map((k,i)=>k==='ry'&&allowUnavailableRY?null:data.displacements?.[id]?.[k]);
 assert(values.every((v,i)=>Number.isFinite(v)||(i===4&&allowUnavailableRY&&v===null)),'MISSING_NATIVE_DOF_NOT_AN_APPROVED_TERMINAL_GAUGE');return values;
}

function capture(jobs,currentJobIds,brokerBindings){
 assert(brokerBindings instanceof WeakMap,'PRIVATE_BROKER_INGRESS_REQUIRED');assert(Array.isArray(currentJobIds)&&new Set(currentJobIds).size===currentJobIds.length,'UNIQUE_CURRENT_JOB_IDS_REQUIRED');
 const current=new Set(currentJobIds),saved=new Map();let helperStarts=0;
 for(const job of jobs){
  const binding=brokerBindings.get(job);assert(binding&&current.has(job.jobId),'NATIVE_ROOTUZ_REQUIRES_CURRENT_BROKER_LOADED_JOB');
  for(const d of [binding.receipt,binding.state,binding.model])verifyPin(d);
  assert(job.verified===true&&job.engine==='OpenSees'&&job.state.analysisResult?.meta?.engineId==='builtin-opensees','VERIFIED_CURRENT_NATIVE_ENGINE_REQUIRED');
  assert(hash(job.state)===binding.loadedStateObjectHash,'BROKER_LOADED_STATE_MUTATED_BEFORE_CAPTURE');
  assert(!saved.has(job.jobId),'DUPLICATE_CURRENT_NATIVE_JOB');saved.set(job.jobId,{job:structuredClone(job),binding});
 }
 function primitive(p,scope){
  const raw=saved.get(p.job.jobId);assert(raw,'MATCHED_PROVIDER_NOT_FROM_CURRENT_RAW_CAPABILITY');assert.equal(raw.binding.caseId,scope.caseId,'CROSS_CASE_NATIVE_BINDING');
  for(const d of [raw.binding.receipt,raw.binding.state,raw.binding.model])verifyPin(d);
  const job=raw.job,m=job.state.model;assert(m.unit_system==='SI','EXPLICIT_SI_NATIVE_MODEL_REQUIRED');assert(noActiveFlag(m.analysis_control?.p_delta)&&noActiveFlag(m.analysis_control?.rigid_offsets),'FIRST_ORDER_NATIVE_KINEMATICS_REQUIRED');
  const actualSelection=p.mapping.selectionMapping[selectionKey(p.selection)];assert(actualSelection,'ACTUAL_SELECTION_MAPPING_REQUIRED');
  const {data,record}=selectAnalysisResult(job.state.analysisResult,actualSelection),ex=data.meta?.execution||data.execution;
  assert(ex?.executed===true&&ex.analysisReturnCode===0&&ex.constitutiveModel==='linear-elastic'&&ex.solverConfiguration?.algorithm==='Linear'&&ex.solverConfiguration?.analysis==='Static','COMPLETED_FIRST_ORDER_ELASTIC_NATIVE_REQUIRED');
  const units=data.units||data.meta?.units||record.meta?.units;assert.deepEqual(Object.fromEntries(['displacement','rotation','force','moment'].map(k=>[k,units?.[k]])),{displacement:'m',rotation:'rad',force:'kN',moment:'kN.m'},'EXPLICIT_NATIVE_RESPONSE_UNITS_REQUIRED');
  assert(Array.isArray(data.effectiveLoads),'ACTUAL_EFFECTIVE_LOADS_REQUIRED_NO_MODEL_LOAD_SUBSTITUTE');
  // Baseline physical-end records are accepted only when they retain explicit
  // solver-direct end wrench provenance. Solver mesh needs all original ends.
  const original=scope.spans[0],issued=p.mapping.issuedMemberRepresentation?.[original.members[0]],parent=issued?.id||original.members[0];
  assert(!issued||close(issued.offset,0),'CLIPPED_ISSUED_MEMBER_REQUIRES_SEPARATE_VIEW');
  let ids=p.mapping.elementSegments?.[parent]?.map(s=>s.id);
  if(!ids)ids=[p.mapping.elementMapping?.[parent]||parent];assert(new Set(ids).size===ids.length&&ids.length<=16,'INVALID_OR_EXCESSIVE_NATIVE_CHAIN');
  const nm=new Map(m.nodes.map(n=>[n.id,n])),em=new Map(m.elements.map(e=>[e.id,e]));
  const rootId=p.mapping.nodeMapping?.[original.root]||original.root,tipId=p.mapping.nodeMapping?.[original.tip]||original.tip;
  const root=nm.get(rootId),tip=nm.get(tipId);assert(root&&tip,'REAL_NATIVE_ROOT_AND_TIP_NODES_REQUIRED');
  const d=minus(xyz(tip),xyz(root)),a=Math.hypot(...d);assert(a>0,'ZERO_NATIVE_CANTILEVER');const axis=d.map(v=>v/a);
  const coord=n=>{const v=minus(xyz(n),xyz(root)),x=dot(v,axis);assert(Math.hypot(...v.map((z,i)=>z-x*axis[i]))<=1e-8,'NATIVE_CHAIN_NOT_STRAIGHT');return x;};
  const effective=data.effectiveLoads,segments=[],endpointPointLoads=new Map();
  for(const id of ids){
   const e=em.get(id);assert(e&&e.type==='beam'&&zeroOffsets(e.offsets)&&noActiveFlag(e.rigid_offsets)&&noActiveFlag(e.timoshenko)&&noActiveFlag(e.shear_deformation)&&!e.taper&&!e.nonlinear,'NATIVE_EB_CHAIN_DOMAIN_REQUIRED');
   const n=e.nodes.map(k=>nm.get(k));assert(n.every(Boolean),'NATIVE_CHAIN_NODE_MISSING');
   const release=approvedTerminalRelease(m,e,tipId,data);
   const L=Math.hypot(...minus(xyz(n[1]),xyz(n[0]))),f=data.forces?.[id];assert(f,'RAW_PHYSICAL_END_WRENCH_MISSING');const axes=checkedAxes(m,e,f);
   const mat=m.materials.find(v=>v.id===e.material),sec=m.sections.find(v=>v.id===e.section),pr=sec?.properties;assert(mat&&pr&&['E'].every(k=>Number.isFinite(mat[k])&&mat[k]>0)&&['A','Iy','Iz'].every(k=>Number.isFinite(pr[k])&&pr[k]>0),'ACTUAL_E_A_I_REQUIRED');assert([undefined,0].includes(pr.Iyz)&&[undefined,0].includes(pr.Cw),'UNREVIEWED_COUPLED_OR_WARPING_STIFFNESS');
   const distributedLoads=[],points=[];
   for(const l of effective.filter(l=>l.element===id)){
    if(l.type==='distributed')distributedLoads.push(...distributed(l,L,axes));
    else if(l.type==='point'){assert(Number.isFinite(l.position)&&l.position>=-1e-10&&l.position<=L+1e-10,'INVALID_NATIVE_POINT_POSITION');const x=Math.max(0,Math.min(L,l.position)),w=forceMoment(l,axes);if(x===0||x===L){const node=e.nodes[x===0?0:1],previous=endpointPointLoads.get(node)||Array(6).fill(0);endpointPointLoads.set(node,previous.map((v,i)=>v+w[i]));}else points.push({x,forceGlobal:w.slice(0,3),momentGlobal:w.slice(3)});}
    else throw Error('UNREVIEWED_MEMBER_EFFECTIVE_LOAD');
   }
   assert(distributedLoads.length+points.length<=16,'EFFECTIVE_PIECE_CAP');
   segments.push({id,lengthM:L,rootCoordinateI:coord(n[0]),rootCoordinateJ:coord(n[1]),axes,EKNPerM2:mat.E*1000,GKNPerM2:mat.G!==undefined?mat.G*1000:mat.E*1000/(2*(1+mat.nu)),GSource:mat.G!==undefined?'explicit-native-model':'fixed-worker-isotropic-E-nu',JM4:pr.J,AM2:pr.A,IyM4:pr.Iy,IzM4:pr.Iz,iGlobalSixDOF:endpointDOF(data,e.nodes[0],release.i),jGlobalSixDOF:endpointDOF(data,e.nodes[1],release.j),iGlobalRYUnavailable:release.i,jGlobalRYUnavailable:release.j,iGlobalRawWrench:wrench(f,'n1',axes),jGlobalRawWrench:wrench(f,'n2',axes),distributed:distributedLoads,points});
  }
  const interfaces=[];const ordered=segments.sort((x,y)=>Math.min(x.rootCoordinateI,x.rootCoordinateJ)-Math.min(y.rootCoordinateI,y.rootCoordinateJ));
  for(let k=1;k<ordered.length;k++){
   const left=ordered[k-1],right=ordered[k],le=em.get(left.id),re=em.get(right.id),joint=le.nodes.find(x=>re.nodes.includes(x));assert(joint,'DISCONNECTED_NATIVE_CHAIN');
   const incident=m.elements.filter(e=>e.nodes.includes(joint));assert(incident.length===2,'EXTRA_NATIVE_BRANCH_AT_CANTILEVER_SPLIT');
   const end=(s,e)=>e.nodes[0]===joint?s.iGlobalRawWrench:s.jGlobalRawWrench;
   const sum=end(left,le).map((v,i)=>v+end(right,re)[i]);let ext=[...(endpointPointLoads.get(joint)||Array(6).fill(0))];
   for(const l of effective.filter(l=>l.node===joint)){assert(l.type==='nodal'&&[undefined,'global'].includes(l.reference_frame),'UNREVIEWED_INTERFACE_LOAD');ext=ext.map((v,i)=>v+forceMoment(l,[[1,0,0],[0,1,0],[0,0,1]])[i]);}
   interfaces.push({joint,sumRawGlobalEndWrenches:sum,externalGlobalWrench:ext});
  }
  assert(m.elements.filter(e=>e.nodes.includes(tipId)).length===1,'DECLARED_NATIVE_TIP_NOT_FREE_TOPOLOGY');
  const terminal=ordered.at(-1),te=em.get(terminal.id),tipWrench=te.nodes[0]===tipId?terminal.iGlobalRawWrench:terminal.jGlobalRawWrench;let tipExternal=[...(endpointPointLoads.get(tipId)||Array(6).fill(0))];
  for(const l of effective.filter(l=>l.node===tipId)){assert(l.type==='nodal'&&[undefined,'global'].includes(l.reference_frame),'UNREVIEWED_FREE_TIP_LOAD');tipExternal=tipExternal.map((v,i)=>v+forceMoment(l,[[1,0,0],[0,1,0],[0,0,1]])[i]);}
  interfaces.push({joint:tipId,kind:'free-tip-raw-wrench-boundary',sumRawGlobalEndWrenches:tipWrench,externalGlobalWrench:tipExternal});
  return {id:p.selection.id,jobId:job.jobId,actualSelection,source:raw.binding,actualSpanLengthM:a,rootGlobalSixDOF:vector(data.displacements?.[rootId],dof),segments:ordered,interfaces};
 }
 return Object.freeze({check(ref,truth,primary){
  const scope=ref.normativeScope.primaryCantileverDeflection;assert(scope?.rule==='project-root-uz-cantilever-v1','RULE_SCOPE_REQUIRED');
  const primitives=['D','Q','W'].map(id=>primitive(primary.get({kind:'case',id}),scope));
  const sels=ref.codeValues.combinationRecords.filter(r=>['SLS','SLS-Q'].includes(r.limitState));assert(sels.length===8,'ALL_EIGHT_NATIVE_FIELDS_REQUIRED');
  const span=scope.spans[0],ns=new Map(ref.primaryTemplate.nodes.map(n=>[n.id,n])),issuedSpanLengthM=Math.hypot(...minus(xyz(ns.get(span.tip)),xyz(ns.get(span.root))));
  const payload=deepFreeze({kind:'protected-current-native-rootuz-input-v1',rawWrenchQuantity:'elastic-element-end-resisting-actions',datum:scope.datum,referenceLengthFactor:scope.referenceLengthFactor,issuedSpanLengthM,primitives,selections:sels.map(r=>({id:r.id,factors:r.factors}))});
  const python=process.env.SCLAW_V36_REFERENCE_PYTHON;assert(python&&path.isAbsolute(python),'PINNED_NATIVE_ALGEBRA_PYTHON_REQUIRED');
  assert(++helperStarts<=2,'NATIVE_ALGEBRA_CHILD_START_CAP_PER_NUMERIC_INVOCATION');
  const result=spawnSync(python,['-B',path.join(__dirname,'native_rootuz_algebra_candidate_r2.py')],{input:JSON.stringify(payload),encoding:'utf8',maxBuffer:32*1024*1024,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}});
  assert(!result.error&&result.status===0,'NATIVE_ROOTUZ_RECOVERY_FAILED: '+(result.stderr||result.error?.message||result.status));
  const out=JSON.parse(result.stdout);assert(out.rows?.length===8,'INCOMPLETE_NATIVE_ROOTUZ_OUTPUT');
  const reference=truth.continuousChecks.filter(r=>r.component==='continuous-cantilever-deflection'&&r.role==='primary');
  for(const row of out.rows){
   const enclosureWidth=row.maximumAbsoluteDeflectionUpperM-row.maximumAbsoluteDeflectionLowerM;assert(enclosureWidth>=0&&enclosureWidth<=1e-10+1e-7*row.maximumAbsoluteDeflectionUpperM,'NATIVE_EXTREMUM_ENCLOSURE_TOO_WIDE');
   const rs=reference.filter(r=>r.selection.id===row.selection.id);assert(rs.length,'REFERENCE_CONTINUOUS_FIELD_MISSING');
   const expected=Math.max(...rs.map(r=>Math.abs(r.relativeDeflectionM)/row.limitM));assert(Math.abs(row.utilization-expected)<=1e-7+.005*Math.abs(expected),'NATIVE_ROOTUZ_EXTREMUM_DIFFERS_FROM_INDEPENDENT_REFERENCE');
   for(const r of rs){const x=r.positionM/issuedSpanLengthM*row.actualSpanLengthM;const piece=row.fieldPieces.find(p=>x>=p.loM-1e-10&&x<=p.hiM+1e-10);assert(piece,'NATIVE_FIELD_AT_REFERENCE_STATION_MISSING');const t=Math.max(0,Math.min(piece.hiM-piece.loM,x-piece.loM));const value=piece.relativeDeflectionCoefficientsM.reduceRight((a,c)=>a*t+c,0);assert(Math.abs(value-r.relativeDeflectionM)<=1e-8+.005*Math.abs(r.relativeDeflectionM),'SIGNED_NATIVE_ROOTUZ_FIELD_DIFFERS_AT_REFERENCE_STATION');}
   // The existing independent truth.feasible remains the exact project limit
   // decision; registered native observation precision is not silently reduced.
  }
  for(const raw of saved.values())for(const d of [raw.binding.receipt,raw.binding.state,raw.binding.model])verifyPin(d);
  return {kind:out.kind,rows:out.rows,closureAudit:out.closureAudit,metricCandidates:out.metricCandidates,rawInputSha256:hash(payload),solverCalls:0};
 }});
}
module.exports={capture};
