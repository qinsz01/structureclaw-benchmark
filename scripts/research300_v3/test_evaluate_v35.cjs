'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const engineering=require('./engineering-metrics-v35.cjs'),e=require('./evaluate-v35.cjs');
const model=()=>({coordinate_system:{dimension:'2d'},nodes:[{id:'a',x:0,y:0,z:0},{id:'m',x:3,y:0,z:0},{id:'b',x:6,y:0,z:0},{id:'top',x:0,y:0,z:3}],elements:[],sections:[]});
const selection={kind:'combination',id:'SERVICE'};
test('relative deflection removes translated and tilted span ends; wrong span is rejected',()=>{
 const spec={kind:'relative-deflection',spans:[{id:'span',ends:['a','b'],points:['m']}]};
 const all=engineering.rows(model(),[{selection,read:loc=>({a:.1,m:.185,b:.3})[loc.id]}],spec),actual=engineering.maximum(all);
 assert.ok(Math.abs(actual.value+.0025)<1e-15);assert.equal(engineering.at(all,actual),actual.value);
 assert.throws(()=>engineering.at(all,{...actual,scopeId:'unissued'}));
 const rigid=engineering.rows(model(),[{selection,read:loc=>({a:.1,m:.2,b:.3})[loc.id]}],spec);
 assert.ok(Math.abs(rigid[0].value)<1e-15);
});
test('story drift uses relative end displacement, both spatial directions, and issued pair',()=>{
 const m=model();m.coordinate_system.dimension='3d';const spec={kind:'interstory-drift',pairs:[{id:'c',ends:['a','top']}]};
 const actual=engineering.maximum(engineering.rows(m,[{selection,read:(loc,c)=>loc.id==='a'?.03:c==='ux'?.039:.042}],spec));
 assert.ok(Math.abs(actual.value-.005)<1e-15);
 assert.throws(()=>engineering.rows(m,[{selection,read:()=>0}],{kind:'interstory-drift',pairs:[{id:'bad',ends:['a','b']}]}));
});
test('elastic stress includes axial and both bending contributions; missing physical component changes result',()=>{
 const m=model();m.coordinate_system.dimension='3d';m.sections=[{id:'s',shape:{B:200,H:400},properties:{A:.08,Iy:.2*.4**3/12,Iz:.4*.2**3/12}}];
 m.elements=[{id:'e',type:'beam',nodes:['a','b'],section:'s'}];const spec={kind:'elastic-normal-stress',members:['e']};
 const all=engineering.rows(m,[{selection,read:(_loc,c)=>({N:-80,M2:-20,M3:10})[c]}],spec),actual=engineering.maximum(all);
 assert.ok(Math.abs(actual.value-8.5)<1e-12);assert.equal(engineering.at(all,actual),actual.value);
 const wrong=engineering.rows(m,[{selection,read:(_loc,c)=>({N:-80,M2:-20,M3:0})[c]}],spec);
 assert.notEqual(actual.value,wrong[0].value);assert.throws(()=>engineering.at(all,{...actual,side:'continuous'}));
});
test('combination scaling preserves profile stations and scales every intensity once',()=>{
 const m={load_cases:[{id:'D',loads:[{id:'p',type:'distributed',element:'e',distribution:'piecewise_linear',start:1,end:5,points:[{position:1/6,wz:-2},{position:5/6,wz:-8}]}]}],load_combinations:[{id:'C',factors:{D:-2}}]};
 const before=structuredClone(m),out=e.activeView(m,{kind:'combination',id:'C'}),load=out.load_cases[0].loads[0];
 assert.deepEqual(m,before);assert.equal(load.start,1);assert.equal(load.end,5);
 assert.deepEqual(load.points,[{position:1/6,wz:4},{position:5/6,wz:16}]);
 assert.notDeepEqual(load.points,before.load_cases[0].loads[0].points);
});
test('reference displacement uses the public bearing chord and length; invalid length or governor fails',()=>{
 const spec={kind:'reference-displacement',component:'uz',referenceLengthM:6,nodes:['m'],referenceNodes:['a','b']};
 const all=engineering.rows(model(),[{selection,read:loc=>({a:.1,m:.185,b:.3})[loc.id]}],spec);
 assert.ok(Math.abs(all[0].value+.0025)<1e-15);
 assert.throws(()=>engineering.at(all,{...all[0],governingJoint:'top'}));
 assert.throws(()=>engineering.rows(model(),[{selection,read:()=>0}],{...spec,referenceLengthM:0}));
 const space=model();space.coordinate_system.dimension='3d';
 const lateral=engineering.rows(space,[{selection,read:(loc,c)=>loc.id==='m'?(c==='ux'?.009:.012):0}],{...spec,component:'lateral'});
 assert.ok(Math.abs(lateral[0].value-.0025)<1e-15);
});
test('legacy low-level references dispatch to the unchanged v3.4.1 result',()=>{
 const old=require('./evaluate-v34.cjs');
 const ref={kind:'clarify',engine:'OpenSees',requests:[],reportIds:[],clarificationFields:['geometry']};
 for(const answer of [{},{clarifications:[]},{clarifications:[{field:'geometry',question:'Which span?'}]}])assert.deepEqual(e.evaluate(ref,answer,[]),old.evaluate(ref,answer,[]));
});
