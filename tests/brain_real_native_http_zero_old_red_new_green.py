#!/usr/bin/env python3
"""Replay six actual source-pinned official NuvioTV HTTP-zero observations.

No emulator, site/media request, provider mutation or publication.
"""
import json, os, subprocess, sys
from pathlib import Path

assert len(sys.argv) == 4, "usage: replay.py <old-brain> <new-brain> <niakvio>"
old, new, niakvio = [Path(p).resolve() for p in sys.argv[1:]]
ledger = json.loads((niakvio/"automation/brain-android-tv-emulator-history.json").read_text())
assert ledger["schemaVersion"] == 1
assert ledger["authority"] == "official-android-tv-emulator-diagnostic-only"
assert all(ledger[k] is False for k in (
    "proofAuthority", "nativePlaybackAuthority",
    "publicationAuthority", "providerMutationAuthority",
))
targets = {
    "papadustream": ("48239923147", ["health-tv-1396-s1e1"], {"2xx"}),
    "zone-streaming": (
        "48239899535",
        ["the-queen-s-gambit-2020-s01e01", "the-flash-2014-s01e01",
         "the-boys-2019-s01e01", "the-100-2014-s01e01",
         "better-call-saul-2015-s01e01"], {"2xx", "4xx"},
    ),
}
rows = []
for provider, (run, fixtures, classes) in targets.items():
    for fixture in fixtures:
        matches = [r for r in ledger["rows"]
                   if r.get("provider") == provider
                   and str(r.get("nativeRunId")) == run
                   and r.get("fixture") == fixture and r.get("requestType") == "tv"]
        assert len(matches) == 1, (provider, fixture, len(matches))
        row = matches[0]
        assert row["appSelected"] is True
        assert row["readerEvidenceComplete"] is True
        assert row["nativeExtractionZeroObserved"] is True
        assert row["nativeExtractionPositiveObserved"] is False
        assert row["quickJsPhases"] == ["call", "result"]
        assert row["quickJsReturned"] == 0
        assert row["tvPromiseControl"] == "bridge_ok"
        assert set(row["nativeRuntimeUnattributedPhases"]) == {"fetch_status"}
        assert set(row["nativeRuntimeUnattributedHttpClasses"]) == classes
        assert len(row["providerArtifactSha256"]) == 64
        assert len(row["sourceNiakvioSha"]) == 40
        assert all(row[k] is False for k in (
            "proofAuthority", "nativePlaybackAuthority",
            "publicationAuthority", "providerMutationAuthority",
        ))
        rows.append(row)

probe = r"""
import json, sys
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.niakvio_adapter import _provider_android_tv_emulator_observations
from niakvio_brain_llm.routing import route_request
payload=json.loads(sys.stdin.read())
results=[]
for item in payload['rows']:
    obs=_provider_android_tv_emulator_observations(
        {**payload['head'], 'rows':[item]}, item['provider'],
        current_bundle_sha256=item['providerArtifactSha256'],
        active_manifest_scopes=[item['manifestScope']])
    if len(obs)!=1: raise ValueError('exact source/manifest not projected')
    row=obs[0]
    decision=route_request(RepairRequest(
        provider_id=item['provider'], status='PROOF REFRESH REQUIRED',
        failure_class='media_extraction_gap',
        allowed_mutations=['provider_patch','provider_bloc'],
        observations=[{'source':'official-android-tv-emulator','value':row}],
    ))
    results.append({
        'provider':item['provider'], 'fixture':item['fixture'],
        'strategy':decision.strategy, 'mode':decision.mode,
        'target_layer':decision.target_layer, 'requires_llm':decision.requires_llm,
        'allowed_mutations':decision.allowed_mutations,
        'run':row['sourceRunId'], 'source':row['sourceNiakvioSha'],
        'http_classes':row['nativeRuntimeUnattributedHttpClasses'],
        'status_phases':row['nativeRuntimeUnattributedPhases'],
        'proof':row['nativePlaybackAuthority'], 'publish':row['publicationAuthority'],
        'contains_url':'https://' in json.dumps(row),
    })
print(json.dumps(results,sort_keys=True))
"""

def execute(directory):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(directory/"src")
    process=subprocess.run([sys.executable,"-c",probe],input=json.dumps({
        "head":{k:ledger[k] for k in (
            "schemaVersion","authority","primaryClient","proofAuthority",
            "publicationAuthority","nativePlaybackAuthority",
            "providerMutationAuthority")},
        "rows":rows,
    }),cwd=directory,env=env,text=True,capture_output=True,timeout=60)
    assert process.returncode==0,(process.stdout,process.stderr)
    return {(r["provider"],r["fixture"]):r for r in json.loads(process.stdout)}

previous,corrected=execute(old),execute(new)
assert len(previous)==len(corrected)==6
expected={
    "papadustream":"discriminate_native_2xx_only_zero_by_response_shape",
    "zone-streaming":"discriminate_native_mixed_http_zero_by_request_stage",
}
for row in rows:
    key=row["provider"],row["fixture"]
    old_result,now=previous[key],corrected[key]
    assert old_result["strategy"]!=expected[row["provider"]],old_result
    assert now["strategy"]==expected[row["provider"]],now
    assert now["mode"]=="llm_diagnose" and now["target_layer"]=="unknown"
    assert now["requires_llm"] is True and now["allowed_mutations"]==[]
    assert now["http_classes"]==row["nativeRuntimeUnattributedHttpClasses"]
    assert now["status_phases"]==["fetch_status"]
    assert now["run"]==str(row["nativeRunId"])
    assert now["source"]==row["sourceNiakvioSha"]
    assert now["proof"] is False and now["publish"] is False
    assert now["contains_url"] is False
print("FIELD_TESTBENCH_REAL_TV_HTTP_ZERO old_without_discriminator=true "
      "new_distinct_status_families=true original_native_fixtures=6 "
      "providers=2 provider_mutations=0 certified_repairs=0")
