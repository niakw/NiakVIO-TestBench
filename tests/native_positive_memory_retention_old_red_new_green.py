#!/usr/bin/env python3
"""Independent source-pin regression for real official NuvioTV positive retention.

The observation pattern comes from completed run 48256460354. Synthetic
rows are only used to reproduce ledger budget pressure; never media proof.
"""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: replay.py <old-niakvio> <new-niakvio>"
old, new = [Path(p).resolve() for p in sys.argv[1:]]

def load(root, name):
    path = root/"scripts/ingest_brain_android_tv_emulator.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

def row(fixture, run=48256460354):
    return {
        "provider":"papadustream","fixture":fixture,"requestType":"movie",
        "providerArtifactSha256":"a"*64,"sourceNiakvioSha":"b"*40,
        "nativeRunId":str(run),"appSelected":True,
        "nativeExtractionPositiveObserved":False,
        "nativeExtractionZeroObserved":True,
        "nativeRuntimeUnattributedPhases":[],
        "nativeRuntimeUnattributedCategories":[],
        "nativeRuntimeUnattributedHttpClasses":[],
        "nativeRuntimeResourceKindHints":[],
        "nativeRuntimeResponseShapeHints":[],
        "nativeRuntimeResponseHintPairs":[],
        "nativeReaderStage":"not_observed",
        "playerStates":[],"playerFailureClasses":[],
        "nativeProofDebtTasks":[],
        "quickJsErrors":[],"quickJsPhases":["call","result"],
        "nativeSourceScriptShapePatterns":[],
        "proofAuthority":False,"publicationAuthority":False,
        "providerMutationAuthority":False,"nativePlaybackAuthority":False,
    }

def positive(name, state):
    x = row(name)
    x.update(nativeExtractionPositiveObserved=True,
             nativeExtractionZeroObserved=False,
             nativeExtractionReturnedCount=1, quickJsReturned=1,
             playerStates=[state],
             playerFailureClasses=["short_media"] if state=="short_media" else [],
             nativeProofDebtTasks=[{
               "kind":"missing_media_identity_or_transport_proof",
               "blockedStage":"conflicting_evidence" if state=="ready" else "node_native_stream_hash_unmatched",
               "nextEvidenceTool":"identity_provenance_reconciliation" if state=="ready" else "node_native_final_media_receipt",
             }])
    return x

kind=("unknown","search_path_hint","player_path_hint","episode_script","javascript_asset","hls_manifest","dash_manifest")
shape=("unknown","html_prefix","json_object_prefix","json_array_prefix","javascript_prefix","hls_prefix","empty_body","xml_prefix")
zeros=[]
for i in range(17):
    x=row(f"zero-fixture-{i}")
    x.update(
      nativeRuntimeUnattributedPhases=["fetch_status"],
      nativeRuntimeUnattributedCategories=["none"],
      nativeRuntimeUnattributedHttpClasses=["2xx","4xx"],
      nativeRuntimeResponseHintPairs=[{
        "httpClass":"2xx",
        "resourceKindHint":kind[i % len(kind)],
        "responseShapeHint":shape[i % len(shape)],
      }],
    )
    zeros.append(x)
deadpool=positive("deadpool-2016","short_media")
ready=positive("health-movie-157336","ready")
old_error=row("old-native-dns",48239923147)
old_error.update(nativeRuntimeUnattributedPhases=["fetch_error"],
                 nativeRuntimeUnattributedCategories=["dns_error"])
cohort=[*zeros,deadpool,ready,old_error]
prior=load(old,"prior").retain_native_history_families(cohort)
current=load(new,"current").retain_native_history_families(cohort)
assert len(prior)==len(current)==10
assert deadpool not in prior and ready not in prior, (
    "Old implementation did not reproduce lost media-positive family",prior)
assert deadpool in current and ready in current, (
    "Corrected implementation must retain two distinct current native positive works",current)
assert old_error in current, "historical distinct runtime failure must survive"
assert all(x["publicationAuthority"] is False
           and x["providerMutationAuthority"] is False
           and x["nativePlaybackAuthority"] is False
           for x in current)
assert sum(x["nativeExtractionPositiveObserved"] for x in current)==2
print("FIELD_TESTBENCH_NATIVE_POSITIVE_RETENTION old_real_pattern_positives_lost=2 "
      "new_real_pattern_positives_retained=2 distinct_dns_retained=true "
      "provider=papadustream source_run=48256460354 "
      "max_per_provider=10 proof_authority=false "
      "certified_playback=0 certified_repairs=0")
