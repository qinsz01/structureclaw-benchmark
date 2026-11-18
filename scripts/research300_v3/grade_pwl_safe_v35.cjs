'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),Module=require('node:module'),cp=require('node:child_process'),assert=require('node:assert/strict');
const {readSealed}=require('./controlled-evidence-v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function grade(options){
 const pinBytes=fs.readFileSync(options.pinPath);assert.equal(sha(pinBytes),options.pinSha256);
 const pin=JSON.parse(pinBytes),spec=JSON.parse(readSealed(options.controlRoot,pin.specification));
 const auth=JSON.parse(readSealed(options.controlRoot,spec.pilotAuthority)),recovery=auth.unissuedContinuation;
 if(!recovery)return {...require('./grade_pwl_weak_v35.cjs').grade(options),maintenanceGraderSha256:sha(fs.readFileSync(__filename))};
 const authority=path.join(path.dirname(options.output),'verify-'+path.basename(options.controlRoot)+'.json');
 fs.writeFileSync(authority,JSON.stringify(recovery,null,2)+'\n',{flag:'wx'});
 const python=process.env.SCLAW_BENCH_PYTHON;assert(python);
 const proof=JSON.parse(cp.execFileSync(python,['-m','scripts.research300_v3.run_pwl_safe_v35','--verify-continuation',authority],{cwd:path.resolve(__dirname,'../..'),encoding:'utf8'}));
 assert.deepEqual(proof,recovery);assert.equal(auth.registrationSha256,recovery.registrationSha256);
 const claim=JSON.parse(fs.readFileSync(recovery.originalPin+'.unissued-claim.json'));
 assert.equal(claim.work,fs.realpathSync(options.controlRoot));assert.deepEqual(claim.authority,recovery);
 const file=path.join(__dirname,'grade_pwl_weak_v35.cjs');let source=fs.readFileSync(file,'utf8');
 const before="let ids=spec.model==='gpt-6.1-sol'?reg.rerunCaseIds:reg.sampleCaseIds;";
 assert.equal(source.split(before).length,2);source=source.replace(before,'let ids=auth.unissuedContinuation.caseIds;');
 const adapted=new Module(file,module);adapted.filename=file;adapted.paths=module.paths;adapted._compile(source,file);
 return {...adapted.exports.grade(options),unissuedContinuation:recovery,maintenanceGraderSha256:sha(fs.readFileSync(__filename))};
}
if(require.main===module){try{
 const fields={'--edition':'edition','--control-root':'controlRoot','--pin':'pinPath','--pin-sha256':'pinSha256','--inspection-gate':'inspectionGate','--inspection-gate-sha256':'inspectionGateSha256','--output':'output'},o={},args=process.argv.slice(2);
 for(let i=0;i<args.length;i++){assert(fields[args[i]]&&args[i+1]);o[fields[args[i]]]=args[++i];}assert(Object.values(fields).every(k=>o[k]));
 for(const root of [o.edition,o.controlRoot])assert(!path.resolve(o.output).startsWith(path.resolve(root)+path.sep));
 const result=grade(o);fs.writeFileSync(o.output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify({counts:result.counts,turns:result.plannedTurns}));
}catch(error){console.error(error.stack);process.exitCode=2;}}
module.exports={grade};
