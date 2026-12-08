#!/usr/bin/env python3
"""Real Fast terminal graph v2 → document successor, not a fictional v1 source."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-contracts/scripts/provider_learning_dispatch_gate.py"
spec = importlib.util.spec_from_file_location("real_v2_handoff_gate", SCRIPT)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

fixture = json.loads(
    (ROOT / "tests/fixtures/fast_terminal_v2_handoff_48034118927_sanitized.json")
    .read_text(encoding="utf-8")
)
assert fixture["sourceFastRunId"] == 48034118927
assert fixture["sourceCensusRunId"] == "48030978233"
assert fixture["safety"] == {
    "productionRepairs": 0, "publicationAuthority": False,
    "nativePlaybackAuthority": False,
}
assert fixture["selectedProviders"] == ["corsflix", "primewire"]
assert fixture["processedProviders"] == fixture["selectedProviders"]
handoff = fixture["learningPreferredHandoffs"]["corsflix"]
assert handoff["profile"] == "document_request_contract_mining_v2"
assert handoff["sourceProfile"] == "terminal_transition_graph_v2"
assert handoff["successfulPlayerResponseCount"] == 1
assert handoff["successfulPlayerResponseDelta"] == 1
assert handoff["playerScriptResourceCount"] == 0
assert handoff["deepestStage"] == "player"
attempts = fixture["waves"][0]["batches"][0]["brain"]["attemptDiagnostics"]
assert attempts[0]["repairSha256"] == attempts[1]["repairSha256"]
assert attempts[0]["parentSha256"] != attempts[0]["repairSha256"]
assert attempts[1]["round"] == attempts[0]["round"] == 1
assert attempts[2]["round"] == 2 and attempts[2]["parentSha256"] == attempts[0]["repairSha256"]
fingerprint = mod.executed_player_handoff_fingerprint("corsflix", fixture)
assert (isinstance(fingerprint, tuple) and len(fingerprint) == 2
        and isinstance(fingerprint[0], str) and len(fingerprint[0]) == 64
        and isinstance(fingerprint[1], str) and len(fingerprint[1]) == 20), fingerprint
selection = mod.select(fixture, {"providers": {}}, ["corsflix"])
assert selection["eligibleProviders"] == ["corsflix"], selection
assert selection["eligible"][0]["fingerprint"] == fingerprint[0]
ledger = mod.mark_dispatched({"providers": {}}, selection)
assert mod.select(fixture, ledger, ["corsflix"])["suppressedRepeatProviders"] == ["corsflix"]

for case in ("invented-v99", "wrong-child-sha", "wrong-parent-sha",
             "wrong-exploration-round", "no-player", "wrong-html-kind",
             "unexecuted-generated"):
    invalid = copy.deepcopy(fixture)
    h = invalid["learningPreferredHandoffs"]["corsflix"]
    rows = invalid["waves"][0]["batches"][0]["brain"]["attemptDiagnostics"]
    if case == "invented-v99":
        h["sourceProfile"] = "terminal_transition_graph_v99"
        rows[0]["profile"] = rows[1]["profile"] = "terminal_transition_graph_v99"
    elif case == "wrong-child-sha":
        rows[1]["repairSha256"] = "f" * 64
    elif case == "wrong-parent-sha":
        rows[0]["parentSha256"] = ""
    elif case == "wrong-exploration-round":
        rows[1]["round"] = 2
    elif case == "no-player":
        h["successfulPlayerResponseDelta"] = 0
    elif case == "wrong-html-kind":
        h["playerResponseKinds"] = ["json"]
    elif case == "unexecuted-generated":
        rows.pop(1)
    assert mod.executed_player_handoff_fingerprint("corsflix", invalid) is None, case
    assert mod.select(invalid, {"providers": {}}, ["corsflix"])["eligibleProviders"] == [], case

print(
    "FIELD_TESTBENCH_REAL_TERMINAL_V2 source_fast=48034118927 "
    "source_child_sha_matched=true terminal_graph_v2_eligible=true "
    "bogus_v99_rejected=true digest_tampering_rejected=true "
    "learning_successor_only=true native_playback=false production_repairs=0"
)
