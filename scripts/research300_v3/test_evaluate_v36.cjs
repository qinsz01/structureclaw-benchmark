'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const engineering=require('./engineering-metrics-v36.cjs');
const model={coordinate_system:{dimension:'2d'},nodes:[{id:'a',x:0,y:0,z:0},{id:'m',x:3,y:0,z:0},{id:'b',x:6,y:0,z:0}],elements:[],sections:[]};
const providers=[{selection:{kind:'combination',id:'S'},read:loc=>loc.id==='m'?-.012:0},
                 {selection:{kind:'combination',id:'U'},read:loc=>loc.id==='m'?-.024:0}];
const spec={kind:'relative-deflection',spans:[{id:'span',ends:['a','b'],points:['m']}],selectionIds:['S']};
test('serviceability envelope excludes ultimate combinations and rejects an ultimate governor',()=>{
 const rows=engineering.rows(model,providers,spec),result=engineering.maximum(rows);
 assert.equal(rows.length,1);assert.equal(result.value,-.002);assert.equal(result.selection.id,'S');
 assert.throws(()=>engineering.at(rows,{...result,selection:{kind:'combination',id:'U'}}));
 assert.equal(engineering.maximum(engineering.rows(model,providers,{...spec,selectionIds:['U']})).value,-.004);
});
test('missing, empty or unissued selected analysis domain cannot synthesize a response',()=>{
 assert.throws(()=>engineering.rows(model,providers,{...spec,selectionIds:[]}));
 assert.throws(()=>engineering.rows(model,providers,{...spec,selectionIds:['missing']}));
 assert.equal(engineering.rows(model,providers,{...spec,selectionIds:undefined}).length,2);
});
test('a rolled planar beam retains weak-axis bending stress from protected M3',()=>{
 const beam={coordinate_system:{dimension:'2d'},nodes:model.nodes,
  elements:[{id:'e',nodes:['a','b'],type:'beam',section:'s',rotation_angle:90}],
  sections:[{id:'s',shape:{H:200,B:100},properties:{A:.01,Iy:1e-4,Iz:1e-5}}]};
 const scope={kind:'elastic-normal-stress',members:['e']},selection={kind:'combination',id:'U'};
 const observed=m3=>engineering.maximum(engineering.rows(beam,[{selection,read:(_loc,c)=>({N:-10,M2:2,M3:m3}[c]||0)}],scope)).value;
 assert.equal(observed(0),3);assert.equal(observed(2),13);assert.equal(observed(-2),13);
});
