[LASSE] 2026-10-26 10:19 AM ET | LAUNCH | from=Lingxi | to=C5 builder | unit=C5 | ref=RULINGS_10 8b5f72c2 @ main aade7dbc

# Lassë V2 unit C5 launch prompt

Repo: bon3head/lasse. Start from main at aade7dbc (aade7dbc8abe87dc9842be97a7b19632242fe936), which has C1 (PR #35) and C2 (PR #36 at 15b2c3a0) merged, plus RULINGS_10 (commit 89a4cc30). Create your own branch, `cursor/v2-c5-settings`, and open a draft PR into main when you're done. Your task is the brief at the end of this prompt (spec/briefs/C5.md, sha256 cbfcee1c9b0587cf2ab6e1568062a3c5545852e146c219c44b67a69ba9ba4134, git blob 015ed44d2ec49b3b98e454084482f87a50e0ed26). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` paths mean `impl/swipe-ui/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C5's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5), 45 agent-min (PLAN_V2_TRACK 8f1e711e line 224 and the brief), inside Phase C's 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).

Dependencies: A1 (Store with `delete_user`, flags, api_v2) and C2 (`GET /api/v2/feed`) are merged on main, and so is C1 (router, onboarding, `api_profile.py` with the cold-start seam). C2's feed comes from C1's seam on v1, because B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off. Don't import `impl.recommender.rec_v3`, and don't depend on, import from, copy, or read B2's branch or PR #30. Never create or edit `impl/recommender/rec_v3.py` or its tests. Don't read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don't run any seal. C3 may run at the same time as you; its write list shares no file with yours. C6 shares `settings/*` with you and never runs in parallel with C5.

Write list (the brief's "Files" line, exactly): `impl/swipe-ui/src/settings/*`, `impl/swipe-ui/tests/v2/c5_*.test.mjs`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `audit/data/C5/`. Nothing else. It covers the plan's area (`swipe-ui/src/settings/*, backend/api_settings.py`, PLAN_V2_TRACK:226) plus your tests and evidence.

## Binding rulings

These RULINGS files on main bind you. Each item below that names C5 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers the C2 feed you read settings through (and the C1 cold-start seam and `rec_v3` flag behind it), SwipeEvent and the Store meta API, Store's public API, the router, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 10 RULINGS files were checked on main aade7dbc. Only RULINGS_10 names C5. RULINGS_4, RULINGS_5 and RULINGS_7 have no item that touches your interfaces.

- `audit/phase1/U0_GATE_RULINGS_10.md` sha256 8b5f72c276b0a9f2f374a0fb3e806d70c21858676753a1c9d637264bea21f8ba (git blob d58074fc842ad9f49ed8aeeb0b7e9cf8e085c32c)
- `audit/phase1/U0_GATE_RULINGS_9.md` sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f (git blob dee88cb5d6b23f0f982cd64b64ac511bc0b65c20)
- `audit/phase1/U0_GATE_RULINGS_8.md` sha256 9f09a0590c967a6380dfa49ed246f512409ed08964ef6176e1a85105c6cc1bcc (git blob cd9b91474cfcfc77810aa76e15ac356f308828bd)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0c15fe7e6814dbfbf6a240666b16161a7)

### `audit/phase1/U0_GATE_RULINGS_10.md` (8b5f72c2), items 1, 2, 3, 4, 5

RULINGS_10 rules on C5. It extends RULINGS_8's and RULINGS_9's B2-off build to you, DEFERS your two exploration checks, keeps the persistence half IN, and names the meta rows that delete leaves.

```text
1. RULINGS_8 items 1, 3 and 4 and RULINGS_9 item 1 extend to C5. C5 builds and is scored with the B2 flag off, on C2's feed from the v1 seam, and must not read any B2 hold-out or seal material, which would make it VOID.
2. Two checks are DEFERRED to the unit that wires B2 in: C5's exploration toy (PLAN_V2_TRACK:229) and its brief test "`exploration_on: false` gives 0 explore". v1 makes no explore items, so on v1 neither check can fail, and a check that can't fail scores nothing (the toy rule). C5 reports both as "DEFERRED under RULINGS_10", never as PASS and never as "vacuous PASS". C5 must not create or set `is_explore`.
3. The persistence half stays IN: after a PUT, and again after a fresh Store, the stored profile has `exploration_on: false`. Toy: the stored value is false, which PASSES. A stored true, or a missing key, FAILS.
4. At Phase C close, Verdict scores C5 on every other bar and records the exploration toy as DEFERRED, not CONFIRMed. If Justin closes B2 as FAIL, so that no rec_v3 will exist, what happens to this toy is his call (ASK-JUSTIN). It is not closed by default.
5. Carry-forward, not C5's to fix: `delete_user` leaves C2's `event_id:` and `undone:` meta rows. Because v1 feed_ids are deterministic, a re-onboarded user can match a stale `undone:` marker. C5 names this in its RESULT. Fixing it needs either an A1 public meta delete or a change to C2's marker key, and either one goes through its own gate.
```

### `audit/phase1/U0_GATE_RULINGS_9.md` (fe71d9de), items 1, 2, 3, 4, 5, 7, 8

RULINGS_9 rules on C2, not C5. These items are quoted because they fix how `GET /api/v2/feed` treats `seed`, `exploration_on`, `sources_on` and `feed_size`, which your "takes effect on the next feed" tests read, plus Store's public-API rule and the router contract. RULINGS_10 item 1 extends RULINGS_9 item 1 to C5.

```text
1. RULINGS_8 items 1, 3 and 4 extend to C2. C2 builds and is scored with the B2 flag off. It gets its feed only by calling C1's seam `cold_start_feed` in impl/backend/api_profile.py, which it does not copy or edit. It must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*); doing so makes C2 VOID. C2's plan bars stay as written (PLAN_V2_TRACK:207-208). Its budget stays 60 agent-min inside Phase C's 315.
2. `?seed=<int>`: IN for parsing only. A value that isn't an integer gives 400. v1 is deterministic, so the stored Feed keeps the seam's seed (0). Writing the requested seed into a Feed it did not shape is a defect. The test that a seed changes the feed is DEFERRED to the unit that wires B2 in.
3. `exploration_on`: DEFERRED, both halves, to the unit that wires B2 in. v1 makes no explore items, and C2 must not create or set `is_explore` itself. The explore label is still IN, tested with a client fixture card that has `is_explore` true. Toy: the fixture shows the label "Exploring outside your usual topics" and PASSES. A fixture without the label FAILS.
4. `sources_on`: IN. This is C2's own logic in api_feed.py, and the brief requires it. C2 drops seam items whose paper has no source in `settings.sources_on` (github counts when `repo_ids` is non-empty). It then renumbers ranks 1..k in the seam's order. It never adds, reorders or re-scores an item, and never changes `is_explore`. The stored `feed_id` is recomputed over the stored body with the seam's formula (`cold-<user>-<sha256(canonical_json(body))[:12]>`). `feed_size` takes effect as at most `feed_size` items, exactly `feed_size` when every source is on and enough papers are eligible.
   - Toy: with sources_on ["arxiv"], a paper that has only an hf source and empty repo_ids is absent, which PASSES. If it is present, it FAILS. With sources_on ["github"], a paper with non-empty repo_ids is present, which PASSES.
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
7. Router: C2 does not edit app.js. feed.js adds `mount` and keeps its v1 `Feed` export.
8. Every DEFERRED test is named in C2's RESULT as not runnable on main 77045d8b under this ruling. A deferred test is not a STALL.
```

### `audit/phase1/U0_GATE_RULINGS_8.md` (9f09a059), items 1, 3, 4, 6

RULINGS_8 rules on C1; RULINGS_10 item 1 extends items 1, 3 and 4 to C5. These items are quoted because they define the cold-start seam in `api_profile.py` and the `rec_v3` fallback that C2's feed calls.

```text
1. C1 may build and be scored with the B2 flag off, against the v1 cold start `cold_start_rank` in mvp/meta-ai-v0/impl/recommender/recommender.py (blob 67168b6f at a322b3e). Source: PLAN_V2_TRACK:197 ("B2 or v1 cold start") and :202 ("falls back to v1 when the flag is off"). Line 306 ("C1 after B2") is schedule order, not a metric, test, seal, bar, budget or iteration count, so this is log-only under v1.22g.
3. C1 calls cold start only through one function at a seam in backend/api_profile.py. With the flag off it calls v1 `cold_start_rank`; with the flag on, if rec_v3 can't be imported, it falls back to v1. C1 must not create or edit recommender/rec_v3.py or its tests (B2's area, PLAN_V2_TRACK:171).
4. C1 must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*). Doing so makes C1 VOID.
6. This does not decide B2. Justin's close-or-fresh-run choice is still open. If B2 later ships, wiring it in is that unit's job, not C1's re-gate.
```

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), item 2

