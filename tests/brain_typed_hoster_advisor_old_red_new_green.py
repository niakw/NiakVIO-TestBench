#!/usr/bin/env python3
"""Independent pinned before/after Brain LLM typed hoster evidence into advisor.

Only synthetic numerical telemetry is supplied. No raw media, private URLs or
provider-network access. An advisor datum is never functional media proof.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "sources/brain-llm-pre-typed-hoster"
NEW = ROOT / "sources/brain-llm-typed-hoster-advisor"
CODE = r'''
import json
from niakvio_brain_llm.niakvio_adapter import _provider_negative_memory
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.prompting import compact_request

row = {
 "providerId": "synthetic-hoster",
 "profile": "typed_hoster_videojs_lego_v1",
 "failureClass": "media_extraction_gap",
 "lastOutcome": "executed_inconclusive",
 "lastReason": "typed_hoster_media_probe_produced_advisory_only",
 "executionObserved": True,
 "causalExerciseObserved": True,
 "networkExecutionSummary": {
   "providerRequestCount": 4,
   "successfulProviderRequestCount": 3,
   "networkFailureCount": 1,
   "playerTypedHosterTerminalCount": 2,
   "playerTypedHosterReaderTerminalCount": 1,
   "playerExternalScriptTagsSeenCount": 0,
   "rawUrl": "https://private.example/film?token=DO_NOT_KEEP",
 },
 "networkExecutionDelta": {
   "providerRequestDelta": 2,
   "successfulProviderRequestDelta": 1,
   "networkFailureDelta": 0,
   "stageRankDelta": 1,
   "playerTypedHosterTerminalDelta": 2,
   "playerTypedHosterReaderTerminalDelta": 1,
   "signedMediaUrl": "https://private.example/master.m3u8?secret=DO_NOT_KEEP",
 },
}
projected = _provider_negative_memory({"entries": [row]}, "synthetic-hoster")
assert len(projected)==1
req = RepairRequest(
 provider_id="synthetic-hoster", failure_class="media_extraction_gap",
 advisor_only=True, provider_context={"advisor_experiment_history": projected},
)
compact=compact_request(req,high_confidence=True,mutation_allowed=False)
blob=json.dumps(compact)
assert "DO_NOT_KEEP" not in blob and "private.example" not in blob
record=compact["provider_context"]["advisor_experiment_history"][-1]
print(json.dumps({
 "summary": record.get("networkExecutionSummary",{}),
 "delta": record.get("networkExecutionDelta",{}),
 "reason":record.get("lastReason"),
 "status":record.get("lastOutcome"),
 "safe":True,
}))
'''
def run(root: Path) -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src")
    proc = subprocess.run(
        [sys.executable, "-c", CODE], cwd=ROOT, env=env,
        text=True, capture_output=True, timeout=30, check=True,
    )
    return json.loads(proc.stdout.strip())

old, new = run(OLD), run(NEW)
old_summary, new_summary = old["summary"], new["summary"]
old_delta, new_delta = old["delta"], new["delta"]
for field in ("playerTypedHosterTerminalCount", "playerTypedHosterReaderTerminalCount"):
    assert field not in old_summary, (field, old_summary)
for field in ("playerTypedHosterTerminalDelta", "playerTypedHosterReaderTerminalDelta"):
    assert field not in old_delta, (field, old_delta)
assert new_summary["playerTypedHosterTerminalCount"] == 2, new
assert new_summary["playerTypedHosterReaderTerminalCount"] == 1, new
assert new_delta["playerTypedHosterTerminalDelta"] == 2, new
assert new_delta["playerTypedHosterReaderTerminalDelta"] == 1, new
assert old["status"]==new["status"]=="executed_inconclusive"
assert old["reason"]==new["reason"]=="typed_hoster_media_probe_produced_advisory_only"
assert old["safe"] is new["safe"] is True
assert not any("private.example" in json.dumps(x) for x in (old,new))
print("FIELD_TESTBENCH_BRAIN_TYPED_HOSTER old_advisor_evidence=0 new_advisor_evidence=2 counters_and_deltas=true private_urls=0 materialized_repair=0 decoded_media=0 publication=false")
