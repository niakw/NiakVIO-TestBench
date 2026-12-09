#!/usr/bin/env python3
"""Independent old/red vs new/green bounded large-script source-pinned replay.

Only synthetic player responses are used; no media or playback is claimed.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert len(sys.argv) == 3, "usage: test.py old-generator.py new-generator.py"

def module(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    assert spec and spec.loader
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    return target

old = module("old_large_script_brain", sys.argv[1])
new = module("new_large_script_brain", sys.argv[2])
parent = ('module.exports={getStreams:async function(){return '
          '[{name:"Fixture",url:"https://player.example/watch/fixture",isDirect:false}]}};')
options = {
    "provider_name": "Source-Pinned Range Oracle",
    "base_url": "https://provider.example",
    "types": ["movie"],
    "search_paths": [],
    "direct_paths": [],
    "request_recipes": [],
    "document_request_mining": True,
    "scripted_request_mining": True,
    "max_pages": 8,
    "max_embeds": 6,
    "max_depth": 4,
    "timeout_ms": 2000,
    "new_strategy_id": "player_response_continuation_v1",
}
runner = r"""
const fs=require('fs'),vm=require('vm');
const source=fs.readFileSync(process.argv[2],'utf8'),mode=process.env.RANGE_CASE||'valid';
const calls=[],causal={};
function response(url,type,body,status=200,extra={}){
  const headers={get:k=>{k=String(k||'').toLowerCase();return k==='content-type'?type:(extra[k]||null)},getSetCookie:()=>[]};
  return {ok:status>=200&&status<300,url,status,headers,
    text:async()=>String(body),json:async()=>JSON.parse(String(body)),
    clone(){return response(url,type,body,status,extra)}};
}
const sandbox={module:{exports:{}},exports:{},URL,URLSearchParams,AbortController,setTimeout,clearTimeout,
  __nuvioBrainCausalEvent:k=>{causal[k]=(causal[k]||0)+1;return true;},
  fetch:async(input,init={})=>{
    const url=String(input),range=(init.headers||{}).Range||'',method=init.method||'GET';
    calls.push({url,range,method,redirect:init.redirect||'follow'});
    if(url.includes('api.themoviedb.org'))return response(url,'application/json',
      '{"title":"Synthetic Movie","original_title":"Synthetic Movie","release_date":"2020-02-02"}');
    if(url==='https://player.example/watch/fixture')
      return response(url,'text/html','<html><script src="/assets/big.js"></script></html>');
    if(url==='https://player.example/assets/big.js'){
      if(!range&&(mode==='unknown-length'||mode==='ignored-unknown-length'))return response(url,'application/javascript',code.padEnd(131200,';'),200);
      if(!range)return response(url,'application/javascript','',200,{'content-length':'262144'});
      const code='const e={get:function(){}};e.get("/api/range-unique");e.get("/login");e.get("https://evil.example/api/unsafe");'+(mode==='utf8-mismatch'?'/*é*/':'');
      const size=Buffer.byteLength(code),end=(mode==='utf8-mismatch'?code.length:size)-1;
      if(mode==='short-body')return response(url,'application/javascript',code,206,{'content-range':'bytes 0-'+(end+5)+'/262144','content-length':String(end+6)});
      if(mode==='declared-length-mismatch')return response(url,'application/javascript',code,206,{'content-range':'bytes 0-'+end+'/262144','content-length':String(end)});
      if(mode==='utf8-mismatch')return response(url,'application/javascript',code,206,{'content-range':'bytes 0-'+end+'/262144','content-length':String(end+1)});
      if(mode==='ignored'||mode==='ignored-unknown-length')return response(url,'application/javascript',code,200,{'content-length':String(size)});
      if(mode==='invalid')return response(url,'application/javascript',code,206,{'content-range':'bytes 1-'+size+'/262144','content-length':String(size)});
      if(mode==='redirect')return response('https://evil.example/assets/big.js','application/javascript',code,206,{'content-range':'bytes 0-'+end+'/262144','content-length':String(size)});
      return response(url,'application/javascript',code,206,{'content-range':'bytes 0-'+end+'/262144','content-length':String(size)});
    }
    if(url==='https://player.example/api/range-unique')
      return response(url,'application/json','{"source":"https://cdn.example/opaque/media"}');
    if(url.startsWith('https://evil.example')||url.endsWith('/login'))throw Error('unsafe target');
    return response(url,'text/plain','missing',404);
  }};
sandbox.globalThis=sandbox;
vm.runInNewContext(source,sandbox,{timeout:5000});
sandbox.module.exports.getStreams({tmdbId:'11',mediaType:'movie',title:'Synthetic Movie',year:2020})
  .then(rows=>process.stdout.write(JSON.stringify({calls,causal,count:rows.length})))
  .catch(e=>{console.error(e.stack||e);process.exit(1)});
"""
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    runner_path = root / "run.cjs"
    runner_path.write_text(runner, encoding="utf-8")
    outputs = {}
    for family, generator in (("old", old), ("new", new)):
        compiled = generator.apply(parent, options)
        assert "/api/range-unique" not in compiled, "Synthetic endpoint leaked into source"
        module_path = root / (family + ".cjs")
        module_path.write_text(compiled, encoding="utf-8")
        for mode in ("valid", "unknown-length", "ignored", "ignored-unknown-length", "invalid", "redirect", "short-body", "declared-length-mismatch", "utf8-mismatch"):
            done = subprocess.run(
                ["node", str(runner_path), str(module_path)], cwd=root,
                capture_output=True, text=True, timeout=35,
                env={**os.environ, "RANGE_CASE": mode},
            )
            assert done.returncode == 0, (family, mode, done.stderr, done.stdout)
            outputs[(family, mode)] = json.loads(done.stdout)

endpoint = "https://player.example/api/range-unique"
assert not any(c["url"] == endpoint for c in outputs[("old", "valid")]["calls"])
assert not any(c["range"] for c in outputs[("old", "valid")]["calls"])
valid = outputs[("new", "valid")]
unknown = outputs[("new", "unknown-length")]
assert any(c["url"] == "https://player.example/api/range-unique" and c["method"] == "GET" for c in unknown["calls"]), unknown
assert any(c["url"] == "https://player.example/assets/big.js" and c["range"] == "bytes=0-131071" for c in unknown["calls"]), unknown
assert not any(c["url"] == "https://player.example/api/range-unique" for c in outputs[("old", "unknown-length")]["calls"])
assert len([c for c in valid["calls"] if c["url"] == endpoint
            and c["method"] == "GET" and c["redirect"] == "manual"]) == 1, valid
assert any(c["url"] == "https://player.example/assets/big.js"
           and c["range"] == "bytes=0-131071" and c["redirect"] == "manual"
           for c in valid["calls"]), valid
assert valid["causal"].get("continuation_external_code_accepted", 0) >= 1, valid
for mode in ("ignored", "ignored-unknown-length", "invalid", "redirect", "short-body", "declared-length-mismatch", "utf8-mismatch"):
    evidence = outputs[("new", mode)]
    assert not any(c["url"] == endpoint or c["url"].endswith("/login")
                   or "evil.example" in c["url"] for c in evidence["calls"]), (mode, evidence)
    assert evidence["causal"].get("continuation_external_length_rejected", 0) >= 1, (mode, evidence)

print("FIELD_TESTBENCH_BOUNDED_LARGE_SCRIPT old_static_requests=0 "
      "new_static_requests=2 invalid_responses_blocked=7 "
      "source_pinned=true remote_javascript_executed=false "
      "provider_mutations=0 native_playback_verified=0")
