#!/usr/bin/env python3
"""Verify a REAL 67movies Repair -> Learning handoff against exact published bytes.

Current source-pinned catalog/census/handoff files are loaded read-only.
The test grants scheduling authority only; it performs no media or network probe.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources" / "brain-network-boundary"
sys.path.insert(0, str(UPSTREAM / "scripts"))
import run_brain_learning_queue as learning

def read_json(path: str) -> dict:
    return json.loads((UPSTREAM / path).read_text(encoding="utf-8"))

catalog = read_json("provider_catalog.json")
census = read_json("automation/provider-census-status.json")
handoff = read_json("automation/provider-repair-learn-handoff-v1.json")
catalog_rows = [entry for entry in catalog["providers"] if entry.get("canonicalId") == "67movies"]
assert len(catalog_rows) == 1, catalog_rows
provider_path = catalog_rows[0]["scraper"]["filename"]
assert provider_path.startswith("providers/") and ".." not in provider_path
published_path = UPSTREAM / provider_path
assert published_path.is_file(), provider_path
actual_digest = hashlib.sha256(published_path.read_bytes()).hexdigest()
original = handoff["providers"]["67movies"]
assert len(actual_digest) == 64
assert actual_digest == original["sourceProviderArtifactSha256"], (
    "published bytes differ from source handoff", actual_digest, original["sourceProviderArtifactSha256"]
)
assert original["preferredProfile"] == "external_player_script_request_bootstrap_v1"
assert original["preferredSourceProfile"] == "search_contract_inference_v1"
assert original["preferredSuccessfulPlayerResponseCount"] > 0
assert original["preferredPlayerScriptResourceCount"] > 0
assert original["preferredExternalScriptBootstrapRequestCount"] == 0
assert "67movies" in census["repairQueue"]
assert census["runId"] != original["sourceCensusRunId"], "cross-census admission must be exercised"

staged = {"67movies": {"sha256": actual_digest}}
admitted, skipped = learning.current_handoff_rows(
    {"67movies": original}, census, staged
)
assert admitted == {"67movies": original}, (admitted, skipped)
assert skipped == [], skipped

# The historical fallback is a controlled weaker prior, not an assertion that
# the current production memory contains this particular exact prior.
weaker_prior = {"profile": "document_request_contract_mining_v2"}
assert learning.preserve_exact_player_script_fetch_handoff(
    admitted["67movies"], weaker_prior,
    attempts_this_phase=0,
    staged_artifact_sha256=actual_digest,
) is True
for altered, staged_candidates in (
    (original, {"67movies": {"sha256": "0" * 64}}),
    ({**original, "sourceProviderArtifactSha256": "0" * 64}, staged),
    ({**original, "publicationAllowed": True}, staged),
):
    negative, _ = learning.current_handoff_rows(
        {"67movies": altered}, census, staged_candidates
    )
    if altered.get("publicationAllowed") is True:
        assert not learning.preserve_exact_player_script_fetch_handoff(
            altered, weaker_prior,
            attempts_this_phase=0,
            staged_artifact_sha256=actual_digest,
        )
    else:
        assert "67movies" not in negative, negative

reduced_census = copy.deepcopy(census)
reduced_census["repairQueue"] = [
    p for p in census["repairQueue"] if p != "67movies"
]
not_admitted, rejected = learning.current_handoff_rows(
    {"67movies": original}, reduced_census, staged
)
assert "67movies" not in not_admitted and rejected == ["67movies"], (not_admitted, rejected)
assert learning.preserve_exact_player_script_fetch_handoff(
    original, weaker_prior, attempts_this_phase=1,
    staged_artifact_sha256=actual_digest,
) is False
assert learning.preserve_exact_player_script_fetch_handoff(
    original, {"profile": "external_player_script_request_bootstrap_v1"},
    attempts_this_phase=0, staged_artifact_sha256=actual_digest,
) is False
assert learning.preserve_exact_player_script_fetch_handoff(
    original, weaker_prior, attempts_this_phase=0,
    staged_artifact_sha256="0" * 64,
) is False

print(
    "FIELD_TESTBENCH_REAL_67MOVIES_HANDOFF "
    "exact_published_bytes=true stale_census_exact_bytes_admitted=true "
    "player_script_successor_schedule_guard=true negative_controls=true "
    "executed_successor=false native_playback=false production_repairs=0"
)
