#!/usr/bin/env python3
"""Independent source-pinned, executed *two-provider* Fast-to-Learning gate replay.

The fixture was reduced from the immutable real 48029497992 Fast artifact
and its persisted Brain report. No network, client decode or provider repair.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-contracts/scripts"
FIXTURE = ROOT / "tests/fixtures/fast_dual_player_handoff_48029497992_sanitized.json"


def source_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT / file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = source_module("real_fast_dual_learning_gate", "provider_learning_dispatch_gate.py")
scheduler = source_module("real_fast_dual_family", "plan_learning_family_dispatch.py")
snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
evidence = snapshot["evidenceSource"]
assert evidence["runId"] == 48029497992
assert evidence["sourceReportBlobSha"] == "68b2e1fe1fcbf4385c5a21b63d2326a53719eae7"
assert evidence["artifactZipSha256"] == (
    "e2021ddeb1bf5f75b90b9c937bbb65bcfb5b5ad64b7e73a66b51fcf5e29ae7f7"
)
assert evidence["sourceCensusRunId"] == "48009048839"
assert snapshot["safety"] == {
    "productionRepairs": 0, "publicationAuthority": False,
    "nativePlaybackAuthority": False,
}
providers = ["corsflix", "primewire"]
assert snapshot["selectedProviders"] == providers
assert set(snapshot["processedProviders"]) == set(providers)
assert set(snapshot["learningHandoffProviders"]) == set(providers)
executed = {}
for wave in snapshot["waves"]:
    for batch in wave["batches"]:
        rows = batch["brain"]["attemptDiagnostics"]
        for row in rows:
            if row["phase"] != "attempts" or row["status"] != "generated":
                continue
            if row["provider"] not in providers:
                continue
            assert len(row.get("parentSha256", "")) == 64
            assert len(row.get("repairSha256", "")) == 64
            if any(
                other["phase"] == "exploration_progress"
                and other["provider"] == row["provider"]
                and other["round"] == row["round"]
                and other["profile"] == row["profile"]
                and other["repairSha256"] == row["repairSha256"]
                for other in rows
            ):
                executed[row["provider"]] = row
assert set(executed) == set(providers), executed
for name, successor, predecessor, origins in (
    ("corsflix", "external_player_script_request_bootstrap_v1",
     "terminal_transition_graph_v1", ["same_origin"]),
    ("primewire", "document_request_contract_mining_v2",
     "search_contract_inference_v1", ["cross_origin"]),
):
    handoff = snapshot["learningPreferredHandoffs"][name]
    assert handoff["profile"] == successor
    assert handoff["sourceProfile"] == predecessor == executed[name]["profile"]
    assert handoff["playerResponseKinds"] == ["html"]
    assert handoff["playerScriptResourceOrigins"] == origins
    assert handoff["successfulPlayerResponseDelta"] > 0
    assert handoff["playerScriptResourceCount"] > 0
    assert handoff["publicationAuthority"] is False
    assert handoff["proofAuthority"] is False

ledger = {"providers": {}}
selection = gate.select(snapshot, ledger, providers)
assert set(selection["eligibleProviders"]) == set(providers), selection
fingerprints = {
    row["provider"]: row["fingerprint"] for row in selection["eligible"]
}
assert fingerprints == {
    "corsflix": "cba095d64066be34df8b88f4a63b538c674c951374287b82102038c0ffa80813",
    "primewire": "524a27f88c40c8faa8f8eff1c3276ebcb073f8570c6c615aff51271975088a94",
}, fingerprints
for provider in providers:
    assert gate.executed_player_handoff_fingerprint(provider, snapshot)
after = gate.mark_dispatched(ledger, selection)
assert set(gate.select(snapshot, after, providers)["suppressedRepeatProviders"]) == set(providers)

family = {
    "groupId": "terminal-extraction|mixed_embed_resolver|runtime:mixed_embed_resolver|issue:network_zero_result|depth:chain",
    "repairScope": "terminal-extraction",
    "capabilityStrategy": "mixed_embed_resolver",
    "runtimeFamilySignature": "mixed_embed_resolver",
    "providers": providers,
}
census = {
    "runId": evidence["sourceCensusRunId"],
    "providers": [
        {"provider": p, "status": "CHAIN REACHED", "evidenceDepth": ["movie=chain_reached"]}
        for p in providers
    ],
}
batch = {"sourceRunId": evidence["sourceCensusRunId"], "groups": [family]}
unsplit = scheduler.plan(providers, batch, census)
assert unsplit["familyCount"] == 1, unsplit
split = scheduler.plan(providers, batch, census, learning_selection=selection)
assert split["familyCount"] == 2, split
assert set(split["selectedProviders"]) == set(providers), split
assert split["deferredProviders"] == [], split
# The scheduler counts *additional split families*, not source-executed
# providers. Corsflix is the original family oracle, Primewire is the one
# source-executed causal split. The gate above attests both separately.
assert split["sourceExecutedCausalProviderCount"] == 1, split

# A 2xx/HTML count, altered digest, unexecuted child or wrong-origin claim
# must never qualify a successor as an executed, safely reusable capability.
for provider in providers:
    for label, mutate in (
        ("wrong-child-digest", lambda x, p: [
            row.__setitem__("repairSha256", "0" * 64)
            for w in x["waves"] for b in w["batches"]
            for row in b["brain"]["attemptDiagnostics"]
            if row["provider"] == p and row["phase"] == "exploration_progress"
        ]),
        ("no-exploration", lambda x, p: [
            b["brain"].__setitem__(
                "attemptDiagnostics",
                [r for r in b["brain"]["attemptDiagnostics"]
                 if not (r["provider"] == p and r["phase"] == "exploration_progress")],
            )
            for w in x["waves"] for b in w["batches"]
        ]),
        ("no-player-success", lambda x, p: x["learningPreferredHandoffs"][p].__setitem__(
            "successfulPlayerResponseDelta", 0
        )),
        ("wrong-player-kind", lambda x, p: x["learningPreferredHandoffs"][p].__setitem__(
            "playerResponseKinds", ["json"]
        )),
        ("no-player-stage", lambda x, p: x["learningPreferredHandoffs"][p].__setitem__(
            "deepestStage", "search"
        )),
        ("wrong-source-profile", lambda x, p: x["learningPreferredHandoffs"][p].__setitem__(
            "sourceProfile", "adaptive_runtime_recovery"
        )),
    ):
        altered = copy.deepcopy(snapshot)
        mutate(altered, provider)
        assert gate.executed_player_handoff_fingerprint(provider, altered) is None, (provider, label)
        assert provider not in gate.select(altered, ledger, providers)["eligibleProviders"], (provider, label)

print(
    "FIELD_TESTBENCH_REAL_DUAL_HANDOFF source_fast=48029497992 "
    "exact_generated_and_explored=2 causal_successors=2 "
    "replay_dedup=true wrong_proof_rejected=true "
    "sandbox_only=true native_playback=false production_repairs=0"
)
