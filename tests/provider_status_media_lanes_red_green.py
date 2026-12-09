#!/usr/bin/env python3
"""Independent source-pinned status comparison on mixed real-world lane signatures."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: status_test.py OLD_RENDERER NEW_RENDERER"


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(file).resolve())
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


old = load("old_provider_census", sys.argv[1])
new = load("new_provider_census", sys.argv[2])
report = {"provider_count": 4, "rows": [
    {"provider_id": "nakios-case", "semantic_type": "movie",
     "status": "playable_unverified", "verified": 0, "playable": 1,
     "contradictions": 0, "debug_stage": "provider_returned_streams"},
    {"provider_id": "nakios-case", "semantic_type": "tv",
     "status": "no_streams", "verified": 0, "contradictions": 0,
     "debug_stage": "gate_runtime_plan_missing"},
    {"provider_id": "kurage-case", "semantic_type": "anime",
     "status": "playable_unverified", "verified": 0, "playable": 1,
     "contradictions": 0, "debug_stage": "provider_returned_streams"},
    {"provider_id": "full-case", "semantic_type": "tv",
     "status": "playable_verified", "verified": 1,
     "contradictions": 0, "debug_stage": "provider_returned_streams"},
    {"provider_id": "disabled-case", "semantic_type": "anime",
     "status": "playable_unverified", "verified": 0, "playable": 1,
     "contradictions": 0, "debug_stage": "provider_returned_streams"},
]}
authority = {"providers": [
    {"provider": "disabled-case", "action": "KEEP_DISABLED",
     "authorityClass": "disabled", "repairEligible": False},
]}
baseline = {"providers": [{
    "provider": "carried-case", "status": "PROOF REFRESH REQUIRED",
    "declaredLanes": ["movie"], "currentVerifiedLanes": [],
    "latestLaneVerdicts": ["movie=playable_unverified/provider_returned_streams"],
    "brainCheckRequired": False, "repairEligible": False,
}]}

prev = {r["provider"]: r for r in old.build_status_rows(
    report, {}, baseline, authority_status=authority)}
now_rows = new.build_status_rows(
    report, {}, baseline, authority_status=authority)
now = {r["provider"]: r for r in now_rows}
assert prev["nakios-case"]["status"] == now["nakios-case"]["status"] == "PROVIDER JS BROKEN"
assert "mediaPositiveLanes" not in prev["nakios-case"]
assert "identityPendingLanes" not in prev["kurage-case"]
assert now["nakios-case"]["mediaPositiveLanes"] == ["movie"], now
assert now["nakios-case"]["identityPendingLanes"] == ["movie"], now
assert now["kurage-case"]["mediaPositiveLanes"] == ["anime"]
assert now["kurage-case"]["repairEligible"] is False
assert now["carried-case"]["mediaEvidenceFresh"] is False
assert now["full-case"]["currentVerifiedLanes"] == ["tv"]
assert now["disabled-case"]["status"] == "DISABLED"
ledger = new.media_evidence_summary(now_rows)
assert ledger["mediaPositiveCount"] == 4, ledger
assert ledger["mediaPositiveFreshCount"] == 3, ledger
assert ledger["mediaIdentityPendingQueue"] == [
    "carried-case", "kurage-case", "nakios-case"
], ledger
assert ledger["nativeDecodedCount"] is None
assert ledger["repairAuthority"] is False
assert prev["full-case"]["currentVerifiedLanes"] == now["full-case"]["currentVerifiedLanes"]
print("FIELD_TESTBENCH_PROVIDER_MEDIA_STATE "
      "old_mixed_media_lost=true new_media_positive=4 "
      "new_fresh=3 new_identity_pending=3 disabled_excluded=true "
      "repair_statuses_unchanged=true native_decoding_unproven=true")
