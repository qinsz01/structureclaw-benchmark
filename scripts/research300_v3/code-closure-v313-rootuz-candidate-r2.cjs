'use strict';
// Fresh candidate closure, not the immutable old108 manifest/identity.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const previous=require('./code-closure-v312.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ['project-root-uz-contract-candidate-r2.cjs','evaluate-v313-rootuz-candidate-r2.cjs','report-review-v313-rootuz-candidate-r2.cjs','code-closure-v313-rootuz-candidate-r2.cjs'])
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 assert.equal(Object.keys(files).length,112,'COMPLETE_CANDIDATE_NUMERIC_CLOSURE_MUST_HAVE_112_FILES');
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
