#!/usr/bin/env python3
"""Independent pinned Brain-LLM pre/post Cortflix executed-reader memory bridge.

Read-only source snapshots execute in isolated interpreter processes so no
Python-module import cache can disguise a stale adapter. Only sanitized
aggregate counters are passed. Zero provider/media authority.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "sources/brain-llm-old-reader-context"
NEW = ROOT / "sources/brain-llm-new-reader-context"
CODE = r'''
import json
from niakvio_brain_llm.niakvio_adapter import _provider_negative_memory
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.prompting import compact_request

row = {
 "providerId": "corsflix",
 "profile": "external_player_script_request_bootstrap_v1",
 "failureClass": "media_extraction_gap",
 "lastOutcome": "executed_inconclusive",
 "lastReason": "external_script_src_unavailable_at_executed_reader_frontier",
 "executionObserved": True,
 "causalExerciseObserved": False,
 "networkExecutionSummary": {
   "providerRequestCount": 54,
   "successfulProviderRequestCount": 53,
   "successfulPlayerResponseCount": 1,
   "playerScriptResourceCount": 2,
   "playerExternalScriptTagsSeenCount": 9,
   "playerExternalScriptSrcMissingCount": 9,
   "playerExternalScriptSrcSeenCount": 0,
   "playerExternalScriptCandidatesEmptyCount": 9,
   "playerExternalScriptFetchAttemptedCount": 0,
   "rawBody": "NEVER_EXPOSE_SECRET",
 },
 "networkExecutionDelta": {
   "providerRequestDelta": 0,
   "playerExternalScriptSrcMissingDelta": 9,
   "playerExternalScriptFetchAttemptedDelta": 0,
 },
}
projected = _provider_negative_memory({"entries": [row]}, "corsflix")
assert len(projected)==1
req = RepairRequest(
 provider_id="corsflix", failure_class="media_extraction_gap",
 advisor_only=True, provider_context={"advisor_experiment_history": projected},
)
compact=compact_request(req,high_confidence=True,mutation_allowed=False)
assert "NEVER_EXPOSE_SECRET" not in json.dumps(compact)
summary=compact["provider_context"]["advisor_experiment_history"][-1]["networkExecutionSummary"]
print(json.dumps({"summary": summary, "reason": projected[0]["lastReason"],
                  "exercised":projected[0]["causalExerciseObserved"]}))
'''

def run(root: Path):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(root/"src")
    result=subprocess.run(
        [sys.executable, "-c", CODE], cwd=ROOT, env=env,
        capture_output=True, text=True, timeout=30, check=True,
    )
    return json.loads(result.stdout.strip())

old=run(OLD)
new=run(NEW)
old_summary=old["summary"]
new_summary=new["summary"]
assert "readerScriptFrontier" not in old_summary, old_summary
assert "playerExternalScriptTagsSeenCount" not in old_summary, old_summary
assert new_summary["readerScriptFrontier"]=="selected-script-scan-no-src-no-fetch"
assert new_summary["readerScriptResourceAttribution"]=="aggregate-resources-not-proven-in-selected-reader"
assert new_summary["playerExternalScriptTagsSeenCount"]==9
assert new_summary["playerExternalScriptSrcMissingCount"]==9
assert new_summary["playerExternalScriptSrcSeenCount"]==0
assert new_summary["playerExternalScriptFetchAttemptedCount"]==0
assert new_summary["playerScriptResourceCount"]==2
assert new["exercised"] is False
assert old["reason"]==new["reason"]=="external_script_src_unavailable_at_executed_reader_frontier"
print(
 "FIELD_TESTBENCH_BRAIN_LLM_READER_SOURCE "
 "old_reader_counters_lost=true new_reader_counters_in_qwen_prompt=true "
 "selected_src=0 aggregate_other_src_resources=2 exact_frontier_scope=true "
 "private_data=false mutation_authority=false media_proof=false"
)
