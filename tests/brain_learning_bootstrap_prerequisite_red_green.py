#!/usr/bin/env python3
"""Independent old/red vs new/green execution of source-pinned Brain planner.

The input reproduces the causal configuration seen in real Cinemabz/Kidraz:
Learning has an explicit UNFETCHED script bootstrap handoff, but negative
memory has already exhausted its exact executable profile and document v2.
Never promote a response-continuation request without its prior script fetch.
All data is synthetic, advisory and non-publishing.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

assert len(sys.argv) == 3, "usage: red_green.py OLD_PLANNER NEW_PLANNER"
PARENT = "a" * 64
PROVIDER = "family-oracle"
SCRIPT = "external_player_script_request_bootstrap_v1"
CONTINUE = "player_response_continuation_v1"
DOC = "document_request_contract_mining_v2"


def prior(profile: str) -> dict:
    return {
        "providerId": PROVIDER,
        "parentArtifactSha256": PARENT,
        "failureClass": "media_extraction_gap",
        "profile": profile,
        "executionObserved": True,
        "causalExerciseObserved": True,
        "lastOutcome": "rejected",
        "consecutiveFailures": 3,
        "failures": 3,
        "successes": 0,
    }


def plan(path: str, preferred: str, negatives: list[dict]) -> dict:
    source = Path(path).resolve()
    root = source.parents[2]
    payload = {
        "mode": "learning",
        "explorationChain": True,
        "learningPreferredStrategy": preferred,
        "learningPreferredFailureClass": "media_extraction_gap",
        "policy": {
            "production": {
                "maxHypotheses": 3,
                "maxMutationsPerProvider": 2,
                "maxRepeatedSignature": 2,
                "maxGeneratedBytesPerProvider": 180000,
                "maxElapsedMsPerProvider": 45000,
                "negativeExperimentMemory": {
                    "rotateExperimentAfterFailures": 1,
                    "maxVariantsPerSignature": 5,
                    "finalVariantGeneration": 1,
                    "maxLearningGenerationsPerSignature": 5,
                },
            },
            "skillMaturity": {
                "trustedSuccesses": 3,
                "trustedProviders": 2,
                "minimumConfidence": 0.8,
            },
        },
        "negativeMemory": negatives,
        "learnedSkills": {},
        "llmGuidance": [],
        "items": [{
            "key": "published:" + PROVIDER,
            "candidate": {
                "canonical_id": PROVIDER,
                "parentAuthority": "published-exact-current-bytes",
                "parentArtifactSha256": PARENT,
                "metadata": {
                    "name": "Synthetic",
                    "baseUrl": "https://owned.example",
                    "supportedTypes": ["movie"],
                },
                "censusPrior": {
                    "status": "NO PROOF",
                    "dominantIssue": "provider_network_zero_result",
                },
            },
            "result": {
                "status": "no_streams",
                "evidence": {"streams_returned": 0},
                "tests": [{
                    "fixture": {"category": "movie"},
                    "failure_class": "content_lookup_completed_no_streams",
                    "network_observations": [
                        {"stage": "search", "status": 200, "infrastructure": False}
                    ],
                }],
            },
            "state": {},
        }],
    }
    run = subprocess.run(
        ["node", str(source)], cwd=root, input=json.dumps(payload),
        capture_output=True, text=True, timeout=25,
    )
    assert run.returncode == 0, (source, run.stderr[:1600])
    output = json.loads(run.stdout)
    return output["plans"]["published:" + PROVIDER]


old = plan(sys.argv[1], SCRIPT, [prior(SCRIPT), prior(DOC)])
new = plan(sys.argv[2], SCRIPT, [prior(SCRIPT), prior(DOC)])
assert old["postExhaustionStrategyProfile"] == CONTINUE, (
    "Historical misselection must be reproduced", old
)
assert new["postExhaustionStrategyProfile"] != CONTINUE, new
assert new.get("learningPreferredFallbackProfile") != CONTINUE, new
assert new.get("learningPreferredSelected") is False, new
# The new guard is causal/one-handoff scoped. After actual script fetches,
# the next explicitly requested continuation must still be executable.
explicit = plan(sys.argv[2], CONTINUE, [])
assert explicit["postExhaustionStrategyProfile"] == CONTINUE, explicit
assert explicit.get("learningPreferredSelected") is True, explicit
assert new.get("publicationAllowed") is not True
assert explicit.get("publicationAllowed") is not True
print("FIELD_TESTBENCH_CAUSAL_PREREQUISITE "
      "old_unfetched_script_wrong_continuation=true "
      "new_unfetched_script_continuation_blocked=true "
      "explicit_witnessed_continuation_selectable=true "
      "provider_mutations=0 native_playback_verified=0")
