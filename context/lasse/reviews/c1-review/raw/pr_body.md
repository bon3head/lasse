<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
[LASSE] 2026-10-26 8:42 AM ET | RESULT | from=C1 builder | to=Lingxi | unit=C1 | ref=af9e5c93

Launch prompt `C1_LAUNCH_PROMPT.md` sha256 4d2b4075a27a0b61375d6d1a049ab5ce4409a343eb66add30a793164619956cb verified before starting. Brief `spec/briefs/C1.md` on main hashes to ea70ceaeda687a74f6d297cf509629398dce156120d9ea0443666e390013a7a9 (blob 6c421148e14eeda9fb1bf9480b8a7f2061445738), as required.

## Head and base
- Head: `af9e5c939597869d2e0447a8ad4bcc7d9aec1503` (branch `cursor/v2-c1-onboarding`). Code was last changed at `cdd20ae`; the last commit only adds `audit/data/C1/test_output.txt`.
- Base: `e89abcb33ed877ffc8232dd038a391abf3fa3e8f`.
- 30 files, +2143/-104. All paths are on the write list. No agents spawned, `audit/receipts.log` and A1/C4 files untouched, `recommender.py` untouched, nothing of B2 read or created.

## RULINGS_8 note
The brief's `first_feed.rec_version == "rec-v3"` assertion with `LASSE_FLAGS=rec_v3` is not runnable on main e89abcb (B2 is not merged). Under RULINGS_8 item 3 it was replaced by the fallback test: `rec_v3` off gives `rec_version "v1"`, and `rec_v3` on with `impl.recommender.rec_v3` not importable also gives `"v1"`. Both paths call v1 `cold_start_rank` (a spy counts one call each). Wiring B2 in later is not C1's job (item 6).

