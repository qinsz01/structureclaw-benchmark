import {mountReference,mountDrawing} from '../src/v3-reference';
import './style.css';

async function start(){
const $=id=>document.getElementById(id);
const origin={'original':'原创','source-adapted':'工程/文献改编','legacy-commercial':'保留商业题核'};
const data='../research300-v3/';
const bank=await fetch(data+'catalogue.json').then(r=>{if(!r.ok)throw Error('题库目录不可用，请先运行 npm run data:v3');return r.json();});
let chosen=null,turnIndex=0,assetVersion=0,referenceVersion=0,disposeReference=()=>{},disposeDrawing=()=>{};
let maintainer=localStorage.getItem('research-maintainer')==='true';
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function json(label,value){const detail=node('details');detail.append(node('summary',label),node('pre',JSON.stringify(value,null,2)));return detail;}
function locationTurn(){return new URLSearchParams(location.hash.split('?')[1]).get('turn');}
function save(){history.replaceState(null,'',`#${chosen.id}?turn=${chosen.turns[turnIndex].id}`);}
function showTurn(){
 disposeReference();disposeReference=()=>{};disposeDrawing();disposeDrawing=()=>{};
 const c=chosen,t=c.turns[turnIndex],panel=$('detail');panel.replaceChildren();assetVersion++;const referenceToken=++referenceVersion;
 $('maintainer').setAttribute('aria-pressed',String(maintainer));
 panel.append(node('div',`${c.id} · ${c.family} / ${c.level} · ${c.engine} · ${c.analysis} · ${c.inputMode}${c.integration?' · '+c.integration:''}`,'meta'),node('h2',c.title));
 panel.append(node('p',`${origin[c.origin]}${c.sourceId?' · '+c.sourceId:''} · ${c.split} · ${c.turns.length}轮`,'muted'));
 const nav=node('div',undefined,'turns');c.turns.forEach((turn,i)=>{const b=node('button',turn.id);b.setAttribute('aria-pressed',String(i===turnIndex));b.onclick=()=>{turnIndex=i;save();showTurn();};nav.append(b);});panel.append(nav);
 panel.append(node('h3','本轮公开任务'),node('p',t.task.instruction,'instruction'),json('查看完整任务要求',t.task));
 panel.append(node('h3','本轮全部公开输入'));
 const attachments=node('div',undefined,'attachments'),preview=node('div',undefined,'preview');
 async function display(file){
  disposeDrawing();disposeDrawing=()=>{};
  const token=++assetVersion,url=data+file.path;preview.replaceChildren();const link=node('a','单独打开 / 下载 '+file.name,'document-link');link.href=url;link.target='_blank';link.rel='noopener';preview.append(link);
  if(/\.png$/i.test(file.name)){const im=node('img');im.src=url;im.alt=file.name;im.loading='lazy';preview.append(im);}
  else if(/\.dxf$/i.test(file.name)){const host=node('div');preview.append(host);disposeDrawing=mountDrawing(host,url);}
  else{try{const r=await fetch(url);if(!r.ok)throw Error('附件不可用');const text=await r.text();if(token===assetVersion)preview.append(node('pre',text));}catch(error){if(token===assetVersion)preview.append(node('p',error.message));}}
 }
 function fileButtons(files,parent,prefix=''){for(const file of files){const b=node('button',prefix+file.name);b.onclick=()=>display(file);parent.append(b);}}
 fileButtons(t.files,attachments);panel.append(attachments);
 if(turnIndex>0){const previous=node('details'),files=node('div',undefined,'attachments');previous.append(node('summary','前轮公开资料（修订单未变更部分沿用；按轮次查阅）'));for(const turn of c.turns.slice(0,turnIndex))fileButtons(turn.files,files,turn.id+' / ');previous.append(files);panel.append(previous);}
 panel.append(preview);
 const initial=t.files.find(f=>/layout-01\.png$/.test(f.name))||t.files.find(f=>/\.png$/i.test(f.name))||t.files.find(f=>f.name==='engineering-brief.md')||t.files.find(f=>f.name==='load-zones.json')||t.files.find(f=>f.name!=='task.json');if(initial)display(initial);
 panel.append(node('h3','标准答案 · 模型与参考结果'));
 const download=node('a','下载本轮原始标准答案 JSON','document-link');download.href=data+t.reference;download.download=t.id+'.json';panel.append(download);
 const reference=node('div','正在读取标准答案…');panel.append(reference);
 fetch(data+t.reference).then(r=>{if(!r.ok)throw Error('标准答案不可用');return r.json();}).then(value=>{if(referenceToken===referenceVersion){reference.replaceChildren();disposeReference=mountReference(reference,value,c.id+'-'+t.id,t.derivedReference);}}).catch(error=>{if(referenceToken===referenceVersion)reference.textContent=error.message;});
 if(maintainer){
  panel.append(node('h3','标准答案正例核查（外部可选叠加）'));
  if(!t.goldChecks.length)panel.append(node('p','未提供本轮正例核查结果。','muted'));
  for(const check of t.goldChecks){panel.append(node('p',`${check.source} · ${check.passed?'通过':'失败'}${check.revision?' · '+check.revision:''}`,'status'),json('核查原因与记录',check));}
  panel.append(json('题库文件绑定',{manifestSha256:bank.manifestSha256,referenceSha256:t.referenceSha256,files:t.files}));
 }
}
function select(c){chosen=c;turnIndex=0;save();showTurn();renderList();}
function renderList(){
 const query=$('search').value.trim().toLowerCase();
 const list=bank.cases.filter(c=>(!query||[c.id,c.title,c.sourceId,c.family,c.engine,c.inputMode,...c.turns.map(t=>t.task.instruction)].join(' ').toLowerCase().includes(query))&&['family','level','engine','analysis','inputMode'].every(key=>!$(key).value||c[key]===$(key).value));
 $('count').textContent=list.length+' / '+bank.cases.length+'题';$('cases').replaceChildren();
 for(const c of list){const b=node('button',undefined,'case');b.setAttribute('aria-current',String(chosen?.id===c.id));b.append(node('strong',`${c.id} · ${c.level}`),node('span',c.title,'case-title'),node('small',`${c.family} · ${c.engine} · ${c.analysis} · ${c.inputMode}`));b.onclick=()=>select(c);$('cases').append(b);}
}
for(const id of ['engine','analysis','inputMode'])for(const value of [...new Set(bank.cases.map(c=>c[id]))].sort()){const option=node('option',value);option.value=value;$(id).append(option);}
for(const id of ['search','family','level','engine','analysis','inputMode'])$(id).addEventListener(id==='search'?'input':'change',renderList);
$('maintainer').onclick=()=>{maintainer=!maintainer;localStorage.setItem('research-maintainer',String(maintainer));showTurn();};
function readLocation(){chosen=bank.cases.find(c=>c.id===location.hash.slice(1).split('?')[0])||bank.cases[0];turnIndex=Math.max(0,chosen.turns.findIndex(t=>t.id===locationTurn()));showTurn();renderList();}
readLocation();window.addEventListener('hashchange',readLocation);

}
start().catch(error=>{document.getElementById('detail').textContent=error.message;});
