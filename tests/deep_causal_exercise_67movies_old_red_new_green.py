#!/usr/bin/env python3
"""Independent old/red new/green for NiakVIO Deep sandbox causal chaining.

The evidence shape is from LEARN 67movies #48196398345: profile
player_response_continuation_v1, player reached, 0 returned media and 0
role-attributed continuation fetches, yet historical Deep chained on generic
provider-frontier progress. No source requests or media playback happen here.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

assert len(sys.argv)==3,"usage: old_red_new_green.py <oldNiakvio> <newNiakvio>"
old,new=(Path(x).resolve() for x in sys.argv[1:])
probe=r"""
import json
import sys
from pathlib import Path
src=Path(sys.argv[1])
sys.path.insert(0,str(src/"scripts"))
import runtime_repair as runtime
import deep_repair_loop as deep

def result(observations):
    return {"key":"aio:67movies","status":"no_streams","score":100,
      "evidence":{"streams_returned":0,"streams_playable":0,
                  "identity_contradiction_count":0,"malformed_request_count":0},
      "tests":[{"stream_count":0,"streams_returned":0,"streams_playable":0,
                "runtime_errors":0,"network_observations":observations}]}

base=result([{"status":200,"infrastructure":False,"stage":"search"}])
player=result([{"status":200,"infrastructure":False,"stage":"search"},
              {"status":200,"infrastructure":False,"stage":"player"}])
used=result([{"status":200,"infrastructure":False,"stage":"search"},
             {"status":200,"infrastructure":False,"stage":"player",
              "provider_function_names":["playerResponseContinuation"]}])
boot=result([{"status":200,"infrastructure":False,"stage":"search"},
             {"status":200,"infrastructure":False,"stage":"player",
              "provider_function_names":["externalPlayerScriptBootstrap"]}])
cont={"key":"67movies:continuation","runtime_repair":{
    "profile":"player_response_continuation_v1"},
    "brain_repair_plan":{"failureClass":"media_extraction_gap"}}
bootstrap={"key":"67movies:bootstrap","runtime_repair":{
    "profile":"external_player_script_request_bootstrap_v1"},
    "brain_repair_plan":{"failureClass":"media_extraction_gap"}}
generic={"key":"67movies:generic","runtime_repair":{
    "profile":"chain_terminal_extractor_v1"}}
assert runtime.compare_exploration_progress(base,player)[0]
before=deep.choose_repair_variant(base,[(cont,player)],exploration_chain_enabled=True)[2]
with_exercise=deep.choose_repair_variant(base,[(cont,used)],exploration_chain_enabled=True)[2]
bootstrap_no_exercise=deep.choose_repair_variant(base,[(bootstrap,player)],exploration_chain_enabled=True)[2]
bootstrap_exercise=deep.choose_repair_variant(base,[(bootstrap,boot)],exploration_chain_enabled=True)[2]
generic_frontier=deep.choose_repair_variant(base,[(generic,player)],exploration_chain_enabled=True)[2]
print(json.dumps({"unexercised_continuation":before,
 "true_continuation":with_exercise,
 "unexercised_bootstrap":bootstrap_no_exercise,
 "true_bootstrap":bootstrap_exercise,
 "generic":generic_frontier},sort_keys=True))
"""
def inspect(root):
    env=os.environ.copy()
    p=subprocess.run([sys.executable,"-c",probe,str(root)],text=True,
        cwd=root,env=env,capture_output=True,timeout=50)
    assert p.returncode==0,(root,p.stderr)
    return json.loads(p.stdout)
b,a=inspect(old),inspect(new)
assert b["unexercised_continuation"]=="safe_diagnostic_frontier",b
assert b["unexercised_bootstrap"]=="safe_diagnostic_frontier",b
assert a["unexercised_continuation"]=="rejected_best_raw_quality",a
assert a["unexercised_bootstrap"]=="rejected_best_raw_quality",a
for name in ["true_continuation","true_bootstrap","generic"]:
    assert a[name]=="safe_diagnostic_frontier",(name,a)
assert a != b
print("FIELD_TESTBENCH_REAL_CAUSAL_EXERCISE_67MOVIES "
      "old_unexercised_child_chained=true new_false_progress_rejected=true "
      "source_learning_run=48196398345 "
      "bootstrap_other_family_independent=true "
      "exercised_continuation_retained=true generic_frontier_retained=true "
      "provider_mutations=0 native_playback=0 certified_repairs=0")
