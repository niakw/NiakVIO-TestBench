#!/usr/bin/env python3
"""Two real Fast runs: source-digest lineage and causal-method loss.

These are immutable SANITIZED witnesses extracted from Fast artifact ZIPs,
not generated child JS bytes or replayed network traffic. No playable proof.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources/causal-successor"
sys.path.insert(0, str(UPSTREAM / "scripts"))
from brain_causal_followup import sanitize_followup_metadata

PARENT = "60d23ee73213d6dddf4a47cea2aff1a9da0eb6b818a61a7ba42db67de7766eac"
SOURCE = "search_contract_inference_v1"
SUCCESSOR = "external_player_script_request_bootstrap_v1"

# Source: exact uploaded workflow artifact ZIP bytes, attested by ZIP SHA256.
# Only provider/public digest, counts, enum categories and strategy labels.
real_runs = [
    {
        "runId": 48048881191,
        "zipSha256": "e8142b890e0ea3cb69539e6bde8d55a36ae3676e63a3153dc774c1d697ab9586",
        "sourceCommit": "a2c9a26e6de396747d5555d016aa56e76a268799",
        "acceptedRepairs": 0,
        "provider": "67movies",
        "generated": {"profile": SOURCE, "round": 1, "parent": PARENT,
                      "child": "2cf40bd56d08e3eb2ed2445f80896cc50e104846c304806e4aaf3c0ce8bc3d92"},
        "explored": {"profile": SOURCE, "round": 1,
                     "child": "2cf40bd56d08e3eb2ed2445f80896cc50e104846c304806e4aaf3c0ce8bc3d92"},
        "hint": {"profile": SUCCESSOR, "sourceProfile": SOURCE,
                 "failureClass": "media_extraction_gap",
                 "reason": "player_html_has_unfetched_same_origin_script_resources",
                 "deepestStage": "player", "playerResponseKinds": ["html"],
                 "successfulPlayerResponseCount": 190,
                 "successfulPlayerResponseDelta": 190,
                 "playerScriptResourceCount": 256, "playerScriptResourceDelta": 256,
                 "playerScriptResourceOrigins": ["cross_origin", "same_origin"],
                 "externalScriptBootstrapRequestCount": 0,
                 "proofAuthority": False, "publicationAuthority": False},
        "laterStrategies": [
            "adaptive_runtime_recovery", "adaptive_runtime_recovery",
            "adaptive_runtime_recovery", "adaptive_runtime_recovery",
        ],
    },
    {
        "runId": 48050907647,
        "zipSha256": "c2b3cb97af792ce36aa83b613e88ad77b0eeb7db1158d88b8a8c32b951e3e787",
        "sourceCommit": "58dcb1c383b395776b00ec41afa95ef39ddef0a8",
        "acceptedRepairs": 0,
        "provider": "67movies",
        "generated": {"profile": SOURCE, "round": 1, "parent": PARENT,
                      "child": "dcbecbb1581403664634e295f470cedc79c91e6e4854f2b1a8ae363e0ea728a6"},
        "explored": {"profile": SOURCE, "round": 1,
                     "child": "dcbecbb1581403664634e295f470cedc79c91e6e4854f2b1a8ae363e0ea728a6"},
        "hint": {"profile": SUCCESSOR, "sourceProfile": SOURCE,
                 "failureClass": "media_extraction_gap",
                 "reason": "player_html_has_unfetched_same_origin_script_resources",
                 "deepestStage": "player", "playerResponseKinds": ["html"],
                 "successfulPlayerResponseCount": 171,
                 "successfulPlayerResponseDelta": 171,
                 "playerScriptResourceCount": 256, "playerScriptResourceDelta": 256,
                 "playerScriptResourceOrigins": ["cross_origin", "same_origin"],
                 "externalScriptBootstrapRequestCount": 0,
                 "proofAuthority": False, "publicationAuthority": False},
        "laterStrategies": [
            "adaptive_runtime_recovery", "adaptive_runtime_recovery",
            "adaptive_runtime_recovery", "player_media_extractor_v1",
        ],
    },
]

assert len(real_runs) == 2
assert len({r["generated"]["child"] for r in real_runs}) == 2
for run in real_runs:
    assert run["acceptedRepairs"] == 0
    assert run["provider"] == "67movies"
    assert re.fullmatch(r"[a-f0-9]{64}", run["zipSha256"])
    assert re.fullmatch(r"[a-f0-9]{40}", run["sourceCommit"])
    assert run["generated"]["parent"] == PARENT
    assert run["generated"]["profile"] == run["explored"]["profile"] == SOURCE
    assert run["generated"]["round"] == run["explored"]["round"] == 1
    assert run["generated"]["child"] == run["explored"]["child"]
    hint = sanitize_followup_metadata(run["hint"])
    assert hint["profile"] == SUCCESSOR, hint
    assert hint["sourceProfile"] == SOURCE
    assert hint["deepestStage"] == "player"
    assert hint["successfulPlayerResponseCount"] > 0
    assert hint["successfulPlayerResponseDelta"] > 0
    assert hint["playerScriptResourceCount"] == hint["playerScriptResourceDelta"] == 256
    assert hint["externalScriptBootstrapRequestCount"] == 0
    assert "same_origin" in hint["playerScriptResourceOrigins"]
    assert hint["proofAuthority"] is False
    assert hint["publicationAuthority"] is False
    assert SUCCESSOR not in run["laterStrategies"], run["laterStrategies"]

    # Immutable recorded diagnostics alone cannot establish source bytes or
    # a media decoder result. Reject tampered / unsupported historical labels.
    for wrong in (
        {**run["hint"], "profile": "not_installed"},
        {**run["hint"], "playerScriptResourceCount": 0},
        {**run["hint"], "successfulPlayerResponseCount": 0},
    ):
        safe = sanitize_followup_metadata(wrong)
        assert not (
            safe.get("profile") == SUCCESSOR
            and safe.get("successfulPlayerResponseCount", 0) > 0
            and safe.get("playerScriptResourceCount", 0) > 0
        ), safe
    print(
        f"FIELD_TESTBENCH_REAL_FAST_CAUSAL_LINEAGE run={run['runId']} "
        "generated_and_explored_digest_same=true reached_html_player=true "
        "script_successor_hint=true script_successor_executed=false "
        "native_playback=false production_repairs=0"
    )

print("FIELD_TESTBENCH_REAL_FAST_TWO_RUNS source_artifacts=2 cause=repeated_generic_after_player "
      "attested_child_js_bytes=false native_playback=false newly_certified_repairs=0")
