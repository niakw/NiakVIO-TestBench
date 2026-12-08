## 2026-12-08 — HTML anchor identity isolation and 16-case Bench

- Independent source inspection found a second source-owned work-identity bypass in `correlatedHtml`: its fuzzy `identityLabelScore` accepted an anchor for a sequel/spinoff. The generic `collectRecipeBindings` text scraper also harvested `data-id` values from all HTML anchors regardless of their labels. Before the fix, a page with only `<a data-id="bad42">Interstellar Returns</a>` incorrectly generated `id=bad42`; a mixed matching/unrelated page stayed ambiguous.
- NiakVIO's generic Brain generator now uses its strict whole-work identity score for HTML anchor correlation, and suppresses unscoped raw HTML ID scraping **when labelled anchors are present**. Matching title/year anchors still bind; HTML without anchors retains its existing fallback. No provider-specific fix or production manifest changes.
- Exact generated JavaScript preflight on inert fixtures: unrelated-title anchor -> no ID, mixed anchors -> correct ID, wrong-year anchor -> none, correct anchor -> correct ID, unlabelled non-anchor ID fallback -> preserved. Production generated-module regression was extended to `html_wrong_id`, `html_mixed_id` and `html_unlabelled_id`.
- Updated TestBench `tests/brain_recipe_identity_control.py` to **16 independent JS micro-oracle cases**, and workflow source pins to NiakVIO `4e78b69d9622bdcfc243d1788d21be07b68ffe12`. Run `48023088528`, job `147328829932`, completed **SUCCESS**: actual logs include `adaptive request recipe behavior test passed` and `FIELD_TESTBENCH_BRAIN_RECIPE_MICRO_ORACLE scenarios=16 identity_and_episode=true native_playback=false`. Persistent result: `reports/ci-brain-recipe-48023088528.json`.
- Scope: real source-pinned generator code under controlled Node VM and mocked HLS, not production network, NuvioTV decoder, provider acceptance, real playback, publication or repair. **0 provider repairs.**

## 2026-12-08 — Whole-work identity strengthened: 12-case source-pinned Bench

- Standalone inspection of current Brain structured-response identity showed a **false-positive**: requested `Interstellar` (2014) matched `Interstellar 2` and `Interstellar Returns` (even when year=2014) because `identityLabelScore` accepted any title with the requested title as prefix. This is a material media identity risk; the earlier six-case Bench had not covered it.
- NiakVIO now uses the generic, strict `responseIdentityStrictLabelScore` only for labelled JSON identities; it requires whole-work alias identity, with bounded release-year/technical quality annotations, plus season/episode labels matching the requested scope. The historical fuzzy label matcher for HTML search remains untouched. Wrong movie sequels, spinoffs and wrong year are rejected before media traversal and ID binding.
- Upgraded the independent Bench to twelve executable actual-JS function cases and re-pinned exactly to NiakVIO `92bfac61138e6d3680ebb2dc6f763cbf2ec06396`, with three immutable blob verifications and the production generated-module regression. **TestBench run `48022636132`, job `147327279622`, SUCCESS**, logs confirm `adaptive request recipe behavior test passed` plus `FIELD_TESTBENCH_BRAIN_RECIPE_MICRO_ORACLE scenarios=12 identity_and_episode=true native_playback=false`. Report `reports/ci-brain-recipe-48022636132.json`.
- Earlier Bench `48022579631` failed when new negative cases were temporarily paired with the old source pin. The exact updated source pin subsequently passed; the negative was not hidden by weakening the test. This remains a synthetic Brain test, **0 provider repairs**; official native decoder/release Core/prod four-manifest acceptance are separate gates.

## 2026-12-08 — Brain recipe identity and chained binding requalification

