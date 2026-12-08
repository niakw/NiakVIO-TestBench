#!/usr/bin/env python3
"""Independent source-pinned quick-boot regression for official NiakVIO TV CI.

This validates launcher configuration only, not ADB boot or decoded media.
The old source must be rejected, the corrected source accepted; no production
provider or proof authority is modified by this test.
"""
from __future__ import annotations

import argparse
import re
import shlex
from pathlib import Path


TV_STEP = "Execute six works across every provider in isolated Android TV emulator"
BUILD_STEP = "Create TV AVD snapshot on cache miss"
MOBILE_STEP = "Execute six works across every provider in isolated Mobile emulator"


def step_body(content: str, name: str) -> str:
    header = re.search(r"(?m)^      - name: " + re.escape(name) + r"\s*$", content)
    if header is None:
        raise AssertionError(f"missing workflow step: {name}")
    body = content[header.end():]
    next_step = re.search(r"(?m)^      - name: ", body)
    return body[: next_step.start()] if next_step else body


def flags_for_step(content: str, name: str) -> list[str]:
    body = step_body(content, name)
    rows = re.findall(r"(?m)^\s+emulator-options:\s*(\S[^\n]*)$", body)
    if len(rows) != 1:
        raise AssertionError(f"expected one emulator-options setting: {name}")
    return shlex.split(rows[0])


def assess(content: str) -> tuple[bool, str]:
    if "Restore TV AVD snapshot and matching debug signing key" not in content:
        raise AssertionError("the TV AVD cache contract disappeared")
    if "Rebind TV adb authorization after AVD cache restore" not in content:
        raise AssertionError("the TV ADB authorization rebind disappeared")
    prepare = step_body(content, BUILD_STEP)
    if 'script: echo "Generated clean TV AVD snapshot."' not in prepare:
        raise AssertionError("the TV snapshot preparation step changed")
    tv = step_body(content, TV_STEP)
    mobile = step_body(content, MOBILE_STEP)
    if "run_native_corpus_tv_suite.sh" not in tv or "run_native_corpus_mobile_suite.sh" not in mobile:
        raise AssertionError("official client native corpus runner was replaced")
    options = flags_for_step(content, TV_STEP)
    if not all(token in options for token in ("-no-window", "-gpu", "swiftshader_indirect", "-noaudio", "-no-boot-anim")):
        raise AssertionError("TV software renderer or headless baseline changed")
    if "-wipe-data" in options or "-no-adb" in options:
        raise AssertionError("TV test would delete persisted guest data or block ADB")
    if "-no-snapshot" in options:
        return True, "both_snapshot_load_and_save_disabled"
    if "-no-snapshot-load" in options and "-no-snapshot-save" in options:
        return True, "cold_boot_with_no_snapshot_save"
    if "-no-snapshot-save" in options:
        return False, "unsafe_quickboot_load_remains_enabled"
    return False, "no_guaranteed_cold_boot"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expect", choices=("unsafe", "safe"), required=True)
    args = parser.parse_args()
    content = args.source.read_text(encoding="utf-8")
    cold_boot, why = assess(content)
    expected = args.expect == "safe"
    if cold_boot != expected:
        raise AssertionError(f"expected {args.expect}, actual cold_boot={cold_boot}: {why}")
    print(
        f"FIELD_TESTBENCH_NATIVE_TV_COLD_BOOT source={args.source.parent.parent.parent} "
        f"expected={args.expect} cold_boot={str(cold_boot).lower()} reason={why} "
        "native_boot_executed=false native_playback=false production_repairs=0"
    )


if __name__ == "__main__":
    main()
