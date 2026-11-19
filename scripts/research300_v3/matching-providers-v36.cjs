'use strict';
// Each reported job serves a distinct issued selection. One actual result may
// also serve equivalent selections; every edge still passes the native reader.
function matchingProviders(model,selections,jobs,provider){
 if(jobs.length>selections.length)throw Error('Extraneous C/M structural evidence');
 const owner=Array(selections.length).fill(-1),cache=new Map();let lastError;
 function edge(i,j){
  const key=i+':'+j;if(!cache.has(key)){
   try{cache.set(key,provider(model,selections[i],[jobs[j]]));}
   catch(error){lastError=error;cache.set(key,null);}
  }return cache.get(key);
 }
 function place(j,seen){
  const preferred=i=>Object.hasOwn(jobs[j].state?.analysisResult?.results||{},selections[i].kind+':'+selections[i].id);
  const order=selections.map((_,i)=>i).sort((a,b)=>Number(preferred(b))-Number(preferred(a)));
  for(const i of order){
   if(seen.has(i)||!edge(i,j))continue;seen.add(i);
   if(owner[i]===-1||place(owner[i],seen)){owner[i]=j;return true;}
  }return false;
 }
 for(let j=0;j<jobs.length;j++)if(!place(j,new Set()))throw Error('Extraneous C/M structural evidence: '+(lastError?.message||'no complete matching'));
 return selections.map((selection,i)=>owner[i]===-1?provider(model,selection,jobs):edge(i,owner[i]));
}
module.exports={matchingProviders};
