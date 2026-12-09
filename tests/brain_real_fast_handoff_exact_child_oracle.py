#!/usr/bin/env python3
"""Real Fast #48363153894 67movies/Primewire exact-child SHA replay oracle.

No third-party network, publisher output or media verification. Print SHA and
bounded failure class only; do not print JS/URLs, headers or input templates.
"""
from __future__ import annotations
import json
import re
import shutil
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT/"sources"/"actual-fast-handoff"
sys.path.insert(0,str(UPSTREAM/"scripts"))
from restore_fast_player_frontier import restore_exact_fast_player_parent
from adaptive_runtime import runtime_repair as adaptive
import copy
import hashlib

handoffs=json.loads((UPSTREAM/"automation/provider-repair-learn-handoff-v1.json").read_text(encoding="utf-8"))
providers=handoffs.get("providers") if isinstance(handoffs.get("providers"),dict) else {}
targets=("67movies","primewire")
status=[]
with tempfile.TemporaryDirectory(prefix="real-fast-exact-") as directory:
    work=Path(directory)
    includes=work/"include.json"
    includes.write_text(json.dumps({"targets":[{"id":name} for name in targets]}),encoding="utf-8")
    stage=work/"stage"
    subprocess.run(
        [sys.executable,str(UPSTREAM/"scripts/stage_published.py"),
         "--stage",str(stage),"--include-file",str(includes)],
        cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=120,
    )
    registry=stage/"candidates.json"
    # Test the actual Learning overlay shape separately from the published
    # minimal stage. Neither variant touches production files.
    learning_stage=work/"learning-stage"
    shutil.copytree(stage,learning_stage)
    # Production Learning does NOT use stage_published.py. Recreate its
    # published-v3 parent registry exactly, not a renamed test fixture.
    production_stage=work/"production-published"
    subprocess.run(
        [sys.executable,str(UPSTREAM/"scripts/build_published_provider_stage.py"),
         "--stage",str(production_stage),"--provider","67movies","--provider","primewire"],
        cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=120,
    )
    production_registry=production_stage/"candidates.json"
    # Exact targeted Learning preparation, including the reconstructed path
    # and metadata inherited before published parent bytes are overlaid.
    reconstruction_stage=work/"reconstruction"
    commands=(
        [sys.executable,str(UPSTREAM/"scripts/discover_candidates.py"),
         "--stage",str(reconstruction_stage),"--require-all-upstreams",
         "--clean-reconstruction","--provider","67movies","--provider","primewire",
         "--local-catalog-only"],
        [sys.executable,str(UPSTREAM/"scripts/build_provider_runtime_profiles.py"),
         "--stage",str(reconstruction_stage),"--apply-stage"],
        [sys.executable,str(UPSTREAM/"scripts/normalize_terminal_quarantine_stage.py"),
         "--stage",str(reconstruction_stage)],
        [sys.executable,str(UPSTREAM/"scripts/validate_override_pipeline.py"),
         "--stage",str(reconstruction_stage)],
    )
    for command in commands:
        subprocess.run(command,cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=140)
    true_learning_stage=work/"true-learning-stage"
    subprocess.run(
        [sys.executable,str(UPSTREAM/"scripts/prepare_brain_learning_parent_stage.py"),
         "--published-stage",str(production_stage),
         "--reconstruction-stage",str(reconstruction_stage),
         "--output-stage",str(true_learning_stage),
         "--provider","67movies","--provider","primewire"],
        cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=140,
    )
    true_learning_registry=true_learning_stage/"candidates.json"
    learning_registry=learning_stage/"candidates.json"
    learning_data=json.loads(learning_registry.read_text(encoding="utf-8"))
    for entry in learning_data["candidates"]:
        provider_id=entry["canonical_id"]
        parent_sha=entry["sha256"]
        entry.update({
            "patched_sha256":parent_sha,
            "upstream_sha256":parent_sha,
            "bytes":len((learning_stage/entry["local_path"]).read_bytes()),
            "provider_base_reconstruction_required":False,
            "local_patches":[],
            "repair_history":[],
            "learning_parent_authority":"published-exact-current-candidate",
            "learning_parent_overlay_applied":True,
            "learning_parent_published_exact_bytes":True,
            "learning_parent_published_exact_metadata":True,
            "learning_parent_published_key":entry["key"],
            "learning_parent_published_sha256":parent_sha,
            "learning_reconstruction_key":"reconstructed:"+provider_id,
            "learning_reconstruction_sha256":"0"*64,
            "learning_parent_proof_authority":False,
            "learning_parent_publication_authority":False,
        })
    learning_registry.write_text(json.dumps(learning_data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for name in targets:
        row=providers.get(name,{})
        assert row.get("lastRepairRunId")=="48363153894",name
        assert row.get("sourceFastSha")=="b64287f4dee15cc35a424d60eebfc4694b4a7187",name
        assert row.get("preferredSourceChildSha256") and len(row["preferredSourceChildSha256"])==64,name
        assert isinstance(row.get("preferredSourceObservedRequestRecipes"),list),name
        result=restore_exact_fast_player_parent(stage,registry,name,row)
        category=str(result.get("reason") or "")[:100]
        sha=str(result.get("observedChildSha256") or "")
        assert not sha or re.fullmatch(r"[a-f0-9]{64}",sha),name
        print("FIELD_BRAIN_REAL_FAST_CHILD "
              f"provider={name} exact={str(result.get('status')=='restored_sandbox_only').lower()} "
              f"reason={category} expected_sha={row['preferredSourceChildSha256'][:16]} "
              f"observed_sha={(sha[:16] if sha else 'none')} "
              f"historical_source={row['sourceFastSha'][:12]} publication=false playback=false",
              flush=True)
        status.append((name,result.get("status"),category))

        restored_row=next(entry for entry in json.loads(registry.read_text(encoding="utf-8"))["candidates"]
                          if entry.get("canonical_id")==name)
        source_js=(stage/restored_row["local_path"]).read_text(encoding="utf-8")
        plan=copy.deepcopy(restored_row.get("brain_repair_plan") or {})
        plan.update({"providerId":name,"parentArtifactSha256":restored_row["sha256"],
                     "action":"probe-targeted-repair",
                     "allowedProfiles":["external_player_script_request_bootstrap_v1"],
                     "failureClass":"media_extraction_gap",
                     "experimentVariant":1,"experimentGeneration":1,
                     "postExhaustionStrategyProfile":"external_player_script_request_bootstrap_v1",
                     "postExhaustionSourceFailureClass":"media_extraction_gap"})
        diagnostic_candidate={**restored_row,"brain_repair_plan":plan}
        raw_options=adaptive._adaptive_runtime_options(diagnostic_candidate,adaptive.load_overrides())
        assert isinstance(raw_options,dict),("missing_generator_options",name)
        idx=source_js.rfind(adaptive.ADAPTIVE_CALL)
        core="NUVIO_ADAPTIVE_RUNTIME_CORE_V7:" in source_js
        prior={}
        signature=False
        if idx>=0:
            try:
                begin=idx+len(adaptive.ADAPTIVE_CALL)
                old_config,size=json.JSONDecoder().raw_decode(source_js[begin:begin+65536])
                prior=old_config if isinstance(old_config,dict) else {}
                signature=("NUVIO_ADAPTIVE_RUNTIME_CORE_V7:"
                    +hashlib.sha256(source_js[begin:begin+size].encode("utf-8")).hexdigest()[:12]) in source_js[:idx]
            except (TypeError,ValueError):
                pass
        old_base=adaptive._origin(prior.get("baseUrl"))
        new_base=adaptive._origin(raw_options.get("base_url"))
        merged=adaptive.inherited_compiled_player_frontier(source_js,raw_options,diagnostic_candidate)
        applied=bool(merged.get("inherited_compiled_frontier"))
        print("FIELD_BRAIN_SOURCE_CONFIG_PARITY "
              f"provider={name} core_marker={str(core).lower()} "
              f"call_found={str(idx>=0).lower()} "
              f"embedded_config={str(bool(prior)).lower()} "
              f"marker_digest={str(signature).lower()} "
              f"base_equal={str(old_base==new_base).lower()} "
              f"old_search={len(prior.get('searchPaths') or [])} "
              f"old_direct={len(prior.get('directPaths') or [])} "
              f"old_recipes={len(prior.get('requestRecipes') or [])} "
              f"new_search={len(raw_options.get('search_paths') or [])} "
              f"new_direct={len(raw_options.get('direct_paths') or [])} "
              f"merged_search={len(merged.get('search_paths') or [])} "
              f"merged_direct={len(merged.get('direct_paths') or [])} "
              f"inherit_applied={str(applied).lower()} "
              "publication=false native_playback=false",flush=True)

        learning=restore_exact_fast_player_parent(learning_stage,learning_registry,name,row)
        flags=("generatedShaMatchesExpected","parentProvenanceMatches",
               "profileProvenanceMatches","roundProvenanceMatches",
               "providerProvenanceMatches")
        diagnostics=",".join(f"{key}={learning.get(key,'n/a')}" for key in flags)
        print("FIELD_BRAIN_LEARNING_STAGE_CHILD "
              f"provider={name} exact={str(learning.get('status')=='restored_sandbox_only').lower()} "
              f"reason={str(learning.get('reason') or '')[:96]} "
              f"observed_sha={str(learning.get('observedChildSha256') or '')[:16] or 'none'} "
              f"checks={diagnostics} publication=false playback=false",flush=True)
        status.append((name+"-learning-stage",learning.get("status"),str(learning.get("reason") or "")))
        production=restore_exact_fast_player_parent(production_stage,production_registry,name,row)
        print("FIELD_BRAIN_PRODUCTION_STAGE_CHILD "
              f"provider={name} exact={str(production.get('status')=='restored_sandbox_only').lower()} "
              f"reason={str(production.get('reason') or '')[:96]} "
              f"observed_sha={str(production.get('observedChildSha256') or '')[:16] or 'none'} "
              f"checks={','.join(f'{key}={production.get(key,chr(110)+chr(47)+chr(97))}' for key in flags)} "
              "publication=false playback=false",flush=True)
        status.append((name+"-production-stage",production.get("status"),str(production.get("reason") or "")))
        actual=restore_exact_fast_player_parent(true_learning_stage,true_learning_registry,name,row)
        print("FIELD_BRAIN_TRUE_LEARNING_STAGE_CHILD "
              f"provider={name} exact={str(actual.get('status')=='restored_sandbox_only').lower()} "
              f"reason={str(actual.get('reason') or '')[:96]} "
              f"observed_sha={str(actual.get('observedChildSha256') or '')[:16] or 'none'} "
              f"checks={','.join(f'{key}={actual.get(key,chr(110)+chr(47)+chr(97))}' for key in flags)} "
              "publication=false playback=false",flush=True)
        status.append((name+"-true-learning-stage",actual.get("status"),str(actual.get("reason") or "")))
# Deliberately do not claim success if exact bytes drift. This oracle
# is allowed to RED and must be fixed in the general Brain pipeline.
if any(state!="restored_sandbox_only" for _,state,_ in status):
    raise SystemExit("FIELD_BRAIN_REAL_FAST_CHILD_ORACLE verdict=RED exact_recovered="
                     +str(sum(state=="restored_sandbox_only" for _,state,_ in status))
                     +" total="+str(len(status))+" repairs=0")
print("FIELD_BRAIN_REAL_FAST_CHILD_ORACLE verdict=GREEN exact_recovered=8 total=8 repairs=0 native_playback=false")
