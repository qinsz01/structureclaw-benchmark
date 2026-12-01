'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const previous=require('./code-closure-v39.cjs');
function codeBinding(){
 const files={...previous.codeBinding()};
 for(const name of ["batch_design_v7.py", "norms_v7.py", "member_checks_v7.py", "design_v7.py", "resolve_design_v7.py", "evaluate-design-v310.cjs", "human-evaluate-v310.cjs", "evaluate-v310.cjs", "report-review-v310.cjs", "rescore_research150_v310.cjs", "code-closure-v310.cjs", "physical-v310.cjs", "human-section-axes-v310.cjs", "unloaded-axial-view-v310.cjs", "commercial-numeric-view-v310.cjs", "point-endpoint-view-v310.cjs", "legacy-reference-views-v311.cjs"])
  files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');
 for(const relative of ['scripts/pilot30/cases.py'])
  files[relative]=crypto.createHash('sha256').update(fs.readFileSync(path.resolve(__dirname,'../..',relative))).digest('hex');
 return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
module.exports={codeBinding};
