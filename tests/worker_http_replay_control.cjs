'use strict';
// Independent, controlled HTTP capture/replay. Never used by production.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const { spawnSync } = require('node:child_process');
const HOST = 'fixture.example.test';
const ORIGIN = 'https://' + HOST;
const KEYS = ['content-type', 'referer', 'x-fixture-id'];
const LIMIT = 65536;
const headersOf = h => { const x = new Headers(h); return Object.fromEntries(KEYS.map(k => [k, x.get(k) || ''])); };
function makeReplay(tape) {
  let cursor = 0, misses = 0;
  const audit = () => ({consumed: cursor, expected: tape.length, misses});
  const fetch = async (input, init = {}) => {
    const u = new URL(String(input?.url || input));
    const key = { method: String(init.method || 'GET').toUpperCase(), route: u.pathname + u.search,
      headers: headersOf(init.headers), body: String(init.body ?? '') };
    const row = tape[cursor];
    if (u.origin !== ORIGIN || u.username || u.password || !row || JSON.stringify(key) !== JSON.stringify(row.request)) {
      misses++; throw new Error('REPLAY_REQUEST_MISMATCH');
    }
    cursor++;
    const response = new Response(row.body, {status: row.status, headers: row.headers});
    Object.defineProperty(response, 'url', {value: u.href});
    return response;
  };
  return {fetch, audit};
}
function installChild() {
  const tape = JSON.parse(fs.readFileSync(process.env.NIAKVIO_CONTROLLED_REPLAY_TAPE, 'utf8'));
  delete process.env.NIAKVIO_CONTROLLED_REPLAY_TAPE;
  const replay = makeReplay(tape);
  // Deterministic DNS seam for this isolated synthetic hostname only. The real
  // worker still calls its actual network guard. No real fetch is reachable.
  require('node:dns').promises.lookup = async hostname => {
    if (hostname !== HOST) throw new Error('REPLAY_DNS_MISMATCH');
    return [{address: '93.184.216.34', family: 4}];
  };
  globalThis.fetch = replay.fetch;
  const write = process.stdout.write.bind(process.stdout);
  process.on('exit', () => write('REPLAY_AUDIT=' + JSON.stringify(replay.audit()) + '\n'));
}
async function capture() {
  const spec = [
    {method:'GET',route:'/catalog?tmdb=123',headers:headersOf({'x-fixture-id':'123'}),body:''},
    {method:'POST',route:'/player',headers:headersOf({'content-type':'application/json','referer':ORIGIN+'/catalog?tmdb=123','x-fixture-id':'123'}),body:'{"id":"owned-123"}'}
  ];
  let serverHits = 0;
  const server = http.createServer(async (req,res) => {
    try {
      const chunks=[]; let size=0;
      for await (const chunk of req) { size += chunk.length; if(size > LIMIT) throw Error('fixture request too large'); chunks.push(chunk); }
      const actual={method:req.method,route:req.url,headers:headersOf(req.headers),body:Buffer.concat(chunks).toString('utf8')};
      assert.deepEqual(actual,spec[serverHits]);
      const body=serverHits++===0 ? '{"id":"owned-123"}' : JSON.stringify({source:{url:ORIGIN+'/owned.m3u8'}});
      res.writeHead(200,{'content-type':'application/json','content-length':Buffer.byteLength(body)}); res.end(body);
    } catch {res.writeHead(400);res.end('fixture request mismatch');}
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const tape=[];
  try {
    for (const request of spec) {
      const headers=Object.fromEntries(Object.entries(request.headers).filter(([,v])=>v));
      const response=await fetch('http://127.0.0.1:'+server.address().port+request.route,{method:request.method,headers,...(request.body?{body:request.body}:{})});
      assert.equal(response.status,200);
      const body=await response.text(); assert.ok(Buffer.byteLength(body)<=LIMIT);
      assert.equal(response.headers.has('set-cookie'),false);
      tape.push({request,status:response.status,headers:{'content-type':response.headers.get('content-type')},body});
    }
    assert.equal(serverHits,spec.length);
  } finally {server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
  return tape;
}
async function selfTest(tape) {
  for (let i=0;i<2;i++) {const r=makeReplay(tape);for(const row of tape){const q=row.request;const response=await r.fetch(ORIGIN+q.route,{method:q.method,headers:q.headers,body:q.body});assert.equal(await response.text(),row.body);}assert.deepEqual(r.audit(),{consumed:2,expected:2,misses:0});await assert.rejects(r.fetch(ORIGIN+'/extra'),/REPLAY_REQUEST_MISMATCH/);}
  for (const [url,init] of [[ORIGIN+'/catalog?tmdb=999',{headers:{'x-fixture-id':'123'}}],[ORIGIN+tape[0].request.route,{headers:{'x-fixture-id':'wrong'}}],['https://other.example.test/catalog?tmdb=123',{headers:{'x-fixture-id':'123'}}],[ORIGIN+tape[0].request.route,{method:'POST',headers:{'x-fixture-id':'123'}}]]) {const r=makeReplay(tape);await assert.rejects(r.fetch(url,init),/REPLAY_REQUEST_MISMATCH/);assert.deepEqual(r.audit(),{consumed:0,expected:2,misses:1});}
  const r=makeReplay(tape),q=tape[0].request;await r.fetch(ORIGIN+q.route,{method:q.method,headers:q.headers});const p=tape[1].request;await assert.rejects(r.fetch(ORIGIN+p.route,{method:p.method,headers:p.headers,body:'{"id":"wrong"}'}),/REPLAY_REQUEST_MISMATCH/);assert.deepEqual(r.audit(),{consumed:1,expected:2,misses:1});
}
function program(mode) {
  const header = mode==='wrong_header'?'wrong':'123';
  const body = mode==='wrong_body'?"'wrong'":'catalog.id';
  const selector = mode==='old'?'payload.sources?.[0]?.url':'payload.source?.url';
  return [
    'module.exports = { getStreams: async function(tmdbId, mediaType, season, episode) {',
    "const first = await fetch('"+ORIGIN+"/catalog?tmdb='+tmdbId,{headers:{'x-fixture-id':'"+header+"'}});",
    'const catalog=await first.json();',
    "const second=await fetch('"+ORIGIN+"/player',{method:'POST',headers:{'content-type':'application/json','referer':'"+ORIGIN+"/catalog?tmdb='+tmdbId,'x-fixture-id':'123'},body:JSON.stringify({id:"+body+"})});",
    'const payload=await second.json();',
    mode==='extra'?"await fetch('"+ORIGIN+"/extra');":'',
    'const url='+selector+"; return url?[{url,quality:'720p'}]:[];", '} };'
  ].join('\n');
}
function runWorker(worker,dir,tapePath,mode) {
  const file=path.join(dir,mode+'.cjs');fs.writeFileSync(file,program(mode));
  const fixture={tmdbId:123,mediaType:'movie',title:'Owned fixture',year:2026};
  const context={fixtureMetadata:fixture,platform:'android',locale:'en-US',maxSettingsProfiles:1,singleProfileZeroStreamPreflight:true,networkLimits:{maxFetches:5,maxDistinctHosts:1,maxResponseBytes:65536}};
  const env={PATH:process.env.PATH,HOME:dir,NIAKVIO_CONTROLLED_REPLAY_TAPE:tapePath};
  const proc=spawnSync(process.execPath,['--require',__filename,worker,file,JSON.stringify(fixture),JSON.stringify(context)],{env,encoding:'utf8',timeout:20000,maxBuffer:2*1024*1024});
  assert.equal(proc.status,0,proc.error?.message||proc.stderr);
  const parse=marker=>{const line=proc.stdout.split('\n').find(x=>x.startsWith(marker));assert.ok(line,marker+' missing');return JSON.parse(line.slice(marker.length));};
  const result=parse('NUVIO_HEALTH_RESULT=');const audit=parse('REPLAY_AUDIT=');
  return {mode,audit,count:result.stream_count,ok:result.ok,observations:(result.network_observations||[]).filter(x=>!x.infrastructure).length};
}
async function main(){
  const tape=await capture();await selfTest(tape);
  if(process.argv[2]==='--self-test'){console.log(JSON.stringify({loopbackCaptured:2,deterministicReplay:true,negativeControls:6,productionWorker:false,providerRepairs:0}));return;}
  assert.ok(process.argv[2],'usage: node worker_http_replay_control.cjs /path/to/scripts/provider_worker.cjs');
  const worker=path.resolve(process.argv[2]);const dir=fs.mkdtempSync(path.join(os.tmpdir(),'niakvio-controlled-replay-'));
  try{const tapePath=path.join(dir,'tape.json');fs.writeFileSync(tapePath,JSON.stringify(tape),{mode:0o600});const results=[];
    for(const mode of ['old','old','fixed','fixed','wrong_header','wrong_body','extra'])results.push(runWorker(worker,dir,tapePath,mode));
    for(const x of results.slice(0,4)){assert.deepEqual(x.audit,{consumed:2,expected:2,misses:0});assert.equal(x.count,x.mode==='old'?0:1);assert.equal(x.observations,2);}
    for(const x of results.slice(4)){assert.ok(x.audit.misses>0);assert.equal(x.count,0);}
    console.log(JSON.stringify({loopbackCaptured:2,deterministicReplay:true,productionWorker:true,results,providerRepairs:0,nativePlayback:false}));
  } finally {fs.rmSync(dir,{recursive:true,force:true});}
}
if(process.env.NIAKVIO_CONTROLLED_REPLAY_TAPE)installChild();else if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1;});
