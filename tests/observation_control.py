#!/usr/bin/env python3
"""Exercise the exact observation-memory module using local media evidence only."""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--observation-module', type=Path, required=True)
    parser.add_argument('--duration-report', type=Path, required=True)
    args = parser.parse_args()
    path = args.observation_module.resolve()
    data = path.read_bytes()
    source_blob = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
    source_ref = subprocess.check_output(['git', '-C', str(path.parent), 'rev-parse', 'HEAD'], text=True).strip()
    expected_blob = subprocess.check_output(['git', '-C', str(path.parent), 'rev-parse', 'HEAD:./brain_observation_memory.py'], text=True).strip()
    assert source_blob == expected_blob, 'modified observation module bytes'
    spec = importlib.util.spec_from_file_location('observation_memory', path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    report = json.loads(args.duration_report.read_text(encoding='utf-8'))
    assert report['scope'] == 'synthetic_loopback_only' and report['passed'] == report['total'] == 9
    assert report['nativeClientTested'] is False and report['productionRepairs'] == 0
    evidence = report['decode']
    # These are synthetic observations, not provider repairs or live Brain memory.
    def row(stamp, run_id, sample, reason):
        return {'lastSeenAt': stamp, 'lastObservedAt': stamp, 'lastObservedRunId': run_id,
                'lastOutcome': 'executed_inconclusive' if sample['passed'] else 'rejected',
                'lastReason': reason, 'lastExecutionEvidence': deepcopy(sample)}

    early = row('2026-01-01T10:00:00Z', 'synthetic-early', evidence['late5'], 'short_test_only')
    late = row('2026-01-01T10:01:00Z', 'synthetic-late', evidence['late30'], 'late_decode_failure')
    late['networkExecutionSummary'] = {'httpStatus': report['http']['bad_segment']['status']}
    generation = {'lastSeenAt': '2026-01-01T10:02:00Z', 'lastOutcome': 'not_generated',
                  'lastExecutionEvidence': {}, 'lastReason': 'generation_only'}
    newer = row('2026-01-01T10:03:00Z', 'synthetic-newer', evidence['good30'], 'controlled_decode_only')

    def merged(a, b, prior=True, incoming=True):
        current = deepcopy(a)
        mod.merge_observation_fields(current, b, prior_executed=prior, incoming_executed=incoming)
        return current

    short_then_long = merged(early, late)
    after_generation = merged(late, generation, incoming=False)
    after_stale = merged(late, early)
    recovered = merged(generation, late, prior=False)
    invalid = merged(late, {**early, 'lastObservedAt': 'invalid'})
    fresh = merged(late, newer)
    detached = merged(early, late)
    detached['lastExecutionEvidence']['frames'] = -1
    checks = {
        'short_success_does_not_override_long_failure': short_then_long == late,
        'generation_only_keeps_executed_evidence': after_generation['lastExecutionEvidence'] == late['lastExecutionEvidence'] and after_generation['lastOutcome'] == 'rejected',
        'generation_updates_seen_not_observed': after_generation['lastSeenAt'] == generation['lastSeenAt'] and after_generation['lastObservedAt'] == late['lastObservedAt'] and after_generation['lastObservedRunId'] == 'synthetic-late',
        'stale_replay_cannot_replace_observation': after_stale == late,
        'executed_evidence_replaces_generation_only': recovered['lastExecutionEvidence'] == late['lastExecutionEvidence'] and recovered['lastObservedAt'] == late['lastObservedAt'],
        'invalid_timestamp_cannot_replace_dated_observation': invalid == late,
        'new_observation_removes_old_network_evidence': fresh == newer and 'networkExecutionSummary' not in fresh,
        'incoming_evidence_deep_copied': late['lastExecutionEvidence']['frames'] == evidence['late30']['frames'] != -1,
    }
    print(json.dumps({'scope': 'synthetic_observation_memory_only', 'niakvioRef': source_ref,
                      'sourceBlob': source_blob, 'checks': checks, 'passed': sum(checks.values()),
                      'total': len(checks), 'fixtureFrames': {k: v['frames'] for k, v in evidence.items()},
                      'productionRepairs': 0, 'brainGenerationTested': False,
                      'nativeClientTested': False, 'liveMemoryWritten': False}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
