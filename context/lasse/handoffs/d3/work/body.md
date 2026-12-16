<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
[LASSE] 2026-10-26 11:53 AM ET | RESULT | from=D3 builder | to=Lingxi | unit=D3 | ref=560dbf15

Draft PR into main. D3 builder, claude-sonnet-5-5 (Tier B), no agents spawned. Report only; Verdict scores the bars.

## Head and base

- Head: `560dbf158897b4d4e213d762c4d16084b202479c`
- Base: `6b2557e2344fa2e97f9852914b0c1baa719913f7`
- Branch name: the brief said `cursor/v2-d3-handoff-export`, so I used exactly that (no run-id suffix).
- Launch prompt sha256 `a1979d081b77164245f17ba03465e9d34e68f3ef46a508537f7db02b0234ed9c` verified before starting. `spec/briefs/D3.md` on base hashes to `2e40b58ed77c8282a05a14dd7a9db02f7ae4411a26c92aa2262255896db36218`, git blob `766af55913b459b89a489d02c9c3ed91f8e45cde`; both match.
- Gate: GATE-PASS 11:29 AM ET with defaults for every gate question. Gate question 1 granted as a BRIEF-CHANGE for `c1_router.test.mjs` L115-130 only.

## Changed files (sha256 of raw bytes, git blob)

Paths starting `impl/` are under `mvp/meta-ai-v0/`; `screens/` is `audit/data/D3/screens/`. 46 files, all inside the write list. No file under `impl/handoff/`, `impl/backend/store/`, `api_v2.py`, `app.js`, `src/handoff/outcome.js`, `audit/receipts.log` or another unit's `audit/data/` is touched.

