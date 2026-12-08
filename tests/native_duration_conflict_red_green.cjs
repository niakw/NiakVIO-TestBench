#!/usr/bin/env node
'use strict';
// Exact old vs corrected real NiakVIO native player taxonomy and Kotlin
// code-generation sources. This is diagnostic evidence, never actual playback.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const oldRoot=path.resolve('sources/old');
const newRoot=path.resolve('sources/new');
const old=require(path.join(oldRoot,'scripts/native_player_diagnostics.cjs'));
const fixed=require(path.join(newRoot,'scripts/native_player_diagnostics.cjs'));
const before=fs.readFileSync(path.join(oldRoot,'scripts/native_player_diagnostics_codegen.py'),'utf8');
const after=fs.readFileSync(path.join(newRoot,'scripts/native_player_diagnostics_codegen.py'),'utf8');
const firstFrameReady={client:'tv',requestType:'anime',state:'ready',videoWidth:864,videoHeight:488,durationSeconds:6048.042,httpStatus:0,failureStage:'none'};
assert.equal(old.readerFailureClass(firstFrameReady),'healthy','old READY must reproduce the false classification');
assert.equal(before.includes('durationOverlong -> NativePlayerProbe('),false);
assert.equal(after.includes('durationOverlong -> NativePlayerProbe("duration_conflict"'),true);
assert.equal(after.includes('terminalState == "success" && durationOverlong -> NativePlayerProbe("duration_conflict"'),true);
assert.equal((after.match(/durationSeconds \/ expected > 1\.8/g)||[]).length,2,'TV and Mobile both must enforce upper duration');
const conflicted={...firstFrameReady,state:'duration_conflict',failureStage:'duration_identity_upper'};
assert.equal(fixed.readerFailureClass(conflicted),'playback_duration_identity_unverified');
assert.equal(fixed.readerFailureDomain(conflicted),'unresolved_media');
assert.equal(fixed.providerMutationEligible(conflicted),false);
assert.equal(fixed.isReaderFailure(conflicted),true);
assert.equal(fixed.readerFailureClass({...conflicted,client:'mobile'}),'playback_duration_identity_unverified');
const valid={...firstFrameReady,durationSeconds:1440};
assert.equal(fixed.readerFailureClass(valid),'healthy');
assert.equal(fixed.readerFailureClass({...valid,httpStatus:403}),'playback_http_access');
assert.equal(fixed.readerFailureClass({...valid,state:'short_media',failureStage:'duration_identity'}),'short_media');
console.log('FIELD_TESTBENCH_NATIVE_DURATION old_ready_6048s_24min=true new_unresolved_duration=true tv_mobile=true normal_ready_preserved=true provider_mutation=false native_decoded=false production_repairs=0');
