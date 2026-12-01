'use strict';
// A comparison-only view for XZ first-order code-design models.
// An uncoupled 3D carrier may leave its extra out-of-plane block free; J is
// omitted only against a 2D XZ reference with protected completed linear proof.
// The pinned native 2D frame signature is A/E/I, so Saint-Venant J does not
// enter its active stiffness. In this domain T vanishes identically, and the
// independent code checker uses J only in |T| t/J. Section choice, A, both
// inertias (including axial-member stability), dimensions and cost stay strict.
const previous=require('./physical-base-ea-v311.cjs');
const {axesFor}=require('../../lib/physical-model-fidelity.cjs');
const off=x=>x===undefined||x===null||x===false;
function zeroDefaults(original){
 if(!original.elements||!['p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(original.analysis_control?.[k])))return original;
 const record=v=>v&&typeof v==='object'&&!Array.isArray(v),zero=v=>record(v)&&Object.keys(v).every(k=>['i_x','i_y','i_z','j_x','j_y','j_z'].includes(k)&&v[k]===0),empty=v=>record(v)&&Object.keys(v).length===0;
 if(!original.elements.some(e=>zero(e.offsets)||empty(e.releases)))return original;
 const model=structuredClone(original);for(const e of model.elements){if(zero(e.offsets))delete e.offsets;if(empty(e.releases))delete e.releases;}return model;
}
function explicitNodalVectors(original){
 const fields=['fx','fy','fz','mx','my','mz'];
 const valid=l=>l.type==='nodal'&&[undefined,'global'].includes(l.reference_frame)&&Array.isArray(l.forces)&&l.forces.length===6&&l.forces.every(Number.isFinite)&&fields.every(k=>l[k]===undefined)&&['direction','axis','value','magnitude'].every(k=>l[k]===undefined);
 if(!(original.load_cases||[]).some(c=>(c.loads||[]).some(valid)))return original;
 const model=structuredClone(original);for(const c of model.load_cases||[])for(const l of c.loads||[])if(valid(l)){fields.forEach((k,i)=>{l[k]=l.forces[i];});delete l.forces;}return model;
}
function comparisonDefaults(model){return explicitNodalVectors(zeroDefaults(model));}
function planarNodalArray(load){
 if(load.forces===undefined)return true;
 const fields=['fx','fy','fz','mx','my','mz'],v=load.forces;
 return load.type==='nodal'&&Array.isArray(v)&&v.length===6&&v.every(Number.isFinite)&&[1,3,5].every(i=>v[i]===0)&&fields.every(k=>load[k]===undefined);
}
function closedPlanarTorsion(model){
 try{
  model=zeroDefaults(model);const carrier=model.coordinate_system?.dimension==='3d'&&[null,undefined].includes(model.coordinate_system.plane)&&model.nodes?.every(n=>n.restraints==null||Array.isArray(n.restraints)&&n.restraints.length===6&&n.restraints.every(v=>typeof v==='boolean'));
  if(!((model.coordinate_system?.dimension==='2d'&&model.coordinate_system.plane==='xz')||carrier)||
   !['self_weight','p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(model.analysis_control?.[k]))||
   ['rigid_links','constraints','diaphragms'].some(k=>model[k]&&Object.keys(model[k]).length)||
   !model.nodes?.length||!model.nodes.every(n=>n.y===0)||!model.elements?.length||
   !model.sections?.every(s=>Number.isFinite(s.properties?.J)&&s.properties.J>0))return false;
  for(const element of model.elements){
   if(!['beam','column','truss','brace'].includes(element.type)||element.releases||element.offsets)return false;
   const section=model.sections.find(s=>s.id===element.section);
   if(!section||section.properties?.Iyz||section.properties?.Cw)return false;
   const axes=axesFor(model,element);
   if(Math.abs(axes[0][1])>1e-12||['beam','column'].includes(element.type)&&![axes[1],axes[2]].some(a=>Math.abs(Math.abs(a[1])-1)<1e-12))return false;
  }
  return (model.load_cases||[]).every(c=>(c.loads||[]).every(l=>
   ['nodal','distributed','point','displacement','settlement'].includes(l.type)&&
   [undefined,'global'].includes(l.reference_frame)&&
   ['fy','mx','mz','wy','wy_start','wy_end','uy','rx','rz'].every(k=>l[k]===undefined||l[k]===0)&&
   ['direction','axis','segments','eccentricity','offset'].every(k=>l[k]===undefined)&&planarNodalArray(l)&&
   (l.points===undefined||l.distribution==='piecewise_linear'&&Array.isArray(l.points)&&l.points.every(p=>
    Object.keys(p).every(k=>['position','wx','wy','wz'].includes(k))&&Number.isFinite(p.position)&&
    [undefined,0].includes(p.wy)&&['wx','wz'].every(k=>p[k]===undefined||Number.isFinite(p[k]))))));
 }catch{return false;}
}
function inactiveTorsionView(original){const m=structuredClone(original);for(const s of m.sections)s.properties.J=1;return m;}
function extraUnitView(actual,expected,options,eaSerialRawPair){
 if(!options.humanReading||![undefined,'static'].includes(options.analysis)||
  ![actual,expected].every(m=>['p_delta','rigid_floor','rigid_offsets','construction_stage'].every(k=>off(m.analysis_control?.[k])))||
  (actual.load_combinations||[]).length<=(expected.load_combinations||[]).length)return actual;
 const unitCase=require('./unit-static-selection-v38.cjs').unitCase;
 const combinations=actual.load_combinations||[];
 if(!combinations.some(c=>unitCase(actual,{kind:'combination',id:c.id})!==null)||
  new Set(combinations.map(c=>c.id)).size!==combinations.length)return actual;
 const without=m=>({...m,load_combinations:[]});
 const seed=basePhysical(without(actual),without(expected),options,eaSerialRawPair);if(!seed.pass)return actual;
 const needed=new Set();
 for(const c of expected.load_combinations||[]){
  const factors=Object.fromEntries(Object.entries(c.factors).map(([id,f])=>[seed.diagnostics.caseMapping[id],f]));
  const match=combinations.find(a=>!needed.has(a.id)&&Object.keys(a.factors||{}).length===Object.keys(factors).length&&
   Object.entries(factors).every(([id,f])=>a.factors[id]===f));
  if(match)needed.add(match.id);
 }
 const retained=combinations.filter(c=>needed.has(c.id)||unitCase(actual,{kind:'combination',id:c.id})===null);
 return retained.length===combinations.length?actual:{...actual,load_combinations:retained};
}
function basePhysical(actual,expected,options={},eaSerialRawPair){
 if(options.humanReading&&['PKPM','YJK'].includes(options.engine))return require('./commercial-physical-v39.cjs').physical(actual,expected,options);
 if(options.humanReading&&options.sectionAxisEquivalence===true&&[undefined,'static'].includes(options.analysis)){
  const direct=previous.physical(actual,expected,options,eaSerialRawPair);if(direct.pass)return direct;
  const view=require('./human-section-axes-v310.cjs').canonicalSectionAxes,a=view(actual),b=view(expected),result=previous.physical(a.model,b.model,options,eaSerialRawPair);
  if(b.changed)result.diagnostics={...result.diagnostics,physicalAxes:Object.fromEntries(expected.elements.map(e=>[e.id,axesFor(expected,e)]))};
  return result;
 }
 return previous.physical(actual,expected,options,eaSerialRawPair);
}
function physical(actual,expected,options={},eaSerialOriginalPair){
 const eaSerialRawPair=eaSerialOriginalPair?structuredClone(eaSerialOriginalPair):{actual:structuredClone(actual),expected:structuredClone(expected)};
 const inactiveAxial=require('./unloaded-axial-view-v310.cjs').unloadedAxialPair(actual,expected,options);
 actual=inactiveAxial.actual;expected=inactiveAxial.expected;
 let a=options.humanReading?comparisonDefaults(actual):actual,b=options.humanReading?comparisonDefaults(expected):expected;
 // Exact endpoint generalized forces only; zero defaults were normalized above.
 if(options.humanReading&&[undefined,'static'].includes(options.analysis)){
  const view=require('./point-endpoint-view-v310.cjs').endpointPointView;
  a=view(a).model;b=view(b).model;
 }
 const numericCommercial=require('./commercial-numeric-view-v310.cjs').numericCommercialPair(a,b,options);
 a=numericCommercial.actual;b=numericCommercial.expected;
 // Qualify only the old bounded element-type reduction. The original options
 // still govern section properties and all independent design checks below.
 const axialOptions=options.codeDesignInactiveTorsion===true&&options.nativeLinearStatic===true&&[undefined,'static'].includes(options.analysis)?{...options,analysisOnly:true}:options;
 const axial=require("./axial-release-view-v39.cjs").axialReleasedView,aa=axial(a,axialOptions),bb=axial(b,axialOptions);a=aa.model;b=bb.model;
 const inactive=options.codeDesignInactiveTorsion===true&&[undefined,'OpenSees'].includes(options.engine)&&b.coordinate_system?.dimension==='2d'&&b.coordinate_system.plane==='xz'&&(a.coordinate_system?.dimension!=='3d'||options.nativeLinearStatic===true)&&closedPlanarTorsion(a)&&closedPlanarTorsion(b);
 if(inactive){a=inactiveTorsionView(a);b=inactiveTorsionView(b);}
 a=extraUnitView(a,b,options,eaSerialRawPair);
 const result=basePhysical(a,b,options,eaSerialRawPair);
 return {...result,diagnostics:{...result.diagnostics,...(numericCommercial.changed?{explicitNumericCommercialSectionCarrier:true}:{}),...(inactive?{inactiveSaintVenantTorsion:true}:{}),
  ...(inactiveAxial.changed?{unloadedStraightAxialSubspaceReduced:true}:{}),
  ...(a.load_combinations?.length!==actual.load_combinations?.length?{extraExactlyUnitCombinationsIgnored:true}:{})}};
}
module.exports={physical,zeroDefaults,explicitNodalVectors,comparisonDefaults,planarNodalArray,closedPlanarTorsion,inactiveTorsionView,extraUnitView};