## Changed files (sha256 of raw bytes, git blob)
```
1ba1d573f956c53ced034e559ea65a4fe92b515adf7a3839d60f1ce79587f8ff  fade53f3a5ace981c676fd3ac69c388ccda1a550  audit/data/C1/capture_run.sh
b1f21bd790e8489d679647b22723d9a24f8395f88286e4dd39adcb962add9438  615087dc21fbfe1fa50b4b1968362619e57bfd03  audit/data/C1/screens/SHA256SUMS
a20357d1d9904146a7f4e502eff7b976739d1f5fbc10ca81cecc55a19776606a  fb055143cc81b3ad2c928ef37a9162a8840b0595  audit/data/C1/screens/manifest.json
92eb7b1e83e79647bc8b6d89e3ee141aba8b97394ae2478c57cd41c09271668e  ff114056b1c9169626f81161e9e6cf8db116058c  audit/data/C1/screens/onboarding-empty__1280x800.png
87f73ec77ff8b3dde47060a72173ffe43891fa259a6d1fa804d63c39e003502b  ec75ee26ef9019c4b8e314f92b73241e8892c203  audit/data/C1/screens/onboarding-empty__1280x800.png.b64
3bd1414d08c02c69de1f328cb8c4c19c7d70eb374ae5e68d1a40a1ef509313cb  c2b1cac7cb45422d77ec512f01f8c5d5316f2758  audit/data/C1/screens/onboarding-empty__390x844.png
7130f3ca2c108a0b2acf83168aafcf65a587702f194f61c4a412d4152a3fca03  c49833f3a0026b80ec99af8b603338d15d62bfa6  audit/data/C1/screens/onboarding-empty__390x844.png.b64
d732f78e47d6a1b73416a84e49cd8169915cb32005f2329409ed808a5aa62586  349d28e93ff31f523f6932e485d85df61a679e9f  audit/data/C1/screens/onboarding-error__1280x800.png
6fa4a926484b2d69e86da061c5bb4f96bc60667d79eeaf500a3d65f874e1340d  4b3080b8363d363db511408cc31134b1f2eabc4c  audit/data/C1/screens/onboarding-error__1280x800.png.b64
3dfc6aa6d17b01ea9a8e5d45b049e237880c3765f7b6d071d31ce2338d84771d  9abc43e3ce6edbbd593a8ee40347197f5dcf03ba  audit/data/C1/screens/onboarding-error__390x844.png
5e6486616479a5f12a20ecd0ead7a1964603a50597880cdaa54878ccd43b4ed5  437b025d37f2e65798a837ac79a1b0bd1d04fdbf  audit/data/C1/screens/onboarding-error__390x844.png.b64
2048f95cf9e23331d25acb955761624813681f183e5bd8064caf14dd92b5a604  d6f097cf9b00ae65eb5a4ff6f5946dcb6fcf3c13  audit/data/C1/screens/onboarding-normal__1280x800.png
e7c34e0b517e792aa41a3a1199356d035b7cd472bd4fafb2450610273b9f3c46  f8ae02b1ecd1272c0b0c9df4bd0c351af9162041  audit/data/C1/screens/onboarding-normal__1280x800.png.b64
db27d355c94964e10886e9ba07e1ed481bd3f013b6ae04a3df9dcb04d8cc3acc  f401cf41661afa3946f6f9cc3ac11a8d73236820  audit/data/C1/screens/onboarding-normal__390x844.png
46b462d9e7432bd52f4d79821f85e523a5b271ebbffcb489d25ccfbca8bde843  db9aec290849e1eb85c782244a45f40ca664b07f  audit/data/C1/screens/onboarding-normal__390x844.png.b64
5d74c3f0a3c0fe14c381006d54ae406509599008fde86b4f6e28fbb0b1f225ed  dd24790221dc4685c7e3f698c17083f35b08b7e1  audit/data/C1/screens/v1-feed-ui_v2-off-normal__390x844.png
b37adc995e2e7c00773b68fbd5b934b68ad7e74ce53fb5c4c30eb031d0758a60  560629d26ee3cfbe3459c4e3729f40ad7e40ff5b  audit/data/C1/screens/v1-feed-ui_v2-off-normal__390x844.png.b64
17a0c3005420281a759c4bfcf1b544857bbf78a698d2dfb2ef6f7c5ea5ec6644  f2b17e1de8e2bf8ea7a89edbba17b77487126b93  audit/data/C1/test_output.txt
d117586020577f589ddc346c1e2d26335a2d3944b3f53b676289c9049b9a5198  83341c21d05b6ee6b16dd34d3665dca6848e63a5  mvp/meta-ai-v0/impl/backend/api_profile.py
a645e968351657482bb8d7036e55f9058c076f61bccd68e6fb12239516d34f6a  868fd7979f40ec14ebd9abcd05863a9d43677eb1  mvp/meta-ai-v0/impl/backend/tests/test_api_profile.py
2ce5b76043241b6185ff352fd90ae63466dc7fd64ab892fd89dffe846fbb9efc  f15046fbff81a3bb02183eadc76b6dc200c2e30a  mvp/meta-ai-v0/impl/swipe-ui/index.html
b6a039d1827bedebbf80bbffaa53c303ad58740c95c89697334753cc0c74d98b  5898a8dbe5ead10ada55d72e6fc21407ac87f35a  mvp/meta-ai-v0/impl/swipe-ui/qa/capture.mjs
b58a2a8520060cda6f5f1a3fff225ce51e8ea478a1e2fe2340a20da5fde7ef43  8cf3973735c43d014a5024a45066fe387febf248  mvp/meta-ai-v0/impl/swipe-ui/src/app.js
fae6ca8c90dd1de9fe0256935a046b193af2b8152f135b1157a15883531ae672  373f8a1973eeb281d2eb103a55d772a2a5e174af  mvp/meta-ai-v0/impl/swipe-ui/src/onboarding/index.js
0ec2cba69cd8ed666f116a68c716e5048cfe4331e20df4dbcedfc3cc9ab75f4a  c55af0b0adfe64ef34d79c00e32ad0dbfb288f93  mvp/meta-ai-v0/impl/swipe-ui/src/onboarding/model.js
dc170861a395809b9c7be06a8a78876bb0e5366661e80619c5ec3bee1e84f344  a2d8391e2ab0ecb0ec3cb9fb843e0af46e1b863e  mvp/meta-ai-v0/impl/swipe-ui/src/onboarding/render.js
7e2dda222f8e85b47460128e9091e05de8c897c074b2140e8280286fe8d98db7  e67319ddd25c7d536a021669aa41e12027f55d03  mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_model.test.mjs
3a97617d55e4c9c536867bccde77ca15e86ed03228fba4fb96bca3c570defe97  06041e7b85111ea5df2ccd86f176c592c74eaf07  mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_onboarding.test.mjs
4354037ad893139259ea8aeebd4f6783c8e9b126efffa963c8b98ff7bae73272  d6bdb1303a63934fcc39e7e2d27bdfcab2133e07  mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs
9449225919ae2604e9d44b17203e51cdf6c6ac60146be57bb325ae00bcd1a8df  f8c5d96e4460388286273799c57150b0be7df649  mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_support.test.mjs
```

