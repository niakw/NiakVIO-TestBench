#!/usr/bin/env python3
"""Independent source-pinned executed-child context test, no provider network.

Given identical generated+explored JS digest and parent authority, a later
unselected Deep round must not overwrite the executed child's plan or recipes.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

UPSTREAM = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(UPSTREAM / "scripts"))
import run_provider_brain_repair as brain

provider = "controlled-family-representative"
source_profile = "search_contract_inference_v1"
parent_sha = hashlib.sha256(b"controlled published parent").hexdigest()
child_bytes = b"// controlled generated and executed exploration child\n"
child_sha = hashlib.sha256(child_bytes).hexdigest()
original_recipe = {
    "route":"/search?q={query}", "role":"search", "method":"GET",
    "bodyKind":"none", "body":{}, "headerNames":[], "response":"html-or-text",
    "semanticType":"movie", "streamProof":False, "requiredBindings":[],
    "executable":True, "source":"current-observation",
    "origin":"https://controlled.example",
}
later_recipe = {**original_recipe, "route":"/wrong?q={query}"}
executed_plan = {
    "providerId":provider, "parentArtifactSha256":parent_sha,
    "action":"probe-targeted-repair", "allowedProfiles":[source_profile],
    "failureClass":"chain_terminal_gap", "experimentVariant":2,
    "experimentGeneration":3, "targetCategories":["movie"],
    "negativeMemoryMatches":1, "llmAdvisorApplied":False,
    "historicalStrategyProfile":"", "postExhaustionStrategyProfile":"",
}
network = {
    "deepestStage":"player", "successfulPlayerResponseCount":10,
    "playerScriptResourceCount":12,
    "playerScriptResourceLocations":["src_attribute"],
    "playerScriptResourceOrigins":["same_origin"],
    "externalScriptBootstrapRequestCount":0,
}
delta = {"successfulPlayerResponseDelta":10, "playerScriptResourceDelta":12}
history = [{
    "profile":source_profile, "parent_sha256":parent_sha,
    "round":1, "accepted":False, "explorationOnly":True,
    "identity_contradictions_before":0, "identity_contradictions_after":0,
    "network_execution":network, "network_execution_delta":delta,
    "source_generation_plan":executed_plan,
    "source_observed_request_recipes":[original_recipe],
}]
candidate = {
    "canonical_id":provider, "sha256":child_sha,
    "brain_cross_wave_exploration_parent":{"sandboxOnly":True},
    "brain_exploration_parent":{"round":1,"productionAccepted":False},
    "brain_exploration_history":history,
    # Round two mutated these values but its child was rejected. They are
    # not source authority for the already-executed round-one child.
    "brain_repair_plan":{**executed_plan,
        "parentArtifactSha256":child_sha, "experimentVariant":4,
        "experimentGeneration":8},
    "brain_observed_request_recipes":[later_recipe],
}
hint = {
    "profile":"external_player_script_request_bootstrap_v1",
    "failureClass":"media_extraction_gap",
    "reason":"player_html_has_unfetched_same_origin_script_resources",
    "sourceProfile":source_profile, "proofAuthority":False,
    "publicationAuthority":False, "deepestStage":"player",
    "playerResponseKinds":["html"], "playerScriptResourceOrigins":["same_origin"],
    "successfulPlayerResponseCount":10, "successfulPlayerResponseDelta":10,
    "playerScriptResourceCount":12, "playerScriptResourceDelta":12,
    "externalScriptBootstrapRequestCount":0,
}
diagnostics = [
    {"provider":provider,"round":1,"phase":"attempts","status":"generated",
     "profile":source_profile,"parentSha256":parent_sha,"repairSha256":child_sha},
    {"provider":provider,"round":1,"phase":"exploration_progress",
     "profile":source_profile,"repairSha256":child_sha},
]
captured = {provider:{"candidate":candidate,"bytes":child_bytes}}
matched = brain.attach_cross_wave_player_script_followups(
    captured, diagnostics, {provider:hint}, {},
)
assert matched == [provider], ("exact source child not bound", matched)
assert (
    hint.get("sourceParentSha256")==parent_sha
    and hint.get("sourceChildSha256")==child_sha
    and hint.get("sourceChildRound")==1
), "frozen_source_context_missing_or_drifted: child lineage"
assert (
    hint.get("sourceFailureClass") == "chain_terminal_gap"
    and hint.get("sourceExperimentVariant")==2
    and hint.get("sourceExperimentGeneration")==3
    and hint.get("sourceTargetCategories")==["movie"]
    and hint.get("sourceNegativeMemoryMatches")==1
    and hint.get("sourceObservedRequestRecipes")==[original_recipe]
), "frozen_source_context_missing_or_drifted: source plan or recipes"
assert captured[provider]["candidate"]["brain_cross_wave_exploration_parent"]["causalSuccessor"]["publicationAuthority"] is False
assert "wrong" not in json.dumps(hint)
print("FIELD_TESTBENCH_SOURCE_GENERATION_FROZEN "
      "executed_round=1 rejected_round=2 source_plan_exact=true "
      "source_recipes_exact=true parent_child_sha_exact=true "
      "publication=false native_playback=false production_repairs=0")
