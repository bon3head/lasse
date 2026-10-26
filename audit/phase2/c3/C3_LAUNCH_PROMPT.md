[LASSE] 2026-10-26 10:14 AM ET | LAUNCH | from=Lingxi | to=C3 builder | unit=C3 | ref=RULINGS_9 fe71d9de @ main 4f349f96

# Lassë V2 unit C3 launch prompt

Repo: bon3head/lasse. Start from main at 4f349f96 (4f349f96595ac2c4b042592a09eb778160d8c5aa), which has C1 (PR #35) and C2 (PR #36 at 15b2c3a0) merged. Create your own branch, `cursor/v2-c3-saved-library`, and open a draft PR into main when you're done. Your task is the brief at the end of this prompt (spec/briefs/C3.md, sha256 a399efecbb37bdda089dbffcf4998c26a36d3e328b97d9f98fb49ed7508568d2, git blob d1af05640d292622526cd597a599a5d15de4acdf). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` paths mean `impl/swipe-ui/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C3's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5), 45 agent-min (PLAN_V2_TRACK 8f1e711e line 210 and the brief), inside Phase C's 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).

Dependencies: C2 (feed, swipe events, undo) is merged on main, and so are A1 (Store, flags, api_v2) and C1 (router, onboarding, `api_profile.py`). You read the SwipeEvents C2 writes; you never call the feed or C1's cold-start seam. B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off. Don't import `impl.recommender.rec_v3`, and don't depend on, import from, copy, or read B2's branch or PR #30. Don't read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don't run any seal. C5 may run at the same time as you; its write list shares no file with yours. C6 shares `library/*` with you and never runs in parallel with C3.

Write list (the brief's "Files" line, exactly): `impl/swipe-ui/src/library/*`, `impl/swipe-ui/tests/v2/c3_*.test.mjs`, `impl/backend/api_library.py`, `impl/backend/tests/test_api_library.py`, `audit/data/C3/`. Nothing else. It covers the plan's area (`swipe-ui/src/library/*, backend/api_library.py`, PLAN_V2_TRACK:212) plus your tests and evidence.

## Binding rulings

These RULINGS files on main bind you. Each item below that names C3 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers SwipeEvent writes and the Store meta API that C2 uses for the events you read, Store's public API and C2's event write order, the router, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 9 RULINGS files were checked on main 4f349f96. No item names C3. RULINGS_4, RULINGS_5 and RULINGS_7 have no item that touches your interfaces, and neither does RULINGS_8 (it rules on the cold-start seam, which you don't call).

- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS_9.md` sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f (git blob dee88cb5d6b23f0f982cd64b64ac511bc0b65c20)
- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0c15fe7e6814dbfbf6a240666b16161a7)

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), item 2

These items bind C2. They are quoted because they define how the SwipeEvents you read were written, and because you write a SwipeEvent too.

```text
2. C2 event_id idempotency (log-only; schema swipe_event a5f41aad is unchanged, and it has additionalProperties false). event_id is not stored in the SwipeEvent doc.
   - C2 records it through the A1 Store meta API: set_meta(paper_id, "event_id:<uuid>", {"feed_id", "rank"}).
   - It checks get_meta before writing a SwipeEvent.
   - Toy: the same event_id posted twice writes 1 SwipeEvent and 1 meta row (PASS). It FAILS if it writes 2 events, or if event_id appears in a SwipeEvent doc (which also fails schema validation).
```

### `audit/phase1/U0_GATE_RULINGS_3.md` (3960ac3f), items 1, 2, 3

```text
1. Amends RULINGS_2 item 2's call form to match A1 at 7d880a29. A1 has `set_meta(paper_id, key, value_json: str)` and `get_meta(paper_id, key) -> Optional[str]`. canonical_json returns bytes.
   - C2 writes with `store.set_meta(paper_id, "event_id:<uuid>", canonical_json({"feed_id": ..., "rank": ...}).decode("utf-8"))`.
   - C2 reads with `get_meta(...)`. None means unseen. Otherwise C2 parses the result with `json.loads`.
   - Passing bytes or a dict is a defect.
   - Toy: the same event_id posted twice gives 1 SwipeEvent, and the meta value parses to {"feed_id", "rank"} (PASS). A meta value stored as bytes or as the text "b'...'", or a second SwipeEvent row, FAILS.
2. No A1 code change. This ruling is enough for A1 at 7d880a29 to be CONFIRMed. Verdict decides whether its 3:25 PM FAIL counts toward A1's 3-FAIL kill counter.
3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
   - Toy: a C2 prompt missing RULINGS_2 item 2 or RULINGS_3 item 1 gets GATE-REVISE (FAIL). A prompt quoting both with matching hashes PASSES that check.
```

### `audit/phase1/U0_GATE_RULINGS_9.md` (fe71d9de), items 5, 7

RULINGS_9 rules on C2, not C3. Item 5 is quoted because it sets the Store public-API rule and the event write order behind the events you read; item 7 because it fixes the router contract you mount into. RULINGS_8 and RULINGS_9 let C1 and C2 build on the v1 seam with the B2 flag off. No ruling extends that to C3, and C3 doesn't need it: it never calls the feed or the seam.

```text
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
7. Router: C2 does not edit app.js. feed.js adds `mount` and keeps its v1 `Feed` export.
```

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), item 5

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
```

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), items 1, 2, 3, 5

You add `api_library`, so A1 test 6's `expected` grows to include it (the P2 pattern). You don't edit `test_api_v2.py`.

```text
1. Allowed. Only that one test file changes. `api_v2.py`, `MODULES`, `test_modules_tuple_matches_spec`, and the flags and `_fault` assertions stay byte-for-byte. No other A1 file is touched.
2. The exact assertions. Replace lines 23-24 and line 33 with:
   - Add `import importlib.util` and `import sys`. Then: `expected = [m for m in MODULES if importlib.util.find_spec("impl.backend." + m) is not None]`
   - `loaded, _routes = _load_routes(); assert loaded == expected`, in MODULES order.
   - `assert body["modules"] == expected`.
   - Add `test_behavior_6b_skip_and_list`. It monkeypatches `impl.backend.api_v2.MODULES` to `("api_lasse_fake_present", "api_lasse_fake_missing")`. It puts a stub module with `ROUTES = []` into `sys.modules["impl.backend.api_lasse_fake_present"]` and leaves the second name absent. It then asserts `_load_routes()[0] == ["api_lasse_fake_present"]`.
   - The proposed "module outside MODULES FAILS" toy cannot fire, because `_load_routes` iterates MODULES only. The toys below replace it.
3. Toys, all required:
   - (P1) Current main with no api_* modules: `expected == []`, PASS.
   - (P2) Main plus C4's api module: expected lists it, PASS.
   - (F1) A mutant `_load_routes` returning `list(MODULES)`: 6b FAILS.
   - (F2) A mutant returning `[]`: 6b FAILS.
   - (F3) A mutant health returning `[]` with C4's module present: test 6 FAILS.
5. Verdict checks the fix separately, on its own head, before C4 merges. Verdict runs P1 and F1-F3 and the A1 suite command from bar (7), then CONFIRMs. C4 is not re-gated. Its end score is re-run by Verdict on a head rebased onto the fixed main, and must include P2.
```

## Plan: PLAN_V2_TRACK.md sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4

C3 section, lines 210-216, verbatim:

```text
### C3 Saved library (45 agent-min)
- **Inputs:** C2 events.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/library/*, backend/api_library.py.
- **Behavior:** a list of saved papers; sort by date saved or listed; text filter; unsave; a "Generate handoff" entry.
- **Tests:** a save appears in the library; an unsave removes it.
- **Toy:** save then unsave leaves the library empty and PASSES. If the item persists, it FAILS.
- **Deps:** C2.
```

Global rules that bind every unit, verbatim (lines 54, 56, 69-72, 74-92, 97-99):

```text
- Every v2 unit brief, launch, result, verdict and gate message starts with the protocol stamp line: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from | to | unit | ref`. The unit is this plan's id (V0, X0, U0, A1 ... E). The ref is the gate_hash, spec-section sha, commit or PR head it acts on.
- Write rules (protocol section 4): Plan Auditor writes only audit/phase*/. Only Grok Bot writes main and receipts.log. Cloud builders write only their own branch.

## Usage rules
- Parallel builders only where units share no files (see each unit's Area). swipe-ui/src/app.js routing is owned by C1, which stubs every route. Later screen units add only their own files. poller/rate_limits.py is owned by A2a, and A2b imports it.
- Each unit's end batch reports actual agent-minutes vs budget, plus the model used.
- Fleet bots (Research Arbiter, Axiom, Verdict, Jolt) do not count against the cap of 5. Cloud builders do.

## Process rules (all units)
- **Gate:** Plan Auditor gates U0's spec hash once.
  - Each later unit's launch check confirms only that its brief equals its U0 spec section, matched by sha256.
  - Mid-run brief changes are logged only, unless they touch a locked metric, test, seal, bar, budget or iteration count (v1.22g).
- **Verdict:** one end check per phase (Jolt critiques the same screenshots, advisory). It re-runs the tests, scores the bars and checks the screenshot manifest.
  - A phase FAIL names the failing units. Each failing unit's FAIL counter goes up by 1.
  - Builders self-test with the unit's behavior tests and never self-grade the bars.
- **Kill:** a unit is killed at 3 FAILs or 2x budget, with no counter reset. Model promotion follows v1.16 and v1.16b. A killed unit goes to Justin.
- **Cap:** at most 5 agents running at once across all Lassë work, with 1 agent per unit and no spawning. Lingxi schedules. U7r3 has priority on slots until it closes.
- **Receipts:** batched, one line per unit at launch and one per phase at close.
- **Flags:** every new behavior is behind a default-off flag until Verdict CONFIRMs its phase and it is merged under the Merge rule. Turning rec-v3 on by default is always Justin's call. The recommender is named "rec-v3".
- **Sources:** cite only what V0 marks VERIFIED.
- **Licenses:** an UNKNOWN license blocks code reuse and never blocks display.
- **Screenshots (each phase close):**
  - Use real running-app screenshots of every screen the phase touched, in normal, empty and error states, at 390x844 and 1280x800.
  - Recommender phases also need a before/after feed (v1 vs rec-v3) for the same persona and seed.
  - Files go in audit/data/<phase>/screens/, with a manifest.json listing screen, state, viewport and sha256.
  - Toy: if a manifest is missing a touched screen or state, or an image hash doesn't match, it FAILS. A complete manifest with matching hashes PASSES.
- **Unit brief format (U0 must supply all of these for every unit):** inputs; the data shape first; files or area touched; behavior tests; acceptance criteria with a toy case that can fire both ways; budget in agent-minutes; dependencies.

- UserProfile: user_id (local single user), onboarding{topics[], seed_paper_ids[]}, settings{default_agent, exploration_on, feed_size, sources_on[]}.
- SwipeEvent: user_id, paper_id, action in {like, dislike, save, skip, unsave}, ts, feed_id, rank, rec_version.
- Feed: feed_id, user_id, rec_version, seed, items[{paper_id, rank, score, is_explore}].
```

Schedule, verbatim (lines 306 and 318):

```text
  - C1 after B2. C2 after C1. C3, C4 and C5 can start after C2 or A2b.
| C | C1, then C2, then C3, C4 and C5 in parallel; C6 last (all B) | 3 | 315 |
```

## Carry-forwards for C3

- Event semantics: a paper is saved when its newest `save`/`unsave` SwipeEvent for user "local" (in `store.list("swipe_event", ...)` insert order, across every `feed_id`) is a `save`. `like`, `dislike` and `skip` never change `saved`. C2's undo of a save writes an `unsave` in the same feed (`impl/backend/api_feed.py` `post_undo`), so an undone save is not in the library.
- Duplicates: per RULINGS_9 item 5, a crash between C2's put and set_meta can leave a duplicate SwipeEvent on retry. Two saves in a row, or two unsaves in a row, must not change the result. `saved_at` is the ts of the save that set the current saved state: the first save after the newest unsave (or the first save ever, if there was no unsave). Test both cases. Don't dedupe or delete stored events.
- Unsave: `POST /api/v2/library/unsave` writes exactly one SwipeEvent through `store.put("swipe_event", ...)`: action `unsave`, feed_id "library", rank 1, and the rec_version of the save that set the current state. "library" is not a stored Feed; Store checks only that the paper exists for a swipe_event. Write through Store's public API only (RULINGS_9 item 5). Never touch `store.db` or a private Store member, and don't write `event_id:` or `undone:` meta keys; those belong to C2. The brief doesn't say what an unsave of a paper that isn't saved, or isn't known, returns (open question 1 below).
- Routing: C1 owns `app.js` routing. Its route table already maps `#/library` to `./library/index.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `library/index.js` and need no router change; `app.js` and `index.html` are not on your list. "Generate handoff" calls `ctx.navigate("#/handoff/" + encodeURIComponent(paper_id))`. `#/handoff/<paper_id>` belongs to D3. Until D3 lands, `app.js` shows its own "Coming soon" placeholder there, because `./handoff/index.js` doesn't exist. Don't create it.
- "New behavior sits behind a default-off flag": the library screen is reached only through the router, which runs only when `ui_v2` is on. The api_library routes register through `api_v2` like C2's.
- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed.
- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.
- Node test runner: use the glob form, `node --test "tests/v2/c3_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"` so the C1, C2 and C4 tests show green on your head. On C2's head 15b2c3a0, which has the same code as main 4f349f96, that run gave 129 tests, 129 pass; `node tests/run-tests.cjs` gave "36 passed, 0 failed"; and `python3 -m pytest impl/backend` gave "154 passed, 1 skipped" (audit/data/C2/test_output.txt, sha256 0ea2ed486632b83dae74d5a2c61bb0ce36e51d93fce3aee9b50311942f52d5a1, node v22.23.4, Python 3.12.3).
- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1's and C2's live tests start api_v2 from Node.
- pytest loads every `conftest.py` from the rootdir down to the test's directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_library.py`. Run pytest from `mvp/meta-ai-v0/`, and don't add a conftest.py.
- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn't on your list. Use Node built-ins. If you can't, STALL rather than add a dependency. You may import C1's and C2's test helpers read-only; don't edit them.

## Carry-forward from A1 review

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_library` directly as well as through the registry.
- A1's files carry unused imports.

Don't edit any of these:
- A1's files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.
- C1's files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.
- C2's files: `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `impl/swipe-ui/tests/v2/c2_*`, `audit/data/C2/`.
- C4's files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.
- C5's files, which may be in progress on another branch: `impl/swipe-ui/src/settings/*`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `impl/swipe-ui/tests/v2/c5_*`, `audit/data/C5/`.
- D3's route: `impl/swipe-ui/src/handoff/*`. Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*`, `impl/recommender/*` and `impl/poller/*`.

Note any of these that block you in your RESULT.

## Interfaces on main at 4f349f96

- Routes: `impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b) lists `"api_library"` third in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome"). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_library.py` exists, A1 test 6's `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_library`, `api_detail` in that order on your head (with `api_settings` after `api_detail` if C5 merges first). Run `test_api_v2.py` on your head.
- Store (`impl/backend/store/store.py`, sha256 b52402f356d3c3d133f74e5155d7c7abb5710519890cb06186e5c460f0396f01): `put("swipe_event", obj)` validates against the schema, checks the paper exists (`UnknownPaper` otherwise) and appends; `list("swipe_event", **equals)` filters by exact field match in insert order; `get("paper", id)` returns a doc or None; `list("paper")` lists papers. There is no Store method to delete one event.
- C2 (`impl/backend/api_feed.py`, sha256 2a88c6188167970e37a21d9f55f93d8495c5be0fb1eff2a804b868ea5b179de2, git blob 21a918c8f52fe62e5497f2768e0fcfba8ae0082a): `USER_ID` is "local" (from `api_profile`). `POST /api/v2/events` writes one SwipeEvent per new `event_id` (check get_meta, then put, then set_meta `event_id:<id>`); `POST /api/v2/events/undo` marks `undone:<feed_id>:<index>` in meta and, for a save, writes an `unsave` reversal in the same feed. Read these as an interface; don't call or copy C2's private helpers.
- Schemas: `spec/schemas/swipe_event.schema.json` sha256 a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c (required user_id, paper_id, action in like|dislike|save|skip|unsave, ts, feed_id, rank >= 1, rec_version v1|rec-v3; additionalProperties false); `paper.schema.json` sha256 6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0 has `title`, `abstract`, `authors` (array of strings) and `listed_at` (date-time), which your sort and filter use.
- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off.
- Router: `impl/swipe-ui/src/app.js` (sha256 b58a2a8520060cda6f5f1a3fff225ce51e8ea478a1e2fe2340a20da5fde7ef43): `#/library` matches `^#\/library$`; `#/handoff/<id>` matches `^#\/handoff\/(.+)$` and the param is URI-decoded; a route whose module is missing or has no `mount` shows "Coming soon".

## Screens evidence

- Capture real running-app screens. Use C1's `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/C3/`, as C2 did with `audit/data/C2/capture_run.sh` (sha256 e2fa0912adaa80d1658b84046b35cbbe7a5220997016c43730d9f9108becd6d2), which you may read but not edit. Capture the library in normal, empty ("Nothing saved yet" plus Go to feed) and error (500 plus Retry) at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C3/screens/manifest.json`. Seed the normal state from your own fixture under `audit/data/C3/`.
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone (C4's screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C3/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C3/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree. Don't edit anything under `audit/data/U5/`, `audit/data/C1/`, `audit/data/C2/` or `audit/data/C4/`.

## Open carry-forwards that are not yours

- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn't exclude them. That belongs to the unit that wires B2 in, not C3. It doesn't change who is in the library.
- C2 CONFIRM carry: `v2GestureSemanticsTable` in `gestures.js` is a dead export. It's C2's file; don't use it, edit it or remove it.
- The flag-on `feed_for_user` path is untested, and the `rec_v3` fallback in `api_profile.py` must catch only `ModuleNotFoundError` with `e.name == "impl.recommender.rec_v3"` (today it catches any ImportError). Both belong to the unit that wires B2 in. C3 doesn't wire B2 in or touch the seam.
- The A2b CONFIRM and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don't fix them or touch those files.

## Open questions for the gate

These are not ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.

1. Unsave of a paper that isn't saved, or isn't a known paper: the brief gives no status. Default: 404 for both, and write no SwipeEvent.
2. `saved_at` with repeated saves: the brief says "the ts of the save that set the current saved state". Default: the first save after the newest unsave (or the first save ever if there was no unsave), so a duplicate or repeated save doesn't move `saved_at`. The unsave route's rec_version comes from that same save.
3. Rulings coverage: no RULINGS item names C3. RULINGS_8 and RULINGS_9 let C1 and C2 build on the v1 seam with the B2 flag off; C3 doesn't rely on that, because it never calls the feed or the seam. The B2-off and no-B2-material rules above come from this prompt, not from a ruling that names C3.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C3 builder | to=Lingxi | unit=C3 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (4f349f96595ac2c4b042592a09eb778160d8c5aa);
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);
- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_library.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;
- the verbatim output of `node --test "tests/v2/c3_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;
- the toy result (save then unsave leaves the library empty), each brief behavior test by name with its result, and the duplicate-save and re-save `saved_at` cases;
- what the unsave route returns for a paper that isn't saved and for an unknown paper, and how you handled each open question;
- the manifest sha256, and the SHA256SUMS of the screens;
- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.

---

## C3 Saved library
- **Scope:** the library of saved papers: sort, text filter, unsave, and a "Generate handoff" entry.
- **Inputs:** A1 `Store`, `api_v2`; schema swipe_event a5f41aad; C2 event semantics (latest of save/unsave decides `saved`); C1 router (`#/library` imports `./library/index.js`; `#/handoff/<paper_id>` belongs to D3 and shows a placeholder until D3 lands).
- **Data shape (write first):** library item = `{paper, saved_at}`, where `saved_at` is the ts of the save that set the current saved state.
- **Backend (`impl/backend/api_library.py`):** `GET /api/v2/library?sort=saved_at|listed_at&order=asc|desc&q=` returns saved papers; `q` is a case-insensitive substring over title, abstract and authors. `POST /api/v2/library/unsave {paper_id}` writes one SwipeEvent `unsave` (feed_id "library", rank 1, rec_version of the save event).
- **Files (write only these):** `swipe-ui/src/library/*`, `swipe-ui/tests/v2/c3_*.test.mjs`, `impl/backend/api_library.py`, `impl/backend/tests/test_api_library.py`, `audit/data/C3/`.
- **Behavior tests:** a save appears; an unsave removes it; both sorts order correctly; the filter matches title/abstract/author; "Generate handoff" navigates to `#/handoff/<paper_id>`.
- **Acceptance (each fails as stated):**
  - Toy: save then unsave leaves the library empty and PASSES; if the item persists, it FAILS.
  - Screens touched: library in normal, empty ("Nothing saved yet" plus Go to feed) and error (500 plus Retry) at both viewports in `audit/data/C3/screens/manifest.json`. A missing entry or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** C2.
- **Shares files with:** C6 (state hooks in `library/*` after C3 closes). Never parallel with C6.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C3 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

