'use strict';
// Independent transport oracle. Actual NiakVIO module, real loopback HTTP,
// generated (owned) media, and real FFmpeg decoding. No provider traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const { execFile, execFileSync } = require('node:child_process');
const { promisify } = require('node:util');
const run = promisify(execFile);
const probePath = process.argv[2];
const expected = process.argv[3];
assert.ok(probePath && ['old', 'fixed'].includes(expected), 'usage: test <actual probe module> <old|fixed>');
const { probeDirectMedia } = require(path.resolve(probePath));
const root = fs.mkdtempSync(path.join(os.tmpdir(), 'niak-hls-graph-'));
const prefix = ['-nostdin', '-v', 'error', '-y'];
const generated = (args) => execFileSync('ffmpeg', [...prefix, ...args], { cwd: root, timeout: 30000 });
const write = (name, value) => fs.writeFileSync(path.join(root, name), value);
const H = '#EXTM3U\n';
const stream = (uri, group) => '#EXT-X-STREAM-INF:BANDWIDTH=200000' + (group ? ',AUDIO="'+group+'"' : '')+'\n'+uri+'\n';
const audio = (group, uri, def='YES') => '#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="'+group+'",NAME="'+(uri || 'inband')+'",DEFAULT='+def+',AUTOSELECT=YES'+(uri ? ',URI="'+uri+'"' : '')+'\n';
let server;
async function main() {
  // Muxed real video/audio and an independent external audio track.
  generated(['-f','lavfi','-i','testsrc2=size=160x96:rate=10','-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
    '-t','2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-g','10','-sc_threshold','0','-c:a','aac',
    '-f','hls','-hls_time','1','-hls_list_size','0','-hls_segment_filename','good%02d.ts','good.m3u8']);
  generated(['-f','lavfi','-i','sine=frequency=880:sample_rate=48000','-t','2','-c:a','aac',
    '-f','hls','-hls_time','1','-hls_list_size','0','-hls_segment_filename','audio%02d.ts','audio.m3u8']);
  generated(['-f','lavfi','-i','testsrc2=size=160x96:rate=10','-t','2','-c:v','libx264','-threads','1','-g','10','-an',
    '-f','hls','-hls_segment_type','fmp4','-hls_time','1','-hls_list_size','0','-hls_segment_filename','frag%02d.m4s','fragmented.m3u8']);
  write('normal.m3u8', H + stream('good.m3u8'));
  write('fallback.m3u8', H + stream('missing.m3u8') + stream('good.m3u8'));
  write('group.m3u8', H + audio('unrelated','missing-audio.m3u8') + audio('right','audio.m3u8') + stream('good.m3u8','right'));
  write('alternate.m3u8', H + audio('right','missing-audio.m3u8') + audio('right','audio.m3u8','NO') + stream('good.m3u8','right'));
  write('missing-group.m3u8', H + audio('unrelated','audio.m3u8') + stream('good.m3u8','undefined-group'));
  write('inband.m3u8', H + audio('unrelated','missing-audio.m3u8') + audio('right',null) + stream('good.m3u8','right'));
  write('all-bad.m3u8', H + stream('bad1.m3u8') + stream('bad2.m3u8'));
  write('cap.m3u8', H + stream('bad1.m3u8') + stream('bad2.m3u8') + stream('bad3.m3u8') + stream('good.m3u8'));
  write('init-only.m3u8', H + '#EXT-X-VERSION:7\n#EXT-X-MAP:URI="init.mp4"\n#EXT-X-ENDLIST\n');
  write('bad-segment.m3u8', H + '#EXT-X-TARGETDURATION:1\n#EXTINF:1,\nhtml.ts\n#EXT-X-ENDLIST\n');
  write('html.ts','<html>not a media segment</html>');
  const requests = [];
  server = http.createServer((req,res) => {
    const name = new URL(req.url,'http://127.0.0.1').pathname.slice(1);
    requests.push(name);
    if (!/^[\w.-]+$/.test(name) || !fs.existsSync(path.join(root,name))) { res.writeHead(404); res.end(); return; }
    const body = fs.readFileSync(path.join(root,name));
    const type = name==='html.ts'?'text/html':name.endsWith('.m3u8')?'application/vnd.apple.mpegurl':name.endsWith('.ts')?'video/mp2t':'video/mp4';
    res.writeHead(200, {'Content-Type':type, 'Content-Length':body.length}); res.end(body);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const base = 'http://127.0.0.1:'+server.address().port+'/';
  const guardedFetch = (fetchImpl,url,opts) => {
    // The test seam permits only this owned local server, no redirects.
    assert.equal(new URL(url).origin,new URL(base).origin);
    return fetchImpl(url,{...opts,redirect:'error'});
  };
  const probe = async (name) => {
    requests.length=0;
    const result = await probeDirectMedia({url:base+name,headers:{}},{guardedFetch,fetchImpl:fetch,timeoutMs:4000});
    return {playable:result.playable,inconclusive:result.inconclusive,kind:result.kind,
      audio:result.hls_audio_playable ?? null,requests:[...requests]};
  };
  // Independent real decode: correct generated muxed video and real audio.
  const decoded = await run('ffmpeg',['-nostdin','-v','error','-xerror','-protocol_whitelist','http,tcp,crypto','-i',base+'good.m3u8',
    '-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-'],{timeout:20000});
  const frames = Math.max(0,...Array.from(decoded.stdout.matchAll(/^frame=\s*(\d+)/gm),x=>Number(x[1])));
  const pcm = await run('ffmpeg',['-nostdin','-v','error','-xerror','-protocol_whitelist','http,tcp,crypto','-i',base+'audio.m3u8',
    '-map','0:a:0','-f','s16le','pipe:1'],{timeout:20000,encoding:'buffer',maxBuffer:1024*1024});
  assert.equal(frames,20); assert.ok(pcm.stdout.length>=180000);
  const names=['normal','fallback','group','alternate','missing-group','inband','all-bad','cap','init-only','bad-segment','fragmented'];
  const results={}; for(const name of names) results[name]=await probe(name+'.m3u8');
  assert.equal(results.normal.playable,true);
  assert.equal(results['all-bad'].playable,false);
  assert.equal(results['bad-segment'].playable,false);
  assert.equal(results.fragmented.playable,true);
  if(expected==='old') {
    for(const name of ['fallback','group','alternate','inband']) assert.equal(results[name].playable,false,name);
    assert.equal(results['missing-group'].playable,true);
    assert.equal(results['init-only'].playable,true);
    assert.equal(results.cap.inconclusive,false);
  } else {
    for(const name of ['fallback','group','alternate','inband']) assert.equal(results[name].playable,true,name);
    assert.equal(results.group.audio,true);
    assert.equal(results.alternate.audio,true);
    assert.equal(results.inband.audio,null);
    assert.ok(!results.group.requests.includes('missing-audio.m3u8'));
    assert.ok(!results.inband.requests.includes('missing-audio.m3u8'));
    assert.ok(results.fallback.requests.includes('missing.m3u8') && results.fallback.requests.includes('good.m3u8'));
    assert.equal(results['missing-group'].playable,false);
    assert.equal(results['init-only'].playable,false);
    assert.ok(!results['init-only'].requests.includes('init.mp4'));
    assert.equal(results.cap.inconclusive,true);
    assert.ok(!results.cap.requests.includes('good.m3u8'));
    assert.ok(Object.values(results).every(r=>r.requests.length<=16));
  }
  console.log(JSON.stringify({scope:'generated_owned_loopback_media',expected,decodedVideoFrames:frames,decodedExternalAudioPcmBytes:pcm.stdout.length,
    cases:results,productionRepairs:0,nativeTvPlayback:false},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(async()=>{
  if(server) { server.closeAllConnections(); await new Promise(resolve=>server.close(resolve)); }
  fs.rmSync(root,{recursive:true,force:true});
});
