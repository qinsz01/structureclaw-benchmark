'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const ROOT=path.resolve(__dirname,'../..');
function codeBinding(){
 const pending=['code-closure-v36.cjs','evaluate-v36.cjs','engineering-metrics-v36.cjs','controlled-evidence-v36.cjs','grade_probe_v36.cjs','grade_human_v36.cjs','inspect_human_v36.cjs','check_human_v36.cjs','check_native_v36.cjs','check-corpus-v36.cjs']
  .map(name=>path.join(__dirname,name)),seen=new Map();
 const python=['human_sections_v6.py','resolve_design_v6.py','design_v6.py','member_checks_v6.py','sections_v6.py','norms_v6.py',
  'mechanics_v6.py','mechanics.py','structures_v5.py','metrics_v5.py','metrics_v6.py','floor_loads_v5.py','model_states_v5.py','support.py','analyses.py'];
 pending.push(...python.map(name=>path.join(__dirname,name)));
 pending.push(...['references.py','tasks.py','models.py','engineering.py'].map(name=>path.resolve(__dirname,'../research300_v2',name)));
 pending.push(path.resolve(__dirname,'../research300/reference_solver.py'),path.resolve(__dirname,'../pilot30/independent.py'));
 while(pending.length){
  const file=fs.realpathSync(pending.pop());
  if(!file.startsWith(ROOT+path.sep))throw Error('SCORING_DEPENDENCY_OUTSIDE_REPOSITORY');
  const relative=path.relative(ROOT,file).split(path.sep).join('/');if(seen.has(relative))continue;
  const bytes=fs.readFileSync(file);seen.set(relative,crypto.createHash('sha256').update(bytes).digest('hex'));
  if(!file.endsWith('.cjs')&&!file.endsWith('.js'))continue;
  for(const match of bytes.toString('utf8').matchAll(/require\(\s*['"]([^'"]+)['"]\s*\)/g)){
   if(!match[1].startsWith('.'))continue;
   let child=path.resolve(path.dirname(file),match[1]);
   if(!fs.existsSync(child)&&fs.existsSync(child+'.cjs'))child+='.cjs';
   if(!fs.existsSync(child)&&fs.existsSync(child+'.js'))child+='.js';
   pending.push(child);
  }
 }
 return Object.fromEntries([...seen].sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