- Audited TestBench `main` at `8b078894`: last `brain-local-contracts.yml` run `47873112884` was green but pinned NiakVIO `a292f0a7` (7 Dec), **not** the current generator. A historical green run is not current-byte evidence.
- Added independent `.github/workflows/brain-recipe-identity.yml` on TestBench `main`, source-pinned to NiakVIO `e1dfefc0fafbb99c1f961f2410038a431a6bbfb3`, verifying exact blob SHA for generator/wrapper/production Node regression before execution. Added `tests/brain_recipe_identity_control.py` which executes **actual extracted generated JavaScript functions** in a bounded Node VM and independently tests 6 scopes: mixed title/year and auxiliary URLs, unrelated title, wrong year, title-less direct media, anime S1E2 selection, and S1E1-only rejection.
- First workflow `48021957605` failed because the independent control file was not yet present at that commit; source/dependency workflow was corrected by adding it, without relaxing a production rule. **Source-pinned CI `48022059205`, job `147325322170`, completed SUCCESS**: `adaptive request recipe behavior test passed`, `FIELD_TESTBENCH_BRAIN_RECIPE_MICRO_ORACLE scenarios=6 identity_and_episode=true`, and `FIELD_TESTBENCH_RECIPE_IDENTITY exact_source=true correct_work_only=true wrong_work_rejected=true native_playback=false production_repairs=0`. Persistent summary: `reports/ci-brain-recipe-48022059205.json`.
- NiakVIO Core `48020738567` failed on an earlier version of this regression at a correct-ID follow-up whose test mock lacked the fixture's HLS media response; the bound request itself was seen in GitHub logs. NiakVIO test fixture then provided positive, fixed HTML/JSON playlist responses on pinned `e1dfefc0`. TestBench now verifies this revised response and the independent micro-oracle. Core current-byte CI remained in progress at the last observation; **do not claim a green Core gate from a green TestBench**.
- This is offline synthetic chain qualification. It does not execute external provider requests, official NuvioTV playback, real film-identity decoding or publication. **0 provider repairs.** Recheck both the TestBench source pin and the NiakVIO main ref before making further Brain repair claims.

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

- CI on 4712bfc2: media 47835250860 and DNS 47835251159 succeeded. JVM run 47835251388 job 146684336990 failed before compilation: the official exact commit checked out successfully, but actions/checkout auth cleanup invoked git submodule foreach and failed on libmpv-android (gitlink without .gitmodules URL). Reproduced the exact fatal error in a disposable local repository with an orphan gitlink; fetched its commit without submodules, extracted two policy files with git show, verified both official blob hashes and reran all 55/55 cases successfully. Changed only TestBench JVM source acquisition to anonymous public git fetch of the exact SHA with no submodule recursion and git show of the two blobs; no credentials, no upstream edits, no full checkout or native qualification. New CI pending.

## 2026-12-07 — Verified hosted TV policy run and common parser divergence

- Concurrent commits 4712bfc2 and 88e85a64 already contain the policy test and repaired source acquisition; no duplicate changes pushed. Re-executed exact wrapper locally and reproduced successful shallow fetch/blob extraction using a disposable gitlink fixture (55 cases). Hosted JVM run 47835633407 job 146685680175 succeeded on 88e85a64; extracted actual JSON confirms all 55 cases, including 4 internal first-frame transitions from false, 3 paused. Kotlin/JVM 2.4.21, Java 17.0.21.1. Same ref media 47835633427 and DNS 47835633397 also succeeded.
- Compared Mobile 4d1dbf79 and Desktop 61ffbf9f against their recorded refs. Exact common StreamModels blob e8456a12 is identical; exact StreamParser blobs differ (09654918 vs d62b4f00). Mobile common parser projects external subtitles; corresponding Desktop common parser does not. This is a limited source observation, not an end-to-end subtitle failure; other paths unreviewed. Persisted refs and findings, no compatibility promotion.
- NiakVIO main still 7b3b5afe; release guard remains blocked, no manifests changed and no new provider repair or native playback. No live Brain writes.

## 2026-12-07 — Isolated official common parser qualification prepared

- Parent 836375f4; its media and DNS CI succeeded (47835944134, 47835944126). NiakVIO main still 7b3b5afe. Re-read exact Mobile/Desktop parser and model sources and both dependency catalogs (serialization 1.10.0, Kotlin 2.4.10). Local existing TV jar reran 55/55; local Maven DNS unavailable and serialization runtime jars absent.
- Added source-pinned JVM parser job for each client, twelve assertions using localhost-only inert JSON fixtures. Exact parser/model blobs verified before compilation. Uses original parser and models, real serialization runtime, and explicit disabled stubs for unrelated app dependencies; unsupported protected-content field rejected. No HTTP playback, native runtime, provider execution, or repair. Expected subtitle count differs by platform based on source review. Neither parser compiled or executed locally; new CI unverified at creation. Release guard unchanged.

## 2026-12-07 — Common parser execution evidence and reproducibility

