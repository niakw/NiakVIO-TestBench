#!/usr/bin/env python3
"""Independent old-red/new-green source-pinned native fixture resolver check."""
import json
import pathlib
import subprocess
import sys
old, new = (pathlib.Path(x).resolve() for x in sys.argv[1:3])
old_workflow = (old / ".github/workflows/native-corpus-device-targeted.yml").read_text()
new_workflow = (new / ".github/workflows/native-corpus-device-targeted.yml").read_text()
assert 'lab = json.loads(Path(".github/triggers/nuvio-client-lab.json")' in old_workflow
assert 'fixture_slugs = set()' in old_workflow
assert 'from rotating_corpus import fixture_by_slug' not in old_workflow
assert 'from rotating_corpus import fixture_by_slug' in new_workflow
assert 'canonical_target = fixture_by_slug(target_fixture)' in new_workflow
assert 'FIELD_NATIVE_TARGET_FIXTURE_AUTHORITY state=canonical' in new_workflow
assert 'fixture_slugs = set()' not in new_workflow
legacy = json.loads((old / ".github/triggers/nuvio-client-lab.json").read_text())
legacy_names = {row["slug"] for row in legacy["fixtures"]}
assert "interstellar-2014" not in legacy_names, "old failure must reproduce"
assert "interstellar" in legacy_names
for slug, lane in [
    ("interstellar-2014", "movie"),
    ("superman-2025", "movie"),
    ("breaking-bad-s01e01", "tv"),
    ("jujutsu-kaisen-s01e01", "anime"),
]:
    p = subprocess.run(
        [sys.executable, str(new / "scripts/rotating_corpus.py"), "fixture", slug],
        cwd=new, text=True, capture_output=True, timeout=15
    )
    assert p.returncode == 0, (slug, p.stderr)
    record = json.loads(p.stdout)
    assert record["slug"] == slug and record["lane"] == lane
    if slug in ("interstellar-2014", "superman-2025"):
        assert isinstance(record.get("expectedDurationMinutes"), int)
        assert record.get("durationReference") == "tmdb-movie-details-v3"
bad = subprocess.run(
    [sys.executable, str(new / "scripts/rotating_corpus.py"), "fixture", "unknown-fake-2025"],
    cwd=new, text=True, capture_output=True, timeout=15
)
assert bad.returncode != 0
print("FIELD_TESTBENCH_CANONICAL_NATIVE_FIXTURE old_rejected_global_movie=true current_admits_global_movie=true current_admits_series_anime=true unknown_refused=true official_tv_execution=false provider_repairs=0")
