#!/usr/bin/env python3
"""Prove the REAL Node worker accepts genuine reader-script causal events.

An unrestricted VM callback is not adequate provenance: the production worker
requires that the event originate from the specific provider-owned helper
function's call stack. Also confirm direct spoofing from getStreams is rejected.
No network, media playback, stored URL, or production mutation.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources" / "actual-fast-health"
WORKER = UPSTREAM / "scripts" / "provider_worker.cjs"
assert WORKER.is_file()
fixture = {
    "tmdbId": "11", "mediaType": "movie",
    "title": "Synthetic Movie", "year": 2020, "category": "movie",
}
context = {
    "locale": "fr-FR", "platform": "android",
    "networkLimits": {"maxFetches": 1, "maxRedirects": 1,
                      "maxResponseBytes": 65536,
                      "maxTotalResponseBytes": 65536,
                      "maxDistinctHosts": 1},
}
def worker(source: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="brain-reader-attestation-") as td:
        provider = Path(td) / "provider.js"
        provider.write_text(source, encoding="utf-8")
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": os.environ.get("HOME", ""),
        }
        run = subprocess.run(
            ["node", str(WORKER), str(provider),
             json.dumps(fixture), json.dumps(context)],
            cwd=UPSTREAM, env=env, text=True, capture_output=True,
            timeout=18,
        )
        lines = [line for line in run.stdout.splitlines()
                 if line.startswith("NUVIO_HEALTH_RESULT=")]
        assert run.returncode == 0 and lines, (
            "worker_protocol_failure", run.returncode
        )
        return json.loads(lines[-1].split("=", 1)[1])

authentic = worker('''
async function externalPlayerScriptBootstrap() {
  globalThis.__nuvioBrainCausalEvent("external_script_candidates_empty");
  return [];
}
module.exports={getStreams:async function(){
  await externalPlayerScriptBootstrap();
  return [];
}};
''')
spoof = worker('''
module.exports={getStreams:async function(){
  globalThis.__nuvioBrainCausalEvent("external_script_candidates_empty");
  return [];
}};
''')
correct = int((authentic.get("brain_causal_events") or {})
              .get("external_script_candidates_empty") or 0)
wrong = int((spoof.get("brain_causal_events") or {})
            .get("external_script_candidates_empty") or 0)
assert correct >= 1, ("reader_causal_owner_missing", correct)
assert wrong == 0, ("reader_causal_spoof_accepted", wrong)
print("FIELD_BRAIN_WORKER_CAUSAL_ATTESTATION "
      "authentic=true spoof_rejected=true "
      "real_worker=true native_playback=false publication=false")
