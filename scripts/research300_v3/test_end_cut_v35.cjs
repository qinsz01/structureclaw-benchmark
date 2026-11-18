'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {endCutView}=require('./end-cut-v35.cjs');
const {readNativeStation}=require('../../lib/commercial-stations.cjs');
const axes=[[1,0,0],[0,1,0],[0,0,1]];
const model=(id,L)=>({nodes:[{id:'i',x:0,y:0,z:0},{id:'j',x:L,y:0,z:0}],elements:[{id,nodes:['i','j']}]});
const station=(x,side,N)=>({positionM:x,side,referenceFrame:'element-local',localAxes:axes,components:{N,Vy:0,Vz:0,T:0,My:0,Mz:0}});
function fixture(){
 const L=3.8000000000000043,nativeL=3.799999999999997;
 const mapping={referenceModel:model('M',L),model:model('a',nativeL),physicalAxes:{M:axes},
  elementSegments:{M:[{id:'a',start:0,end:nativeL,orientation:'same'}]}};
 const data={memberStations:{a:[station(0,'right',2),station(nativeL,'left',3)]}};
 return {L,nativeL,mapping,data,q:{location:{kind:'member',id:'M',positionM:L,side:'left'}}};
}
const read=(data,v)=>readNativeStation(data,v.q.location.id,v.q.location.positionM,v.q.location.side,v.mapping);
test('same topological end survives independent coordinate subtraction roundoff',()=>{
 const f=fixture();assert.throws(()=>read(f.data,{q:f.q,mapping:f.mapping}),/outside mapped/);
 const before=structuredClone(f);const v=endCutView(f.q,f.mapping);
 assert.equal(read(f.data,v).N,3);assert.deepEqual(f,before);
});
test('nearby interior cut is not snapped to an end',()=>{
 const f=fixture();f.q.location.positionM=f.L-1e-10;
 const v=endCutView(f.q,f.mapping);assert.equal(v.q,f.q);assert.throws(()=>read(f.data,v),/unavailable/);
});
test('wrong end face is not replaced with the inner face',()=>{
 const f=fixture();f.q.location.side='right';const v=endCutView(f.q,f.mapping);
 assert.equal(v.q,f.q);assert.throws(()=>read(f.data,v));
});
test('only the last mesh segment supplies the public j end',()=>{
 const f=fixture();f.mapping.model.nodes.push({id:'k',x:1.9,y:0,z:0});
 f.mapping.model.elements=[{id:'a0',nodes:['i','k']},{id:'a1',nodes:['k','j']}];
 f.mapping.elementSegments.M=[{id:'a0',start:0,end:1.9,orientation:'same'},{id:'a1',start:1.9,end:f.nativeL,orientation:'same'}];
 const L=f.nativeL-1.9;f.data.memberStations={a0:[station(0,'right',11),station(1.9,'left',12)],a1:[station(0,'right',21),station(L,'left',22)]};
 assert.equal(read(f.data,endCutView(f.q,f.mapping)).N,22);
});
test('reversed mesh end retains the correct native face',()=>{
 const f=fixture();f.mapping.model.elements[0].nodes.reverse();f.mapping.elementSegments.M[0].orientation='reversed';
 f.data.memberStations.a=[{...station(0,'right',7),localAxes:[[-1,0,0],[0,1,0],[0,0,-1]]},
  {...station(f.nativeL,'left',8),localAxes:[[-1,0,0],[0,1,0],[0,0,-1]]}];
 assert.equal(read(f.data,endCutView(f.q,f.mapping)).N,7);
});
test('without a reference mapping the strict legacy query remains unchanged',()=>{
 const f=fixture();delete f.mapping.referenceModel;assert.equal(endCutView(f.q,f.mapping).q,f.q);
 assert.throws(()=>read(f.data,{q:f.q,mapping:f.mapping}),/outside mapped/);
});
