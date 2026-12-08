#!/usr/bin/env python3
"""Source-pinned one-hop sandbox replay: exact child once, never a second wave."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
UPSTREAM=ROOT/"sources/brain-one-hop"
SCRIPT=UPSTREAM/"scripts/run_provider_brain_repair.py"
spec=importlib.util.spec_from_file_location("real_brain_wave",SCRIPT)
assert spec and spec.loader
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
src=SCRIPT.read_text(encoding="utf-8")
assert "already_replayed=sandbox_exploration_replayed" in src
assert "sandbox_exploration_replayed.update(carryover_applied)" in src

with TemporaryDirectory() as d:
    root=Path(d)
    source_stage=root/"source"
    parent_rel="providers/runtime-repairs/representative.js"
    bytes_child=b"// sandbox-only player frontier, no media authority\n"
    child_sha=hashlib.sha256(bytes_child).hexdigest()
    child_path=source_stage/parent_rel
    child_path.parent.mkdir(parents=True,exist_ok=True)
    child_path.write_bytes(bytes_child)
    source_registry=source_stage/"candidates.json"
    mod.write(source_registry,{"candidates":[{
        "key":"published:representative",
        "canonical_id":"representative",
        "local_path":parent_rel,
        "sha256":child_sha,
        "brain_exploration_parent":{"productionAccepted":False,"round":2},
    }]})
    captured=mod.capture_cross_wave_exploration_parents(
        source_stage,source_registry,{"representative"},source_wave=1
    )
    assert list(captured)==["representative"],captured
    published=b"// exact published baseline\n"
    published_sha=hashlib.sha256(published).hexdigest()
    used=set()
    for wave in (2,3):
        stage=root/f"wave-{wave}"
        fresh_rel="providers/representative.js"
        target=stage/fresh_rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(published)
        registry=stage/"candidates.json"
        initial={"candidates":[{
            "key":"published:representative",
            "canonical_id":"representative",
            "local_path":fresh_rel,
            "sha256":published_sha,
        }]}
        mod.write(registry,initial)
        result=mod.apply_cross_wave_exploration_parents(
            stage,registry,captured,["representative"],
            target_wave=wave,already_replayed=used
        )
        if wave==2:
            assert result==["representative"],result
            assert (stage/parent_rel).read_bytes()==bytes_child
            assert mod.load(registry,{})["candidates"][0]["brain_cross_wave_exploration_parent"]["targetWave"]==2
        else:
            assert result==[],result
            assert not (stage/parent_rel).exists()
            assert target.read_bytes()==published
            assert mod.load(registry,{})==initial
        used.update(result)
    assert used=={"representative"},used

print("FIELD_TESTBENCH_BRAIN_SINGLE_REPLAY exact_child_first=true same_child_second=false published_baseline_preserved=true publication_authority=false provider_fixes=0")
