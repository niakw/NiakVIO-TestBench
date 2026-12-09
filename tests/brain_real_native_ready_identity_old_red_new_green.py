#!/usr/bin/env python3
"""Independent real NiakVIO ledger -> OLD Brain skip vs NEW identity route.

Exact GitHub checkout refs are imposed by the workflow. No emulator, provider
requests, network media or publication writes. Uses actual sanitized native
source-pinned rows, their byte digests, work coordinates and fixed proof flags.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

assert len(sys.argv) == 4, "usage: test.py <old-brain> <new-brain> <niakvio>"
old,new,app = (Path(arg).resolve() for arg in sys.argv[1:])
ledger_path=app/"automation/brain-android-tv-emulator-history.json"
ledger=json.loads(ledger_path.read_text(encoding="utf-8"))
assert ledger["schemaVersion"] == 1
assert ledger["authority"] == "official-android-tv-emulator-diagnostic-only"
assert all(ledger[x] is False for x in (
    "proofAuthority","nativePlaybackAuthority","publicationAuthority",
    "providerMutationAuthority",
))
targets={
    "neko-sama": ("48239911961","high-school-of-the-dead-2010-s01e01","anime"),
    "purstream": ("48240181560","health-movie-157336","movie"),
}
rows=[]
for provider,(run,fixture,lane) in targets.items():
    exact=[x for x in ledger["rows"]
           if x.get("provider")==provider
           and str(x.get("nativeRunId"))==run
           and x.get("fixture")==fixture and x.get("requestType")==lane]
    assert len(exact)==1, (provider,len(exact))
    row=exact[0]
    assert row["nativeReaderStage"]=="hls_ready_identity_unverified"
    assert row["playerStates"]==["ready"]
    assert row["appSelected"] is True
    assert row["nativeExtractionPositiveObserved"] is True
    assert row["nativeExtractionZeroObserved"] is False
    assert len(row["providerArtifactSha256"])==64
    assert len(row["sourceNiakvioSha"])==40
    assert all(row[k] is False for k in (
        "proofAuthority","nativePlaybackAuthority","publicationAuthority",
        "providerMutationAuthority"))
    rows.append(row)

probe=r"""
import json,sys
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.niakvio_adapter import _provider_android_tv_emulator_observations
from niakvio_brain_llm.routing import route_request
payload=json.loads(sys.stdin.read())
results=[]
for item in payload['rows']:
    provider=item['provider']
    data={**payload['head'],'rows':[item]}
    obs=_provider_android_tv_emulator_observations(
        data,provider,current_bundle_sha256=item['providerArtifactSha256'],
        active_manifest_scopes=[item['manifestScope']])
    if len(obs)!=1: raise ValueError(f"{provider}: source scope not projected")
    row=obs[0]
    decision=route_request(RepairRequest(
        provider_id=provider,status="PARTIAL OK",failure_class="healthy",
        observations=[{"source":"official-android-tv-emulator","value":row}],
    ))
    results.append({
        "provider":provider,"stage":row.get("nativeReaderStage","not_observed"),
        "mode":decision.mode,"strategy":decision.strategy,
        "allowed_mutations":decision.allowed_mutations,
        "requires_llm":decision.requires_llm,
        "run":row["sourceRunId"],"source":row["sourceNiakvioSha"],
        "repairAuthority":row["providerMutationAuthority"],
        "proofAuthority":row["nativePlaybackAuthority"],
        "sensitiveBytesRetained": "https://" in json.dumps(row),
    })
print(json.dumps(results,separators=(',',':'),sort_keys=True))
"""

def execute(directory):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(directory/"src")
    proc=subprocess.run([sys.executable,"-c",probe],input=json.dumps({
        "head":{k:ledger[k] for k in (
            "schemaVersion","authority","primaryClient","proofAuthority",
            "publicationAuthority","nativePlaybackAuthority","providerMutationAuthority")},
        "rows":rows,
    }),cwd=directory,env=env,text=True,capture_output=True,timeout=40)
    assert proc.returncode==0,(directory,proc.stdout,proc.stderr)
    return {x['provider']:x for x in json.loads(proc.stdout)}

old_r,new_r=execute(old),execute(new)
assert old_r["neko-sama"]["mode"]=="skip",old_r
assert old_r["neko-sama"]["stage"]=="not_observed",old_r
assert new_r["neko-sama"]["mode"]=="probe",new_r
assert new_r["neko-sama"]["stage"]=="hls_ready_identity_unverified",new_r
assert new_r["neko-sama"]["strategy"]=="verify_provider_owned_episode_season_coordinates",new_r
assert new_r["purstream"]["mode"]=="probe",new_r
assert new_r["purstream"]["strategy"]=="verify_provider_owned_movie_title_runtime_provenance",new_r
assert new_r["purstream"]["stage"]=="hls_ready_identity_unverified",new_r
for provider in targets:
    result=new_r[provider]
    assert result["allowed_mutations"]==[]
    assert result["requires_llm"] is False
    assert result["repairAuthority"] is False
    assert result["proofAuthority"] is False
    assert result["sensitiveBytesRetained"] is False
    assert result["source"]==next(x["sourceNiakvioSha"] for x in rows if x["provider"]==provider)
    assert result["run"]==next(str(x["nativeRunId"]) for x in rows if x["provider"]==provider)

print("FIELD_TESTBENCH_REAL_TV_IDENTITY_FAMILY "
      "old_anime_wrongly_skipped=true new_anime_episode_proof_routed=true "
      "new_movie_title_proof_routed=true actual_nuvio_runs=2 "
      "reader_ready_is_not_identity=true provider_mutations=0 "
      "certified_playbacks=0 repair_count=0")
