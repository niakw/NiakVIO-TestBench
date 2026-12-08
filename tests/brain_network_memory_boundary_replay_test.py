#!/usr/bin/env python3
"""Independent source-pinned control for executed vs causally exercised Brain children.

No live providers, no production publication, no native media qualification.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources" / "brain-network-boundary"
sys.path.insert(0, str(UPSTREAM / "scripts"))

import brain_repair_runtime as brain
import run_brain_learning_queue as queue

profile = "document_request_contract_mining_v2"
plan = {
    "failureClass": "media_extraction_gap",
    "signature": "controlled-player-prerequisite",
    "allowedProfiles": [profile],
    "experimentVariant": 4,
    "experimentGeneration": 5,
    "strategyImplementationFingerprint": "a" * 64,
}
delta = {"providerRequestDelta": 1, "successfulProviderRequestDelta": 1}
base = {
    "deepestStage": "media",
    "providerRequestCount": 2,
    "successfulProviderRequestCount": 1,
    "successfulPlayerResponseCount": 0,
    "url": "https://must-not-persist.invalid/signed",
    "headers": {"cookie": "private"},
}

def execute(network):
    repair = {
        "attemptedProfiles": [profile],
        "report": {"rounds": [{
            "attempts": [{"profile": profile, "status": "generated", "brain_plan": plan}],
            "rejected": [{
                "profile": profile,
                "brain_plan": plan,
                "reason": "safety_gate:no_playable_proof",
                "network_execution": network,
                "network_execution_delta": delta,
            }],
        }]},
    }
    rows = queue.phase_experiment_entries(
        "controlled-fixture", plan, repair, {"status": "unresolved"}
    )
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["executionObserved"] is True, row
    state = queue.merge_phase_learning_state({}, rows)
    assert state["publicationAllowed"] is False, state
    assert state["productionWritesAllowed"] is False, state
    assert row["networkExecutionSummary"]["proofAuthority"] is False, row
    assert "must-not-persist" not in repr(row), row
    assert "cookie" not in repr(row), row
    return row

missing_player = execute(base)
assert brain.strategy_causal_exercise_observed(profile, base, delta,
    failure_class="media_extraction_gap") is False
assert missing_player["causalExerciseObserved"] is False, missing_player
assert missing_player["lastOutcome"] == "executed_inconclusive", missing_player
assert missing_player["lastReason"] == "causal_capability_not_exercised", missing_player
assert missing_player["failures"] == missing_player["consecutiveFailures"] == 0, missing_player

# Controlled positive prerequisite exercises the document-mining capability,
# but without playable media it is still a rejected candidate, not an accepted repair.
player_response = {**base, "successfulPlayerResponseCount": 1}
exercised = execute(player_response)
assert brain.strategy_causal_exercise_observed(profile, player_response, delta,
    failure_class="media_extraction_gap") is True
assert exercised["causalExerciseObserved"] is True, exercised
assert exercised["lastOutcome"] == "rejected", exercised
assert exercised["failures"] == 1, exercised
assert exercised["successes"] == 0, exercised

for malformed in (True, 1.5, "1.5", "bogus", None):
    unsafe = {**base, "successfulPlayerResponseCount": malformed}
    observed = brain.strategy_causal_exercise_observed(
        profile, unsafe, delta, failure_class="media_extraction_gap")
    assert observed is not True, (malformed, observed)
    row = execute(unsafe)
    assert row["lastOutcome"] == "executed_inconclusive", row
    assert row["failures"] == 0, row

# Historical rejected experiments that did not receive any HTTP-successful
# player document must be reprojected read-only, including 403 at player/media.
for historical_stage in ("player", "media"):
    stale = {
        **missing_player,
        "lastOutcome": "rejected",
        "causalExerciseObserved": True,
        "successes": 0,
        "failures": 4,
        "consecutiveFailures": 2,
        "networkExecutionSummary": {
            **missing_player["networkExecutionSummary"],
            "deepestStage": historical_stage,
        },
    }
    projected = brain.reproject_legacy_document_player_evidence(stale)
    assert projected is not stale
    assert projected["historicalCausalReprojection"] is True, projected
    assert projected["lastOutcome"] == "executed_inconclusive", projected
    assert projected["causalExerciseObserved"] is False, projected
    assert projected["failures"] == projected["consecutiveFailures"] == 0, projected
    assert stale["lastOutcome"] == "rejected" and stale["failures"] == 4, stale

historical_with_player = {
    **stale, "networkExecutionSummary": {
        **stale["networkExecutionSummary"], "successfulPlayerResponseCount": 1,
    },
}
assert brain.reproject_legacy_document_player_evidence(historical_with_player) is historical_with_player

print(
    "FIELD_TESTBENCH_CAUSAL_NETWORK_BOUNDARY cases=9 "
    "pre_player_negative_debit=0 player_exercised_negative_debit=1 "
    "malformed_player_evidence_not_positive=true "
    "publication_authority=false native_playback=false production_repairs=0"
)
