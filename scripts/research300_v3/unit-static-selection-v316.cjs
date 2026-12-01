'use strict';
const previous=require('./unit-static-selection-v38.cjs');
function equivalentUnitSelections(model,required,results){
 const ordinary=previous.equivalentUnitSelections(model,required,results);
 if(ordinary.length||required?.kind!=='combination'||(model.load_combinations||[]).some(c=>c.id===required.id)||
  !(model.load_cases||[]).some(c=>c.id===required.id))return ordinary;
 // Trusted caller's preceding complete physical comparison has mapped a
 // reference single-factor-1 combination to this actual basic-case id.
 return previous.equivalentUnitSelections(model,{kind:'case',id:required.id},results);
}
module.exports={...previous,equivalentUnitSelections};
