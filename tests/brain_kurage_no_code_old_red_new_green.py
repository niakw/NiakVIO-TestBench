#!/usr/bin/env python3
"""Independent no-code Kurage Learning ordinal-rotation old/red new/green.

Immutable NiakVIO source revisions and source-observed Kurage Learning
#49183164949 attempt methods: v0/v1/v2 of one unchanged continuation profile.
This is strict scheduling evidence, never proof of provider playback or repair.
"""
from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/"sources/niakvio-before-kurage-no-code"
NEW=ROOT/"sources/niakvio-after-kurage-no-code"

def load(root,label):
    sys.path.insert(0,str(root/"scripts"))
    spec=importlib.util.spec_from_file_location(label,root/"scripts/run_brain_learning_queue.py")
    assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod

old=load(OLD,"old_kurage_learning")
new=load(NEW,"new_kurage_learning")
methods=[
 "kurage|e6fc71dc52a4131f6c31dfcc|g1|v0|player_response_continuation_v1",
 "kurage|e6fc71dc52a4131f6c31dfcc|g1|v1|player_response_continuation_v1",
 "kurage|e6fc71dc52a4131f6c31dfcc|g1|v2|player_response_continuation_v1",
]
plan={
 "failureClass":"media_extraction_gap",
 "signature":"source-evidence-kurage",
 "parentArtifactSha256":"a"*64,
 "allowedProfiles":["player_response_continuation_v1"],
 "strategyImplementationFingerprint":"b"*64,
}
repairs=[{"attemptedProfiles":[],"attemptedMethods":[method]} for method in methods]
before=[old.learning_attempt_identity({**plan,"experimentVariant":i},v) for i,v in enumerate(repairs)]
after=[new.learning_attempt_identity({**plan,"experimentVariant":i},v) for i,v in enumerate(repairs)]
assert len(set(before))==3
assert before==after, "executed experiment identity remains strict"
assert not hasattr(old,"no_executable_mechanism_identity")
old_source=inspect.getsource(old)
new_source=inspect.getsource(new)
assert "seen_no_executable_mechanisms" not in old_source
assert "FIELD_BRAIN_UNEXECUTABLE_MECHANISM_ROTATION_STOP" in new_source
observed=[new.no_executable_mechanism_identity(
 {**plan,"experimentVariant":i},v
) for i,v in enumerate(repairs)]
assert len(observed)==3 and observed[0] and len(set(observed))==1,observed
# Simulation of the bounded old/new selector: old consumed all three,
# new consumes two source-verified no-code variants and stops before v2.
seen=set();emitted=0
for fingerprint in observed:
    emitted+=1
    if fingerprint in seen:break
    seen.add(fingerprint)
assert emitted==2
for altered in (
 {**plan,"parentArtifactSha256":"c"*64},
 {**plan,"strategyImplementationFingerprint":"d"*64},
 {**plan,"allowedProfiles":["new_compilable_strategy_v1"]},
):
    new_mechanism=new.no_executable_mechanism_identity(altered,repairs[2])
    assert new_mechanism and new_mechanism != observed[0]
assert new.no_executable_mechanism_identity(
 plan,{"attemptedProfiles":["player_response_continuation_v1"],"attemptedMethods":[methods[2]]}
)==()
print(
 "FIELD_TESTBENCH_KURAGE_NO_CODE_GUARD "
 "real_learning=49183164949 same_source_method=true "
 "old_no_code_attempts=3 new_bounded_no_code_attempts=2 "
 "new_generated_bytes=0 native_media=false certified_repairs=0"
)
