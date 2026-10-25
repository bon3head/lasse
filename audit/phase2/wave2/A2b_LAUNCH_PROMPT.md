# Lassë V2 unit A2b launch prompt

Repo: bon3head/lasse. Start from main at 17a25fc6. Create your own branch, `cursor/v2-a2b-repo-links`, and open a draft PR into main when you're done. The brief below (spec/briefs/A2b.md, sha256 42b6ab6dea7ef5c10efac52c151285d1faaaafde222d1bc291bda23a3e9f2426, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are 3 of 5; 4 running (A2a, A2b, B1 in parallel plus the U5 redo). You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 60-minute budget, and your model.

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you call is quoted verbatim.

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0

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
- Store.set_meta(paper_id, key, value_json: str) takes a string. Write meta values as canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect. Add a test that a stored openalex.cited_by_count round-trips to the same int.

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

---

## A2b Ingest repo links and metadata
- **Scope:** link papers to GitHub repos, store Repo records with their license state from `license_gate`, fill authors and citation counts from OpenAlex, and reuse the Semantic Scholar client. Papers with Code is not live (V0), so it is not used.
- **Inputs:** A1 `Store` and `flags`; schemas paper 6f71b048, repo 676ab318; `impl/license_gate/license_gate.py` (`resolve_license`, `resolve_state`, `allowed_code_actions`); `impl/poller/enrichment.py` (`SemanticScholarClient`); `impl/poller/rate_limits.py` (import only: `GithubRateLimits`, `WindowLimiter`, `RateLimiter`).
- **Limits (V0):** GitHub REST 5,000/h authenticated and 60/h unauthenticated (VERIFIED, already in `GithubRateLimits`). OpenAlex keyless 10 req/s (VERIFIED), but the keyless daily budget is UNVERIFIED, so use the ASSUMPTION cap of 1 req/s and at most 500 requests per run. HF Papers is UNVERIFIED, so use the ASSUMPTION cap of 1 request per 3 s and at most 100 per run. Log every assumption.
- **Data shape (write first):** Repo per schema. `license_state` is the `LicenseState` value (`allow`, `flag`, `block`); `block` is the plan's UNKNOWN (null, NOASSERTION or unrecognized SPDX). Paper updates: `repo_ids`, `sources.openalex`, `sources.s2`, and `authors` only when empty. Citation counts go to store meta: `openalex.cited_by_count`, `s2.citation_count`. Run log lines use the A2a shape with `source` in {"github", "openalex", "s2", "hf"}.
- **Behavior:** repo candidates come from HF `githubRepo` and from `github.com/<owner>/<name>` links in the arXiv abstract or comment. Each candidate gets one `GET /repos/{owner}/{repo}`, then `resolve_license(payload)`; follow GitHub's rename redirect to the new owner/name. Behind flag `ingest_v2`. Do not edit `rate_limits.py`; build OpenAlex and HF limiters in your own files from its classes.
- **Files (write only these):** `impl/poller/enrichment.py`, `impl/poller/links.py`, `impl/poller/openalex.py`, `impl/poller/fixtures/a2b_*.json`, `impl/poller/tests/test_a2b_links.py`, `audit/data/A2b/`.
- **Behavior tests (no network):** a fixture paper with a known repo is linked and a valid Repo is stored; MIT is `allow` with code actions; GPL-3.0 is `flag` with none; null and NOASSERTION are `block` with none; the GitHub and OpenAlex budget stops trip at the cap; OpenAlex fills empty authors only; existing `impl/poller/tests` and `impl/license_gate` tests pass.
- **Acceptance (each fails as stated):**
  - Toy: a repo with spdx MIT is `allow` and PASSES. A repo with spdx null is `block` with `allowed_code_actions == []` and PASSES; if it shows `allow` or any code action, it FAILS.
  - Budget: with cap N the fake fetcher sees exactly N calls. N+1 FAILS.
  - Integrity: every stored Repo and updated Paper validates. Any invalid record FAILS.
  - Phase A artifact: `audit/data/A2b/run_log_sample.jsonl` from one live flag-on run (caps of 2 per source), hashed in `audit/data/A2b/manifest.json`, or a `gaps[]` entry if there is no network. A fabricated log FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, V0.
- **Shares files with:** none (it imports A2a's `rate_limits.py` without editing it, so it may run in parallel with A2a).
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase A close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=A2b | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

