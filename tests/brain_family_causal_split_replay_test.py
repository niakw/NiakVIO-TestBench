#!/usr/bin/env python3
"""Replay source-owned Primewire successor versus the coarsely grouped Corsflix.

The Primewire handoff and original family signature are from actual Fast/Census
observations; Corsflix's generic selection here is a labelled synthetic
counterpart to isolate *scheduling*, not a claimed provider repair or replay.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-contracts/scripts"
FIXTURE = ROOT / "tests/fixtures/fast_player_handoff_48024619842_sanitized.json"
assert FIXTURE.is_file()


def source_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT / file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = source_module("real_fast_causal_gate", "provider_learning_dispatch_gate.py")
scheduler = source_module("real_causal_family_scheduler", "plan_learning_family_dispatch.py")
snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
assert snapshot["evidenceSource"]["sourceCensusRunId"] == "48009048839"
assert snapshot["evidenceSource"]["runId"] == 48024619842
assert snapshot["safety"]["productionRepairs"] == 0
assert snapshot["learningPreferredHandoffs"]["primewire"]["profile"] == (
    "document_request_contract_mining_v2"
)

# Only the Primewire executed player evidence is real; a synthetic Corsflix
# generic plan models the old static group membership for decision regression.
brain = copy.deepcopy(snapshot)
brain["waves"][0]["batches"][0]["brain"]["plans"]["corsflix-plan"] = {
    "providerId": "corsflix",
    "failureClass": "chain_terminal_gap",
    "signature": "controlled-generic-chain",
    "repairScope": "provider",
    "repairType": "targeted_runtime",
    "allowedProfiles": ["adaptive_runtime_recovery"],
}
selected = gate.select(brain, {"providers": {}}, ["corsflix", "primewire"])
assert selected["eligibleProviders"] == ["corsflix", "primewire"], selected
primewire = next(row for row in selected["eligible"] if row["provider"] == "primewire")
corsflix = next(row for row in selected["eligible"] if row["provider"] == "corsflix")
assert primewire["executedCausalSuccessorProfile"] == "document_request_contract_mining_v2"
assert primewire["executedCausalSourceProfile"] == "search_contract_inference_v1"
assert "executedCausalSuccessorProfile" not in corsflix

family = {
    "groupId": "terminal-extraction|mixed_embed_resolver|runtime:mixed_embed_resolver|issue:network_zero_result|depth:chain",
    "repairScope": "terminal-extraction",
    "capabilityStrategy": "mixed_embed_resolver",
    "runtimeFamilySignature": "mixed_embed_resolver",
    "providers": ["corsflix", "primewire"],
}
census = {
    "runId": "48009048839",
    "providers": [
        {"provider": "corsflix", "status": "REGRESSION PROVIDER",
         "evidenceDepth": ["movie=chain_reached"]},
        {"provider": "primewire", "status": "CHAIN REACHED",
         "evidenceDepth": ["movie=chain_reached"]},
    ],
}
batch = {"sourceRunId": "48009048839", "groups": [family]}
unsplit = scheduler.plan(
    selected["eligibleProviders"], batch, census,
)
assert unsplit["familyCount"] == 1 and unsplit["selectedProviders"] == ["corsflix"], unsplit
assert unsplit["deferredProviders"] == ["primewire"], unsplit
split = scheduler.plan(
    selected["eligibleProviders"], batch, census, learning_selection=selected,
)
assert split["familyCount"] == 2, split
assert split["sourceExecutedCausalProviderCount"] == 1, split
assert set(split["selectedProviders"]) == {"corsflix", "primewire"}, split
assert split["deferredProviders"] == [], split
assert all(row["cohortProviderCount"] == 1 for row in split["cohorts"]), split
assert all(row["familyTransferMode"] == "oracle-only" for row in split["cohorts"])
new = next(row for row in split["cohorts"] if row["provider"] == "primewire")
assert new["causalSuccessorProfile"] == "document_request_contract_mining_v2"

# The same strict source evidence becomes an ordinary, single-member target
# if the family batch plan is stale; it does not borrow a stale family skill.
stale = scheduler.plan(
    selected["eligibleProviders"],
    {"sourceRunId": "obsolete", "groups": [family]},
    census, learning_selection=selected,
)
assert stale["familyCount"] == 2
assert stale["sourceExecutedCausalProviderCount"] == 0
assert set(stale["selectedProviders"]) == {"corsflix", "primewire"}

# No executor will be advertised without the strict source identity; this
# prevents zero-stream network counts from splitting every static family.
invalid = copy.deepcopy(selected)
invalid["eligible"][1]["executedCausalSuccessorProfile"] = "untrusted_v1"
closed = scheduler.plan(
    selected["eligibleProviders"], batch, census, learning_selection=invalid,
)
assert closed["familyCount"] == 1 and closed["deferredProviders"] == ["primewire"]

print(
    "FIELD_TESTBENCH_REAL_CAUSAL_FAMILY_SPLIT source_fast=48024619842 "
    "static_family_members=2 source_executed_methods=1 "
    "before_oracles=1 after_oracles=2 newly_admitted=primewire "
    "strict_negative_control=true native_playback=false production_repairs=0"
)
