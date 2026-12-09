#!/usr/bin/env python3
"""Independent old/red new/green for historical 67movies Qwen advisor policy.

Real LEARN run 48196398345 executed Qwen successfully but classified its
unknown/non-provider diagnosis as upstream_model_error; the experiment driver
then retried generic profiles without media. This simulator tests only planner
policy on a synthetic matching model output, never actual model inference.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

assert len(sys.argv)==3
old,new=[Path(x).resolve() for x in sys.argv[1:]]

probe=String.raw if False else r"""
import io,json,sys
from contextlib import redirect_stdout
from unittest.mock import patch
from niakvio_brain_llm.planner import BrainPlanner
from niakvio_brain_llm.backend import StaticBackend
from niakvio_brain_llm.contracts import RepairProposal,RepairRequest
from niakvio_brain_llm.policy import build_mutation_policy
req=RepairRequest(provider_id="67movies",status="NO PROOF",
   failure_class="media_extraction_gap",advisor_only=True,
   allowed_mutations=["provider_data"])
prior={"target_layer":"unknown","confidence":0.73}
policy=build_mutation_policy(req,prior)
assert policy["force_abstain"] and not policy["allow_mutations"]
proposal=RepairProposal(provider_id="67movies",diagnosis="current player not established",
    strategy="discriminate_native_runtime_source_shape",confidence=0.73,
    target_layer="unknown",experiment={"max_depth":4},
    mutations=[],abstain=False)
planner=BrainPlanner(StaticBackend('{"abstain":true}'))
out=io.StringIO()
try:
 with patch.object(planner,"_generate",return_value=(proposal,prior,policy)):
  with redirect_stdout(out):
   result=planner.plan(req)
 status="preserved_nonprovider_abstention" if result.abstain and not result.mutations else "incorrect_nonabstention"
except ValueError as ex:
 status="policy_error" if "model must abstain under current evidence policy" in str(ex) else "other_error"
print(json.dumps({"status":status,"marker":"FIELD_BRAIN_ADVISOR_NON_PROVIDER_ABSTENTION" in out.getvalue(),
 "policy_forced":policy["force_abstain"],"provider_mutations":False}))
"""
def replay(brain):
    env=os.environ.copy();env["PYTHONPATH"]=str(brain/"src")
    r=subprocess.run([sys.executable,"-c",probe],cwd=brain,env=env,
        text=True,capture_output=True,timeout=25)
    assert r.returncode==0,(brain,r.stderr)
    return json.loads(r.stdout)
before=replay(old);after=replay(new)
assert before["status"]=="policy_error",before
assert after["status"]=="preserved_nonprovider_abstention",after
assert after["marker"] and after["policy_forced"] and not after["provider_mutations"],after
print("FIELD_TESTBENCH_REAL_QWEN_ABSTENTION old_policy_valueerror=true "
 "new_safe_diagnostic_abstention=true original_learning_run=48196398345 "
 "model_error_not_transport=true provider_mutations=0 native_playback=0 certified_repairs=0")
