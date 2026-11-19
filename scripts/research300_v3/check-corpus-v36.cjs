'use strict';
// Exhaustive turn coverage with reproducible, independently chosen mutations.
const fs=require('node:fs'),path=require('node:path');
const e=require('./evaluate-v36.cjs');
const {closedPlanarDomain,liftPlanar}=require('../challenge/physical-view-v3.cjs');
const clone=structuredClone;
function models(ref){
 if(ref.model)return [ref.model];
 if(ref.scenarios)return ref.scenarios.map(s=>s.model);
 const truth=ref.truths.find(t=>t.id===(ref.optimalDesigns[0]||ref.leastViolationDesigns[0]));
 return Object.values(e.selectedModels(ref,truth));
}
function rewrite(model,ref){
 let a=clone(model);
 if(ref.engine!=='OpenSees')for(const material of a.materials)if(material.grade==null&&/^(?:C\d+|Q\d+[A-E]?|HRB\d+)$/.test(material.name||''))material.grade=material.name;
 for(const row of [a,...a.nodes,...a.elements,...a.sections,...a.materials,...(a.stories||[])])for(const k of ['name','description','purpose','group','label'])delete row[k];
 for(const m of a.materials){delete m.G;if(ref.engine==='OpenSees'){delete m.type;delete m.category;}}
 if(ref.engine==='OpenSees')for(const s of a.sections)if(s.type==='custom')s.type='rectangular';
 a.analysis_control.consideration_torsion??=true;a.analysis_control.design_params??={};a.extra={};
 for(const n of a.nodes)if(n.mass==null)n.mass=0;
 if(closedPlanarDomain(a)&&a.coordinate_system.dimension==='2d')a=liftPlanar(a);
 return a;
}
function check(edition){
 const manifest=JSON.parse(fs.readFileSync(path.join(edition,'manifest.json'))),rows=[];
 let seed=3400560;const random=n=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)%n;};
 for(const c of manifest.cases)for(const t of c.turns){
  const ref=JSON.parse(fs.readFileSync(path.join(edition,t.private))),pool=models(ref),analysis=['modal','transient'].includes(ref.kind)?'dynamic':'static';
  const compare=(a,b)=>e.physical(a,b,analysis,ref.engine,ref.parameters);
  const self=pool.map(m=>compare(m,m)),rewritten=pool.map(m=>compare(rewrite(m,ref),m));
  const base=pool[random(pool.length)],a=clone(base),changes=[
   ['material.E',()=>{a.materials[0].E*=1.01;}],['material.nu',()=>{a.materials[0].nu+=.01;}],
   ['material.G',()=>{a.materials[0].G=(a.materials[0].G||a.materials[0].E/(2*(1+a.materials[0].nu)))*1.01;}],
   ['section.A',()=>{a.sections.find(s=>s.id===a.elements[0].section).properties.A*=1.01;}],
   ['node.position',()=>{a.nodes[0].x+=.001;}],['node.restraints',()=>{a.nodes[0].restraints[0]=!a.nodes[0].restraints[0];}],
   ['element.offsets',()=>{a.elements[0].offsets={i_x:.1};}],['element.releases',()=>{a.elements[0].releases={i_ry:true};}],
   ['analysis_control.rigid_offsets',()=>{a.analysis_control.rigid_offsets=!a.analysis_control.rigid_offsets;}],
  ];
  if(base.nodes.some(n=>n.mass>0))changes.push(['node.mass',()=>{a.nodes.find(n=>n.mass>0).mass*=1.01;}]);
  if(base.load_combinations?.length)changes.push(['combination.factor',()=>{const f=a.load_combinations[0].factors;f[Object.keys(f)[0]]*=1.01;}]);
  const [mutation,apply]=changes[random(changes.length)];apply();const mutated=compare(a,base);
  rows.push({caseId:c.id,turnId:t.id,models:pool.length,self:self.every(r=>r.pass),rewritten:rewritten.every(r=>r.pass),mutation,rejected:!mutated.pass,
   failures:[...self,...rewritten].filter(r=>!r.pass).flatMap(r=>r.failures)});
 }
 const result={seed:3400560,turns:rows.length,selfPassed:rows.filter(r=>r.self).length,rewrittenPassed:rows.filter(r=>r.rewritten).length,
  mutationsRejected:rows.filter(r=>r.rejected).length,rows};return result;
}
if(require.main===module){const result=check(process.argv[2]);fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({...result,rows:result.rows.filter(r=>!r.self||!r.rewritten||!r.rejected)}));process.exitCode=result.rows.every(r=>r.self&&r.rewritten&&r.rejected)?0:1;}
module.exports={models,rewrite,check};
