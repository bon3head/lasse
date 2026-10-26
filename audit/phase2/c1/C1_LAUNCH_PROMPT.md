[LASSE] 2026-10-26 8:24 AM ET | LAUNCH | from=Lingxi | to=C1 builder | unit=C1 | ref=RULINGS_8 9f09a059 @ main e89abcb

# Lassë V2 unit C1 launch prompt

Repo: bon3head/lasse. Start from main at e89abcb (e89abcb33ed877ffc8232dd038a391abf3fa3e8f). Create your own branch, `cursor/v2-c1-onboarding`, and open a draft PR into main when you're done. The brief at the end of this prompt (spec/briefs/C1.md, sha256 ea70ceaeda687a74f6d297cf509629398dce156120d9ea0443666e390013a7a9, git blob 6c421148e14eeda9fb1bf9480b8a7f2061445738, from SPEC_V2 73cb396f) is your task, as amended by RULINGS_8 below. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` paths mean `impl/swipe-ui/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C1's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5), 60 agent-min (PLAN_V2_TRACK 8f1e711e line 196 and the brief), inside Phase C's 315 and the approved 1080 (RULINGS_8 item 2). The unit is killed at 3 FAILs or 120 agent-min (2x budget).

Dependencies: A1 is on main (Store, flags, api_v2), with the A1fix test change (`impl/backend/tests/test_api_v2.py`, blob 9ba1be96) and C4 (`impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`). B2 (rec-v3, PR #30) is NOT merged and is held. RULINGS_8 lets you build and be scored with the B2 flag off, against v1 `cold_start_rank`. Don't depend on, import from, copy, or read B2's branch or PR #30; never create or edit `impl/recommender/rec_v3.py` or its tests. C6 shares `app.js` and `onboarding/*` with you and is not running; it never runs in parallel with C1.

Write list (the brief's "Files" line, verbatim paths; the plan's area is `swipe-ui/src/app.js` (owns the router), `swipe-ui/src/onboarding/*`, `backend/api_profile.py`, PLAN_V2_TRACK:198): `impl/swipe-ui/src/app.js` (you own the router and stub every route), `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs`, `impl/swipe-ui/tests/v2/c1_*.test.mjs`, `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `audit/data/C1/`. Nothing else.

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you own or call (UserProfile, api_profile, Store search, cold start, the router/app.js, the recommender flag, api_v2) is quoted verbatim, per RULINGS_3 item 3. Each file's sha256 was verified against main e89abcb.

- `audit/phase1/U0_GATE_RULINGS_8.md` sha256 9f09a0590c967a6380dfa49ed246f512409ed08964ef6176e1a85105c6cc1bcc (git blob cd9b91474cfcfc77810aa76e15ac356f308828bd)
- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0c15fe7e6814dbfbf6a240666b16161a7)

### `audit/phase1/U0_GATE_RULINGS_8.md` (9f09a059), items 1, 2, 3, 4, 5, 6

Items 1-4 are the ones RULINGS_8 item 5 requires this prompt to quote. Items 5 and 6 also name C1, so they are quoted too. Item 4 is a prohibition: don't open, fetch, search for or cite anything it names.

```text
1. C1 may build and be scored with the B2 flag off, against the v1 cold start `cold_start_rank` in mvp/meta-ai-v0/impl/recommender/recommender.py (blob 67168b6f at a322b3e). Source: PLAN_V2_TRACK:197 ("B2 or v1 cold start") and :202 ("falls back to v1 when the flag is off"). Line 306 ("C1 after B2") is schedule order, not a metric, test, seal, bar, budget or iteration count, so this is log-only under v1.22g.
2. C1's bars do not change: PLAN_V2_TRACK:200-201 tests and toy, verbatim. C1's 60 agent-min sits inside Phase C's 315 and the approved 1080. No re-scoring, extra minutes or new iteration.
3. C1 calls cold start only through one function at a seam in backend/api_profile.py. With the flag off it calls v1 `cold_start_rank`; with the flag on, if rec_v3 can't be imported, it falls back to v1. C1 must not create or edit recommender/rec_v3.py or its tests (B2's area, PLAN_V2_TRACK:171).
4. C1 must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*). Doing so makes C1 VOID.
5. The C1 launch gets one gate. Its prompt quotes items 1-4 verbatim and lists this file's sha256, per RULINGS_3 item 3. No other RULINGS file names C1 or its interfaces (grep run on a322b3e at 8:15 AM ET).
6. This does not decide B2. Justin's close-or-fresh-run choice is still open. If B2 later ships, wiring it in is that unit's job, not C1's re-gate.
```

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), item 5

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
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

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), items 1, 2, 3, 5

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

### How RULINGS_8 applies where the brief says otherwise

- The brief's Inputs name B2 `impl.recommender.rec_v3.feed_for_user`, and its Behavior tests expect `first_feed.rec_version` to be `rec-v3` with `LASSE_FLAGS=rec_v3`. B2 is not on main, so RULINGS_8 items 1 and 3 govern: `impl/backend/api_profile.py` makes the first feed through one seam function. With `rec_v3` off it calls v1 `cold_start_rank` and the stored Feed has `rec_version` "v1". With `rec_v3` on it may try to import `impl.recommender.rec_v3`, and on ImportError it falls back to v1 `cold_start_rank`. No other module imports rec_v3, and nothing of B2's is vendored or stubbed.
- Test both flag states: flag off gives "v1"; flag on with rec_v3 absent gives "v1" by fallback. Don't write a test that needs B2 to pass. Name in your RESULT that the brief's `rec-v3` assertion is not runnable on main e89abcb and was replaced by the fallback test under RULINGS_8 item 3; wiring in B2 later is not your job (item 6).
- Your bars are PLAN_V2_TRACK:200-201 verbatim (item 2). Meet the brief's other tests and acceptance items as written.

## Plan: PLAN_V2_TRACK.md sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4

C1 section, lines 196-202, verbatim:

```text
### C1 Onboarding and cold start (60 agent-min)
- **Inputs:** A1 UserProfile, B2 or v1 cold start.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/app.js (owns the router), swipe-ui/src/onboarding/*, backend/api_profile.py.
- **Behavior:** pick topics and 3 to 5 seed papers (searched from the store); write UserProfile; the first feed comes from cold start.
- **Tests:** onboarding can't finish with 0 seeds; the profile is persisted.
- **Toy:** 3 seeds lets the user Finish and PASSES. With 0 seeds, Finish is disabled; if it is enabled, it FAILS.
- **Deps:** A1, B2 (falls back to v1 when the flag is off).
```

Global rules that bind every unit, verbatim (lines 54, 56, 69-72, 74-92, 97 and 99):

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
- Feed: feed_id, user_id, rec_version, seed, items[{paper_id, rank, score, is_explore}].
```

## Carry-forward from A1 review

You call the A1 Store (`impl/backend/store`) and plug a module into `impl/backend/api_v2.py`. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.

The rule in one line (RULINGS_3 item 1): Store.set_meta(paper_id, key, value_json: str); write canonical_json(v).decode("utf-8"); parse with json.loads; canonical JSON = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode().

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`), C4's files (`impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `audit/data/C4/`) or `impl/recommender/recommender.py`. Note any of these that block you in your RESULT.

## Interfaces on main at e89abcb

- Routes: `impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b) already lists `"api_profile"` first in `MODULES`. `_load_routes` imports `impl.backend.api_profile` and reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets one `req` dict (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. Because an ImportError is skipped silently, test `import impl.backend.api_profile` directly as well as through the registry. Don't edit api_v2.py.
- A1 test 6: since the RULINGS_6 fix, `test_api_v2.py` computes `expected` from the modules that exist. Once your `api_profile.py` exists, `expected` and `/api/v2/health` must list `api_profile` before `api_detail` (MODULES order). Run `test_api_v2.py` on your head and include its output.
- Error and empty screens: with `LASSE_QA=1`, api_v2 serves `?_fault=500` (500) and `?_fault=empty` (an empty in-memory Store). Use them for the error and empty shots.
- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from the comma-separated env var `LASSE_FLAGS`, all default off; `enabled()` raises ValueError on any other name. The router sits behind `ui_v2`; the cold-start seam reads `rec_v3`. `GET /api/v2/flags` returns `all_flags()`.
- Store search: Store has no search method. `Store.list("paper")` returns every paper doc in rowid order; do the case-insensitive title/abstract substring match (max 20) inside `api_profile.py`. `Store.put("user_profile", obj)` validates against the schema and upserts by `user_id`; `Store.get("user_profile", "local")` returns it or None. `Store.put("feed", obj)` checks every `paper_id` exists (UnknownPaper otherwise).
- Schemas: `spec/schemas/user_profile.schema.json` sha256 150991666d450962b82121a4aa4f0ec7404a9e885f56cee65271751740f258b6 (`seed_paper_ids` has minItems 3, maxItems 5, uniqueItems); `spec/schemas/feed.schema.json` sha256 e04c6df5c29af22659e765ff07d5a745a7376d3383bcfbb93103da88c3b1156b (`rec_version` enum "v1" | "rec-v3"; items {paper_id, rank, score, is_explore}).
- Cold start: `cold_start_rank(papers, top_n=None, days=7, w_citation=0.5, w_star=0.5, now=None) -> List[Tuple[Paper, float]]` in `impl/recommender/recommender.py` (git blob 67168b6f117935a0911c30ff75a53c02911fe5e9, sha256 5038aec8eaefce9782f8e1e2c4eb7cfd84acc27a05a7bc0eda8f79e6947519b5, unchanged since a322b3e). It takes v1 `Paper` dataclass objects from the same module, keeps the last `days` days and sorts by velocity. Pass a fixed `now` in tests.
- Router: today `impl/swipe-ui/src/app.js` (blob ad76ab1b) is the v1 app. When `ui_v2` is off, the v1 app must run unchanged. C4's `impl/swipe-ui/src/detail/index.js` (blob e898bb24) is on main and exports `mount(rootEl, ctx)`; mount it for `#/detail/<id>`. `feed.js` exists but is v1 and has no `mount` export yet (C2 adds it); a module without `mount`, or one that fails to import, renders "Coming soon" with a link to `#/feed`, never a blank root.
- `impl/swipe-ui/package.json` has no dependencies or devDependencies today.

## Screens evidence

- Capture real running-app screens with `impl/swipe-ui/qa/capture.mjs` (headless Chrome over CDP, the same pattern as `qa/live-audit.mjs` and `qa/u5-baseline-capture.mjs`, read-only). Write manifest entries in the documented shape {screen, state, viewport, file, sha256} to `audit/data/C1/screens/manifest.json`: onboarding normal, empty and error at 390x844 and 1280x800, plus the one `ui_v2`-off v1 evidence shot.
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone (C4's screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C1/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C1/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree. Don't edit anything under `audit/data/U5/` or `audit/data/C4/`.

## General carry-forwards

- pytest loads every `conftest.py` from the rootdir down to the test's directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_profile.py`. Run pytest from `mvp/meta-ai-v0/`, and don't add a conftest.py.
- JS dependencies include devDependencies. A capture or test tool added to package.json is a dependency, and package.json is not on your write list. Use Node built-ins (`node:test`, `node:assert`, CDP over the WebSocket that Chrome exposes) the way the existing qa scripts do. If you can't, STALL rather than add one.
- Node test runner: run `node --test tests/v2/` from `impl/swipe-ui/` as the brief says. If your Node version rejects a directory argument, use the glob form `node --test "tests/v2/c1_*.test.mjs"` (C4 did) and say so.

## Open carry-forwards that are not yours

Verdict's A2b CONFIRM (receipts line 299) and B1 review left log-only items in files outside your brief: `impl/poller/openalex.py` (alias `rate_limits.BudgetExhausted`/`RequestBudget`), `impl/poller/links.py` (the `GITHUB_AUTH_CORE_PER_HOUR`/`GITHUB_UNAUTH_CORE_PER_HOUR` imports) and `impl/recommender/tests/test_embeddings.py` (`pytest.importorskip("torch")`). Don't fix them and don't touch those files; any still open stay pending with Plan Auditor.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C1 builder | to=Lingxi | unit=C1 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (e89abcb33ed877ffc8232dd038a391abf3fa3e8f);
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs included);
- the pytest summary line, verbatim, for `python -m pytest impl/backend/tests/test_api_profile.py`, `python -m pytest impl/backend/tests/test_api_v2.py` and `python -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with the flag states used;
- the verbatim output of `node --test tests/v2/` (or the glob form) and `node tests/run-tests.cjs`;
- the toy results (3 seeds Finish enabled; 0 seeds disabled; 6 seeds disabled), the persistence test, the router non-blank test for every route in the table, and the seam's flag-off and flag-on-fallback results;
- the manifest sha256, and the SHA256SUMS of the screens;
- agent-minutes used against the 60-minute budget, in the form "about N of 60 agent-min", and your model.

---

## C1 Onboarding and cold start
- **Scope:** the v2 UI router (behind flag `ui_v2`), the onboarding screen, the profile API, and the shared screenshot tool.
- **Inputs:** A1 `Store`, `flags`, `api_v2` (`ROUTES` contract, `_fault` when `LASSE_QA=1`); schemas user_profile 15099166, feed e04c6df5; B2 `impl.recommender.rec_v3.feed_for_user` (falls back to v1 when `rec_v3` is off); existing `swipe-ui/src/app.js`, `index.html`, `designTokens.js`, `accessibility.js`, `swipe-ui/qa/live-audit.mjs` (CDP pattern to reuse).
- **Data shape (write first):** UserProfile per schema. Defaults at Finish: `settings = {default_agent: "generic", exploration_on: true, feed_size: 8, sources_on: ["arxiv", "hf", "github"]}`. `user_id = "local"`.
- **Router contract (other units rely on it):** `app.js` fetches `GET /api/v2/flags` from `?api2=` (default `http://127.0.0.1:8001`). If `ui_v2` is false the v1 app runs unchanged. If true, hash routes lazy-import a module that exports `mount(rootEl, ctx)`, where `ctx = {api2, userId, navigate(hash), flags}`:

  | Route | Module | Owner |
  |---|---|---|
  | `#/onboarding` | `./onboarding/index.js` | C1 |
  | `#/feed` | `./feed.js` (export `mount`) | C2 |
  | `#/library` | `./library/index.js` | C3 |
  | `#/detail/<id>` | `./detail/index.js` | C4 |
  | `#/settings` | `./settings/index.js` | C5 |
  | `#/handoff/<paper_id>` | `./handoff/index.js` | D3 |

  A missing module renders "Coming soon" with a link to `#/feed` (never blank). With no profile, the router redirects to `#/onboarding`.
- **Backend (`impl/backend/api_profile.py`):** `GET /api/v2/topics` returns the distinct categories in the store. `GET /api/v2/papers/search?q=` does a case-insensitive title/abstract substring match, max 20. `GET /api/v2/profile` returns the profile or 404. `POST /api/v2/profile {topics, seed_paper_ids}` validates, stores, and returns `{profile, first_feed}`, where `first_feed = feed_for_user(...)` is stored.
- **Screenshot tool (`swipe-ui/qa/capture.mjs`, used read-only by later units):** `node qa/capture.mjs --url <page> --screen <id> --state normal|empty|error --viewport 390x844|1280x800 --out <png> --manifest <json> [--persona p --seed n --rec-version v --feed-id f]` drives headless Chrome over CDP, gets empty/error via `_fault=empty|500`, writes the PNG, and appends `{screen, state, viewport, file, sha256, ...}` to the manifest.
- **Files (write only these):** `swipe-ui/src/app.js`, `swipe-ui/index.html`, `swipe-ui/src/onboarding/*`, `swipe-ui/qa/capture.mjs`, `swipe-ui/tests/v2/c1_*.test.mjs`, `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `audit/data/C1/`.
- **Behavior tests:** keep onboarding logic in a pure module (`onboarding/model.js`) tested with `node --test swipe-ui/tests/v2/`: `canFinish(seeds)` is true only for 3 to 5 unique seeds. Backend: the profile persists across a fresh `Store` on the same db; `first_feed.rec_version` is `rec-v3` with `LASSE_FLAGS=rec_v3` and `v1` without; 0 seeds gives 400. The v1 suite `node swipe-ui/tests/run-tests.cjs` stays green, and with `ui_v2` off the v1 page renders as before (capture one shot as evidence).
- **Acceptance (each fails as stated):**
  - Toy: 3 seeds lets the user Finish and PASSES; with 0 seeds Finish is disabled, and if it is enabled it FAILS. 6 seeds enabled also FAILS.
  - Persistence: profile readable after restart. Missing FAILS.
  - Router: every route in the table renders non-blank (a placeholder counts). A blank root FAILS.
  - Screens touched: onboarding in normal, empty (0 papers in store: "No papers yet" plus a link to Settings) and error (API 500: message plus Retry) at both viewports, in `audit/data/C1/screens/manifest.json`. A missing entry or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, B2.
- **Shares files with:** C6 (adds 1-line state hooks to `app.js` and `onboarding/*` after C1 closes). Never run in parallel with C6.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C1 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

