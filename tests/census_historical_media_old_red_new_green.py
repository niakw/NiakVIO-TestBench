#!/usr/bin/env python3
"""Independent source-pinned Census history regression and real 13-v-11 replay."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

old = Path(sys.argv[1]).resolve()
new = Path(sys.argv[2]).resolve()
assert old.is_dir() and new.is_dir()
probe = r'''
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "scripts"))
from render_provider_census_status import build_status_rows, media_evidence_summary
base = {"runId": "123", "triggerSha": "1"*40, "providers": [
  {"provider": "film-a", "declaredLanes": ["movie"], "currentVerifiedLanes": [],
   "latestLaneVerdicts": ["movie=playable_unverified/provider_returned_streams"],
   "mediaEvidenceFresh": True},
  {"provider": "anime-b", "declaredLanes": ["anime"], "currentVerifiedLanes": [],
   "latestLaneVerdicts": ["anime=playable_unverified/provider_returned_streams"],
   "mediaEvidenceFresh": True},
]}
report = {"provider_count":2,"rows":[
  {"provider_id":"film-a","semantic_type":"movie","status":"timeout","verified":0,
   "contradictions":0,"debug_stage":"timeout"},
  {"provider_id":"anime-b","semantic_type":"anime","status":"timeout","verified":0,
   "contradictions":0,"debug_stage":"timeout"},
]}
rows = build_status_rows(report, {}, base, current_catalogue_ids={"film-a","anime-b"})
by={r["provider"]:r for r in rows}
s=media_evidence_summary(rows, {"film-a","anime-b"})
print(json.dumps({
 "positive": s["mediaPositiveCount"],
 "partial":s["mediaResponsePartialOkCount"],
 "fresh":s["mediaPositiveFreshCount"],
 "film":by["film-a"]["mediaPositiveLanes"],
 "anime":by["anime-b"]["mediaPositiveLanes"],
 "verdicts":by["film-a"]["latestLaneVerdicts"],
}))
'''
def run_proof(root):
    p = subprocess.run([sys.executable, "-c", probe, str(root)], cwd=root,
                       text=True, capture_output=True)
    if p.returncode:
        raise AssertionError(f"{root} failed: {p.stderr}")
    return json.loads(p.stdout)

broken=run_proof(old)
fixed=run_proof(new)
assert broken["positive"] == 0 and broken["partial"] == 0, broken
assert broken["film"] == broken["anime"] == [], broken
assert fixed["positive"] == 2 and fixed["partial"] == 2, fixed
assert fixed["fresh"] == 0, fixed
assert fixed["film"] == ["movie"] and fixed["anime"] == ["anime"], fixed
assert fixed["verdicts"] == broken["verdicts"] == ["movie=timeout"], (broken, fixed)

res = subprocess.run(
    [sys.executable, str(new / "tests" / "provider_census_historical_media_attribution_test.py")],
    cwd=new, text=True, capture_output=True,
)
assert res.returncode == 0, res.stdout + res.stderr
assert "projection_idempotent=true" in res.stdout, res.stdout

real = r'''
import copy, json, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/"scripts"))
from project_provider_census_media_status import project
state=json.loads((root/"automation/provider-census-status.json").read_text())
seed=json.loads((root/"automation/provider-census-media-history.json").read_text())
before=copy.deepcopy(state)
assert state["mediaEvidence"]["mediaPositiveCount"] == 11, state["mediaEvidence"]
oldmov={r["provider"]:r for r in state["providers"]}
assert oldmov["movix-fr"]["mediaPositiveLanes"] == []
assert oldmov["nakios"]["mediaPositiveLanes"] == []
out=project(state,seed)
summary=out["mediaEvidence"]
by={r["provider"]:r for r in out["providers"]}
assert summary["mediaPositiveCount"] == 13, summary
assert summary["mediaResponseFullOkCount"] == 5, summary
assert summary["mediaResponsePartialOkCount"] == 8, summary
assert set(summary["mediaPositiveProviders"]) - set(before["mediaPositiveProviders"]) == {"movix-fr","nakios"}
for pid in ("movix-fr","nakios"):
  assert by[pid]["mediaPositiveLanes"] == ["movie"], by[pid]
  assert by[pid]["mediaLatestPositiveLanes"] == [], by[pid]
  assert by[pid]["mediaResponseTier"] == "PARTIAL OK", by[pid]
  assert "movie=timeout" in by[pid]["latestLaneVerdicts"], by[pid]
  assert by[pid]["mediaEvidenceFresh"] is False
  assert by[pid]["mediaLastObservedWitnesses"][0]["snapshotRunId"] == "48230449302"
assert out["counts"] == before["counts"]
assert out["repairQueue"] == before["repairQueue"]
assert out["brainQueue"] == before["brainQueue"]
assert [x["latestLaneVerdicts"] for x in out["providers"]] == [x["latestLaneVerdicts"] for x in before["providers"]]
assert project(copy.deepcopy(out),seed) == out
print("FIELD_TESTBENCH_REAL_CENSUS_HISTORY old_positive=11 new_last_recorded=13 new_full=5 new_partial=8 recovered=movix-fr,nakios latest_verdicts_immutable=true source_pinned=true native_decoding=false repairs=0")
'''
r=subprocess.run([sys.executable,"-c",real,str(new)], cwd=new,text=True,capture_output=True)
assert r.returncode==0, r.stdout + r.stderr
assert "new_last_recorded=13" in r.stdout, r.stdout
print("FIELD_TESTBENCH_CENSUS_MEDIA_HISTORY_OLD_RED_NEW_GREEN "
      "old_timeout_erases=2 fixed_timeout_preserves=2 "
      "media_projection_fixture=true real_census_replayed=true "
      "source_pinned=true proof_authority=false native_playback=false certified_repairs=0")
print(r.stdout.strip().splitlines()[-1])
