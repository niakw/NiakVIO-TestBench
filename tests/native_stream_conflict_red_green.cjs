#!/usr/bin/env node
'use strict';
// Compare real old/new native diagnostics on a controlled exact-stream 403.
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const oldGate=path.resolve('sources/old/scripts/gate_native_reader_result.cjs');
const newGate=path.resolve('sources/new/scripts/gate_native_reader_result.cjs');
const b64=v=>Buffer.from(v).toString('base64url');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'native-hls-conflict-'));
const file=path.join(tmp,'episode.log');
const player='FIELD_NATIVE_PLAYER client=tv fixture=sao-s01e01 provider64='+b64('french-manga')+' request_type=anime route_mode=declared index=0 state=ready engine=nuvio-tv-production http_status=0 failure_stage=none video_width=864 video_height=488 duration_seconds=1440';
const probe='FIELD_NATIVE_TRANSPORT client=tv fixture=sao-s01e01 provider64='+b64('french-manga')+' request_type=anime route_mode=declared index=0 state=dead kind=hls status=403 extm3u=false';
const run=(gate,lines)=>{fs.writeFileSync(file,lines.join('\n')+'\n');return spawnSync(process.execPath,[gate,file],{encoding:'utf8'});};
try {
  const old=run(oldGate,[player,probe]);
  assert.equal(old.status,0,old.stdout+old.stderr);
  assert.match(old.stdout,/state=passed.*healthy=1/);
  const now=run(newGate,[player,probe]);
  assert.equal(now.status,1,now.stdout+now.stderr);
  assert.match(now.stdout,/playback_independent_transport_conflict/);
  const peer=run(newGate,[player,probe.replace('index=0','index=1')]);
  assert.equal(peer.status,0,peer.stdout+peer.stderr);
  const other=run(newGate,[player,probe.replace(b64('french-manga'),b64('neko-sama'))]);
  assert.equal(other.status,0,other.stdout+other.stderr);
  const good=run(newGate,[player,probe.replace('state=dead kind=hls status=403','state=ok kind=hls status=200')]);
  assert.equal(good.status,0,good.stdout+good.stderr);
  const taxonomy=require(path.resolve('sources/new/scripts/native_player_diagnostics.cjs'));
  const ready={client:'tv',state:'ready',videoWidth:864,videoHeight:488,independentTransportConflict:true};
  assert.equal(taxonomy.readerFailureClass(ready),'playback_independent_transport_conflict');
  assert.equal(taxonomy.readerFailureDomain(ready),'unresolved_media');
  assert.equal(taxonomy.providerMutationEligible(ready),false);
  console.log('FIELD_TESTBENCH_NATIVE_TRANSPORT_CONFLICT old_false_healthy=true new_403_unresolved=true sibling_index_safe=true sibling_provider_safe=true http200_safe=true provider_mutation=false native_decoded=false production_repairs=0');
} finally { fs.rmSync(tmp,{recursive:true,force:true}); }
