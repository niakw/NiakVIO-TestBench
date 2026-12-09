#!/usr/bin/env python3
"""Independent old/red new/green native response-prefix diagnostics.

Synthetic official NuvioTV-format log lines with fake secrets and URLs;
not proof that Papadustream/Zone-Streaming actually returned these bodies.
Only original Android TV runs can establish that later.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

assert len(sys.argv) == 5, "usage: replay.py <old-niakvio> <new-niakvio> <old-brain> <new-brain>"
old_source, new_source, old_brain, new_brain = map(
    lambda value: Path(value).resolve(), sys.argv[1:]
)
rows = {
    "papadustream": [
        "D/PluginRuntime( 100): Fetch result: 200 OK url=https://secret.example/episodes.js?token=PRIVATE bodyLen=300 bodyPreview=<!DOCTYPE html><html lang=\"fr\">PRIVATE",
    ],
    "zone-streaming": [
        "D/PluginRuntime( 101): Fetch result: 200 OK url=https://secret.example/search?token=PRIVATE bodyLen=250 bodyPreview={\"title\":\"PRIVATE\",\"items\":[]}",
        "D/PluginRuntime( 101): Fetch result: 403 Forbidden url=https://secret.example/player?token=PRIVATE bodyLen=0 bodyPreview=",
    ],
}


def sanitize(source, provider):
    process = subprocess.run(
        [sys.executable, str(source/"scripts/sanitize_native_plugin_console.py"),
         "--provider", provider, "--fixture", "health-tv-1396-s1e1", "--client", "tv"],
        input="\n".join(rows[provider])+"\n",
        capture_output=True, text=True, timeout=10,
    )
    assert process.returncode == 0, process.stderr
    wire = process.stdout
    for secret in ("secret.example", "PRIVATE", "https://", "token=", "<html", "bodyPreview", "bodyLen", "\"items\""):
        assert secret not in wire, (provider, secret)
    events = []
    for line in wire.splitlines():
        if not line.startswith("FIELD_NATIVE_RUNTIME_LOG_DIAGNOSTIC "):
            continue
        event = dict(field.split("=", 1) for field in line.split()[1:] if "=" in field)
        if event.get("phase") == "fetch_status":
            events.append(event)
    return events


native = {}
for provider in rows:
    before, after = sanitize(old_source, provider), sanitize(new_source, provider)
    assert len(before) == len(after) == len(rows[provider])
    assert all("resource_kind" not in row and "response_shape" not in row
               for row in before)
    assert all(row["owner"] == "client_runtime_unattributed" for row in after)
    assert all(row["provider_mutation_allowed"] == "false" for row in after)
    assert all(row["proof_authority"] == "false" for row in after)
    native[provider] = [{
        "httpClass": event["http_class"],
        "resourceKindHint": event["resource_kind"],
        "responseShapeHint": event["response_shape"],
    } for event in after]
assert native["papadustream"] == [{
    "httpClass": "2xx", "resourceKindHint": "episode_script",
    "responseShapeHint": "html_prefix",
}]
assert native["zone-streaming"] == [
    {"httpClass": "2xx", "resourceKindHint": "search_path_hint",
     "responseShapeHint": "json_object_prefix"},
    {"httpClass": "4xx", "resourceKindHint": "player_path_hint",
     "responseShapeHint": "empty_body"},
]

probe = r"""
import json,sys
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.routing import route_request
native=json.loads(sys.stdin.read())
out={}
for provider,pairs in native.items():
    row={
        "source":"official-android-tv-emulator", "client":"tv",
        "historicalOnly":True,"appSelected":True,"readerEvidenceComplete":True,
        "nativeExtractionZeroObserved":True,"nativeExtractionPositiveObserved":False,
        "quickJsPhases":["call","result"],"quickJsReturned":0,
        "quickJsErrors":[],"tvPromiseControl":"bridge_ok",
        "nativeRuntimeUnattributedPhases":["fetch_status"],
        "nativeRuntimeUnattributedHttpClasses":list(dict.fromkeys(
            item["httpClass"] for item in pairs)),
        "nativeRuntimeResponseHintPairs":pairs,
        "proofAuthority":False,"publicationAuthority":False,
        "nativePlaybackAuthority":False,"providerMutationAuthority":False,
    }
    decision=route_request(RepairRequest(
        provider_id=provider,status="PROOF REFRESH REQUIRED",
        failure_class="media_extraction_gap",
        allowed_mutations=["provider_patch","provider_bloc"],
        observations=[{"source":"official-android-tv-emulator","value":row}],
    ))
    out[provider]={
        "strategy":decision.strategy,"layer":decision.target_layer,
        "mode":decision.mode,"mutations":decision.allowed_mutations,
    }
print(json.dumps(out,sort_keys=True))
"""

def decide(brain):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(brain/"src")
    process=subprocess.run(
        [sys.executable,"-c",probe],cwd=brain,env=env,
        input=json.dumps(native),capture_output=True,text=True,timeout=30,
    )
    assert process.returncode==0,(process.stdout,process.stderr)
    return json.loads(process.stdout)

prior, newest = decide(old_brain), decide(new_brain)
expected = {
    "papadustream": "discriminate_native_2xx_zero_with_response_hints",
    "zone-streaming": "discriminate_native_mixed_zero_with_response_hints",
}
for provider, strategy in expected.items():
    assert prior[provider]["strategy"] != strategy, prior
    assert newest[provider]["strategy"] == strategy, newest
    assert newest[provider]["mutations"] == [], newest
    assert newest[provider]["layer"] == "unknown", newest
    assert newest[provider]["mode"] == "llm_diagnose", newest
print("FIELD_TESTBENCH_NATIVE_RESPONSE_HINTS old_native_status_only=true "
      "new_native_enum_classification=true source_pinned_brain_old_red_new_green=true "
      "providers=2 fake_http_events=3 raw_url_persisted=false mutations=0 "
      "actual_new_media_observed=false certified_repairs=0")