## Test output (full text in `audit/data/C1/test_output.txt`; run from `mvp/meta-ai-v0/`, Node v22.23.4)
Flag states: `LASSE_FLAGS` unset for all runs except where noted.
```
python -m pytest impl/backend/tests/test_api_profile.py   (python3; LASSE_FLAGS unset)
============================== 30 passed in 1.38s ==============================
python -m pytest impl/backend/tests/test_api_profile.py   (LASSE_FLAGS=rec_v3,ui_v2)
============================== 30 passed in 1.28s ==============================
python -m pytest impl/backend/tests/test_api_v2.py        (with api_profile now loaded)
============================== 3 passed in 0.08s ===============================
python -m pytest impl/backend
======================== 96 passed, 1 skipped in 5.30s =========================
```
Needed `pip install jsonschema pytest numpy scipy scikit-learn defusedxml requests` first (this VM had none installed).

`node --test tests/v2/` fails on Node 22 (MODULE_NOT_FOUND: it rejects a directory argument), so the glob form was used, as the prompt allows:
```
node --test --test-reporter=spec "tests/v2/c1_*.test.mjs"   (from impl/swipe-ui)
ℹ tests 43
ℹ suites 0
ℹ pass 43
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```
(`c1_support.test.mjs` holds the shared helpers plus one self-test, so that self-test shows up once per file: 40 distinct tests plus 3 repeats.) The full per-test list is in `test_output.txt`.
```
node tests/run-tests.cjs
36 passed, 0 failed
```

## Toy and behavior results (as the self-tests show them)
- 3 seeds: Finish is enabled in the rendered HTML, clicking it POSTs `{topics, seed_paper_ids}` and navigates to `#/feed` (c1_onboarding test 1, `canFinish` in c1_model).
- 0 seeds (also 1 and 2): Finish has `disabled` in the rendered HTML and clicking it POSTs nothing.
- 6 seeds: `canFinish` is false; the UI locks the remaining Add buttons at 5; a rendered view forced to 6 seeds has Finish disabled.
- Persistence: against a live `api_v2` process, finishing writes the profile; the server is stopped and restarted on the same db and `GET /api/v2/profile` returns the identical profile. `test_api_profile.py` also checks a fresh `Store` on the same db file.
- 0 seeds to the API: 400 (also 1, 2, 6, duplicates, unknown ids, malformed bodies), nothing written.
- Router non-blank, every route in the table: `#/onboarding` mounts onboarding, `#/detail/<id>` mounts C4's detail, `#/feed` (v1 `feed.js` has no `mount`), `#/library`, `#/settings`, `#/handoff/<id>` render "Coming soon" with a link to `#/feed`. A missing module, a module with no `mount`, a `mount` that throws, and a `mount` that renders nothing all leave a non-blank root. With no profile, every route other than onboarding redirects to `#/onboarding`; empty hash goes to `#/feed` (profile) or `#/onboarding` (none).
- Seam, flag off: `cold_start_rank` called once (spy), `rec_version "v1"`, feed stored. Seam, flag on with `rec_v3` not importable: `cold_start_rank` called once, `rec_version "v1"`, feed stored.
- Mutation spot checks (not a bar): min seeds 2, max seeds 6, Finish always enabled, rec_version changed, profile not persisted, case-sensitive search each fail at least one test. Min seeds 1 in `api_profile.py` survives because the A1 schema (`minItems 3`) rejects it anyway.

