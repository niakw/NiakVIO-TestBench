#!/usr/bin/env python3
"""Independent old/new screenshot exporter contract on real pinned NiakVIO code."""
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[1]
old=R/"sources/screen-old"
new=R/"sources/screen-new"
old_export=(old/"scripts/export_native_player_live_frames.sh").read_text()
new_export=(new/"scripts/export_native_player_live_frames.sh").read_text()
old_kotlin=(old/"scripts/native_player_diagnostics_codegen.py").read_text()
new_kotlin=(new/"scripts/native_player_diagnostics_codegen.py").read_text()
assert 'getExternalFilesDir("niakvio-native-tests")' not in old_kotlin
assert 'getExternalFilesDir("niakvio-native-tests")' in new_kotlin
assert 'file.copyTo(java.io.File(externalDir, file.name), overwrite = true)' in new_kotlin
assert 'exec-out cat "/sdcard/Android/data/' not in old_export
assert 'exec-out cat "/sdcard/Android/data/' in new_export
assert 'adb exec-out run-as "$package" cat' in old_export
assert 'adb exec-out run-as "$package" cat' in new_export
assert "valid_png" in new_export and "status=exported" in new_export
assert "proof_authority=false" in new_export
subprocess.run(["bash","-n",str(new/"scripts/export_native_player_live_frames.sh")],check=True)
contract=subprocess.run(
    ["python3",str(new/"tests/native_player_live_export_test.py")],
    cwd=new,text=True,capture_output=True,
)
assert contract.returncode==0,(contract.stdout,contract.stderr)
assert "app-private external fallback" in contract.stdout
print("FIELD_TESTBENCH_TV_PLAYER_FRAMES old_private_only=true new_app_scoped_fallback=true run_as_denied_mock=true png_corrupt_rejected=true official_media_decoded=false repairs=0")
