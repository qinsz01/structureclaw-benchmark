'use strict';
// Only a declared one-entry factor exactly 1 is interchangeable with a case.
// Caller has already qualified the complete protected physical model.
function unitCase(model,selection){
 if(selection?.kind==='case')return model.load_cases?.some(c=>c.id===selection.id)?selection.id:null;
 if(selection?.kind!=='combination')return null;
 const combo=model.load_combinations?.find(c=>c.id===selection.id);
 const entries=Object.entries(combo?.factors||{});
 if(entries.length!==1||entries[0][1]!==1)return null;
 return model.load_cases?.some(c=>c.id===entries[0][0])?entries[0][0]:null;
}
function equivalentUnitSelections(model,required,results){
 const base=unitCase(model,required);if(base===null)return [];
 const choices=[];
 for(const [key,record]of Object.entries(results||{})){
  const colon=key.indexOf(':');if(colon<0)continue;
  const selection={kind:key.slice(0,colon),id:key.slice(colon+1)};
  if(record?.selection&&(record.selection.kind!==selection.kind||record.selection.id!==selection.id))continue;
  if(record?.success===false||unitCase(model,selection)!==base)continue;
  choices.push(selection);
 }
 return choices;
}
module.exports={unitCase,equivalentUnitSelections};
