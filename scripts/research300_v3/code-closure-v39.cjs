'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const previous=require('./code-closure-v38.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ['code-closure-v39.cjs','evaluate-v39.cjs','physical-v39.cjs','report-review-v39.cjs','rescore_research150_v39.cjs','axial-release-view-v39.cjs','cohort-input-v39.cjs','commercial-physical-v39.cjs','equivalent-nodal-v39.cjs','force-report-axes-v39.cjs','global-datum-v39.cjs','static-report-axes-v39.cjs'])
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
