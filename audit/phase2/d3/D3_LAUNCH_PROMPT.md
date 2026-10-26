[LASSE] 2026-10-26 11:25 AM ET | LAUNCH | from=Lingxi | to=D3 builder | unit=D3 | ref=brief 2e40b58e @ main 6b2557e2

# Lassë V2 unit D3 launch prompt

Repo: bon3head/lasse. Start from main at 6b2557e2 (6b2557e2344fa2e97f9852914b0c1baa719913f7). Main has A1, C1, C2, C3 (PR #37, with the 10:32 AM ET brief-change to `c1_router.test.mjs`), C4, D1 and D2 merged, and C5 (settings). Create your own branch, `cursor/v2-d3-handoff-export`, and open a draft PR into main when you're done. Your task is the brief at the end of this prompt (spec/briefs/D3.md, sha256 2e40b58ed77c8282a05a14dd7a9db02f7ae4411a26c92aa2262255896db36218, git blob 766af55913b459b89a489d02c9c3ed91f8e45cde). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` and `backend/...` paths mean `impl/swipe-ui/...` and `impl/backend/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are D3's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5, effort high), 45 agent-min (PLAN_V2_TRACK 8f1e711e lines 65 and 276, and the brief), inside Phase D's 210. The unit is killed at 3 FAILs or 90 agent-min (2x budget).

Dependencies: D2 (`impl/handoff/detect.py`, `render.py`, templates), D1 (`impl/handoff/package.py`), C3 (library) and C4 (detail) are merged on main, and so are A1 (Store, flags, api_v2) and C1 (router). C5 (settings) is on main at 6b2557e2 (C5 merged). Never run in parallel with C6 or D4: both share `impl/swipe-ui/src/handoff/*` with you (C6 adds state hooks after D3 closes; D4 owns only `outcome.js`). B2 (rec-v3, PR #30) is held and not merged. Keep the `rec_v3` flag off, don't import `impl.recommender.rec_v3`, and don't depend on, import from, copy, or read B2's branch or PR #30. Don't read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don't run any seal. Don't read `audit/data/D2/` scoring material or ask anyone for D2's bar-3 repo set; you never need it.

Write list: the brief's "Files" line, exactly, plus one test edit carried forward from C3:

- `impl/swipe-ui/src/handoff/*` except `outcome.js` (D4 owns it; don't create it);
- `impl/swipe-ui/tests/v2/d3_*.test.mjs`;
- `impl/backend/api_handoff.py` and `impl/backend/tests/test_api_handoff.py`;
- `audit/data/D3/`;
- `impl/swipe-ui/tests/v2/c1_router.test.mjs` (sha256 1d43853007ce958191a01448cbedb867b4479c6f668f3a15276242f752aed0b9, git blob b6fe8b44f1e53b03826e91363deffdd6885c1f2b), for the one change in "The c1_router carry" below and nothing else.

Nothing else. The first four cover the plan's area (`swipe-ui/src/handoff/*, backend/api_handoff.py`, PLAN_V2_TRACK:278) plus your tests and evidence.

## Binding rulings

These RULINGS files on main bind you. Each item below that names D3 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers the `.json` download body, the Store public API and its meta calls, the router, api_v2 `MODULES`/`_load_routes`, and the Store `delete_user` behavior C5's settings sit on. All 11 RULINGS files were checked on main 6b2557e2. Only RULINGS_2 item 3 names D3. RULINGS (1), RULINGS_4, RULINGS_7 and RULINGS_8 have no item that touches your interfaces. RULINGS_5 rules on D2's scoring set and, by its own item 2, binds Verdict only, so it isn't quoted. RULINGS_10 items 1-4 rule on C5's exploration bars, not on `settings.default_agent`. RULINGS_11 (sha256 7e958daee1e6136b3c58230c462df1eafc95e1f7f9e0c8647fd770c2e0590d52, git blob 9116aa97, added by 123043e5) rules only on B2r's sizing step and binds Verdict, Axiom and Justin; none of its items names D3 or an interface you own or call, so it isn't quoted and gives you nothing to do.

- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0c15fe7e6814dbfbf6a240666b16161a7)
- `audit/phase1/U0_GATE_RULINGS_9.md` sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f (git blob dee88cb5d6b23f0f982cd64b64ac511bc0b65c20)
- `audit/phase1/U0_GATE_RULINGS_10.md` sha256 8b5f72c276b0a9f2f374a0fb3e806d70c21858676753a1c9d637264bea21f8ba (git blob d58074fc842ad9f49ed8aeeb0b7e9cf8e085c32c)

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), item 3

This item rules on D3 directly: it fixes the `.json` download body and its toy.

```text
3. D3 download body (log-only; schema handoff_package 751446a4 is unchanged). The .json download is the package's hash body: the package without package_sha256, so its sha256 equals package_sha256. It is not a HandoffPackage instance and has no schema-validation bar. The stored package keeps package_sha256 and validates as before.
   - Toy: the download's sha256 equals package_sha256 and the stored package validates (PASS). A download with package_sha256 embedded whose sha256 still equals package_sha256 is impossible, so a claim of one FAILS.
```

### `audit/phase1/U0_GATE_RULINGS_3.md` (3960ac3f), items 1, 3

Item 1 fixes Store's meta call form, which binds you if you use `set_meta`/`get_meta` (for example for the package cache). Item 3 is the rule this prompt follows.

```text
1. Amends RULINGS_2 item 2's call form to match A1 at 7d880a29. A1 has `set_meta(paper_id, key, value_json: str)` and `get_meta(paper_id, key) -> Optional[str]`. canonical_json returns bytes.
   - C2 writes with `store.set_meta(paper_id, "event_id:<uuid>", canonical_json({"feed_id": ..., "rank": ...}).decode("utf-8"))`.
   - C2 reads with `get_meta(...)`. None means unseen. Otherwise C2 parses the result with `json.loads`.
   - Passing bytes or a dict is a defect.
   - Toy: the same event_id posted twice gives 1 SwipeEvent, and the meta value parses to {"feed_id", "rank"} (PASS). A meta value stored as bytes or as the text "b'...'", or a second SwipeEvent row, FAILS.
3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
   - Toy: a C2 prompt missing RULINGS_2 item 2 or RULINGS_3 item 1 gets GATE-REVISE (FAIL). A prompt quoting both with matching hashes PASSES that check.
```

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), items 1, 2, 3, 5

