#!/usr/bin/env python3
"""Offline-generated media controls. No production provider or external URL."""
import functools
import hashlib
import http.server
import json
import pathlib
import subprocess
import tempfile
import threading
import urllib.request


def run(*args):
    return subprocess.run(args, capture_output=True, timeout=30, check=True).stdout


def probe(path):
    return json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)))


def decoded(path):
    try:
        run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(path),
            '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-')
        return True
    except subprocess.CalledProcessError:
        return False


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    with tempfile.TemporaryDirectory(prefix='niakvio-control-') as tmp:
        root = pathlib.Path(tmp)
        origin = root / 'origin'
        client = root / 'client'
        origin.mkdir()
        client.mkdir()
        movie = origin / 'control.mp4'
        run('ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
            'testsrc2=size=320x180:rate=25', '-f', 'lavfi', '-i',
            'sine=frequency=440:sample_rate=48000', '-t', '2', '-c:v',
            'libx264', '-threads', '1', '-pix_fmt', 'yuv420p', '-g', '25',
            '-sc_threshold', '0', '-c:a', 'aac', str(movie))
        run('ffmpeg', '-nostdin', '-v', 'error', '-i', str(movie), '-c', 'copy',
            '-f', 'hls', '-hls_time', '1', '-hls_list_size', '0',
            '-hls_segment_filename', str(origin / 'part%02d.ts'), str(origin / 'control.m3u8'))
        (origin / 'not-media.html').write_text('<html>HTTP success is not playback</html>')
        (origin / 'truncated.mp4').write_bytes(movie.read_bytes()[:64])
        handler = functools.partial(QuietHandler, directory=str(origin))
        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                def fetch(name):
                    # Only fixed, locally generated fixture names are supplied.
                    url = f'http://127.0.0.1:{server.server_port}/{name}'
                    with urllib.request.urlopen(url, timeout=5) as response:
                        assert response.status == 200
                        data = response.read(2_000_000)
                    assert data == (origin / name).read_bytes()
                    target = client / name
                    target.write_bytes(data)
                    return target
                mp4 = fetch('control.mp4')
                playlist = fetch('control.m3u8')
                segments = sorted(origin.glob('part*.ts'))
                assert len(segments) == 2
                for segment in segments:
                    fetch(segment.name)
                html = fetch('not-media.html')
                truncated = fetch('truncated.mp4')
                streams = probe(mp4)['streams']
                video = next(s for s in streams if s['codec_type'] == 'video')
                audio = next(s for s in streams if s['codec_type'] == 'audio')
                checks = {
                    'mp4_video_audio_decode': decoded(mp4),
                    'hls_video_audio_decode': decoded(playlist),
                    'html_200_rejected': not decoded(html),
                    'truncated_200_rejected': not decoded(truncated),
                    'video_dimensions': (video['width'], video['height']) == (320, 180),
                    'audio_sample_rate': int(audio['sample_rate']) == 48000,
                    'mp4_byte_identity': hashlib.sha256(mp4.read_bytes()).digest() == hashlib.sha256(movie.read_bytes()).digest(),
                }
                report = {'scope': 'synthetic_loopback_only', 'checks': checks,
                          'passed': sum(checks.values()), 'total': len(checks),
                          'production_repairs': 0, 'native_client_tested': False}
                print(json.dumps(report, indent=2))
                return 0 if all(checks.values()) else 1
            finally:
                server.shutdown()
                worker.join(timeout=5)


if __name__ == '__main__':
    raise SystemExit(main())
