#!/usr/bin/env python3
"""Independent real-census old/new Brain family selection regression.

The actual 2026-12-08 Autopilot had 14 causally eligible Learning providers
but scheduled four coarse 'zero stream' family oracles. We retain the exact
historical scope and compare source-pinned old and new scheduler implementations.
This is selection proof, NOT native media or a working repaired provider.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

assert len(sys.argv)==4, "usage: witness old.py new.py niakvio-root"

def source(name,path):
    spec=importlib.util.spec_from_file_location(name,Path(path))
    assert spec and spec.loader
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

old=source("old_portfolio_scheduler",sys.argv[1])
new=source("new_portfolio_scheduler",sys.argv[2])
root=Path(sys.argv[3])
status=json.loads((root/"automation/provider-census-status.json").read_text())
batch=json.loads((root/"automation/provider-repair-batch-plan-latest.json").read_text())
eligible="rivestream-ru,cinemabz,fawesome,flixer,frenchstream,hexa,kidraz,moviebite,neobam,overlook,pstream,zone-telechargement,67movies,shuttletv".split(",")
assert str(status["runId"])==str(batch["sourceRunId"])=="48078572978"
assert len(eligible)==14
assert set(eligible).issubset(set(status["brainQueue"]))
old_plan=old.plan(eligible,batch,status,max_cohorts=8,learning_memory={})
new_plan=new.plan(eligible,batch,status,max_cohorts=8,learning_memory={},
    isolate_unverified=True)
assert old_plan["familyCount"]==4,old_plan["familyCount"]
assert old_plan["cohortCount"]==4,old_plan["cohortCount"]
assert new_plan["familyCount"]==14,new_plan["familyCount"]
assert new_plan["cohortCount"]==8,new_plan["cohortCount"]
assert new_plan["unverifiedSourceIsolatedCount"]>=12,new_plan
assert len(new_plan["selectedProviders"])==8
assert len(new_plan["deferredProviders"])==6
assert all(r["cohortProviderCount"]==1 for r in new_plan["cohorts"])
assert all(r["sourceFamilyInheritanceAuthority"] is False
           for r in new_plan["cohorts"] if r.get("schedulingFamilyAuthority")=="unverified-source-isolated")
assert not set(new_plan["selectedProviders"]) & set(status.get("lifecycleDisabledQueue") or [])
assert new_plan["safety"]["providerMutationAuthority"] is False
assert new_plan["safety"]["publicationAuthority"] is False
assert new_plan["safety"]["proofAuthority"] is False
assert set(new_plan["selectedProviders"])|set(new_plan["deferredProviders"])==set(eligible)
# Distinct source sites from the same coarse group cannot be treated as one
# causal owner until a genuinely validated family skill is supplied.
unbounded=new.plan(eligible,batch,status,max_cohorts=16,isolate_unverified=True)
assert unbounded["cohortCount"]==14
assert unbounded["deferredProviders"]==[]
assert len({r["familyKey"] for r in unbounded["cohorts"]})==14
print("FIELD_TESTBENCH_REAL_CENSUS_FAMILY_BREADTH "
      "old_families=4 old_providers=4 new_families=14 "
      "bounded_wave_providers=8 wave_deferred=6 "
      "whole_source_scope=14 verified_media=0 repaired_providers=0 "
      "source_isolation=true mutation_authority=false")