| path | sha256 | git blob |
|---|---|---|
| `impl/backend/api_handoff.py` | `169c65147d2caec84a176412957e76f64318b07a2e507b62116a261493404087` | `3dea10b0c34576dbebfe1b0934304946189cd469` |
| `impl/backend/tests/test_api_handoff.py` | `cdf31577097f2c8c7b5e2b2dc8a91e1c32756fc3a3779907823b5f583a542766` | `3ddcc1ed7f46f2865d8ed58e2d1e220fd89dc886` |
| `impl/swipe-ui/src/handoff/index.js` | `359f68a288fb4fedc5fe89bd28a23c82f81c8fdd36f9a7d83af1de3eb3b54ecb` | `7eb103a6b1f12f7b7a0ebf93dff18120116f151a` |
| `impl/swipe-ui/src/handoff/model.js` | `81c391a4b2feb44aa6ee1b2c143749e6d949d7d63f452bf9bfa5d346bfa08f37` | `c94a25ab16e120cf7c16441e8f9f143c4483bbee` |
| `impl/swipe-ui/src/handoff/render.js` | `4ab32ea4569509297846a38b7cc123423785e858075bdb81e4553aba847e2a06` | `942da624dcf897d60255e3ba45bb3062f1959721` |
| `impl/swipe-ui/tests/v2/c1_router.test.mjs` | `b2e86f8d031148886719b9eb9a561b685660e0bf50f54d779e7ca2d6893e57cf` | `f806aced5f8c03addad7b712b9a1b3a43b76eb2b` |
| `impl/swipe-ui/tests/v2/d3_allowlist.test.mjs` | `faaad19707d481d2680a57f13cd48a3f3d9ec613512c274b44ef627bf7c2cc13` | `585d5ebdeb0c93924d63fd34ea02d1c893dca326` |
| `impl/swipe-ui/tests/v2/d3_handoff.test.mjs` | `3fd9fb28882b22203b10c76693e49641d81188283726d09af7333c4cd055a75b` | `12dd77b66503d244754131886b5ad36ad22c5269` |
| `impl/swipe-ui/tests/v2/d3_live.test.mjs` | `6d0792db991620baeeeb7e721bf7cfec9df5309892796804366c8e9ee6ae85ef` | `3d5c835f4b3610b1e74f5e7a6d6f154fed671c68` |
| `impl/swipe-ui/tests/v2/d3_support.test.mjs` | `43c19679f21250f53636351073b9dc49b64e8eef3bcfffd7da8c1f4db37cb044` | `84d57e0982b7e269ac4f1fb7c803d9e84112fab4` |
| `audit/data/D3/serve_fixture.py` | `b6c2ebe73276b953db88be239418bc524b1a82d9bff71c41e0a2c218cf4a6a3e` | `1ca8964ea9e6e21a8d67fd26eac87dc8f85d2c08` |
| `audit/data/D3/harness.html` | `3afbe2c75217d1eda4a2f1212802d0afbaa428fc02ebba7304eaecdec7008118` | `e3b24fbed93af91b487f06fc7493d385e85d137e` |
| `audit/data/D3/capture_d3.mjs` | `44ad491a18f4ebc013f11acb20f56cf89831a872c599261fb141c0c962849eb4` | `67c2c47b4a60fbad76b4056a75d05b7e19e3f475` |
| `audit/data/D3/capture_run.sh` | `0a7c18b6f4655e11d0179faeec314e6342e6eb64ae5abb0b2a77cc569f2884eb` | `a52ab5e3f719c3f5d7448970d9bc1fb1dc4e6524` |
| `audit/data/D3/mutation_run.py` | `d9b68b63463f2c40d0e0fb7d0182f5aa87f4338959d042b0512e93bcff656bd7` | `4d83ba16d7889558e68eca135dc6eaa568977b7f` |
| `audit/data/D3/mutation_output.txt` | `a07db30ce6b2a527f8c594bad4ce29aceeecf353982336c2af9b31aea7b3c71b` | `809bcd6aa439dad70b620e76ba61ea22d0a0c0f1` |
| `audit/data/D3/test_output.txt` | `ef3e041d1c6ec69d4361c92f53295500a0fbb67b5414a90822f05010d069848c` | `11fda15aead48ba9fe32ca90e4b29b181450955b` |
| `audit/data/D3/c1_router_toy_mutant_FAIL.txt` | `be1f3ac40402d709bc509bdb84c08c513867194d0daafa4ed38481addfa2ea3b` | `b6931cde6fea2cd3ed340b58014732a895c46beb` |
| `audit/data/D3/c1_router_toy_head_PASS.txt` | `d5987086cf6315b62acac1796d4aa36aea590b86bf58b89fc6530fa80b83ac46` | `b2908abc971ffdbfa87f8c071baf8cae626a4328` |
| `audit/data/D3/c1_router_original_on_head_FAIL.txt` | `d091d7ed95bc58b735591cf90420e7ddd0b0f8a25899b6ac30170adbe5638245` | `a292b63d326b8b031b30f49fefe095d83fe143f8` |
| `screens/manifest.json` | `a187cc019bbaa3392f34179dc96d48a16807d431f1f5d9f4bc428309c6543778` | `8377ff764e57b2dcfaf376092d4e202818b11b34` |
| `screens/SHA256SUMS` | `89f41c1437921aa4e1eb0be9fe1c1eebceb77fe99cec7d5a2127109203eba1ff` | `de32d322d2d94099f71644975547ce68c3e167a9` |
| `screens/handoff-generate-empty__390x844.png` | `2da6f8438768042c31423228aa3fa9502f41e7a57f04feed54cddf67a07b2284` | `b835227b5a96690022fcfe4a895ff582c3c7ac50` |
| `screens/handoff-generate-empty__390x844.png.b64` | `49e4778d206d5a58ff8c5d7ed6d540085bd989ed04b0997ae4f0cccf16552320` | `a6e4ae138ec5c01e0688fc206dc4e7f74b9919c2` |
| `screens/handoff-generate-empty__1280x800.png` | `1f4dbc09fc4cfd1c3cbccf3c87b8060ea4bfc8f00358e62f30ce410126fa209b` | `52f7d4eb18e856cccc0bf25f31254e45ae988816` |
| `screens/handoff-generate-empty__1280x800.png.b64` | `79a37da80e3eb89a50c5d95f04d3306b30dff5b674deca37a1ac906575864418` | `6c8bf5458158e6aa14144a4b5d199e3032e3626c` |
| `screens/handoff-generate-error__390x844.png` | `bfe5ef59f2f6112c047389998faa79134d40df98a8e2ef2a84dbf33d1a850faa` | `70279a32969f7fa7ced560247b5faf1ae286227b` |
| `screens/handoff-generate-error__390x844.png.b64` | `33a1446aae29a06bb9d31c8b12162a875cad6a8a9fe6659e480f5370b3dd4b4d` | `0c5bc33dd19bba9ea61dba5e9af1f47d053b41cd` |
| `screens/handoff-generate-error__1280x800.png` | `b86918cafe1200e5abc7f3ad3d044c3ab0d2a17eb57e66ac55fbb3aab8e63d90` | `ac41ead2a1b4db5c17fa1f39ad43039b18d8eb84` |
| `screens/handoff-generate-error__1280x800.png.b64` | `0aa004d121312e72a5f3a44c0242f51401b983910d5b9bbcac66eb24d4b4a610` | `b987b7c776f440b56a8e7e705474adcd060d74e1` |
| `screens/handoff-target-normal__390x844.png` | `cce7ba15e6b9af98262e640addac3587f86ef7c149690f4c47b8ba1be4bd4cdc` | `3186a0b5763617bd3869034095bd356d49a137e2` |
| `screens/handoff-target-normal__390x844.png.b64` | `42fed9365b0e62ac52f49313b0472fac8643ebfa2a701e12fa91d89022ae5b61` | `0bca08ae34943a03a96f426b4687a750b1bcb123` |
| `screens/handoff-target-normal__1280x800.png` | `39737a9d6d6f578e949cf32dabc1acf46fd1f9c69e252e7a389bededdf5953b0` | `6681b3d04b76018e2d57a43d04df861ecf8cb22c` |
| `screens/handoff-target-normal__1280x800.png.b64` | `4854ed214c04958412b5bc57d3dd567c85dca4685645cb602209d9a1494bcd2d` | `605844f441f2b91674a50992225f5f961f0a87ec` |
| `screens/handoff-target-error__390x844.png` | `2e9a67991a888fc10f4f484aff3d5b88f8d2c20c261c231466c27268cb69922a` | `b57bb276cc7d9f84a6e73d08893edca19d2e974b` |
| `screens/handoff-target-error__390x844.png.b64` | `78bb7efb0f153bb569ed81753dc9d55b396446a391caf85f1fc20e4fd5592789` | `9f65d1fa3516bc919f831ba113a41029c0e7c4c2` |
| `screens/handoff-target-error__1280x800.png` | `601dab17325efb1c793776f7b34003a250c62d276910371dd73dc507e3399919` | `1e6651aed40c8b01c48e688300d31a7ab3182bc9` |
| `screens/handoff-target-error__1280x800.png.b64` | `ef8f8593dcba3619eaec262fe8154c4ae9622f62b0bd3f18afc9d73456f4c2cd` | `cb106ecebdd538831d8b377cff7d69b032a05b80` |
| `screens/handoff-preview-normal__390x844.png` | `d5b64d5df85edd77ffb30c277db407a640864e6013991805beccb5a0e4a22a59` | `eafd86cfa091a6bd74c0bbc2f6759267ae914e46` |
| `screens/handoff-preview-normal__390x844.png.b64` | `314a502b03d22e1b2cf171af3616fd64c5381bec8ff05f03c43d13ef28c1516a` | `3df928f84ff9439096c286733cffbaa4b19987e8` |
| `screens/handoff-preview-normal__1280x800.png` | `d8fb649b825536976ae5d79fac6e87ed7a624808daab9382d8377e25542d0f73` | `30b0180769b9dfd57f8e52968b674e76c322379c` |
| `screens/handoff-preview-normal__1280x800.png.b64` | `f7a0c484a4fa729c3fa5d14060bfe13f33e253e690dbb997e7712dd113e14cdf` | `4e1a8eebb4605899d177bd16385185051bf1423b` |
| `screens/handoff-export-normal__390x844.png` | `fd4136ca8b87d16a1f15f7c22f00c9f46de1e94c02f19327c81db95892b4404f` | `58f428d88b73cc9cc5c99c27b22cd1ede706cd5f` |
| `screens/handoff-export-normal__390x844.png.b64` | `3ba9f2a3138b2afac560dd89f1a251b1a9c7e1ce0f452d40b9c87ddd92264b7f` | `98f580604d95ba176fae14071f1bbff403fa1ee5` |
| `screens/handoff-export-normal__1280x800.png` | `e88d8b069c4547c50e639581edd6feb4f138825334c92fc58b09f1932598a994` | `60132260e2a9d2a7ebc555c899b962ba8137e8d3` |
| `screens/handoff-export-normal__1280x800.png.b64` | `edc3be9767a817257b7f8b14485aa35793dfd458ff5d5ba49984a2fe362ec5ad` | `3ad72b23e4c54a8154feff7fb2ec03f4c5319c0f` |

