# Lassë V2 unit D2 launch prompt

Repo: bon3head/lasse. Start from main at b3ea11cf (b3ea11cf52149fc58983cbee9b39e49b775b547a). Create your own branch, `cursor/v2-d2-env-adapter`, and open a draft PR into main when you're done. The brief below (spec/briefs/D2.md, sha256 0a44628df95deae820fe739d511901dbf6a748836898f2815022444a64b83ef9, from SPEC_V2 73cb396f) is your whole task. Before you start, check three hashes and stop with a STALL note in the PR if any of them differs: this prompt file must hash to the `prompt=` sha256 in your LAUNCH message; the inbound handoff packet `D2_handoff.json` that comes with the LAUNCH must hash to ca6cf7bcd3ca37d918e354733c15be30c218710093d875095418b86536d36bff (generated_at 2026-10-25T21:58:12Z); and the brief file on main must hash to the brief sha256 above. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are slot 2 of 5; B2 (PR #30) holds slot 1 and C4 holds slot 3. You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. No branch ever writes `audit/receipts.log`; only main does. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 60-minute budget, and your model.

Tier and budget: Tier A (Opus 5.5 or GPT-5.6 Sol, high effort), 60 agent-min (PLAN_V2_TRACK 8f1e711e and the brief). Run as claude-opus-5-5 at high effort. The unit is killed at 3 FAILs or 120 agent-min (2x budget).

Dependencies: the brief depends on D1 only. D1 is merged: PR #31 (head e9628a03) went into main at f1fef5d7 (Verdict CONFIRM, receipts line 328), and main b3ea11cf adds only receipts after that merge. D1 has closed, so its files are read-only to you: import from `impl.handoff`, never edit `impl/handoff/__init__.py`, `impl/handoff/package.py`, `impl/handoff/schema.json`, `impl/handoff/requirements.txt`, `impl/handoff/tests/test_package.py`, `impl/handoff/tests/fixtures/d1/*`, `audit/data/D1/`. D1's outbound packet `audit/data/D1_handoff.json` on main is sha256 1101ed1068f61372caca40abf2aa040086691daadebdfcd2cc9ae9406e3187fc (git blob 993f7b352046bb5d25fbce89d95ee280ef73b219). D2 needs nothing from B1, B2, C4 or A2a. B2 (PR #30) is running: never touch its files (`impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/`, `impl/recommender/embeddings.py`, `impl/recommender/tests/test_embeddings.py`, `impl/recommender/requirements-v2.txt`, `audit/data/B1/`, `mvp/meta-ai-v0/pyproject.toml`). C4 (slot 3 of 5, branch `cursor/v2-c4-paper-detail`) is cleared to run in parallel: never touch its files (`impl/swipe-ui/src/detail/*`, `impl/swipe-ui/tests/v2/c4_*.test.mjs`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `audit/data/C4/`).

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you own or call is quoted verbatim. Each file's sha256 was verified against main b3ea11cf.

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)
- `audit/phase1/U0_GATE_RULINGS_4.md` sha256 7cf4bbc5d83559dbc96d246bbe9382cac47cde88d101b2a33bf2cf23b80b466c (git blob 055c92c005cef2566cd1b6f7ecb81be8926d2eae)

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b): no items

No item in this file names D2 or an interface D2 owns or calls.

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), items 2, 3

