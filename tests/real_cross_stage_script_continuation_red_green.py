#!/usr/bin/env python3
"""Independent source-pinned old-red/new-green replay on real Learning memory.

No source or player URLs leave ephemeral CI. Strict identity/media gates remain
nonpromoting regardless of the recommended next *diagnostic* experiment.
"""
from __future__ import annotations
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

assert len(sys.argv)==5,"usage: old_script new_script frenchstream_memory neobam_memory"

def module_from_source(name,source):
    parent=Path(source).resolve().parent
    if str(parent) not in sys.path:
        sys.path.insert(0,str(parent))
    spec=importlib.util.spec_from_file_location(name,source)
    assert spec and spec.loader
    target=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    return target

old=module_from_source("old_cross_stage_brain",sys.argv[1])
new=module_from_source("new_cross_stage_brain",sys.argv[2])
case_count=0
for provider,source in (("frenchstream",sys.argv[3]),("neobam",sys.argv[4])):
    doc=json.loads(Path(source).read_text(encoding="utf-8"))
    assert doc.get("memoryRole")=="diagnostic-only" or doc.get("productionWritesAllowed") is False
    rows=[
        x for x in doc["entries"]
        if x.get("providerId")==provider
        and x.get("profile")=="external_player_script_request_bootstrap_v1"
    ]
    assert len(rows)==1,(provider,len(rows))
    row=rows[0]
    assert re.fullmatch(r"[a-f0-9]{64}",str(row["parentArtifactSha256"]))
    assert row["executionObserved"] is True
    assert row["causalExerciseObserved"] is True
    assert row["lastOutcome"]=="exploration_progress_nonpublishable"
    summary=row["networkExecutionSummary"]
    delta=row["networkExecutionDelta"]
    assert summary["deepestStage"]=="player"
    assert delta["candidateDeepestStage"]=="player"
    assert delta["parentDeepestStage"] in {"search","content_lookup"}
    assert delta["stageAdvanced"] is True and delta["stageRankDelta"]>0
    assert summary["externalScriptBootstrapRequestCount"]>0
    assert summary["externalScriptBootstrapStatusBuckets"]["2xx"]>0
    assert summary["externalScriptBootstrapResponseKinds"]==["html"]
    assert summary["playerContinuationRequestCount"]==0
    old_choice=old.player_response_followup([row],provider)
    assert old_choice is None or old_choice["profile"]!="player_response_continuation_v1",old_choice
    new_choice=new.player_response_followup([row],provider)
    assert new_choice and new_choice["profile"]=="player_response_continuation_v1",(provider,new_choice)
    assert new_choice["sourceProfile"]=="external_player_script_request_bootstrap_v1"
    assert new_choice["externalScriptBootstrapTwoXxCount"]==summary["externalScriptBootstrapStatusBuckets"]["2xx"]
    assert new_choice["proofAuthority"] is False
    assert new_choice["publicationAuthority"] is False
    assert "https://" not in repr(new_choice) and "cookie" not in repr(new_choice)
    continuation={**row,"profile":"player_response_continuation_v1","lastSeenAt":"2026-12-10T00:00:00Z"}
    consumed=new.player_response_followup([row,continuation],provider)
    assert consumed is None or consumed["profile"]!="player_response_continuation_v1",consumed
    for name,change in [
        ("no-2xx",lambda x:x["networkExecutionSummary"]["externalScriptBootstrapStatusBuckets"].update({"2xx":0})),
        ("no-scripts",lambda x:x["networkExecutionSummary"].update(externalScriptBootstrapRequestCount=0)),
        ("script-not-exercised",lambda x:x.update(causalExerciseObserved=False)),
        ("wrong-source",lambda x:x["networkExecutionDelta"].update(parentDeepestStage="unknown")),
        ("stage-not-advanced",lambda x:x["networkExecutionDelta"].update(stageAdvanced=False)),
        ("no-stage-rank",lambda x:x["networkExecutionDelta"].update(stageRankDelta=0)),
        ("player-already-continued",lambda x:x["networkExecutionSummary"].update(playerContinuationRequestCount=1)),
        ("nonmatching-parent",lambda x:x.update(parentArtifactSha256="")),
        ("new-identity-contradiction",lambda x:x["lastExecutionEvidence"].update(identityContradictionsAfter=1,identityContradictionsBefore=0)),
    ]:
        invalid=copy.deepcopy(row)
        change(invalid)
        verdict=new.player_response_followup([invalid],provider)
        assert not verdict or verdict["profile"]!="player_response_continuation_v1",(provider,name,verdict)
    case_count+=1
print(f"FIELD_TESTBENCH_REAL_PLAYER_SCRIPT_CONTINUATION old_ignored={case_count} "
      f"new_next_evidence={case_count} native_media_verified=0 provider_mutations=0 "
      "proof_authority=false replay_uses_historical_sanitized_memory=true")