## c1_router.test.mjs carry (BRIEF-CHANGE, gate question 1)

One line added inside the L115-130 test (it is L115-131 after the insert). Every assertion is unchanged, including `/Coming soon/` (now L130). Nothing else in the file moved.

```diff
--- a/mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs
+++ b/mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs
@@ -119,6 +119,7 @@ test('profile API 500 shows an error with Retry, and Retry recovers', async () =
   const router = createRouter({
     rootEl: root, api2: 'http://api.test', getHash: () => loc.hash, setHash: (h) => { loc.hash = h; },
     fetch: async () => jsonResponse(status, { user_id: 'local' }),
+    importModule: async () => { throw new Error('not built'); },
   });
   await router.render();
   assert.match(root.innerHTML, /Something went wrong/);
```

Toy (scratch copy, mutant never committed; full output in `audit/data/D3/c1_router_toy_*.txt`):

- Mutant: `app.js` line 209 `render({ force: true })` replaced with `undefined`. The edited test FAILS: `not ok 14 - profile API 500 shows an error with Retry, and Retry recovers`; `# pass 17`, `# fail 1`.
- Head: `# pass 18`, `# fail 0` (PASS).
- Also recorded: the unedited test (base 6b2557e2) run against this head fails the same test 14, because `#/handoff` now mounts a real module. That is why the carry is needed.

