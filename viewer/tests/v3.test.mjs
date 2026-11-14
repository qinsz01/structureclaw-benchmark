import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import ts from 'typescript';
import {exportV3,goldChecks} from '../scripts/export-v3.mjs';

const edition=new URL('../../corpora/research300-v3-v1/',import.meta.url);
const read=file=>JSON.parse(fs.readFileSync(file,'utf8'));
const source=fs.readFileSync(new URL('../src/v3-data.ts',import.meta.url),'utf8');
const api=await import('data:text/javascript;base64,'+Buffer.from(ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText).toString('base64'));

test('v3 exports all 300 cases / 560 turns from corpus alone, with byte-bound public and reference files',()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'viewer-v3-'));
 try{
  const result=exportV3({output:path.join(temp,'site'),goldFiles:[path.join(temp,'absent.json')]});
  assert.equal(result.v3Cases,300);assert.equal(result.turns,560);assert.equal(result.goldTurns,0);
  const bank=read(path.join(temp,'site/catalogue.json'));
  assert.equal(bank.reviewerOnly,true);assert.equal('candidate'in bank,false);assert.equal('preflight'in bank,false);
  for(const c of bank.cases)for(const t of c.turns){
   assert.equal(t.task.caseId,c.id);assert.equal(t.task.turnId,t.id);assert.deepEqual(t.goldChecks,[]);
   assert.ok(t.files.some(f=>f.name==='task.json'));
   for(const name of t.task.attachments)assert.ok(t.files.some(f=>f.name===name));
   for(const f of [...t.files,{path:t.reference,sha256:t.referenceSha256}]){
    const bytes=fs.readFileSync(path.join(temp,'site',f.path));
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),f.sha256,f.path);
   }
   const r=read(path.join(temp,'site',t.reference));
   assert.ok(r.model||r.scenarios?.length||r.truths?.length,t.reference);
   if(r.truths)assert.equal(r.truths.length,27);
   for(const d of t.derivedReference){
    assert.equal(d.value,r.requests.find(q=>q.id===d.governingOperand).value);
    assert.ok(d.tolerance.absolute>0);assert.equal(d.tolerance.relative,0);
   }
  }
  assert.throws(()=>exportV3({output:new URL('../src',import.meta.url).pathname}),/Unsafe/);
  fs.symlinkSync(path.join(temp,'site'),path.join(temp,'link'));
  assert.throws(()=>exportV3({output:path.join(temp,'link')}),/Symlink/);
 }finally{fs.rmSync(temp,{recursive:true,force:true});}
});

test('optional gold checks preserve original, calibrated, assumed and numeric variants, including failure reasons',()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'viewer-gold-')),file=path.join(temp,'grading.json');
 const row={caseId:'case',turnId:'t1',passed:false,error:{code:'READBACK_FAILED'},result:{metrics:[{name:'trace',pass:false,detail:'missing job'}]}};
 try{
  fs.writeFileSync(file,JSON.stringify({official:{rows:[row]},calibrated:{official:{rows:[{...row,passed:true}]}},assumed:{numeric:{rows:[row]}}}));
  const checks=goldChecks([file,path.join(temp,'missing')],new Set(['case/t1'])).get('case/t1');
  assert.equal(checks.length,3);assert.deepEqual(checks.map(c=>c.passed),[false,true,false]);
  assert.match(JSON.stringify(checks[0].reasons),/READBACK_FAILED/);assert.match(JSON.stringify(checks[0].reasons),/missing job/);
  assert.match(checks[1].source,/calibrated.official/);
  assert.throws(()=>goldChecks([file],new Set()),/Invalid gold-control/);
  fs.writeFileSync(file,JSON.stringify({official:{rows:[row,row]}}));
  assert.throws(()=>goldChecks([file],new Set(['case/t1'])),/Invalid gold-control/);
 }finally{fs.rmSync(temp,{recursive:true,force:true});}
});

test('project views apply recorded design loads and sections, and label rigid component templates honestly',()=>{
 for(const id of ['V3-INT-071','V3-INT-086']){
  const r=read(new URL(`cases/${id}/private/t1.json`,edition));
  const before=JSON.stringify(r),truth=r.truths.find(t=>r.optimalDesigns.includes(t.id))||r.truths[0];
  const models=api.projectModels(r,truth);
  assert.equal(models.length,id==='V3-INT-086'?3:2);
  const [label,model]=models.at(-1);
  const prefix=id==='V3-INT-086'?'combined':'upper';
  assert.match(label,new RegExp(truth.id));
  assert.deepEqual(model.sections,truth[prefix+'Sections']);assert.deepEqual(model.load_cases,truth[prefix+'LoadCases']);
  if(prefix==='combined')assert.match(models[0][0],/模板/);
  assert.equal(JSON.stringify(r),before,'do not mutate frozen references');
 }
});
