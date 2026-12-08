#!/usr/bin/env python3
"""Real Fast frontier metadata + synthetic exact child replay on pinned Brain.

Historical Fast 48034118927: Corsflix captured a player-reaching child at the
final wave but was already marked Learning, so no next wave reused its bytes.
The generated JS in this regression is INERT, not archived provider code;
the production one-hop helper must enforce the same byte/authority contract.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"sources/brain-lineage/scripts/run_provider_brain_repair.py"
sys.path.insert(0,str(SCRIPT.parent))
spec=importlib.util.spec_from_file_location("brain_wave_source_pinned",SCRIPT)
assert spec and spec.loader
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

real_metadata={
 "sourceRunId":48034118927,
 "sourceArtifactZipSha256":"dde7a3e2eda4934fe57330d1de0c9f4c7114641ef558d457bb8723df1f2a4cc2",
 "sourceReportSha256":"4364bc4c2a51aadbd4048c3aa9d14426b113fc2de8cbb4baa471c889eb63cc09",
 "selectedProviders":["corsflix","primewire"],
 "acceptedRepairCount":0,
 "wave":2,"strictWaveCap":2,
 "deferredToLearning":["corsflix"],
 "captured":["corsflix"],
 "applied":[],
 "sourceStage":"player",
}
assert real_metadata["sourceRunId"]==48034118927
assert len(real_metadata["sourceArtifactZipSha256"])==64
assert real_metadata["captured"]==real_metadata["deferredToLearning"]
assert real_metadata["applied"]==[]
assert real_metadata["acceptedRepairCount"]==0

with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    prior=root/"wave2"
    after=root/"wave3"
    source_rel=Path("providers/runtime-repairs/fixture.js")
    payload=b"// inert synthetic player-frontier contract only\n"
    child_sha=hashlib.sha256(payload).hexdigest()
    (prior/source_rel).parent.mkdir(parents=True,exist_ok=True)
    (prior/source_rel).write_bytes(payload)
    registry=prior/"candidates.json"
    registry.write_text(json.dumps({"candidates":[{
      "key":"published:corsflix","canonical_id":"corsflix",
      "local_path":str(source_rel),"sha256":child_sha,
      "brain_exploration_parent":{
          "round":1,"reason":"sandbox_diagnostic_progress:player",
          "productionAccepted":False,
      },
    }]}))
    captured=mod.capture_cross_wave_exploration_parents(
      prior,registry,{"corsflix"},source_wave=2,
    )
    assert set(captured)=={"corsflix"}
    assert mod.replayable_next_wave_parents(
        {"corsflix"},captured,set(),wave=2,max_waves=2,
        budget_remaining_seconds=800,min_start_batch_seconds=120,
    )==set(), "the original two-wave caller cap stays respected"
    eligible=mod.replayable_next_wave_parents(
        {"corsflix"},captured,set(),wave=2,max_waves=3,
        budget_remaining_seconds=800,min_start_batch_seconds=120,
    )
    assert eligible=={"corsflix"}
    assert mod.replayable_next_wave_parents(
        {"corsflix"},captured,{"corsflix"},wave=2,max_waves=3,
        budget_remaining_seconds=800,min_start_batch_seconds=120,
    )==set()
    assert mod.replayable_next_wave_parents(
        {"corsflix"},captured,set(),wave=2,max_waves=3,
        budget_remaining_seconds=10,min_start_batch_seconds=120,
    )==set()
    baseline=Path("providers/corsflix.js")
    (after/baseline).parent.mkdir(parents=True,exist_ok=True)
    (after/baseline).write_bytes(b"// untouched synthetic published baseline\n")
    fresh=after/"candidates.json"
    fresh.write_text(json.dumps({"candidates":[{
      "key":"published:corsflix","canonical_id":"corsflix",
      "local_path":str(baseline),"sha256":hashlib.sha256((after/baseline).read_bytes()).hexdigest(),
    }]}))
    applied=mod.apply_cross_wave_exploration_parents(
       after,fresh,captured,sorted(eligible),target_wave=3,
    )
    assert applied==["corsflix"]
    retested=json.loads(fresh.read_text())["candidates"][0]
    assert retested["sha256"]==child_sha
    assert (after/source_rel).read_bytes()==payload
    assert retested["brain_cross_wave_exploration_parent"]=={
      "sourceWave":2,"targetWave":3,
      "sandboxOnly":True,"publicationAuthority":False,
      "requiresBaselineRetest":True,
    }
    assert not retested.get("provider_base_change_authorized")
    bad=json.loads(json.dumps(captured["corsflix"]["candidate"]))
    bad["sha256"]="0"*64
    tampered={"corsflix":{"candidate":bad,"bytes":payload}}
    assert mod.replayable_next_wave_parents(
       {"corsflix"},tampered,set(),wave=2,max_waves=3,
       budget_remaining_seconds=800,min_start_batch_seconds=120,
    )==set()

print(
  "FIELD_TESTBENCH_REAL_WAVE_PARENT source_fast=48034118927 "
  "captured_then_deferred=1 historical_replayed=0 "
  "synthetic_exact_sha_replay=1 caller_wave_cap_respected=true "
  "single_retest_only=true publication=false native_playback=false production_repairs=0"
)

# Real 48041565889 requested three waves but executed only two:
# wave 1 captured a Primewire player-reaching sandbox child, wave 2 visited
# Corsflix without progress, and the no-progress stop discarded Primewire's
# still-unreplayed candidate. Primewire was not deferred in wave 1, so a
# deferred-only retest scheduler cannot fix this actual case.
real_stall={
    "sourceRunId":48041565889,
    "sourceZipSha256":"b0c788cacbd48e6ed098336e479506bec1af5b8a0327de33d5b2dc33cf091669",
    "sourceReportSha256":"68e093c41a5e208c26f4a87b69f846528560fa02dd0079fcd39262c096a71f3a",
    "requestedWaves":3,"executedWaves":2,
    "captureWave":1,"capturedProvider":"primewire",
    "deferredInCaptureWave":[],
    "secondWaveProvider":"corsflix",
    "secondWaveProgress":0,
    "unvisitedAfterWave2":0,
    "realVideoProof":False,
}
assert real_stall["requestedWaves"]==3 and real_stall["executedWaves"]==2
assert real_stall["deferredInCaptureWave"]==[]
assert len(real_stall["sourceZipSha256"])==64
assert len(real_stall["sourceReportSha256"])==64
assert real_stall["realVideoProof"] is False
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    wave1=root/"wave1"
    wave3=root/"wave3"
    path=Path("providers/runtime-repairs/synthetic-primewire.js")
    payload=b"// inert synthetic cross-sibling player frontier\n"
    child_sha=hashlib.sha256(payload).hexdigest()
    (wave1/path).parent.mkdir(parents=True,exist_ok=True)
    (wave1/path).write_bytes(payload)
    register=wave1/"candidates.json"
    register.write_text(json.dumps({"candidates":[{
        "key":"published:primewire","canonical_id":"primewire",
        "sha256":child_sha,"local_path":str(path),
        "brain_exploration_parent":{
            "round":1,"productionAccepted":False,
            "reason":"sandbox_diagnostic_progress:provider-frontier:player,provider-requests",
        },
    }]}))
    carried=mod.capture_cross_wave_exploration_parents(
        wave1,register,{"primewire"},source_wave=1,
    )
    assert set(carried)=={"primewire"}
    deferred=set(real_stall["deferredInCaptureWave"])
    assert deferred==set(),deferred
    assert mod.replayable_next_wave_parents(
        set(carried),carried,set(),wave=1,max_waves=3,
        budget_remaining_seconds=800,min_start_batch_seconds=120,
    )=={"primewire"}, "captured-and-not-deferred must gain a pending slot"
    assert mod.repeated_wave_no_frontier(
        wave=2,remaining_count=2,unvisited_provider_count=0,
        accepted_count=0,exploration_progress_count=0,
        advisor_rotation_pending=False,observation_complete=True,
    ) is True, "the generic stalled guard must still flag no new observations"
    pending=mod.replayable_next_wave_parents(
        {"primewire"},carried,set(),wave=2,max_waves=3,
        budget_remaining_seconds=400,min_start_batch_seconds=120,
    )
    assert pending=={"primewire"},pending
    assert mod.replayable_next_wave_parents(
        {"primewire"},carried,set(),wave=2,max_waves=2,
        budget_remaining_seconds=400,min_start_batch_seconds=120,
    )==set(), "strict two-wave cap is final"
    assert mod.replayable_next_wave_parents(
        {"primewire"},carried,{"primewire"},wave=2,max_waves=3,
        budget_remaining_seconds=400,min_start_batch_seconds=120,
    )==set(), "one-hop replay limit"
    assert mod.replayable_next_wave_parents(
        {"primewire"},carried,set(),wave=2,max_waves=3,
        budget_remaining_seconds=10,min_start_batch_seconds=120,
    )==set(), "budget gate"
    src=SCRIPT.read_text(encoding="utf-8")
    assert "set(captured_carryover), captured_carryover, sandbox_exploration_replayed" in src
    assert "FIELD_PROVIDER_BRAIN_EXACT_PARENT_RETEST_ROTATION" in src
    assert src.index("elif exact_parent_retest_pending:") < src.index("elif stalled_frontier:")
    baseline=Path("providers/primewire.js")
    (wave3/baseline).parent.mkdir(parents=True,exist_ok=True)
    (wave3/baseline).write_bytes(b"// isolated original baseline\n")
    dst=wave3/"candidates.json"
    dst.write_text(json.dumps({"candidates":[{
      "key":"published:primewire","canonical_id":"primewire",
      "local_path":str(baseline),"sha256":hashlib.sha256((wave3/baseline).read_bytes()).hexdigest(),
    }]}))
    applied=mod.apply_cross_wave_exploration_parents(
        wave3,dst,carried,sorted(pending),target_wave=3,
    )
    assert applied==["primewire"],applied
    selected=json.loads(dst.read_text())["candidates"][0]
    assert selected["sha256"]==child_sha
    assert (wave3/path).read_bytes()==payload
    assert selected["brain_cross_wave_exploration_parent"]["requiresBaselineRetest"] is True
    assert selected["brain_cross_wave_exploration_parent"]["publicationAuthority"] is False

print(
  "FIELD_TESTBENCH_REAL_STALL_WAVE2 source_fast=48041565889 "
  "requested_waves=3 historic_executed_waves=2 captured_primewire_wave1=1 "
  "wave2_corsflix_progress=0 future_pending_replay=1 "
  "synthetic_wave3_rematerialized=true source_bytes_inert=true "
  "native_playback=false production_repairs=0"
)
