#!/usr/bin/env python3
"""Real Brain-selected executable JS against a controlled same-origin script.

No real provider network, copyright media or native playback. Compiles/loads
actual generated module JS on the options selected by the real Node Brain.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources/causal-successor"
sys.path.insert(0, str(UPSTREAM / "scripts"))

# Run the pinned real Brain cross-wave lineage+planner+runtime-options test
# rather than inventing the chosen plan in this downstream integration gate.
selected = runpy.run_path(str(UPSTREAM / "tests/brain_cross_wave_causal_successor_test.py"))
options = selected["options"]
successor = selected["SUCCESSOR"]
assert options["new_strategy_id"] == successor

generator_path = UPSTREAM / "scripts/adaptive_runtime/runtime_recovery_generator.py"
spec = importlib.util.spec_from_file_location("real_brain_generator", generator_path)
assert spec and spec.loader
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)
parent = ('module.exports={getStreams:async function(){'
          'return [{name:"Controlled fixture",'
          'url:"https://player.example/watch/fixture",isDirect:false}];}};')
source = generator.apply(parent, options)
assert isinstance(source, str) and len(source) > 1024
assert "fixture-id" not in source, "static response values must be fetched, not pre-baked"
assert successor in source, "selected executable strategy must survive generation"

node_runner = r"""
const vm=require('vm'),fs=require('fs');
const source=fs.readFileSync(process.argv[2],'utf8'),calls=[];
function response(url,type,body,status=200){
 const headers={get:key=>key.toLowerCase()==='content-type'?type:null,getSetCookie:()=>[]};
 return {ok:status>=200&&status<300,status,url,headers,
  text:async()=>String(body),json:async()=>JSON.parse(String(body)),
  clone(){return response(url,type,body,status)}};
}
const sandbox={module:{exports:{}},exports:{},URL,URLSearchParams,
 AbortController,setTimeout,clearTimeout,
 fetch:async(input,init={})=>{
  const url=String(input),method=String(init.method||'GET'),
        body=String(init.body||'');
  calls.push({url,method,body,redirect:init.redirect,
              referer:(init.headers||{}).Referer||''});
  if(calls.length>150)throw Error('excessive fetch attempts');
  if(url.includes('api.themoviedb.org'))return response(url,'application/json',
   JSON.stringify({title:'Synthetic Movie',original_title:'Synthetic Movie',
                   release_date:'2020-02-02'}));
  if(url==='https://player.example/watch/fixture')return response(url,'text/html',
   '<html><script src="/assets/player.bundle.js"></script>'+
   '<script src="https://evil.example/evil.js"></script></html>');
  if(url==='https://player.example/assets/player.bundle.js')return response(
   url,'application/javascript',
   'const mediaRoute="/api/source";const e={post:function(){},get:function(){}};'+
   'e.post(mediaRoute,{file:"fixture-id",episode:1});'+
   'e.get("/login");e.post("/comment",{video:"fixture-id"});'+
   'fetch("https://evil.example/api/source");');
  if(url==='https://player.example/api/source'){
   if(method!=='POST'||body!=='{"file":"fixture-id","episode":1}')
    return response(url,'application/json','{"error":"wrong-contract"}',400);
   return response(url,'application/json',
    '{"source":"https://cdn.example/token/opaque"}');
  }
  if(url==='https://cdn.example/token/opaque')return response(url,
   'application/vnd.apple.mpegurl',
   '#EXTM3U\n#EXT-X-TARGETDURATION:6\n#EXTINF:6,\nseg.ts\n#EXT-X-ENDLIST\n');
  if(url.startsWith('https://evil.example')||url.includes('/login')||
     url.includes('/comment'))throw Error('forbidden endpoint '+url);
  return response(url,'text/html','<html>No fixture match</html>',404);
 }};
sandbox.globalThis=sandbox;
vm.runInNewContext(source,sandbox,{timeout:5000});
if(typeof sandbox.module.exports.getStreams!=='function')
 throw Error('generated module missing getStreams');
sandbox.module.exports.getStreams({tmdbId:'11',mediaType:'movie',
 title:'Synthetic Movie',year:2020})
 .then(rows=>process.stdout.write(JSON.stringify({rows,calls})))
 .catch(err=>{process.stderr.write(String(err.stack||err));process.exit(1)});
"""
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    module = root / "controlled-generated.cjs"
    runner = root / "controlled-runner.cjs"
    module.write_text(source, encoding="utf-8")
    runner.write_text(node_runner, encoding="utf-8")
    digest = hashlib.sha256(module.read_bytes()).hexdigest()
    compiled = subprocess.run(
        ["node", "--check", str(module)],
        capture_output=True, text=True, timeout=30,
    )
    assert compiled.returncode == 0, compiled.stderr
    executed = subprocess.run(
        ["node", str(runner), str(module)],
        capture_output=True, text=True, timeout=45,
    )
    assert executed.returncode == 0, (executed.stderr[:1200], executed.stdout[:1200])
    result = json.loads(executed.stdout)
    rows, calls = result["rows"], result["calls"]
    assert isinstance(rows, list) and len(rows) >= 1, (rows, calls)
    assert any(row.get("url") == "https://cdn.example/token/opaque"
               and row.get("isDirect") is True for row in rows), (rows, calls)
    assert sum(c["url"] == "https://player.example/assets/player.bundle.js"
               for c in calls) >= 1, calls
    assert any(c["url"] == "https://player.example/api/source"
               and c["method"] == "POST"
               and c["body"] == '{"file":"fixture-id","episode":1}'
               and c["redirect"] == "manual"
               and c["referer"] == "https://player.example/watch/fixture"
               for c in calls), calls
    assert not any(
        c["url"].startswith("https://evil.example")
        or "/login" in c["url"] or "/comment" in c["url"]
        for c in calls
    ), calls

print(
    "FIELD_TESTBENCH_CAUSAL_EXECUTABLE_CHILD "
    "source_pinned_brain_planned=true exact_plan_materialized=true "
    "javascript_compiled=true generator_module_executed=true "
    "same_origin_script_post=true controlled_media_extracted=true "
    "forbidden_endpoints_excluded=true provider_real_media=false "
    "native_playback=false production_repairs=0"
)
