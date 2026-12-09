#!/usr/bin/env python3
"""Independent old/red new/green for exact France-only inspector mismatch."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

assert len(sys.argv) == 3, "usage: witness.py OLD_NIAKVIO_ROOT NEW_NIAKVIO_ROOT"
old = Path(sys.argv[1]).resolve()
new = Path(sys.argv[2]).resolve()
source = Path("scripts/inspect_provider_fast_bundle_plans.py")
old_text = (old / source).read_text(encoding="utf-8")
new_text = (new / source).read_text(encoding="utf-8")
assert "manifest = load(MANIFEST)" in old_text
assert "projection_active_provider_rows" not in old_text
assert "projection_active_provider_rows" in new_text
assert "rows = active_bundle_rows()" in new_text

sys.path.insert(0, str(new / "scripts"))


def module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


old_module = module(old / source, "old_inspector")
new_module = module(new / source, "new_inspector")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "providers").mkdir()
    (root / "vf").mkdir()
    (root / "providers/global.js").write_text("function getStreams(){return []}\n")
    (root / "providers/anime-fr.js").write_text("function getStreams(){return []}\n")
    (root / "manifest.json").write_text(json.dumps({"scrapers": [
        {"id": "global", "enabled": True, "filename": "providers/global.js"},
    ]}))
    (root / "vf/manifest.json").write_text(json.dumps({"scrapers": [
        {"id": "anisama", "enabled": True, "filename": "../providers/anime-fr.js"},
    ]}))
    legacy = {row["id"]: row for row in old_module.load(root / "manifest.json")["scrapers"]}
    assert "anisama" not in legacy, legacy  # Old false bundle-missing.
    corrected = new_module.active_bundle_rows(root)
    assert "anisama" in corrected and (root / corrected["anisama"]["filename"]).is_file()
    assert corrected["anisama"]["filename"] == "providers/anime-fr.js"
assert (new / "tests/inspect_provider_fast_bundle_union_test.py").is_file()
subprocess.run(
    [sys.executable, str(new / "tests/inspect_provider_fast_bundle_union_test.py")],
    cwd=new, check=True,
)

# The same exact source also checks that the V20 legacy test recognizes the
# season/episode-aware V21 JSON decoder rather than demanding old source text.
assert (
    "_spv219JsonProviderValues(JSON.parse(rawSearchValue), meta, season, mediaType)"
    in (new / "scripts/provider_base_store.py").read_text(encoding="utf-8")
)
assert "function _spv219JsonProviderValues" in (new / "scripts/provider_base_store.py").read_text(encoding="utf-8")
assert (
    "_spv219JsonProviderValues(JSON.parse(rawSearchValue), meta, season, mediaType)"
    in (new / "tests/provider_response_value_correlation_v20_test.py").read_text(encoding="utf-8")
)
print("FIELD_TESTBENCH_FRANCE_UNION old_bundle_missing=true new_france_bundle_found=true "
      "strict_projection_preserved=true season_aware_json_preserved=true "
      "provider_media_certified=false")
