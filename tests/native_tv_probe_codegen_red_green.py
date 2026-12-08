#!/usr/bin/env python3
"""Source-pinned real Kotlin generator RED→GREEN for actual TV probe budget."""
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[1]
old=R/"sources/old"
new=R/"sources/new"
p="tests/native_evidence_codegen_pipeline_test.py"
old_text=(old/p).read_text(encoding="utf-8")
new_text=(new/p).read_text(encoding="utf-8")
assert 'max_player_probes=4' in old_text
assert 'targeted_adaptive_path.write_text(tv_source' in old_text
assert 'max_player_probes=1' in new_text
assert 'targeted_adaptive_path.write_text(targeted_source' in new_text
assert 'rows.take(4).forEachIndexed' in new_text
assert 'rows.take(1).forEachIndexed' in new_text
assert 'rows.take(0).forEachIndexed' in new_text
before=subprocess.run(["python3",p],cwd=old,text=True,capture_output=True,timeout=45)
assert before.returncode!=0,("old preflight must reproduce the real failure",before.stdout[-1000:])
assert 'assert "rows.take(1).forEachIndexed"' in before.stderr,before.stderr[-1800:]
after=subprocess.run(["python3",p],cwd=new,text=True,capture_output=True,timeout=45)
assert after.returncode==0,(after.stdout[-1000:],after.stderr[-1800:])
assert "native evidence production-player codegen pipeline tests passed" in after.stdout
print("FIELD_TESTBENCH_TV_PROBE_CODEGEN old_false_red=true new_green=true 4_probe_corpus_preserved=true 1_probe_targeted=true 0_probe_global=true native_playback=false certified_repairs=0")
