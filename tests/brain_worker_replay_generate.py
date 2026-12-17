#!/usr/bin/env python3
"""Controlled fixture only: actual Brain diagnosis -> plan -> executable JS.
No production publication, credentials, LLM or real provider network.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root, parent, target = map(lambda x: Path(x).resolve(), sys.argv[1:4])
sys.path.insert(0, str(root / "scripts"))
import deep_repair_loop as deep
import brain_repair_runtime as brain
from brain_causal_followup import player_response_followup
from adaptive_runtime import runtime_repair as runtime
from adaptive_runtime import runtime_recovery_generator as generator

observed = json.load(sys.stdin)
provider = "controlled-replay-lab"
key = "published:" + provider
origin = "https://fixture.example.test"
old = observed["before"]
baseline = observed["baseline"]
assert old["ok"] and baseline["ok"]
assert old["stream_count"] == baseline["stream_count"] == 0
assert not old["network_observations"]
def health(worker):
    test = {**worker, "fixture": {"category": "movie"},
            "failure_class": "content_lookup_completed_no_streams",
            "streams_returned": worker["stream_count"], "streams_playable": 0}
    return {"status": "no_streams", "evidence": {"streams_returned": 0,
            "streams_playable": 0}, "tests": [test]}
before, current = health(old), health(baseline)
summary = deep.sanitized_network_execution_summary(current)
delta = deep.sanitized_network_execution_delta(before, current)
assert summary["successfulPlayerResponseCount"] == 1, summary
assert summary["playerResponseKinds"] == ["json"], summary
digest = hashlib.sha256(parent.read_bytes()).hexdigest()
# This prior is a controlled executed fixture transition, not a production
# generated predecessor or a fabricated persisted provider experience.
hint = player_response_followup([{
    "providerId": provider, "profile": "controlled_fixture_probe_v1",
    "parentArtifactSha256": digest, "failureClass": "chain_terminal_gap",
    "executionObserved": True, "causalExerciseObserved": True,
    "lastOutcome": "exploration_progress_nonpublishable",
    "networkExecutionSummary": summary, "networkExecutionDelta": delta,
}], provider)
assert hint and hint["profile"] == "media_response_shape_inference_v1", hint
assert hint["proofAuthority"] is False and hint["publicationAuthority"] is False
payload = {
    "mode": "learning", "explorationChain": True,
    "learningPreferredStrategy": hint["profile"],
    "learningPreferredFailureClass": hint["failureClass"],
    "policy": {"production": {"maxHypotheses": 3, "maxMutationsPerProvider": 2,
        "maxRepeatedSignature": 2, "maxGeneratedBytesPerProvider": 250000,
        "maxElapsedMsPerProvider": 45000},
        "skillMaturity": {"trustedSuccesses": 3, "trustedProviders": 2, "minimumConfidence": 0.8}},
    "negativeMemory": [], "learnedSkills": {}, "llmGuidance": [],
    "items": [{"key": key, "candidate": {
        "canonical_id": provider, "parentArtifactSha256": digest,
        "parentAuthority": "sandbox-cross-wave-nonpublishable",
        "metadata": {"supportedTypes": ["movie"]},
        "censusPrior": {"status": "CHAIN REACHED"},
    }, "result": brain._planner_result(current), "state": {}}],
}
p = subprocess.run(["node", str(root / "engine_v2/scripts/plan-repairs.mjs")],
    cwd=root, input=json.dumps(payload), text=True, capture_output=True, timeout=30)
assert p.returncode == 0, p.stderr[-3000:]
plan = json.loads(p.stdout)["plans"][key]
assert plan["learningPreferredSelected"] is True, plan
assert plan["postExhaustionStrategyProfile"] == hint["profile"], plan
snapshot = brain._plan_snapshot(plan)
options = runtime._adaptive_runtime_options({
    "canonical_id": provider,
    "metadata": {"name": "Owned Replay Lab", "baseUrl": origin, "supportedTypes": ["movie"]},
    "censusPrior": {"status": "CHAIN REACHED"},
    "brain_repair_plan": snapshot,
}, {"provider_patches": {provider: {"official_site": origin,
        "documented_routes": ["/player/{id}"]}},
    "provider_capabilities": {provider: {"strategy": "html_scraper", "catalogue_types": ["movie"]}}})
assert options and options["new_strategy_id"] == hint["profile"], options
assert options["runtime_response_salvage"] is True
source = generator.apply(parent.read_text(encoding="utf-8"), options)
assert source != parent.read_text(encoding="utf-8")
assert hint["profile"] in source
target.write_text(source, encoding="utf-8")
subprocess.run(["node", "--check", str(target)], check=True, timeout=20)
print(json.dumps({"profile": hint["profile"], "observedPlayerResponses": 1,
    "sourceShape": "json", "parentSha256": digest,
    "candidateSha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    "plannerSelected": True, "generated": True, "compiled": True,
    "llmGenerated": False, "publicationAuthority": False}, sort_keys=True))
