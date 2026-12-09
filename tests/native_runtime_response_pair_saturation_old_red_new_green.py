#!/usr/bin/env python3
"""Independent old/red new/green native HTTP pair saturation replay.

Synthetic official NuvioTV-format logcat only; no site, stream or decoding
claim. Both source trees are immutable GitHub commits.
"""
import subprocess
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: replay.py <old-source> <new-source>"
before, after = (Path(arg).resolve() for arg in sys.argv[1:])
provider = "zone-streaming"
fixture = "the-queen-s-gambit-2020-s01e01"
raw = [
    "D/PluginRuntime( 100): Fetch result: 403 Forbidden "
    "url=https://secret.example/blob?token=PRIVATE bodyLen=3 bodyPreview=raw",
]
kinds = (
    "search", "episode/1", "player", "episodes.js",
    "asset.js", "media/master.m3u8", "media/master.mpd", "blob",
)
previews = ("", "#EXTM3U", "<?xml", "<html>", '{"x":1}',
            "[1]", "const x=1;", "raw")
for kind in kinds:
    for preview in previews:
        size = 0 if not preview else 60
        raw.append(
            f"D/PluginRuntime( 100): Fetch result: 200 OK "
            f"url=https://secret.example/{kind}?token=PRIVATE "
            f"bodyLen={size} bodyPreview={preview}"
        )
raw.append(
    "D/PluginRuntime( 100): Fetch result: 403 Forbidden "
    "url=https://secret.example/player?token=PRIVATE "
    "bodyLen=300 bodyPreview=<!DOCTYPE html><html>"
)

def run(root):
    child = subprocess.run(
        [sys.executable, str(root/"scripts/sanitize_native_plugin_console.py"),
         "--provider", provider, "--fixture", fixture, "--client", "tv"],
        input="\n".join(raw)+"\n", text=True, capture_output=True, timeout=15,
    )
    assert child.returncode == 0, (root, child.stderr)
    wire = child.stdout
    for secret in ("secret.example", "PRIVATE", "https://", "token=",
                   "bodyPreview", "bodyLen", "<html>"):
        assert secret not in wire, (str(root), secret)
    events = [
        dict(field.split("=", 1) for field in line.split()[1:] if "=" in field)
        for line in wire.splitlines()
        if line.startswith("FIELD_NATIVE_RUNTIME_LOG_DIAGNOSTIC ")
    ]
    assert len(events) <= 50, (root, len(events))
    assert {row["http_class"] for row in events} == {"2xx", "4xx"}
    assert all(row["owner"] == "client_runtime_unattributed"
               and row["provider_mutation_allowed"] == "false"
               and row["proof_authority"] == "false"
               for row in events)
    return wire, events

prior_wire, prior = run(before)
current_wire, current = run(after)
def typed_403_player_html(row):
    return (row.get("http_class") == "4xx"
            and row.get("resource_kind") == "player_path_hint"
            and row.get("response_shape") == "html_prefix")
assert not any(map(typed_403_player_html, prior)), prior
assert any(map(typed_403_player_html, current)), current
assert "observed=66 status_classes_scanned=all_observed_log_events" in current_wire
assert any(row["response_shape"] == "json_object_prefix"
           and row["http_class"] == "2xx" for row in current)
print("FIELD_TESTBENCH_NATIVE_RESPONSE_SATURATION "
      "old_misses_typed_late_403=true new_retains_4xx_player_html_same_event=true "
      "2xx_shape_retained=true output_max50=true observed66=true "
      "raw_url_retained=false source_sanitized_only=true provider_repairs=0")