## Screens
`audit/data/C1/screens/manifest.json` sha256 `a20357d1d9904146a7f4e502eff7b976739d1f5fbc10ca81cecc55a19776606a`. `SHA256SUMS` sha256 `b1f21bd790e8489d679647b22723d9a24f8395f88286e4dd39adcb962add9438`:
```
92eb7b1e83e79647bc8b6d89e3ee141aba8b97394ae2478c57cd41c09271668e  onboarding-empty__1280x800.png
3bd1414d08c02c69de1f328cb8c4c19c7d70eb374ae5e68d1a40a1ef509313cb  onboarding-empty__390x844.png
d732f78e47d6a1b73416a84e49cd8169915cb32005f2329409ed808a5aa62586  onboarding-error__1280x800.png
3dfc6aa6d17b01ea9a8e5d45b049e237880c3765f7b6d071d31ce2338d84771d  onboarding-error__390x844.png
2048f95cf9e23331d25acb955761624813681f183e5bd8064caf14dd92b5a604  onboarding-normal__1280x800.png
db27d355c94964e10886e9ba07e1ed481bd3f013b6ae04a3df9dcb04d8cc3acc  onboarding-normal__390x844.png
5d74c3f0a3c0fe14c381006d54ae406509599008fde86b4f6e28fbb0b1f225ed  v1-feed-ui_v2-off-normal__390x844.png
```
Seven manifest entries (onboarding normal/empty/error at 390x844 and 1280x800, plus the one `ui_v2`-off v1 shot at 390x844). Before committing, I checked that the manifest sha256, `SHA256SUMS`, the decoded `.b64` bytes and the PNG bytes agree (`sha256sum -c` clean, base64 round trip equal). The repo-side git blob of each PNG is in the table above. `capture_run.sh` regenerates all of it; the onboarding hashes came out identical on two runs. Empty and error come from the capture tool adding `_fault=empty|500` to `/api/v2/` requests (except flags and health) with `LASSE_QA=1` on the API.

## Decisions the brief left open (please check)
- The profile endpoints are not gated by `ui_v2`; only the router/UI is (the brief's backend tests run without `ui_v2`). The seam reads `rec_v3`.
- `GET /api/v2/papers/search` takes `q` plus an optional `topics=a,b` filter, and returns `{q, papers:[{id,title,authors,categories,abstract}]}`. An empty `q` returns the first 20 papers. `GET /api/v2/topics` returns `{topics:[...]}` sorted.
- The first feed leaves the seed papers out. The store keeps no velocity data, so v1 `star_velocity` is the sum of stars of linked repos and `citation_velocity` is 0. v1 cold start is topic-blind, so topics are stored but do not change the v1 feed. The v1 7-day recency window applies, so a store of older papers gives an empty first feed.
- Re-posting a profile keeps the existing `settings`.
- If `rec_v3` is on and importable and exposes `feed_for_user`, the seam calls `feed_for_user(store, profile)` and stores what it returns. That call form is a guess (B2 was not to be read) and is untested; the B2 wiring unit must confirm it.
- `app.js`: the v1 code is wrapped in `startV1()` (re-indented, otherwise unchanged) and `boot()` fetches `/api/v2/flags` (1.5 s timeout, any failure means v1). The v1 `codeRow` export is kept. `index.html` gained a hidden `#v2-root` and a `[hidden]` rule.
- First `POST /api/v2/profile` is slow (about 1 to 6 s) because the sklearn import in `recommender.py` happens lazily on first use. It is lazy on purpose: `api_v2._load_routes` silently skips a module whose import raises ImportError.
- The 390x844 normal shot shows the Finish button below the fold (the page scrolls).
- No blocking issue found in A1, C4 or `recommender.py`.

## Effort
About 15 of 60 agent-min (12:27 to 12:42 UTC wall clock). Model: claude-sonnet-5-5.

<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-4965beb7-7bc8-5e51-bd02-8c0623a64c7a?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-4965beb7-7bc8-5e51-bd02-8c0623a64c7a&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

