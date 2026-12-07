#!/usr/bin/env python3
"""Local media duration controls, including a failure after successful startup."""
import functools
import http.server
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request

FPS = 10
DURATION = 35


def run(*args, check=True):
    return subprocess.run(args, capture_output=True, timeout=60, check=check)


def decode(url, seconds):
    started = time.monotonic()
    p = run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '1',
            '-protocol_whitelist', 'file,http,tcp,crypto', '-i', url,
            '-map', '0:v:0', '-map', '0:a:0', '-t', str(seconds),
            '-progress', 'pipe:1', '-f', 'null', '-', check=False)
    frames = [int(x.split('=', 1)[1]) for x in p.stdout.decode().splitlines() if x.startswith('frame=')]
    count = max(frames, default=0)
    return {'exitCode': p.returncode, 'frames': count, 'expectedFrames': seconds * FPS,
            'requestedMediaSeconds': seconds, 'wallSeconds': round(time.monotonic() - started, 3),
            'passed': p.returncode == 0 and count == seconds * FPS}


def main():
    with tempfile.TemporaryDirectory(prefix='niakvio-duration-') as tmp:
        root = Path(tmp)
        good = root / 'good'
        good.mkdir()
        run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
            'testsrc2=size=160x90:rate=10', '-f', 'lavfi', '-i',
            'sine=frequency=440:sample_rate=48000', '-t', str(DURATION),
            '-c:v', 'libx264', '-threads', '1', '-pix_fmt', 'yuv420p',
            '-g', '20', '-sc_threshold', '0', '-c:a', 'aac', '-f', 'hls',
            '-hls_time', '2', '-hls_list_size', '0', '-hls_segment_filename',
            str(good / 'part%02d.ts'), str(good / 'media.m3u8'))
        late = root / 'late'
        shutil.copytree(good, late)
        # Segment 6 starts at media time 12 s. Keep HTTP 200 but break its content.
        broken = late / 'part06.ts'
        assert broken.is_file()
        broken.write_bytes(b'<html>not a media segment</html>')
        short = root / 'short'
        short.mkdir()
        run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
            'testsrc2=size=160x90:rate=10', '-f', 'lavfi', '-i',
            'sine=frequency=440:sample_rate=48000', '-t', '3', '-c:v',
            'libx264', '-threads', '1', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
            '-movflags', '+faststart', str(short / 'media.mp4'))
        requests = []

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_request(self, code='-', size='-'):
                requests.append((self.path, str(code)))

            def log_message(self, *args):
                pass

        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(root))) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                def head(path):
                    request = urllib.request.Request(base + path, method='HEAD')
                    try:
                        with urllib.request.urlopen(request, timeout=5) as response:
                            return {'status': response.status, 'contentType': response.headers.get_content_type()}
                    except urllib.error.HTTPError as error:
                        return {'status': error.code}

                headers = {k: head(v) for k, v in {'playlist': '/late/media.m3u8',
                           'bad_segment': '/late/part06.ts', 'missing': '/missing'}.items()}
                observations = {'good5': decode(base + '/good/media.m3u8', 5),
                                'good30': decode(base + '/good/media.m3u8', 30),
                                'late5': decode(base + '/late/media.m3u8', 5)}
                requests.clear()
                observations['late30'] = decode(base + '/late/media.m3u8', 30)
                late_requests = list(requests)
                observations['short5'] = decode(base + '/short/media.mp4', 5)
                checks = {
                    'playlist_http_200': headers['playlist']['status'] == 200,
                    'bad_segment_http_200': headers['bad_segment']['status'] == 200,
                    'missing_http_404': headers['missing']['status'] == 404,
                    'good_5_seconds': observations['good5']['passed'],
                    'good_30_seconds': observations['good30']['passed'],
                    'late_failure_not_visible_in_5_seconds': observations['late5']['passed'],
                    'late_failure_rejected_at_30_seconds': not observations['late30']['passed'],
                    'bad_segment_requested': ('/late/part06.ts', '200') in late_requests,
                    'short_media_not_counted_as_5_seconds': not observations['short5']['passed'] and observations['short5']['frames'] == 30,
                }
                print(json.dumps({'scope': 'synthetic_loopback_only', 'checks': checks,
                                  'passed': sum(checks.values()), 'total': len(checks),
                                  'http': headers, 'decode': observations,
                                  'nativeClientTested': False, 'productionRepairs': 0}, indent=2))
                return 0 if all(checks.values()) else 1
            finally:
                server.shutdown()
                worker.join(timeout=5)


if __name__ == '__main__':
    raise SystemExit(main())
