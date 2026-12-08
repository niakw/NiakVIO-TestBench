#!/usr/bin/env node
'use strict';
// Independently verify the old source loses elapsed time and the new exact
// NiakVIO module preserves bounded diagnostics. No network or providers run.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const oldFile=path.resolve('sources/old/scripts/native_provider_identity_sidecar.cjs');
const newFile=path.resolve('sources/new/scripts/native_provider_identity_sidecar.cjs');
const old=require(oldFile);
const now=require(newFile);
const input={ok:true,stream_count:2,environment_context:{selected_settings_profile:'empty',settings_profiles_tested:1}};
const previous=old.diagnosticSummary(input,567.8);
assert.equal(Object.hasOwn(previous,'durationMs'),false,'old code must reproduce missing timing');
const actual=now.diagnosticSummary(input,567.8);
assert.equal(actual.durationMs,568);
assert.equal(actual.workerOk,true);
assert.equal(actual.streamCount,2);
assert.equal(actual.syntheticTmdbFallbackCount,0);
assert.equal(now.diagnosticSummary(input,0).durationMs,0);
assert.equal(now.diagnosticSummary(input,999999).durationMs,180000);
assert.equal(now.diagnosticSummary(input).durationMs,undefined);
for(const value of [true,'5',null,-2,Infinity,-Infinity,NaN]) {
  assert.equal(now.diagnosticSummary(input,value).durationMs,null);
}
const source=fs.readFileSync(newFile,'utf8');
assert(source.includes('process.hrtime.bigint()'),'monotonic timer expected');
assert(source.includes("timedRunWorker(root,snapshot,fixture,'enriched')"));
assert(source.includes("timedRunWorker(root,snapshot,fixture,'minimal')"));
assert(source.includes("node_enriched_ms="));
assert(source.includes("node_minimal_ms="));
assert(source.includes('withPinnedProviderSnapshot(providerBytes,snapshot=>{'));
for(const field of ['proofAuthority:false','publicationAuthority:false','nativePlaybackAuthority:false','rawAddressRetained:false','headersRetained:false','bodyRetained:false']){
  assert(source.includes(field),'retention/proof contract changed: '+field);
}
console.log('FIELD_TESTBENCH_NATIVE_NODE_LATENCY old_missing=true new_enriched_and_minimal=true bounded=true monotonic=true source_pinned=true native_playback=false production_repairs=0');
