'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const gate = path.resolve(process.argv[2] || '');
const root = fs.mkdtempSync(path.join(os.tmpdir(), 'native-join-scope-'));
const sidecarPath = path.join(root, 'identity.json');
const logPath = path.join(root, 'native.log');
const sourceSha = 'a'.repeat(40);
const providerSha = 'b'.repeat(64);
const streamSha = 'c'.repeat(64);
const otherSha = 'd'.repeat(64);
const identity = {streamSha256: streamSha, status:'match', reason:'synthetic'};
const negative = {...identity, status:'contradiction'};
const unknown = {...identity, status:'unknown'};
const sidecar = {
  schemaVersion:1, authority:'current-byte-provider-identity-sidecar',
  sourceNiakvioSha:sourceSha, provider:'synthetic', fixture:'fixture',
  providerArtifactSha256:providerSha, rows:[identity],
  proofAuthority:false, publicationAuthority:false,
  nativePlaybackAuthority:false, rawAddressRetained:false,
};
const f='client=tv fixture=fixture provider64=c3ludGhldGlj';
const k=f+' request_type=anime index=0';
const rows=[
  'FIELD_NATIVE_PROVIDER_LOAD_RESULT '+f+' metadata_match=true code_sha256='+providerSha,
  'FIELD_NATIVE_ROW '+k+' stream_sha256='+streamSha,
  'FIELD_NATIVE_PLAYER '+k+' state=ready engine=exoplayer production_surface=true diagnostic_played=true video_width=1920 video_height=1080 failure_stage=none',
  'FIELD_NATIVE_TRANSPORT '+k+' state=ok kind=hls status=200 extm3u=true',
];
const cases=[
  ['valid',rows,[identity],0],
  ['logcat',rows.map(l=>'I/Test( 123): '+l),[identity],0],
  ...[1,2,3].map(i=>['cross-route-'+i,rows.map((l,j)=>j===i?l.replace('request_type=anime','request_type=tv'):l),[identity],2]),
  ...['','index=-1','index=0x0','index=0.5'].map(i=>['invalid-index-'+i,rows.map((l,j)=>j===3?l.replace('index=0',i):l),[identity],2]),
  ['conflicting-native-row',[...rows,rows[1].replace(streamSha,otherSha)],[identity],2],
  ['identical-native-row',[...rows,rows[1]],[identity],0],
  ['wrong-loaded-digest',rows.map((l,j)=>j===0?l.replace(providerSha,otherSha):l),[identity],2],
  ['conflicting-loaded-digest',[...rows,rows[0].replace(providerSha,otherSha)],[identity],2],
  ['missing-route',rows.map((l,j)=>j===2?l.replace('request_type=anime',''):l),[identity],2],
  ['same-identity-status',rows,[identity,{...identity,reason:'other'}],0],
  ['negative-then-positive',rows,[negative,identity],2],
  ['positive-then-negative',rows,[identity,negative],2],
  ['negative-then-two-positives',rows,[negative,identity,identity],2],
  ['unknown-then-positive',rows,[unknown,identity],2],
  ['unrelated-unknown',rows,[{...unknown,streamSha256:otherSha},identity],0],
  ['invalid-status',rows,[{...identity,status:'bad'},identity],2],
  ['invalid-digest',rows,[{...identity,streamSha256:'bad'},identity],2],
  ['empty-sidecar',rows,[],2],
];
try {
  for(const [name,events,identities,expected] of cases){
    fs.writeFileSync(sidecarPath,JSON.stringify({...sidecar,rows:identities}));
    fs.writeFileSync(logPath,events.join('\n')+'\n');
    const result=spawnSync(process.execPath,[gate,'--sidecar',sidecarPath,'--log',logPath,'--source-sha',sourceSha,'--provider','synthetic','--fixture','fixture','--client','tv'],{encoding:'utf8',timeout:10000});
    assert.equal(result.error,undefined,name);
    assert.equal(result.status,expected,name+': '+result.stdout+result.stderr);
    assert.match(result.stdout+result.stderr,expected===0?/complete=true/:/complete=false/,name);
  }
  console.log('FIELD_TESTBENCH_IDENTITY_JOIN scope=synthetic_only passed='+cases.length+' total='+cases.length+' native_client_tested=false repairs=0 publication_authority=false');
} finally {fs.rmSync(root,{recursive:true,force:true});}
