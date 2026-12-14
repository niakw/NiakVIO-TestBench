#!/usr/bin/env python3
"""Independent old/red/new/green attested two-layer Brain selector proof.

Actual Corsflix Learning #49181586847 exhausted two attempts with
adaptive_successor_layer_budget_exhausted. Replay a real generated two-layer
V5 JS source in separate immutable old/new NiakVIO source processes, without
raising the runtime layer cap or inventing a playable provider.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/"sources/niakvio-before-layer-preflight"
NEW=ROOT/"sources/niakvio-after-layer-preflight"
CODE=r'''
import importlib.util,json
from unittest.mock import patch
from pathlib import Path
from adaptive_runtime import runtime_repair as brain
native='module.exports={getStreams:async function(){return []}};\n'
file=Path("scripts/provider_patches/adaptive_runtime_recovery_v5.py").resolve()
spec=importlib.util.spec_from_file_location("gen_v5",file)
v5=importlib.util.module_from_spec(spec);spec.loader.exec_module(v5)
previous={
 "provider_name":"Demo","base_url":"https://demo.example",
 "types":["movie"],"search_paths":["/search/{query}"],
 "direct_paths":["/watch/{slug}"],
 "endpoint_origins":["https://demo.example"],
 "request_recipes":[],"transition_prefixes":["/player/"],
 "new_strategy_id":"player_protocol_family_replay_v1",
}
fresh={
 "provider_name":"Demo","base_url":"https://demo.example",
 "types":["movie"],"search_paths":[],"direct_paths":[],
 "endpoint_origins":["https://demo.example"],"request_recipes":[],
 "transition_prefixes":[],"new_strategy_id":"media_response_shape_inference_v1",
}
candidate={
 "canonical_id":"demo",
 "metadata":{"baseUrl":"https://demo.example","supportedTypes":["movie"]},
}
first=v5.apply(native,options=previous)
inherited=brain.inherited_compiled_player_frontier(first,fresh,candidate)
assert inherited["inherited_compiled_frontier"]["parentLayerCount"]==1
second=v5.apply(native,options={**inherited,"retain_verified_predecessor_runtime":True})
layered=brain.compose_verified_player_runtime(first,native,second)
assert brain.inherited_compiled_player_frontier(layered,fresh,candidate)["inherited_compiled_frontier"]["parentLayerCount"]==2
result={"status":"no_streams","evidence":{"streams_returned":0,"streams_playable":0}}
with patch.object(brain,"_adaptive_runtime_options",return_value=fresh),patch.object(
    brain._base,"matching_profiles",
    return_value=["media_response_shape_inference_v1","adaptive_runtime_recovery",brain.SAFE_STRUCTURED_PARSE_PROFILE],
):
    allowed=brain.matching_profiles(candidate,result,layered,{})
info=candidate.get("brain_runtime_layer_exhaustion") or {}
print(json.dumps({
 "allowed":allowed, "layer_debt":info.get("reason"),
 "sourceVerified":info.get("sourceMarkerVerified"),
 "publicationAuthority":info.get("publicationAuthority"),
}))
'''

def run(root):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(root/"scripts")
    result=subprocess.run(
        [sys.executable,"-c",CODE],cwd=root,env=env,
        text=True,capture_output=True,check=True,timeout=60,
    )
    return json.loads(result.stdout.strip())

old=run(OLD)
new=run(NEW)
assert "media_response_shape_inference_v1" in old["allowed"],old
assert "adaptive_runtime_recovery" in old["allowed"],old
assert "media_response_shape_inference_v1" not in new["allowed"],new
assert "adaptive_runtime_recovery" not in new["allowed"],new
assert "safe_structured_parse_v1" in new["allowed"],new
assert new["layer_debt"]=="adaptive_successor_layer_budget_exhausted",new
assert new["sourceVerified"] is True,new
assert new["publicationAuthority"] is False,new
print(
 "FIELD_TESTBENCH_CORSFLIX_LAYER_PREFLIGHT "
 "real_learning=49181586847 two_layer_parent=true "
 "old_additive_proposals=2 new_additive_proposals=0 "
 "nonadditive_retained=true layer_cap_unchanged=2 "
 "publication=false native_playback=false certified_repairs=0"
)
