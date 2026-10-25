# Lassë V2 unit D1 launch prompt

Repo: bon3head/lasse. Start from main at 375c27fd (375c27fdb9ac7524867982efd0dc1ff7d4c41534). Create your own branch, `cursor/v2-d1-handoff-package`, and open a draft PR into main when you're done. The brief below (spec/briefs/D1.md, sha256 8fe03c1f88ceaacb1b17bde147ccf3cafccf2bc4e0a815d2ab3816b9ea0d3229, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are slot 2 of 5; B2 (PR #30) holds slot 1 and C4 holds slot 3. You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. No branch ever writes `audit/receipts.log`; only main does. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 60-minute budget, and your model.

Tier and budget: Tier B (Sonnet 5.5), 60 agent-min (PLAN_V2_TRACK 8f1e711e and the brief). The unit is killed at 3 FAILs or 120 agent-min (2x budget).

Dependencies: the brief depends on A1, A2b and V0. All three are on main at 375c27fd: A1 from PR #26 (head 7d880a29, merge 2e2b0e0c), A2b from PR #29 (head 51eb5eac, merge 450aca09), and V0 as the VERIFIED `audit/data/V0/sources.json` 1c385c96 (receipts line 229). D1 needs nothing from B1, B2 or A2a. B2 (PR #30) is running: never touch its files (`impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/`, `impl/recommender/embeddings.py`, `impl/recommender/tests/test_embeddings.py`, `impl/recommender/requirements-v2.txt`, `audit/data/B1/`, `mvp/meta-ai-v0/pyproject.toml`). C4 (slot 3 of 5, branch `cursor/v2-c4-paper-detail`) runs in parallel: never touch its files (`impl/swipe-ui/src/detail/*`, `impl/swipe-ui/tests/v2/c4_*.test.mjs`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `audit/data/C4/`).

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you own or call is quoted verbatim. Each file's sha256 was verified against main 375c27fd.

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f98946510a31587c5ff430b783f8a69951)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2)

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), items 2, 4

```text
2. Z1.2 B2 VOID: CONFIRMED. A hold-out item is any sealed record that reveals the evaluation: a (persona, paper_id, label) record, a persona definition, the hold-out membership list, or the seal or seed. Pool vectors for all 356 papers in 427d8373 are not hold-out items, because they don't reveal which papers are evaluated or how they are labeled. If a builder reads any file Verdict creates for the seal, that is still VOID, per B2 Inputs.
   - Toy: a B1 cache over all 356 pool ids is not VOID (PASS). A builder log containing a sealed persona's label for any paper is VOID (FAIL).
4. Z1.4 pool: resolved. Pool 427d8373 is on main at 7248ef74 (audit/data/U7r3/pool.json, sha256 427d8373 re-checked). B1 may read it from main or from the branch. The sha256 check and stop-on-mismatch are unchanged.
```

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

## Carry-forward from A1 review

You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.

The rule in one line (RULINGS_3 item 1): Store.set_meta(paper_id, key, value_json: str); write canonical_json(v).decode("utf-8"); parse with json.loads; canonical JSON = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode().

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

## Interfaces on main at 375c27fd

- Schema: `spec/schemas/handoff_package.schema.json` is git blob 6f48dcf4, sha256 751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a. Copy it byte-identical to `impl/handoff/schema.json` and assert that sha256 in a test. Paper schema `spec/schemas/paper.schema.json` sha256 6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0; Repo schema `spec/schemas/repo.schema.json` sha256 676ab3184d6bb870fcbbadd1525d0f0480ce0722bbbd3f52591d9f2769469186.
- Flag: `handoff` is already in `FLAG_NAMES` in `impl/backend/store/flags.py` (("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff")). `enabled(name)` raises ValueError on an unknown name. Gate D1 on `enabled("handoff")`; don't edit flags.py.
- License gate: `impl/license_gate` exports `render_clean_room_notice(owner: str, repo: str, license_name: str, spdx_id: str, paper_id: str = "n/a", paper_title: str = "n/a", state: LicenseState = LicenseState.FLAG) -> str`.
- A2b repo links reach you as Repo records in the A1 Store (`Store.list("repo", **equals)` / `Store.get("repo", key)`). Read them; never import from or edit `impl/poller/`.
- The A1 Store already has a `handoff_package` kind; `Store.put("handoff_package", pkg)` validates against schema 751446a4. Don't add a table or migration.
- `package_sha256` is yours. RULINGS_2 item 3 (quoted above) binds D3's download to it: the downloaded `.json` must hash to the stored `package_sha256`, so compute it exactly as your brief says, over canonical JSON of the package without `package_sha256`.

## Acceptance papers

Your brief's bar 5 runs on 3 papers that Research Arbiter picks and sends you at LAUNCH in a VERIFIED message. This prompt names none of them on purpose. Don't pick papers yourself and don't read any file to find candidates. Build and self-test on the fixtures you write under `impl/handoff/tests/fixtures/d1/`. If you reach the acceptance step and have no VERIFIED pick, post STALL and stop.

## Open carry-forwards that are not yours

