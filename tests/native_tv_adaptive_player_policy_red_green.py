#!/usr/bin/env python3
"""Independent red/green oracle of the corrupted adaptive TV runner.

Old source must fail shell parsing; current exact source must pass both syntax
and real matched/mismatched/global policy execution without needing Android.
"""
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[1]
old=R/"sources/old/scripts/run_native_catalog_fallback_tv.sh"
new=R/"sources/new/scripts/run_native_catalog_fallback_tv.sh"
assert old.is_file() and new.is_file()
original=old.read_text(encoding="utf-8")
repaired=new.read_text(encoding="utf-8")
broken=subprocess.run(["bash","-n",str(old)],text=True,capture_output=True)
healthy=subprocess.run(["bash","-n",str(new)],text=True,capture_output=True)
assert broken.returncode!=0,("old was not a syntactically corrupt runner",broken.stderr)
assert healthy.returncode==0,("new syntax still broken",healthy.stderr)
assert repaired.count("python3 \"$RESTAGE\" tv --fixture")==1
assert repaired.count("python3 \"$REQUEST_CONTRACT\" tv --fixture")==1
assert repaired.count("python3 \"$PROVIDER_LOADING\" tv --manifest")==1
assert repaired.count("FIELD_NATIVE_ADAPTIVE_EVIDENCE")==1
assert repaired.count("FIELD_NATIVE_ADAPTIVE_FALLBACK")==1
assert repaired.endswith("exit 0")
assert "player_probes_enabled=$((1-DISABLE_PLAYER_PROBES))" in repaired
assert "source-sha \"$SOURCE_SHA\"" in repaired
assert "gate_native_identity_playback_join.cjs" in repaired
assert original.count("TARGET_PROVIDER=\"$(printenv NIAKVIO_TARGET_PROVIDER || true)\"")>1
targeted=subprocess.run(["python3",str(R/"sources/new/tests/native_adaptive_tv_evidence_test.py")],
    cwd=R/"sources/new",text=True,capture_output=True)
assert targeted.returncode==0,(targeted.stdout,targeted.stderr)
assert "certified_repairs=0" in targeted.stdout
print("FIELD_TESTBENCH_ADAPTIVE_TV_POLICY old_bash_invalid=true new_bash_valid=true targeted_1=true global_0=true stale_risk_rejected=true official_decode=false certified_repairs=0")
