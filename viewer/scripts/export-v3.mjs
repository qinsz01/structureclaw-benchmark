import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import quantities from '../../lib/requested-quantities.cjs';
import {parseDxf} from './dxf.mjs';

const viewer=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const edition=path.join(path.dirname(viewer),'corpora/research300-v3-v1');
const read=file=>JSON.parse(fs.readFileSync(file,'utf8'));
const digest=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');

// Preserve each optional grading variant independently; never call these candidate scores.
export function goldChecks(files,issuedTurns){
 const checks=new Map();
 for(const file of files.filter(Boolean)){
  if(!fs.existsSync(file))continue;
  function visit(value,route=[]){
   if(!value||typeof value!=='object')return;
   if(Array.isArray(value.rows)){
    const seen=new Set();
    for(const row of value.rows){
     const key=row.caseId+'/'+row.turnId;
     if(!issuedTurns.has(key)||seen.has(key)||typeof row.passed!=='boolean')throw Error('Invalid gold-control turn: '+key);
     seen.add(key);
     const result=row.result||{};
     const check={source:path.basename(file)+':'+route.join('.'),passed:row.passed,
      outcome:row.outcome||row.status,revision:result.evaluationRevision,nativeReadback:row.nativeReadback,
      reasons:[row.error,row.failures,result.reviewReasons,result.metrics?.filter(m=>m.pass===false),row.comparisons?.filter(c=>c.passed===false)].filter(v=>v&&(!Array.isArray(v)||v.length))};
     if(!checks.has(key))checks.set(key,[]);
     checks.get(key).push(check);
    }
   }
   for(const [key,child]of Object.entries(value))if(key!=='rows'&&!Array.isArray(child))visit(child,[...route,key]);
  }
  visit(read(file));
 }
 return checks;
}

export function exportV3({output=path.join(viewer,'public/research300-v3'),goldFiles=(process.env.SCLAW_V3_GOLD_GRADING||'').split(path.delimiter)}={}){
 output=path.resolve(output);
 const root=path.dirname(viewer);
 if(output!==path.join(viewer,'public/research300-v3')&&(root===output||root.startsWith(output+path.sep)||output.startsWith(root+path.sep)))throw Error('Unsafe v3 output');
 for(let dir=output;dir!==path.dirname(dir);dir=path.dirname(dir))if(fs.existsSync(dir)&&fs.lstatSync(dir).isSymbolicLink())throw Error('Symlink in v3 output');
 const manifest=read(path.join(edition,'manifest.json'));
 const hashes=new Map(manifest.files.map(row=>[row.path,row.sha256]));
 const issued=new Set(manifest.cases.flatMap(c=>c.turns.map(t=>c.id+'/'+t.id)));
 const checks=goldChecks(goldFiles,issued),copies=new Map();
 function bound(name){
  if(path.isAbsolute(name)||name.split('/').includes('..'))throw Error('Unsafe corpus path');
  const source=path.join(edition,name);
  for(let dir=source;dir!==edition;dir=path.dirname(dir))if(fs.lstatSync(dir).isSymbolicLink())throw Error('Symlink in corpus');
  const bytes=fs.readFileSync(source);
  if(!hashes.has(name)||digest(bytes)!==hashes.get(name))throw Error('Corpus binding differs: '+name);
  copies.set(name,source);return bytes;
 }
 const cases=manifest.cases.map(c=>({...c,turns:c.turns.map(t=>{
  const files=manifest.files.filter(f=>f.path.startsWith(t.public+'/')).map(f=>({name:f.path.slice(t.public.length+1),path:f.path,sha256:f.sha256}));
  for(const f of files)bound(f.path);
  const task=JSON.parse(bound(t.public+'/task.json'));
  if(task.attachments.some(name=>!files.some(f=>f.name===name)))throw Error('Missing public attachment');
  const reference=JSON.parse(bound(t.private));
  const derived=reference.derived?.length?quantities.evaluateDerivedQuantities(reference.requests,reference.derived):{pass:true,values:[]};
  if(!derived.pass)throw Error('Invalid derived reference: '+derived.failures.join('; '));
  return {id:t.id,base:t.public,task,files,reference:t.private,referenceSha256:hashes.get(t.private),derivedReference:derived.values,goldChecks:checks.get(c.id+'/'+t.id)||[]};
 })}));
 const turns=cases.reduce((n,c)=>n+c.turns.length,0);
 if(cases.length!==300||turns!==560)throw Error('V3 corpus counts differ');
 // Validate all bindings before replacing generated output. Originals stay byte-for-byte intact.
 fs.rmSync(output,{recursive:true,force:true});fs.mkdirSync(output,{recursive:true});
 for(const [name,source]of copies){
  const target=path.join(output,name);fs.mkdirSync(path.dirname(target),{recursive:true});fs.copyFileSync(source,target);
  if(/\.dxf$/i.test(name))fs.writeFileSync(target+'.json',JSON.stringify(parseDxf(fs.readFileSync(source,'utf8'))));
 }
 fs.writeFileSync(path.join(output,'catalogue.json'),JSON.stringify({summary:manifest.summary,cases,manifestSha256:digest(fs.readFileSync(path.join(edition,'manifest.json'))),reviewerOnly:true,note:'维护者审阅：含标准答案，不得作为被评测模型输入。'}));
 // Keep existing bookmarked entry URLs working in dev and static builds.
 fs.writeFileSync(path.join(output,'index.html'),'<!doctype html><meta charset="utf-8"><title>v3 审阅</title><a href="../v3/index.html">打开 v3 审阅网站</a><script>location.replace("../v3/index.html"+location.hash)</script>');
 const result={v3Cases:cases.length,turns,files:copies.size,goldTurns:checks.size};
 console.log(JSON.stringify(result));return result;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))exportV3({goldFiles:process.argv.length>2?process.argv.slice(2):(process.env.SCLAW_V3_GOLD_GRADING||'').split(path.delimiter)});
