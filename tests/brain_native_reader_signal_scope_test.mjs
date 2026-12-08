#!/usr/bin/env node
// Independent source-pinned native-reader Brain evidence-scope oracle.
// It checks what Learning ACTUALLY proposes, not a local reimplementation.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
const benchRoot=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
const sourceRoot=path.join(benchRoot,'sources/reader-scope');
const script=path.join(sourceRoot,'engine_v2/scripts/learning-lab.mjs');
const sourceSignal={
  schemaVersion:2,nativeReaderFailures:100,
  readerFailureSignals:[{
    failureClass:'media_extraction_gap',occurrences:100,
    providers:['test-provider','other-provider'],clients:['tv'],
    owner:'provider_learning',learningOnly:true,
  }],
  providerReaderFailures:[
    {provider:'test-provider',occurrences:2,
      failureClasses:{media_extraction_gap:2},clients:['tv'],owner:'provider_learning'},
    {provider:'other-provider',occurrences:98,
      failureClasses:{media_extraction_gap:98},clients:['tv'],owner:'provider_learning'},
  ],
};
function run(source,filter){
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'niak-native-evidence-'));
  try{
    const fixture=path.join(temp,'native.json');
    const repairs=path.join(temp,'repair.json');
    const overrides=path.join(temp,'overrides.json');
    const output=path.join(temp,'output');
    fs.writeFileSync(fixture,JSON.stringify(source));
    fs.writeFileSync(repairs,JSON.stringify({brain:{plans:{}},rounds:[]}));
    fs.writeFileSync(overrides,JSON.stringify({runtime_repair:{learned_skills:{}}}));
    const args=[script,'--native-summary',fixture,'--repair-report',repairs,
      '--overrides',overrides,'--output-dir',output];
    if(filter)args.push('--provider-filter',filter);
    const result=spawnSync(process.execPath,args,{cwd:sourceRoot,encoding:'utf8',timeout:45000});
    assert.equal(result.status,0,result.stderr||result.stdout);
    const state=JSON.parse(fs.readFileSync(path.join(output,'latest.json'),'utf8'));
    assert.equal(state.publicationAllowed,false);
    assert.equal(state.productionWritesAllowed,false);
    return state.proposals.filter(row=>row.type==='native_reader_failure_class');
  } finally {fs.rmSync(temp,{recursive:true,force:true})}
}
const global=run(sourceSignal,'');
assert.equal(global.length,1,global);
assert.equal(global[0].evidenceCount,100,global);
assert.deepEqual(global[0].providers,['test-provider','other-provider']);
const targeted=run(sourceSignal,'test-provider');
assert.equal(targeted.length,1,targeted);
assert.deepEqual(targeted[0].providers,['test-provider']);
assert.equal(targeted[0].evidenceCount,2,'a single target cannot inherit 98 peer failures');
assert.equal(targeted[0].globalEvidenceCount,100,'global statistics must remain separately available');
assert.equal(targeted[0].evidenceScope,'targeted-provider');
assert.equal(targeted[0].publicationAllowed===true,false);
const other=run(sourceSignal,'other-provider');
assert.equal(other.length,1,other);
assert.equal(other[0].evidenceCount,98);
const missing=structuredClone(sourceSignal);
missing.providerReaderFailures=[missing.providerReaderFailures[1]];
assert.deepEqual(run(missing,'test-provider'),[],
  'a truncated or missing provider ledger cannot invent a targeted failure count');
const malformed=structuredClone(sourceSignal);
malformed.providerReaderFailures[0].failureClasses.media_extraction_gap=true;
assert.deepEqual(run(malformed,'test-provider'),[],
  'boolean count cannot be read as one native reader failure');
console.log('FIELD_TESTBENCH_NATIVE_READER_SCOPE global=100 provider_a=2 provider_b=98 unsupported_provider=0 invalid_counter=0 publication=false native_playback=false production_repairs=0');
