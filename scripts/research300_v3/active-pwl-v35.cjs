'use strict';
// In native explicit piecewise_linear mode, points govern the intensities.
// Legacy endpoint-intensity aliases are inactive. Protected models stay intact.
const endpointFields=['wx_start','wx_end','wy_start','wy_end','wz_start','wz_end'];
const explicitPwl=load=>load?.type==='distributed'&&load.distribution==='piecewise_linear'&&Array.isArray(load.points)&&load.points.length>=2;
function activePwlModel(model){
 if(!Array.isArray(model?.load_cases)||!model.load_cases.some(c=>Array.isArray(c.loads)&&c.loads.some(l=>explicitPwl(l)&&endpointFields.some(k=>Object.hasOwn(l,k)))))return model;
 const result=structuredClone(model);
 for(const c of result.load_cases)for(const l of c.loads||[])if(explicitPwl(l))for(const k of endpointFields)delete l[k];
 return result;
}
module.exports={activePwlModel};
