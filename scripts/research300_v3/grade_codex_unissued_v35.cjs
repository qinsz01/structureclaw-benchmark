'use strict';
// Synthetic coverage tests use compiledGrade directly. The CLI always verifies
// the sealed, single-use, never-dispatched authorization before selecting cases.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process'),Module=require('node:module');
const {readSealed}=require('./controlled-evidence-v35.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function compiledGrade(caseIds,source,scopeName='v5-unissued-continuation'){
 const file=path.join(__dirname,'grade_codex_corpus_v3v5.cjs');source??=fs.readFileSync(file,'utf8');
 const scope="'v5-levels-calibration'].includes(spec.scope)";
 if(source.split(scope).length!==2)throw Error('Scope guard changed');
 source=source.replace(scope,"'v5-levels-calibration',"+JSON.stringify(scopeName)+"].includes(spec.scope)");
 const selector=/ const cases=high\.filter\([^\n]+;\n/g;
 if([...source.matchAll(selector)].length!==1)throw Error('Fixed selection guard changed');
 source=source.replace(selector,' const cases=high.filter(c=>APPROVED_UNISSUED.has(c.id));\n');
 source=source.replace("'use strict';","'use strict';\nconst APPROVED_UNISSUED=new Set("+JSON.stringify(caseIds)+");");
 const adapted=new Module(file,module);adapted.filename=file;adapted.paths=module.paths;adapted._compile(source,file);
 return adapted.exports.grade;
}
function grade(options){
 const pin=JSON.parse(fs.readFileSync(options.pinPath));
 if(sha(fs.readFileSync(options.pinPath))!==options.pinSha256)throw Error('OPERATOR_PIN_REQUIRED');
 const spec=JSON.parse(readSealed(options.controlRoot,pin.specification));
 const python=process.env.SCLAW_BENCH_PYTHON;if(!python)throw Error('Pinned Python required');
 const verified=JSON.parse(cp.execFileSync(python,['-m','scripts.research300_v3.continue_codex_unissued_v35','--verify','--edition',options.edition,'--control-root',options.controlRoot,'--pin',options.pinPath,'--pin-sha256',options.pinSha256],{cwd:path.resolve(__dirname,'../..'),encoding:'utf8'}));
 const file=path.join(__dirname,'grade_codex_corpus_v3v5.cjs'),source=fs.readFileSync(file,'utf8');
 const binding=JSON.parse(readSealed(options.controlRoot,pin.sourceBinding));
 if(binding.controllerCode['scripts/research300_v3/grade_codex_corpus_v3v5.cjs']!==sha(Buffer.from(source)))throw Error('Frozen grader changed');
 if(binding.controllerCode['scripts/research300_v3/grade_codex_unissued_v35.cjs']!==sha(fs.readFileSync(__filename)))throw Error('Continuation grader changed');
 return {...compiledGrade(verified.caseIds,source)(options),collectionContinuation:{kind:spec.scope,caseIds:verified.caseIds,turns:verified.turns,numericalGraderUnchanged:true}};
}
if(require.main===module){
 try{
  const fields={'--edition':'edition','--control-root':'controlRoot','--pin':'pinPath','--pin-sha256':'pinSha256','--output':'output'},options={},args=process.argv.slice(2);
  for(let i=0;i<args.length;i++){if(!fields[args[i]]||!args[i+1])throw Error('Explicit options required');options[fields[args[i]]]=args[++i];}
  if(!Object.values(fields).every(k=>options[k]))throw Error('All paths required');
  for(const k of ['edition','controlRoot','pinPath'])options[k]=fs.realpathSync(options[k]);
  const output=path.resolve(options.output);for(const root of [options.edition,options.controlRoot])if(output===root||output.startsWith(root+path.sep))throw Error('Output must be outside inputs');
  const result=grade(options);fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify({output,counts:result.counts,turns:result.plannedTurns})+'\n');
 }catch(error){process.stderr.write(JSON.stringify({status:'ungradable',message:error.message})+'\n');process.exitCode=2;}
}
module.exports={grade,compiledGrade};
