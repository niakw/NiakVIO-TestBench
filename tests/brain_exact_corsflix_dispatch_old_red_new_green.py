#!/usr/bin/env python3
"""Independent real Corsflix Fast #49153541218 old-red/new-green handoff witness.

Both executable source versions are pinned immutable Git revisions. The
sanitized test case and historical dispatch fingerprint come from the actual
Fast run and the persisted brain-learning/proposals dispatch ledger.
This demonstrates data/strategy scheduling only: zero playable media proven.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = "77c7dcfd039c1340d739461c7270e506b3da610000ded7ad9b0caf859d900afd"
CHILD = "dc98fa4ca84724bee380fe3a1d0212ca976217f5313a53d8862289a62d08d54f"
HISTORICAL = "cba095d64066be34df8b88f4a63b538c674c951374287b82102038c0ffa80813"
OLD_SHA = "8c8e943a6e2e1c3512a3ff68e8d77da5e4961dae"
NEW_SHA = "7012c1c3e5202148b6f7bc420571bc2f668d8952"

def load(path: Path, label: str):
    spec = importlib.util.spec_from_file_location(label, path)
    assert spec and spec.loader, path
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

old = load(ROOT / "sources/brain-dispatch-old/scripts/provider_learning_dispatch_gate.py", "brain_old")
new = load(ROOT / "sources/brain-dispatch-new/scripts/provider_learning_dispatch_gate.py", "brain_new")
# Parent/child are actual sanitized generated-and-explored bytes from the
# 13 December archived Fast output; no URLs, credentials or provider code.
evidence = {
    "processedProviders": ["corsflix"],
    "learningHandoffProviders": ["corsflix"],
    "learningPreferredHandoffs": {
        "corsflix": {
            "profile": "external_player_script_request_bootstrap_v1",
            "failureClass": "media_extraction_gap",
            "reason": "player_html_has_unfetched_same_origin_script_resources",
            "sourceProfile": "terminal_transition_graph_v1",
            "sourceParentSha256": PARENT,
            "sourceChildSha256": CHILD,
            "sourceChildRound": 1,
            "proofAuthority": False,
            "publicationAuthority": False,
            "deepestStage": "player",
            "playerResponseKinds": ["html"],
            "providerRequestCount": 336,
            "providerRequestDelta": 186,
            "successfulProviderRequestDelta": 154,
            "successfulPlayerResponseCount": 10,
            "successfulPlayerResponseDelta": 10,
            "playerScriptResourceCount": 20,
            "playerScriptResourceOrigins": ["same_origin"],
            "externalScriptBootstrapRequestCount": 0,
        },
    },
    "waves": [{
        "batches": [{
            "brain": {
                "attemptDiagnostics": [
                    {"provider": "corsflix", "round": 1,
                     "profile": "terminal_transition_graph_v1",
                     "phase": "attempts", "status": "generated",
                     "parentSha256": PARENT, "repairSha256": CHILD},
                    {"provider": "corsflix", "round": 1,
                     "profile": "terminal_transition_graph_v1",
                     "phase": "exploration_progress",
                     "repairSha256": CHILD},
                ],
            },
        }],
    }],
}
ledger = {"providers": {"corsflix": {
    "dispatchedFingerprints": [HISTORICAL],
    "lastDispatchedFingerprint": HISTORICAL,
}}}
legacy = copy.deepcopy(evidence)
for field in ("sourceParentSha256", "sourceChildSha256", "sourceChildRound"):
    del legacy["learningPreferredHandoffs"]["corsflix"][field]
assert old.executed_player_handoff_fingerprint("corsflix", legacy)[0] == HISTORICAL
assert new.executed_player_handoff_fingerprint("corsflix", legacy)[0] == HISTORICAL
previous = old.select(evidence, ledger, ["corsflix"])
assert previous["eligibleProviders"] == [], previous
assert previous["suppressedRepeatProviders"] == ["corsflix"], previous
current = new.select(evidence, ledger, ["corsflix"])
assert current["eligibleProviders"] == ["corsflix"], current
assert current["eligible"][0]["fingerprint"] != HISTORICAL
replay = new.mark_dispatched(ledger, current, repair_run_id="49153541218")
assert new.select(evidence, replay, ["corsflix"])["suppressedRepeatProviders"] == ["corsflix"]
for mutation in ("wrong-child", "wrong-parent", "wrong-round", "partial-proof", "wrong-exploration", "bad-count"):
    poisoned = copy.deepcopy(evidence)
    handoff = poisoned["learningPreferredHandoffs"]["corsflix"]
    attempts = poisoned["waves"][0]["batches"][0]["brain"]["attemptDiagnostics"]
    if mutation == "wrong-child":
        handoff["sourceChildSha256"] = "a" * 64
    elif mutation == "wrong-parent":
        handoff["sourceParentSha256"] = "b" * 64
    elif mutation == "wrong-round":
        handoff["sourceChildRound"] = 2
    elif mutation == "partial-proof":
        del handoff["sourceChildRound"]
    elif mutation == "wrong-exploration":
        attempts[1]["repairSha256"] = "c" * 64
    elif mutation == "bad-count":
        handoff["successfulPlayerResponseDelta"] = 0
    assert new.executed_player_handoff_fingerprint("corsflix", poisoned) is None, mutation
    assert new.select(poisoned, ledger, ["corsflix"])["eligibleProviders"] == [], mutation
print(
    "FIELD_TESTBENCH_CORSFLIX_EXACT_DISPATCH "
    f"old_sha={OLD_SHA[:12]} new_sha={NEW_SHA[:12]} "
    "historical_coarse_repeat_blocked=true "
    "new_exact_generated_child_scheduled=true "
    "same_child_replay_suppressed=true negative_controls=6 "
    "native_playback=false certified_repairs=0"
)
