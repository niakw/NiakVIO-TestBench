# TestBench memory

## 2026-12-07 — Synthetic decoded-content identity and limited TV source audit

- NiakVIO observed main `3ae4a2d59578e90af40015a310cfe8dc8de225dc`; unchanged during this pass.
- TestBench executable test commit `c45930d04718e447546b1d4250760ec991a2693a`. Exact NiakVIO decoder blob `9c143e2abe189aaa93dc2bffe38fbb8eef58eb36` and test blob `b8f19b7c2a6a131c9670f3f9961b8e34cf8598ac` verified before execution. Python 3.13.5, FFmpeg 7.1.5, Node 22.16.0. All four local suites rerun: media 7/7, transport 10/10, range 6/6, identity 7/7 (30/30). Three controlled MP4s decode one frame through actual NiakVIO decoder; full decoded frame and PCM hashes distinguish wrong video and swapped audio despite matching labels. This proves scope limits, not a production defect or repair.
- Source-only TV review at `100632ba5e4240ee6336ac387fb3db362dab6a4e` vs recorded `67bbb3c3f3be2235e3abb7fda9c4670f97df8448`: positional plugin call and 60 s timeout unchanged; HTTP default user-agent construction, result model and repository orchestration changed. Compare returned 300 files, 847 commits ahead; no exhaustive audit or native compatibility verdict.
- Previous four CI runs on older refs succeeded (47823234074, 47823969804, 47824208077, 47824484283). Local checkout still fails DNS; connector Git access works. No production provider requests, production changes, Brain generation, or native playback. No live learning memory written from synthetic results.
- Next: qualify client changes on controlled media with official client, and isolate diagnostic/decision stages using authorized test fixtures. Keep separate scopes and preserve non-regression evidence; no synthetic result promotes production.

## 2026-12-07 — DNS Robot infrastructure diagnostic

- Exact parent ea2cfc60, NiakVIO main 3ae4a2d5. Previous six TestBench CI runs succeeded, including 47826344206. Added fixed infrastructure DNS control and separate diagnostic CI job. Python 3.13.5: 7/7 unittest groups with synthetic API responses, 30/30 previous media checks rerun. Exact tested blobs: 4fc67de1a0aeaba9d01e03e9bd6e88783fdef250 (control) and dc05de7ed003dfbe42e553cb737ff1beeaa08234 (tests).
- Actual local A/AAAA observations: system + DNSRobot Google/Cloudflare + direct Google/Cloudflare unavailable, 10/10 inconclusive inputs; no successful live DNSRobot response. Independent web Google A lookup resolved github.com; DNSRobot API inaccessible via web tool. No resolver override or production target probing. No production changes or positive Brain experience.
- API contract based on official DNS Robot v2 documentation. CI result remains to be checked on the new SHA; network availability is deliberately reported separately from unit-test success.
