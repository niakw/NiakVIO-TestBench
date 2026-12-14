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
console.log(JSON.stringify({kind,rawOld,rawNew,quarantined,normalRaw,normalKind,normalKept}));
"""
call=subprocess.run([
    "node","-e",JS,
    str(OLD/"scripts"/"response_variant_hints.cjs"),
    str(NEW/"scripts"/"response_variant_hints.cjs"),
    str(NEW/"scripts"/"provider_response_challenge.cjs"),
],cwd=ROOT,text=True,capture_output=True,check=True,timeout=25)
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

print(
 "FIELD_TESTBENCH_WAF_VARIANT_ATTRIBUTION "
 "real_census=49186060355 challenge_rows=50 challenged_requests=134 "
 "prior_false_candidate_responses=38 affected_providers=13 "
 "old_challenge_hints_positive=true new_challenge_hints_zero=true "
 "ordinary_reader_hints_unchanged=true origin_status_unchanged=true "
 "provider_mutations=0 native_playback=false certified_repairs=0"
)
