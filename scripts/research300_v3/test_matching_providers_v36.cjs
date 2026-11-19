'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {matchingProviders:bind}=require('./matching-providers-v36.cjs');
const selections=(...ids)=>ids.map(id=>({kind:'case',id}));
const job=(id,keys,labels=keys)=>({jobId:id,keys,state:{analysisResult:{results:Object.fromEntries(labels.map(k=>['case:'+k,{}]))}}});
const provider=(_model,selection,jobs)=>{
 const job=jobs.find(j=>j.keys.includes(selection.id));if(!job)throw Error('No physically equivalent selection');return {job,selection};
};
test('two separately executed zero-action labels retain both protected jobs',()=>{
 const jobs=[job('wind',['W','E'],['W']),job('earthquake',['W','E'],['E'])];
 assert.deepEqual(bind({},selections('W','E'),jobs,provider).map(p=>p.job.jobId),['wind','earthquake']);
});
test('one actual result may serve two mechanically equivalent selections',()=>{
 const result=bind({},selections('W','E'),[job('zero',['W','E'],['W'])],provider);
 assert.deepEqual(result.map(p=>p.job.jobId),['zero','zero']);
 assert.deepEqual(result.map(p=>p.selection.id),['W','E']);
});
test('multi-result evidence is reassigned to preserve complete coverage',()=>{
 const result=bind({},selections('A','B'),[job('both',['A','B']),job('only-A',['A'])],provider);
 assert.deepEqual(result.map(p=>p.job.jobId),['only-A','both']);
});
test('unrelated, additional and incomplete executions remain invalid',()=>{
 assert.throws(()=>bind({},selections('A'),[job('wrong',['B'])],provider),/Extraneous/);
 assert.throws(()=>bind({},selections('A'),[job('a',['A']),job('extra',['A'])],provider),/Extraneous/);
 assert.throws(()=>bind({},selections('A','B'),[job('a',['A'])],provider),/No physically/);
});
