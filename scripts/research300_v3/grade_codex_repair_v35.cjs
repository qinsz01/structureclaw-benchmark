'use strict';
// Only the source-difference-authorized complete repair scope is selectable.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process');
const {readSealed}=require('./controlled-evidence-v35.cjs');
const {compiledGrade}=require('./grade_codex_unissued_v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function grade(options){
 const pin=JSON.parse(fs.readFileSync(options.pinPath));
 if(sha(fs.readFileSync(options.pinPath))!==options.pinSha256)throw Error('OPERATOR_PIN_REQUIRED');
 const python=process.env.SCLAW_BENCH_PYTHON;if(!python)throw Error('Pinned Python required');
 const verified=JSON.parse(cp.execFileSync(python,['-m','scripts.research300_v3.run_codex_repair_v35','--verify','--edition',options.edition,'--control-root',options.controlRoot,'--pin',options.pinPath,'--pin-sha256',options.pinSha256],{cwd:path.resolve(__dirname,'../..'),encoding:'utf8'}));
 const binding=JSON.parse(readSealed(options.controlRoot,pin.sourceBinding));
 for(const name of ['grade_codex_repair_v35.cjs','grade_codex_unissued_v35.cjs']){
  if(binding.controllerCode['scripts/research300_v3/'+name]!==sha(fs.readFileSync(path.join(__dirname,name))))throw Error('Repair grading controller changed');
 }
 const source=fs.readFileSync(path.join(__dirname,'grade_codex_corpus_v3v5.cjs'),'utf8');
 return {...compiledGrade(verified.caseIds,source,'v5-prompt-repair')(options),
  promptRepair:{phase:verified.phase,cases:verified.caseIds,turns:verified.turns,difficultyCalibration:false}};
}
if(require.main===module){
 try{
  const fields={'--edition':'edition','--control-root':'controlRoot','--pin':'pinPath','--pin-sha256':'pinSha256','--output':'output'},o={},args=process.argv.slice(2);
  for(let i=0;i<args.length;i++){if(!fields[args[i]]||!args[i+1])throw Error('Explicit options required');o[fields[args[i]]]=args[++i];}
  if(!Object.values(fields).every(k=>o[k]))throw Error('All paths required');
  for(const k of ['edition','controlRoot','pinPath'])o[k]=fs.realpathSync(o[k]);
  const output=path.resolve(o.output);for(const root of [o.edition,o.controlRoot])if(output===root||output.startsWith(root+path.sep))throw Error('Output overlaps original inputs');
  const result=grade(o);fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify({output,counts:result.counts,turns:result.plannedTurns})+'\n');
 }catch(error){process.stderr.write(JSON.stringify({status:'ungradable',message:error.message})+'\n');process.exitCode=2;}
}
module.exports={grade};
