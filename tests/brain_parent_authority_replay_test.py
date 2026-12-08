#!/usr/bin/env python3
"""Independent source-extracted planner parent authority on real Fast lineage.

Static Python AST extraction of exact current NiakVIO function; no provider
network, client, untrusted plugin or executable media. Past Fast digests are
recorded solely as provenance, NOT playback certification.
"""
from __future__ import annotations

import ast
import copy
import re
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"sources/brain-parent-lineage/scripts/brain_repair_runtime.py"
TREE=ast.parse(SOURCE.read_text(encoding="utf-8"),filename=str(SOURCE))
nodes=[n for n in TREE.body if isinstance(n,ast.FunctionDef)
       and n.name=="_candidate_parent_identity"]
assert len(nodes)==1
scope={"re":re,"Any":Any}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),"exec"),scope)
identify=scope["_candidate_parent_identity"]

# Exact parent-to-child SHA256 lineage from the real Primewire Fast
# 48042283275, which reached a player in wave1 and reapplied the child in
# wave3 but produced zero terminal media and zero accepted provider repairs.
published_sha="d7b51a82ac08ee41561f36f6fa49205e2e4b21be93a41d2353d321ad610cb333"
child_sha="c1faca700a967f14e2395ddec570e730ee611ab6adbeec2eacb067fef8b8abac"
assert published_sha!=child_sha
original={
    "sha256":published_sha,
    "learning_parent_published_sha256":published_sha,
    "learning_parent_authority":"published-exact-current-bytes",
    "published_exact_bytes":True,
}
assert identify(original)==(published_sha,"published-exact-current-bytes")
replay={
    **original,
    "sha256":child_sha,
    "brain_exploration_parent":{
        "round":1,"productionAccepted":False,
        "reason":"sandbox_diagnostic_progress:provider-frontier:player,provider-requests",
    },
    "brain_cross_wave_exploration_parent":{
        "sourceWave":1,"targetWave":3,
        "sandboxOnly":True,
        "publicationAuthority":False,
        "requiresBaselineRetest":True,
    },
}
assert identify(replay)==(child_sha,"sandbox-cross-wave-nonpublishable")
for key,wrong in (
    ("sandboxOnly",False),
    ("publicationAuthority",True),
    ("requiresBaselineRetest",False),
    ("sourceWave",True),
    ("sourceWave",0),
    ("targetWave",1),
):
    bad=copy.deepcopy(replay)
    bad["brain_cross_wave_exploration_parent"][key]=wrong
    assert identify(bad)==("","sandbox-cross-wave-invalid"),(key,wrong)
for field,value in (
    ("sha256","bad"),
    ("brain_exploration_parent",None),
    ("provider_base_change_authorized",True),
):
    bad=copy.deepcopy(replay)
    bad[field]=value
    assert identify(bad)==("","sandbox-cross-wave-invalid"),field
assert identify(original)==(published_sha,"published-exact-current-bytes")
print(
 "FIELD_TESTBENCH_REAL_PARENT_AUTHORITY source_fast=48042283275 "
 "actual_child_digest_reused=true published_parent_not_overwritten=true "
 "sandbox_authority_only=true malformed_markers_fail_closed=9 "
 "real_native_playback=false production_repairs=0"
)
