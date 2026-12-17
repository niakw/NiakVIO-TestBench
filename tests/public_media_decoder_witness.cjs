'use strict';
// A bounded real-internet media control, not a provider repair.
// W3C published these Blender trailers specifically for HTML video testing.
// Attribution: Blender Foundation, Big Buck Bunny (2008), Sintel (2010).
// CC BY: https://peach.blender.org/about/ ; https://studio.blender.org/projects/sintel/
// Source: https://lists.w3.org/Archives/Public/public-html-testsuite/2010May/0012.html
const path=require('node:path');
const fs=require('node:fs');
const os=require('node:os');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const root=path.resolve(process.argv[2]);
const {guardedFetch}=require(path.join(root,'scripts/network_guard.cjs'));
const {probeDirectMedia}=require(path.join(root,'scripts/direct_media_probe.cjs'));
const {decodeVideoSample,planMp4Tail,buildMp4Prefix}=require(path.join(root,'scripts/media_sample_decode.cjs'));
const urls={
 bunny:'https://media.w3.org/2010/05/bunny/trailer.mp4',
 sintel:'https://media.w3.org/2010/05/sintel/trailer.mp4'
};
const cap=1024*1024;
const fullCap=24*1024*1024;
async function bounded(url,init={}){
 const u=new URL(String(url));if(!Object.values(urls).includes(u.href))throw Error('not_allowlisted');
 return fetch(u.href,{...init,redirect:'manual',signal:AbortSignal.timeout(15000)});
}
// Read an entire *small public test file* only for the independent oracle.
async function fullFile(url){
 const r=await guardedFetch(bounded,url,{headers:{Range:'bytes=0-'+(fullCap-1)}},{maxRedirects:0});
 if(![200,206].includes(r.status)){await r.body?.cancel();throw Error('full_http_unavailable')}
 const declared=Number(r.headers.get('content-length')||0);
 const range=/^bytes 0-(\d+)\/(\d+)$/.exec(r.headers.get('content-range')||'');
 let expected=declared;
 if(r.status===206){if(!range||Number(range[1])+1!==Number(range[2])){await r.body?.cancel();throw Error('full_range_incomplete')}expected=Number(range[2]);}
 if(!Number.isSafeInteger(expected)||expected<1||expected>fullCap){await r.body?.cancel();throw Error('full_size_outside_budget')}
 const reader=r.body.getReader(),parts=[];let total=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>expected||total>fullCap)throw Error('full_body_over_budget');parts.push(Buffer.from(value))}}finally{await reader.cancel().catch(()=>{})}
 assert.equal(total,expected);return Buffer.concat(parts);
}
function boxes(bytes){
 let pos=0,rows=[];
 while(pos+8<=bytes.length&&rows.length<64){
  let size=bytes.readUInt32BE(pos),head=8;const type=bytes.toString('ascii',pos+4,pos+8);
  if(!/^[a-zA-Z0-9 ]{4}$/.test(type))break;
  if(size===1){if(pos+16>bytes.length)break;const x=bytes.readBigUInt64BE(pos+8);if(x>BigInt(Number.MAX_SAFE_INTEGER))break;size=Number(x);head=16}
  if(size===0)size=bytes.length-pos;
  if(size<head)break;
  rows.push({type,offset:pos,size,complete:pos+size<=bytes.length});
  if(pos+size>bytes.length)break;pos+=size;
 }
 return rows;
}
function decodeLocal(file){
 const common=['-hide_banner','-loglevel','error','-nostdin','-protocol_whitelist','file,pipe','-i',file];
 const v=spawnSync('ffmpeg',[...common,'-map','0:v:0','-frames:v','1','-vf','scale=32:32','-pix_fmt','gray','-f','rawvideo','pipe:1'],{timeout:10000,maxBuffer:1024*1024});
 const a=spawnSync('ffmpeg',[...common,'-t','0.25','-map','0:a:0','-f','s16le','pipe:1'],{timeout:10000,maxBuffer:1024*1024});
 return {frames:v.status===0&&v.stdout.length===1024?1:0,audioBytes:a.status===0?a.stdout.length:0};
}
async function exactRange(url,start,end,etag=null){
 const headers={Range:'bytes='+start+'-'+end,'Accept-Encoding':'identity'};
 if(etag)headers['If-Range']=etag;
 const response=await guardedFetch(bounded,url,{headers},{maxRedirects:0});
 const limit=end-start+1,parts=[];let total=0;
 const reader=response.body.getReader();
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>limit)throw Error('range_over_budget');parts.push(Buffer.from(value))}}finally{await reader.cancel().catch(()=>{})}
 return {status:response.status,body:Buffer.concat(parts),contentRange:response.headers.get('content-range'),contentEncoding:response.headers.get('content-encoding'),etag:response.headers.get('etag'),finalUrl:response.url||url};
}
async function boundedIndexDecode(url,reference){
 const head=await exactRange(url,0,524287);
 const plan=planMp4Tail(head);
 const sharedPrefixEqual=head.body.equals(reference.subarray(0,head.body.length));
 if(!plan||!sharedPrefixEqual)return {planned:false,strongValidator:!/^W\//i.test(String(head.etag||''))&&!!head.etag,sharedPrefixEqual};
 const tail=await exactRange(url,plan.start,plan.end,head.etag);
 const sample=buildMp4Prefix(head,tail);
 if(!sample)return {planned:true,rebuilt:false,headBytes:head.body.length,tailBytes:tail.body.length,sharedPrefixEqual};
 const decoded=await decodeVideoSample(sample);
 const a=spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-protocol_whitelist','pipe','-i','pipe:0','-t','0.25','-map','0:a:0','-f','s16le','pipe:1'],{input:sample,timeout:5000,maxBuffer:1024*1024});
 return {planned:true,rebuilt:true,headBytes:head.body.length,tailBytes:tail.body.length,decoderBytes:sample.length,decoded,audioBytes:a.status===0?a.stdout.length:0,sharedPrefixEqual};
}
async function independentOracle(url,sample){
 const bytes=await fullFile(url),dir=fs.mkdtempSync(path.join(os.tmpdir(),'public-media-oracle-'));
 try{
  assert.ok(bytes.subarray(0,sample.length).equals(sample),'source bytes changed between requests');
  const input=path.join(dir,'source.mp4'),remux=path.join(dir,'faststart.mp4');fs.writeFileSync(input,bytes);
  const local=decodeLocal(input),top=boxes(bytes);
  const p=spawnSync('ffprobe',['-v','error','-protocol_whitelist','file,pipe','-show_entries','format=duration:stream=codec_type,codec_name,width,height','-of','json',input],{encoding:'utf8',timeout:10000,maxBuffer:65536});
  const metadata=p.status===0?JSON.parse(p.stdout):{};
  const mux=spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-protocol_whitelist','file,pipe','-i',input,'-map','0:v:0','-map','0:a:0','-c','copy','-movflags','+faststart',remux],{timeout:15000,maxBuffer:65536});
  let remuxDecode=null;
  if(mux.status===0){const fd=fs.openSync(remux,'r');try{const prefix=Buffer.alloc(cap),n=fs.readSync(fd,prefix,0,cap,0);remuxDecode=await decodeVideoSample(prefix.subarray(0,n))}finally{fs.closeSync(fd)}}
  return {fullBytes:bytes.length,prefixBoxes:boxes(sample),fullBoxes:top,moovOutsidePrefix:top.some(x=>x.type==='moov'&&x.offset+x.size>sample.length),fullDecode:local,metadata,remuxDecode,sharedPrefixEqual:true};
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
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
  if(transport.playable&&out.decode.outcome==='decoded'&&out.audioBytes>0)return {...out,verdict:'decoded_sample'};
  try{out.boundedIndex=await boundedIndexDecode(url,sample)}catch(e){out.boundedIndex={errorClass:String(e.name||'Error').slice(0,60)}}
  try{out.oracle=await independentOracle(url,sample)}catch(e){return {...out,verdict:'oracle_inconclusive',errorClass:String(e.name||'Error').slice(0,60)}}
  return {...out,verdict:transport.playable&&out.oracle.fullDecode.frames>0&&out.oracle.fullDecode.audioBytes>0?(out.boundedIndex?.decoded?.outcome==='decoded'?'bounded_index_decoded':'full_media_decoded_prefix_insufficient'):'not_proven'};
 }catch(e){return {...out,verdict:'transport_or_sample_error',errorClass:String(e.name||'Error').slice(0,60)}}
}
(async()=>{
 const results=await Promise.all(Object.entries(urls).map(([name,url])=>inspect(name,url)));
 console.log(JSON.stringify({scope:'official_public_test_media_only',source:'W3C HTML test media / Blender',results,decodedSamples:results.filter(x=>x.verdict==='decoded_sample').length,fullMediaOracle:results.filter(x=>['bounded_index_decoded','full_media_decoded_prefix_insufficient'].includes(x.verdict)).length,boundedIndexDecoded:results.filter(x=>x.verdict==='bounded_index_decoded').length,providerRepairs:0,nativePlayback:false,publicationAuthority:false}));
 if(results.some(x=>!['decoded_sample','bounded_index_decoded'].includes(x.verdict)))process.exitCode=1;
})().catch(e=>{console.error(String(e.name));process.exitCode=1});
