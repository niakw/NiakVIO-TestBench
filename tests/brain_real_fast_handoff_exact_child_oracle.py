#!/usr/bin/env python3
"""Real Fast #48363153894 67movies/Primewire exact-child SHA replay oracle.

No third-party network, publisher output or media verification. Print SHA and
bounded failure class only; do not print JS/URLs, headers or input templates.
"""
from __future__ import annotations
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT/"sources"/"actual-fast-handoff"
sys.path.insert(0,str(UPSTREAM/"scripts"))
from restore_fast_player_frontier import restore_exact_fast_player_parent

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
# Deliberately do not claim success if exact bytes drift. This oracle
# is allowed to RED and must be fixed in the general Brain pipeline.
if any(state!="restored_sandbox_only" for _,state,_ in status):
    raise SystemExit("FIELD_BRAIN_REAL_FAST_CHILD_ORACLE verdict=RED exact_recovered="
                     +str(sum(state=="restored_sandbox_only" for _,state,_ in status))
                     +" total="+str(len(status))+" repairs=0")
print("FIELD_BRAIN_REAL_FAST_CHILD_ORACLE verdict=GREEN exact_recovered=2 total=2 repairs=0 native_playback=false")