```text
2. C2 event_id idempotency (log-only; schema swipe_event a5f41aad is unchanged, and it has additionalProperties false). event_id is not stored in the SwipeEvent doc.
   - C2 records it through the A1 Store meta API: set_meta(paper_id, "event_id:<uuid>", {"feed_id", "rank"}).
   - It checks get_meta before writing a SwipeEvent.
   - Toy: the same event_id posted twice writes 1 SwipeEvent and 1 meta row (PASS). It FAILS if it writes 2 events, or if event_id appears in a SwipeEvent doc (which also fails schema validation).
3. D3 download body (log-only; schema handoff_package 751446a4 is unchanged). The .json download is the package's hash body: the package without package_sha256, so its sha256 equals package_sha256. It is not a HandoffPackage instance and has no schema-validation bar. The stored package keeps package_sha256 and validates as before.
   - Toy: the download's sha256 equals package_sha256 and the stored package validates (PASS). A download with package_sha256 embedded whose sha256 still equals package_sha256 is impossible, so a claim of one FAILS.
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

### `audit/phase1/U0_GATE_RULINGS_4.md` (7cf4bbc5): no items

No item in this file names D2 or an interface D2 owns or calls.

## Carry-forward from A1 review

You may read or write the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.

The rule in one line (RULINGS_3 item 1): Store.set_meta(paper_id, key, value_json: str); write canonical_json(v).decode("utf-8"); parse with json.loads; canonical JSON = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode().

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

## Carry-forward from D1 review

Verdict's D1 CONFIRM (receipts line 328) carries this forward to you, verbatim:

D1's extractor (impl/handoff/package.py) was tuned on the same 3 acceptance PDFs it was evaluated on. It is an existence check only; its precision and recall on unseen papers are unmeasured. Do not treat it as validated, do not cite D1's bar-5 result as accuracy evidence, and if D2 depends on extraction quality, measure it on papers other than 2610.06679v1, 2610.13118v1 and 2610.05879v1 and report the numbers.

Your bars score detection and rendering, not extraction. Self-test on `build_package` output for your own fixtures. If any D2 result you report depends on extraction quality, report that dependence and the numbers measured on other papers.

## Interfaces on main at b3ea11cf

- D1 package API: `impl/handoff/__init__.py` (git blob 2ea61961) exports `build_package`, `canonical_json`, `fetch_pdf`, `fetch_repo_files`, `generate_package`, `norm`. `build_package(paper: Mapping[str, Any], repos: Sequence[Mapping[str, Any]], pdf_bytes: bytes, repo_files: Mapping[str, Mapping[str, str]]) -> Dict[str, Any]` returns the HandoffPackage dict. `generate_package(store: Any, paper_id: str, pdf_fetcher: Callable[[Mapping[str, Any]], bytes] = fetch_pdf, files_fetcher: Callable[[Mapping[str, Any]], Dict[str, str]] = fetch_repo_files) -> Dict[str, Any]` is gated on `enabled("handoff")` and stores through `Store.put("handoff_package", package)`. Call these; don't change them.
- Schema: `impl/handoff/schema.json` (git blob 6f48dcf4) is byte-identical to `spec/schemas/handoff_package.schema.json` sha256 751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a.
- `package_sha256`: D1's `package_hash()` computes it over canonical JSON of the package without `package_sha256`. RULINGS_2 item 3 (quoted above) binds D3's download to it. Copy it unchanged into the template header and into RenderedPrompt.package_sha256; never recompute it another way.
- Flag: your brief says new behavior sits behind a default-off flag but names none. `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), and `enabled()` raises ValueError on any other name, so you can't add one. Use `handoff`, the flag D1 uses and D3's brief names. This choice is put to Plan Auditor at the launch gate; if the gate names another flag, follow the gate. Name the flag in RESULT, and don't edit flags.py.
- Agent choice: the brief's default comes from `settings.default_agent`, which C5 owns (SPEC_V2 line 230 sets `default_agent: "generic"`). C5 is not on main and there is no settings module. Take the agent as an explicit argument that defaults to `"generic"`. Don't create or import a settings module; D3 wires the setting in.
- D3 owns CLI and deep-link strings (your brief says so). D3's brief consumes your `detect` and `render`, so keep their signatures stable and document them in RESULT.

## Acceptance repos

Bar 3 runs on R >= 6 real repos that Verdict picks and labels. This prompt names none of them on purpose. Don't pick repos yourself, and don't read any file to find candidates. Build and self-test on the fixture trees you write under `impl/handoff/tests/fixtures/repos/`.

## Blindness

Don't pass NOMINATIONS.md, /workspace/hp-reseal/raw/, Research Arbiter's message, or any nominee id or title to a builder, persona, or judge. Don't add any nominee to the pool or the fixtures. Never read or reference those sources yourself.

## Inbound handoff packet

`D2_handoff.json` (fleet-handoff/1.0, inbound, generated_at 2026-10-25T21:58:12Z, sha256 ca6cf7bcd3ca37d918e354733c15be30c218710093d875095418b86536d36bff) comes with your LAUNCH. It records base main b3ea11cf, the D1 merge f1fef5d7, D1's packet hash, the receipts lines this prompt relies on, the RULINGS file hashes, the files you must not touch, and the open findings. Check its sha256 first (see the top of this prompt), then read it. Its `prep_gaps` list says which choices above are still open for the gate.

