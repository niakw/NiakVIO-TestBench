'use strict';
// Exact extracted Deep probe A/B. Only the fixture catalogue identity is
// explicitly unknown; no production identity or publication authority.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const fixtures={bunny:'https://media.w3.org/2010/05/bunny/trailer.mp4',sintel:'https://media.w3.org/2010/05/sintel/trailer.mp4'};
function load(root){
 const source=fs.readFileSync(path.join(root,'scripts/health_check.mjs'),'utf8');
 function section(start,end){const a=source.indexOf(start),b=source.indexOf(end,a+start.length);assert.ok(a>=0&&b>a,start);return source.slice(a,b)}
 function fn(name){return section('function '+name+'(','\nfunction ')}
 const code=[section('function qualityToHeight(','function parseAttributeList('),
  section('async function readLimited(','function readEbmlSize('),
  section('function parseMp4TrackHeights(','function isDisallowedProtocol('),
  ...['timeoutSignal','sanitizeError','playbackCategory'].map(fn),
  section('async function probeStream(','\nfunction '),'globalThis.probe=probeStream;'].join('\n');
 return {code,decoder:require(path.join(root,'scripts/media_sample_decode.cjs')),guard:require(path.join(root,'scripts/network_guard.cjs')).guardedFetch};
}
async function run(program,url,contradiction=false){
 const requests=[];
 const bounded=async(input,init={})=>{
  const u=new URL(String(input));assert.ok(Object.values(fixtures).includes(u.href),'fixed public test asset only');
  const headers=new Headers(init.headers);
  const r=await fetch(u.href,{...init,redirect:'manual'});
  const length=Number(r.headers.get('content-length')||0);
  requests.push({status:r.status,range:headers.get('range'),ifRange:headers.has('if-range'),length});
  return r;
 };
 const context=vm.createContext({URL,Buffer,AbortSignal,fetch:bounded,guardedFetch:program.guard,...program.decoder,
  modeConfig:{max_redirects:1},executionConfig:{default_user_agent:'NiakVIO-TestBench/1.0'},WINDOWS_UA:'NiakVIO-TestBench/1.0',
  compareCatalogueIdentity:()=>({status:contradiction?'contradiction':'unknown',reason:'public_sample_not_catalogue_proof'}),
  ACCEPTED_AUDIO:new Set(['en','fr']),ACCEPTED_SUBTITLES:new Set(['en','fr'])});
 vm.runInContext(program.code,context);
 const r=await context.probe({url},{stream_probe_timeout_ms:15000,sample_bytes:524288,
  verify_media_decode:true,inspect_direct_dimensions:true,probe_subtitles:false,verify_fixture_duration_identity:false},{});
 assert.equal(r.error,undefined);
 return {mediaDecode:r.media_decode,identity:r.content_identity_status,transport:r.direct_signature_verified,
  playback:r.playback_verified,duration:r.media_duration_seconds,height:r.effective_height,requests};
}
(async()=>{
 const old=load(path.resolve(process.argv[2])),fixed=load(path.resolve(process.argv[3]));
 const results=[];
 for(const [name,url] of Object.entries(fixtures)){
  const a=await run(old,url),b=await run(fixed,url);
  assert.equal(a.mediaDecode.outcome,'failed');assert.equal(b.mediaDecode.outcome,'decoded');
  assert.equal(b.mediaDecode.framesDecoded,1);
  assert.equal(a.identity,'unknown');assert.equal(b.identity,'unknown');
  assert.equal(a.transport,true);assert.equal(b.transport,true);
  assert.equal(b.requests.length,2,'no duplicate metadata tail request');
  assert.equal(b.requests[1].ifRange,true);assert.equal(b.requests[1].status,206);
  assert.ok(b.requests[1].length>0&&b.requests[1].length<=256*1024);
  results.push({name,before:a,after:b});
 }
 const contradiction=await run(fixed,fixtures.bunny,true);
 assert.equal(contradiction.mediaDecode.outcome,'decoded');assert.equal(contradiction.playback,false);assert.equal(contradiction.identity,'contradiction');
 console.log(JSON.stringify({scope:'official_public_test_samples_only',actualExtractedDeepProbe:true,realHttp:true,results,contradictionRejected:true,providerRepairs:0,nativePlayback:false,publicationAuthority:false}));
})().catch(e=>{console.error(e);process.exitCode=1});
