#!/usr/bin/env python3
"""Independent old/red new/green for ten-provider Fast Repair evidence continuity.

Source checkout is exact-pinned by the workflow. Tests negative-only memory
preservation, not stream extraction or successful reader playback.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: witness.py OLD_NIAKVIO_ROOT NEW_NIAKVIO_ROOT"
old = Path(sys.argv[1]).resolve()
new = Path(sys.argv[2]).resolve()
rel = Path(".github/workflows/provider-repair-learn-handoff.yml")
old_yaml = (old / rel).read_text(encoding="utf-8")
new_yaml = (new / rel).read_text(encoding="utf-8")
assert "merge_completed_fast_repair_experiments.py" not in old_yaml
assert "merge_completed_fast_repair_experiments.py" in new_yaml
assert "source_workflow" in new_yaml and "source_sha" in new_yaml
assert "git merge-base --is-ancestor" in new_yaml
assert "git diff --quiet" in new_yaml
assert "automation/brain-repair-memory.json" in new_yaml
assert "automation/provider-repair-learn-handoff-v1.json" in new_yaml
assert "publication_authority=false" in new_yaml
test = new / "tests/merge_completed_fast_repair_experiments_test.py"
assert test.is_file()
subprocess.run([sys.executable, str(test)], cwd=new, check=True)

# The complete actual selected set, not just three repeat providers:
selected = [
    "67movies", "anikototv", "anime-sama", "corsflix", "french-anime",
    "frenchstream", "moiflix", "nakios", "primewire", "shuttletv",
]
assert len(selected) == len(set(selected)) == 10
sys.path.insert(0, str(new / "scripts"))
from merge_completed_fast_repair_experiments import merge_completed_run


def negative(provider: str, *, failures=1, ran=True, causal=True, result="rejected"):
    return {
        "providerId": provider, "signature": "source-signature-" + provider,
        "profile": "source-owned-terminal-contract-v1",
        "lastOutcome": result, "lastReason": "required_category_playable_proof",
        "executionObserved": ran, "causalExerciseObserved": causal,
        "failures": failures, "consecutiveFailures": failures, "successes": 0,
    }


source_base = {"schemaVersion": 1, "entries": [negative(p) for p in selected]}
after = {"schemaVersion": 1, "entries": [
    *[negative(p, failures=2) for p in selected[:6]],
    *[negative(p, failures=1) for p in selected[6:]],
]}
summary = {
    "repairRunId": "48298024623",
    "selectedProviders": selected, "validatedProviders": [],
    "publicationAllowed": False,
}
current = {"schemaVersion": 1, "entries": []}
merged, metrics = merge_completed_run(
    current, source_base, after, summary, {"repairQueue": selected},
    run_id="48298024623",
)
assert metrics["selected"] == metrics["eligible"] == 10, metrics
assert metrics["sourceNewExecuted"] == metrics["accepted"] == 6, metrics
assert {row["providerId"] for row in merged["entries"]} == set(selected[:6])
assert all(row["lastOutcome"] == "rejected" for row in merged["entries"])
assert "http" not in json.dumps(merged).lower()
print(
    "FIELD_TESTBENCH_FAST_REPAIR_MEMORY_HANDOFF old_red=true new_green=true "
    "source_selected=10 executed_new=6 accepted_negative=6 no_replay_for_unmodified=4 "
    "publication=false native_playback=false"
)
