#!/usr/bin/env python3
"""Replay real, sanitized Fast Repair causal evidence through source-pinned gate.

This checks the dispatch decision only. No provider network, decoded media,
native client, publication permission or Brain LLM output is implied.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-contracts/scripts/provider_learning_dispatch_gate.py"
FIXTURE = ROOT / "tests/fixtures/fast_player_handoff_48024619842_sanitized.json"
assert SCRIPT.is_file() and FIXTURE.is_file()

spec = importlib.util.spec_from_file_location("brain_dispatch_replayed", SCRIPT)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
assert snapshot["evidenceSource"]["runId"] == 48024619842
assert snapshot["evidenceSource"]["artifactZipSha256"] == (
    "fc44bb9ef7945ac322cabc05f6cc3a752d99c4162907a0e53aa7e3f3d88769a9"
)
assert snapshot["safety"] == {
    "productionRepairs": 0, "publicationAuthority": False,
    "nativePlaybackAuthority": False,
}
profile = snapshot["learningPreferredHandoffs"]["primewire"]
assert profile["profile"] == "document_request_contract_mining_v2"
assert profile["sourceProfile"] == "search_contract_inference_v1"
assert profile["playerResponseKinds"] == ["html"]
assert profile["playerScriptResourceOrigins"] == ["cross_origin"]
assert profile["successfulPlayerResponseDelta"] == 16

ledger = {"providers": {}}
selection = mod.select(snapshot, ledger, ["primewire"])
assert selection["eligibleProviders"] == ["primewire"], selection
fingerprint = selection["eligible"][0]["fingerprint"]
assert len(fingerprint) == 64 and selection["eligibleProviderCount"] == 1
assert fingerprint == "524a27f88c40c8faa8f8eff1c3276ebcb073f8570c6c615aff51271975088a94"
# Real existing Learning dispatch history used a different causal method.
# The newly observed player document executor must not be suppressed as the
# already-dispatched generic plan, yet it must still deduplicate on retry.
prior_learning_ledger = {
    "providers": {"primewire": {
        "dispatchedFingerprints": [
            "9de0a3af8a44e355ada0aca7f200cf85d3ec1b19dca510f5abce2ccd25555d53"
        ],
        "lastDispatchedFingerprint":
            "9de0a3af8a44e355ada0aca7f200cf85d3ec1b19dca510f5abce2ccd25555d53",
        "dispatchCount": 1,
    }}
}
current_ledger_selection = mod.select(snapshot, prior_learning_ledger, ["primewire"])
assert current_ledger_selection["eligibleProviders"] == ["primewire"]
assert current_ledger_selection["eligible"][0]["fingerprint"] == fingerprint
after_dispatch = mod.mark_dispatched(prior_learning_ledger, current_ledger_selection)
assert after_dispatch["providers"]["primewire"]["dispatchCount"] == 2
assert mod.select(snapshot, after_dispatch, ["primewire"])[
    "suppressedRepeatProviders"
] == ["primewire"]
assert mod.executed_player_handoff_fingerprint("primewire", snapshot) is not None
assert mod.select(snapshot, mod.mark_dispatched(ledger, selection), ["primewire"])[
    "suppressedRepeatProviders"
] == ["primewire"]

# The same real input must fail closed if its exact executed child/cause is
# lost, mislabeled, mutated, or reduced to a generic network-success counter.
for label, mutate in (
    ("no-exploration", lambda b: b["waves"][0]["batches"][0]["brain"][
        "attemptDiagnostics"].pop(1)),
    ("child-digest-mismatch", lambda b: b["waves"][0]["batches"][0]["brain"][
        "attemptDiagnostics"][1].__setitem__("repairSha256", "0" * 64)),
    ("no-player-success-delta", lambda b: b["learningPreferredHandoffs"][
        "primewire"].__setitem__("successfulPlayerResponseDelta", 0)),
    ("not-an-html-player", lambda b: b["learningPreferredHandoffs"][
        "primewire"].__setitem__("playerResponseKinds", ["json"])),
    ("noncausal-player-stage", lambda b: b["learningPreferredHandoffs"][
        "primewire"].__setitem__("deepestStage", "search")),
    ("source-not-executed", lambda b: b["learningPreferredHandoffs"][
        "primewire"].__setitem__("sourceProfile", "adaptive_runtime_recovery")),
):
    altered = copy.deepcopy(snapshot)
    mutate(altered)
    assert mod.executed_player_handoff_fingerprint("primewire", altered) is None, label
    assert mod.select(altered, ledger, ["primewire"])["eligibleProviders"] == [], label

# No other member of the same Fast cohort gets this Primewire source
# attestation simply from sharing the same symptoms.
for other in ("corsflix", "shuttletv", "anikototv", "french-manga"):
    assert mod.executed_player_handoff_fingerprint(other, snapshot) is None

print(
    "FIELD_TESTBENCH_REAL_FAST_CAUSAL_REPLAY source_run=48024619842 "
    "source_provider=primewire predecessor_generated_and_explored=true "
    "new_executor_scheduled=true existing_ledger_not_repeated=true " 
    "all_false_proofs_rejected=true "
    "native_playback=false production_repairs=0"
)
