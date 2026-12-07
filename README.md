# NiakVIO TestBench

Independent qualification of NiakVIO and official Nuvio clients on controlled media. No production publication authority.

## Initial control

Run `python3 tests/media_control.py` with FFmpeg (libx264 and AAC) and ffprobe installed. Generates disposable MP4 and HLS fixtures, uses loopback HTTP only, checks byte identity, actual audio/video decoding, and rejects HTTP 200 responses containing HTML or truncated media.

The controls do not establish Brain repair or Android TV playback.

## Source references

- NiakVIO baseline observed: 3ae4a2d59578e90af40015a310cfe8dc8de225dc.
- Official NuvioTV contract reference recorded by NiakVIO: 67bbb3c3f3be2235e3abb7fda9c4670f97df8448; PluginRuntime.kt blob 7c9c204a9a7a143ec19951b9d1f647c2aa00e9bf.
- Official NuvioMobile recorded verified ref: dd0e84704df5e4d746e28b9d6556305332ff3483.

These are source references, not native execution results or claims that upstream heads are unchanged.

## Evidence policy

Synthetic media, local fixtures and explicitly authorized services only. Never count DNS, HTTP success, syntax, a returned URL, or synthetic controls as a production repair. Require source-pinned native playback for native claims. No production manifests or live learning stores are written by this bench. External DNS observations are diagnostic only; do not override the client resolver or send private URLs, headers or credentials to public checkers.

## First observed run

Python 3.13.5 / FFmpeg 7.1.5: 7/7 local controls passed; tested script Git blob bb337d572c66245ab2c3d77f82118384b3530144. Zero production repairs. Native runtime and autonomous Brain generation not tested. Local GitHub DNS resolution failed, although external public DNS answered. CI not yet verified.
