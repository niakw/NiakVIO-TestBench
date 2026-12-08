#!/usr/bin/env python3
"""Independent old-red/new-green replay for the real native proof publisher.

The evidence is deliberately synthetic. This test proves the classification
boundary only: it is NOT a native playback, decoded video or repaired provider.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import types
from pathlib import Path

assert len(sys.argv) == 3, "old and new importer source paths required"
scope = types.ModuleType("current_provider_scope")
scope.projection_active_provider_rows = lambda: []
sys.modules["current_provider_scope"] = scope

def importer(name: str, file_path: str):
    spec = importlib.util.spec_from_file_location(name, file_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

old = importer("old_proof_importer", sys.argv[1])
new = importer("new_proof_importer", sys.argv[2])
def empty():
    return {"schemaVersion": 1, "fixtures": {}, "proofs": []}

payload = {
    "evidenceComplete": True,
    "generatedAt": "2026-12-08T22:43:44Z",
    "observations": [{
        "observationLayer": "player",
        "failureClass": "healthy",
        "provider": "hindmoviez",
        "fixture": "avengers-endgame-2019",
        "requestType": "movie",
        "client": "tv"
    }]
}

def proof_log(*, identity: bool, motion: str, scope: str = "avengers-endgame-2019",
              transport: bool = True, collection: bool = True) -> str:
    return "\n".join([
        "FIELD_NATIVE_IDENTITY_PLAYBACK_JOIN provider=hindmoviez fixture=" + scope
        + " client=tv exact_provider_bytes=true exact_stream_join=true"
        + " identity_matches=1 transport_verified=" + str(transport).lower()
        + " complete=" + str(identity).lower()
        + " blocking_stage=" + ("none" if identity else "stream_identity_unverified"),
        "FIELD_NATIVE_CORPUS_COLLECTION_GATE fixture=" + scope
        + " complete=" + str(collection).lower()
        + " media_verified=1 player_terminals=1",
        "FIELD_NATIVE_VISUAL_TEMPORAL provider=hindmoviez fixture=" + scope
        + " state=" + motion + " in_player_frames=2",
    ]) + "\n"

with tempfile.TemporaryDirectory(prefix="proof-publisher-bench-") as directory:
    root = Path(directory)
    diag = root / "tv-native-corpus-avengers-endgame-2019-brain.json"
    native = root / "tv-native-corpus-avengers-endgame-2019.log"
    diag.write_text(json.dumps(payload), encoding="utf-8")

    # Real cohort-shaped false positive: the player is healthy, but identity
    # fails and two frame captures are static. Historically this was published.
    native.write_text(proof_log(identity=False, motion="static_or_low_change",
                                transport=False), encoding="utf-8")
    old_result, new_result = empty(), empty()
    assert old.merge_diagnostics(old_result, root, "48172573874") is True
    assert len(old_result["proofs"]) == 1
    assert new.merge_diagnostics(new_result, root, "48172573874") is False
    assert not new_result["proofs"]
    negatives = 1

    for specimen in [
        proof_log(identity=True, motion="static_or_low_change"),
        proof_log(identity=True, motion="transition_into_visible_scene_unverified"),
        proof_log(identity=True, motion="changing_visible_scene_candidate", transport=False),
        proof_log(identity=False, motion="changing_visible_scene_candidate"),
        proof_log(identity=True, motion="changing_visible_scene_candidate", collection=False),
        proof_log(identity=True, motion="changing_visible_scene_candidate", scope="wrong-movie"),
        proof_log(identity=True, motion="changing_visible_scene_candidate")
          + proof_log(identity=False, motion="changing_visible_scene_candidate").splitlines()[0] + "\n",
    ]:
        native.write_text(specimen, encoding="utf-8")
        state = empty()
        assert new.merge_diagnostics(state, root, "48172573874") is False
        assert not state["proofs"]
        negatives += 1
    native.unlink()
    assert not new.merge_diagnostics(empty(), root, "48172573874")
    negatives += 1

    # Synthetic positive checks the importer logic, not the underlying media.
    native.write_text(proof_log(identity=True, motion="changing_visible_scene_candidate"),
                      encoding="utf-8")
    good = empty()
    assert new.merge_diagnostics(good, root, "48172573874") is True
    assert len(good["proofs"]) == 1
    assert good["proofs"][0]["devices"]["tv"]["runId"] == "48172573874"

print("FIELD_TESTBENCH_NATIVE_PROOF_PUBLISHER old_false_positive=1 "
      f"new_refused={negatives} synthetic_positive=1 "
      "real_client_execution=false certified_repairs=0")
