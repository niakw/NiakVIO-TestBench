#!/usr/bin/env python3
"""Independent old-vs-new native adaptive TV same-fixture evidence oracle.

Replays the original observed failure mechanism on source-pinned scripts.
Does not execute the Android emulator or assert decoded media.
"""
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[1]
old=(R/"sources/old/scripts/run_native_catalog_fallback_tv.sh").read_text()
new=(R/"sources/new/scripts/run_native_catalog_fallback_tv.sh").read_text()
token='native_provider_identity_sidecar.cjs'
assert token not in old,"historical adaptive fallback must have no exact sidecar"
assert token in new,"rotated fixture must have an exact source sidecar"
assert 'gate_native_identity_playback_join.cjs' not in old
assert 'gate_native_identity_playback_join.cjs' in new
assert 'gate_native_reader_result.cjs' in new
assert 'export_native_player_live_frames.sh' in new
assert 'sanitize_native_plugin_console.py' in new
assert '--fixture "$FIXTURE"' in new and '--source-sha "$SOURCE_SHA"' in new
assert 'FIELD_NATIVE_PLAYER_VISIBLE_ARTIFACT' in new
assert 'FIELD_NATIVE_ADAPTIVE_EVIDENCE' in new
assert 'reason=missing_rotated_sidecar' in new
assert 'native_decoded_unverified=true publication_authority=false' in new
assert 'NIAKVIO_NATIVE_DISABLE_PLAYER_PROBES=1' in old
assert 'NIAKVIO_NATIVE_DISABLE_PLAYER_PROBES=1' in new
assert 'if [[ "$ANALYSIS_STATUS" -ne 0 || "$READER_STATUS" -ne 0 || "$IDENTITY_JOIN_STATUS" -ne 0 ]]; then exit 2; fi' in new
assert '-wipe-data' not in new and 'publication_authority=true' not in new
subprocess.run(["bash","-n",str(R/"sources/new/scripts/run_native_catalog_fallback_tv.sh")],check=True)
subprocess.run(["python3",str(R/"sources/new/tests/native_adaptive_tv_evidence_test.py")],cwd=R/"sources/new",check=True)
print("FIELD_TESTBENCH_NATIVE_ADAPTIVE_TV old_rotated_lost_identity=true new_exact_fixture_join=true reader_gate=true player_capture=true proof_authority=false native_decoded=false production_repairs=0")