- NiakVIO main observed 7b3b5afe; release guard remains blocked. TestBench 01a9366d: parser run 47837169380 succeeded, desktop job 146691027942 and mobile job 146691028399; actual JSON extracted from logs, 12/12 each. Mobile retains three valid external subtitles while Desktop returns zero in this exact common parser fixture; other paths unqualified. Media run 47837169489 and DNS run 47837169381 succeeded.
- Both jobs used serialization 1.10.0 with identical recorded SHA-256 values; pin these observed bytes before compiling (not independent signature verification). Added four controlled malformed-input checks per client; expected results derived from exact source, not yet executed at commit creation. Local execution unavailable due to DNS/dependency jars. No native playback, live provider execution or production repair.

## 2026-12-07 — Verified expanded parser matrix and diagnostic-scope boundary

- TestBench 6d7ede9f: parser run 47837785505, jobs 146693158780 (Desktop) and 146693159434 (Mobile) each passed 16/16, including dependency digest checks. Actual JSON extracted from CI logs; reports persisted. Media 47837785348 and DNS 47837785217 also passed. Cumulative validated controlled assertions/groups: 168, not provider successes.
- NiakVIO observed main 39ae7276a42ed55071e00ad1e5a5be95b188095c. Finalizer 47840056392 job 146701037383 failed at current Nuvio ABI validation; guard not cleared. Reviewed actual native_player_diagnostics.cjs blob 0e6eebc244d7e871415f50dd86e2652cf10ffd43. READY with dimensions may be classified healthy; that classification is not proof of actual rendered frames. Prepared eight inert synthetic observations in independent CI to document its scope, not modify production or authorize repair. New CI not yet executed at creation. Local Git DNS remains unavailable. No native run or production changes.

## 2026-12-07 — Native diagnostic CI verified and evidence-scope review

- Exact TestBench 8037b8cd: diagnostic run 47841269611 job 146705257054 succeeded, actual JSON extracted, 8/8. Media 47841269572 and DNS 47841269565 succeeded on same SHA. Total distinct controlled assertions/groups: 176. No native render evidence or production repair.
- NiakVIO main still 39ae7276. Source review confirms distinct scopes: diagnostic classification, native instrumentation, player reach gate and live frame export. Instrumentation explicitly distinguishes synthetic first-frame marker from decode proof; player reach reports diagnostic classification, while live frame export declares no proof authority. Review does not establish an end-to-end false positive or qualify native rendering. Retain all production gates and do not infer playback from healthy alone. Actual CI evidence and source blob identities recorded in reports/ci-native-diagnostic-47841269611.json. Release finalizer remains blocked on client requalification. No production modification or learning-memory write.

## 2026-12-07 — Independent exact-source completeness regression

- NiakVIO pin `1a809fc9fc9da54a9bec4f330f0a7ea3f5959807`, source blob `b3894684bfdeee8309314068dbc9a416bc853318`, regression suite blob `f0ce2716b04a1fa014e40752f5ce44ddae7539e0`. New independent workflow runs the production synthetic completeness suite with actual Node, verified exact Git bytes and read-only checkout. No provider execution, transport probes, client playback, Brain generation, or production publication. This avoids dependence on the separate release upstream guard for this unit-test scope. Prior V8 emulated-dependency check passed 104 assertions; actual Node CI not yet observed for this new workflow. No functional provider repair or native playback inferred.

## 2026-12-07 — Actual completeness CI and identity join regression

- Exact TestBench `e67ca3b3`, run `47852250800`, job `146743709359`: actual Node v22.23.5, pinned production `1a809fc9`, source and suite blob identity verified; full synthetic completeness suite SUCCESS. Other two triggered TestBench workflows also SUCCESS. No native client or repair authority. Log marker explicitly states native_client_tested=false repairs=0 publication_authority=false.
- Advance controlled source pin to `c8b3cca137af39fba86e86818d09320444800010`; completeness source and test blobs unchanged. Add exact gate blob `374b503bbf4255651670cea448f8cc92154dd0ef`, diagnostic blob `0e6eebc244d7e871415f50dd86e2652cf10ffd43`, independent synthetic identity join suite (23 scenarios, actual Node subprocesses). Covers route crossings, malformed identities and indices, conflicting native records and sidecar verdicts. New CI not yet observed. No provider/site requests, repair or publication authority.

## 2026-12-07 — Source-pinned reader coverage regression

- Exact TestBench `54ce4f41`, run `47858098146`, job `146764431895`: Node 22.23.5 actual completeness suite and 23/23 identity join scenarios succeeded. Explicit synthetic-only scope.
- Advance controlled pin to `f4be6dae872e612ac6899f43239f22002f79b2b2`; all four prior source/test blobs unchanged. Add coverage source blob `2ff6b837162ac5433cde88b880d731ae379b9c3e` and 19 synthetic actual Node subprocess cases for canonical route identities, stream bounds, malformed counts, duplicate records, orphan readers and PR/deep policy. CI not yet observed on new TestBench commit. No production provider execution, repair or publication authority.

