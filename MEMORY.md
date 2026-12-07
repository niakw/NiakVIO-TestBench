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

- CI exact SHA 22d5904711663521282c6c180f73142100d9b0ba: DNS run 47827749345 job 146658339919 and media run 47827749110 succeeded. Read actual job logs, persisted the extracted observation in reports/ci-dns-47827749345.json. System, direct Google and direct Cloudflare resolved A; direct AAAA answers were NODATA; system AAAA unavailable. All four DNSRobot requests returned HTTP 403. API integration executed but successful live DNSRobot response remains unverified. No retry or circumvention of refusal. Address differences on GitHub are observations, not proof of failure.
- Concurrent NiakVIO main advanced to c09b974df4c1130ddaa1b2774b8e4afed35dd10b, census-only commit from 3ae4a2d5. Run 47826763801: 98 providers, 93 tested, 5 carried FULL OK, zero freshly verified, acceptance target 74 not reached. Decoder blob unchanged. No production changes made by this bench pass.

## 2026-12-07 — Duration and HTTP availability controls

- Parent e0972e71; previous CI DNS 47828021532 and media 47828021409 successful. NiakVIO observed main 85cb0ddd09280a9c49e4b52ec550eb31a4d8754c at start. Local 9/9 duration checks and 37/37 previous checks/groups passed. Good HLS 5/30 media seconds decoded 50/300 frames, late broken segment 50/118, short MP4 only 30/50 despite exit zero. Both bad segment and playlist HTTP 200; no native playback claim. Tested blobs 75509bbffd37d2d83b2f2b248b2d4e1eab02d8ec and d8ffa176d20bf8b20db92691c3222756c8e5068c. Local owned HTTP HEAD blocked at DNS. Report records actual local observations. No production repair or live Brain memory write. DNSRobot HTTP integration not completed; previous refusal remains unresolved.

- Added regression for paused DNSRobot calls after prior refusal, 8/8 DNS groups; updated combined total 47/47. Actual local direct DNS controls remain unavailable, DNSRobot observations skipped rather than retried. Exact new DNS blobs 19a89fb57a6bd1939af54184b015b1b6acc24a2e, be63bfc5cb36a5510d0963d84090b2cba336f384.

## 2026-12-07 — Observation-memory evidence integrity

- TestBench parent a7176037; previous DNS run 47830501981 and media run 47830501954 both successful. NiakVIO observed main 6972975761ffbf4493288920efa32f1fbe7c262b, census-only advance over 85cb0ddd. Census 47829745902: 98 providers, 93 tested, 5 carried FULL OK, zero freshly verified, 8 HARNESS MISMATCH. Decoder blob unchanged.
- Actual module brain_observation_memory.py blob 9970fa64bd821a3e6c4471475a6f20aae03e909d verified, local test blob 6a0d6c2b74b406252dad9dc65caac0c622fc6269. Eight of eight assertions passed using freshly generated local duration-control evidence (50/300/50/118/30 frames). No production writes, generation or native playback. Test checks evidence integrity, not a repair or learning efficacy.
- DNSRobot refusal remains respected. Existing production manifests and Brain memory not modified by this pass.

## 2026-12-07 — Report consistency gate

- Parent 0d4a8e17; both preceding CI runs succeeded (47831241072 and 47831240801). NiakVIO main still 69729757 at start. Local checkout not required: reran the six exact source copies and DNS unit groups. 47 media/observation assertions + 8 DNS groups + 16 negative report checks passed. In a separate temporary local Git repo the expected-ref branch passed, wrong ref and modified script were rejected. New evidence script exact tested blob a70d0a9dde195eafd00ae9187c4925e955c8c94b. Report SHA-256s captured from actual local outputs. CI now generates and validates fresh reports, checks Git checkout bytes and logs report digests; no production attestation implied. No production changes, live Brain memory write, autonomous repair or native playback. DNSRobot remains paused after 403.

## 2026-12-07 — Strict evidence numeric and digest validation; release blocker

- Parent 3efda9e9; both previous CI runs succeeded (47832873349, 47832873316). NiakVIO main 7b3b5afe; finalizer run 47833749600 job 146679127898 failed at current Nuvio ABI validation. Logs report contract_review_required for TV, Mobile and Desktop. The guard must remain active; no client requalification claimed.
- Reproduced nine accepted contradictory or malformed raw-evidence cases in the old TestBench validator. Corrected strict integer/boolean types, nonnegative bounded frame counts, finite nonnegative elapsed times, exact fixture metadata, digest syntax and non-finite JSON constants. Fresh local runs: 47 media/observation assertions, 8 DNS groups, 26 negative report controls, all passed. Exact tested new validator blob fb63a2221f5007d5cb481a49f1ae3bc9a8b5586c. Report hashes from new outputs persisted. No production modification, repair, autonomous Brain generation or native qualification.

## 2026-12-07 — Official NuvioTV pure JVM playback policies

- TestBench parent a27a53d2 after concurrent evidence-hardening commit; retained its changes. Both preceding CI runs succeeded (47834551260 and 47834551283). NiakVIO observed main 7b3b5afe06fe9f5981f93074015a33cd6330e6b2, retention lifecycle-only advance from 69729757. Reviewed observation-memory callers; undated sparse overlay is deliberate historical compatibility, not changed blindly.
- Compiled exact NuvioTV 100632ba5e4240ee6336ac387fb3db362dab6a4e policy files, blobs 43f24194527412c640534dfe03975fb6189006b2 and d4d8b7702165e4053bf7ecf6bc7e9be45f327d0d, with local Kotlin/JVM 1.9.0 / Java 21.0.12. Ran 55/55 cases twice (direct and reusable wrapper), identical JSON output. Four of 32 startup states set internal first-frame flag from false in tunneled READY; three paused. Distinguish internal state from actual render evidence. 8 live classification, 7 duration growth and 8 watch-clock cases passed. Harness 1ebdf03b2345cbd8689b54c70de1da408a4963fd, wrapper 4d84a64c9fc253cd18f1c5355ef43ecd5dfad3a1.
- New source-pinned JVM CI, no native Android playback or Brain generation tested, no production changes or positive learning records. DNSRobot remains paused after 403. Local Android SDK/emulator unavailable. JVM policies do not certify official native player build or rendering.
