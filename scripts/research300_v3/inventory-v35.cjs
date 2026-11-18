'use strict';
const {readSealed}=require('./controlled-evidence-v35.cjs');
// Authenticate every inventoried artifact. Local capture failures belong to
// their issued turn, even if the candidate omitted that attempt from its answer.
function auditInventory(root,inventory,index){
 const owners=new Map(),errors=new Map(),issued=new Set();
 for(const turn of index.turns){
  const key=turn.caseId+'/'+turn.turnId;
  issued.add(key);
  for(const id of turn.currentJobIds)owners.set(id,key);
  if(turn.answer)owners.set(turn.answer.path,key);
 }
 for(const entry of index.entries){
  const key=entry.caseId+'/'+entry.turnId;
  for(const file of Object.values(entry.files||{}))owners.set(file.path,key);
 }
 for(const file of inventory.files){
  try{readSealed(root,file);}catch(error){
   const parts=typeof file.path==='string'?file.path.split('/'):[];
   const turnKey=parts[1]+'/'+parts[2];
   const captureOwner=parts.length>3&&parts[0]==='runs'&&issued.has(turnKey)
    &&parts.every(p=>p&&p!=='.'&&p!=='..')?turnKey:undefined;
   const key=owners.get(file.path)||parts.map(p=>owners.get(p)).find(Boolean)||captureOwner;
   if(!key)throw error; // Corrupt global configuration is not a turn result.
   if(!errors.has(key))errors.set(key,error);
  }
 }
 return errors;
}
module.exports={auditInventory};
