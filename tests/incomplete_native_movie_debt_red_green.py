#!/usr/bin/env python3
"""Independent old-red/new-green replay for incomplete-TV native identity debt.

The control has real Purstream movie telemetry SHAPE only, not video. Exact
official original observations are independently replayed by NiakVIO's
source-pinned archive workflow. Never publish or claim provider repair here.
"""
import importlib.util
import json
import sys
from pathlib import Path

assert len(sys.argv)==3, "old and new importers required"

def load(name,source):
    spec=importlib.util.spec_from_file_location(name,Path(source))
    assert spec and spec.loader
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

old=load("old_movie_importer",sys.argv[1])
new=load("new_movie_importer",sys.argv[2])
def data():
    common={"client":"tv","provider":"purstream","fixture":"interstellar-2014","requestType":"movie"}
    return {
        "schemaVersion":5,"evidenceComplete":False,"officialClientSha":"c"*40,
        "appSelectionObservations":[{**common,"eligible":True}],
        "extractionHealthyObservations":[{
            **common,"routeMode":"declared","observationLayer":"extraction",
            "state":"non_empty","failureClass":"healthy","returnedCount":1}],
        "observations":[{**common,"observationLayer":"player","routeMode":"declared",
             "state":"ready","failureClass":"healthy"}],
        "nativeIdentityJoinDiagnostics":[{
            **common,"sourceLogIndex":0,"complete":False,"blockingStage":"stream_identity_unverified",
            "diagnosticOnly":True,"publicationAuthority":False,
            "providerJsMutationAllowed":False,"rawAddressRetained":False,
        }],
        "nativeProofDebtTasks":[{
            **common,"kind":"missing_media_identity_or_transport_proof",
            "blockedStage":"stream_identity_unverified",
            "contextRelation":"overlap_observed",
            "nextEvidenceTool":"provider_owned_movie_title_and_runtime",
            "temporalState":"transition_into_visible_scene_unverified",
            "causalHypothesisStatus":"unproven",
            "proofAuthority":False,"publicationAuthority":False,
            "nativePlaybackAuthority":False,"providerJsMutationAllowed":False,
            "rawAddressRetained":False,
        }],
    }
original=old.sanitized_rows(data())
corrected=new.sanitized_rows(data())
assert len(original)==1 and original[0]["nativeProofDebtTasks"]==[],original
assert len(corrected)==1 and len(corrected[0]["nativeProofDebtTasks"])==1,corrected
task=corrected[0]["nativeProofDebtTasks"][0]
assert task["nextEvidenceTool"]=="provider_owned_movie_title_and_runtime"
assert task["blockedStage"]=="stream_identity_unverified"
assert corrected[0]["readerEvidenceComplete"] is False
assert corrected[0]["nativeExtractionPositiveObserved"] is True
assert all(corrected[0][field] is False for field in
     ("publicationAuthority","providerMutationAuthority","nativePlaybackAuthority","proofAuthority"))
negatives=0
for corrupted in [
    {"complete":True}, {"requestType":"tv"}, {"fixture":"different-fixture"},
    {"blockingStage":"official_player_timeout"}, {"diagnosticOnly":False},
    {"publicationAuthority":True},{"providerJsMutationAllowed":True},
    {"rawAddressRetained":True}, {"sourceLogIndex":True},
    {"sourceLogIndex":-1},
]:
    payload=data()
    payload["nativeIdentityJoinDiagnostics"][0].update(corrupted)
    assert new.sanitized_rows(payload)[0]["nativeProofDebtTasks"]==[],corrupted
    negatives+=1
for transform in ("none","duplicate","unselected","no-extraction","authority"):
    payload=data()
    if transform=="none":payload["nativeIdentityJoinDiagnostics"]=[]
    if transform=="duplicate":payload["nativeIdentityJoinDiagnostics"].append(
         {**payload["nativeIdentityJoinDiagnostics"][0],"sourceLogIndex":1})
    if transform=="unselected":payload["appSelectionObservations"][0]["eligible"]=False
    if transform=="no-extraction":payload["extractionHealthyObservations"]=[]
    if transform=="authority":payload["nativeProofDebtTasks"][0]["proofAuthority"]=True
    assert all(not row["nativeProofDebtTasks"] for row in new.sanitized_rows(payload)),transform
    negatives+=1
assert "http" not in json.dumps(task).lower()
print(f"FIELD_TESTBENCH_INCOMPLETE_TV_NEGATIVE_MEMORY old_lost=1 new_retained=1 "
      f"current_negative_controls={negatives} mutation_authority=false "
      "real_playback=false certified_repairs=0")
