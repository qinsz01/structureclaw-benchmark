'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {example}=require('./test-support-v32.cjs'),e=require('./evaluate-v35.cjs');
const {activePwlModel}=require('./active-pwl-v35.cjs');
function fixture(){
 const expected=example().ref.model;
 expected.load_cases[0].loads=[{type:'distributed',element:'E',reference_frame:'global',distribution:'piecewise_linear',start:0,end:2,points:[{position:0,wz:0},{position:1,wz:-4}]}];
 const actual=structuredClone(expected);Object.assign(actual.load_cases[0].loads[0],{wz:99,wz_start:123,wz_end:-456});
 return {actual,expected};
}
test('inactive PWL endpoint aliases cannot override the native point table',()=>{
 const f=fixture(),before=structuredClone(f.actual);
 assert.equal(require('./physical-v34.cjs').physical(f.actual,f.expected).pass,false);
 assert.equal(e.physical(f.actual,f.expected).pass,true);assert.deepEqual(f.actual,before);
});
test('active point-profile tampering remains a physical mismatch',()=>{
 const f=fixture();f.actual.load_cases[0].loads[0].points[1].wz=-5;
 assert.equal(e.physical(f.actual,f.expected).pass,false);
});
test('ordinary endpoint loads are not silently normalized',()=>{
 const f=fixture();f.actual.load_cases[0].loads[0].distribution='uniform';
 assert.equal(activePwlModel(f.actual),f.actual);
 assert.equal(e.physical(f.actual,f.expected).pass,false);
});
test('interval and frame identity remain unchanged in the disposable view',()=>{
 const f=fixture(),view=activePwlModel(f.actual),a=f.actual.load_cases[0].loads[0],b=view.load_cases[0].loads[0];
 assert.equal(b.start,a.start);assert.equal(b.end,a.end);assert.equal(b.reference_frame,a.reference_frame);
 assert.deepEqual(b.points,a.points);assert.equal(Object.hasOwn(b,'wz_start'),false);
});
test('Gaussian point forces do not become a continuous physical line load',()=>{
 const f=fixture(),x=[1-Math.sqrt(3/5),1,1+Math.sqrt(3/5)],w=[5/9,8/9,5/9];
 f.actual.load_cases[0].loads=x.map((position,i)=>({type:'point',element:'E',position,reference_frame:'global',fz:-2*position*w[i]}));
 assert.ok(Math.abs(f.actual.load_cases[0].loads.reduce((s,l)=>s+l.fz,0)+4)<1e-12);
 assert.ok(Math.abs(f.actual.load_cases[0].loads.reduce((s,l)=>s+l.position*l.fz,0)+16/3)<1e-12);
 assert.equal(e.physical(f.actual,f.expected).pass,false);
});
