#!/usr/bin/env python3
"""Independent old-vs-new native fixture scheduling contract, synthetic only."""
from pathlib import Path
import json
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
old=ROOT/"sources/old/scripts/run_native_corpus_tv_suite.sh"
new=ROOT/"sources/new/scripts/run_native_corpus_tv_suite.sh"
old_bytes=old.read_text(encoding="utf-8")
new_bytes=new.read_text(encoding="utf-8")
needle="scripts/native_node_witness_schedule.py"
assert needle not in old_bytes,"old launcher unexpectedly knows about Node fixture handoff"
assert needle in new_bytes,"new TV launcher does not consume current-source Node fixture handoff"
assert "TARGETED_CANONICAL_FILTER=1" in new_bytes
ledger=json.loads((ROOT/"sources/new/automation/native-node-source-witnesses.json").read_text())
assert ledger["schemaVersion"]==1 and ledger["sourceRunId"]=="48065719541"
assert ledger["sourceNiakvioSha"]=="b368b3ab3acaccb63d9ace423ad7e9e64e00981a"
assert ledger["authority"]=="node-fixture-scheduling-only"
assert all(ledger[x] is False for x in
           ("proofAuthority","publicationAuthority","nativePlaybackAuthority"))
assert {w["provider"] for w in ledger["witnesses"]}=={
    "french-manga","neko-sama","kurage","purstream"}
assert len({w["provider"] for w in ledger["witnesses"]})==len(ledger["witnesses"])
assert all(w["nodeMinimalStreams"]>0 and w["identityContradictions"]==0
           and w["identityStatus"] in ("unknown","match")
           and w["syntheticTmdbFallbackCount"]==0
           for w in ledger["witnesses"])
assert "https://" not in json.dumps(ledger) and "Cookie" not in json.dumps(ledger)
subprocess.run([sys.executable,str(ROOT/"sources/new/tests/native_node_witness_schedule_test.py")],
               cwd=ROOT/"sources/new",check=True)
print("FIELD_TESTBENCH_SOURCE_PINNED_NATIVE_WITNESS old_lacked=true new_uses=true exact_census=false same_fixture=true independent_baseline=true decoded_media=false certified_repairs=0")
