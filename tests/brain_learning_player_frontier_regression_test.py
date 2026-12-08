#!/usr/bin/env python3
"""Real Fast → Learning prerequisite-frontier differential, with no playback authority.

The recorded Learning reports are exact sanitizations of the two GitHub
artifact ZIPs. Comparing them with matched Fast generated/explored child
digests detects wrong-stage successor evaluations, not a provider repair.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
fast = json.loads((ROOT / "tests/fixtures/fast_dual_player_handoff_48029497992_sanitized.json").read_text(encoding="utf-8"))
learn = json.loads((ROOT / "tests/fixtures/learning_player_frontier_regression_48030952856_48030944265.json").read_text(encoding="utf-8"))
assert fast["evidenceSource"]["runId"] == learn["sourceFastRunId"] == 48029497992
assert learn["safety"] == {
    "productionRepairs": 0, "publicationAuthority": False,
    "nativePlaybackAuthority": False,
}
assert set(learn["providerCases"]) == {"corsflix", "primewire"}
assert set(fast["learningPreferredHandoffs"]) == set(learn["providerCases"])
assert learn["providerCases"]["corsflix"]["learningRunId"] == 48030952856
assert learn["providerCases"]["primewire"]["learningRunId"] == 48030944265

for provider, case in learn["providerCases"].items():
    source = fast["learningPreferredHandoffs"][provider]
    source_steps = [
        row
        for wave in fast["waves"] for batch in wave["batches"]
        for row in batch["brain"]["attemptDiagnostics"]
        if row.get("provider") == provider
    ]
    generated = [
        row for row in source_steps
        if row.get("phase") == "attempts"
        and row.get("status") == "generated"
        and row.get("profile") == source["sourceProfile"]
    ]
    explored = [
        row for row in source_steps if row.get("phase") == "exploration_progress"
        and row.get("profile") == source["sourceProfile"]
    ]
    # A source run may generate another (unselected) child after the first
    # successful exploration. Bind only the exact generated child digest,
    # round and profile that Deep actually selected as progress.
    assert len(explored) == 1, (provider, source_steps)
    matched = [
        row for row in generated
        if row["round"] == explored[0]["round"]
        and row["repairSha256"] == explored[0]["repairSha256"]
    ]
    assert len(matched) == 1, (provider, source_steps)
    assert matched[0]["parentSha256"] == case["publishedParentSha256"]
    assert source["deepestStage"] == "player"
    assert source["successfulPlayerResponseCount"] > 0
    assert source["successfulPlayerResponseDelta"] > 0
    assert case["first"]["profile"] == source["profile"]
    assert case["first"]["providerRequestCount"] > 0
    assert case["first"]["successfulProviderRequestCount"] > 0
    assert case["first"]["successfulPlayerResponseCount"] == 0
    assert case["first"]["playerScriptResourceCount"] == 0
    assert case["first"]["externalScriptBootstrapRequestCount"] == 0
    assert case["first"]["successfulPlayerResponseDelta"] == 0
    assert case["first"]["deepestStage"] in {"none", "search", "content_lookup", "episode", "detail"}
    assert case["second"]["profile"] == "runtime_response_salvage_v1"
    assert case["second"]["status"] == "exploration_progress_nonpublishable"
    assert case["second"]["deepestStage"] == "player"
    assert case["second"]["successfulPlayerResponseCount"] > 0
    assert case["third"]["successfulPlayerResponseCount"] == 0
    # Causal classification: the preferred successor never reacquired the
    # player prerequisite. This is not a proven failure *at* the player.
    assert case["first"]["deepestStage"] != source["deepestStage"]
    assert not case["first"]["successfulPlayerResponseCount"]
    print(
        f"FIELD_TESTBENCH_REAL_PLAYER_PREREQUISITE provider={provider} "
        f"source_child_proven=true source_player={source['successfulPlayerResponseCount']} "
        f"learning_first_stage={case['first']['deepestStage']} "
        "learning_first_player=0 classify=missing_prerequisite_frontier "
        "successor_causal_exercise_unproven=true native_playback=false"
    )

# Never let historical HTML/player counts turn into terminal decoded streams.
assert fast["safety"]["productionRepairs"] == 0
print(
    "FIELD_TESTBENCH_REAL_PLAYER_PREREQUISITE_COMPARISON providers=2 "
    "source_generated_explored=2 first_learning_player_reacquired=0 "
    "later_player_reached=2 decoded_media_proof=0 production_repairs=0"
)
