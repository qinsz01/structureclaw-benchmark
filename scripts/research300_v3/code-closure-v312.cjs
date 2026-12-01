'use strict';
// The frozen v3.11 closure is unchanged; only the four new v3.12 sources are added.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const previous=require('./code-closure-v311.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ['equivalent-nodal-v312.cjs','evaluate-v312.cjs','report-review-v312.cjs','code-closure-v312.cjs'])
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