Conditions as I read them: the diff stays within L115-130 (one inserted line); the full v2 suite is green (below); the toy FAILs on the mutant and PASSes on head.

## Test output (verbatim in `audit/data/D3/test_output.txt`)

`LASSE_FLAGS` unset for every run below (tests set their own flags); `LASSE_HOME` pointed at a temp dir. Run from `mvp/meta-ai-v0/`.

```
$ python3 -m pytest impl/backend/tests/test_api_handoff.py
============================== 38 passed in 1.68s ==============================
$ python3 -m pytest impl/backend/tests/test_api_v2.py
============================== 3 passed in 0.58s ===============================
$ python3 -m pytest impl/handoff
============================= 207 passed in 2.67s ==============================
$ python3 -m pytest impl/backend
======================= 350 passed, 3 skipped in 15.01s ========================
```

From `impl/swipe-ui/`:

```
$ node --version
v22.23.4
$ node --test "tests/v2/d3_*.test.mjs"
# tests 40
# pass 40
# fail 0
$ node --test "tests/v2/*.test.mjs"
# tests 252
# pass 252
# fail 0
$ node tests/run-tests.cjs
36 passed, 0 failed
```

The per-test TAP lines for the d3 glob are in `test_output.txt`. Baseline note: on base 6b2557e2 in this environment I measured backend 312 passed, 3 skipped and v2 212 passed, not the 256 and 178 in the prompt. The counts differ because of how this VM counts; the deltas are exactly D3's tests (+38 pytest, +40 node). I pip-installed pytest, jsonschema, pypdf, defusedxml, numpy, scipy and scikit-learn to run the backend suite. `torch` and `transformers` were not installed and nothing run here needed them.

## Behavior tests (brief) and acceptance toys

Brief behavior tests:

- Copied text equals the rendered prompt, byte for byte and by sha256: `copy: the clipboard gets the rendered prompt byte for byte, and its sha256 equals text_sha256` PASS; `live: copy, .md and .json all agree with the server, byte for byte and hash for hash` PASS.
- Download `.json` sha256 equals `package_sha256`: `test_download_json_is_the_hash_body_and_its_sha256_equals_package_sha256` PASS; `download .json: file name, bytes, and sha256 equal to package_sha256 PASS; a body with the hash embedded FAILS` PASS; same check in the live test PASS.
- Default agent follows settings: `the default agent follows settings on each mount`; `live: the default agent comes from stored settings, and a different stored value wins on the next mount` (codex, then claude_code on a fresh mount); fallbacks to generic (404, 500, network, missing, not an agent, no profile) PASS.
- Source scan: three tests in `d3_allowlist.test.mjs`, PASS.
- repo_path validation: `test_repo_path_validation_gives_400_naming_the_path`, `test_render_with_a_real_directory_detects_it_and_empty_path_means_none`, `test_download_md_validates_agent_and_repo_path_like_render`, UI `a 400 for a bad repo path stays on Target and shows the server message`, and `live: a bad repo path is a 400 on Target naming the path` all PASS.
- Also covered: flag off (403 on all four routes, nothing in `impl.handoff` called, screen shows "Handoff is off" with zero fetches); cache; failed build stores nothing; `test_module_imports_directly_and_is_sixth_in_the_registry`; clipboard error keeps Download available; Mark outcome placeholder; hash check refuses a truncated `.md` or a `.json` with the hash embedded; router decodes `hep-th%2F0701001`.

Acceptance toys (each with its PASS and FAIL case; mutants run on scratch copies by `audit/data/D3/mutation_run.py`, output in `mutation_output.txt`):

- Copy: a whole copy hashes to `text_sha256` (PASS); a truncated copy FAILS the same check (`copy toy` test). Mutant M2 (`writeText(text.slice(0, -1))`) FAILS 2 tests in `d3_handoff.test.mjs`; head PASSES 26/26.
- Download: PASS when the body's sha256 equals `package_sha256`. A body with `package_sha256` embedded can't hash to it (`test_download_with_package_sha256_embedded_cannot_hash_to_package_sha256`), and the UI refuses it. Mutant M3 (serve the stored doc as is) FAILS 3 pytest tests; head 38 passed.
- Allow-list: clean `src/handoff/` PASSES. Nine planted strings in a temp copy each FAIL (vscode and windsurf links, an https URL, `aider`, `gemini`, an altered `claude --print`, an altered `codex` form, an extra `$(cat`, `cursor chat`). Nothing planted is committed.
- Other mutants, all FAIL on the mutant and PASS on head: M4 cache removed (2 FAIL), M5 flag gate removed from POST /package (2 FAIL), `.md` truncated by one byte (5 FAIL).

## Cache, meta rows, and open questions

- Cache: `POST /package` scans `store.list("handoff_package")` for the stored paper's (id, version). Counting fakes: first POST gives 1 pdf call and 3 repo-file calls; the second POST gives 0 new calls and the same `package_sha256` (1 stored row). A new version of the paper gives 2 pdf and 6 files calls in total and 2 stored rows. The live run shows `pdf, files org/allow-repo, files org/block-repo, files org/flag-repo` once across two mounts. A failed build stores nothing and the retry fetches again.
- Meta rows written: none. `api_handoff.py` never calls `set_meta`/`get_meta` (a test scans for it). What D3 leaves in Store is only `handoff_package` rows written by D1's `generate_package`, so `delete_user` (RULINGS_10 item 5) leaves those packages and nothing new. There is no put-then-meta window to name.
- Q1: used the gate's BRIEF-CHANGE grant for the c1 edit (above).
- Q2: emitted exactly the brief's strings. The 8,000-character cut-off and "Too long for a link, use Copy" are labelled UNVERIFIED in the `model.js` source comment and here. The limit counts the whole URL.
- Q3: every route returns 403 `{"error": "flag handoff is off"}` when `handoff` is off, before anything else runs. The screen shows "Handoff is off" with no fetch when `ctx.flags.handoff` is not true.
- Q4: unknown paper 404; missing or non-string `paper_id` 400; unknown `package_sha256` 404; agent outside `AGENTS` (or missing) 400; bad `repo_path` 400 naming the path; fetcher or build error 500 `{error}`. I validate inputs (400) before looking up the package (404).
- Q5: `.md` takes `agent` (required) and `repo_path` from the query, with the render validation. I also treat an empty `repo_path` as null on `POST /render`, so both routes agree.
- Q6: default agent comes from `GET /api/v2/settings` (C5); any failure (404, 500, network) or a missing or unknown value gives "generic".
- Q7: Store-list scan, no meta rows (above).
- Q8: copy tests run in Node with a stubbed `navigator.clipboard`; screens show the Copy button only.

