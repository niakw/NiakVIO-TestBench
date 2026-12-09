#!/usr/bin/env python3
"""Independent source-pinned old-red/new-green native scheduling control.

A genuinely previously positive canonical fixture is still useful for a native
retest after provider bytes change. Its prior media cannot grant proof.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import types
from pathlib import Path

assert len(sys.argv) == 3, "usage: test.py <old scheduler> <new scheduler>"
reg = {
    "health-movie-157336": {
        "slug": "health-movie-157336", "lane": "movie",
        "mediaType": "movie", "tmdbId": "157336",
        "season": 0, "episode": 0,
    },
    "barbie-2023": {
        "slug": "barbie-2023", "lane": "movie",
        "mediaType": "movie", "tmdbId": "346698",
        "season": 0, "episode": 0,
    },
    "stranger-things-2016-s01e01": {
        "slug": "stranger-things-2016-s01e01", "lane": "tv",
        "mediaType": "tv", "tmdbId": "66732",
        "season": 1, "episode": 1,
    },
}
stub = types.ModuleType("rotating_corpus")
stub.fixture_by_slug = lambda slug: reg[slug]
stub.canonical_lane = lambda item: item.get("lane") or item.get("mediaType")
sys.modules["rotating_corpus"] = stub


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(file))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old = load("native_target_fixture_old", sys.argv[1])
new = load("native_target_fixture_new", sys.argv[2])
with tempfile.TemporaryDirectory() as temp_dir:
    root = Path(temp_dir)
    (root / "providers").mkdir()
    (root / "providers" / "safe.js").write_bytes(b"current production provider")
    previous_hash = hashlib.sha256(b"previous real provider bytes").hexdigest()
    current_hash = hashlib.sha256(b"current production provider").hexdigest()
    assert previous_hash != current_hash
    manifest = {"scrapers": [
        {"id": "SAFE", "enabled": True,
         "filename": "providers/safe.js", "supportedTypes": ["movie", "tv"]}
    ]}
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = {
        "resolved_scope": "explicit", "selected_providers": ["safe"],
        "rows": [{
            "provider_id": "safe", "semantic_type": "movie",
            "status": "playable_unverified", "playable": 1,
            "contradictions": 0, "identity_safe": True,
            "fixture": reg["health-movie-157336"],
        }],
    }
    evidence = {
        "proofAuthority": False, "publicationAuthority": False,
        "sourceNiakvioSha": "a" * 40, "sourceCensusRunId": "12345-retest",
        "rows": [{
            "provider": "safe", "lane": "movie",
            "providerArtifactSha256": previous_hash,
            "status": "playable_unverified", "playable": 1, "verified": 0,
            "proofAuthority": False, "publicationAuthority": False,
            "nativePlaybackAuthority": False,
            "fixture": {"tmdbId": "157336", "mediaType": "movie",
                        "season": 0, "episode": 0},
        }],
    }
    baseline = ["barbie-2023", "stranger-things-2016-s01e01"]
    before, before_exact = old.select_with_retest(
        manifest, "safe", baseline, manifest_path, report, evidence, root=root
    )
    after, after_exact = new.select_with_retest(
        manifest, "safe", baseline, manifest_path, report, evidence, root=root
    )
    assert before == baseline and before_exact == [], before
    assert after == ["health-movie-157336", *baseline], after
    assert after_exact == [], "historic scheduling must NEVER grant current-byte proof"
    assert new.replay_positive_retest_fixtures(
        manifest, "safe", manifest_path, report, evidence, root=root
    ) == []
    assert new.replay_positive_retest_fixtures(
        manifest, "safe", manifest_path, report, evidence,
        root=root, historical_scheduling_only=True
    ) == ["health-movie-157336"]
    wrong = json.loads(json.dumps(report))
    wrong["rows"][0]["contradictions"] = 1
    assert new.select_with_retest(
        manifest, "safe", baseline, manifest_path, wrong, evidence, root=root
    )[0] == baseline
    disabled = json.loads(json.dumps(manifest))
    disabled["scrapers"][0]["enabled"] = False
    try:
        new.select_with_retest(
            disabled, "safe", baseline, manifest_path, report, evidence, root=root
        )
    except ValueError:
        pass
    else:
        raise AssertionError("disabled provider must not receive native schedule")
print("FIELD_TESTBENCH_HISTORICAL_NATIVE_FIXTURE "
      "old_positive_work_lost=true new_positive_work_first=true "
      "independent_rotating_work_preserved=true current_proof=0 "
      "historical_proof_reused=false disabled_provider_blocked=true")