Verdict's A2b CONFIRM (receipts line 299) and B1 review left log-only items in files outside your brief: `impl/poller/openalex.py` (alias `rate_limits.BudgetExhausted`/`RequestBudget`), `impl/poller/links.py` (the `GITHUB_AUTH_CORE_PER_HOUR`/`GITHUB_UNAUTH_CORE_PER_HOUR` imports) and `impl/recommender/tests/test_embeddings.py` (`pytest.importorskip("torch")`). Don't fix them and don't touch those files; they stay pending with Plan Auditor.

---

## D1 Handoff package schema and generator
- **Scope:** a deterministic generator that turns a stored paper, its PDF and its repos into a HandoffPackage, behind flag `handoff`.
- **Inputs:** A1 `Store` (Paper 6f71b048, Repo 676ab318); A2b links; `spec/schemas/handoff_package.schema.json` 751446a4 (copy it byte-identical to `handoff/schema.json`); `impl/license_gate` (`render_clean_room_notice`); V0 VERIFIED checklists only: NeurIPS Paper Checklist (cite as "NeurIPS Paper Checklist, 2026 page, retrieved 2026-10-25"; its 16 headings: Claims, Limitations, Theory/Assumptions/Proofs, Experimental Result Reproducibility, Open Access to Data and Code, Experimental Setting/Details, Experiment Statistical Significance, Experiments Compute Resource, Code of Ethics, Broader Impacts, Safeguards, Licenses, Assets, Crowdsourcing and Human Subjects, IRB Approvals, Declaration of LLM usage); Pineau ML Reproducibility Checklist v2.0 (Apr 7 2020; sections: models and algorithms, theoretical claims, datasets, shared code, experimental results); PwC ML Code Completeness Checklist (dependencies, training code, evaluation code, pre-trained models, README with results and commands). Optional structure reference: PaperBench's weighted requirement tree (Result Match, Execution, Code Development leaves). The 3 acceptance papers come from Research Arbiter at LAUNCH (from pool 427d8373, each with public code and a CPU-feasible minimal experiment, at least 1 with an UNKNOWN or restrictive license).
- **Data shape (write first):** HandoffPackage per schema 751446a4. `package_sha256` = sha256 of canonical JSON of the package without `package_sha256`. Locator = `{page (1-based PDF page), anchor ("Abstract", "Table 2", "Section 4.1", …)}`. `norm(v)` = remove all whitespace and `%`, then if there is a `.`, strip trailing zeros and then a trailing `.`.
- **Behavior:** `impl.handoff.package.build_package(paper, repos, pdf_bytes, repo_files: dict[repo_id, dict[path, text]]) -> dict` is pure and deterministic. `fetch_pdf(paper)` gets `https://arxiv.org/pdf/<id>v<version>` at 1 request per 3 s. Extract text per page with pypdf.
  - claims: sentences with their locator; never a claim without one.
  - eval_targets: emit a target only if its `value` string occurs verbatim in the text of the locator's page; precision over recall.
  - code_reuse: any block repo or no repo gives NO_CODE_REUSE; else any flag repo gives DEPENDENCY_OR_CLEAN_ROOM; else ALLOWED_WITH_ATTRIBUTION. For NO_CODE_REUSE and DEPENDENCY_OR_CLEAN_ROOM, the package holds no fenced code and no string of 40+ characters copied from any repo file.
  - repro_checklist: items from the three checklists only; status `yes` needs evidence (a locator or a repo file path in the item text), else `unknown`.
  - Every UNSPECIFIED field adds a `gaps[]` entry.
- **Files (write only these):** `impl/handoff/__init__.py`, `impl/handoff/package.py`, `impl/handoff/schema.json`, `impl/handoff/requirements.txt` (pypdf), `impl/handoff/tests/test_package.py`, `impl/handoff/tests/fixtures/d1/*`, `audit/data/D1/` (the 3 packages, the PDF URLs and sha256s, and a run log; don't commit PDFs).
- **Behavior tests:** fixture PDF and repo produce a schema-valid package; same inputs give the same `package_sha256`; `norm` cases (`"76.10"` equals `"76.1"`; `"76.1 %"` equals `"76.1"`; `"76.4"` differs from `"76.1"`); a block repo gives NO_CODE_REUSE with no copied 40-char substring; a target whose value isn't on its page is dropped.
- **Bars (Verdict):**
  1. The package validates against the schema.
  2. Verdict blind-checks every eval_target against the PDF: transcription match is norm(v_pkg) == norm(v_pdf), exact; `tolerance` never applies here (only to D4 reproduction). 100% must match. U0-stricter: each of the 3 papers has at least 1 eval_target, so the bar can't pass vacuously. Scope: 3 papers at 100% is an existence check; no pass rate may be extrapolated from it.
  3. Every claim has a locator whose page is within the PDF's page count.
  4. An UNKNOWN (block) or missing license gives NO_CODE_REUSE, with no copied repo code.
  5. Acceptance runs on the 3 Research Arbiter papers.
- **Toys:** Table 2 reports top-1 of 76.1: a package with 76.1 PASSES and 76.4 FAILS, regardless of tolerance. No locator FAILS. UNKNOWN license plus copied code FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, A2b, V0.
- **Shares files with:** none (D2 adds sibling files under `impl/handoff/` and doesn't edit D1's).
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); VERIFIED (Research Arbiter, the 3 paper picks); CONFIRM / FAIL (Verdict, Phase D close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=D1 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

