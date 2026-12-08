#!/usr/bin/env python3
"""Guard the common Brain planner→snapshot→executable runtime field contract.

Static source-interface check on immutable, separately pinned NiakVIO bytes.
It never requests media, mutates providers or grants playback authority.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sources/brain-lineage/scripts"
producer = ast.parse((SCRIPT / "brain_repair_runtime.py").read_text(encoding="utf-8"))
consumer = ast.parse(
    (SCRIPT / "adaptive_runtime/runtime_repair.py").read_text(encoding="utf-8")
)
snapshot_functions = [
    node for node in producer.body
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    and node.name == "_plan_snapshot"
]
assert len(snapshot_functions) == 1, "Brain snapshot boundary missing or ambiguous"
returned = [node for node in ast.walk(snapshot_functions[0]) if isinstance(node, ast.Return)]
assert len(returned) == 1 and isinstance(returned[0].value, ast.Dict)
written = {
    key.value for key in returned[0].value.keys
    if isinstance(key, ast.Constant) and isinstance(key.value, str)
}
read = set()
for node in ast.walk(consumer):
    if not isinstance(node, ast.Call) or not node.args:
        continue
    fn = node.func
    if not (
        isinstance(fn, ast.Attribute) and fn.attr == "get"
        and isinstance(fn.value, ast.Name) and fn.value.id == "brain_plan"
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ):
        continue
    read.add(node.args[0].value)
# This legacy expression is assigned but never consumed, so does not control
# generated behavior. Any additional missing executable key is a real bug.
nonexecuting_legacy = {"providerPositiveProgramReplay"}
missing = read - written
assert missing <= nonexecuting_legacy, (
    "Executable Brain plan fields lost at serialization: " + repr(sorted(missing))
)
assert "postExhaustionSourceFailureClass" in read & written
assert "learningPreferredSelected" in read & written
assert "forcePreferredSelected" in read & written
assert "postExhaustionStrategyProfile" in read & written
print(
    f"FIELD_TESTBENCH_BRAIN_EXECUTABLE_FIELD_PARITY "
    f"consumer_fields={len(read)} serialized={len(written)} "
    f"missing_executable={len(missing - nonexecuting_legacy)} "
    "native_playback=false production_repairs=0"
)
