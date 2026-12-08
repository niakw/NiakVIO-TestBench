#!/usr/bin/env node
'use strict';
// Independently verify the explicit terminal player-timeout family with
// source-pinned old and corrected strict gates. Synthetic-only evidence.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
(async()=>{
 const oldGate=path.resolve(process.argv[2]||'');
 const newGate=path.resolve(process.argv[3]||'');
 const proofDebtPath=path.resolve(process.argv[4]||'');
 for(const p of [oldGate,newGate,proofDebtPath])assert(fs.existsSync(p));
 const {collectNativeProofDebts}=await import(pathToFileURL(proofDebtPath).href);
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'native-timeout-gate-'));
 const side=path.join(dir,'sidecar.json'),log=path.join(dir,'official-tv.log');
 const sha='a'.repeat(40),codeDigest='b'.repeat(64),streamDigest='c'.repeat(64);
 const otherDigest='d'.repeat(64),fixture='darling-in-the-franxx-2018-s01e01';
 const scope='client=tv fixture='+fixture+' provider64=S1VSQUdF';
 const route=scope+' request_type=anime index=0';
 const positive={streamSha256:streamDigest,status:'match',reason:'provider-source-coordinate'};
 const unknown={...positive,status:'unknown',reason:'insufficient_identity_metadata'};
 const sidecar={schemaVersion:1,authority:'current-byte-provider-identity-sidecar',
    sourceNiakvioSha:sha,provider:'kurage',fixture,providerArtifactSha256:codeDigest,
    proofAuthority:false,publicationAuthority:false,nativePlaybackAuthority:false,
    rawAddressRetained:false,rows:[]};
 function run(gate,{status,identity,nativeDigest=streamDigest,stage='timeout'}){
   fs.writeFileSync(side,JSON.stringify({...sidecar,rows:[identity]}));
   const records=[
    'FIELD_NATIVE_PROVIDER_LOAD_RESULT '+scope+' metadata_match=true code_sha256='+codeDigest,
    'FIELD_NATIVE_ROW '+route+' stream_sha256='+nativeDigest,
    'FIELD_NATIVE_PLAYER '+route+' state='+status+' engine=nuvio-tv-production production_surface=true diagnostic_played='+(status==='ready'?'true':'false')+
      ' video_width='+(status==='ready'?'640':'0')+
      ' video_height='+(status==='ready'?'360':'0')+
      ' failure_stage='+stage,
    'FIELD_NATIVE_TRANSPORT '+route+' state=ok kind=hls status=200 extm3u=true',
   ];
   fs.writeFileSync(log,records.join('\n')+'\n');
   const p=spawnSync(process.execPath,[gate,
     '--sidecar',side,'--log',log,'--source-sha',sha,
     '--provider','kurage','--fixture',fixture,'--client','tv',
   ],{encoding:'utf8',timeout:10000});
   assert.equal(p.error,undefined,String(p.error||''));
   return {status:p.status,out:p.stdout+p.stderr};
 }
 const cases=[
  {name:'explicit_timeout_unknown',status:'timeout',stage:'timeout',identity:unknown,
   old:'stream_identity_unverified',current:'official_player_timeout',exit:2,nativeDigest:otherDigest},
  {name:'explicit_timeout_matched_identity',status:'timeout',stage:'timeout',identity:positive,
   old:'official_player_unverified',current:'official_player_timeout',exit:2},
  {name:'unverified_timeout_must_not_qualify',status:'timeout',stage:'none',identity:unknown,
   old:'stream_identity_unverified',current:'stream_identity_unverified',exit:2},
  {name:'ready_but_identity_unknown',status:'ready',stage:'none',identity:unknown,
   old:'stream_identity_unverified',current:'stream_identity_unverified',exit:2},
  {name:'ready_identified',status:'ready',stage:'none',identity:positive,
   old:'none',current:'none',exit:0},
 ];
 try {
   for(const c of cases){
     const old=run(oldGate,c),current=run(newGate,c);
     assert.equal(old.status,c.exit,c.name+' old '+old.out);
     assert.equal(current.status,c.exit,c.name+' current '+current.out);
     assert.match(old.out,new RegExp('blocking_stage='+c.old+'\\b'),c.name+' old');
     assert.match(current.out,new RegExp('blocking_stage='+c.current+'\\b'),c.name+' current');
     if(c.exit!==0)assert.match(current.out,/complete=false/,c.name);
     assert(!current.out.includes(streamDigest)&&!current.out.includes('https:'),c.name);
   }
   const task=collectNativeProofDebts([
     {client:'tv',provider:'kurage',fixture,complete:false,blockingStage:'official_player_timeout'},
   ],[],[{client:'tv',provider:'kurage',fixture,
      relation:'empty_context',enrichedCount:1,minimalCount:0}]);
   assert.equal(task.length,1);
   assert.equal(task[0].nextEvidenceTool,'official_player_timeout_trace');
   assert.equal(task[0].publicationAuthority,false);
   assert.equal(task[0].providerJsMutationAllowed,false);
   console.log('FIELD_TESTBENCH_PLAYER_TIMEOUT_RED_GREEN cases=5 historical_stage_errors=2 fixed_stage_errors=2 proof_tasks=1 native_playback=false certified_repairs=0');
 }finally{fs.rmSync(dir,{recursive:true,force:true});}
})().catch(err=>{process.stderr.write(String(err.stack||err)+'\n');process.exitCode=1;});
