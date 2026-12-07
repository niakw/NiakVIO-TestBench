'use strict';
// A source-pinned diagnostic classification is not a playback attestation.
// Inert local fixtures only. No transport, provider execution or mutation.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const source = path.resolve(process.argv[2] || '');
const bytes = fs.readFileSync(source);
const blob = crypto.createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
assert.equal(blob, '0e6eebc244d7e871415f50dd86e2652cf10ffd43');
const { readerFailureClass } = require(source);
const base = {client:'tv',state:'ready',failureStage:'none',videoWidth:320,videoHeight:180};
const rows = [
  ['ready_format_only', base, 'healthy'],
  ['ready_without_format', {...base,videoWidth:0,videoHeight:0}, 'playback_video_format_unverified'],
  ['ready_with_explicit_zero_decoded_frames', {...base,framesDecoded:0}, 'healthy'],
  ['ready_with_internal_first_frame_only', {...base,hasRenderedFirstFrame:true,framesDecoded:0}, 'healthy'],
  ['ready_with_typed_decoder_failure', {...base,failureStage:'decoder'}, 'playback_decoder'],
  ['short_media', {...base,state:'short_media'}, 'short_media'],
  ['unknown_duration', {...base,state:'duration_unknown'}, 'playback_duration_unknown'],
  ['ready_with_explicit_unknown_failure_stage', {...base,failureStage:'unrecognized'}, 'playback_unknown'],
];
const observations = rows.map(([name,row,expected]) => {
  const actual = readerFailureClass(row);
  assert.equal(actual,expected,name);
  return {name,actual};
});
console.log(JSON.stringify({scope:'synthetic_diagnostic_scope_only',niakvioRef:'39ae7276a42ed55071e00ad1e5a5be95b188095c',sourceBlob:blob,observations,passed:rows.length,total:rows.length,nativeClientTested:false,productionRepairs:0,publicationAuthority:false}));
