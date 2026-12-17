'use strict';
// Actual NiakVIO worker + actual Brain generator on owned loopback fixtures.
// Only synthetic HTTP addresses/metadata are visible to the child; no real egress.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const http=require('node:http');
const {spawn,spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const ORIGIN='https://fixture.example.test';
const META='https://api.themoviedb.org';
const HOSTS=new Set(['fixture.example.test','api.themoviedb.org']);
const MAX=1024*1024, MAX_REQUESTS=48;
const sha=b=>createHash('sha256').update(b).digest('hex');
const fixtures=[
 {tmdbId:'123',mediaType:'movie',category:'movie',title:'Owned Test Film',year:2026},
 {tmdbId:'124',mediaType:'movie',category:'movie',title:'Owned Test Sibling',year:2026},
 {tmdbId:'125',mediaType:'movie',category:'movie',title:'Missing Test Film',year:2026},
 {tmdbId:'126',mediaType:'movie',category:'movie',title:'Same Title Negative',year:2026}
];
function requestKey(input,init){
 const u=new URL(typeof input==='string'?input:input?.url||String(input));
 if(!HOSTS.has(u.hostname)||u.protocol!=='https:'||u.port||u.username||u.password||u.hash)throw Error('CONTROLLED_HOST_DENIED');
 const h=new Headers(init.headers);
 if(h.has('authorization')||h.has('cookie')||h.has('proxy-authorization'))throw Error('CONTROLLED_SECRET_DENIED');
 const method=String(init.method||'GET').toUpperCase();
 const body=init.body??'';
 if(!['GET','HEAD','POST'].includes(method)||typeof body!=='string'||body.length>16384)throw Error('CONTROLLED_REQUEST_DENIED');
 return {url:u.href,method,headers:Object.fromEntries([...h.entries()].sort()),body};
}
function installChild(){
 const mode=process.env.NIAKVIO_OWNED_REPLAY_MODE;
 const port=Number(process.env.NIAKVIO_OWNED_REPLAY_PORT||0);
 const file=process.env.NIAKVIO_OWNED_REPLAY_TAPE;
 for(const k of ['NIAKVIO_OWNED_REPLAY_MODE','NIAKVIO_OWNED_REPLAY_PORT','NIAKVIO_OWNED_REPLAY_TAPE'])delete process.env[k];
 const tape=mode==='replay'?JSON.parse(fs.readFileSync(file,'utf8')):[];
 const native=globalThis.fetch.bind(globalThis);
 let cursor=0,misses=0;
 const reject=()=>{misses++;throw Error('CONTROLLED_REPLAY_MISMATCH')};
 require('node:dns').promises.lookup=async host=>{
  if(!HOSTS.has(host))return reject();
  return [{address:'93.184.216.34',family:4}];
 };
 globalThis.fetch=async(input,init={})=>{
  let key;try{key=requestKey(input,init)}catch(_){return reject()}
  if(cursor>=MAX_REQUESTS)return reject();
  let row;
  if(mode==='replay'){
   row=tape[cursor];
   if(!row||JSON.stringify(row.request)!==JSON.stringify(key))return reject();
  }else if(mode==='capture'){
   const u=new URL(key.url);
   const target='http://127.0.0.1:'+port+(u.origin===META?'/__meta':'')+u.pathname+u.search;
   const opts={method:key.method,headers:key.headers,redirect:'manual',signal:AbortSignal.timeout(3000)};
   if(key.body)opts.body=key.body;
   const response=await native(target,opts);
   const buf=Buffer.from(await response.arrayBuffer());
   if(buf.length>MAX||response.headers.has('set-cookie'))return reject();
   const headers=Object.fromEntries([...response.headers].filter(([k])=>['content-type','content-length','content-range','accept-ranges'].includes(k)));
   row={request:key,status:response.status,headers,body:buf.toString('base64')};
   tape.push(row);
  }else return reject();
  cursor++;
  const response=new Response(key.method==='HEAD'?null:Buffer.from(row.body,'base64'),{status:row.status,headers:row.headers});
  Object.defineProperty(response,'url',{value:key.url});
  return response;
 };
 const write=process.stdout.write.bind(process.stdout);
 process.on('exit',()=>write('OWNED_REPLAY='+JSON.stringify({cursor,misses,expected:tape.length,...(mode==='capture'?{tape}:{})})+'\n'));
}
function launch(cmd,args,opts={}){
 return new Promise((resolve,reject)=>{
  const p=spawn(cmd,args,{...opts,stdio:['pipe','pipe','pipe']});
  let out='',err='',done=false;
  const timer=setTimeout(()=>{if(!done)p.kill('SIGKILL')},45000);
  p.stdout.setEncoding('utf8');p.stderr.setEncoding('utf8');
  p.stdout.on('data',s=>{out+=s;if(out.length>8*MAX)p.kill('SIGKILL')});
  p.stderr.on('data',s=>{err+=s;if(err.length>MAX)p.kill('SIGKILL')});
  p.on('error',e=>{done=true;clearTimeout(timer);reject(e)});
  p.on('close',code=>{done=true;clearTimeout(timer);resolve({code,out,err})});
  p.stdin.on('error',()=>{});p.stdin.end(opts.input||'');
 });
}
async function runWorker(src,dir,program,fixture,mode,port,tape){
 const file=path.join(dir,'private-tape.json');if(mode==='replay')fs.writeFileSync(file,JSON.stringify(tape),{mode:0o600});
 const env={PATH:process.env.PATH,HOME:dir,NIAKVIO_OWNED_REPLAY_MODE:mode,NIAKVIO_OWNED_REPLAY_PORT:String(port),NIAKVIO_OWNED_REPLAY_TAPE:file};
 const context={fixtureMetadata:fixture,tmdbApiKey:'fixture-only',platform:'android',locale:'en-US',maxSettingsProfiles:1,singleProfileZeroStreamPreflight:true,
  networkLimits:{maxFetches:MAX_REQUESTS,maxDistinctHosts:2,maxResponseBytes:MAX,maxTotalResponseBytes:8*MAX}};
 const proc=await launch(process.execPath,['--require',__filename,path.join(src,'scripts/provider_worker.cjs'),program,JSON.stringify(fixture),JSON.stringify(context)],{env});
 assert.equal(proc.code,0,proc.err.slice(-1000));
 const parse=m=>{const line=proc.out.split('\n').find(x=>x.startsWith(m));assert.ok(line,m+' missing');return JSON.parse(line.slice(m.length))};
 return {worker:parse('NUVIO_HEALTH_RESULT='),audit:parse('OWNED_REPLAY=')};
}
function complete(x){return x.audit.misses===0&&x.audit.cursor===x.audit.expected}
function urls(x){return (x.worker.streams||[]).map(r=>r.url).sort()}
async function capture(src,dir,program,fixture,port){
 const x=await runWorker(src,dir,program,fixture,'capture',port);
 assert.ok(complete(x),'capture request denied');return x;
}
async function replay(src,dir,program,fixture,port,observed){
 const x=await runWorker(src,dir,program,fixture,'replay',port,observed.audit.tape);
 assert.ok(complete(x),'replay coverage mismatch: misses='+x.audit.misses);assert.deepEqual(urls(x),urls(observed));
 assert.equal(x.worker.stream_count,observed.worker.stream_count);return x;
}
// Install only inside the disposable owned lab. No repository provider, manifest
// or production memory is writable. Verify the fresh process before retaining it.
async function installOwnedCandidate(src,dir,parent,candidate,expectedDigest,fixture,port,observed){
 const installed=path.join(dir,'owned-installed.cjs');
 const pending=path.join(dir,'owned-installed.pending.cjs');
 const original=fs.readFileSync(parent),generated=fs.readFileSync(candidate);
 assert.equal(sha(generated),expectedDigest,'generated bytes changed');
 fs.writeFileSync(installed,original,{mode:0o600});
 const originalDigest=sha(fs.readFileSync(installed));
 assert.equal(originalDigest,sha(original));
 try{
  fs.writeFileSync(pending,generated,{mode:0o600,flag:'wx'});
  assert.equal(sha(fs.readFileSync(pending)),expectedDigest);
  fs.renameSync(pending,installed);
  assert.equal(sha(fs.readFileSync(installed)),expectedDigest);
  const witness=await replay(src,dir,installed,fixture,port,observed);
  assert.ok(witness.worker.stream_count>0,'installed candidate returned no streams');
  return {installed,originalDigest,candidateDigest:expectedDigest,verified:true};
 }catch(error){
  fs.rmSync(pending,{force:true});
  fs.writeFileSync(pending,original,{mode:0o600,flag:'wx'});
  fs.renameSync(pending,installed);
  assert.equal(sha(fs.readFileSync(installed)),originalDigest,'owned rollback failed');
  throw error;
 }
}
function makeMedia(dir,id,color,freq){
 const file=path.join(dir,id+'.mp4');
 const p=spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','lavfi','-i','color=c='+color+':s=160x96:r=10','-f','lavfi','-i','sine=frequency='+freq+':sample_rate=16000','-t','1','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','-threads','1',file],{encoding:'utf8',timeout:15000});
 assert.equal(p.status,0,p.stderr);const b=fs.readFileSync(file);assert.ok(b.length<MAX);return b;
}
// The catalogue is owned by this test, served only on 127.0.0.1. No arbitrary
// site or external media is consulted. Select one actually listed positive.
async function selectOwnedFixture(port, emptyHome=false){
 const base='http://127.0.0.1:'+port;
 for(const [route,source] of [[emptyHome?'/?empty=1':'/','home'],['/category/movie','category']]){
  const response=await fetch(base+route,{redirect:'error',signal:AbortSignal.timeout(3000)});
  assert.equal(response.status,200);
  const payload=await response.json();
  assert.ok(Array.isArray(payload.items)&&payload.items.length<=8);
  for(const item of payload.items){
   if(item.mediaType!=='movie')continue;
   const fixture=fixtures.find(f=>f.tmdbId===item.tmdbId&&f.mediaType===item.mediaType&&['123','124'].includes(f.tmdbId));
   if(fixture)return {fixture,source};
  }
 }
 throw Error('OWNED_CATALOGUE_NO_ELIGIBLE_MEDIA');
}
async function main(){
 const smoke=process.argv.includes('--smoke');
 const src=path.resolve(process.argv[2]||'');assert.ok(fs.existsSync(path.join(src,'scripts/provider_worker.cjs')));
 // Record the actual source for evidence; do not make a historical revision
 // a prerequisite for running the owned diagnostic against the current code.
 const revision=spawnSync('git',['-C',src,'rev-parse','HEAD'],{encoding:'utf8',timeout:5000});
 const sourceRevision=revision.status===0?revision.stdout.trim():null;
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'owned-brain-replay-'));
 let server;
 try{
  const media={'123':makeMedia(dir,'123','red',440),'124':makeMedia(dir,'124','blue',880),'999':makeMedia(dir,'999','green',660)};
  assert.notEqual(sha(media['123']),sha(media['124']));
  let httpHits=0;
  server=http.createServer((req,res)=>{
   httpHits++;
   const u=new URL(req.url,'http://127.0.0.1');
   const player=u.pathname.match(/^\/player\/(123|124|125|126)$/);
   const meta=u.pathname.match(/^\/__meta\/3\/movie\/(123|124|125|126)$/);
   const terminal=u.pathname.match(/^\/media\/(123|124|999)\.mp4$/);
   const send=(status,body,type='application/json')=>{res.writeHead(status,{'content-type':type,'content-length':Buffer.byteLength(body)});res.end(req.method==='HEAD'?undefined:body)};
   if(req.method!=='GET'&&req.method!=='HEAD')return send(404,'{}');
   if(u.pathname==='/'||u.pathname==='/category/movie'){
    const items=u.pathname==='/'&&u.searchParams.get('empty')==='1'?[]:[
     {tmdbId:'unavailable',mediaType:'tv'},
     ...fixtures.slice(0,2).map(f=>({tmdbId:f.tmdbId,mediaType:f.mediaType}))
    ];
    return send(200,JSON.stringify({items}));
   }
   if(player){
    const id=player[1],f=fixtures.find(x=>x.tmdbId===id);
    const wrong={title:id==='126'?f.title:'Unrelated Fixture',year:id==='126'?f.year:2024,tmdbId:'999',source:ORIGIN+'/media/999.mp4'};
    const correct={title:f.title,year:f.year,tmdbId:id,source:ORIGIN+'/media/'+id+'.mp4'};
    return send(200,JSON.stringify({results:(id==='125'||id==='126')?[wrong]:[wrong,correct]}));
   }
   if(meta){const f=fixtures.find(x=>x.tmdbId===meta[1]);return send(200,JSON.stringify({id:Number(f.tmdbId),title:f.title,original_title:f.title,release_date:'2026-01-01',alternative_titles:{titles:[]}}))}
   if(terminal)return send(200,media[terminal[1]],'video/mp4');
   return send(404,'{}');
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const port=server.address().port;
  const before=path.join(dir,'before.cjs'),parent=path.join(dir,'parent.cjs'),candidate=path.join(dir,'candidate.cjs');
  fs.writeFileSync(before,'module.exports={getStreams:async function(){return []}};\n');
  fs.writeFileSync(parent,'module.exports={getStreams:async function(tmdbId, mediaType){const id=typeof tmdbId==="object"?tmdbId.tmdbId:tmdbId;const response=await fetch("'+ORIGIN+'/player/"+id,{headers:{Accept:"application/json"}});const payload=await response.json();return Array.isArray(payload.sources)?payload.sources:[]}};\n');
  const home=await selectOwnedFixture(port),fallback=await selectOwnedFixture(port,true);
  assert.equal(home.source,'home');assert.equal(fallback.source,'category');
  assert.equal(home.fixture.tmdbId,fallback.fixture.tmdbId);
  const first=home.fixture,pre=await capture(src,dir,before,first,port),base=await capture(src,dir,parent,first,port);
  const selected=smoke?[first]:[first,...fixtures.filter(f=>f!==first)];

  assert.equal(base.worker.stream_count,0);assert.equal(base.audit.tape.length,1);assert.equal(pre.audit.tape.length,0);
  const gen=await launch('python3',[path.join(__dirname,'brain_worker_replay_generate.py'),src,parent,candidate],{input:JSON.stringify({before:pre.worker,baseline:base.worker}),env:{PATH:process.env.PATH,HOME:dir,PYTHONDONTWRITEBYTECODE:'1'}});
  assert.equal(gen.code,0,gen.err.slice(-4000));const plan=JSON.parse(gen.out.trim().split('\n').at(-1));
  assert.equal(plan.candidateSha256,sha(fs.readFileSync(candidate)));assert.equal(plan.parentSha256,sha(fs.readFileSync(parent)));
  console.error(JSON.stringify({checkpoint:'generated_candidate',profile:plan.profile,compiled:plan.compiled,plannerSelected:plan.plannerSelected}));
  const result=[];
  let installation=null,rollbackVerified=false;
  const decode=require(path.join(src,'scripts/media_sample_decode.cjs')).decodeVideoSample;
  for(const f of selected){
   const b=f===first?base:await capture(src,dir,parent,f,port);
   const c=await capture(src,dir,candidate,f,port);
   assert.equal(b.worker.stream_count,0);
   assert.deepEqual(c.audit.tape[0],b.audit.tape[0],'same input HTTP response must be byte-identical');
   const hits=httpHits;await replay(src,dir,parent,f,port,b);
   if(f===first){
    // Reuse the incomplete-tape negative as the rollback witness. It is
    // deliberately the same real candidate, not an artificial JS failure.
    await assert.rejects(
     installOwnedCandidate(src,dir,parent,candidate,plan.candidateSha256,f,port,b),
     /replay coverage mismatch: misses=[1-9]/
    );
    assert.equal(sha(fs.readFileSync(path.join(dir,'owned-installed.cjs'))),plan.parentSha256);
    rollbackVerified=true;
    installation=await installOwnedCandidate(src,dir,parent,candidate,plan.candidateSha256,f,port,c);
   }else{
    await replay(src,dir,candidate,f,port,c);
   }
   if(!smoke&&f===first){await replay(src,dir,parent,f,port,b);await replay(src,dir,installation.installed,f,port,c)}
   assert.equal(httpHits,hits,'replay must make no loopback or external request');
   const expected=['125','126'].includes(f.tmdbId)?[]:[ORIGIN+'/media/'+f.tmdbId+'.mp4'];
   assert.deepEqual(urls(c),expected);
   let frames=0,audioBytes=0;
   if(expected.length){
    const bytes=Buffer.from(await (await fetch('http://127.0.0.1:'+port+new URL(expected[0]).pathname)).arrayBuffer());
    assert.equal(sha(bytes),sha(media[f.tmdbId]));
    const decoded=await decode(bytes);assert.equal(decoded.outcome,'decoded');frames=decoded.framesDecoded;
    const pcm=spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-protocol_whitelist','pipe','-i','pipe:0','-map','0:a:0','-f','s16le','pipe:1'],{input:bytes,timeout:10000,maxBuffer:MAX});
    assert.equal(pcm.status,0);audioBytes=pcm.stdout.length;assert.ok(audioBytes>0);
   }
   result.push({fixture:f.tmdbId,baseline:b.worker.stream_count,candidate:c.worker.stream_count,sharedResponseEqual:true,baselineRequests:b.audit.tape.length,candidateRequests:c.audit.tape.length,frames,audioBytes});
   console.error(JSON.stringify({checkpoint:'fixture_complete',...result.at(-1)}));
  }
  assert.ok(installation&&installation.verified&&rollbackVerified);
  assert.equal(sha(fs.readFileSync(installation.installed)),plan.candidateSha256);
  console.log(JSON.stringify({profile:plan.profile,plannerSelected:true,generated:true,compiled:true,exactBytesReplayed:true,
    actualWorker:true,actualDecoder:true,independentAudio:true,results:result,missingTapeInconclusive:true,
    sourceRevision,mode:smoke?'diagnostic-smoke':'full-regression',fullRegression:!smoke,
    ownedInstallation:{applied:true,actualInstalledBytesVerified:installation.verified,freshWorkerReloaded:true,rollbackVerified,productionAuthority:false},
    catalogueDiscovery:{home:home.source,emptyHomeFallback:fallback.source,selectedCount:selected.length},
    scope:'owned_controlled_fixture_only',llmGenerated:false,nativePlayback:false,providerRepairs:0,publicationAuthority:false}));
 }finally{if(server){server.closeAllConnections();await new Promise(r=>server.close(r))}fs.rmSync(dir,{recursive:true,force:true})}
}
if(process.env.NIAKVIO_OWNED_REPLAY_MODE)installChild();else if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1});
