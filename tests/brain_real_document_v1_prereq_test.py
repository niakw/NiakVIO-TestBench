#!/usr/bin/env python3
"""Replay three real Learning document-v1 false-negative rows (sanitized).

Cases are selected from immutable Learning artifacts Corsflix 48030952856
and Primewire 48030944265; no URLs, cookies, code or playable media retained.
"""
from __future__ import annotations
import copy
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"sources/brain-lineage/scripts"))
import brain_repair_runtime as brain
import run_brain_learning_sandbox as sandbox

# sha256 of original downloaded ZIP artifacts, not a claim that CI downloads
# the ZIP or replays their live network traffic.
zip_sha={
 "corsflix":"917530f78df3012f9c52a333d14728f34fb84f6b43d0d8b0f5736346dd625289",
 "primewire":"cd7028d2c07522fd80cbb00fe803f2fcf26fc2eec322d6030e25b5a771a90a65",
}
assert all(len(value)==64 for value in zip_sha.values())
observed=[
 ("corsflix","77c7dcfd039c1340d739461c7270e506b3da610000ded7ad9b0caf859d900afd","content_lookup",47,8),
 ("corsflix","5db4a802f8c8489fdb9a370726f6ccbeec7839860e4fc61bbf859db40be92b7c","content_lookup",54,17),
 ("primewire","81ee0287ce650b13b19434df9509b2264489a65560cfe96fec3b3351dea3e602","episode",12,3),
]
rows=[]
for provider,parent,stage,requests,request_delta in observed:
    row={
      "providerId":provider,
      "parentArtifactSha256":parent,
      "profile":"document_request_contract_mining_v1",
      "failureClass":"media_extraction_gap",
      "executionObserved":True,
      "causalExerciseObserved":True,
      "lastOutcome":"rejected",
      "successes":0,"failures":1,"consecutiveFailures":1,
      "networkExecutionSummary":{
          "deepestStage":stage,"providerRequestCount":requests,
          "successfulPlayerResponseCount":0,
      },
      "networkExecutionDelta":{"providerRequestDelta":request_delta},
    }
    assert len(parent)==64 and request_delta>0
    assert brain.strategy_causal_exercise_observed(
       row["profile"],row["networkExecutionSummary"],
       row["networkExecutionDelta"],failure_class=row["failureClass"],
    ) is False
    projected=brain.reproject_legacy_document_player_evidence(row)
    assert projected is not row
    assert projected["historicalCausalReprojection"] is True
    assert projected["executionObserved"] is True
    assert projected["causalExerciseObserved"] is False
    assert projected["lastOutcome"]=="executed_inconclusive"
    assert projected["failures"]==projected["consecutiveFailures"]==0
    assert projected["parentArtifactSha256"]==parent
    assert row["lastOutcome"]=="rejected" and row["failures"]==1
    rows.append(row)

# The consumer that suppresses Learning strategies must not retain stale
# debits after the planner has made its read-only causal re-projection.
sandbox_rows=sandbox._negative_entries({"experimentMemory":{"entries":rows}})
assert len(sandbox_rows)==3
assert all(x["causalExerciseObserved"] is False and x["failures"]==0 for x in sandbox_rows)

at_player=copy.deepcopy(rows[0])
at_player["networkExecutionSummary"]["deepestStage"]="player"
at_player["networkExecutionSummary"]["successfulPlayerResponseCount"]=1
assert brain.reproject_legacy_document_player_evidence(at_player)==at_player
assert brain.strategy_causal_exercise_observed(
  at_player["profile"],at_player["networkExecutionSummary"],
  at_player["networkExecutionDelta"],failure_class="media_extraction_gap",
) is True
for other in ("search_gap","chain_terminal_gap"):
    broad={**rows[0],"failureClass":other}
    assert brain.reproject_legacy_document_player_evidence(broad)==broad
    assert brain.strategy_causal_exercise_observed(
       broad["profile"],broad["networkExecutionSummary"],
       broad["networkExecutionDelta"],failure_class=other,
    ) is True
for key,value in (("deepestStage","invalid"),("successfulPlayerResponseCount",True)):
    bad=copy.deepcopy(rows[0]);bad["networkExecutionSummary"][key]=value
    assert brain.reproject_legacy_document_player_evidence(bad)==bad
bad=copy.deepcopy(rows[0]);bad["networkExecutionDelta"]["providerRequestDelta"]=2.5
assert brain.reproject_legacy_document_player_evidence(bad)==bad
print("FIELD_TESTBENCH_REAL_DOCUMENT_V1_HISTORY cases=3 source_learning_runs=2 "+
      "debit_failures_after=0 search_chain_unchanged=true player_rejection_preserved=true "+
      "source_artifact_hashes_recorded=true native_playback=false production_repairs=0")
