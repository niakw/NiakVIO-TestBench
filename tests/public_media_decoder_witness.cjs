'use strict';
// A bounded real-internet media control, not a provider repair.
// W3C published these Blender trailers specifically for HTML video testing.
// Attribution: Blender Foundation, Big Buck Bunny (2008), Sintel (2010).
// CC BY: https://peach.blender.org/about/ ; https://studio.blender.org/projects/sintel/
// Source: https://lists.w3.org/Archives/Public/public-html-testsuite/2010May/0012.html
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const root=path.resolve(process.argv[2]);
const {guardedFetch}=require(path.join(root,'scripts/network_guard.cjs'));
const {probeDirectMedia}=require(path.join(root,'scripts/direct_media_probe.cjs'));
const {decodeVideoSample}=require(path.join(root,'scripts/media_sample_decode.cjs'));
const urls={
 bunny:'https://media.w3.org/2010/05/bunny/trailer.mp4',
 sintel:'https://media.w3.org/2010/05/sintel/trailer.mp4'
};
const cap=1024*1024;
async function bounded(url,init={}){
 const u=new URL(String(url));if(!Object.values(urls).includes(u.href))throw Error('not_allowlisted');
 return fetch(u.href,{...init,redirect:'manual',signal:AbortSignal.timeout(15000)});
}
async function inspect(name,url){
 const transport=await probeDirectMedia({url},{guardedFetch,fetchImpl:bounded,timeoutMs:15000});
 const out={name,transport:{playable:transport.playable,kind:transport.kind,status:transport.status,inconclusive:transport.inconclusive}};
 try{
  const response=await guardedFetch(bounded,url,{headers:{Range:'bytes=0-1048575'},signal:AbortSignal.timeout(20000)},{maxRedirects:0});
  out.sampleStatus=response.status;
  if(![200,206].includes(response.status)){await response.body?.cancel();return {...out,verdict:'http_unavailable'};}
  const reader=response.body.getReader(),parts=[];let total=0;
  try{while(total<cap){const {done,value}=await reader.read();if(done)break;const bytes=Buffer.from(value.subarray(0,cap-total));parts.push(bytes);total+=bytes.length}}finally{await reader.cancel().catch(()=>{})}
  const sample=Buffer.concat(parts);
  out.sampleBytes=sample.length;
  out.decode=await decodeVideoSample(sample);
  const a=spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-protocol_whitelist','pipe','-i','pipe:0','-t','0.25','-map','0:a:0','-f','s16le','pipe:1'],{input:sample,timeout:5000,maxBuffer:1024*1024});
  out.audioBytes=a.status===0?a.stdout.length:0;
  return {...out,verdict:transport.playable&&out.decode.outcome==='decoded'&&out.audioBytes>0?'decoded_sample':'not_proven'};
 }catch(e){return {...out,verdict:'transport_or_sample_error',errorClass:String(e.name||'Error').slice(0,60)}}
}
(async()=>{
 const results=await Promise.all(Object.entries(urls).map(([name,url])=>inspect(name,url)));
 console.log(JSON.stringify({scope:'official_public_test_media_only',source:'W3C HTML test media / Blender',results,decoded:results.filter(x=>x.verdict==='decoded_sample').length,providerRepairs:0,nativePlayback:false,publicationAuthority:false}));
 if(results.some(x=>x.verdict!=='decoded_sample'))process.exitCode=1;
})().catch(e=>{console.error(String(e.name));process.exitCode=1});