You add `api_handoff`, so A1 test 6's `expected` grows to include it (the P2 pattern). You don't edit `test_api_v2.py`.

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

### `audit/phase1/U0_GATE_RULINGS_9.md` (fe71d9de), items 5, 7

These items bind C2. They are quoted because item 5 fixes the rule that every unit writes only through Store's public API and names the put/set_meta window, and item 7 fixes the router contract (no unit edits `app.js`).

```text
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
7. Router: C2 does not edit app.js. feed.js adds `mount` and keeps its v1 `Feed` export.
```

### `audit/phase1/U0_GATE_RULINGS_10.md` (8b5f72c2), item 5

This item binds C5. It is quoted because it fixes what C5's delete leaves behind in Store; it is not yours to fix.

```text
5. Carry-forward, not C5's to fix: `delete_user` leaves C2's `event_id:` and `undone:` meta rows. Because v1 feed_ids are deterministic, a re-onboarded user can match a stale `undone:` marker. C5 names this in its RESULT. Fixing it needs either an A1 public meta delete or a change to C2's marker key, and either one goes through its own gate.
```

## Plan: PLAN_V2_TRACK.md sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4

D3 section, lines 276-282, verbatim:

```text
### D3 Generate, choose target, export and copy UI (45 agent-min)
- **Inputs:** D2 render, C3/C4 entry points.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/handoff/*, backend/api_handoff.py.
- **Behavior:** from Library or Detail: Generate, then pick agent and repo (or none), preview the prompt, then Copy to clipboard or Download (.json package plus .md prompt). Deep links or CLI commands appear only where V0 verified the format.
- **Tests:** the copied text equals the rendered prompt byte for byte; the download sha256 equals package_sha256.
- **Toy:** copy then hash equals the prompt hash and PASSES. A truncated copy FAILS.
- **Deps:** D2, C3, C4.
```

Global rules that bind every unit, verbatim (lines 54, 56, 65, 69-72, 74-92, 97-99):

```text
- Every v2 unit brief, launch, result, verdict and gate message starts with the protocol stamp line: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from | to | unit | ref`. The unit is this plan's id (V0, X0, U0, A1 ... E). The ref is the gate_hash, spec-section sha, commit or PR head it acts on.
- Write rules (protocol section 4): Plan Auditor writes only audit/phase*/. Only Grok Bot writes main and receipts.log. Cloud builders write only their own branch.
- **Tier B:** Sonnet 5.5. For feature builds: A2a, A2b, B1, C1-C6, D1, D3 and D4.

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

