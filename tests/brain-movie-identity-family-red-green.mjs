#!/usr/bin/env node
// Source-pinned old-red/new-green replay for the actual Brain family planner.
// All inputs are controlled synthetic diagnostic rows: not real playback.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

assert.equal(process.argv.length,4,'old and new planner paths required');
const old=(await import(pathToFileURL(path.resolve(process.argv[2])).href)).collectNativeProofDebts;
const fresh=(await import(pathToFileURL(path.resolve(process.argv[3])).href)).collectNativeProofDebts;
function row(provider,fixture,requestType='movie') {
  return {client:'tv',provider,fixture,requestType,
    complete:false,blockingStage:'stream_identity_unverified'};
}
const samples=[
  row('purstream','interstellar-2014'),
  row('hindmoviez','avengers-endgame-2019'),
  row('neko-sama','boruto-naruto-next-generations-2017-s01e01','anime'),
  row('series','breaking-bad-2008-s01e01','tv'),
  row('older','inception-2010',undefined),
];
delete samples[4].requestType;
const before=old(samples,[],[]);
const after=fresh(samples,[],[]);
function find(rows,id){return rows.find(r=>r.provider===id);}
for(const provider of ['purstream','hindmoviez']){
 assert.equal(find(before,provider).nextEvidenceTool,'source_episode_identity_coordinate',
   'old diagnosis wrongly used an episode coordinate tool for movies');
 assert.equal(find(after,provider).nextEvidenceTool,'provider_owned_movie_title_and_runtime');
 assert.equal(find(after,provider).requestType,'movie');
}
for(const provider of ['neko-sama','series','older']){
 assert.equal(find(after,provider).nextEvidenceTool,'source_episode_identity_coordinate');
}
const forged=fresh([row('fake','joker-2019','movie/../../../credential')],[],[]);
assert.equal(forged[0].nextEvidenceTool,'source_episode_identity_coordinate');
assert.equal(forged[0].requestType,'unknown');
for(const item of after){
  assert.equal(item.providerJsMutationAllowed,false);
  assert.equal(item.publicationAuthority,false);
  assert.equal(item.nativePlaybackAuthority,false);
  assert.equal(item.proofAuthority,false);
  assert.equal(item.rawAddressRetained,false);
}
assert.deepEqual(after,fresh(samples,[],[]));
console.log('FIELD_TESTBENCH_BRAIN_MOVIE_PROOF_DEBT old_wrong_movie_strategy=2 new_movie_strategy=2 episodic_or_unknown_preserved=3 forged_type_rejected=true native_playback=false certified_repairs=0');
