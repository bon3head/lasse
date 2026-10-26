[LASSE] 2026-10-26 9:24 AM ET | LAUNCH | from=Lingxi | to=C2 builder | unit=C2 | ref=RULINGS_9 fe71d9de @ main ac2bb64b

# Lassë V2 unit C2 launch prompt

Repo: bon3head/lasse. Start from main at ac2bb64b (ac2bb64be3c2f4d59a49b85ca78220731ba14092), which has C1 merged (PR #35 at af9e5c93). Create your own branch, `cursor/v2-c2-feed-swipes`, and open a draft PR into main when you're done. Your task is the brief at the end of this prompt (spec/briefs/C2.md, sha256 0d449399c7fd99d429aa9ec795e2da08752c44003d65c25717f52486a19f7bda, git blob 9618f2d549b7802e3a0e14eb6452a3b63a84ef8e). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` paths mean `impl/swipe-ui/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C2's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5), 60 agent-min (PLAN_V2_TRACK 8f1e711e line 203 and the brief), inside Phase C's 315. The unit is killed at 3 FAILs or 120 agent-min (2x budget).

Dependencies: A1 (Store, flags, api_v2) and C1 (router, onboarding, `api_profile.py` with the cold-start seam) are on main. B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off and don't import `impl.recommender.rec_v3`. Don't depend on, import from, copy, or read B2's branch or PR #30, and never create or edit `impl/recommender/rec_v3.py` or its tests. C6 shares `feed.js` and `SwipeDeck.js` with you and is not running; it never runs in parallel with C2.

Write list (the brief's "Files" line, exactly): `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/swipe-ui/tests/v2/c2_*.test.mjs`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `audit/data/C2/`. Nothing else. It covers the plan's area (`swipe-ui/src/SwipeDeck.js, feed.js, gestures.js, backend/api_feed.py`, PLAN_V2_TRACK:205) plus your tests and evidence.

## Binding rulings

These RULINGS files on main bind you. Each item below that names C2 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers SwipeEvent and event_id, the Store meta API, the C1 cold-start seam and the `rec_v3` flag, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 9 RULINGS files were checked; RULINGS_4, RULINGS_5 and RULINGS_7 have no item that does. All nine were verified on main ac2bb64b.

- `audit/phase1/U0_GATE_RULINGS_9.md` sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f (git blob dee88cb5d6b23f0f982cd64b64ac511bc0b65c20)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS_8.md` sha256 9f09a0590c967a6380dfa49ed246f512409ed08964ef6176e1a85105c6cc1bcc (git blob cd9b91474cfcfc77810aa76e15ac356f308828bd)
- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0c15fe7e6814dbfbf6a240666b16161a7)

### `audit/phase1/U0_GATE_RULINGS_9.md` (fe71d9de), items 1, 2, 3, 4, 5, 6, 7, 8

```text
1. RULINGS_8 items 1, 3 and 4 extend to C2. C2 builds and is scored with the B2 flag off. It gets its feed only by calling C1's seam `cold_start_feed` in impl/backend/api_profile.py, which it does not copy or edit. It must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*); doing so makes C2 VOID. C2's plan bars stay as written (PLAN_V2_TRACK:207-208). Its budget stays 60 agent-min inside Phase C's 315.
2. `?seed=<int>`: IN for parsing only. A value that isn't an integer gives 400. v1 is deterministic, so the stored Feed keeps the seam's seed (0). Writing the requested seed into a Feed it did not shape is a defect. The test that a seed changes the feed is DEFERRED to the unit that wires B2 in.
3. `exploration_on`: DEFERRED, both halves, to the unit that wires B2 in. v1 makes no explore items, and C2 must not create or set `is_explore` itself. The explore label is still IN, tested with a client fixture card that has `is_explore` true. Toy: the fixture shows the label "Exploring outside your usual topics" and PASSES. A fixture without the label FAILS.
4. `sources_on`: IN. This is C2's own logic in api_feed.py, and the brief requires it. C2 drops seam items whose paper has no source in `settings.sources_on` (github counts when `repo_ids` is non-empty). It then renumbers ranks 1..k in the seam's order. It never adds, reorders or re-scores an item, and never changes `is_explore`. The stored `feed_id` is recomputed over the stored body with the seam's formula (`cold-<user>-<sha256(canonical_json(body))[:12]>`). `feed_size` takes effect as at most `feed_size` items, exactly `feed_size` when every source is on and enough papers are eligible.
   - Toy: with sources_on ["arxiv"], a paper that has only an hf source and empty repo_ids is absent, which PASSES. If it is present, it FAILS. With sources_on ["github"], a paper with non-empty repo_ids is present, which PASSES.
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
6. Gestures: keep the v1 `GESTURE_ACTION_MAP` frozen as it is (left=dismiss). v2 code maps `dismiss` to `dislike`. Skip and undo go on buttons and keys. The pure mapping test must show each input gives exactly one POST.
7. Router: C2 does not edit app.js. feed.js adds `mount` and keeps its v1 `Feed` export.
8. Every DEFERRED test is named in C2's RESULT as not runnable on main 77045d8b under this ruling. A deferred test is not a STALL.
```

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), item 2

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

### `audit/phase1/U0_GATE_RULINGS_8.md` (9f09a059), items 1, 3, 4, 6

RULINGS_8 rules on C1, not C2. These items are quoted because they define the cold-start seam in `api_profile.py` and the `rec_v3` fallback, which you call.

```text
1. C1 may build and be scored with the B2 flag off, against the v1 cold start `cold_start_rank` in mvp/meta-ai-v0/impl/recommender/recommender.py (blob 67168b6f at a322b3e). Source: PLAN_V2_TRACK:197 ("B2 or v1 cold start") and :202 ("falls back to v1 when the flag is off"). Line 306 ("C1 after B2") is schedule order, not a metric, test, seal, bar, budget or iteration count, so this is log-only under v1.22g.
3. C1 calls cold start only through one function at a seam in backend/api_profile.py. With the flag off it calls v1 `cold_start_rank`; with the flag on, if rec_v3 can't be imported, it falls back to v1. C1 must not create or edit recommender/rec_v3.py or its tests (B2's area, PLAN_V2_TRACK:171).
4. C1 must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*). Doing so makes C1 VOID.
6. This does not decide B2. Justin's close-or-fresh-run choice is still open. If B2 later ships, wiring it in is that unit's job, not C1's re-gate.
```

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), item 5

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
```

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), items 1, 2, 3, 5

