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

## Direct HTTP transport control

Run `python3 tests/transport_control.py`. FFmpeg reads generated MP4 and HLS directly from loopback HTTP. The report checks 50 decoded frames on each path, both audio tracks, HLS segment requests, subtitle content/language and dimensions. Initial non-faststart MP4 failed on the simple HTTP server (no Range support); faststart fixed the fixture. HTTP seeking is qualified separately below on a controlled fixture. Local result: 10/10, Python 3.13.5, FFmpeg 7.1.5, tested script blob e515d89be15fecff009214cc06d710fd4d8c0572. The preceding 7-check suite's CI succeeded on 0af24d47 (run 47823234074). No Brain mutation or native client execution claimed.

## HTTP Range and seek control

Run `python3 tests/range_control.py`. A generated non-faststart MP4 is served with and without Range support over loopback. Local results: 6/6 checks on Python 3.13.5 / FFmpeg 7.1.5; full decode 100 frames, seek at 2 s for 1 s 25 frames, disabled Range exit 251 / zero frames, four observed Range-capable playback requests. Tested blob 2fe2782acb75dc7250cb85a8a84f59fc1fe40817. This isolates an HTTP capability from media validity; it does not certify external transports or native Nuvio clients.

## Source observations and reproducible evidence

`source-observations.json` distinguishes the NiakVIO-recorded audited client refs from the observed upstream heads. All three differ; 3 of 5 checked NuvioTV files changed. No compatibility promotion or native execution inferred. `reports/local-media-109f5d06.json` records the full 23/23 synthetic loopback regression at the exact tested ref, with script blob identities and actual frame counts. The DNS checkout remains unavailable in the local sandbox; the isolated source files match their Git blobs.

## Decoded-content identity negative controls

Run `python3 tests/identity_control.py --decoder /path/to/niakvio/scripts/media_sample_decode.cjs` from a checked-out NiakVIO source. The decoder is compared with its actual checkout bytes, not a fixed historical revision. Three generated two-second MP4s share dimensions, frame count and audio language labels. One-frame decoding and full raw-video/PCM comparisons distinguish wrong video and swapped audio. No production repair or native playback.

## Limited NuvioTV contract audit

See `reports/tv-source-audit.json` and `MEMORY.md`. Direct file comparisons confirm the positional plugin call and timeout are unchanged, but transport defaults, result projection and repository orchestration changed. This is not a full compatibility audit or native test. All four media suites reran locally on the exact script blobs (30/30).

## Differential infrastructure DNS control

