#!/usr/bin/env python3
"""Validate TestBench reports, not production eligibility or remote availability."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
import re
from pathlib import Path
import subprocess

SUITES = {
    'media': ('synthetic_loopback_only', 7),
    'transport': ('synthetic_loopback_only', 10),
    'range': ('synthetic_loopback_only', 6),
    'duration': ('synthetic_loopback_only', 9),
    'identity': ('synthetic_local_only', 7),
    'observation': ('synthetic_observation_memory_only', 8),
}
CHECK_NAMES = {
    'media': ('mp4_video_audio_decode', 'hls_video_audio_decode', 'html_200_rejected', 'truncated_200_rejected', 'video_dimensions', 'audio_sample_rate', 'mp4_byte_identity'),
    'transport': ('direct_http_mp4_all_frames', 'direct_http_second_audio_all_frames', 'direct_http_hls_all_frames', 'hls_playlist_requested', 'hls_every_segment_requested', 'audio_languages', 'audio_sample_rates', 'subtitle_language', 'subtitle_content', 'video_resolution'),
    'range': ('range_exact_bytes_and_header', 'out_of_bounds_range_rejected', 'non_faststart_full_decode', 'seek_decodes_25_frames', 'nonzero_ranges_observed', 'no_range_negative_control'),
    'duration': ('playlist_http_200', 'bad_segment_http_200', 'missing_http_404', 'good_5_seconds', 'good_30_seconds', 'late_failure_not_visible_in_5_seconds', 'late_failure_rejected_at_30_seconds', 'bad_segment_requested', 'short_media_not_counted_as_5_seconds'),
    'identity': ('exact_niakvio_decoder_positive_for_all', 'equal_metadata_and_frame_counts', 'wrong_video_detected', 'same_video_remux_verified', 'audio_tracks_have_distinct_decoded_content', 'wrong_audio_despite_same_language_tags_detected', 'different_video_same_audio_verified'),
    'observation': ('short_success_does_not_override_long_failure', 'generation_only_keeps_executed_evidence', 'generation_updates_seen_not_observed', 'stale_replay_cannot_replace_observation', 'executed_evidence_replaces_generation_only', 'invalid_timestamp_cannot_replace_dated_observation', 'new_observation_removes_old_network_evidence', 'incoming_evidence_deep_copied'),
}
SOURCE_FILES = {
    'identity': ('decoderBlob', 'scripts/media_sample_decode.cjs'),
    'observation': ('sourceBlob', 'scripts/brain_observation_memory.py'),
}


def current_source_pins(root):
    ref = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    pins = {}
    for name, (key, path) in SOURCE_FILES.items():
        raw = (root / path).read_bytes()
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        expected = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD:' + path], text=True).strip()
        require(blob == expected, f'{path}: modified Core checkout bytes')
        pins[name] = (ref, key, blob)
    return pins


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('non-finite JSON constant')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique,
                      parse_constant=reject_constant)


def validate_raw_types(reports):
    transport = reports['transport']['decoded_video_frames']
    require(all(type(v) is int for v in transport.values()), 'transport: non-integer frames')
    ran = reports['range']
    for key in ('full_decode', 'seek_decode', 'no_range_decode'):
        row = ran[key]
        require(isinstance(row, list) and len(row) == 2 and all(type(v) is int for v in row)
                and row[1] >= 0, 'range: invalid decode pair')
    for row in reports['duration']['decode'].values():
        require(type(row['frames']) is int and type(row['expectedFrames']) is int
                and 0 <= row['frames'] <= row['expectedFrames'], 'duration: invalid frames')
        wall = row['wallSeconds']
        require(type(wall) in (int, float) and math.isfinite(wall) and wall >= 0,
                'duration: invalid elapsed time')
    identity = reports['identity']
    for row in identity['sampleDecoder']:
        require(row['attempted'] is True and type(row['framesDecoded']) is int,
                'identity: invalid decoder result types')
    for row in identity['observations']:
        require(row['shape'] == [320, 180] and all(type(v) is int for v in row['shape'])
                and type(row['frames']) is int and row['frames'] == 50
                and type(row['duration']) in (int, float) and row['duration'] == 2
                and row['languages'] == ['eng', 'fra'], 'identity: fixture metadata mismatch')
        audio = row['audioSha256']
        require(isinstance(audio, list) and len(audio) == 2, 'identity: invalid audio digest count')
        require(all(isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v)
                    for v in [row['videoSha256'], *audio]), 'identity: invalid digest')


def validate(reports, pins):
    require(set(reports) == set(SUITES), 'missing or unexpected suite')
    for name, (scope, count) in SUITES.items():
        r = reports[name]
        require(r.get('scope') == scope, f'{name}: wrong scope')
        checks = r['checks']
        require(isinstance(checks, dict) and set(checks) == set(CHECK_NAMES[name]) and len(checks) == count and all(v is True for v in checks.values()), f'{name}: failed or missing checks')
        require(type(r['passed']) is int and type(r['total']) is int and r['passed'] == r['total'] == count, f'{name}: inconsistent counters')
        for fields, expected in [(('productionRepairs', 'production_repairs'), 0), (('nativeClientTested', 'native_client_tested'), False)]:
            present = [r[k] for k in fields if k in r]
            require(len(present) == 1 and type(present[0]) is type(expected) and present[0] == expected, f'{name}: invalid scope claim')
        if name in pins:
            ref, key, blob = pins[name]
            require(r.get('niakvioRef') == ref and r.get(key) == blob, f'{name}: source pin mismatch')
    validate_raw_types(reports)
    require(reports['transport']['decoded_video_frames'] == {'mp4': 50, 'hls': 50, 'second_audio': 50}, 'transport: frame mismatch')
    ran = reports['range']
    require(ran['full_decode'] == [0, 100] and ran['seek_decode'] == [0, 25] and ran['no_range_decode'][0] != 0 and ran['no_range_decode'][1] < 100, 'range: inconsistent decode')
    duration = reports['duration']
    for name, seconds, expected, success in [('good5', 5, 50, True), ('good30', 30, 300, True), ('late5', 5, 50, True), ('late30', 30, 300, False), ('short5', 5, 50, False)]:
        row = duration['decode'][name]
        require(all(type(row[k]) is int for k in ('frames', 'expectedFrames', 'requestedMediaSeconds', 'exitCode')), 'duration: malformed numeric evidence')
        require(row['requestedMediaSeconds'] == seconds and row['expectedFrames'] == expected and row['frames'] >= 0, 'duration: wrong budget')
        require(row['passed'] is success and (row['exitCode'] == 0 and row['frames'] == expected) is success, 'duration: contradictory result')
    require(duration['decode']['short5']['frames'] == 30, 'duration: short fixture mismatch')
    require([duration['http'][k]['status'] for k in ('playlist', 'bad_segment', 'missing')] == [200, 200, 404], 'duration: HTTP evidence mismatch')
    identity = reports['identity']
    require(len(identity['sampleDecoder']) == 3 and all(s == {'attempted': True, 'outcome': 'decoded', 'framesDecoded': 1} for s in identity['sampleDecoder']), 'identity: sample decode mismatch')
    a, b, c = identity['observations']
    require(a['videoSha256'] != b['videoSha256'] and a['videoSha256'] == c['videoSha256'] and a['audioSha256'] == b['audioSha256'] and a['audioSha256'] == c['audioSha256'][::-1] and a['audioSha256'][0] != a['audioSha256'][1], 'identity: contradictory decoded content')
    observation = reports['observation']
    require(observation.get('brainGenerationTested') is False and observation.get('liveMemoryWritten') is False, 'observation: invalid learning claim')
    require(set(observation['fixtureFrames']) == set(duration['decode']) and all(type(v) is int and v >= 0 for v in observation['fixtureFrames'].values()), 'observation: invalid fixture counts')
    # Observation consumes the same completed duration report, not another decode.
    require(observation['fixtureFrames'] == {k: v['frames'] for k, v in duration['decode'].items()}, 'observation: inconsistent fixture result')
    return sum(count for _, count in SUITES.values())


def negative_controls(reports, pins):
    mutations = [
        ('negative_range_frames', lambda x: x['range']['no_range_decode'].__setitem__(1, -1)),
        ('float_transport_frames', lambda x: x['transport']['decoded_video_frames'].update(mp4=50.0)),
        ('boolean_range_exit', lambda x: x['range']['full_decode'].__setitem__(0, False)),
        ('wrong_identity_metadata', lambda x: x['identity']['observations'][0].update(frames=1)),
        ('malformed_identity_digest', lambda x: x['identity']['observations'][1].update(videoSha256='bad')),
        ('nonboolean_decoder_flag', lambda x: x['identity']['sampleDecoder'][0].update(attempted=1)),
        ('overbudget_duration_frames', lambda x: x['duration']['decode']['late30'].update(frames=999)),
        ('negative_wall_seconds', lambda x: x['duration']['decode']['good30'].update(wallSeconds=-1)),
        ('nonfinite_wall_seconds', lambda x: x['duration']['decode']['good30'].update(wallSeconds=float('nan'))),
        ('missing_suite', lambda x: x.pop('range')),
        ('wrong_scope', lambda x: x['media'].update(scope='production')),
        ('boolean_counter', lambda x: x['media'].update(passed=True)),
        ('inflated_counter', lambda x: x['media'].update(total=99)),
        ('false_check', lambda x: x['media']['checks'].update(mp4_video_audio_decode=False)),
        ('nonboolean_check', lambda x: x['media']['checks'].update(mp4_video_audio_decode=1)),
        ('substituted_check', lambda x: x['media']['checks'].update(unexpected=x['media']['checks'].pop('mp4_video_audio_decode'))),
        ('native_claim', lambda x: x['identity'].update(nativeClientTested=True)),
        ('production_claim', lambda x: x['media'].update(production_repairs=1)),
        ('ambiguous_scope_alias', lambda x: x['media'].update(productionRepairs=0)),
        ('wrong_source', lambda x: x['observation'].update(sourceBlob='0'*40)),
        ('wrong_frame_count', lambda x: x['transport']['decoded_video_frames'].update(mp4=1)),
        ('late_failure_promoted', lambda x: x['duration']['decode']['late30'].update(passed=True)),
        ('identity_contradiction', lambda x: x['identity']['observations'][1].update(videoSha256=x['identity']['observations'][0]['videoSha256'])),
        ('live_memory_claim', lambda x: x['observation'].update(liveMemoryWritten=True)),
    ]
    checks = {}
    for name, mutate in mutations:
        changed = deepcopy(reports)
        mutate(changed)
        try:
            validate(changed, pins)
        except ValueError:
            checks[name] = True
        else:
            checks[name] = False
    try:
        json.loads('{"scope": "a", "scope": "b"}', object_pairs_hook=unique)
    except ValueError:
        checks['duplicate_json_key'] = True
    else:
        checks['duplicate_json_key'] = False
    try:
        json.loads('{"x": NaN}', object_pairs_hook=unique, parse_constant=reject_constant)
    except ValueError:
        checks['nonfinite_json_constant'] = True
    else:
        checks['nonfinite_json_constant'] = False
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reports', type=Path, required=True)
    parser.add_argument('--expected-ref')
    parser.add_argument('--core-root', type=Path, required=True)
    args = parser.parse_args()
    reports = {name: load(args.reports / f'{name}.json') for name in SUITES}
    pins = current_source_pins(args.core_root)
    count = validate(reports, pins)
    checks = negative_controls(reports, pins)
    refs = {}
    if args.expected_ref:
        actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        require(actual == args.expected_ref, 'wrong checkout SHA')
        for name in (*SUITES, 'evidence'):
            path = f'tests/{name}_control.py'
            raw = Path(path).read_bytes()
            expected = subprocess.check_output(['git', 'show', f'HEAD:{path}'])
            require(raw == expected, f'{path}: modified checkout bytes')
            refs[path] = hashlib.sha256(raw).hexdigest()
    print(json.dumps({'scope': 'synthetic_report_consistency_only', 'benchRef': args.expected_ref,
                      'sourceSha256': refs, 'coreRef': pins['identity'][0], 'validatedAssertions': count,
                      'negativeChecks': checks, 'passed': sum(checks.values()), 'total': len(checks),
                      'reportSha256': {name: hashlib.sha256((args.reports / f'{name}.json').read_bytes()).hexdigest() for name in SUITES},
                      'productionRepairs': 0, 'publicationAuthority': False, 'nativeClientTested': False}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
