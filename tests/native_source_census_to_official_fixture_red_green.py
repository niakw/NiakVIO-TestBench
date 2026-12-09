#!/usr/bin/env python3
"""Independent real-Census proof that native retests use exact positive work."""
from __future__ import annotations
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
assert len(sys.argv)==3,"usage: test.py <old root> <new root>"
old=Path(sys.argv[1]).resolve()
new=Path(sys.argv[2]).resolve()
legacy=(old/"scripts/run_native_corpus_tv_suite.sh").read_text(encoding="utf-8")
assert "NATIVE_ROTATING_PER_LANE=2" in legacy
assert "DEFAULT_FIXTURES=()" in legacy
assert "sourceCensusRunId" not in legacy
assert "identityProofFamily" not in legacy
sys.path.insert(0,str(new/"scripts"))
spec=importlib.util.spec_from_file_location(
    "native_work_source_pinned",new/"scripts/compile_source_pinned_native_identity_replay.py"
)
assert spec and spec.loader
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
status=json.loads((new/"automation/provider-census-status.json").read_text(encoding="utf-8"))
trigger=json.loads((new/".github/triggers/native-source-identity-replay.json").read_text(encoding="utf-8"))
source_path=new/"automation"/f"current-bytes-full-provider-census-{trigger['sourceCensusRunId']}.json"
source=json.loads(source_path.read_text(encoding="utf-8"))
overrides=json.loads((new/"provider-overrides.json").read_text(encoding="utf-8"))
assert status["runId"]==trigger["sourceCensusRunId"]=="48230449302"
proof=mod.compile_targets(status,source,trigger,overrides,source_path)
work={(r["provider"],r["lane"]):r["fixture"] for r in proof["tasks"]}
assert work=={
    ("nakios","movie"):"mon-ninja-et-moi-3",
    ("movix-fr","movie"):"health-movie-577922",
    ("zone-streaming","tv"):"the-queen-s-gambit-2020-s01e01",
    ("neko-sama","anime"):"high-school-of-the-dead-2010-s01e01",
    ("papadustream","tv"):"health-tv-1396-s1e1",
},work
assert proof["taskCount"]==5 and proof["providerCount"]==5
assert len({r["lane"] for r in proof["tasks"]})==3
assert proof["nativeDecodedCount"] is None
assert proof["proofAuthority"] is False
assert proof["publicationAuthority"] is False
assert proof["providerMutationAuthority"] is False
assert all(r["requiresOfficialNativeDecode"] and r["requiresCorrectWork"]
           and r["sourceFixtureTmdbId"] for r in proof["tasks"])
def reject(raw=source,request=trigger,state=status,path=source_path):
    try:
        mod.compile_targets(state,raw,request,overrides,path)
    except ValueError:
        return
    raise AssertionError("independent source witness unexpectedly accepted forged native work")
reject(state={**status,"runId":"10000000000"})
reject(path=Path("current-bytes-full-provider-census-00000000000.json"))
reject(request={**trigger,"targetTasks":[{"provider":"castle","lane":"movie"}]})
reject(request={**trigger,"targetTasks":[{"provider":"nakios","lane":"tv"}]})
reject(request={**trigger,"targetTasks":trigger["targetTasks"]*2})
reject(request={**trigger,"maxNativeTasks":9})
for mutation in ("wrong_content","no_streams","playable_verified"):
    cloned=copy.deepcopy(source)
    raw=next(x for x in cloned["rows"] if x.get("provider_id")=="nakios"
             and x.get("semantic_type")=="movie")
    raw["status"]=mutation
    reject(raw=cloned)
for field,value in (("title","Wrong movie"),("tmdbId","0"),("season",2)):
    cloned=copy.deepcopy(source)
    raw=next(x for x in cloned["rows"] if x.get("provider_id")=="nakios"
             and x.get("semantic_type")=="movie")
    raw["samples"][0]["fixture"][field]=value
    reject(raw=cloned)
cloned=copy.deepcopy(status)
row=next(x for x in cloned["providers"] if x.get("provider")=="nakios")
row["testedThisRun"]=False
reject(state=cloned)
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)/"source-to-native.json"
    proc=subprocess.run([
        sys.executable,str(new/"scripts/compile_source_pinned_native_identity_replay.py"),
        "--status",str(new/"automation/provider-census-status.json"),
        "--source-census",str(source_path),
        "--trigger",str(new/".github/triggers/native-source-identity-replay.json"),
        "--overrides",str(new/"provider-overrides.json"),
        "--output",str(dest),
    ],text=True,capture_output=True,check=True,timeout=45)
    assert "identity_proven=false" in proc.stdout
    assert "native_decoded=false" in proc.stdout
    assert json.loads(dest.read_text(encoding="utf-8"))==proof
print("FIELD_TESTBENCH_SOURCE_TO_OFFICIAL_FIXTURE"
      " old_broad_rotating_not_same_work=true"
      " new_real_source_positive=5 lanes=3"
      " source_sample_exact_join=true"
      " stale_wrong_disabled_duplicated_rejected=true"
      " independent_native_certifications=0")
