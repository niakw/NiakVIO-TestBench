#!/usr/bin/env node
'use strict';
// Independently replay the actual official-TV failure shapes: Node streams
// carry no independent source identity while the native player displays video.
// No test gives media identity or publication authority to a request TMDB ID.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const [before,after]=process.argv.slice(2).map(p=>path.resolve(p));
assert.ok(fs.existsSync(before)&&fs.existsSync(after),'source-pinned gates required');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'native-source-identity-'));
const sidecarPath=path.join(dir,'sidecar.json'),logPath=path.join(dir,'official-tv.log');
const provider='synthetic',fixture='test-episode';
const provider64=Buffer.from(provider).toString('base64');
const providerDigest='a'.repeat(64), sourceSha='b'.repeat(40);
const nodeStream='c'.repeat(64),nativeRotated='d'.repeat(64);
const prefix='client=tv fixture='+fixture+' provider64='+provider64;
const route=prefix+' request_type=anime index=0';
const envelope={
  schemaVersion:1,authority:'current-byte-provider-identity-sidecar',
  sourceNiakvioSha:sourceSha,provider,fixture,
  providerArtifactSha256:providerDigest,rows:[],
  proofAuthority:false,publicationAuthority:false,
  nativePlaybackAuthority:false,rawAddressRetained:false,
};
function row(status){return {streamSha256:nodeStream,status,reason:status==='unknown'?'insufficient_identity_metadata':'source-coordinate'};}
function events(nativeStream,{native=true}={}){
 const lines=[
  'FIELD_NATIVE_PROVIDER_LOAD_RESULT '+prefix+' metadata_match=true code_sha256='+providerDigest,
 ];
 if(native){
   lines.push('FIELD_NATIVE_ROW '+route+' stream_sha256='+nativeStream);
   lines.push('FIELD_NATIVE_PLAYER '+route+' state=ready engine=exoplayer production_surface=true diagnostic_played=true video_width=640 video_height=360 failure_stage=none');
   lines.push('FIELD_NATIVE_TRANSPORT '+route+' state=ok kind=hls status=200 extm3u=true');
 }
 return lines;
}
function run(script,identityRows,nativeStream,{native=true}={}){
 fs.writeFileSync(sidecarPath,JSON.stringify({...envelope,rows:identityRows}));
 fs.writeFileSync(logPath,events(nativeStream,{native}).join('\n')+'\n');
 const p=spawnSync(process.execPath,[script,
 '--sidecar',sidecarPath,'--log',logPath,
 '--source-sha',sourceSha,'--provider',provider,'--fixture',fixture,'--client','tv',
 ],{encoding:'utf8',timeout:10000});
 assert.equal(p.error,undefined,String(p.error||''));
 return {status:p.status,output:p.stdout+p.stderr};
}
const cases=[
 ['source_unknown_rotating',[row('unknown')],nativeRotated,'node_native_stream_hash_unmatched','stream_identity_unverified',2,2],
 ['source_unknown_same_url',[row('unknown')],nodeStream,'stream_identity_unverified','stream_identity_unverified',2,2],
 ['source_conflict_rotating',[row('contradiction')],nativeRotated,'node_native_stream_hash_unmatched','conflicting_evidence',2,2],
 ['source_conflict_same_url',[row('contradiction')],nodeStream,'stream_identity_unverified','conflicting_evidence',2,2],
 ['source_valid_rotating',[row('match')],nativeRotated,'node_native_stream_hash_unmatched','node_native_stream_hash_unmatched',2,2],
 ['source_valid_same_url',[row('match')],nodeStream,'none','none',0,0],
 ['source_empty_sidecar',[],nativeRotated,'node_native_stream_hash_unmatched','node_native_stream_hash_unmatched',2,2],
 ['source_unknown_no_native',[row('unknown')],nodeStream,'native_stream_not_observed','native_stream_not_observed',2,2,{native:false}],
];
try{
 for(const [name,identities,digest,oldStage,newStage,oldStatus,newStatus,opt] of cases){
   const old=run(before,identities,digest,opt),now=run(after,identities,digest,opt);
   assert.equal(old.status,oldStatus,name+' old: '+old.output);
   assert.equal(now.status,newStatus,name+' new: '+now.output);
   assert.match(old.output,new RegExp('blocking_stage='+oldStage+'\\b'),name+' old');
   assert.match(now.output,new RegExp('blocking_stage='+newStage+'\\b'),name+' new');
   if(newStatus!==0)assert.match(now.output,/complete=false/,name);
 }
 const overSize=Array.from({length:41},()=>row('match'));
 const old=run(before,overSize,nodeStream),now=run(after,overSize,nodeStream);
 assert.equal(old.status,0,old.output);
 assert.equal(now.status,2,now.output);
 assert.match(now.output,/invalid_sidecar_rows/);
 console.log('FIELD_TESTBENCH_SOURCE_IDENTITY_RED_GREEN cases=9 source_unknown_priority=pass source_contradiction_priority=pass positive_identity_rotation_unpromoted=true bounded_sidecar=true native_execution=false certified_repairs=0');
}finally{fs.rmSync(dir,{recursive:true,force:true});}
