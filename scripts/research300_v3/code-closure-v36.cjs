'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const ROOT=path.resolve(__dirname,'../..');
function codeBinding(){
 const pending=['code-closure-v36.cjs','evaluate-v36.cjs','engineering-metrics-v36.cjs','controlled-evidence-v35.cjs','check_native_v36.cjs','check-corpus-v36.cjs']
  .map(name=>path.join(__dirname,name)),seen=new Map();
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