You add `api_feed`, so A1 test 6's `expected` grows to include it (the P2 pattern).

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

C2 section, lines 203-209, verbatim:

```text
### C2 Feed and swipes (60 agent-min)
- **Inputs:** A1 Feed/SwipeEvent, C1.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/SwipeDeck.js, feed.js, gestures.js, backend/api_feed.py.
- **Behavior:** reuse SwipeDeck; like, dislike, save and skip; undo the last action; each action writes a SwipeEvent; the exploration card is labeled.
- **Tests:** each gesture or button writes exactly 1 event; undo writes unsave or a reversal.
- **Toy:** a like writes 1 event and PASSES. A double-fire writes 2 events and FAILS.
- **Deps:** A1, C1.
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

## B2 is not on main: what that means for your brief

The brief's Inputs and `GET /api/v2/feed` name B2 `feed_for_user`, which is not on main. RULINGS_9 covers C2 building on the v1 seam:

- Get the feed from the C1 seam, `cold_start_feed(store, profile, now=None)` in `impl/backend/api_profile.py`. Call it; don't copy or edit it. With `rec_v3` off it returns an unstored Feed doc: `rec_version` "v1", `seed` 0, `feed_size` items (seeds excluded), every `is_explore` false, and `feed_id` `cold-<user>-<12 hex>`, which is the same for the same inputs. Follow RULINGS_9 items 2-4 and 8, verbatim:

```text
2. `?seed=<int>`: IN for parsing only. A value that isn't an integer gives 400. v1 is deterministic, so the stored Feed keeps the seam's seed (0). Writing the requested seed into a Feed it did not shape is a defect. The test that a seed changes the feed is DEFERRED to the unit that wires B2 in.
3. `exploration_on`: DEFERRED, both halves, to the unit that wires B2 in. v1 makes no explore items, and C2 must not create or set `is_explore` itself. The explore label is still IN, tested with a client fixture card that has `is_explore` true. Toy: the fixture shows the label "Exploring outside your usual topics" and PASSES. A fixture without the label FAILS.
4. `sources_on`: IN. This is C2's own logic in api_feed.py, and the brief requires it. C2 drops seam items whose paper has no source in `settings.sources_on` (github counts when `repo_ids` is non-empty). It then renumbers ranks 1..k in the seam's order. It never adds, reorders or re-scores an item, and never changes `is_explore`. The stored `feed_id` is recomputed over the stored body with the seam's formula (`cold-<user>-<sha256(canonical_json(body))[:12]>`). `feed_size` takes effect as at most `feed_size` items, exactly `feed_size` when every source is on and enough papers are eligible.
   - Toy: with sources_on ["arxiv"], a paper that has only an hf source and empty repo_ids is absent, which PASSES. If it is present, it FAILS. With sources_on ["github"], a paper with non-empty repo_ids is present, which PASSES.
