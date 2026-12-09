#!/usr/bin/env python3
"""Independent old/red vs new/green for source-pinned Brain JS compiler."""
from pathlib import Path
import shutil
import subprocess
import sys

assert len(sys.argv)==3, "usage: ... BEFORE AFTER"
before,after=(Path(x).resolve() for x in sys.argv[1:])
oracle=after/"tests/brain_player_response_continuation_test.py"
assert oracle.is_file()
for root in (before,after):
    assert (root/"scripts/adaptive_runtime/runtime_recovery_generator.py").is_file()
old_oracle=before/"tests/brain_player_response_continuation_test.py"
old_oracle.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(oracle,old_oracle)

def replay(root):
    return subprocess.run(
        [sys.executable,str(root/"tests/brain_player_response_continuation_test.py")],
        cwd=root,text=True,capture_output=True,timeout=120,check=False)

old=replay(before)
assert old.returncode!=0,"old compiler unexpectedly accepted conditional member branches"
assert "assert len(rows)==1 and rows[0][" in old.stderr, (
    "historical red was not caused by the conditional-member fixture",
    old.stdout[-1000:],old.stderr[-2200:])
new=replay(after)
assert new.returncode==0,("new compiler failed",new.stdout[-1000:],new.stderr[-2400:])
assert "FIELD_BRAIN_PLAYER_RESPONSE_CONTINUATION" in new.stdout,new.stdout
print("FIELD_TESTBENCH_BRAIN_CONDITIONAL_MEMBERS "
      "old_exact_conditional_member_unresolved=true "
      "new_two_same_origin_branches_executed=true "
      "cross_origin_and_sensitive_routes_blocked=true "
      "unrelated_profile_preserved=true "
      "production_writes=false native_playback=false certified_repairs=0")
