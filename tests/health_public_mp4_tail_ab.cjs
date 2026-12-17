'use strict';
// Exact extracted Deep probe A/B. Only the fixture catalogue identity is
// explicitly unknown; no production identity or publication authority.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{spawnSync}=require('node:child_process');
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
// Fixed public test samples only. Keep captured bytes in RAM, not artifacts.
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
async function run(program,url,{contradiction=false,tape=null,allowPrefix=false,inspectDimensions=false}={}){
 const requests=[],captured=[];
 let cursor=0,mismatches=0;
 const bounded=async(input,init={})=>{
  const u=new URL(String(input));assert.ok(Object.values(fixtures).includes(u.href),'fixed public test asset only');
  const headers=new Headers(init.headers);
  assert.ok(!headers.has('cookie')&&!headers.has('authorization')&&!headers.has('proxy-authorization'),'credential-free public test only');
  const key={url:u.href,method:String(init.method||'GET').toUpperCase(),headers:[...headers.entries()].sort()};
  let row;
  if(tape){
   row=tape[cursor++];
   try{assert.ok(row,'unrecorded public test request');assert.deepEqual(key,row.key,'request differs from captured exchange')}
   catch(error){mismatches++;throw error}
  }else{
   const r=await fetch(u.href,{...init,redirect:'manual',credentials:'omit',signal:AbortSignal.timeout(15000)});
   // Content-Range, not the optional Content-Length, defines the exact
   // partial representation. Never retain cookies or send credentials.
   const asked=/^bytes=(\d+)-(\d+)$/.exec(headers.get('range')||'');
   const received=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(r.headers.get('content-range')||'');
   const bounds=received?received.slice(1).map(Number):[];
   const length=bounds.length===3?bounds[1]-bounds[0]+1:0;
   const declared=r.headers.get('content-length');
   const encoding=r.headers.get('content-encoding');
   const exact=!!asked&&bounds.length===3&&bounds.every(Number.isSafeInteger)&&
    bounds[0]===Number(asked[1])&&bounds[1]===Number(asked[2])&&bounds[2]>bounds[1];
   if(r.status!==206||!exact||length<1||length>524288||
      (declared!==null&&Number(declared)!==length)||(encoding&&encoding.toLowerCase()!=='identity')){
    console.error(JSON.stringify({checkpoint:'capture_rejected',status:r.status,exactRange:exact,
      length,declaredPresent:declared!==null,declaredMatches:declared===null||Number(declared)===length,
      identityEncoding:!encoding||encoding.toLowerCase()==='identity'}));
    await r.body?.cancel();throw Error('public range response not safely capturable');
   }
   const reader=r.body.getReader(),parts=[];let total=0;
   try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>length)throw Error('public response exceeds bound');parts.push(Buffer.from(value))}}finally{await reader.cancel().catch(()=>{})}
   assert.equal(total,length);
   row={key,status:r.status,headers:[...r.headers].filter(([k])=>['content-type','content-length','content-range','content-encoding','accept-ranges','etag'].includes(k)),body:Buffer.concat(parts),url:r.url||u.href};
   captured.push(row);
  }
  requests.push({status:row.status,range:headers.get('range'),ifRange:headers.has('if-range'),length:row.body.length,responseDigest:digest(row.body)});
  const result=new Response(row.body,{status:row.status,headers:row.headers});
  Object.defineProperty(result,'url',{value:row.url});
  return result;
 };
 // Capture uses the genuine network guard. Replay has no DNS or HTTP transport:
 // the only callable fetch is the fixed-asset, exact-request in-memory tape.
 const guard=tape?async(fn,input,init)=>fn(new URL(input),init):program.guard;
 const context=vm.createContext({URL,Buffer,AbortSignal,fetch:bounded,guardedFetch:guard,...program.decoder,
  modeConfig:{max_redirects:1},executionConfig:{default_user_agent:'NiakVIO-TestBench/1.0'},WINDOWS_UA:'NiakVIO-TestBench/1.0',
  compareCatalogueIdentity:()=>({status:contradiction?'contradiction':'unknown',reason:'public_sample_not_catalogue_proof'}),
  ACCEPTED_AUDIO:new Set(['en','fr']),ACCEPTED_SUBTITLES:new Set(['en','fr'])});
 vm.runInContext(program.code,context);
 const r=await context.probe({url,headers:{'Accept-Encoding':'identity'}},{stream_probe_timeout_ms:15000,sample_bytes:524288,
  verify_media_decode:true,inspect_direct_dimensions:inspectDimensions,probe_subtitles:false,verify_fixture_duration_identity:false},{});
 assert.equal(r.error,undefined);
 assert.equal(mismatches,0,'probe swallowed a replay mismatch');
 if(tape&&!allowPrefix)assert.equal(cursor,tape.length,'unused captured response');
 return {receipt:{mediaDecode:r.media_decode,identity:r.content_identity_status,transport:r.direct_signature_verified,
  playback:r.playback_verified,duration:r.media_duration_seconds,height:r.effective_height,requests},tape:captured};
}
(async()=>{
 const old=load(path.resolve(process.argv[2])),fixed=load(path.resolve(process.argv[3]));
 const results=[];
 for(const [name,url] of Object.entries(fixtures)){
  // Same decoder settings on both versions. Old consumes just the shared prefix.
  const live=await run(fixed,url);
  const {receipt:b}=live;
  const {receipt:replayed}=await run(fixed,url,{tape:live.tape});
  assert.deepEqual(replayed,b,'real response replay must reproduce verdict');
  const {receipt:a}=await run(old,url,{tape:live.tape,allowPrefix:true});
  assert.equal(a.requests.length,1);
  assert.deepEqual(a.requests[0],b.requests[0],'same observed prefix');
  // Exercise the current optional metadata path on those same bytes as well.
  const {receipt:metadata}=await run(fixed,url,{tape:live.tape,inspectDimensions:true});
  assert.deepEqual(metadata.requests,b.requests,'metadata must not require another range');
  assert.deepEqual(metadata.mediaDecode,b.mediaDecode);
  if(name==='bunny'){
   const {receipt:contradiction}=await run(fixed,url,{tape:live.tape,contradiction:true});
   assert.equal(contradiction.mediaDecode.outcome,'decoded');assert.equal(contradiction.playback,false);assert.equal(contradiction.identity,'contradiction');
  }
  assert.equal(a.mediaDecode.outcome,'failed');assert.equal(b.mediaDecode.outcome,'decoded');
  assert.equal(b.mediaDecode.framesDecoded,1);
  assert.equal(a.identity,'unknown');assert.equal(b.identity,'unknown');
  assert.equal(a.transport,true);assert.equal(b.transport,true);
  assert.equal(b.requests.length,2,'no duplicate metadata tail request');
  assert.equal(b.requests[1].ifRange,true);assert.equal(b.requests[1].status,206);
  assert.ok(b.requests[1].length>0&&b.requests[1].length<=256*1024);
  results.push({name,before:a,after:b,metadata:{duration:metadata.duration,height:metadata.height},identicalPrefix:true,offlineReplayEqual:true,liveRequests:live.tape.length});
 }
 const revision=spawnSync('git',['-C',path.resolve(process.argv[3]),'rev-parse','HEAD'],{encoding:'utf8',timeout:5000});
 console.log(JSON.stringify({scope:'official_public_test_samples_only',sourceRevision:revision.status===0?revision.stdout.trim():null,actualExtractedDeepProbe:true,realHttp:true,results,contradictionRejected:true,providerRepairs:0,nativePlayback:false,publicationAuthority:false}));
})().catch(e=>{console.error(e);process.exitCode=1});
