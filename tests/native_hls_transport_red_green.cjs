#!/usr/bin/env node
'use strict';
// Independent source-pinned old-red/new-green replay for the native HLS transport gate.
// Never treat a player READY, 2xx network response, or TMDB route as decoded-media identity.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');

const oldGate=path.resolve(process.argv[2]||'');
const newGate=path.resolve(process.argv[3]||'');
assert.ok(fs.existsSync(oldGate)&&fs.existsSync(newGate),'two pinned gate scripts required');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'native-hls-red-green-'));
const sidecarPath=path.join(root,'identity.json');
const logPath=path.join(root,'native.log');
const sourceSha='a'.repeat(40), providerSha='b'.repeat(64);
const streamSha='c'.repeat(64), otherSha='d'.repeat(64);
const provider64='c3ludGhldGlj';
const f='client=tv fixture=fixture provider64='+provider64;
const k=f+' request_type=anime index=0';
const sidecar={
  schemaVersion:1, authority:'current-byte-provider-identity-sidecar',
  sourceNiakvioSha:sourceSha,provider:'synthetic',fixture:'fixture',
  providerArtifactSha256:providerSha,
  rows:[{streamSha256:streamSha,status:'match',reason:'source-coordinate'}],
  proofAuthority:false,publicationAuthority:false,
  nativePlaybackAuthority:false,rawAddressRetained:false,
};
function nativeEvents(transport,override={}) {
  return [
    'FIELD_NATIVE_PROVIDER_LOAD_RESULT '+f+' metadata_match=true code_sha256='+(override.loadedDigest||providerSha),
    'FIELD_NATIVE_ROW '+k+' stream_sha256='+(override.nativeStreamSha||streamSha),
    'FIELD_NATIVE_PLAYER '+k+' state=ready engine=exoplayer production_surface=true diagnostic_played=true video_width=1920 video_height=1080 failure_stage=none',
    'FIELD_NATIVE_TRANSPORT '+k+' '+transport,
  ];
}
function verdict(script,events,identities) {
  fs.writeFileSync(sidecarPath,JSON.stringify({...sidecar,rows:identities||sidecar.rows}));
  fs.writeFileSync(logPath,events.join('\n')+'\n');
  const result=spawnSync(process.execPath,[script,
    '--sidecar',sidecarPath,'--log',logPath,
    '--source-sha',sourceSha,'--provider','synthetic','--fixture','fixture','--client','tv',
  ],{encoding:'utf8',timeout:10000});
  assert.equal(result.error,undefined,result.error&&String(result.error));
  return {status:result.status,output:result.stdout+result.stderr};
}
const cases=[
  ['valid_hls_200','state=ok kind=hls status=200 extm3u=true',0,0],
  ['valid_hls_206','state=ok kind=hls status=206 extm3u=true',0,0],
  ['invalid_hls_503','state=ok kind=hls status=503 extm3u=true',0,2],
  ['invalid_redirect_302','state=ok kind=hls status=302 extm3u=true',0,2],
  ['direct_mislabeled_as_hls','state=ok kind=direct status=200 extm3u=true',0,2],
  ['playlist_not_observed','state=ok kind=hls status=200 extm3u=false',2,2],
];
try {
  for(const [name,transport,oldExpected,newExpected] of cases){
    const events=nativeEvents(transport);
    const old=verdict(oldGate,events),now=verdict(newGate,events);
    assert.equal(old.status,oldExpected,name+' old: '+old.output);
    assert.equal(now.status,newExpected,name+' new: '+now.output);
    assert.match(now.output,newExpected===0?/complete=true/:/complete=false/,name);
    if(oldExpected===0&&newExpected!==0)
      assert.match(now.output,/blocking_stage=terminal_transport_unverified/,name);
  }
  const healthy=nativeEvents('state=ok kind=hls status=200 extm3u=true');
  for(const [name,events,identities] of [
    ['wrong_stream_hash',nativeEvents('state=ok kind=hls status=200 extm3u=true',{nativeStreamSha:otherSha}),undefined],
    ['wrong_provider_bytes',nativeEvents('state=ok kind=hls status=200 extm3u=true',{loadedDigest:otherSha}),undefined],
    ['unknown_identity',healthy,[{streamSha256:streamSha,status:'unknown',reason:'unverified'}]],
  ]){
    const old=verdict(oldGate,events,identities),now=verdict(newGate,events,identities);
    assert.equal(old.status,2,name+' old: '+old.output);
    assert.equal(now.status,2,name+' new: '+now.output);
  }
  console.log('FIELD_TESTBENCH_HLS_RED_GREEN cases=9 historical_false_positives=3 corrected_refusals=3 exact_stream_guard_preserved=true actual_native_execution=false certified_repairs=0');
}finally{
  fs.rmSync(root,{recursive:true,force:true});
}