## 2026-12-07 — Final source pin for duplicate terminal evidence

- Advance controlled pin to `1453fde879a96a9ab6213570b7e869dfc478d982`. New completeness source blob `e74dad9de90c9a20480c34bbc2ce728fce50ebe0`, regression suite blob `dd6aba6c0016c50ba64b85d0854e0cdee457d41c`; exact identity join, diagnostic and reader coverage blobs unchanged. The production suite now includes 137 synthetic assertions (V8 emulated dependencies passed). Actual Node execution of this revised suite and the independent 19 coverage cases must be checked on the new TestBench SHA. No native client or repair authority.

## 2026-12-07 — Reader diagnostic identity regression

- Exact TestBench `f96bb326` run `47860880538`, job `146774356605`, Node 22.23.5: 137-assertion production completeness suite, 23 identity joins and 19 coverage cases succeeded; source blobs verified. No native playback or repair authority.
- Advance controlled pin to `caaa856e9a09fa0d515ebd4a9ec0080e0afb5a36`; prior five source/test blobs unchanged. Add exact reader result gate `f4710b486381c6aaceb16dbceb5d5b3d130d9387` and standalone production Python/Node subprocess test `ab4dccb09e757d27282fe1ca2e67c5f7b568033e`. New independent CI pending. No provider/site requests, repair or publication authority.

## 2026-12-07 — Isolated Brain evidence/compiler contracts

- Added a read-only source-pinned local contract workflow at NiakVIO `6180bbfd45c3d6700f9cc0a263db8a32eb439bae`. It runs the 38-case fixture identity regression and the existing pure compiler contract with preconstructed synthetic input; exact four blob hashes checked. This qualifies input validation and compiler behavior only, not autonomous generation, materialization, production access, native playback or repair. CI pending. No new operational repair code or provider activity.

## 2026-12-07 — Source-pinned closed-loop controlled Brain compiler replay

- Advance read-only synthetic Brain qualification pin from 6180bbfd to `dcdeffdddbba0d8099ba8e86d2fd56e4e5066af4`. Add production typed generator `3c8d71cf020afccfd8df769e04ced58cebde0bf5` and controlled closed-loop test `27f9b443084cbe338065a3b7f28f3c7fd0b335e7`: generated program bytes, local rematerialization, two sibling fixtures, wrong-content negative, subprocess execution, temporary experience record. Blueprint is constructed test input; no LLM candidate, provider access, official client replay or publication authority. Workflow CI not yet verified.

## 2026-12-07 — Strict Fast Repair retest acceptance control

- Advance synthetic-only qualification pin to `13c75d8eba23d60ce8b1236a8f369657c07be891`, retaining all six prior exact source blobs and the successful controlled Brain compiler replay. Add the source-pinned Fast Repair acceptance function and its regression test, with four dependencies/workflow hash-checked. A preserved FULL OK alone cannot certify a repaired program; require same-run ledger and raw verified identity on exact SHA. Does not execute provider/network/native playback. CI pending.

## 2026-12-07 — Retest acceptance qualification harness fixture recovery

- TestBench run `47872499949` on pin `13c75d8` confirmed 38/38 coordinates, typed compiler, and 2/2 offline sibling repair, then failed solely because sparse-checkout omitted `scripts/early_fast_repair_preflight.sh` (the production separation contract reads it and the cohort dispatcher). Add the two missing read-only exact-source paths with blob pins; no gate relaxed, no provider code or native testing. Requalification pending.

## 2026-12-07 — Verified Fast acceptance and generated-vs-compiled funnel

- Exact TestBench `4bd8f045` run `47872691017` / job `146816101298` success: actual Python 3.12.3, existing 38/38 input checks, 2/2 controlled typed compiler-replay successes (negative incompatible fixture rejected), and Fast Repair strict same-run acceptance regression passed. All synthetic only, production repairs 0.
- Pin source `a292f0a700c9bea560aa1e768131c79f3491ebba` with updated Fast Repair/source test Git blobs. Expanded test checks generated-vs-rejected-vs-compiled funnel accounting, exact parent/repaired-byte digests and sanitization. No provider/official-client interaction. New CI verdict pending.