8. Every DEFERRED test is named in C2's RESULT as not runnable on main 77045d8b under this ruling. A deferred test is not a STALL.
```

- Deferred tests are named in your RESULT; they are not STALLs. The seam's flag-on path (`feed_for_user`) is untested and belongs to whichever unit wires B2 in (C1 GATE-PASS and CONFIRM notes, receipts lines 378-379). That is not C2.

## Carry-forwards for C2

- Routing: C1 owns `app.js` routing. Its route table already maps `#/feed` to `./feed.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `mount` to `feed.js` and need no router change. `app.js` and `index.html` are not on your list. Tapping a card goes through `ctx.navigate("#/detail/<id>")`.
- v1 must keep working: v1 `app.js` imports `{ Feed }` from `feed.js`, `{ SwipeDeck }` from `SwipeDeck.js` and `getActionForDirection` from `gestures.js`, so keep those exports. The v1 suite pins `GESTURE_ACTION_MAP` (right=like, left=dismiss, up=save, down=null, frozen). Keep it, and map v1 `dismiss` to the v2 `dislike` action in your own v2 code. Add skip and undo as buttons and keys. `node tests/run-tests.cjs` must stay at 36 passed.
- Atomic writes: C1's profile and feed writes in `post_profile` are two separate commits, so they aren't atomic (not yours to fix). Use RULINGS_9 item 5 instead, verbatim:

```text
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
```
- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.
- Node test runner: use the glob form, `node --test "tests/v2/c2_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument (C1's test_output.txt). Also run `node --test "tests/v2/*.test.mjs"` so the C1 and C4 tests show green on your head.
- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1's live tests start api_v2 from Node.
- pytest loads every `conftest.py` from the rootdir down to the test's directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_feed.py`. Run pytest from `mvp/meta-ai-v0/`, and don't add a conftest.py.
- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn't on your list. Use Node built-ins. If you can't, STALL rather than add a dependency.

## Carry-forward from A1 review

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_feed` directly as well as through the registry.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string: write canonical_json(v).decode("utf-8"), parse get_meta's result with json.loads, and None means unset. Passing an int, a dict or bytes is a defect (RULINGS_3 item 1).

Don't edit any of these:
- A1's files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.
- C1's files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.
- C4's files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.
- Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*` and `impl/recommender/*`.

Note any of these that block you in your RESULT.

## Interfaces on main at ac2bb64b

- Routes: `impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b) lists `"api_feed"` second in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", ...). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_feed.py` exists, A1 test 6's `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_detail` in that order. Run `test_api_v2.py` on your head.
- Store (`impl/backend/store/store.py`, sha256 b52402f356d3c3d133f74e5155d7c7abb5710519890cb06186e5c460f0396f01): `put("swipe_event", obj)` validates and appends; `list("swipe_event", **equals)` filters by exact field match in insert order; `get("feed", feed_id)` and `get("user_profile", "local")` return a doc or None; `put("feed", obj)` upserts by `feed_id` and checks every paper exists; `swipe_event_count()`; `set_meta`/`get_meta` as above.
- Schemas: `spec/schemas/swipe_event.schema.json` sha256 a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c (required user_id, paper_id, action in like|dislike|save|skip|unsave, ts, feed_id, rank >= 1, rec_version v1|rec-v3; additionalProperties false, so no event_id); `feed.schema.json` sha256 e04c6df5c29af22659e765ff07d5a745a7376d3383bcfbb93103da88c3b1156b; `user_profile.schema.json` sha256 150991666d450962b82121a4aa4f0ec7404a9e885f56cee65271751740f258b6 (settings.feed_size 1-50, exploration_on, sources_on in arxiv|hf|openalex|s2|github); `paper.schema.json` has `sources` {arxiv, hf, openalex, s2} and `repo_ids`.
- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off. The v2 feed screen is reached only through the router behind `ui_v2`.
- License chip: `impl/license_gate` exports `resolve_license` and `summarize_for_card`; use the brief's call form. License state never hides a card.
- Existing UI: `SwipeDeck.js` (sha256 b323be4d5ff16ab6fd3632ac127d6efcd8c25b336d0ae03a8ef061783f20e921) exports `class SwipeDeck`; `gestures.js` (sha256 59257ba747e4d53e9ada92ad73a2e8288a373fd4588a133e44b2e2dc81ab271c) exports `GESTURE_ACTION_MAP`, `SWIPE_THRESHOLD_PX`, `getActionForDirection`, `classifyGesture`, `dragRotation`, `gestureSemanticsTable`; `feed.js` (blob 4a0f653e) exports v1 `class Feed` and no `mount`.

