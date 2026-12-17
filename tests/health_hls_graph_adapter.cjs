'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const sourcePath=path.resolve(process.env.NIAKVIO_HEALTH_SOURCE);
const source=fs.readFileSync(sourcePath,'utf8');
function section(start,end){const a=source.indexOf(start),b=source.indexOf(end,a+start.length);assert.ok(a>=0&&b>a,start);return source.slice(a,b);}
function fn(name){return section('function '+name+'(','\nfunction ');}
const code=[section('function normalizeLanguage(','function parseMpd('),
  ...['bodyKind','classifyHttp','classifyNetworkError','looksLikeChallenge','qualityToHeight','sanitizeError','playbackCategory'].map(fn),
  section('async function probeStream(','\nfunction '),'globalThis.probe=probeStream;'].join('\n');
const dir=path.dirname(sourcePath);
const {probeHealthHlsPath}=require(path.join(dir,'hls_health_path.cjs'));
const {decodeVideoSample}=require(path.join(dir,'media_sample_decode.cjs'));
async function probeDirectMedia(stream,supplied){
  const fetchProbe=async(url,headers,timeout,bytes)=>{
    const r=await supplied.guardedFetch(supplied.fetchImpl,url,{headers,method:'GET',signal:AbortSignal.timeout(Math.max(1,timeout))},{});
    return {ok:r.ok,status:r.status,contentType:r.headers.get('content-type')||'',finalUrl:r.url||url,body:Buffer.from(await r.arrayBuffer()).subarray(0,bytes)};
  };
  const ctx=vm.createContext({URL,Buffer,fetchProbe,probeHealthHlsPath,decodeVideoSample,
    compareCatalogueIdentity:()=>({status:'unknown',reason:'generated_fixture'}),
    ACCEPTED_AUDIO:new Set(['en','fr']),ACCEPTED_SUBTITLES:new Set(['en','fr'])});
  vm.runInContext(code,ctx);
  const r=await ctx.probe(stream,{stream_probe_timeout_ms:8000,probe_first_segment:true,probe_best_variant:true,
    verify_media_decode:true,minimum_vod_duration_seconds:1,probe_subtitles:false,
    verify_fixture_duration_identity:true},{expectedDurationMinutes:2/60});
  assert.equal(r.error,undefined);
  if(r.playback_verified)assert.equal(r.media_decode.outcome,'decoded');
  return {playable:r.playback_verified,inconclusive:r.hls_probe_inconclusive,kind:r.kind,
    hls_audio_playable:r.audio_segment_reachable===true?true:null};
}
module.exports={probeDirectMedia};
