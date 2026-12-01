'use strict';
// Dormant candidate119; all112 predecessor source bytes remain available.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const previous=require('./code-closure-v313-rootuz-candidate-r2.cjs');
const added=['native_rootuz_algebra_candidate_r2.py','protected-native-rootuz-view-candidate-r2.cjs','human-evaluate-v313-rootuz-native-candidate-r2.cjs','evaluate-v313-rootuz-native-candidate-r2.cjs','report-review-v313-rootuz-native-candidate-r2.cjs','project-root-uz-contract-native-candidate-r2.cjs','code-closure-v313-rootuz-native-candidate-r2.cjs'];
function codeBinding(){const files={...previous.codeBinding()};for(const name of added)files['scripts/research300_v3/'+name]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,name))).digest('hex');assert.equal(Object.keys(files).length,119);return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));}
module.exports={codeBinding};
