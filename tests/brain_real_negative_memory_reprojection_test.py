#!/usr/bin/env python3
"""Source-pinned five-row real Learning memory regression. No media or secrets."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-lineage/scripts"
sys.path.insert(0, str(SCRIPT))
import brain_repair_runtime as brain

fixture_path = ROOT / "tests/fixtures/primewire_real_negative_memory_0ff625f1_sanitized.json"
raw = fixture_path.read_bytes()
fixture = json.loads(raw)
source = fixture["source"]
assert fixture["schemaVersion"] == 1
assert source["commit"] == "0ff625f1e6ac4c0b09ed32475527d45d93c618dc"
assert source["memoryBlobSha"] == "05f77f96381078d34bb9fb470e2f4817d9f76441"
assert source["memoryPath"] == "engine_v2/learning/latest.json"
assert fixture["safety"] == {
    "publicationAuthority": False,
    "productionMutationAuthority": False,
    "nativePlaybackAuthority": False,
    "productionRepairs": 0,
}
rows = fixture["rows"]
assert len(rows) == 5
projected = []
for i, row in enumerate(rows):
    assert row["providerId"] == "primewire"
    assert row["profile"] == "document_request_contract_mining_v2"
    assert row["lastOutcome"] == "rejected"
    assert row["executionObserved"] is True
    assert row["causalExerciseObserved"] is True
    assert row["failures"] > 0
    assert row["successes"] == 0
    assert len(row["parentArtifactSha256"]) == 64
    assert row["networkExecutionSummary"]["deepestStage"] == "episode"
    assert row["networkExecutionSummary"]["successfulPlayerResponseCount"] == 0
    assert row["networkExecutionDelta"]["providerRequestDelta"] == 3
    repaired = brain.reproject_legacy_document_player_evidence(row)
    assert repaired["historicalCausalReprojection"] is True, (i, repaired)
    assert repaired["executionObserved"] is True
    assert repaired["causalExerciseObserved"] is False
    assert repaired["lastOutcome"] == "executed_inconclusive"
    assert repaired["lastReason"] == "player_prerequisite_not_reacquired"
    assert repaired["failures"] == repaired["consecutiveFailures"] == 0
    assert repaired["parentArtifactSha256"] == row["parentArtifactSha256"]
    assert row["causalExerciseObserved"] is True
    assert row["lastOutcome"] == "rejected"
    projected.append(repaired)
assert len(projected) == 5

real_player = copy.deepcopy(rows[0])
real_player["networkExecutionSummary"]["deepestStage"] = "player"
real_player["networkExecutionSummary"]["successfulPlayerResponseCount"] = 1
assert brain.reproject_legacy_document_player_evidence(real_player) == real_player
for field, replacement in (
    ("deepestStage", "unknown"),
    ("successfulPlayerResponseCount", True),
):
    bad = copy.deepcopy(rows[0])
    bad["networkExecutionSummary"][field] = replacement
    assert brain.reproject_legacy_document_player_evidence(bad) == bad
bad_delta = copy.deepcopy(rows[0])
bad_delta["networkExecutionDelta"]["providerRequestDelta"] = True
assert brain.reproject_legacy_document_player_evidence(bad_delta) == bad_delta
assert fixture_path.read_bytes() == raw
print(
    "FIELD_TESTBENCH_REAL_PRIMEWIRE_HISTORY source_branch_commit=0ff625f1 "
    "source_memory_blob=05f77f96 source_negative_rows=5 reprojected=5 "
    "debit_failures_after=0 actual_player_rejection_preserved=true "
    "history_bytes_unchanged=true native_playback=false production_repairs=0"
)
