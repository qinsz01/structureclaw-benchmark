'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const previous=require('./code-closure-v37.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ['code-closure-v38.cjs','evaluate-v38.cjs','unit-static-selection-v38.cjs','grade_research150_v38.cjs','rescore_research150_v38.cjs']){
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 }
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
