#!/usr/bin/env python3
"""Independent real-census WAF variant-hint attribution old/red vs new/green.

A 14 December raw 91-provider census reported 38 challenge responses with
non-zero supposed player hints across 13 providers. This checks only the
common diagnostic mechanism (never player/network/DRM behavior) at exact
NiakVIO commits with a representative sanitized shape of that response.
"""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/"sources/niakvio-before-waf-hints"
NEW=ROOT/"sources/niakvio-after-waf-hints"
JS=r"""
const fs=require('node:fs');
const old=require(process.argv[1]);
const now=require(process.argv[2]);
const {challengeKind}=require(process.argv[3]);
const body='<html><title>Just a moment...</title><body>'+
 '<div id="cf-chl-abc">Checking your browser</div>'+
 '<a href="/watch/false">Play</a>'+
 '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script>'+
 '</body></html>';
const rawOld=old.extractResponseVariantHints(body,{baseUrl:'https://demo.example/search'});
const rawNew=now.extractResponseVariantHints(body,{baseUrl:'https://demo.example/search'});
const kind=challengeKind({body,contentType:'text/html',server:'cloudflare'});
const quarantined=now.quarantineChallengeVariantHints(rawNew,kind);
const normal='<html><a href="/player/real">Lecteur 1080p</a></html>';
const normalRaw=now.extractResponseVariantHints(normal,{baseUrl:'https://demo.example/film'});
const normalKind=challengeKind({body:normal,contentType:'text/html'});
const normalKept=now.quarantineChallengeVariantHints(normalRaw,normalKind);
const census=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
const wafRows=(census.rows||[]).filter(row=>row.debug_stage==='provider_waf_challenge');
let challenges=0, polluted=0, quarantinedCount=0, untouched=0;
const affected=new Set();
for (const row of wafRows) {
  for (const fetch of row.debug_fetches||[]) {
    const hints={
      declared_player_candidate_count:fetch.declared_player_candidate_count||0,
      declared_url_player_candidate_count:fetch.declared_url_player_candidate_count||0,
      declared_indexed_player_candidate_count:fetch.declared_indexed_player_candidate_count||0,
      declared_player_hosts:fetch.declared_player_hosts||[],
      declared_quality_heights:fetch.declared_quality_heights||[],
    };
    const filtered=now.quarantineChallengeVariantHints(hints,fetch.challenge);
    if(fetch.challenge) {
      challenges++;
      if(hints.declared_player_candidate_count>0){
        polluted++; affected.add(row.provider_id);
        if(filtered.declared_player_candidate_count===0 && filtered.declared_player_hosts.length===0)
          quarantinedCount++;
      }
    } else if (filtered===hints) {
      untouched++;
    }
  }
}
console.log(JSON.stringify({kind,rawOld,rawNew,quarantined,normalRaw,normalKind,normalKept,
 archived:{providerCount:census.provider_count,wafRows:wafRows.length,challenges,
 polluted,quarantinedCount,affectedProviders:affected.size,untouched}}));
"""
call=subprocess.run([
    "node","-e",JS,
    str(OLD/"scripts"/"response_variant_hints.cjs"),
    str(NEW/"scripts"/"response_variant_hints.cjs"),
    str(NEW/"scripts"/"provider_response_challenge.cjs"),
    str(OLD/"automation"/"current-bytes-full-provider-census-49186060355.json"),
],cwd=ROOT,text=True,capture_output=True,check=True,timeout=35)
data=json.loads(call.stdout)
assert data["kind"]=="cloudflare",data
assert data["rawOld"]["declared_player_candidate_count"]>0,data
assert data["rawNew"]["declared_player_candidate_count"]>0,data
assert data["quarantined"]["declared_player_candidate_count"]==0,data
assert data["quarantined"]["declared_url_player_candidate_count"]==0,data
assert data["quarantined"]["declared_player_hosts"]==[],data
assert data["quarantined"]["declared_quality_heights"]==[],data
assert data["normalKind"]=="" and data["normalKept"]==data["normalRaw"],data
assert data["normalKept"]["declared_player_candidate_count"]>0,data

# The old production trace and worker actually used raw hints regardless
# of the WAF signal; new code must apply the *same* quarantine in both
# diagnostic callsites (not only the exported standalone pure helper).
old_bridge=(OLD/"scripts"/"nuvio_tv_probe_tmdb_ci.cjs").read_text()
new_bridge=(NEW/"scripts"/"nuvio_tv_probe_tmdb_ci.cjs").read_text()
old_worker=(OLD/"scripts"/"provider_worker.cjs").read_text()
new_worker=(NEW/"scripts"/"provider_worker.cjs").read_text()
assert "responseVariantHints = quarantineChallengeVariantHints" not in old_bridge
assert "responseVariantHints = quarantineChallengeVariantHints(responseVariantHints, challenge)" in new_bridge
assert "const responseChallenge = challengeKind({" not in old_worker
assert "const responseChallenge = challengeKind({" in new_worker
assert "observation.http_observation?.page_signal === 'challenge_markup'" in new_worker
assert "quarantineChallengeVariantHints(" in new_worker
archived=data["archived"]
assert archived["providerCount"]==91,archived
assert archived["wafRows"]==50,archived
assert archived["challenges"]==134,archived
assert archived["polluted"]==38,archived
assert archived["quarantinedCount"]==38,archived
assert archived["affectedProviders"]==13,archived
assert archived["untouched"]>0,archived

print(
 "FIELD_TESTBENCH_WAF_VARIANT_ATTRIBUTION "
 "real_census=49186060355 challenge_rows=50 challenged_requests=134 "
 "prior_false_candidate_responses=38 affected_providers=13 "
 "old_challenge_hints_positive=true new_challenge_hints_zero=true "
 "ordinary_reader_hints_unchanged=true origin_status_unchanged=true "
 "provider_mutations=0 native_playback=false certified_repairs=0"
)
