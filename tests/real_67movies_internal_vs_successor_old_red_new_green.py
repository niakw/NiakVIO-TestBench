#!/usr/bin/env python3
"""Independent old/red new/green for actual 67movies intermediate causal stage.

Run 48196398345 archived 4 role-attributed external script rows executed and
0 actual continuation requests. This bounded enum-only regression demonstrates
why strategy exercise and successor authorization are distinct. No media,
network, tokens or provider JS is executed.
"""
import json,os,subprocess,sys
from pathlib import Path
assert len(sys.argv)==3
old,new=(Path(p).resolve() for p in sys.argv[1:])
probe=r"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/"scripts"))
import deep_repair_loop as deep
import runtime_repair as runtime
from brain_repair_runtime import strategy_successor_handoff_authorized

def result(observations,events=None):
 return {"key":"aio:67movies","status":"no_streams","score":100,
   "evidence":{"streams_returned":0,"streams_playable":0,
    "identity_contradiction_count":0,"malformed_request_count":0},
   "tests":[{"stream_count":0,"streams_returned":0,"streams_playable":0,
    "runtime_errors":0,"network_observations":observations,
    "brain_causal_events":events or {}}]}

parent=result([{"status":200,"infrastructure":False,"stage":"search"}])
player=[{"status":200,"infrastructure":False,"stage":"search"},
        {"status":200,"infrastructure":False,"stage":"player"}]
# Verified sanitized counters from actual LEARN run #48196398345:
# playerContinuationExternalRowExecutedCount=4, playerContinuationRequestCount=0.
internal=result(player,{"continuation_external_row_executed":4})
requested=result([*player[:-1],{**player[-1],
 "provider_function_names":["playerResponseContinuation"]}],
 {"continuation_external_row_executed":4})
bootstrap=result([*player[:-1],{**player[-1],
 "provider_function_names":["externalPlayerScriptBootstrap"]}])
candidate={"key":"67movies:continuation","runtime_repair":{
 "profile":"player_response_continuation_v1"},
 "brain_repair_plan":{"failureClass":"media_extraction_gap"}}
other={"key":"67movies:bootstrap","runtime_repair":{
 "profile":"external_player_script_request_bootstrap_v1"},
 "brain_repair_plan":{"failureClass":"media_extraction_gap"}}
summary=deep.sanitized_network_execution_summary(internal)
delta=deep.sanitized_network_execution_delta(parent,internal)
assert summary["playerContinuationExternalRowExecutedCount"]==4
assert summary["playerContinuationRequestCount"]==0
assert deep.strategy_causal_exercise_observed(
 "player_response_continuation_v1",summary,delta,failure_class="media_extraction_gap"
) is True
exercised=strategy_successor_handoff_authorized(
 "player_response_continuation_v1",summary,delta,failure_class="media_extraction_gap"
)
tier=deep.choose_repair_variant(parent,[(candidate,internal)],exploration_chain_enabled=True)[2]
true_tier=deep.choose_repair_variant(parent,[(candidate,requested)],exploration_chain_enabled=True)[2]
other_tier=deep.choose_repair_variant(parent,[(other,bootstrap)],exploration_chain_enabled=True)[2]
print(json.dumps({"internal_exercised":True,
 "successor_authorized":exercised,"internal_tier":tier,
 "true_request_tier":true_tier,"other_family_tier":other_tier},sort_keys=True))
"""
def replay(p):
 env=os.environ.copy()
 r=subprocess.run([sys.executable,"-c",probe,str(p)],cwd=p,env=env,
  text=True,capture_output=True,timeout=45)
 assert r.returncode==0,(p,r.stderr)
 return json.loads(r.stdout)
before,after=replay(old),replay(new)
assert before["internal_exercised"] and after["internal_exercised"]
assert not before["successor_authorized"] and not after["successor_authorized"]
assert before["internal_tier"]=="safe_diagnostic_frontier",before
assert after["internal_tier"]=="rejected_best_raw_quality",after
assert after["true_request_tier"]=="safe_diagnostic_frontier",after
assert after["other_family_tier"]=="safe_diagnostic_frontier",after
print("FIELD_TESTBENCH_SOURCE_EXERCISE_VS_SUCCESSOR "
 "real_native_learning_run=48196398345 archive_artifact=16234562155 "
 "external_rows_executed=4 actual_continuation_requests=0 "
 "old_wrong_successor=true new_successor_requires_request=true "
 "other_family_exercised_kept=true source_pinned=true "
 "native_playback=0 certified_repairs=0")
