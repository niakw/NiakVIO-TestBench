#!/usr/bin/env python3
"""Independent old-red/new-green replay for real TV source-head drift.

No emulated playback or source media is fabricated. Only the exact source
selection and Brain attribution contract are tested.
"""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: test.py <old NiakVIO> <new NiakVIO>"
old, new = (Path(arg).resolve() for arg in sys.argv[1:])
old_workflow = (old / ".github/workflows/brain-android-tv-emulator-feedback.yml").read_text()
new_workflow = (new / ".github/workflows/brain-android-tv-emulator-feedback.yml").read_text()
assert "ref: ${{ env.NATIVE_SOURCE_SHA }}" in old_workflow
assert "Resolve actual native execution source from attested TV matrix" not in old_workflow
assert "ref: ${{ steps.execution_source.outputs.sha }}" in new_workflow
assert "Adopt attested native source for downstream Brain routing" in new_workflow
assert "resolve_native_reader_execution_source.py" in new_workflow
sys.path.insert(0, str(new / "scripts"))
spec = importlib.util.spec_from_file_location(
    "native_reader_source_replay", new / "scripts/resolve_native_reader_execution_source.py"
)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

head = "7b55290d53c8dafbcc86ec1d0640ed4a92ec02fa"
early = "2e3cc0ab27e81e14709d67730ff8df45da37aa0f"
late = "1549704b98deac0431f8288a8b914ea292ee66b9"
cases = [
    ("zone-streaming", "the-queen-s-gambit-2020-s01e01", early, "vf/manifest.json"),
    ("neko-sama", "high-school-of-the-dead-2010-s01e01", early, "manifest.json"),
    ("papadustream", "health-tv-1396-s1e1", early, "manifest.json"),
    ("french-manga", "health-anime-95479-s1e1", late, "manifest.json"),
    ("kurage", "health-anime-1429-s1e1", late, "manifest.json"),
    ("purstream", "health-movie-157336", late, "manifest.json"),
]
run = {
    "name": "NATIVE - Device Corpus Tests",
    "path": ".github/workflows/native-corpus-device-targeted.yml",
    "event": "workflow_dispatch",
    "head_branch": "main",
    "head_sha": head,
    "status": "completed",
    "conclusion": "failure",
}
for provider, fixture, pin, manifest in cases:
    assert pin != head  # Old workflow would import against the wrong bytes.
    jobs = [
        {"name": "resolve", "conclusion": "success", "steps": [
            {"name": "Resolve selected devices and manifests", "conclusion": "success"}]},
        {"name": f"native-corpus (tv, {fixture}, {provider}, {manifest}, global, false, false, {pin})",
         "conclusion": "failure", "steps": [
             {"name": "Checkout exact Niakvio generation", "conclusion": "success"}]},
    ]
    log = (
        "2026-12-09T05:59:24.1110256Z FIELD_NATIVE_TARGET_SOURCE_ATTESTATION "
        f"source_sha={pin} provider={provider} fixture={fixture} device=tv candidate=false"
    )
    source, reason = mod.selected_source(run, jobs, log, head)
    assert source == pin and reason == "exact-pinned-native-source", (provider, source, reason)
    negatives = [
        (jobs, log + "\n" + log),
        (jobs, log.replace("candidate=false", "candidate=true")),
        (jobs, log.replace("candidate=false", "candidate=unknown")),
        (jobs, log.replace(f"provider={provider}", "provider=wrong")),
        (jobs[:1], log),
    ]
    no_checkout = copy.deepcopy(jobs)
    no_checkout[1]["steps"][0]["conclusion"] = "failure"
    negatives.append((no_checkout, log))
    for variant, text in negatives:
        try:
            mod.selected_source(run, variant, text, head)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{provider}: forged native source proof accepted")
print(
    "FIELD_TESTBENCH_TV_SOURCE_ATTRIBUTION old_head_misattributed=6 "
    "new_exact_source_reconciled=6 families=3 tamper_negative=36 "
    "native_decode_claims=0 provider_repairs_certified=0"
)
