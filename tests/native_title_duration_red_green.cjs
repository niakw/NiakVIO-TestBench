#!/usr/bin/env node
'use strict';
// Independently execute pinned historical and corrected strict identity gates.
// Synthetic observations are NOT actual NuvioTV playbacks or repaired providers.
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const [oldGate,newGate]=process.argv.slice(2).map(p=>path.resolve(p));
assert(fs.existsSync(oldGate)&&fs.existsSync(newGate));
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'title-duration-proof-'));
const side=path.join(tmp,'sidecar.json'),log=path.join(tmp,'reader.log');
const sha='a'.repeat(40),digest='b'.repeat(64),media='c'.repeat(64);
const fixture='demo-movie',provider='demo',provider64=Buffer.from(provider).toString('base64');
const scope='client=tv fixture='+fixture+' provider64='+provider64;
const candidate={streamSha256:media,status:'unknown',reason:'awaiting_native_title_duration',
  metadataFallbackCandidate:true};
const envelope={schemaVersion:1,authority:'current-byte-provider-identity-sidecar',
  sourceNiakvioSha:sha,provider,fixture,providerArtifactSha256:digest,
  expectedDurationSeconds:6000,proofAuthority:false,
  publicationAuthority:false,nativePlaybackAuthority:false,
  rawAddressRetained:false,rows:[candidate]};
function run(gate,{seconds=6000,identity=candidate,route='movie',stream=media,
  transport='state=ok kind=hls status=200 extm3u=true',expected=6000}={}){
 fs.writeFileSync(side,JSON.stringify({...envelope,expectedDurationSeconds:expected,rows:[identity]}));
 const item=scope+' request_type='+route+' index=0';
 fs.writeFileSync(log,[
 'FIELD_NATIVE_PROVIDER_LOAD_RESULT '+scope+' metadata_match=true code_sha256='+digest,
 'FIELD_NATIVE_ROW '+item+' stream_sha256='+stream,
 'FIELD_NATIVE_PLAYER '+item+' state=ready engine=nuvio-tv-production production_surface=true diagnostic_played=true video_width=640 video_height=360 duration_seconds='+seconds+' failure_stage=none',
 'FIELD_NATIVE_TRANSPORT '+item+' '+transport,
 ].join('\n')+'\n');
 const p=spawnSync(process.execPath,[gate,
  '--sidecar',side,'--log',log,'--source-sha',sha,
  '--provider',provider,'--fixture',fixture,'--client','tv',
 ],{encoding:'utf8',timeout:15000});
 assert.equal(p.error,undefined,String(p.error||''));
 return {code:p.status,text:p.stdout+p.stderr};
}
try{
 let newPositives=0;
 for(const seconds of [4800,5400,6000,6600,7200]){
   const old=run(oldGate,{seconds}),fresh=run(newGate,{seconds});
   assert.equal(old.code,2,'old '+seconds+' '+old.text);
   assert.match(old.text,/complete=false/);
   assert.equal(fresh.code,0,'new '+seconds+' '+fresh.text);
   assert.match(fresh.text,/title_duration_native_matches=1/);
   assert.match(fresh.text,/complete=true/);
   newPositives++;
 }
 const negatives=[
  {seconds:4799},{seconds:7201},{seconds:0},
  {stream:'d'.repeat(64)},
  {route:'tv'},
  {identity:{...candidate,metadataFallbackCandidate:false}},
  {identity:{streamSha256:media,status:'match',reason:'expected_title_alias'}},
  {identity:{streamSha256:media,status:'contradiction',reason:'wrong_release_year'}},
  {transport:'state=dead kind=hls status=503 extm3u=true'},
  {expected:null},
 ];
 for(const item of negatives){
   const fresh=run(newGate,item);
   assert.equal(fresh.code,2,JSON.stringify(item)+' '+fresh.text);
   assert.ok(!/complete=true/.test(fresh.text),JSON.stringify(item));
 }
 const invalid=run(newGate,{expected:'6000'});
 assert.equal(invalid.code,2);
 assert.match(invalid.text,/invalid_sidecar_expected_duration/);
 console.log('FIELD_TESTBENCH_TITLE_DURATION_RED_GREEN old_refused=5 new_accepted=5 current_refused=11 title_source_contract=pinned_only tolerance_strong=10pct tolerance_acceptable=20pct episodic_collision_unpromoted=true current_native_execution=false certified_repairs=0');
}finally{fs.rmSync(tmp,{recursive:true,force:true});}
