#!/usr/bin/env python3
"""Independent old/red vs new/green on archived Corsflix reader-source evidence.

The actual 2026-12-13 Fast -> Learning handoff is loaded from the immutable
NiakVIO current-data commit, with 0 playback authority. No provider URLs
or signed media content are printed; scripts and runtime are not mutated.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "sources/brain-before-source-reader-fix"
NEW = ROOT / "sources/brain-after-source-reader-fix"


def module(root: Path, label: str):
    sys.path.insert(0, str(root / "scripts"))
    spec = importlib.util.spec_from_file_location(
        label, root / "scripts/run_brain_learning_queue.py"
    )
    assert spec and spec.loader
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    sys.path.pop(0)
    return obj


old = module(OLD, "old_brain_reader_source")
new = module(NEW, "new_brain_reader_source")
handoffs = json.loads(
    (NEW / "automation/provider-repair-learn-handoff-v1.json").read_text(
        encoding="utf-8"
    )
)
handoff = handoffs["providers"]["corsflix"]
assert handoff["lastRepairRunId"] == "49153541218"
assert handoff["preferredProfile"] == "external_player_script_request_bootstrap_v1"
assert handoff["sourceProviderArtifactSha256"] == handoff["preferredSourceParentSha256"]
assert handoff["preferredSourceChildSha256"] == (
    "dc98fa4ca84724bee380fe3a1d0212ca976217f5313a53d8862289a62d08d54f"
)
restored = {
    "status": "restored_sandbox_only",
    "parentSha256": handoff["sourceProviderArtifactSha256"],
    "childSha256": handoff["preferredSourceChildSha256"],
}
config = json.loads((NEW / "health-config.json").read_text(encoding="utf-8"))
state = {"fixtureCursor": {"movie": 5}}
old_choice = old.choose_fixture(config, state, "movie")
assert old_choice["tmdbId"] == "19995" and old_choice["title"] == "Avatar"
assert not hasattr(old, "exact_fast_source_fixture")
new_choice = new.exact_fast_source_fixture(config, handoff, "movie", restored)
assert new_choice["tmdbId"] == "157336" and new_choice["title"] == "Interstellar"
assert state["fixtureCursor"]["movie"] == 6  # source choice is non-mutating
assert new.exact_fast_source_fixture(
    config, handoff, "movie", {**restored, "childSha256": "0" * 64}
) is None
wrong = copy.deepcopy(handoff)
wrong["preferredSourceObservedRequestRecipes"] = [{
    "role": "detail", "method": "GET", "semanticType": "movie",
    "route": "/movies/157336-avatar", "streamProof": False,
    "executable": True,
}]
assert new.exact_fast_source_fixture(config, wrong, "movie", restored) is None

plan = {
    "providerId": "corsflix",
    "failureClass": "media_extraction_gap",
    "signature": "reader-script-src-unavailable",
    "action": "probe-targeted-repair",
    "allowedProfiles": ["external_player_script_request_bootstrap_v1"],
    "experimentGeneration": 1, "experimentVariant": 0,
}
report = {
    "attemptedProfiles": ["external_player_script_request_bootstrap_v1"],
    "report": {"rounds": [{
        "attempts": [{"profile": "external_player_script_request_bootstrap_v1",
                      "status": "generated", "brain_plan": plan}],
        "accepted": [], "exploration_progress": [],
        "rejected": [{
            "profile": "external_player_script_request_bootstrap_v1",
            "brain_plan": plan,
            "reason": "safety_gate:no_playable_proof",
            "network_execution": {
                "providerRequestCount": 54,
                "successfulProviderRequestCount": 53,
                "successfulPlayerResponseCount": 1,
                "playerExternalScriptTagsSeenCount": 9,
                "playerExternalScriptSrcMissingCount": 9,
                "playerExternalScriptCandidatesEmptyCount": 9,
                "playerExternalScriptSrcSeenCount": 0,
                "playerExternalScriptFetchAttemptedCount": 0,
            },
            "network_execution_delta": {
                "providerRequestDelta": 0,
                "successfulProviderRequestDelta": 2,
                "successfulPlayerResponseDelta": 0,
                "externalScriptBootstrapRequestDelta": 0,
            },
        }],
    }]},
}
old_entry = old.phase_experiment_entries(
    "corsflix", plan, report, {"status": "unresolved"}
)[0]
new_entry = new.phase_experiment_entries(
    "corsflix", plan, report, {"status": "unresolved"}
)[0]
assert old_entry["lastReason"] == "causal_capability_not_exercised"
assert new_entry["lastReason"] == "external_script_src_unavailable_at_executed_reader_frontier"
assert old_entry["failures"] == new_entry["failures"] == 0
assert old_entry["successes"] == new_entry["successes"] == 0
assert new_entry["networkExecutionSummary"]["playerExternalScriptFetchAttemptedCount"] == 0
assert new_entry["networkExecutionSummary"]["playerExternalScriptTagsSeenCount"] == 9
print(
    "FIELD_TESTBENCH_FAST_READER_SOURCE old_fixture=avatar new_fixture=interstellar "
    "exact_parent=true source_attested=true no_src=9 external_fetches=0 "
    "old_reason=generic new_reason=reader_source_unavailable "
    "production_mutations=0 native_playback=false certified_repairs=0"
)
