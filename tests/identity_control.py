#!/usr/bin/env python3
"""Synthetic negative controls: decode success is not content or audio identity."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

def run(*args):
    return subprocess.run(args, capture_output=True, check=True, timeout=40).stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--decoder', type=Path, required=True)
    args = parser.parse_args()
    decoder = args.decoder.resolve()
    source_ref = run('git', '-C', str(decoder.parent), 'rev-parse', 'HEAD').decode().strip()
    source_blob = git_blob(decoder.read_bytes())
    assert source_blob == run('git', '-C', str(decoder.parent), 'rev-parse', 'HEAD:./media_sample_decode.cjs').decode().strip(), 'modified decoder bytes'
    with tempfile.TemporaryDirectory(prefix='niakvio-identity-') as tmp:
        root = Path(tmp)
        a, b, swapped = [root / name for name in ('a.mp4', 'b.mp4', 'swapped.mp4')]
        for path, video in [(a, 'testsrc2=size=320x180:rate=25'), (b, 'color=blue:size=320x180:rate=25')]:
            run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', video,
                '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000',
                '-f', 'lavfi', '-i', 'sine=frequency=880:sample_rate=48000',
                '-map', '0:v', '-map', '1:a', '-map', '2:a', '-t', '2',
                '-c:v', 'libx264', '-threads', '1', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-metadata:s:a:0', 'language=eng',
                '-metadata:s:a:1', 'language=fra', '-movflags', '+faststart', str(path))
        run('ffmpeg', '-nostdin', '-v', 'error', '-i', str(a), '-map', '0:v',
            '-map', '0:a:1', '-map', '0:a:0', '-c', 'copy', '-metadata:s:a:0',
            'language=eng', '-metadata:s:a:1', 'language=fra', '-movflags', '+faststart', str(swapped))

        def observe(path):
            streams = json.loads(run('ffprobe', '-v', 'error', '-show_streams',
                                     '-show_format', '-of', 'json', str(path)))
            video = next(s for s in streams['streams'] if s['codec_type'] == 'video')
            audio = [s for s in streams['streams'] if s['codec_type'] == 'audio']
            raw = run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(path),
                      '-map', '0:v:0', '-pix_fmt', 'yuv420p', '-f', 'rawvideo', 'pipe:1')
            return {'shape': [video['width'], video['height']],
                    'frames': len(raw) // (320 * 180 * 3 // 2),
                    'duration': float(streams['format']['duration']),
                    'languages': [s['tags']['language'] for s in audio],
                    'videoSha256': digest(raw),
                    'audioSha256': [digest(run('ffmpeg', '-nostdin', '-v', 'error', '-xerror',
                                               '-i', str(path), '-map', f'0:a:{i}', '-f', 's16le',
                                               'pipe:1')) for i in range(len(audio))]}

        one, two, three = [observe(path) for path in (a, b, swapped)]
        js = """const fs=require('node:fs');
const {decodeVideoSample}=require(process.argv[1]);
(async()=>{for(const p of process.argv.slice(2)) console.log(JSON.stringify(await decodeVideoSample(fs.readFileSync(p))));})().catch(e=>{console.error(e);process.exit(1)});"""
        samples = [json.loads(line) for line in run('node', '-e', js, str(decoder), str(a), str(b), str(swapped)).splitlines()]
        metadata = lambda x: (x['shape'], x['frames'], x['duration'], x['languages'])
        checks = {
            'exact_niakvio_decoder_positive_for_all': all(s['outcome'] == 'decoded' and s['framesDecoded'] == 1 for s in samples),
            'equal_metadata_and_frame_counts': metadata(one) == metadata(two) == metadata(three) == ([320, 180], 50, 2.0, ['eng', 'fra']),
            'wrong_video_detected': one['videoSha256'] != two['videoSha256'],
            'same_video_remux_verified': one['videoSha256'] == three['videoSha256'],
            'audio_tracks_have_distinct_decoded_content': one['audioSha256'][0] != one['audioSha256'][1],
            'wrong_audio_despite_same_language_tags_detected': one['audioSha256'] == three['audioSha256'][::-1],
            'different_video_same_audio_verified': one['audioSha256'] == two['audioSha256'],
        }
        print(json.dumps({'scope': 'synthetic_local_only', 'niakvioRef': source_ref,
                          'decoderBlob': source_blob, 'checks': checks,
                          'passed': sum(checks.values()), 'total': len(checks),
                          'observations': [one, two, three], 'sampleDecoder': samples,
                          'productionRepairs': 0, 'nativeClientTested': False}, indent=2))
        return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
