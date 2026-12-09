#!/usr/bin/env python3
"""Independent historical-native ledger replay through old vs new Brain.

The ledger is exactly source-pinned to NiakVIO's completed official NuvioTV
run 48256460354. Replay does NOT contact any site or execute player/provider.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

assert len(sys.argv)==4, "usage: script.py <ledger.json> <oldBrain> <newBrain>"
ledger_path,old,new=(Path(v).resolve() for v in sys.argv[1:])
report=json.loads(ledger_path.read_text(encoding="utf-8"))
rows=[r for r in report.get("rows",[]) if r.get("nativeRunId")=="48256460354"
      and r.get("provider")=="papadustream"]
positives=[r for r in rows if r.get("nativeExtractionPositiveObserved") is True]
assert len(positives)==2 and len(rows)>=9, (len(positives),len(rows))
assert {x["fixture"] for x in positives}=={"deadpool-2016","health-movie-157336"}
assert all(x.get("proofAuthority") is False
           and x.get("publicationAuthority") is False
           and x.get("providerMutationAuthority") is False
           and x.get("nativePlaybackAuthority") is False
           and x.get("sourceNiakvioSha")=="2dcff23705dbcb69dcd3fb5538def97de3645f03"
           for x in positives)
digest={x.get("providerArtifactSha256") for x in rows}
assert len(digest)==1 and len(next(iter(digest)))==64
probe=r"""
import importlib.util
import json
import sys
from niakvio_brain_llm.contracts import RepairRequest
from niakvio_brain_llm.niakvio_adapter import _provider_android_tv_emulator_observations
from niakvio_brain_llm.routing import route_request
from unittest.mock import patch
from pathlib import Path
src=Path(sys.argv[1])
ledger=json.load(sys.stdin)
spec=importlib.util.spec_from_file_location("feedback",src/"scripts/route_android_tv_emulator_feedback.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
rows=[r for r in ledger["rows"] if r.get("nativeRunId")=="48256460354" and r.get("provider")=="papadustream"]
digest=next(iter({r["providerArtifactSha256"] for r in rows}))
observed=_provider_android_tv_emulator_observations(ledger,"papadustream",
    current_bundle_sha256=digest,active_manifest_scopes=["manifest.json"])
def request_builder(_checkout,provider):
    # The immutable official run also contains Zone-Streaming; this replay
    # intentionally evaluates only the Papadustream movie-positive cohort.
    # Never attribute unrelated Zone-Streaming observations to this provider.
    return RepairRequest(provider_id=provider,status="PARTIAL OK",failure_class="healthy",
      observations=[{"source":"official-android-tv-emulator","value":x}
                    for x in observed] if provider=="papadustream" else [])
with (
 patch.object(mod,"native_blocking_origin_priority_experiment",return_value={}),
 patch.object(mod,"native_hls_root_receipt_experiment",return_value={}),
 patch.object(mod,"native_hls_receipt_dedupe_experiment",return_value={}),
):
 plan=mod.build(ledger,"2dcff23705dbcb69dcd3fb5538def97de3645f03",
     "48256460354",checkout="independent-source-only",
     request_builder=request_builder,router=route_request)
print(json.dumps({"routes":[{"fixture":r["fixture"],"signature":r["diagnosticSignature"],
    "strategy":r["strategy"],"mode":r["mode"],"layer":r["targetLayer"],
    "publication":r["publicationAuthority"],"mutation":r["providerMutationAuthority"]}
    for r in plan["routes"]],"projectedWorks":[x["fixture"] for x in observed],
    "model":plan["modelExecuted"],"mutation":plan["providerMutationAuthority"]},sort_keys=True))
"""
def replay(brain):
    env=os.environ.copy()
    env["PYTHONPATH"]=str(brain/"src")
    process=subprocess.run([sys.executable,"-c",probe,str(brain)],
        cwd=brain,env=env,input=json.dumps(report),
        text=True,capture_output=True,timeout=30)
    assert process.returncode==0,(str(brain),process.stderr)
    return json.loads(process.stdout)
previous,current=replay(old),replay(new)
actual={r["fixture"]:r for r in current["routes"]}
assert set(("health-movie-157336","deadpool-2016")) <= set(actual),current
assert actual["health-movie-157336"]["strategy"]=="reconcile_native_ready_conflicting_movie_identity"
assert actual["deadpool-2016"]["strategy"]=="trace_native_short_movie_stream_and_provenance"
assert all(actual[fixture]["mode"]=="probe" for fixture in ("health-movie-157336","deadpool-2016"))
assert all(actual[fixture]["mutation"] is False
           and actual[fixture]["publication"] is False
           for fixture in ("health-movie-157336","deadpool-2016"))
assert previous != current
assert not ({r["strategy"] for r in previous["routes"]} >=
            {"reconcile_native_ready_conflicting_movie_identity",
             "trace_native_short_movie_stream_and_provenance"})
assert not current["model"] and not current["mutation"]
assert {"deadpool-2016","health-movie-157336"} <= set(current["projectedWorks"])
print("FIELD_TESTBENCH_REAL_TV_MOVIE_POSITIVE_BRAIN old_misroutes_native_movies=true "
      "new_ready_conflict_source_pinned=true new_short_media_source_pinned=true "
      "run=48256460354 retained_works=2 model_executed=false "
      "provider_mutations=0 certified_repairs=0")
