'use strict';
// Bind the independent scorer's interpreter and numerical package sources and
// shared libraries through the pre-registered maintainer-only descriptor.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function verify(descriptor){
 if(!descriptor||!path.isAbsolute(descriptor.path)||!/^[a-f0-9]{64}$/.test(descriptor.sha256||''))throw Error('REFERENCE_RUNTIME_PIN_REQUIRED');
 const bytes=fs.readFileSync(descriptor.path);
 if(sha(bytes)!==descriptor.sha256)throw Error('REFERENCE_RUNTIME_MANIFEST_CHANGED');
 const binding=JSON.parse(bytes);
 if(binding.kind!=='v36-independent-reference-runtime'||!Array.isArray(binding.files)||!binding.files.length||
    fs.realpathSync(process.env.SCLAW_V36_REFERENCE_PYTHON||'')!==fs.realpathSync(binding.python))throw Error('REFERENCE_PYTHON_CHANGED');
 const paths=new Set();
 for(const file of binding.files){
  if(!path.isAbsolute(file.path)||paths.has(file.path)||sha(fs.readFileSync(file.path))!==file.sha256)throw Error('REFERENCE_RUNTIME_FILE_CHANGED: '+file.path);
  paths.add(file.path);
 }
 if(!paths.has(binding.python))throw Error('REFERENCE_INTERPRETER_NOT_BOUND');
 return binding;
}
module.exports={verify};
