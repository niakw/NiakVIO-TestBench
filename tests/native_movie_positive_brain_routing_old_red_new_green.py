#!/usr/bin/env python3
"""Independent old/red new/green Papadustream movie-positive Brain grouping.

Source pattern: official NuvioTV run 48256460354. Synthetic sanitized rows
only: not source certification, movie identity, playback, or JS mutation.
"""
import importlib.util
import sys
from pathlib import Path

assert len(sys.argv)==3, "usage: script.py <old-brain> <new-brain>"
old,new=(Path(v).resolve() for v in sys.argv[1:])

def load(root,label):
    sys.path.insert(0,str(root/"src"))
    spec=importlib.util.spec_from_file_location(label,root/"scripts/route_android_tv_emulator_feedback.py")
    assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
old_module=load(old,"old_feedback")
new_module=load(new,"new_feedback")
base={
    "client":"tv","provider":"papadustream","requestType":"movie",
    "appSelected":True,"nativeExtractionPositiveObserved":True,
    "nativeExtractionZeroObserved":False,"nativeExtractionReturnedCount":1,
    "nativeReaderStage":"not_observed",
    "playerStates":["ready"],"playerFailureClasses":[],
    "nativeProofDebtTasks":[{"blockedStage":"conflicting_evidence",
                             "nextEvidenceTool":"identity_provenance_reconciliation"}],
    "proofAuthority":False,"publicationAuthority":False,
    "nativePlaybackAuthority":False,"providerMutationAuthority":False,
}
ready={**base,"fixture":"health-movie-157336"}
short={**base,"fixture":"deadpool-2016",
       "playerStates":["short_media"],"playerFailureClasses":["short_media"],
       "nativeProofDebtTasks":[{"blockedStage":"node_native_stream_hash_unmatched",
                                "nextEvidenceTool":"node_native_final_media_receipt"}]}
zero={**base,"fixture":"inception-2010",
      "nativeExtractionPositiveObserved":False,"nativeExtractionZeroObserved":True,
      "playerStates":[],"playerFailureClasses":[],"nativeProofDebtTasks":[]}
assert [old_module._diagnostic_signature(x) for x in (ready,short)]==["movie:other","movie:other"]
assert [new_module._diagnostic_signature(x) for x in (ready,short,zero)]==[
    "movie:reader_ready_identity_conflict",
    "movie:native_extraction_short_media",
    "movie:extraction_zero",
]
assert len({new_module._diagnostic_signature(x) for x in (ready,short)})==2
assert new_module._diagnostic_priority("movie:reader_ready_identity_conflict") < \
       new_module._diagnostic_priority("movie:extraction_zero")
assert new_module._diagnostic_priority("movie:native_extraction_short_media") < \
       new_module._diagnostic_priority("movie:extraction_zero")
tampered=[
    {**ready,"appSelected":False},
    {**ready,"nativeExtractionPositiveObserved":False},
    {**ready,"nativeExtractionZeroObserved":True},
    {**ready,"playerStates":[]},
]
for x in tampered:
    assert new_module._diagnostic_signature(x)!="movie:reader_ready_identity_conflict"
assert all(x["proofAuthority"] is False
           and x["providerMutationAuthority"] is False
           and x["nativePlaybackAuthority"] is False for x in (ready,short,zero))
print("FIELD_TESTBENCH_NATIVE_POSITIVE_BRAIN_ROUTE "
      "old_movie_other_collision=true new_real_stage_families=2 "
      "short_media_positive=true ready_strong_title_conflict_positive=true "
      "generic_zero_distinct=true provider_mutations=0 certified_repairs=0")
