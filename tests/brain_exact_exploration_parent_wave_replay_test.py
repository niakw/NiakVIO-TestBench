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