## Screens evidence

- Capture real running-app screens with C1's `impl/swipe-ui/qa/capture.mjs` (headless Chrome over CDP, read-only for later units; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`). Capture feed normal, empty and error at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C2/screens/manifest.json`.
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone (C4's screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C2/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C2/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree. Don't edit anything under `audit/data/U5/`, `audit/data/C1/` or `audit/data/C4/`.

## Open carry-forwards that are not yours

- The A2b CONFIRM (receipts line 299) and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don't fix them or touch those files.
- Verdict's C1 CONFIRM carry (receipts line 379): flag-on `feed_for_user` is untested and belongs to the B2-wiring unit. Leave it alone.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C2 builder | to=Lingxi | unit=C2 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (ac2bb64be3c2f4d59a49b85ca78220731ba14092);
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs included);
- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_feed.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;
- the verbatim output of `node --test "tests/v2/c2_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;
- the results of the toy (1 like gives 1 event; a double-fire gives 2 events and must FAIL), the duplicate event_id, undo (save then undo leaves it unsaved), and the block-repo card;
- every brief test DEFERRED under RULINGS_9, named;
- the manifest sha256, and the SHA256SUMS of the screens;
- agent-minutes used against the 60-minute budget, in the form "about N of 60 agent-min", and your model.

---

## C2 Feed and swipes
- **Scope:** the v2 feed screen reusing SwipeDeck: like, dislike, save and skip, undo of the last action, one SwipeEvent per action, a labeled exploration card, and the feed API.
- **Inputs:** A1 `Store`, `flags`, `api_v2`; schemas feed e04c6df5, swipe_event a5f41aad, user_profile 15099166; B2 `feed_for_user`; C1 router contract (`#/feed` imports `./feed.js` and calls `mount(rootEl, ctx)`); `impl/license_gate` (card summary = `summarize_for_card(resolve_license({"full_name": repo.id, "license": None if repo.spdx is None else {"spdx_id": repo.spdx, "key": repo.spdx.lower(), "name": repo.spdx}}))`); existing `SwipeDeck.js`, `feed.js`, `gestures.js`.
- **Data shape (write first):** card = `{paper, rank, score, is_explore, repo: null | {id, url, license: summarize_for_card(...)}}`. SwipeEvent per schema; the client sends `event_id` (uuid) for idempotency.
- **Backend (`impl/backend/api_feed.py`):**
  - `GET /api/v2/feed?seed=<int>` builds a Feed via `feed_for_user` with `settings.feed_size` and `settings.exploration_on`, keeping only papers with at least one source in `settings.sources_on` (github counts when `repo_ids` is non-empty). It stores the Feed and returns `{feed, cards}`. License state never hides a card.
  - `POST /api/v2/events {event_id, paper_id, action, feed_id, rank}` writes exactly one SwipeEvent (rec_version from the feed); a repeated event_id returns 200 and writes nothing.
  - `POST /api/v2/events/undo {feed_id}` reverses the user's last event in that feed: save gives unsave; like or dislike gives skip (which clears the like-state); undoing a skip writes nothing. The card returns to the front of the deck.
- **UI:** buttons and gestures for like, dislike, save, skip and undo, plus keyboard (reuse `gestures.js`/`accessibility.js`). Explore cards carry the label "Exploring outside your usual topics". The license chip shows. Tapping a card goes to `#/detail/<id>`.
- **Files (write only these):** `swipe-ui/src/SwipeDeck.js`, `swipe-ui/src/feed.js`, `swipe-ui/src/gestures.js`, `swipe-ui/tests/v2/c2_*.test.mjs`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `audit/data/C2/`.
- **Behavior tests:** each gesture and button maps to exactly one POST (pure mapping, `node --test`); backend: one row per event, a duplicate event_id gives no new row, undo writes the right reversal, `feed_size` and `exploration_on` take effect, and a `block` repo paper still appears. The v1 suite `node swipe-ui/tests/run-tests.cjs` stays green.
- **Acceptance (each fails as stated):**
  - Toy: a like writes 1 event and PASSES; a double-fire that writes 2 events FAILS.
  - Undo: save then undo leaves the paper unsaved (latest save/unsave is unsave). Saved FAILS.
  - Screens touched: feed in normal, empty (no candidates: "No more papers right now" plus Refresh and Settings) and error (500: message plus Retry) at both viewports in `audit/data/C2/screens/manifest.json`. A missing entry or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, C1.
- **Shares files with:** C6 (state hooks in `feed.js`/`SwipeDeck.js` after C2 closes). Never parallel with C6.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C2 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

