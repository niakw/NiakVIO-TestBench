#!/usr/bin/env node
// Source-pinned execution of real Learning Lab: a target cohort must not
// publish proposals from unrelated retained queue or lab observations.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
const sourceRoot=path.join(root,'sources/target-scope');
const script=path.join(sourceRoot,'engine_v2/scripts/learning-lab.mjs');
const source={
 brain:{plans:{
  'published:target-provider':{providerId:'target-provider',failureClass:'media_extraction_gap'},
  'published:peer-one':{providerId:'peer-one',failureClass:'search_gap'},
  'published:peer-two':{providerId:'peer-two',failureClass:'search_gap'},
 }},
 rounds:[],
};
const queue={
 schemaVersion:1,
 hiddenFailureProviders:['target-provider','peer-one','peer-two'],
 processedThisRun:[],
};
const labs={providers:[
 {providerId:'target-provider',status:'unresolved',fixtureSlug:'target-fixture',clients:{tv:{verdict:'runtime_empty',hiddenFailure:true}}},
 {providerId:'peer-one',status:'unresolved',fixtureSlug:'peer-fixture',clients:{tv:{verdict:'runtime_empty',hiddenFailure:true}}},
]};
function run(filter){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'niak-learning-scope-'));
 try{
  const output=path.join(dir,'out');
  const inputs=[
    ['repair.json',source],['queue.json',queue],['lab.json',labs],
    ['overrides.json',{runtime_repair:{learned_skills:{}}}],
  ];
  for(const [name,body] of inputs)fs.writeFileSync(path.join(dir,name),JSON.stringify(body));
  const args=[script,'--output-dir',output,'--repair-report',path.join(dir,'repair.json'),
    '--learning-queue-state',path.join(dir,'queue.json'),
    '--targeted-lab-summary',path.join(dir,'lab.json'),
    '--overrides',path.join(dir,'overrides.json')];
  if(filter)args.push('--provider-filter',filter);
  const x=spawnSync(process.execPath,args,{cwd:sourceRoot,encoding:'utf8',timeout:45000});
  assert.equal(x.status,0,x.stderr||x.stdout);
  const result=JSON.parse(fs.readFileSync(path.join(output,'latest.json'),'utf8'));
  assert.equal(result.publicationAllowed,false);
  assert.equal(result.productionWritesAllowed,false);
  return result;
 } finally {fs.rmSync(dir,{recursive:true,force:true})}
}
const global=run('');
assert.deepEqual(Object.keys(global.unresolvedFailureCounts).sort(),['media_extraction_gap','search_gap']);
assert.equal(global.unresolvedFailureCounts.search_gap,2);
assert.equal(global.nativeFeedback.targetedLab.providerCount,2);
assert.ok(global.proposals.some(x=>x.type==='skill_candidate'&&x.failureClass==='search_gap'));
assert.ok(global.proposals.some(x=>x.providerId==='peer-two'&&x.type==='hidden_failure_discovered_by_learning'));
const selected=run('target-provider');
assert.deepEqual(selected.activeProviderFilter,['target-provider']);
assert.deepEqual(selected.unresolvedFailureCounts,{media_extraction_gap:1},
 'unrelated provider plans cannot form new skill-candidate evidence');
assert.equal(selected.nativeFeedback.targetedLab.providerCount,1);
assert.deepEqual(selected.nativeFeedback.targetedLab.providers.map(x=>x.providerId),['target-provider']);
assert.ok(!selected.proposals.some(x=>x.type==='skill_candidate'&&x.failureClass==='search_gap'));
assert.ok(!selected.proposals.some(x=>x.providerId==='peer-one'||x.providerId==='peer-two'));
assert.ok(selected.proposals.some(x=>x.providerId==='target-provider'&&x.type==='hidden_failure_discovered_by_learning'));
assert.ok(selected.learningQueue.hiddenFailureProviders.includes('peer-one'),
 'historical queue remains persistent; only target proposals are scoped');
const peer=run('peer-one');
assert.deepEqual(peer.unresolvedFailureCounts,{search_gap:1});
assert.deepEqual(peer.nativeFeedback.targetedLab.providers.map(x=>x.providerId),['peer-one']);
assert.ok(!peer.proposals.some(x=>x.providerId==='target-provider'));
console.log('FIELD_TESTBENCH_LEARNING_TARGET_SCOPE selected_hidden_only=true selected_labs_only=true selected_plans_only=true retained_global_queue=true publication=false native_playback=false production_repairs=0');
