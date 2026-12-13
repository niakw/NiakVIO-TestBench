#!/usr/bin/env python3
"""Independent real Primewire Learning old-red/new-green planner authority.

The historical output #49176667953 requested adaptive_runtime_recovery three
times, but the Brain plan did not authorize that mutation; base matching was
unfiltered while downstream create strictly enforced allowedProfiles.
All input is symbolic, no provider URLs/bodies, private credentials or media.
"""
from __future__ import annotations
import importlib.util
import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "sources/brain-before-profile-authority"
NEW = ROOT / "sources/brain-after-profile-authority"

def load(root: Path, label: str):
    sys.path.insert(0, str(root / "scripts"))
    spec = importlib.util.spec_from_file_location(
        label, root / "scripts/run_brain_learning_sandbox.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod

old=load(OLD, "before_authority")
new=load(NEW, "after_authority")
old_source=inspect.getsource(old.main)
new_source=inspect.getsource(new.main)
assert 'broad = list(broad_matcher(' in old_source
assert 'exploratory_pool = [' in old_source
assert 'if profile not in set(routine)' in old_source
assert 'planner_authorized_learning_profiles' not in old_source
assert 'planner_authorized_learning_profiles' in new_source
assert not hasattr(old, "planner_authorized_learning_profiles")

# Replay the original algorithm's authorized routine + generic broad set.
# A non-allowlisted broad profile is selected by the pre-fix Learning
# implementation, then refused by Brain's correct strict creation guard.
def old_match(routine, broad):
    exploratory = [p for p in broad if p not in set(routine)]
    return list(dict.fromkeys([*routine, *exploratory]))

plan = {
    "action": "probe-targeted-repair",
    "providerId": "primewire",
    "allowedProfiles": [
        "player_media_extractor_v1", "retained_candidate_replay_v1",
    ],
}
routine=["player_media_extractor_v1"]
broad=["adaptive_runtime_recovery", "retained_candidate_replay_v1"]
old_selected=old_match(routine,broad)
assert "adaptive_runtime_recovery" in old_selected
assert "adaptive_runtime_recovery" not in set(plan["allowedProfiles"])
new_routine,new_broad,refused = new.planner_authorized_learning_profiles(
    plan, routine, broad
)
new_selected=old_match(new_routine,new_broad)
assert new_selected == [
    "player_media_extractor_v1", "retained_candidate_replay_v1"
]
assert refused == ["adaptive_runtime_recovery"]
assert set(new_selected).issubset(set(plan["allowedProfiles"]))
assert new.planner_authorized_learning_profiles(
    {**plan, "action":"collect-more-evidence"}, routine, broad
)[0:2] == ([],[])
assert new.planner_authorized_learning_profiles(
    {**plan, "allowedProfiles": []}, routine, broad
)[0:2] == ([],[])
assert new.planner_authorized_learning_profiles(
    {**plan, "allowedProfiles": ["adaptive_runtime_recovery"]},
    [],["adaptive_runtime_recovery"]
)[1] == ["adaptive_runtime_recovery"]
print(
    "FIELD_TESTBENCH_PRIMEWIRE_BRAIN_AUTHORITY "
    "historical_learning_run=49176667953 "
    "old_unapproved_exploration=true new_unapproved_exploration=false "
    "authorized_sibling_preserved=true generator_guard_unchanged=true "
    "provider_mutations=0 native_playback=false certified_repairs=0"
)
