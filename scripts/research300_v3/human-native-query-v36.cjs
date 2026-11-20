'use strict';
// Member recovery is local to protected end vectors and effective member loads.
// Restrict the disposable query view; retain every original native field.
const native=require('./native-recovery-v34/member-response-query.cjs');
function query(model,result,engine,id,position,side,factors){
 const element=model.elements.find(e=>e.id===id);
 if(!element)return undefined;
 const view={...model,elements:[element]};
 const mesh=result.solverMesh;
 const data=mesh&&Array.isArray(mesh.elements)
  ?{...result,solverMesh:{...mesh,elements:mesh.elements.filter(e=>e.physicalElementId===id)}}:result;
 return native.queryMemberResponse(view,data,engine,id,position,side,factors);
}
module.exports={query};