## Open carry-forwards that are not yours

Verdict's A2b CONFIRM (receipts line 299) and B1 review left log-only items in files outside your brief: `impl/poller/openalex.py` (alias `rate_limits.BudgetExhausted`/`RequestBudget`), `impl/poller/links.py` (the `GITHUB_AUTH_CORE_PER_HOUR`/`GITHUB_UNAUTH_CORE_PER_HOUR` imports) and `impl/recommender/tests/test_embeddings.py` (`pytest.importorskip("torch")`). Don't fix them and don't touch those files; they stay pending with Plan Auditor.

---

## D2 Target environment and agent adapter
- **Scope:** deterministic environment detection from a local repo's files, and one rendered prompt per agent (Cursor, Claude Code, Codex, generic) from a HandoffPackage. Only format and tool instructions vary by agent.
- **Inputs:** D1 `build_package` output (schema 751446a4); a local repo path (or none); the agent choice (default from `settings.default_agent`).
- **Data shape (write first):** Detection = `{language, package_manager, test_runner, ci, deps[], gaps[]}`, each field a string or null; every null field adds its name to `gaps[]`. RenderedPrompt = `{package_sha256, agent, detection, text, text_sha256}`.
- **Detection rules (files only; no network, no code execution; first match wins):**
  - language: `pyproject.toml`/`setup.py`/`requirements*.txt` → python; `package.json` → javascript (typescript if `tsconfig.json`); `Cargo.toml` → rust; `go.mod` → go; `pom.xml`/`build.gradle*` → java.
  - package_manager: `uv.lock` → uv; `poetry.lock` → poetry; `requirements*.txt` or `setup.py` → pip; `pnpm-lock.yaml` → pnpm; `yarn.lock` → yarn; `package-lock.json` → npm; `Cargo.toml` → cargo; `go.mod` → go; `pom.xml` → maven; `build.gradle*` → gradle.
  - test_runner: pytest if `pytest` is a declared dependency, `[tool.pytest*]` exists, or `pytest.ini`/`conftest.py` exists; for `package.json`, the `scripts.test` command names jest, vitest, mocha or `node --test`; `cargo test` for rust; `go test` for go; else null.
  - ci: `.github/workflows/*.y*ml` → github_actions; `.gitlab-ci.yml` → gitlab; `.circleci/config.yml` → circleci; else null.
  - deps: declared top-level dependency names, sorted.
- **Render:** templates `impl/handoff/templates/<agent>.md` with fixed section order: header with `package_sha256`; Paper; Claims, Eval targets and Provenance, each as a fenced block tagged `lasse:claims`, `lasse:eval_targets`, `lasse:provenance` holding canonical JSON; Minimal experiment; Environment (detection and gaps); Agent instructions (the only agent-specific block). No timestamps, no randomness. No CLI or deep-link strings (D3 owns those).
- **Files (write only these):** `impl/handoff/detect.py`, `impl/handoff/render.py`, `impl/handoff/templates/*`, `impl/handoff/tests/test_detect.py`, `impl/handoff/tests/test_render.py`, `impl/handoff/tests/fixtures/repos/*` (at least 6 fixture trees: 2 Python, 2 non-Python, 2 with no test runner), `audit/data/D2/`.
- **Behavior tests:** each fixture tree's Detection equals its expected JSON; two renders are byte-identical; the three tagged blocks are byte-identical across the 4 agents; a no-runner tree has `test_runner: null` and `"test_runner"` in gaps.
- **Bars (Verdict):**
  1. The same inputs give a byte-identical prompt.
  2. Claims, eval_targets and provenance are identical across agents (byte diff of the tagged blocks).
  3. Detection is scored per repo over R >= 6 distinct real repos that Verdict picks and labels: at least 2 Python, 2 non-Python, and 2 with no detectable test runner (those must populate gaps[]). 100% of labeled fields must be correct. Bars 1 and 2 cover the agent axis.
- **Toy:** pyproject plus pytest is detected as python/pytest and PASSES. With pytest removed, detection still saying pytest FAILS. Agent prompts with differing eval_targets FAIL.
- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).
- **Budget:** 60 agent-min.
- **Depends on:** D1.
- **Shares files with:** none (it adds sibling files under `impl/handoff/`; D1 has closed).
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase D close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=D2 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