Run `python3 tests/test_dns_control.py` and `python3 tests/dns_control.py`. The latter queries only the fixed public infrastructure witness github.com, A and AAAA, through system DNS, [DNS Robot](https://dnsrobot.net/api-docs/dns-lookup) via its Google and Cloudflare resolver options, and each public resolver's direct HTTPS JSON endpoint. DNS Robot is an independent observation path, not two additional independent recursive resolvers. No provider URLs, credentials or runtime DNS overrides. Eight external requests maximum per invocation, no retries or redirects, 5-second socket timeout and 64 KiB response bound. The separate CI job reports results even when external requests are unavailable; green CI does not mean DNS succeeded. Address differences may be normal CDN routing; NXDOMAIN observations are not proof of global nonexistence.

Local execution: seven unit-test groups passed; actual local queries all unavailable (10/10 observations), A and AAAA inconclusive. Separate web observation returned a successful Google A response, not a TestBench execution result. DNS Robot API unavailable from this environment; its live schema has not been verified. All four existing media suites reran successfully (30/30). No production repair, no native validation.

CI observation at 22d59047: [DNS run 47827749345](https://github.com/niakw/NiakVIO-TestBench/actions/runs/47827749345) and media run 47827749110 succeeded. Direct public DNS and system A lookups returned addresses; direct AAAA yielded NODATA. DNS Robot returned HTTP 403 for all four calls. The parsed runner evidence is in `reports/ci-dns-47827749345.json`. Successful workflow does not imply DNS Robot availability; no access restriction is bypassed.

## Media duration and HTTP availability

Run `python3 tests/duration_control.py` for local 5- and 30-media-second controls. A healthy generated HLS fixture yields 50 and 300 frames, whereas a fixture with broken segment at 12 seconds yields 50 and 118 frames. Both playlist and broken segment respond HTTP 200. A three-second MP4 yields 30 frames and cannot satisfy the five-second criterion even with FFmpeg exit zero. Local 9/9 checks passed; 47/47 combined checks/groups including previous suites. This is a fixed-rate synthetic oracle, not real-time playback or a native Nuvio test.

`python3 tests/http_control.py` sends one unauthenticated HEAD to the owned TestBench repository, does not follow redirects, and records status, content type and elapsed time. Local result: DNS unavailable, no HTTP response. DNS Robot's documented [HTTP header checker](https://dnsrobot.net/http-headers), [status checker](https://dnsrobot.net/http-status-checker), [availability checker](https://dnsrobot.net/website-down-checker) and [API documentation](https://dnsrobot.net/api-docs) are complementary manual tools on owned or authorized URLs; they do not prove video playback. Previous live DNS Robot calls returned 403; no new API HTTP integration or successful response is claimed. Never send signed or private media URLs to external checkers.

After the observed HTTP 403, automatic DNS Robot calls are paused. The adapter remains covered by unit tests; each paused observation is explicitly labeled `skipped_prior_http_403`, and the evidence is incomplete. Direct Google/Cloudflare controls remain enabled. Re-enable live DNS Robot calls only after permitted service access is confirmed.

## Observation-memory integrity on actual fixture evidence

Run `python3 tests/duration_control.py > duration.json`, then `python3 tests/observation_control.py --observation-module /path/to/niakvio/scripts/brain_observation_memory.py --duration-report duration.json`. The current checked-out observation module consumes the existing duration evidence without repeating FFmpeg. Eight memory checks retain their original scope; no production memory writes, Brain generation, repair, native execution or publication authority.

## Evidence consistency gate

Media CI saves fresh JSON outputs from six suites and validates them together with `tests/evidence_control.py --reports /path/to/reports --core-root /path/to/niakvio`. Both source modules come from one current checkout; report consistency includes exact shared duration frame counts, check names, counters, scope and raw evidence. The existing negative controls are retained. Historical evidence remains in MEMORY.md. This is not a production verdict.

Evidence consistency hardening: 26 negative controls now include strict numeric/boolean evidence, frame budgets, decoded fixture metadata, SHA-256 syntax, finite elapsed time and rejection of non-finite JSON constants. Fresh local rerun: 47 media/observation assertions + 8 DNS groups + 26 negative controls. These remain synthetic consistency checks; the NiakVIO release finalizer's current client ABI block is not cleared by these results.

## Official NuvioTV pure JVM policy controls

Run `bash tests/client_policy_control.sh /path/to/pinned/player/source/directory` with Kotlin/JVM 1.9+ and Java. It checks exact source blobs, compiles the original PlayerStartupPlaybackPolicy.kt and LivePlaybackUiPolicy.kt together with the bench harness, and tests 32 startup states, 8 live classification cases, 7 duration-growth observations and 8 watch-clock observations. Local result: 55/55 cases passed on Kotlin 1.9.0 / Java 21. Four startup transitions set the internal first-frame flag despite a false input flag, three with pause requested. This reflects the tunneled startup policy, not proof of actual rendering or an upstream defect. The duration checks distinguish requested media from stale observations and count only intervals marked playing. Separate CI checks out the two pinned official files; no Android runtime, real native decode, provider execution, repair or production authorization.

The initial JVM CI (47835251388) failed before compilation during actions/checkout cleanup of an upstream gitlink without .gitmodules mapping. The independent job now fetches the exact public commit without submodules and reads only the two source blobs through git show; the wrapper still verifies both exact Git blob IDs. The fix was exercised locally with a disposable repository reproducing the same orphan-gitlink error and then 55/55 policy cases. No change to upstream submodules or native runtime.

The repaired hosted JVM policy run [47835633407](https://github.com/niakw/NiakVIO-TestBench/actions/runs/47835633407) succeeded on 88e85a64. Its actual JSON is preserved in reports/ci-tv-policy-47835633407.json. A limited Mobile/Desktop common parser comparison is recorded in reports/mobile-desktop-source-review.json: equal model blobs, distinct parser blobs and subtitle projection difference. Other paths and native rendering have not been qualified.

## Official Mobile/Desktop common parser controls

The separate JVM matrix fetches the exact original parser and model files from both official client refs, validates blob IDs, uses their pinned Kotlin serialization runtime version and compiles with deliberately disabled unrelated app dependencies. Twelve assertions per client cover direct local fixture metadata, missing source, and external subtitle projection. The expected difference (Mobile 3 subtitles, Desktop 0) is a source-derived hypothesis until the job executes. This is not a full client build, provider-runtime test or native playback. No external media URLs are opened. Local execution blocked by unavailable dependency jars and DNS.

The original common-parser run [47837169380](https://github.com/niakw/NiakVIO-TestBench/actions/runs/47837169380) passed 12/12 on each client. Actual runner reports are saved in reports/ci-common-parser-47837169380.json. The common-parser subtitle difference (Mobile 3, Desktop 0 valid entries) is confirmed in isolated execution. Serialization JARs now have SHA-256 reproducibility pins based on both observed jobs. Four additional malformed-input cases per client cover blank and null URLs, malformed source objects and invalid subtitle container shapes; their CI qualification is pending at commit creation. No native client or production eligibility claim.

The extended common-parser CI [47837785505](https://github.com/niakw/NiakVIO-TestBench/actions/runs/47837785505) passed 16/16 per client with dependency digests verified; reports/ci-common-parser-47837785505.json contains the actual outputs. The independent native diagnostic scope test exercises only the pinned classification function with eight inert inputs. Its expected healthy classification of READY with dimensions, even absent render evidence, illustrates classification scope rather than a production success. It does not execute providers or grant publication authority. CI qualification pending at creation.

The native diagnostic scope CI [47841269611](https://github.com/niakw/NiakVIO-TestBench/actions/runs/47841269611) passed all eight controls. Actual runner output and the limited source review are in reports/ci-native-diagnostic-47841269611.json. The classifier, player-reach gate, instrumentation and visual export have distinct scopes. These checks do not attest rendering or clear the release guard.

## Real published-provider HLS decoder witness (source-only; 2026-12-18)

`tests/provider_real_hls_decoder_witness.py` executes **the current manifest-selected production JS** in the NiakVIO `provider_worker.cjs` with bounded Android-like network context, obtains returned HLS URLs **in memory only**, then runs `ffprobe` and `ffmpeg` to decode actual video frames and audio. It validates source-owned season/episode coordinates, compares the ephemeral CDN host/path between episodes to guard against identical stream reuse, and demands an explicit negative for a nonexistent episode. It records exact provider-JS bytes via a hash, but **no signed URLs, cookies, headers, segment data, or cross-work metadata guesses**. All results are explicitly non-publishing and non-native.

The first live source-pinned result is `reports/neko-sama-real-hls-decoder-2026-12-18.json`: Neko-Sama *Dr. STONE* S01E01 and S01E02 each yielded 1 HLS stream and decoded 49 H.264 1280×720 frames with AAC stereo in a 2.1 s window; the two CDN host/path endpoints differed, and S01E999 yielded 0 streams. S01E03 was a separate **inconclusive decoder-timeout** observation and is not certified. Work identity is not independently correlated through TMDB/IMDb/AniList, and **official NuvioTV on Android TV was not executed**.

The read-only workflow `.github/workflows/provider-real-hls-decoder-witness.yml` repeats the test on current NiakVIO `main`, reports the exact tested source commit, and uploads a sanitized receipt. A red live-network run is evidence of that run's environment or media failure, not automatic grounds to disable the provider.
