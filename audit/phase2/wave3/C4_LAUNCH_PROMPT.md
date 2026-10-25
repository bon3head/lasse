# Lassë V2 unit C4 launch prompt

Repo: bon3head/lasse. Start from main at 375c27fd (375c27fdb9ac7524867982efd0dc1ff7d4c41534). Create your own branch, `cursor/v2-c4-paper-detail`, and open a draft PR into main when you're done. The brief below (spec/briefs/C4.md, sha256 40551c8b4e8f6ca9d87745440044715a2141c211f4d88cd8814ff57c41e2fd8b, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are slot 3 of 5; B2 (PR #30) holds slot 1 and D1 holds slot 2. You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. No branch ever writes `audit/receipts.log`; only main does. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 60-minute budget, and your model.

Tier and budget: Tier B (Sonnet 5.5), 60 agent-min (PLAN_V2_TRACK 8f1e711e and the brief). The unit is killed at 3 FAILs or 120 agent-min (2x budget).

Dependencies: the brief depends on A2b and, through it, A1. Both are on main at 375c27fd: A2b from PR #29 (head 51eb5eac, merge 450aca09) and A1 from PR #26 (head 7d880a29, merge 2e2b0e0c). C1's router is not on main; the brief says to build and test against the module directly until it lands. C4 needs nothing from B1, B2 or A2a. B2 (PR #30) is running: never touch its files (`impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/`, `impl/recommender/embeddings.py`, `impl/recommender/tests/test_embeddings.py`, `impl/recommender/requirements-v2.txt`, `audit/data/B1/`, `mvp/meta-ai-v0/pyproject.toml`). D1 (slot 2 of 5, branch `cursor/v2-d1-handoff-package`) runs in parallel: never touch its files (`impl/handoff/__init__.py`, `impl/handoff/package.py`, `impl/handoff/schema.json`, `impl/handoff/requirements.txt`, `impl/handoff/tests/test_package.py`, `impl/handoff/tests/fixtures/d1/*`, `audit/data/D1/`).

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you own or call is quoted verbatim. Each file's sha256 was verified against main 375c27fd.

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), items 5

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
```

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), items 2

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

## Carry-forward from A1 review

You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.

The rule in one line (RULINGS_3 item 1): Store.set_meta(paper_id, key, value_json: str); write canonical_json(v).decode("utf-8"); parse with json.loads; canonical JSON = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode().

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

## Interfaces on main at 375c27fd

- Routes: `impl/backend/api_v2.py` already lists `"api_detail"` in `MODULES`. `_load_routes` imports `impl.backend.api_detail` and reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets one `req` dict (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. Because an ImportError is skipped silently, test `import impl.backend.api_detail` directly as well as through the registry. Don't edit api_v2.py.
- Error and empty screens: with `LASSE_QA=1`, api_v2 serves `?_fault=500` (500) and `?_fault=empty` (an empty in-memory Store). Use them for the error and empty shots.
- Flag: your brief says new behavior sits behind a default-off flag but names none. `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), and `enabled()` raises ValueError on any other name, so you can't add one. Plan Auditor granted (b) at GATE-REVISE: use `ui_v2`, and name it in RESULT.
- License gate: `resolve_state`, `get_license_chip`, `render_clean_room_notice`, `summarize_for_card` from `impl/license_gate`. Repo schema `spec/schemas/repo.schema.json` sha256 676ab3184d6bb870fcbbadd1525d0f0480ce0722bbbd3f52591d9f2769469186; Paper schema sha256 6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0.
- Router: C1's router is not on main. Don't edit `impl/swipe-ui/src/app.js`, `impl/swipe-ui/src/index.js` or any other existing `impl/swipe-ui/src/` file. Put the screen in `impl/swipe-ui/src/detail/index.js` (C1 will import it for `#/detail/<id>`) and test it directly. Render "Generate handoff" as a link to `#/handoff/<paper_id>`; nothing serves that route yet. Plan Auditor granted (c) at GATE-REVISE: C4 depends on A2b only, and an untargeted `#/handoff` link is fine.
- Router contract: `spec/briefs/C1.md` (git blob 6c421148e14eeda9fb1bf9480b8a7f2061445738, sha256 ea70ceaeda687a74f6d297cf509629398dce156120d9ea0443666e390013a7a9) line 5 and its `#/detail/<id>` row (line 12), verbatim:

  ```text
- **Router contract (other units rely on it):** `app.js` fetches `GET /api/v2/flags` from `?api2=` (default `http://127.0.0.1:8001`). If `ui_v2` is false the v1 app runs unchanged. If true, hash routes lazy-import a module that exports `mount(rootEl, ctx)`, where `ctx = {api2, userId, navigate(hash), flags}`:
  | `#/detail/<id>` | `./detail/index.js` | C4 |
  ```

  detail/index.js must export mount(rootEl, ctx) with ctx = {api2, userId, navigate(hash), flags}; a test imports it and calls mount on a stub root.
- Capture with a standalone page and script inside your write list: swipe-ui/src/detail/harness.html (mounts detail/index.js with api2 pointing at api_v2 under LASSE_QA=1) and audit/data/C4/capture.mjs (headless Chrome over CDP, the same pattern as qa/u5-baseline-capture.mjs, read-only). Write manifest entries in C1's documented shape {screen: "detail", state, viewport, file, sha256}. Don't write anything under qa/.
- Write list: Plan Auditor's GATE-REVISE adds `impl/swipe-ui/src/detail/harness.html` and `audit/data/C4/capture.mjs` to your write list. They sit inside `impl/swipe-ui/src/detail/*` and `audit/data/C4/`, which D1 already treats as off-limits.
- Screens: RULINGS item 5 (quoted above) lets Verdict use the frozen U5 baseline shots as Phase C "before" references. Don't edit anything under `audit/data/U5/`.

## Open carry-forwards that are not yours

Verdict's A2b CONFIRM (receipts line 299) and B1 review left log-only items in files outside your brief: `impl/poller/openalex.py` (alias `rate_limits.BudgetExhausted`/`RequestBudget`), `impl/poller/links.py` (the `GITHUB_AUTH_CORE_PER_HOUR`/`GITHUB_UNAUTH_CORE_PER_HOUR` imports) and `impl/recommender/tests/test_embeddings.py` (`pytest.importorskip("torch")`). Don't fix them and don't touch those files; they stay pending with Plan Auditor.

---

## C4 Paper detail, repo view, and license/provenance badge
- **Scope:** the paper detail screen: abstract, links, repo cards (languages, license chip, clean-room notice), and provenance (each source with fetched_at).
- **Inputs:** A1 `Store`, `api_v2`; A2b Repo records (schema repo 676ab318); `impl/license_gate` (`resolve_state`, `get_license_chip`, `render_clean_room_notice`, `summarize_for_card`); C1 router (`#/detail/<id>` imports `./detail/index.js`).
- **Data shape (write first):** `GET /api/v2/papers/<id>` returns `{paper, repos: [{repo, state, badge, chip, code_actions[], clean_room_notice | null}], provenance: [{source, url, fetched_at}]}`. `state = resolve_state(repo.spdx)`. Badge text: allow is "ALLOWED", flag is "RESTRICTED", block is "UNKNOWN". `provenance` lists each non-null `paper.sources` entry.
- **Behavior:** code actions (copy clone URL, open repo files) render only when `code_actions` is non-empty. A flag repo shows the clean-room notice. A paper with no repo shows "No code linked". "Generate handoff" goes to `#/handoff/<paper_id>`.
- **Files (write only these):** `swipe-ui/src/detail/*`, `swipe-ui/tests/v2/c4_*.test.mjs`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `audit/data/C4/`.
- **Behavior tests:** the badge state equals `resolve_state` for MIT, GPL-3.0, null and NOASSERTION; code actions are hidden for flag and block; provenance lists exactly the non-null sources; unknown id gives 404.
- **Acceptance (each fails as stated):**
  - Toy: spdx null shows UNKNOWN with code actions hidden and PASSES; null showing ALLOWED, or any code action, FAILS.
  - Screens touched: detail in normal (repo with license), empty (paper with no repo) and error (500 plus Retry) at both viewports in `audit/data/C4/screens/manifest.json`. A missing entry or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A2b (and A1 through it). The screen is reachable once C1's router lands; build and test against the module directly before that.
- **Shares files with:** C6 (state hooks in `detail/*` after C4 closes). Never parallel with C6.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C4 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

