#!/usr/bin/env node
// Independent historical-versus-fixed Brain strategy fingerprint oracle.
// Reads exactly pinned implementation files; no providers, streams or network.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

assert.equal(process.argv.length, 5, "usage: test HISTORICAL BROKEN FIXED");
const [historical, broken, fixed] = process.argv.slice(2).map(p=>path.resolve(p));
const read=(dir,rel)=>fs.readFileSync(path.join(dir,rel),"utf8");
const modpath="engine_v2/src/strategy-fingerprint.mjs";
const genpath="scripts/adaptive_runtime/runtime_recovery_generator.py";
const oldMaterial=(await import(pathToFileURL(path.join(broken,modpath)).href)).profileGeneratorFingerprintMaterial;
const fixedMaterial=(await import(pathToFileURL(path.join(fixed,modpath)).href)).profileGeneratorFingerprintMaterial;
const oldSource=read(historical,genpath),currentSource=read(fixed,genpath);
const profiles=[
  "external_player_script_request_bootstrap_v1",
  "document_request_contract_mining_v2",
  "document_request_contract_mining_v3",
  "provider_session_bootstrap_replay_v1",
  "media_response_shape_inference_v1",
  "player_media_extractor_v1",
  "chain_terminal_extractor_v1",
];
assert.notEqual(oldSource,currentSource,"this must compare actual changed compiler bytes");
let historicalBreakages=[];
for(const profile of profiles){
  const was=oldMaterial(oldSource,profile);
  const oldOnUpdated=oldMaterial(currentSource,profile);
  if(was!==oldOnUpdated) historicalBreakages.push(profile);
  assert.equal(fixedMaterial(oldSource,profile),fixedMaterial(currentSource,profile),
    "new Brain must retain prior negative-memory fingerprint for "+profile);
}
assert(historicalBreakages.length>=3,
  "old Brain must demonstrate real cross-strategy fingerprint drift; observed="+historicalBreakages.join(","));
const owner="player_response_continuation_v1";
assert.notEqual(fixedMaterial(oldSource,owner),fixedMaterial(currentSource,owner),
  "the owning continuation strategy MUST refresh after executable code changed");
assert.equal(fixedMaterial(currentSource,owner),oldMaterial(currentSource,owner),
  "the fixed implementation must not hide owning continuation changes");
console.log("FIELD_TESTBENCH_BRAIN_FINGERPRINT_OLD_RED_NEW_GREEN "+
  "old_sibling_affected="+historicalBreakages.length+
  " fixed_siblings_stable="+profiles.length+
  " continuation_changed=true"+
  " source_pinned=true provider_mutations=0 native_playback=0 certified_repairs=0");
