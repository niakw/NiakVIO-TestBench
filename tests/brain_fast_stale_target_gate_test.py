#!/usr/bin/env python3
"""Independent exact-source Fast stale target family/handoff verifier.

Two named Census snapshots are real metadata. The isolated Git snapshots and
unrelated handoff noise are synthetic, with zero native or mutation authority.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"sources/fast-target-contract"
HELPER=SOURCE/"scripts/fast_repair_target_scope.sh"
WORKFLOW=SOURCE/".github/workflows/provider-fast-repair.yml"
PREFLIGHT=SOURCE/"scripts/early_fast_repair_preflight.sh"
FIXTURE=ROOT/"tests/fixtures/fast_plan_census_metadata_drift_48040439542.json"
data=json.loads(FIXTURE.read_text(encoding="utf-8"))
assert shutil.which("git") and shutil.which("jq")
assert data["sourceRevisions"][0]["runId"]=="48034947715"
assert data["sourceRevisions"][1]["runId"]=="48040439542"
assert data["targetProviders"]==["corsflix","primewire"]
assert data["safety"]=={
  "providerMutationAuthority":False,
  "publicationAuthority":False,
  "mediaProofAuthority":False,
}
assert "source scripts/fast_repair_target_scope.sh" in WORKFLOW.read_text()
assert 'old_census" = "$new_census"' in WORKFLOW.read_text()
assert 'git diff --quiet "$GITHUB_SHA" "$remote_main"' in WORKFLOW.read_text()
assert 'causal_plan_slice()' in PREFLIGHT.read_text()
subprocess.run(["bash","-n",str(HELPER)],check=True,timeout=10)

def shell(command:list[str],cwd:Path,input_text:str=""):
    return subprocess.run(command,cwd=cwd,input=input_text,text=True,
        capture_output=True,timeout=10)

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    assert shell(["git","init","-q"],root).returncode==0
    assert shell(["git","config","user.email","bench@example.invalid"],root).returncode==0
    assert shell(["git","config","user.name","NiakVIO TestBench"],root).returncode==0
    folder=root/"automation"
    folder.mkdir()
    plan_path=folder/"provider-repair-batch-plan-latest.json"
    handoff_path=folder/"provider-repair-learn-handoff-v1.json"
    handoffs={
      "schemaVersion":1,
      "providers":{
        "corsflix":{"owner":"LEARN","preferredProfile":"document_request_contract_mining_v2","publicationAllowed":False},
        "primewire":{"owner":"LEARN","preferredProfile":"document_request_contract_mining_v2","publicationAllowed":False},
        "outside":{"owner":"LEARN","preferredProfile":"irrelevant_v1","publicationAllowed":False},
      },
    }
    def commit(plan:dict,ledger:dict,tag:str)->str:
        plan_path.write_text(json.dumps(plan,sort_keys=True)+"\n",encoding="utf-8")
        handoff_path.write_text(json.dumps(ledger,sort_keys=True)+"\n",encoding="utf-8")
        cp=shell(["git","add","automation"],root)
        assert cp.returncode==0,cp.stderr
        cp=shell(["git","commit","-qm",tag],root)
        assert cp.returncode==0,(tag,cp.stderr)
        cp=shell(["git","rev-parse","HEAD"],root)
        assert cp.returncode==0
        return cp.stdout.strip()
    def compare(prior:str,after:str,targets="corsflix,primewire"):
        return shell([
            "bash","-c",'source "$1" "$2" "$3" "$4"',
            "bench",str(HELPER),prior,after,targets
        ],root)
    original=commit(data["before"],handoffs,"source-old")
    changed=copy.deepcopy(handoffs)
    changed["providers"]["outside"]["preferredProfile"]="different_v2"
    changed["providers"]["new-sibling"]={"owner":"LEARN","preferredProfile":"new_v3"}
    metadata=commit(data["after"],changed,"unrelated-census-and-handoff")
    stable=compare(original,metadata)
    assert stable.returncode==0,(stable.stdout,stable.stderr)
    assert "plan_equal=true handoff_equal=true" in stable.stdout
    assert "authority=negative-only" in stable.stdout

    changed_target=copy.deepcopy(changed)
    changed_target["providers"]["primewire"]["preferredProfile"]="new_player_v4"
    handoff_diverged=commit(data["after"],changed_target,"selected-target-handoff")
    assert compare(metadata,handoff_diverged).returncode!=0, "a selected LEARN handoff changes authority"

    new_family=copy.deepcopy(data["after"])
    new_family["groups"][1]["causalIssueSignature"]="new-causal-failure"
    altered_family=commit(new_family,changed_target,"causal-family-change")
    assert compare(handoff_diverged,altered_family).returncode!=0

    missing=copy.deepcopy(new_family)
    missing["groups"]=[g for g in missing["groups"] if "primewire" not in g.get("providers",[])]
    missing_family=commit(missing,changed_target,"remove-target-family")
    assert compare(altered_family,missing_family).returncode!=0

    assert compare(original,metadata,"not-selected").returncode!=0
    assert compare("invalid",metadata).returncode!=0
    assert compare(metadata,"invalid").returncode!=0

print(
 "FIELD_TESTBENCH_REAL_FAST_TARGET_SCOPE source_main=74f8780d "
 "census_snapshots=2 unrelated_changes_ignored=true "
 "selected_handoff_change_rejected=true selected_causal_family_change_rejected=true "
 "missing_target_family_rejected=true invalid_ref_rejected=true "
 "publication_authority=false native_playback=false production_repairs=0"
)
