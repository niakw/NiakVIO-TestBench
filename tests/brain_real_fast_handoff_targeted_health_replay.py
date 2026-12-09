#!/usr/bin/env python3
"""Source-pinned real Fast child vs parent replay on two provider families.

Executes exactly the rebuilt published and child JS through the same Node
Deep health harness. This is diagnostic only: a returned URL, HTTP 200 or
fixture playable flag is not native decoding or a certified repair.
Never logs request URLs, headers, cookies, response bodies, or media URLs.
"""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UPSTREAM=ROOT/"sources"/"actual-fast-health"
sys.path.insert(0,str(UPSTREAM/"scripts"))
from restore_fast_player_frontier import restore_exact_fast_player_parent

def run_health(stage:Path,output:Path, names:tuple[str,...]):
    env=os.environ.copy()
    env.update({
        "NUVIO_STAGE":str(stage),
        "NUVIO_CANDIDATES_PATH":str(stage/"candidates.json"),
        "NUVIO_HEALTH_OUTPUT":str(output),
        "NUVIO_HEALTH_RESULTS_FILENAME":"health-results.json",
        "NUVIO_HEALTH_PROVIDER_FILTER":",".join(names),
        "NUVIO_HEALTH_CONCURRENCY":"2",
    })
    proc=subprocess.run(["node",str(UPSTREAM/"scripts/health_check.mjs"),"--deep"],
         cwd=UPSTREAM,env=env,capture_output=True,text=True,timeout=430)
    if proc.returncode:
        # Diagnostic classification, never raw subprocess stderr.
        raise RuntimeError(f"health_check_failed exit={proc.returncode} source_class=Node_or_network_or_harness")
    report=json.loads((output/"health-results.json").read_text(encoding="utf-8"))
    rows=report.get("results",[])
    assert len(rows)==len(names),("fixture_scope_mismatch",len(rows),len(names))
    selected={}
    for row in rows:
        provider=str(row.get("canonical_id") or "")
        assert provider in names and provider not in selected,provider
        tests=row.get("tests") or []
        evidence=row.get("evidence") or {}
        assert tests and isinstance(tests,list),("no_fixture_execution",provider)
        selected[provider]={
            "status":str(row.get("status") or "unknown")[:36],
            "fixtures":len(tests),
            "returned":sum(max(0,int(t.get("streams_returned") or 0)) for t in tests if isinstance(t,dict)),
            "playable":max(0,int(evidence.get("streams_playable") or 0)),
            "identity_verified":max(0,int(evidence.get("identity_verified_streams") or 0)),
            "identity_contradictions":max(0,int(evidence.get("identity_contradiction_count") or 0)),
            "network_stages":sorted({str(o.get("stage") or "") for t in tests if isinstance(t,dict)
                 for o in t.get("network_observations") or [] if isinstance(o,dict)
                 and str(o.get("stage") or "") in {"search","content_lookup","detail","episode","player","media"}}),
        }
    return selected

handoffs=json.loads((UPSTREAM/"automation/provider-repair-learn-handoff-v1.json").read_text(encoding="utf-8")).get("providers",{})
names=("67movies","primewire")
with tempfile.TemporaryDirectory(prefix="real-fast-health-") as directory:
    work=Path(directory)
    includes=work/"include.json"
    includes.write_text(json.dumps({"targets":[{"id":x} for x in names]}),encoding="utf-8")
    stage=work/"stage"
    subprocess.run([sys.executable,str(UPSTREAM/"scripts/stage_published.py"),
                    "--stage",str(stage),"--include-file",str(includes)],
                   cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=100)
    before=run_health(stage,work/"baseline-health",names)
    for name in names:
        hint=handoffs.get(name) or {}
        assert hint.get("sourceFastSha")=="b64287f4dee15cc35a424d60eebfc4694b4a7187"
        result=restore_exact_fast_player_parent(stage,stage/"candidates.json",name,hint)
        assert result.get("status")=="restored_sandbox_only",(
            name,result.get("reason"),str(result.get("observedChildSha256") or "")[:16]
        )
        print(f"FIELD_BRAIN_LIVE_SOURCE exact_child={name} sha={str(result.get('childSha256'))[:16]} sandbox_only=true",flush=True)
    after=run_health(stage,work/"child-health",names)
    for name in names:
        baseline,child=before[name],after[name]
        # No invented "functional" status from a mere media URL.
        identity_regressed=child["identity_contradictions"]>baseline["identity_contradictions"]
        media_gain=child["returned"]>baseline["returned"]
        decoded_certified=False
        print("FIELD_BRAIN_LIVE_CHILD_DIFFERENTIAL "
              f"provider={name} baseline={baseline['status']} child={child['status']} "
              f"fixtures_before={baseline['fixtures']} fixtures_after={child['fixtures']} "
              f"returned_before={baseline['returned']} returned_after={child['returned']} "
              f"playable_before={baseline['playable']} playable_after={child['playable']} "
              f"identity_verified_before={baseline['identity_verified']} identity_verified_after={child['identity_verified']} "
              f"contradictions_before={baseline['identity_contradictions']} contradictions_after={child['identity_contradictions']} "
              f"identity_regressed={str(identity_regressed).lower()} media_gain={str(media_gain).lower()} "
              f"stage_before={','.join(baseline['network_stages']) or 'none'} "
              f"stage_after={','.join(child['network_stages']) or 'none'} "
              "published=false native_decoded=false",flush=True)
print("FIELD_BRAIN_LIVE_CHILD_REPLAY verdict=executed two_providers=2 exact_child_sha=true real_client=false certified_repairs=0")
