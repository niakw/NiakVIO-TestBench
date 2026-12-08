#!/usr/bin/env node
'use strict';
// Old join conflated an exact stream hash with a verified episode identity.
// New join differentiates the stage but still forbids content promotion.
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const old=path.resolve('sources/screen-new/scripts/gate_native_identity_playback_join.cjs');
const now=path.resolve('sources/join-new/scripts/gate_native_identity_playback_join.cjs');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'native-join-stage-'));
const side=path.join(tmp,'sidecar.json');
const log=path.join(tmp,'tv.log');
const sha='3'.repeat(64), providerSha='2'.repeat(64), sourceSha='1'.repeat(40);
const provider='french-manga', fixture='test-episode-s01e01';
const provider64=Buffer.from(provider).toString('base64url');
function sidecar(status) {
  return {schemaVersion:1,authority:'current-byte-provider-identity-sidecar',
    sourceNiakvioSha:sourceSha,provider,fixture,providerArtifactSha256:providerSha,
    workerOk:true,streamCount:1,
    rows:[{index:0,streamSha256:sha,status,reason:'synthetic_identity'}],
    proofAuthority:false,publicationAuthority:false,nativePlaybackAuthority:false,
    rawAddressRetained:false,headersRetained:false,bodyRetained:false};
}
function rows(rowSha,kind,status) {
  return [
    'FIELD_NATIVE_PROVIDER_LOAD_RESULT client=tv fixture='+fixture+' provider64='+provider64+' manifest_enabled=true runtime_enabled=true code_sha256='+providerSha+' metadata_match=true',
    'FIELD_NATIVE_ROW client=tv fixture='+fixture+' provider64='+provider64+' request_type=anime index=0 stream_sha256='+rowSha,
    'FIELD_NATIVE_PLAYER client=tv fixture='+fixture+' provider64='+provider64+' request_type=anime index=0 state=ready engine=nuvio-tv-production production_surface=true diagnostic_played=true failure_stage=none http_status=0 video_width=1280 video_height=720',
    'FIELD_NATIVE_TRANSPORT client=tv fixture='+fixture+' provider64='+provider64+' request_type=anime index=0 state='+(status===200?'ok':'dead')+' kind='+kind+' status='+status+' extm3u='+(kind==='hls'&&status===200?'true':'false'),
  ].join('\n')+'\n';
}
function run(script,identity,rowSha,kind,status) {
  fs.writeFileSync(side,JSON.stringify(sidecar(identity)));
  fs.writeFileSync(log,rows(rowSha,kind,status));
  return spawnSync(process.execPath,[script,
    '--sidecar',side,'--log',log,'--client','tv',
    '--provider',provider,'--fixture',fixture,'--source-sha',sourceSha],{encoding:'utf8'});
}
try {
  const before=run(old,'unknown',sha,'hls',200);
  assert.equal(before.status,2,before.stdout+before.stderr);
  assert.match(before.stdout,/exact_stream_join=false/);
  assert.equal(before.stdout.includes('hash_correlations='),false);
  const unknown=run(now,'unknown',sha,'hls',200);
  assert.equal(unknown.status,2,unknown.stdout+unknown.stderr);
  for(const needle of ['exact_stream_join=false','hash_correlations=1',
    'identity_unknown_hash_correlations=1','healthy_player_hash_correlations=1',
    'hls_chain_hash_correlations=1','blocking_stage=stream_identity_unverified',
    'complete=false']) assert(unknown.stdout.includes(needle),needle+unknown.stdout);
  const disjoint=run(now,'unknown','4'.repeat(64),'hls',200);
  assert.equal(disjoint.status,2);
  assert.match(disjoint.stdout,/hash_correlations=0/);
  assert.match(disjoint.stdout,/blocking_stage=node_native_stream_hash_unmatched/);
  const direct=run(now,'match',sha,'direct',200);
  assert.equal(direct.status,2);
  assert.match(direct.stdout,/direct_2xx_hash_correlations=1/);
  assert.match(direct.stdout,/transport_verified=false/);
  const hlsDenied=run(now,'match',sha,'hls',403);
  assert.equal(hlsDenied.status,2);
  assert.match(hlsDenied.stdout,/blocking_stage=terminal_transport_unverified/);
  const good=run(now,'match',sha,'hls',200);
  assert.equal(good.status,0,good.stdout+good.stderr);
  assert.match(good.stdout,/complete=true/);
  for(const stdout of [unknown.stdout,direct.stdout,good.stdout])
    for(const secret of ['https://','token=',sha,providerSha])
      assert.equal(stdout.includes(secret),false);
  console.log('FIELD_TESTBENCH_TV_IDENTITY_STAGES old_opaque_failure=true new_hash_parity=true unknown_not_promoted=true direct_2xx_no_decode=true no_raw_hash=true repairs=0');
} finally { fs.rmSync(tmp,{recursive:true,force:true}); }
