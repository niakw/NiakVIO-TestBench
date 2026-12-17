#!/usr/bin/env node
'use strict';
// Single real Corsflix witness. Never log response bodies, player URLs,
// signed media URLs, cookies, headers or returned stream objects.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');

const root=path.resolve(process.argv[2]||'sources/niakvio');
const manifest=JSON.parse(fs.readFileSync(path.join(root,'manifest.json'),'utf8'));
const entry=manifest.scrapers.find(x=>String(x.id).toLowerCase()==='corsflix');
assert(entry&&entry.enabled===true,'current Corsflix is not enabled');
const published=path.resolve(root,entry.filename);
assert(published.startsWith(path.join(root,'providers')+path.sep),'published provider must be inside providers');
assert(fs.existsSync(published),'published current JS is absent');

const movie={tmdbId:'969681',id:'969681',mediaType:'movie',type:'movie',category:'movie',title:'Spider-Man: Brand New Day',year:2026};
const context={locale:'en-US',platform:'android',maxSettingsProfiles:1,providerDeadlineAtMs:Date.now()+90000,
 // The native Core supplies TMDB metadata. Without this worker bridge the
 // published JS silently loses the movie title and only probes an empty slug.
 fixtureMetadata:{title:movie.title,original_title:movie.title,year:movie.year,id:Number(movie.tmdbId)},
 networkLimits:{maxFetches:30,maxResponseBytes:1048576,maxTotalResponseBytes:4194304,maxDistinctHosts:20,maxRedirects:5}};
const targets=[
 ['user-no-slug','https://corsflix.net/movies/969681'],
 ['published-gd-no-slug','https://corsflix.gd/movies/969681'],
 ['published-gd-slug','https://corsflix.gd/movies/969681-spider-man-brand-new-day'],
 ['published-watch-slug','https://watch.corsflix.net/movies/969681-spider-man-brand-new-day'],
 ['observed-watch-no-slug','https://watch.corsflix.net/movies/969681'],
];

async function probe(label,url){
 const maxBodyBytes=6*1024*1024;
 try{
  const result=await fetch(url,{redirect:'manual',credentials:'omit',
   headers:{'Accept':'text/html','User-Agent':'NiakVIO-Provider-Route-Test/1.0'},
   signal:AbortSignal.timeout(10000)});
  const size=Number(result.headers.get('content-length')||0);
  const redirect=result.headers.get('location');
  if(size>maxBodyBytes){await result.body?.cancel();return {label,status:result.status,contentLength:size,oversize:true};}
  const reader=result.body?.getReader(),blocks=[];let total=0;
  if(reader){
   try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;
    if(total>maxBodyBytes)break;blocks.push(Buffer.from(value));}}
   finally{await reader.cancel().catch(()=>{});}
  }
  const complete=total<=maxBodyBytes;
  const doc=complete?Buffer.concat(blocks).toString('utf8'):'';
  const labels=[...doc.matchAll(/\bServer\s+(\d{1,2})\b/gi)].map(m=>Number(m[1]));
  return {label,status:result.status,contentType:(result.headers.get('content-type')||'').slice(0,80),
   redirectedToHost:redirect?new URL(redirect,url).hostname:null,
   bodyBytes:total,bodyTruncated:!complete,
   movieIdVisible:doc.includes('969681'),
   server16Visible:/\bServer\s*16\b/i.test(doc),
   filmTitleVisible:/Spider[ -]?Man.{0,30}Brand New Day/i.test(doc),
   html:/<html|<!doctype html/i.test(doc.slice(0,10000)),
   hasHydration:/__NEXT_DATA__|self\.__next_f|_next\/static/.test(doc),
   challenge:/captcha|checking your browser|just a moment|verify you are human|attention required/i.test(doc.slice(0,30000)),
   serverLabelsVisible:[...new Set(labels)].sort((a,b)=>a-b).slice(0,40)};
 }catch(e){return {label,networkError:String(e.cause?.code||e.code||e.name||'unclassified').slice(0,60)}}
}

