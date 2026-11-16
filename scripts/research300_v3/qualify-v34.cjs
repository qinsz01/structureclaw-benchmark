// v3.1 review of full-suite evidence; frozen predecessor qualify.cjs SHA256 1c40eafa8fb6a2f7cc81e1f24a17931f71ec7d3f3d1655d7a862f9138988e18b.
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const e=require('./evaluate-v34.cjs');
const read=p=>JSON.parse(fs.readFileSync(p)),clone=structuredClone;
const {controls}=require('./controls-v34.cjs');
function main(){
 const argv=process.argv.slice(2),args={};if(argv[0]?.startsWith('--'))for(let i=0;i<argv.length;i+=2)args[argv[i]]=argv[i+1];
 const [edition,work,output]=(argv[0]?.startsWith('--')?[args['--edition'],args['--work'],args['--output']]:argv).map(p=>path.resolve(p));const manifest=read(path.join(edition,'manifest.json'));fs.mkdirSync(output,{recursive:false});let positives=0,failed=0,controlCount=0,controlFailed=0;const rows=[];
 for(const row of manifest.files){const file=path.resolve(edition,row.path);if(!file.startsWith(edition+path.sep)||crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==row.sha256)throw Error('Edition bytes changed: '+row.path);}
 const selection=args['--case-list']?read(args['--case-list']):manifest.cases.map(c=>c.id);
 if(!Array.isArray(selection)||new Set(selection).size!==selection.length||selection.some(id=>!manifest.cases.some(c=>c.id===id)))throw Error('Unknown or repeated qualification case');
 const cases=manifest.cases.filter(c=>selection.includes(c.id));
 for(const c of cases)for(const t of c.turns){
  const dir=path.join(work,'runs',c.id,t.id),ref=read(path.join(edition,t.private));
  try{
   const capture=read(path.join(dir,'capture.json')),jobs=e.loadJobs(work,c.id,capture.jobIds),groupFile=path.join(dir,'job-groups.json'),groups=fs.existsSync(groupFile)?read(groupFile):{};
   const a=e.oracleAnswer(ref,jobs,groups),result=e.evaluate(ref,a,jobs,capture.currentJobIds),cs=controls(ref,a,jobs,capture.currentJobIds),dest=path.join(output,c.id,t.id);fs.mkdirSync(dest,{recursive:true});
   fs.writeFileSync(path.join(dest,'answer.json'),JSON.stringify(a,null,2)+'\n');fs.writeFileSync(path.join(dest,'evaluation.json'),JSON.stringify(result,null,2)+'\n');fs.writeFileSync(path.join(dest,'controls.json'),JSON.stringify(cs,null,2)+'\n');positives+=result.passed;failed+=!result.passed;controlCount+=cs.length;controlFailed+=cs.filter(c=>!c.passed).length;
   const row={caseId:c.id,turnId:t.id,kind:ref.kind,positive:result.passed,controls:cs.length,controlFailures:cs.filter(c=>!c.passed).map(c=>c.name),failures:result.metrics.filter(m=>!m.pass)};rows.push(row);console.log(JSON.stringify(row));
  }catch(error){failed++;const row={caseId:c.id,turnId:t.id,positive:false,error:error.stack};rows.push(row);console.log(JSON.stringify(row));}
 }
 const codeBinding=require('./code-closure-v34.cjs').codeBinding();
 const result={evaluationRevision:'v3.4.1',candidateInvocations:0,positiveTurns:rows.length,cases:cases.length,turns:rows.length,passedTurns:positives,failedControls:controlFailed,fullEditionCoverage:rows.length===manifest.cases.reduce((s,c)=>s+c.turns.length,0),positivePassed:positives,positiveFailed:failed,controls:controlCount,controlFailed,allPassed:failed===0&&controlFailed===0,candidateCalls:0,codeBinding,manifestSha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(edition,'manifest.json'))).digest('hex'),rows};fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({...result,rows:undefined}));process.exitCode=result.allPassed?0:1;
}
if(require.main===module)main();module.exports={controls};