Schedule, verbatim (lines 307, 308 and 319):

```text
  - D1 after A2b. D2 after D1. D3 after D2, C3 and C4. D4 after D3.
  - B3 after D4. C6 after C5 and D3. E after everything.
| D | D1 (B), which may overlap C; D2 (A); D3 and D4 (B) | 1-2 | 210 |
```

## Carry-forwards for D3

- Backend calls: `impl.handoff` (`impl/handoff/__init__.py` (sha256 0b9cafa2b500d3a32c4837e6950abcab4e426a1c4ecd91290a08ce9ff69c624e, git blob 2ea61961)) exports D1's `build_package`, `canonical_json` and `generate_package`; import `render_prompt`/`render`/`AGENTS` from `impl.handoff.render` and `detect_repo` from `impl.handoff.detect`. `generate_package(store, paper_id, pdf_fetcher=..., files_fetcher=...)` (both default to D1's network fetchers) in `impl/handoff/package.py` (sha256 606639446deda03ca4f336a44bbc97c8ef9f3e16f4bf826c16b4b27ba91abe7c, git blob 6d6024d9) gets the paper and its repos from Store, fetches, calls `build_package(paper, repos, pdf_bytes, repo_files)`, does `store.put("handoff_package", package)`, and returns the package. It raises `HandoffDisabled` when flag `handoff` is off and `KeyError` for an unknown paper. `render_prompt(package, agent="generic", detection=None)` in `impl/handoff/render.py` (sha256 911c48f1fb70a94a0e5fa501f1adad009b9aac8a2dad1218e79028b873375879, git blob 1865c96c) is the pure core and returns RenderedPrompt `{package_sha256, agent, detection, text, text_sha256}`, where `text_sha256` is sha256 of `text.encode("utf-8")`. `render(package, agent, repo_path)` is its gated form, and calls `detect_repo(repo_path)` in `impl/handoff/detect.py` (sha256 9ac012f91a831f04d3873fc0115ad7fa371ba8f361d1abffbff4f2392507b41f, git blob edbff912), which returns all-null detection for None and raises `NotADirectoryError` for a path that isn't a directory. `AGENTS` is ("cursor", "claude_code", "codex", "generic"); `DEFAULT_AGENT` is "generic". Call these; don't copy or edit them.
- Network: D1's default PDF fetcher GETs arxiv.org and its default repo-files fetcher GETs api.github.com. No test, toy or screen may touch the network. Pass fake `pdf_fetcher`/`files_fetcher` callables into `generate_package` in every test, and make `api_handoff.py` take them from an injectable module-level seam so the API tests can too. You may build a small PDF in memory inside your test, keep a fixture under `audit/data/D3/`, or read D1's `impl/handoff/tests/fixtures/` read-only.
- Package cache "by (paper id, version)": Store keys `handoff_package` by `package_sha256` only. Find a cached package with `store.list("handoff_package")` and a match on `package["paper"]["id"]` and `package["paper"]["version"]` against the stored paper, or with a meta row through `set_meta`/`get_meta` as RULINGS_3 item 1 says. Never touch `store.db` or a private Store member (RULINGS_9 item 5). A second POST for the same (id, version) must not call the fetchers again; test that with counting fakes. A new version builds a new package.
- Download `.json` (RULINGS_2 item 3): the body is `canonical_json` of the stored package with `package_sha256` removed, so its sha256 equals `package_sha256`. Don't serve `store.raw(...)` as is: the stored doc keeps `package_sha256`. The stored package still validates against `impl/handoff/schema.json` (sha256 751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a, git blob 6f48dcf4).
- Download `.md`: the body is the RenderedPrompt `text` encoded UTF-8, byte for byte, and its sha256 equals `text_sha256`. File names exactly as the brief's data shape says.
- api_v2 (`impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b, git blob 4210ef7f)): `"api_handoff"` is sixth in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome"). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)`; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON and invalid JSON is a 400. A `bytes` payload is written as is, but `_respond` still sends `Content-Type: application/json` and no `Content-Disposition`; you can't change `api_v2.py`, so the UI names the downloaded file itself (a Blob and an `<a download>` with the brief's file name). With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_handoff.py` exists, A1 test 6's `expected` and `/api/v2/health` list it after `api_settings`, which is on main at 6b2557e2. Run `test_api_v2.py` on your head.
- `_load_routes` silently skips a module that raises ImportError inside (A1 review carry). Test `import impl.backend.api_handoff` directly as well as through the registry.
- Store (`impl/backend/store/store.py` (sha256 b52402f356d3c3d133f74e5155d7c7abb5710519890cb06186e5c460f0396f01, git blob 5e9eb974)): `get`, `raw`, `put` (validates; for `handoff_package` it checks `package_sha256` and that the paper exists), `list(kind, **equals)` (top-level exact match, insert order), `set_meta`/`get_meta` (strings, RULINGS_3 item 1). Flags (`impl/backend/store/flags.py` (sha256 14e48f2f6313e975966aad23be3472cb630c2bcb1ab344319631d949c8a20e5a, git blob 27e00eb4)): `FLAG_NAMES` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, all default off.
- Default agent: `settings.default_agent` lives in the `user_profile` doc (schema 15099166: enum cursor|claude_code|codex|generic). `GET /api/v2/profile` in `impl/backend/api_profile.py` (sha256 d117586020577f589ddc346c1e2d26335a2d3944b3f53b676289c9049b9a5198, git blob 83341c21) returns the whole profile on main, and C1's `DEFAULT_SETTINGS` in that file makes it "generic". C5's `GET /api/v2/settings` (`impl/backend/api_settings.py` (sha256 ae5e43e54fca05b02f54ae53073479d3ce70759d0d511f45a05cc12f841dc76c, git blob 4d3c9a06), on main at 6b2557e2 (C5 merged)) returns the same `settings` object. Read the default from one of these and fall back to "generic" when it is missing or not in `AGENTS`. Test that a stored "codex" preselects codex and that a later stored "claude_code" preselects claude_code on the next mount.
- Agent labels: C5's settings screen (`impl/swipe-ui/src/settings/model.js` (sha256 210c54d81c6a4ff14b9cf7393d0fbd41ad57fcfb2ac1b829c1853e846340e253, git blob 0cfcd599), on main at 6b2557e2 (C5 merged)) shows the four agents as Generic (copy a plain prompt), Cursor, Claude Code and Codex. Use the same values; reuse the labels if you like, but don't import from or edit `settings/*`.
- Router (`impl/swipe-ui/src/app.js` (sha256 b58a2a8520060cda6f5f1a3fff225ce51e8ea478a1e2fe2340a20da5fde7ef43, git blob 8cf39737)): `#/handoff/<id>` matches `^#\/handoff\/(.+)$` and imports `./handoff/index.js`; `params.id` is already URI-decoded. `mount(rootEl, ctx)` gets ctx = {api2, userId, navigate(hash), flags, hash, params}; a returned handle may carry `ready` (a promise) and `destroy()`. A missing module or one with no `mount` shows "Coming soon". You need no router change; `app.js` is not on your list.
- Entry points: C3's library (`impl/swipe-ui/src/library/model.js` (sha256 bcb1e06d15b3269c52809db2d3f8c9162bb988105eea19e4cb8f7a00736830bc, git blob 732b2b67)) has a "Generate handoff" button that navigates to `handoffHash(id)` = `#/handoff/` + encodeURIComponent(id); C4's detail (`impl/swipe-ui/src/detail/model.js` (sha256 e1bb8643eb615d849bdb019faddea8416d99f6438380afa8b5783f5b85300898, git blob 6fafe244)) links to `#/handoff/${paper.id}` unencoded. Both reach you through the router. Don't edit either; if an id with a `/` (old-style arXiv) breaks one of them, name it in your RESULT.
- Screen conventions (C3, C4, C5): take `ctx.fetch || globalThis.fetch`, so tests can inject a fetch; put `data-screen="handoff"` and a `data-state` on the root element; render a non-blank shell synchronously in `mount`, before any fetch. C1's router test "route #/handoff/2401.00001 renders non-blank" will import your real module with flags `{ui_v2: true}` only (no `handoff`), and the router passes no `fetch` into ctx, so `globalThis.fetch` would go to the unreachable `http://api.test`. With `handoff` not true, show the off state and make no fetch at all. That test passes only if your screen shows `data-screen="handoff"` and doesn't crash. With `handoff` on, a profile with no `settings` must fall back to "generic".
- "Mark outcome": after export, the button lazy-imports `./outcome.js`; while that import fails it shows a placeholder. Don't create `outcome.js`.
- "New behavior sits behind a default-off flag": every `api_handoff` route answers an error when flag `handoff` is off and never builds or renders. The screen is reached only through the router, which runs only when `ui_v2` is on; with `handoff` off it shows a non-blank "Handoff is off" state.
- Allow-list scan: a test reads every file in `impl/swipe-ui/src/handoff/` and fails on any URL scheme (`[a-z][a-z0-9+.-]*://`) or agent CLI string outside the brief's list. Its toy plants an extra deep link in a temp copy and must FAIL; don't commit the planted file.
- Copy: `navigator.clipboard.writeText(text)`. In Node tests, stub `navigator.clipboard` and capture the argument; the toy hashes the captured string (UTF-8) and compares it with `text_sha256`. A truncated copy FAILS. On a clipboard error, show the error and keep Download available.
- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed. B2 stays off in every test and screen.
- Node test runner: use the glob form, `node --test "tests/v2/d3_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"`. The C5 CONFIRM (receipts, 11:20 AM ET, PR #38 head 67d54efa, now merged at 6b2557e2) shows v2 178/178, backend 256 passed, 3 skipped, and v1 36; those are your baseline, before your own tests. The Node tests need `python3` with pytest on PATH and the backend requirements installed.
- pytest loads every `conftest.py` from the rootdir down. Run pytest from `mvp/meta-ai-v0/`, and don't add a conftest.py.
- JS dependencies: `impl/swipe-ui/package.json` has none and isn't on your list. Use Node built-ins. If you can't, STALL rather than add a dependency. You may import C1's test helpers (`c1_support.test.mjs`) read-only.

## The c1_router carry (one test, one change)

Plan Auditor's C3 brief-change (receipts, 10:32 AM ET) moved the test "profile API 500 shows an error with Retry, and Retry recovers" (lines 115-130) from `#/library` to `#/handoff/2401.00001`, because at that time the handoff route had no module and so showed "Coming soon". Its carry says D3 swaps that fixture for a throwing stub `importModule`. Your real `handoff/index.js` makes that route mount, so the test must stop depending on an unbuilt route. Current lines 118-122:

```js
  const loc = { hash: '#/handoff/2401.00001' };
  const router = createRouter({
    rootEl: root, api2: 'http://api.test', getHash: () => loc.hash, setHash: (h) => { loc.hash = h; },
    fetch: async () => jsonResponse(status, { user_id: 'local' }),
  });
```

- Change: add a stub `importModule` that throws to the `createRouter({...})` options at lines 119-122, for example `importModule: async () => { throw new Error('not built'); },`, the same option the tests at lines 150 and 168 pass through `harness({ hash: '#/library', importModule })`. Keep line 118's hash, the 500/200 `fetch` stub, and every assertion. Line 129, `assert.match(root.innerHTML, /Coming soon/);`, stays unchanged.
- The diff touches only lines 115-130 of that file. Give it in your RESULT as a unified diff.
- Toy: make a mutant whose Retry doesn't re-fetch, by replacing `render({ force: true })` on app.js line 209 with `undefined`, in a scratch copy or a stash that you never commit. The edited test FAILS on the mutant and PASSES on your head. Save both runs' output under `audit/data/D3/`.
- The full v2 suite is green on your head.

Don't edit any of these:
- D1's and D2's files: `impl/handoff/*` (`package.py`, `detect.py`, `render.py`, `schema.json`, `templates/*`, `tests/*`, `__init__.py`), `audit/data/D1/`, `audit/data/D2/`.
- A1's files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.
- C1's files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*` except the one `c1_router.test.mjs` change above, `audit/data/C1/`.
- C2's, C3's, C4's and C5's files: `impl/swipe-ui/src/SwipeDeck.js`, `feed.js`, `gestures.js`, `impl/swipe-ui/src/library/*`, `impl/swipe-ui/src/detail/*`, `impl/swipe-ui/src/settings/*`, `impl/backend/api_feed.py`, `api_library.py`, `api_detail.py`, `api_settings.py`, their tests (`impl/backend/tests/test_api_{feed,library,detail,settings}.py`, `impl/swipe-ui/tests/v2/c2_*`, `c3_*`, `c4_*`, `c5_*`), and `audit/data/C2/` to `audit/data/C5/`.
- D4's and C6's areas: `impl/swipe-ui/src/handoff/outcome.js`, `impl/backend/api_outcome.py`, `audit/data/D4/`, `impl/swipe-ui/src/states/*`. Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/poller/*`, `impl/license_gate/*` and `impl/recommender/*`.

Note any of these that block you in your RESULT.

## Screens evidence

- Capture real running-app screens. Use C1's `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/D3/`. Run api_v2 with `LASSE_FLAGS=ui_v2,handoff`, a temp SQLite file, fake fetchers and a fixture paper; never the network and never the real `~/.lasse`. Capture the handoff screen at 390x844 and 1280x800 in: normal (the Export step, with the preview and the launch strings for the chosen agent), empty (the Generate step before a package exists, or "Handoff is off"), and error (package 500 with Retry). Add the Target step with a bad repo path (the 400 message) at both viewports. Write manifest entries {screen, state, viewport, file, sha256} to `audit/data/D3/screens/manifest.json`.
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone. For every PNG, also commit `<file>.png.b64` beside it in `audit/data/D3/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/D3/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree. Don't edit anything under another unit's `audit/data/`.

## Open carry-forwards that are not yours

- C3 CONFIRM carry (receipts, 11:00 AM ET): `getQuery` on the library handle (`impl/swipe-ui/src/library/index.js` (sha256 15c0ce836a1135ab111e1d075158eb2967154d1195585c3ba79acb4407729d35, git blob 7a032041), line 136) is dead. It's C3's file; don't use it, edit it or remove it.
- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn't exclude them. It belongs to the unit that wires B2 in.
- RULINGS_9 item 5: the put/set_meta window in C2 can leave a duplicate SwipeEvent after a crash. If you use `set_meta` for your cache, write the package first and the meta row second, and name your own window in your RESULT; don't fix C2's.
- RULINGS_10 item 5: C5's `delete_user` leaves C2's `event_id:` and `undone:` meta rows. It also leaves stored handoff packages (they aren't user rows) and any meta rows you write. Name what you write in your RESULT; don't add a meta delete.
- C5 CONFIRM carries (receipts, 11:20 AM ET): "R10 item 5 marker, units entry + packet to main, LASSE_HOME guard set-only, 390 px wrap". They are C5's; don't fix them. Keep every test and screen off the real home directory, as C5 did ("real ~ untouched"): if anything you run reads `LASSE_HOME` (C5's `api_settings.lasse_home()` does), point it at a temp dir.
- D1 carry (receipts): the extractor is existence-only. Your tests may not assert claim or target content beyond what the package schema requires.

## Open questions for the gate

None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.

1. The `c1_router.test.mjs` edit is outside the brief's "Files" line. Default: it is in your write list by this prompt, as the carry from Plan Auditor's 10:32 AM ET C3 brief-change. Plan Auditor confirms it at this gate as a D3 BRIEF-CHANGE (as for C3), or strikes it, in which case leave that file alone and report the test as failing because the handoff route is now real.
2. Launch strings and V0. The plan says deep links and CLI commands appear "only where V0 verified the format"; the brief lists the allowed strings and marks the 8,000-character limit UNVERIFIED. Default: emit exactly the brief's strings and nothing else; keep the 8,000-character cut-off and its "Too long for a link, use Copy" text, and label it UNVERIFIED in the UI source comment and in your RESULT. Add no other scheme or CLI form, and cite no source outside V0.
3. Flag off. Default: every `api_handoff` route returns 403 `{"error": "flag handoff is off"}` when `handoff` is off and calls nothing in `impl.handoff`; the screen reads `ctx.flags.handoff` and shows "Handoff is off" with no fetch, when it isn't true.
4. Status codes the brief doesn't give. Default: an unknown `paper_id` on package is 404; a missing or non-string `paper_id` is 400; an unknown `package_sha256` on render or download is 404; an `agent` outside `AGENTS` is 400; `repo_path` that is not a string or null, doesn't exist, or isn't a directory is 400 with a message naming the path; a fetcher or build error is 500 `{error}` as the brief says.
5. `repo_path` on the `.md` download is a query string. Default: the same validation as render; an empty `repo_path` means null; `agent` is required.
6. Default agent source. Default: `GET /api/v2/settings` → `default_agent` (C5, merged at 6b2557e2), with "generic" as the fallback when the call fails (it answers 404 "no profile" before a profile exists) or the value is missing or not in `AGENTS`. `GET /api/v2/profile` → `settings.default_agent` returns the same value and is equally acceptable; name which one you used.
7. Package cache. Default: the Store-list scan above, with no meta row, so nothing is added to what `delete_user` leaves. A failed build stores nothing and is not cached.
8. Copy in Node. Default: the copy tests run in Node with a `navigator.clipboard` stub; the screens show the Copy button but don't need a real clipboard.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=D3 builder | to=Lingxi | unit=D3 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (6b2557e2344fa2e97f9852914b0c1baa719913f7);
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);
- the `c1_router.test.mjs` unified diff, limited to lines 115-130, and the toy output on the no-refetch mutant (FAIL) and on your head (PASS);
- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_handoff.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py`, `python3 -m pytest impl/handoff` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;
- the verbatim output of `node --test "tests/v2/d3_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;
- each brief behavior test by name with its result, and each acceptance toy (copy, download, allow-list) with its PASS and its FAIL case;
- the cache behavior (fetcher call counts), any meta rows you write, and how you handled each open question;
- the manifest sha256, and the SHA256SUMS of the screens;
- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.

---

## D3 Generate, choose target, export and copy UI
- **Scope:** from Library or Detail: Generate, then pick agent and repo (or none), preview the prompt, then Copy or Download (.json package and .md prompt). Deep links and CLI commands only in the V0-verified formats.
- **Inputs:** D1 `build_package`; D2 `detect`, `render`; A1 `Store`, `api_v2`, flag `handoff`; C5 `settings.default_agent`; C1 router (`#/handoff/<paper_id>` imports `./handoff/index.js`); C3/C4 "Generate handoff" entries.
- **Data shape (write first):** the download `.json` body is canonical JSON of the package without `package_sha256`, so its sha256 equals `package_sha256`; file name `lasse_package_<package_sha256>.json`. The `.md` body is the rendered prompt bytes; file name `lasse_prompt_<first 8 of package_sha256>_<agent>.md`.
- **Backend (`impl/backend/api_handoff.py`):** `POST /api/v2/handoff/package {paper_id}` builds and stores, cached by (paper id, version), 500 `{error}` on failure. `POST /api/v2/handoff/render {package_sha256, agent, repo_path | null}` returns RenderedPrompt; `repo_path` must be an existing local directory, else 400. `GET /api/v2/handoff/download/<package_sha256>.json` and `GET /api/v2/handoff/download/<package_sha256>.md?agent=&repo_path=` serve the files.
- **Launch strings (only these; everything else is copy or download only):**
  - cursor: `cursor://anysphere.cursor-deeplink/prompt?text=` + encodeURIComponent(prompt), shown only when the URL is at most 8,000 characters (ASSUMPTION: URL length limits are UNVERIFIED; longer shows "Too long for a link, use Copy"); and `agent -p "$(cat <md file>)"`.
  - claude_code: `claude -p "$(cat <md file>)"`.
  - codex: `codex exec "$(cat <md file>)"`.
  - generic: none.
- **UI (`swipe-ui/src/handoff/*`):** steps Generate, Target (agent, default from settings; repo path or none), Preview (read-only), Export (Copy via `navigator.clipboard.writeText`, Download .json and .md, launch strings). After export, a "Mark outcome" button lazy-imports `./outcome.js` (D4) and shows a placeholder until it exists.
- **Files (write only these):** `swipe-ui/src/handoff/*` except `outcome.js`, `swipe-ui/tests/v2/d3_*.test.mjs`, `impl/backend/api_handoff.py`, `impl/backend/tests/test_api_handoff.py`, `audit/data/D3/`.
- **Behavior tests:** the copied text equals the rendered prompt byte for byte (sha256 equal); the download `.json` sha256 equals `package_sha256`; the default agent follows settings; a source scan finds no URL scheme or CLI string outside the allow-list above; repo_path validation.
- **Acceptance (each fails as stated):**
  - Toy: copy, then hash, equals the prompt hash and PASSES; a truncated copy FAILS.
  - Download: sha256 of the .json equals `package_sha256`. A mismatch FAILS.
  - Allow-list: any other deep link or CLI string in `handoff/*` FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** D2, C3, C4.
- **Shares files with:** C6 (state hooks in `handoff/*` after D3 closes) and D4 (same directory; D4 owns only `outcome.js`). Never parallel with either.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase D close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=D3 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