function runWorker(providerFile=published){
 context.providerDeadlineAtMs=Date.now()+90000;
 const execution=spawnSync(process.execPath,[path.join(root,'scripts/provider_worker.cjs'),providerFile,
  JSON.stringify(movie),JSON.stringify(context)],{cwd:root,encoding:'utf8',timeout:110000,maxBuffer:6*1024*1024});
 const marker=(execution.stdout||'').split(/\r?\n/).find(x=>x.startsWith('NUVIO_HEALTH_RESULT='));
 if(!marker)return {protocolResult:false,exit:execution.status,
   signal:execution.signal,timeout:execution.error?.code==='ETIMEDOUT',stderrPresent:!!execution.stderr};
 let result;
 try{result=JSON.parse(marker.slice('NUVIO_HEALTH_RESULT='.length))}catch{return {protocolResult:false,jsonInvalid:true};}
 const observations=(result.network_observations||[]).filter(x=>x&&x.infrastructure!==true);
 const summary=observations.map(x=>({
  stage:String(x.stage||'').slice(0,40),host:String(x.host||'').slice(0,100),
  pathPattern:String(x.path_pattern||'').slice(0,150),durationMs:Number(x.duration_ms||0),
  functions:(x.provider_function_names||[]).slice(0,4).map(String),
  pageSignal:String(x.http_observation?.page_signal||'').slice(0,60),status:Number.isInteger(x.status)?x.status:null,
  ok:x.ok===true,synthetic:x.synthetic_fixture_fallback===true,
  kind:String(x.response_structure?.kind||'').slice(0,30),
  playerSource:x.response_structure?.player_markup?.rows?.length>0,
  declaredPlayers:Number(x.declared_player_candidate_count||0),
  playerMarkupShapes:(x.response_structure?.player_markup?.rows||[]).slice(0,8).map(row=>({
    tag:String(row.tag||'').slice(0,20),count:Number(row.count||0),
    kinds:row.value_kinds||{},distinct:Number(row.distinct_values||0)
  })),
  errorCode:String(x.error_code||'').slice(0,60)
 })).slice(0,40);
 return {protocolResult:true,ok:result.ok===true,
  errorCode:String(result.error_details?.code||'').slice(0,80),
  tmdbFixtureCacheSeeded:result.environment_context?.tmdb_fixture_cache_seeded===true,
  rawStreamCount:Number(result.raw_stream_count||0),
  streamCount:Number(result.stream_count||0),
  observationsCount:observations.length,
  networkDiagnostics:result.network_diagnostics??null,
  invocationDiagnostics:(result.invocation_diagnostics||[]).slice(0,8).map(x=>({
    name:String(x.name||''),mode:String(x.inferred_mode||''),
    result:String(x.result||''),observations:Number(x.provider_observations||0),
    streams:Number(x.stream_count||0),errorCode:String(x.error?.code||'')
  })),
  steps:summary};
}

function routeSandbox(slugless){
 // An isolated manual oracle, NEVER a production mutation or Brain repair.
 // Only replace the provider model object. The generated runtime remains exact.
 const source=fs.readFileSync(published,'utf8');
 const startMarker='const NIAKVIO_PROVIDER_MODEL = Object.freeze(';
 const endMarker='); /* CLOSEFIX:PROVIDER.CORSFLIX.CONFIG.V1 */';
 const start=source.indexOf(startMarker);
 const end=source.indexOf(endMarker,start+startMarker.length);
 assert(start>=0&&end>start,'exact model config boundaries unavailable');
 const model=JSON.parse(source.slice(start+startMarker.length,end));
 assert.equal(model.providerId,'corsflix');
 assert.equal(model.domainSubstitutions['watch.corsflix.net'],'corsflix.gd');
 model.domainSubstitutions={};
 model.knownSite='https://watch.corsflix.net';
 model.officialSite='https://watch.corsflix.net';
 model.origins=['https://watch.corsflix.net'];
 if(slugless){
  assert(model.routes.some(x=>x==='/movies/{tmdbId}-{slug}'));
  model.routes=['/movies/{tmdbId}',...model.routes];
 }
 const output=source.slice(0,start)+startMarker+JSON.stringify(model)+source.slice(end);
 const sandboxPath=path.join(root,'providers',slugless?'corsflix--sandbox-id-route.js':'corsflix--sandbox-watch-origin.js');
 assert(!fs.existsSync(sandboxPath),'sandbox path must not exist');
 try{
  fs.writeFileSync(sandboxPath,output,{flag:'wx'});
  return runWorker(sandboxPath);
 }finally{
  try{fs.unlinkSync(sandboxPath)}catch(_){}
 }
}

(async()=>{
 const sites=[];
 for(const [label,url] of targets)sites.push(await probe(label,url));
 const source=spawnSync('git',['-C',root,'rev-parse','HEAD'],{encoding:'utf8',timeout:3000});
 const report={provider:'corsflix',movieTmdbId:'969681',selectedUiServer:16,
  server16SelectionAttempted:false,
  sourceRevision:source.status===0?source.stdout.trim():null,
  publishedProviderVersion:entry.version,
  routeChecks:sites,worker:runWorker(),
  manualSandboxOracles:{watchSlug:routeSandbox(false),watchId:routeSandbox(true)},
  brainGenerated:false,nativePlayback:false,publicationAuthority:false};
 assert.equal(report.worker.tmdbFixtureCacheSeeded,true,'Core must receive exact source-pinned TMDB fixture metadata');
 console.log(JSON.stringify(report));
})().catch(err=>{console.error('corsflix-diagnostic-failed',err.name);process.exitCode=1;});