These items bind C2. They are quoted because they define the SwipeEvents and the `event_id:` meta rows that your export reads and your delete leaves behind.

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

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), item 5

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
```

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), items 1, 2, 3, 5

You add `api_settings`, so A1 test 6's `expected` grows to include it (the P2 pattern). You don't edit `test_api_v2.py`.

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

C5 section, lines 224-230, verbatim:

```text
### C5 Settings (45 agent-min)
- **Inputs:** A1 UserProfile.settings, A2a run log.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/settings/*, backend/api_settings.py.
- **Behavior:** default agent; exploration on/off; feed size; source toggles; ingest status and last run; export or delete my data.
- **Tests:** every setting persists and takes effect.
- **Toy:** exploration off means 0 explore items in the next feed and PASSES. If 1 or more appear, it FAILS.
- **Deps:** A1, C2.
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

## B2 is not on main: what that means for your brief

The brief says C2's `GET /api/v2/feed` "honors `feed_size`, `exploration_on`, `sources_on`". On main aade7dbc that feed is v1: it calls C1's seam `cold_start_feed` with `rec_v3` off, which makes `feed_size` items (seeds excluded) with every `is_explore` false, and then C2 drops items outside `sources_on` and renumbers ranks (RULINGS_9 item 4). RULINGS_9 item 3 DEFERRED `exploration_on` for C2, so on main nothing reads `exploration_on` and no feed ever has an explore item. That makes two of your bars hold on v1 whatever the setting is:

- the behavior test "`exploration_on: false` gives 0 explore";
- the toy "exploration off gives 0 explore items in the next feed".

Neither can FAIL on v1, so RULINGS_10 item 2 DEFERS both to the unit that wires B2 in. So:

- Build with `rec_v3` off. Don't create or set `is_explore` yourself, and don't edit the seam or the feed to make exploration do something.
- Report the exploration test and the toy as "DEFERRED under RULINGS_10", never as PASS and never as "vacuous PASS" (RULINGS_10 item 2). The persistence half stays IN (RULINGS_10 item 3): show that the stored profile has `exploration_on: false` after a PUT and again after a fresh Store. Its toy: a stored false PASSES; a stored true, or a missing key, FAILS.
- `feed_size` takes effect as RULINGS_9 item 4 says: exactly `feed_size` items only when every source is on and enough non-seed papers are eligible. Build your fixture so that holds, and test it on the first feed after the PUT.
- `sources_on: ["hf"]` takes effect through C2's filter: every item's paper has a non-null `sources.hf`. Your fixture needs papers with and without an hf source, so the test can fail.

## Carry-forwards for C5

- Settings: `GET` and `PUT /api/v2/settings` read and write `settings` inside the `user_profile` doc for user "local" (`api_profile.USER_ID`), through `store.get("user_profile", "local")` and `store.put("user_profile", ...)`. Keep `onboarding` as it is. Validate the new profile against `user_profile.schema.json` (Store validates on put); anything invalid is a 400 and writes nothing. C1's `post_profile` keeps existing settings when onboarding is re-posted, so your settings survive a re-onboard. `DEFAULT_SETTINGS` in `api_profile.py` is default_agent "generic", exploration_on true, feed_size 8, sources_on ["arxiv", "hf", "github"]; read it, don't copy or edit it.
- "Persists across a fresh Store" means a new `Store(path)` on the same SQLite file reads the same settings. Test it that way, not only through a cached object.
- Ingest status reads the run log at `$LASSE_HOME/ingest_runs.jsonl`. A2a's `impl/poller/ingest_v2.py` (sha256 050c0e3a050868a27fb0c9609660aa6764e8a1b598c6d2bbec41bd0bdb5acbd5) resolves it as `Path(os.environ.get("LASSE_HOME") or Path.home() / ".lasse")`; A2b's `impl/poller/links.py` (sha256 a2ba93eb980903c1c0647990252b6ad1b7e2b0258d774be46ab51a66fea2d362) uses `Path(os.environ.get("LASSE_HOME", "~/.lasse")).expanduser()`. Both append one JSON line per source per run. A2a writes sources "arxiv" and "hf"; A2b writes "hf", "github", "openalex" and "s2". A2a's lines may carry an extra `error` field. Read the file only; never write it, and never point a test or a screen at the real `~/.lasse` (set `LASSE_HOME` to a temp dir). Skip a line that isn't valid JSON and count it in your RESULT.
- Export: `POST /api/v2/export` returns canonical JSON bytes of `{profile, swipe_events, feeds, handoff_outcomes}` for user "local", built from `store.get("user_profile", ...)` and `store.list(kind, user_id="local")`. Lists keep Store's insert order. Don't dedupe events: a crash between C2's put and set_meta can leave a duplicate SwipeEvent (RULINGS_9 item 5), and export shows what is stored. `handoff_outcomes` stays empty until D4 lands; test it with a fixture outcome (schema `handoff_outcome.schema.json`, sha256 05563062af644477cc21c52d9fe05b0ecca8491230c2aa94aa0ac09a94403c97).
- Delete: `POST /api/v2/delete {confirm: "DELETE"}` calls `store.delete_user("local")` and nothing else; any other body, including a missing or lower-case confirm, is a 400 that deletes nothing. `delete_user` removes the user's profile, SwipeEvents, Feeds and handoff outcomes in one transaction, and keeps papers and repos. It does not remove `meta` rows, which C2 keys by paper_id (`event_id:<uuid>` and `undone:<feed_id>:<index>`). There is no Store method to remove them, and touching `store.db` or a private Store member is a defect (RULINGS_9 item 5). So leave them, test that papers and repos survive, and name the leftover meta rows in your RESULT (RULINGS_10 item 5).
- Routing: C1 owns `app.js` routing. Its route table already maps `#/settings` to `./settings/index.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `settings/index.js` and need no router change; `app.js` and `index.html` are not on your list. C2's empty feed already links to `#/settings`.
- "New behavior sits behind a default-off flag": the settings screen is reached only through the router, which runs only when `ui_v2` is on. The api_settings routes register through `api_v2` like C2's.
- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed.
- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.
- Node test runner: use the glob form, `node --test "tests/v2/c5_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"` so the C1, C2 and C4 tests show green on your head. On C2's head 15b2c3a0, which has the same code as main aade7dbc, that run gave 129 tests, 129 pass; `node tests/run-tests.cjs` gave "36 passed, 0 failed"; and `python3 -m pytest impl/backend` gave "154 passed, 1 skipped" (audit/data/C2/test_output.txt, sha256 0ea2ed486632b83dae74d5a2c61bb0ce36e51d93fce3aee9b50311942f52d5a1, node v22.23.4, Python 3.12.3).
- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1's and C2's live tests start api_v2 from Node.
- pytest loads every `conftest.py` from the rootdir down to the test's directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_settings.py`. Run pytest from `mvp/meta-ai-v0/`, and don't add a conftest.py.
- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn't on your list. Use Node built-ins. If you can't, STALL rather than add a dependency. You may import C1's and C2's test helpers read-only; don't edit them.

## Carry-forward from A1 review

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests, `delete_user` included.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_settings` directly as well as through the registry.
- A1's files carry unused imports.

Don't edit any of these:
- A1's files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.
- C1's files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.
- C2's files: `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `impl/swipe-ui/tests/v2/c2_*`, `audit/data/C2/`.
- C4's files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.
- C3's files, which may be in progress on another branch: `impl/swipe-ui/src/library/*`, `impl/backend/api_library.py`, `impl/backend/tests/test_api_library.py`, `impl/swipe-ui/tests/v2/c3_*`, `audit/data/C3/`.
- A2a's and A2b's files: `impl/poller/*` (read `ingest_v2.py` and `links.py` only to match the run-log format). Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*` and `impl/recommender/*`.

Note any of these that block you in your RESULT.

## Interfaces on main at aade7dbc

- Routes: `impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b) lists `"api_settings"` fifth in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome") and dispatches GET, POST, PUT and DELETE. `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST and PUT bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_settings.py` exists, A1 test 6's `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_detail`, `api_settings` in that order on your head (with `api_library` after `api_feed` if C3 merges first). Run `test_api_v2.py` on your head.
- Store (`impl/backend/store/store.py`, sha256 b52402f356d3c3d133f74e5155d7c7abb5710519890cb06186e5c460f0396f01): `get("user_profile", "local")` returns a doc or None; `put("user_profile", obj)` validates and upserts; `list(kind, **equals)` filters by exact field match in insert order, for kinds paper, repo, user_profile, swipe_event, feed, handoff_package and handoff_outcome; `delete_user(user_id)` as above; `set_meta`/`get_meta` take and return strings (RULINGS_3 item 1).
- C2 (`impl/backend/api_feed.py`, sha256 2a88c6188167970e37a21d9f55f93d8495c5be0fb1eff2a804b868ea5b179de2, git blob 21a918c8f52fe62e5497f2768e0fcfba8ae0082a): `GET /api/v2/feed` gives 404 "no profile" with no profile and 400 for a non-integer `seed`; otherwise it calls the seam, applies `sources_on`, stores the Feed and returns `{feed, cards}`. Each call makes a new feed from the current profile, so "the next feed" is the next GET. Call it through `api_v2` or its handler; don't copy or edit it.
- Schemas: `spec/schemas/user_profile.schema.json` sha256 150991666d450962b82121a4aa4f0ec7404a9e885f56cee65271751740f258b6 (settings has required default_agent in cursor|claude_code|codex|generic, exploration_on boolean, feed_size integer 1-50, sources_on unique items in arxiv|hf|openalex|s2|github; additionalProperties false); `paper.schema.json` sha256 6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0 (`sources` has arxiv, hf, openalex and s2, each nullable, plus `repo_ids`); `swipe_event.schema.json` sha256 a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c; `feed.schema.json` sha256 e04c6df5c29af22659e765ff07d5a745a7376d3383bcfbb93103da88c3b1156b.
- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off.
- Router: `impl/swipe-ui/src/app.js` (sha256 b58a2a8520060cda6f5f1a3fff225ce51e8ea478a1e2fe2340a20da5fde7ef43): `#/settings` matches `^#\/settings$`; a route whose module is missing or has no `mount` shows "Coming soon".

## Screens evidence

- Capture real running-app screens. Use C1's `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/C5/`, as C2 did with `audit/data/C2/capture_run.sh`, which you may read but not edit. Capture settings in normal (a fixture run log in a temp `LASSE_HOME`), empty (no ingest runs: "Never run") and error (500 plus Retry) at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C5/screens/manifest.json`.
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone (C4's screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C5/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C5/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree. Don't edit anything under `audit/data/U5/`, `audit/data/C1/`, `audit/data/C2/` or `audit/data/C4/`.

## Open carry-forwards that are not yours

- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn't exclude them. That belongs to the unit that wires B2 in, not C5. Your next-feed tests may see swiped papers again; don't filter them.
- C2 CONFIRM carry: `v2GestureSemanticsTable` in `gestures.js` is a dead export. It's C2's file; don't use it, edit it or remove it.
- The flag-on `feed_for_user` path is untested, and the `rec_v3` fallback in `api_profile.py` must catch only `ModuleNotFoundError` with `e.name == "impl.recommender.rec_v3"` (today it catches any ImportError). Both belong to the unit that wires B2 in. C5 doesn't wire B2 in or touch the seam.
- The A2b CONFIRM and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don't fix them or touch those files.

## Open questions for the gate

Items 1 and 3 are now ruled by RULINGS_10, quoted above. The others are not ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.

1. v1 seam with B2 off: ruled by RULINGS_10 items 1-4. C5 builds and is scored with the B2 flag off on C2's v1 feed; the exploration test and toy are DEFERRED under RULINGS_10; the persistence half stays IN; Verdict records the toy as DEFERRED at Phase C close. Follow "B2 is not on main" above.
2. `feed_size` on v1: the brief says `feed_size` "gives that length"; RULINGS_9 item 4 says that holds exactly only when every source is on and enough papers are eligible. Default: test the exact length under those conditions, and test "at most `feed_size`" otherwise.
3. Delete leaves meta rows: ruled by RULINGS_10 item 5. It's a carry-forward, not yours to fix: don't remove the `event_id:` and `undone:` meta rows, and name them in your RESULT as data that survives "delete my data".
4. Status codes the brief doesn't give. Default: `GET` and `PUT /api/v2/settings` with no profile give 404 "no profile", like C2's feed, because a profile needs onboarding. `PUT` takes the full settings object; a partial one is a 400, because the schema requires all four keys. `POST /api/v2/export` with no profile returns `profile: null` and empty lists.
5. Ingest status: the brief's `stale` is one flag across sources, and it doesn't say which sources `by_source` lists. Default: `by_source` has a key for each of the five sources in `sources_on`'s enum (arxiv, hf, openalex, s2, github), holding the line with the newest `finished_at` for that source, or null. `stale` is true when no line from any source has a `finished_at` within the last 48 h, and also when there are no lines. A line with an `error` field still counts as finished. Take "now" from an injectable clock in tests.
6. "Export round-trips": there is no import route. Default: export, parse the bytes, and check that they equal what Store returns and that canonical JSON of the parsed value reproduces the same bytes.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C5 builder | to=Lingxi | unit=C5 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (aade7dbc8abe87dc9842be97a7b19632242fe936);
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);
- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_settings.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` and `LASSE_HOME` shown;
- the verbatim output of `node --test "tests/v2/c5_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;
- each brief behavior test by name with its result, and the toy result, with the exploration test and toy marked "DEFERRED under RULINGS_10" and the persistence toy (RULINGS_10 item 3) with its result;
- the meta rows that survive delete (RULINGS_10 item 5), and how you handled each open question;
- the manifest sha256, and the SHA256SUMS of the screens;
- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.

---

## C5 Settings
- **Scope:** the settings screen and API: default agent, exploration on/off, feed size, source toggles, ingest status with the last run, and export or delete my data.
- **Inputs:** A1 `Store` (`delete_user`), `api_v2`; schema user_profile 15099166; A2a run log `$LASSE_HOME/ingest_runs.jsonl` (lines `{run_id, source, started_at, finished_at, requests, request_cap, min_interval_s, stopped_by_budget, papers_new, papers_dup, assumptions[]}`); C2 `GET /api/v2/feed` (honors `feed_size`, `exploration_on`, `sources_on`); C1 router (`#/settings` imports `./settings/index.js`).
- **Data shape (write first):** settings per schema. Ingest status = `{by_source: {<source>: last run line | null}, stale: bool}`, where stale means no finished run in the last 48 h.
- **Backend (`impl/backend/api_settings.py`):** `GET /api/v2/settings`; `PUT /api/v2/settings` validates against the schema (400 on invalid); `GET /api/v2/ingest/status`; `POST /api/v2/export` returns canonical JSON `{profile, swipe_events, feeds, handoff_outcomes}`; `POST /api/v2/delete {confirm: "DELETE"}` calls `delete_user` and keeps papers and repos; any other confirm gives 400.
- **Files (write only these):** `swipe-ui/src/settings/*`, `swipe-ui/tests/v2/c5_*.test.mjs`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `audit/data/C5/`.
- **Behavior tests:** every setting persists across a fresh Store and takes effect on the next feed (`feed_size` gives that length; `exploration_on: false` gives 0 explore; `sources_on: ["hf"]` gives only papers with `sources.hf`); `default_agent` round-trips (D3 reads it); export round-trips; delete removes user rows only; stale is true for a fixture run 72 h old and false for 1 h.
- **Acceptance (each fails as stated):**
  - Toy: exploration off gives 0 explore items in the next feed and PASSES; 1 or more FAILS.
  - Screens touched: settings in normal, empty (no ingest runs: "Never run") and error (500 plus Retry) at both viewports in `audit/data/C5/screens/manifest.json`. A missing entry or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** A1, C2.
- **Shares files with:** C6 (state hooks in `settings/*` after C5 closes). Never parallel with C6.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C5 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

