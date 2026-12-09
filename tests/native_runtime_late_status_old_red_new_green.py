#!/usr/bin/env python3
"""Independent old/red new/green bounded native HTTP status sampling test.

Synthetic official NuvioTV-format log lines, not provider-response evidence.
The old first-50 sampler loses late 4xx/DNS after 100 QuickJS events.
The new sampler must preserve all observed HTTP classes without secrets.
"""
import base64
import subprocess
import sys
from pathlib import Path

assert len(sys.argv) == 3, "usage: test.py <old-niakvio> <new-niakvio>"
old, new = (Path(arg).resolve() for arg in sys.argv[1:])
provider = "papadustream"
fixture = "health-tv-1396-s1e1"
raw = [
    'D/PluginRuntime( 100): Fetch result: 200 OK url=https://secret.example/search?token=PRIVATE bodyLen=8 bodyPreview={"ok":1}',
] * 90
raw += [
    "D/Plugin:repo:papadustream( 100): getStreams returned: 0 streams",
] * 105
raw += [
    "D/PluginRuntime( 100): Fetch result: 403 Forbidden url=https://secret.example/player?token=PRIVATE bodyLen=0 bodyPreview=",
    "E/PluginRuntime( 100): Fetch error: java.net.UnknownHostException: https://secret.example/?key=PRIVATE",
]

def run(root):
    process = subprocess.run(
        [sys.executable, str(root / "scripts/sanitize_native_plugin_console.py"),
         "--provider", provider, "--fixture", fixture, "--client", "tv"],
        input="\n".join(raw) + "\n", text=True, capture_output=True, timeout=12,
    )
    assert process.returncode == 0, process.stderr
    wire = process.stdout
    for secret in ("secret.example", "PRIVATE", "https://", "token=", "bodyPreview", "UnknownHostException"):
        assert secret not in wire, (str(root), secret)
    events = [
        dict(field.split("=", 1) for field in line.split()[1:] if "=" in field)
        for line in wire.splitlines()
        if line.startswith("FIELD_NATIVE_RUNTIME_LOG_DIAGNOSTIC ")
    ]
    quickjs = [line for line in wire.splitlines()
               if line.startswith("FIELD_NATIVE_QUICKJS_DIAGNOSTIC ")]
    return wire, events, quickjs

old_wire, old_events, old_quickjs = run(old)
new_wire, new_events, new_quickjs = run(new)
assert len(old_events) == 50 and {x["http_class"] for x in old_events} == {"2xx"}, old_wire
assert len(old_quickjs) == len(new_quickjs) == 100
assert len(new_events) <= 50, new_events
assert {x["http_class"] for x in new_events if x["phase"] == "fetch_status"} == {"2xx", "4xx"}, new_events
assert any(x["phase"] == "fetch_error" and x["category"] == "dns_error"
           for x in new_events), new_events
assert any(x.get("resource_kind") == "player_path_hint"
           and x.get("response_shape") == "empty_body" for x in new_events)
assert "observed=92 status_classes_scanned=all_observed_log_events" in new_wire
assert all(x.get("owner") == "client_runtime_unattributed"
           and x.get("provider_mutation_allowed") == "false"
           and x.get("proof_authority") == "false"
           for x in new_events)
print("FIELD_TESTBENCH_NATIVE_LATE_STATUS old_first50_loses_4xx=true "
      "old_quickjs_break_loses_dns=true new_scans_observed_log=true "
      "classes=2xx,4xx runtime_dns_retained=true raw_secrets_retained=false "
      "provider_mutation=false native_media_certified=false provider_repairs=0")
