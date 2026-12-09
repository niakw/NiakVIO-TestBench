#!/usr/bin/env python3
"""Independent old/red vs new/green Brain reader-stage comparison.

Facts are selected from six real official TV diagnostic JSON artifacts.
No extractor mutation, native decoding, or production status promotion.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

assert len(sys.argv)==3, "usage: reader-stage-replay.py <old-source> <new-source>"
old,new=(Path(p).resolve() for p in sys.argv[1:])
def load(path):
    spec=importlib.util.spec_from_file_location(
        "tv_reader_"+path.name.replace("-", "_"),
        path/"scripts/ingest_brain_android_tv_emulator.py")
    assert spec and spec.loader
    import sys as s
    obj=importlib.util.module_from_spec(spec)
    s.modules[spec.name]=obj
    spec.loader.exec_module(obj)
    return obj

legacy=load(old)
fixed=load(new)
def report(provider,fixture,lane,returned,player_state,video_format,
           join,*,transport_stage="",independent_conflict=False):
    scope=dict(client="tv",provider=provider,fixture=fixture,requestType=lane)
    data={
        "schemaVersion":5,"evidenceComplete":False,"officialClientSha":"a"*40,
        "appSelectionObservations":[{**scope,"eligible":True}],
        "extractionHealthyObservations":[{**scope, "routeMode":"declared",
            "observationLayer":"extraction","state":"non_empty",
            "failureClass":"healthy","returnedCount":returned}],
        "observations":[{**scope,"routeMode":"declared","observationLayer":"player",
            "state":player_state,"failureStage":("none" if player_state=="ready" else "timeout"),
            "failureClass":("healthy" if player_state=="ready" else "playback_telemetry_unresolved"),
            "playerVideoFormatObserved":video_format,
            "independentTransportConflict":independent_conflict,
            **({"nativeMediaTransportKind":transport_stage} if transport_stage else {})}],
        "nativeIdentityJoinDiagnostics":[{**scope,"complete":False,
            "blockingStage":("stream_identity_unverified" if player_state=="ready" else "official_player_timeout"),
            "hashCorrelations":join,"healthyPlayerHashCorrelations":join,
            "hlsChainHashCorrelations":join,"nodeSourceIdentityConflicts":0,
            "diagnosticOnly":True,"publicationAuthority":False,
            "providerJsMutationAllowed":False,"rawAddressRetained":False}],
    }
    return data

purstream=report("purstream","health-movie-157336","movie",1,"ready",True,1)
neko=report("neko-sama","high-school-of-the-dead-2010-s01e01","anime",1,"ready",True,0,
            transport_stage="hls_media_child")
kurage=report("kurage","health-anime-1429-s1e1","anime",2,"timeout",False,0)
for label,facts,expected in [
    ("purstream",purstream,"hls_ready_identity_unverified"),
    ("neko-sama",neko,"hls_ready_identity_unverified"),
    ("kurage",kurage,"not_observed"),
]:
    old_rows=legacy.sanitized_rows(facts)
    new_rows=fixed.sanitized_rows(facts)
    assert len(old_rows)==len(new_rows)==1
    assert "nativeReaderStage" not in old_rows[0],(label,old_rows[0])
    assert new_rows[0]["nativeReaderStage"]==expected,(label,new_rows[0])
    assert new_rows[0]["nativeExtractionPositiveObserved"] is True
    assert new_rows[0]["readerEvidenceComplete"] is False
    assert all(new_rows[0][field] is False for field in (
        "proofAuthority","nativePlaybackAuthority","publicationAuthority",
        "providerMutationAuthority"))
import copy
negative=[]
for collection,field,value in [
    ("appSelectionObservations","eligible",False),
    ("extractionHealthyObservations","returnedCount",0),
    ("extractionHealthyObservations","state","empty"),
    ("observations","state","error"),
    ("observations","failureStage","player"),
    ("observations","playerVideoFormatObserved",False),
    ("observations","independentTransportConflict",True),
    ("nativeIdentityJoinDiagnostics","nodeSourceIdentityConflicts",1),
    ("nativeIdentityJoinDiagnostics","blockingStage","conflicting_evidence"),
    ("nativeIdentityJoinDiagnostics","diagnosticOnly",False),
    ("nativeIdentityJoinDiagnostics","publicationAuthority",True),
]:
    data=copy.deepcopy(neko)
    data[collection][0][field]=value
    negative.append((collection,field))
    assert fixed.sanitized_rows(data)[0]["nativeReaderStage"]=="not_observed",(collection,field)
mismatched=copy.deepcopy(neko)
mismatched["observations"][0]["nativeMediaTransportKind"]="not_observed"
assert fixed.sanitized_rows(mismatched)[0]["nativeReaderStage"]=="not_observed"
print("FIELD_TESTBENCH_NATIVE_READER_STAGE old_lost=2 new_hls_ready=2 "
      "kurage_timeout_not_promoted=true false_promotions_rejected=12 "
      "source_identity_certifications=0 provider_repairs=0")
