#!/usr/bin/env python3
"""Direct playback of generated loopback-only fixtures; no external services."""
import functools
import hashlib
import http.server
import json
from pathlib import Path
import subprocess
import tempfile
import threading


def run(*args):
    return subprocess.run(args, capture_output=True, check=True, timeout=40).stdout


def decode(url, audio_index=0):
    # Progress verifies actual video frame count, not just process exit.
    raw = run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '1',
              '-protocol_whitelist', 'file,http,tcp,crypto', '-i', url,
              '-map', '0:v:0', '-map', f'0:a:{audio_index}', '-progress', 'pipe:1',
              '-f', 'null', '-')
    frames = [int(line.split('=', 1)[1]) for line in raw.decode().splitlines()
              if line.startswith('frame=')]
    return max(frames, default=0)


def main():
    with tempfile.TemporaryDirectory(prefix='niakvio-transport-') as tmp:
        root = Path(tmp)
        (root / 'caption.srt').write_text('1\n00:00:00,000 --> 00:00:01,500\nLocal test caption\n', encoding='utf-8')
        run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
            'testsrc2=size=640x360:rate=25', '-f', 'lavfi', '-i',
            'sine=frequency=440:sample_rate=48000', '-f', 'lavfi', '-i',
            'sine=frequency=880:sample_rate=48000', '-i', str(root / 'caption.srt'),
            '-map', '0:v', '-map', '1:a', '-map', '2:a', '-map', '3:s',
            '-t', '2', '-c:v', 'libx264', '-threads', '1', '-pix_fmt', 'yuv420p',
            '-g', '25', '-sc_threshold', '0', '-c:a', 'aac', '-c:s', 'mov_text',
            '-metadata:s:a:0', 'language=eng', '-metadata:s:a:1', 'language=fra',
            '-metadata:s:s:0', 'language=fra', '-movflags', '+faststart', str(root / 'control.mp4'))
        run('ffmpeg', '-nostdin', '-v', 'error', '-i', str(root / 'control.mp4'),
            '-map', '0:v', '-map', '0:a:0', '-c', 'copy', '-f', 'hls',
            '-hls_time', '1', '-hls_list_size', '0', '-hls_segment_filename',
            str(root / 'part%02d.ts'), str(root / 'control.m3u8'))
        requests = []

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_request(self, code='-', size='-'):
                requests.append((self.path, str(code)))

            def log_message(self, *args):
                pass

        handler = functools.partial(Handler, directory=str(root))
        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                mp4_frames = decode(base + '/control.mp4')
                second_audio_frames = decode(base + '/control.mp4', 1)
                requests.clear()
                hls_frames = decode(base + '/control.m3u8')
                hls_requests = list(requests)
                streams = json.loads(run('ffprobe', '-v', 'error', '-show_streams',
                                         '-of', 'json', base + '/control.mp4'))['streams']
                audio = [s for s in streams if s['codec_type'] == 'audio']
                subs = [s for s in streams if s['codec_type'] == 'subtitle']
                video = next(s for s in streams if s['codec_type'] == 'video')
                caption = run('ffmpeg', '-nostdin', '-v', 'error', '-i', base + '/control.mp4',
                              '-map', '0:s:0', '-f', 'srt', 'pipe:1')
                checks = {
                    'direct_http_mp4_all_frames': mp4_frames == 50,
                    'direct_http_second_audio_all_frames': second_audio_frames == 50,
                    'direct_http_hls_all_frames': hls_frames == 50,
                    'hls_playlist_requested': ('/control.m3u8', '200') in hls_requests,
                    'hls_every_segment_requested': all(('/' + p.name, '200') in hls_requests
                                                       for p in root.glob('part*.ts')) and len(list(root.glob('part*.ts'))) == 2,
                    'audio_languages': [s.get('tags', {}).get('language') for s in audio] == ['eng', 'fra'],
                    'audio_sample_rates': [int(s['sample_rate']) for s in audio] == [48000, 48000],
                    'subtitle_language': len(subs) == 1 and subs[0].get('tags', {}).get('language') == 'fra',
                    'subtitle_content': b'Local test caption' in caption,
                    'video_resolution': (video['width'], video['height']) == (640, 360),
                }
                report = {'scope': 'synthetic_loopback_only', 'checks': checks,
                          'passed': sum(checks.values()), 'total': len(checks),
                          'decoded_video_frames': {'mp4': mp4_frames, 'hls': hls_frames,
                                                   'second_audio': second_audio_frames},
                          'fixture_sha256': hashlib.sha256((root / 'control.mp4').read_bytes()).hexdigest(),
                          'production_repairs': 0, 'native_client_tested': False}
                print(json.dumps(report, indent=2))
                return 0 if all(checks.values()) else 1
            finally:
                server.shutdown()
                worker.join(timeout=5)


if __name__ == '__main__':
    raise SystemExit(main())
