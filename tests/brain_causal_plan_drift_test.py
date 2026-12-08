#!/usr/bin/env python3
"""Independent real-source batch-plan target-drift control for stale Fast Repair.

Do not mistake Census sourceRunId/providerCount/non-target sibling movement for
a *material change to the selected providers' own causal execution family*.
All source rows here are sanitized: no provider request URL or media data.
"""
from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/fast_plan_census_metadata_drift_48040439542.json"
data = json.loads(FIXTURE.read_text(encoding="utf-8"))
assert data["sourceRevisions"][0]["planBlob"] == "b986ee237c5d9b1fa221f5cf229a7773e74b8fed"
assert data["sourceRevisions"][1]["planBlob"] == "5c6040a6c7176bcf658e90710bcdfc15ecb1a942"
assert data["targetProviders"] == ["corsflix", "primewire"]
assert data["safety"] == {
    "providerMutationAuthority": False,
    "publicationAuthority": False,
    "mediaProofAuthority": False,
}

# Keep this exact jq program in sync with the production Fast stale-source
# target-group comparison. It is intentionally bounded to requested providers:
# the caller separately requires unchanged source executors and exact target
# provider census states. Full provider-wide status is not a publication gate.
TARGET_GROUP_JQ = r'''($scope | split(",") | map(select(length > 0)) | unique) as $wanted | {targetGroups: ((.groups // []) | map((.providers // [] | map(select(. as $p | $wanted | index($p))) | unique | sort) as $members | select(($members | length) > 0) | {groupId: (.groupId // ""), repairScope: (.repairScope // ""), selectedProviders: $members, capabilityStrategy: (.capabilityStrategy // ""), runtimeFamilySignature: (.runtimeFamilySignature // ""), causalIssueSignature: (.causalIssueSignature // ""), evidenceDepthSignature: (.evidenceDepthSignature // ""), transportSignature: (.transportSignature // ""), executionPolicy: (.executionPolicy // ""), dynamicVariantProviders: ((.dynamicVariantProviders // []) | map(select(. as $p | $wanted | index($p))) | unique | sort)}) | sort_by(.groupId, .selectedProviders))}'''


def scoped(plan: dict, targets: list[str] | None = None) -> dict:
    argv = ["jq", "-c", "--arg", "scope",
            ",".join(targets if targets is not None else data["targetProviders"]),
            TARGET_GROUP_JQ]
    process = subprocess.run(
        argv, input=json.dumps(plan), text=True, capture_output=True,
        check=True, timeout=10,
    )
    result = json.loads(process.stdout)
    assert set(result) == {"targetGroups"}
    return result

before, after = data["before"], data["after"]
a, b = scoped(before), scoped(after)
assert len(a["targetGroups"]) == 1
assert a == b, (a, b)
assert a["targetGroups"][0]["selectedProviders"] == ["corsflix", "primewire"]

noise = copy.deepcopy(after)
noise["groups"][1]["providerCount"] = 100
noise["groups"][1]["providers"].extend(["arbitrary-unselected", "different-unselected"])
noise["groups"][1]["dynamicVariantProviders"].append("arbitrary-unselected")
assert scoped(noise) == a, "unrelated siblings are not target-causal drift"

changed = copy.deepcopy(after)
changed["groups"][1]["causalIssueSignature"] = "transport_new_cause"
assert scoped(changed) != a
changed = copy.deepcopy(after)
changed["groups"][1]["groupId"] = "new-causal-family"
assert scoped(changed) != a
changed = copy.deepcopy(after)
changed["groups"][1]["repairScope"] = "harness-compatibility"
assert scoped(changed) != a
changed = copy.deepcopy(after)
changed["groups"][1]["capabilityStrategy"] = "different_backend"
assert scoped(changed) != a
changed = copy.deepcopy(after)
changed["groups"][1]["providers"].remove("primewire")
assert scoped(changed) != a
changed = copy.deepcopy(after)
changed["groups"][1]["dynamicVariantProviders"].append("primewire")
assert scoped(changed) != a

assert scoped({"groups": []}) != a, "missing target family must fail closed"
assert scoped(after, ["unrelated"]) != a, "another provider never inherits target proof"
assert scoped(after, ["primewire", "corsflix"]) == a, "target order is inert"

print(
    "FIELD_TESTBENCH_REAL_CAUSAL_PLAN_DRIFT source_census=48034947715 "
    "new_census=48040439542 target_families_unchanged=true "
    "non_target_metadata_ignored=true causal_change_requeues=true "
    "selected_provider_removed_requeues=true safety_publication=false "
    "native_playback=false production_repairs=0"
)
