'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const ROOT=path.resolve(__dirname,'../..');
function codeBinding(){
 const pending=['code-closure-v35.cjs','grade_candidate_v35.cjs','grade_codex_corpus_v3v5.cjs','evaluate-v35.cjs','engineering-metrics-v35.cjs','controlled-evidence-v32.cjs','check_native_v35.cjs','check-corpus-v35.cjs']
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