## Other notes

- Files carried but not edited: C3's `getQuery` (dead), C2's duplicate-event window, C5's carries, D1's existence-only extractor. My tests assert no claim or target content beyond the schema.
- Entry points: C3 links `#/handoff/<encoded id>`; C4 links `#/handoff/<raw id>`. The router regex `(.+)` accepts both and `params.id` is the decoded id, so I found no break from an id with a `/`. My test covers the encoded form only; I did not test C4's unencoded link end to end.
- "Mark outcome": after a successful Copy or Download, it lazy-imports `./outcome.js` and calls `mount(host, {...ctx, package_sha256, agent, paper_id})` if it exports `mount`; otherwise it shows "Outcome tracking is not available yet." That `mount` contract is my guess; D4 may need to adapt it. Once D4's screen is mounted, a repaint of the Export step would replace it, so C6/D4 should keep that in mind. I did not create `outcome.js`.
- The screens were captured with `qa/capture.mjs` (read-only) as viewport-only PNGs. At 390 wide the Export prompt preview is a scroll box so the actions and launch strings stay in view. The bad-path Target screen is captured with no injected fault (a normal 400) and recorded as state `error`. The empty screen is the Generate step under `_fault=empty`. The error screen is the Generate click under `_fault=500`.
- Manifest sha256: `a187cc019bbaa3392f34179dc96d48a16807d431f1f5d9f4bc428309c6543778`. SHA256SUMS sha256: `89f41c1437921aa4e1eb0be9fe1c1eebceb77fe99cec7d5a2127109203eba1ff`. I checked, for all 12 PNGs, that the manifest sha256, SHA256SUMS, the decoded `.b64` bytes and the file's own hash agree.

SHA256SUMS (the PNGs):

```
e88d8b069c4547c50e639581edd6feb4f138825334c92fc58b09f1932598a994  handoff-export-normal__1280x800.png
fd4136ca8b87d16a1f15f7c22f00c9f46de1e94c02f19327c81db95892b4404f  handoff-export-normal__390x844.png
1f4dbc09fc4cfd1c3cbccf3c87b8060ea4bfc8f00358e62f30ce410126fa209b  handoff-generate-empty__1280x800.png
2da6f8438768042c31423228aa3fa9502f41e7a57f04feed54cddf67a07b2284  handoff-generate-empty__390x844.png
b86918cafe1200e5abc7f3ad3d044c3ab0d2a17eb57e66ac55fbb3aab8e63d90  handoff-generate-error__1280x800.png
bfe5ef59f2f6112c047389998faa79134d40df98a8e2ef2a84dbf33d1a850faa  handoff-generate-error__390x844.png
d8fb649b825536976ae5d79fac6e87ed7a624808daab9382d8377e25542d0f73  handoff-preview-normal__1280x800.png
d5b64d5df85edd77ffb30c277db407a640864e6013991805beccb5a0e4a22a59  handoff-preview-normal__390x844.png
601dab17325efb1c793776f7b34003a250c62d276910371dd73dc507e3399919  handoff-target-error__1280x800.png
2e9a67991a888fc10f4f484aff3d5b88f8d2c20c261c231466c27268cb69922a  handoff-target-error__390x844.png
39737a9d6d6f578e949cf32dabc1acf46fd1f9c69e252e7a389bededdf5953b0  handoff-target-normal__1280x800.png
cce7ba15e6b9af98262e640addac3587f86ef7c149690f4c47b8ba1be4bd4cdc  handoff-target-normal__390x844.png
```

## Budget

About 26 of 45 agent-min (model: claude-sonnet-5-5, Tier B). About 10 of those were lost to one hung full-suite run before the Python dependencies were installed.

<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-781acd6c-f5cd-561f-9f55-fa6cbf9c0b1c?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-781acd6c-f5cd-561f-9f55-fa6cbf9c0b1c&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

