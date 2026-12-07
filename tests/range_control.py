#!/usr/bin/env python3
"""Range/seek controls on one generated MP4 served only on loopback."""
import http.server
import json
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request


def run(*args):
    return subprocess.run(args, capture_output=True, timeout=40, check=False)


def main():
    with tempfile.TemporaryDirectory(prefix='niakvio-range-') as tmp:
        path = Path(tmp) / 'control.mp4'
        generated = run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                        'testsrc2=size=320x180:rate=25', '-t', '4', '-c:v', 'libx264',
                        '-threads', '1', '-pix_fmt', 'yuv420p', '-g', '25', str(path))
        generated.check_returncode()
        payload = path.read_bytes()
        assert payload.find(b'moov') > payload.find(b'mdat') > 0
        requests = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path not in ('/range.mp4', '/no-range.mp4'):
                    self.send_error(404)
                    return
                value = self.headers.get('Range') if self.path == '/range.mp4' else None
                start, end = 0, len(payload) - 1
                status = 200
                if value:
                    match = re.fullmatch(r'bytes=(\d+)-(\d*)', value)
                    if match:
                        start = int(match[1])
                        end = min(int(match[2]), end) if match[2] else end
                    if not match or start > end:
                        self.send_response(416)
                        self.send_header('Content-Range', f'bytes */{len(payload)}')
                        self.send_header('Content-Length', '0')
                        self.end_headers()
                        return
                    status = 206
                body = payload[start:end + 1]
                requests.append((self.path, status, start, end))
                self.send_response(status)
                self.send_header('Content-Type', 'video/mp4')
                self.send_header('Content-Length', str(len(body)))
                if self.path == '/range.mp4':
                    self.send_header('Accept-Ranges', 'bytes')
                if status == 206:
                    self.send_header('Content-Range', f'bytes {start}-{end}/{len(payload)}')
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *args):
                pass

        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                request = urllib.request.Request(base + '/range.mp4', headers={'Range': 'bytes=12-23'})
                with urllib.request.urlopen(request, timeout=5) as response:
                    range_ok = (response.status == 206 and response.read() == payload[12:24]
                                and response.headers['Content-Range'] == f'bytes 12-23/{len(payload)}')
                try:
                    invalid = urllib.request.Request(base + '/range.mp4', headers={'Range': f'bytes={len(payload)}-'})
                    urllib.request.urlopen(invalid, timeout=5).close()
                    invalid_ok = False
                except urllib.error.HTTPError as error:
                    invalid_ok = error.code == 416

                def decode(name, seek=False):
                    args = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror']
                    if seek:
                        args += ['-ss', '2']
                    args += ['-i', base + name, '-map', '0:v:0']
                    if seek:
                        args += ['-t', '1']
                    result = run(*args, '-progress', 'pipe:1', '-f', 'null', '-')
                    frames = [int(x.split('=', 1)[1]) for x in result.stdout.decode().splitlines() if x.startswith('frame=')]
                    return result.returncode, max(frames, default=0)

                requests.clear()
                full = decode('/range.mp4')
                sought = decode('/range.mp4', seek=True)
                observed = list(requests)
                negative = decode('/no-range.mp4')
                checks = {
                    'range_exact_bytes_and_header': range_ok,
                    'out_of_bounds_range_rejected': invalid_ok,
                    'non_faststart_full_decode': full == (0, 100),
                    'seek_decodes_25_frames': sought == (0, 25),
                    'nonzero_ranges_observed': any(code == 206 and start > 0 for _, code, start, _ in observed),
                    'no_range_negative_control': negative[0] != 0 and negative[1] < 100,
                }
                print(json.dumps({'scope': 'synthetic_loopback_only', 'checks': checks,
                                  'passed': sum(checks.values()), 'total': len(checks),
                                  'full_decode': full, 'seek_decode': sought, 'no_range_decode': negative,
                                  'range_request_count': len(observed), 'production_repairs': 0,
                                  'native_client_tested': False}, indent=2))
                return 0 if all(checks.values()) else 1
            finally:
                server.shutdown()
                worker.join(timeout=5)


if __name__ == '__main__':
    raise SystemExit(main())
