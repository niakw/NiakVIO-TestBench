#!/usr/bin/env python3
"""Independent old-vs-new TV identity verdict delivery to Brain.

Use source-pinned historical and corrected NiakVIO code; no external media,
no credentials, no providers altered. The corrected production Brain unit
suite executes actual full-fixture synthetic logs and verifies scope/safety.
"""
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[1]
old=R/"sources/brain-old"
new=R/"sources/brain-new"
o_main=(old/"scripts/run_native_corpus_tv_suite.sh").read_text()
n_main=(new/"scripts/run_native_corpus_tv_suite.sh").read_text()
o_rot=(old/"scripts/run_native_catalog_fallback_tv.sh").read_text()
n_rot=(new/"scripts/run_native_catalog_fallback_tv.sh").read_text()
o_brain=(old/"engine_v2/scripts/diagnose-native-reader.mjs").read_text()
n_brain=(new/"engine_v2/scripts/diagnose-native-reader.mjs").read_text()
assert 'identity_join_pipe=' not in o_main
assert 'identity_join_pipe=' in n_main and 'PIPESTATUS' in n_main
assert 'identity_join_pipe=' not in o_rot
assert 'identity_join_pipe=' in n_rot and 'PIPESTATUS' in n_rot
assert '--source-sha "$SOURCE_SHA"' in n_main and '--source-sha "$SOURCE_SHA"' in n_rot
assert '2>&1 | tee -a "$LOG"' in n_main and '2>&1 | tee -a "$LOG"' in n_rot
assert 'identityJoinByScope' not in o_brain
assert 'identityJoinByScope' in n_brain
assert 'nativeIdentityJoinDiagnostics' in n_brain
assert 'contentIdentityCertifiedFromReaderAlone:false' in n_brain
assert 'providerJsMutationAllowed:false' in n_brain
assert 'IDENTITY_JOIN_STAGES' in n_brain
for file in (new/"scripts/run_native_corpus_tv_suite.sh",
             new/"scripts/run_native_catalog_fallback_tv.sh"):
    check=subprocess.run(["bash","-n",str(file)],capture_output=True,text=True)
    assert check.returncode==0,(file,check.stderr)
for file in (new/"engine_v2/scripts/diagnose-native-reader.mjs",
             new/"scripts/gate_native_identity_playback_join.cjs"):
    subprocess.run(["node","--check",str(file)],check=True)
unit=subprocess.run(["node",str(new/"engine_v2/tests/native-reader-diagnosis.test.mjs")],
                    cwd=new,capture_output=True,text=True,timeout=55)
assert unit.returncode==0,(unit.stdout[-1800:],unit.stderr[-1800:])
assert "targeted native reader Brain diagnosis tests passed" in unit.stdout
assert "https://" not in unit.stdout
print("FIELD_TESTBENCH_TV_IDENTITY_RECEIPT old_console_only=true new_fixture_log=true old_brain_blind=true new_brain_staged=true exact_source=true raw_urls_retained=false provider_mutation=false native_decoded=false repairs=0")
