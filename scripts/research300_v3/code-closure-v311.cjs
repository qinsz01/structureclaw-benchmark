'use strict';
// New comparison entry only; the entire frozen a51 closure remains byte-bound.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const previous=require('./code-closure-v310.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ['evaluate-v311.cjs','physical-v311.cjs','physical-base-ea-v311.cjs','human-ea-serial-v311.cjs','code-closure-v311.cjs','report-review-v311.cjs','legacy-reference-views-v312.cjs'])
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
