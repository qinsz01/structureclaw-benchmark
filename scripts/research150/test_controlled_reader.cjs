'use strict';
// Contract fixtures contain no candidate calls, solver executions or receipts.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const current=require('../research300_v3/controlled-evidence-v37.cjs');
const legacy=require('../research300_v3/controlled-evidence-v36.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function run({manifest,work}){
 fs.mkdirSync(work,{recursive:true});
 const cases=manifest?JSON.parse(fs.readFileSync(manifest)).cases:[
  ...['STD','MM','INT'].flatMap(f=>['L1','L2'].flatMap(l=>['zh','en'].map(g=>({id:`R150-${f}-${l}-${g}-01`,turns:[{id:'t1'}]})))),
  {id:'V3-STD-001',turns:[{id:'t1'}]},
 ];
 let count=0,checks=0;
 function fixture(turns,entries=[],patch=()=>{}){
  const root=path.join(work,'fixture-'+String(++count).padStart(3,'0'));fs.mkdirSync(root);
  const rows=turns.map((t,i)=>{
   const name='answer-'+i+'.json',raw=Buffer.from(JSON.stringify({jobIds:[],testSentinel:i+.125}));fs.writeFileSync(path.join(root,name),raw);
   return {...t,captureComplete:true,environmentStatus:'ready',candidateStatus:'completed',currentJobIds:t.currentJobIds||[],answer:{path:name,sha256:sha(raw)}};
  });
  const index={schemaVersion:1,kind:'research300-v3-controlled-evidence-index',fixtureOnly:true,candidateCalls:0,nativeCalls:0,
   editionManifestSha256:'1'.repeat(64),sutCommit:'807f2bdb5bd2c0ef328be80a5ee882a42ab5ef91',inputProtocol:'verbatim-public-v3.2',executionSpecificationSha256:'2'.repeat(64),turns:rows,entries};patch(index,root);
  const raw=Buffer.from(JSON.stringify(index));fs.writeFileSync(path.join(root,'index.json'),raw);
  const options={root,indexPath:'index.json',indexSha256:sha(raw),editionManifestSha256:index.editionManifestSha256,sutCommit:index.sutCommit,inputProtocol:index.inputProtocol,executionSpecificationSha256:index.executionSpecificationSha256};
  return {root,index,options};
 }
 function error(fn,code,outcome){checks++;assert.throws(fn,e=>e.code===code&&(!outcome||e.outcome===outcome));}
 const all=cases.flatMap(c=>c.turns.map(t=>({caseId:c.id,turnId:t.id}))),full=fixture(all),reader=current.loadControlledIndex(full.options);
 for(const [i,t]of all.entries()){
  const result=reader.readAnswer(t.caseId,t.turnId);assert.equal(result.answer.testSentinel,i+.125);assert.deepEqual(result.jobs,[]);assert.deepEqual(result.currentJobIds,[]);assert.equal(result.originalAnswerUnchanged,true);checks++;
 }
 error(()=>legacy.loadControlledIndex(full.options),'CAPTURE_TURN_INVALID');
 const prior=fixture(['A','B','C','M'].map(v=>({caseId:'V3-STD-001-'+v,turnId:'t1'})));
 const old=legacy.loadControlledIndex(prior.options),both=current.loadControlledIndex(prior.options);
 for(const t of prior.index.turns){assert.deepEqual(both.readAnswer(t.caseId,t.turnId),old.readAnswer(t.caseId,t.turnId));checks++;}
 for(const id of ['R150-STD-L3-en-01','R150-OTHER-L1-en-01','R150-STD-L1-en-1','V3-STD-001-M/../x','', 'v3-std-001']){
  const f=fixture([{caseId:id,turnId:'t1'}]);error(()=>current.loadControlledIndex(f.options),'CAPTURE_TURN_INVALID');
 }
 const id=all[0].caseId,other=all.find(t=>t.caseId!==id).caseId,handle='a'.repeat(32);
 const entry={caseId:id,turnId:'t2',evidenceId:handle,engine:'OpenSees',origin:'broker',files:{}};
 const ownership=fixture([{caseId:id,turnId:'t1'},{caseId:id,turnId:'t2',currentJobIds:[handle]},{caseId:other,turnId:'t1'}],[entry]);
 const owner=current.loadControlledIndex(ownership.options);
 error(()=>owner.resolveAnswer({jobIds:[handle]},id,'t1'),'EVIDENCE_NOT_RELEASED','candidate_failure');
 error(()=>owner.resolveAnswer({jobIds:[handle]},other,'t1'),'EVIDENCE_NOT_RELEASED','candidate_failure');
 // An accepted namespace/handle never fabricates a native execution proof.
 error(()=>owner.resolveAnswer({jobIds:[handle]},id,'t2'),'EVIDENCE_SEAL_MISSING');
 const failed=fixture([{caseId:id,turnId:'t1'}],[],i=>{i.turns[0].candidateStatus='candidate_failed';});
 error(()=>current.loadControlledIndex(failed.options).readAnswer(id,'t1'),'CANDIDATE_TURN_FAILED','candidate_failure');
 const blocked=fixture([{caseId:id,turnId:'t1'}],[],i=>{i.turns[0].candidateStatus='service_blocked';});
 error(()=>current.loadControlledIndex(blocked.options).readAnswer(id,'t1'),'ENVIRONMENT_OR_SERVICE_BLOCKED','blocked_configuration');
 const missing=fixture([{caseId:id,turnId:'t1'}],[],i=>{delete i.turns[0].answer;});
 error(()=>current.loadControlledIndex(missing.options).readAnswer(id,'t1'),'ANSWER_NOT_SUBMITTED','candidate_failure');
 const corrupt=fixture([{caseId:id,turnId:'t1'}]);fs.appendFileSync(path.join(corrupt.root,'answer-0.json'),' ');
 error(()=>current.loadControlledIndex(corrupt.options).readAnswer(id,'t1'),'EVIDENCE_HASH_MISMATCH');
 const foreign=fixture([{caseId:id,turnId:'t1',currentJobIds:[handle]}],[{...entry,caseId:other,turnId:'t1'}]);
 error(()=>current.loadControlledIndex(foreign.options),'CAPTURE_ATTEMPT_UNBOUND');
 return {passed:true,checks,registeredCases:cases.length,registeredTurns:all.length,legacyBehaviorRetained:true,candidateCalls:0,nativeCalls:0,fixturesOnly:true};
}
if(require.main===module){
 const args=process.argv.slice(2),options={};for(let i=0;i<args.length;i+=2)options[args[i]]=args[i+1];
 const root=path.resolve(__dirname,'../..'),base=path.join(root,'.bench-work');fs.mkdirSync(base,{recursive:true});
 const result=run({manifest:options['--manifest'],work:options['--work']||fs.mkdtempSync(path.join(base,'research150-reader-contract-'))});
 if(options['--output'])fs.writeFileSync(options['--output'],JSON.stringify(result,null,2)+'\n',{flag:'wx'});
 process.stdout.write(JSON.stringify(result)+'\n');
}
module.exports={run};
