#!/usr/bin/env python3
"""Read-only actual published provider -> native worker -> HLS FFprobe/FFmpeg witness.

No player URL, signed token, cookies, or response body is printed or stored.
It is independent decoding evidence, NOT official NuvioTV playback, not work-ID
verification, not an accepted Repair program and never changes production.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlparse


def run(cmd: list[str], seconds: int) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=seconds, check=False)
    except (subprocess.TimeoutExpired, OSError):
        return None


def worker_observation(root: Path, js: Path, fixture: dict) -> dict:
    ctx = {
        "platform": "android", "locale": "fr-FR", "fixtureMetadata": fixture,
        "networkLimits": {"maxFetches": 30, "maxDistinctHosts": 20,
                          "maxResponseBytes": 5 * 1024 * 1024,
                          "maxTotalResponseBytes": 20 * 1024 * 1024},
    }
    proc = run(["node", str(root / "scripts/provider_worker.cjs"), str(js),
                json.dumps(fixture), json.dumps(ctx)], 48)
    if proc is None:
        return {"verdict": "worker_timeout_or_unavailable"}
    try:
        payload = json.loads(proc.stdout.rsplit("NUVIO_HEALTH_RESULT=", 1)[-1].strip())
    except (ValueError, IndexError):
        return {"verdict": "worker_result_missing", "workerExit": proc.returncode}
    return {"verdict": "observed", "payload": payload}


def decode_hls(stream: dict, seconds: float = 2.1) -> dict:
    # Never echo the full URL or the ffmpeg arguments (which contain secrets).
    uri = str(stream.get("url") or "")
    parsed = urlparse(uri)
    if parsed.scheme != "https" or parsed.username or parsed.password or ".m3u8" not in parsed.path.lower():
        return {"verdict": "not_https_hls"}
    headers = stream.get("headers") if isinstance(stream.get("headers"), dict) else {}
    referer = str(headers.get("Referer") or headers.get("referer") or "")
    if not referer.startswith("https://") or "\r" in referer or "\n" in referer:
        return {"verdict": "referer_unavailable"}
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Nuvio/dev"
    header_block = "Referer: " + referer + "\r\nUser-Agent: " + user_agent + "\r\n"
    probe = run(["ffprobe", "-v", "error", "-rw_timeout", "11000000",
                 "-headers", header_block, "-show_entries",
                 "stream=codec_type,codec_name,width,height,channels:format=duration",
                 "-of", "json", uri], 30)
    if probe is None or probe.returncode != 0:
        return {"verdict": "ffprobe_unavailable_or_media_error"}
    try:
        parsed_probe = json.loads(probe.stdout)
    except ValueError:
        return {"verdict": "ffprobe_invalid_metadata"}
    streams = parsed_probe.get("streams") or []
    video = next((x for x in streams if x.get("codec_type") == "video"), None)
    audio = next((x for x in streams if x.get("codec_type") == "audio"), None)
    if not video or not audio:
        return {"verdict": "missing_video_or_audio"}
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error",
           "-progress", "pipe:1", "-stats_period", "0.25",
           "-rw_timeout", "11000000", "-headers", header_block,
           "-i", uri, "-map", "0:v:0", "-map", "0:a:0",
           "-t", str(seconds), "-f", "null", "-"]
    decoded = run(cmd, 40)
    if decoded is None:
        return {"verdict": "ffmpeg_decode_timeout", "videoCodec": video.get("codec_name"),
                "height": video.get("height")}
    frames = [int(x) for x in re.findall(r"(?m)^frame=(\d+)\s*$", decoded.stdout)]
    count = frames[-1] if frames else 0
    return {
        "verdict": "real_video_and_audio_decoded" if decoded.returncode == 0 and count > 0 else "decode_failed",
        "decodedFrames": count, "sampleSeconds": seconds,
        "videoCodec": video.get("codec_name"), "width": video.get("width"),
        "height": video.get("height"), "audioCodec": audio.get("codec_name"),
        "audioChannels": audio.get("channels"),
        "mediaDurationSeconds": parsed_probe.get("format", {}).get("duration"),
        "decoderExit": decoded.returncode,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--provider-id", required=True)
    parser.add_argument("--media-type", choices=("anime", "tv"), default="anime")
    parser.add_argument("--tmdb-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--season", required=True, type=int)
    parser.add_argument("--episodes", default="1,2")
    parser.add_argument("--negative-episodes", default="999")
    parser.add_argument("--expected-duration-minutes", type=float, default=24)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.source_root.resolve()
    source_pin = run(["git", "-C", str(root), "rev-parse", "HEAD"], 6)
    source_commit = source_pin.stdout.strip() if source_pin and source_pin.returncode == 0 else None
    if source_commit and not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        source_commit = None
    manifest = json.loads((root / "manifest.json").read_text())
    matches = [x for x in manifest.get("scrapers", [])
               if str(x.get("id", "")).casefold() == args.provider_id.casefold()]
    if len(matches) != 1 or matches[0].get("enabled") is not True:
        raise SystemExit("provider_unavailable_or_disabled")
    relative = str(matches[0].get("filename") or "")
    js = (root / relative).resolve()
    if not js.is_relative_to(root / "providers") or not js.is_file() or js.suffix != ".js":
        raise SystemExit("published_js_path_invalid")
    if not re.fullmatch(r"[1-9]\d{0,14}", args.tmdb_id) or args.season < 1:
        raise SystemExit("fixture_invalid")
    episodes = [int(x) for x in args.episodes.split(",") if x.strip()]
    negatives = [int(x) for x in args.negative_episodes.split(",") if x.strip()]
    if not episodes or any(x < 1 for x in episodes + negatives):
        raise SystemExit("episode_fixture_invalid")
    report = {"schemaVersion": 1, "scope": "read_only_published_js_real_ffmpeg",
              "providerId": args.provider_id, "tmdbId": args.tmdb_id,
              "sourceCommitSha": source_commit,
              "providerJsSha256": hashlib.sha256(js.read_bytes()).hexdigest(),
              "officialNuvioTvDecoded": False, "catalogueContentIdentityVerified": False,
              "providerRepairAccepted": False, "productionPublicationAuthority": False,
              "fixtures": [], "negativeFixtures": []}
    observed_media_paths = []  # Ephemeral: do NOT persist player URLs or path hashes.
    for number in episodes + negatives:
        fixture = {"tmdbId": args.tmdb_id, "mediaType": args.media_type, "title": args.title,
                   "season": args.season, "episode": number,
                   "expectedDurationMinutes": args.expected_duration_minutes}
        observation = worker_observation(root, js, fixture)
        worker = observation.get("payload") or {}
        streams = worker.get("streams") or []
        row = {"season": args.season, "episode": number, "workerVerdict": observation["verdict"],
               "workerStreamCount": len(streams),
               "workerBudgetDenied": (worker.get("network_diagnostics") or {}).get("fetch_denied_budget"),
               "sourceCoordinateMatched": False}
        if streams:
            first = streams[0]
            row["sourceCoordinateMatched"] = (
                first.get("niakvioIdentityAuthority") == "provider-source-coordinate-v1"
                and first.get("niakvioIdentityMediaType") == args.media_type
                and first.get("niakvioIdentitySourceTitle")
                and first.get("niakvioIdentitySeason") == args.season
                and first.get("niakvioIdentityEpisode") == number)
            if number in episodes and row["sourceCoordinateMatched"]:
                endpoint = urlparse(str(first.get("url") or ""))
                observed_media_paths.append((endpoint.hostname, endpoint.path))
                row["decode"] = decode_hls(first)
        if number in negatives:
            row["verdict"] = "expected_zero" if not streams and observation["verdict"] == "observed" and worker.get("ok") is True else "unexpected_or_inconclusive"
            report["negativeFixtures"].append(row)
        else:
            row["verdict"] = "decoded" if row.get("decode", {}).get("verdict") == "real_video_and_audio_decoded" and row["sourceCoordinateMatched"] else "not_proven"
            report["fixtures"].append(row)
    report["realDecodedEpisodes"] = sum(x["verdict"] == "decoded" for x in report["fixtures"])
    # Distinct signed query values do not prove separate episode transport.
    # Require distinct CDN host+path per positive when multiple episodes run.
    report["distinctMediaHostPaths"] = (
        len(observed_media_paths) == len(episodes)
        and len(set(observed_media_paths)) == len(episodes)
    ) if len(episodes) > 1 else None
    report["negativeControlsPassed"] = sum(x["verdict"] == "expected_zero" for x in report["negativeFixtures"])
    # The report deliberately includes zero URLs, no referer, no cookies, no tokens.
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output)
    print(output, end="")
    return 0 if (report["realDecodedEpisodes"] == len(episodes)
                 and (report["distinctMediaHostPaths"] is not False)
                 and report["negativeControlsPassed"] == len(negatives)) else 1


if __name__ == "__main__":
    sys.exit(main())
