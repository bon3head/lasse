# Lassë V2 unit A2a launch prompt

Repo: bon3head/lasse. Start from main at 17a25fc6. Create your own branch, `cursor/v2-a2a-ingest-arxiv-hf`, and open a draft PR into main when you're done. The brief below (spec/briefs/A2a.md, sha256 73a54a9ba1b84ed51921dccd4800586df85b84e5d39c3b43b977060412890133, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are 2 of 5; 4 running (A2a, A2b, B1 in parallel plus the U5 redo). You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 60-minute budget, and your model.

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

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

---

## A2a Ingest from arXiv and HF Papers
- **Scope:** a daily pull of arXiv and HF Papers into the A1 store as Paper records, with dedup by arXiv id plus version, merged HF fields, a request budget, and a run log. Extend `poller/`; don't replace it.
- **Inputs:** A1 `Store` and `flags`; schema paper 6f71b048; `impl/poller/poller.py` (`ArxivPoller`, `parse_atom_feed`, `Deduplicator`), `impl/poller/rate_limits.py`, `impl/poller/fixtures/sample_atom.xml`; read-only reference `impl/backend/pipeline.py` `HfPapers.daily` (HF endpoint `https://huggingface.co/api/daily_papers`, field `githubRepo`).
- **Limits (V0):** arXiv 1 request per 3 s, single connection (VERIFIED). HF Hub API bucket is VERIFIED, but HF Papers-specific limits are UNVERIFIED, so use the ASSUMPTION cap of 1 request per 3 s and at most 100 requests per run, and write it into the run log's `assumptions[]`.
- **Data shape (write first):** Paper per schema. `listed_at` = arXiv published time. `sources.arxiv` / `sources.hf` = {url, fetched_at}. `repo_ids` gets HF `githubRepo` normalized to owner/name. `ingest_sha256` = sha256 of canonical JSON of the record with `ingest_sha256` and `embedding_ref` removed. Run log, one JSON line per source per run, appended to `$LASSE_HOME/ingest_runs.jsonl` (default `~/.lasse/`): `{run_id, source: "arxiv"|"hf", started_at, finished_at, requests, request_cap, min_interval_s, stopped_by_budget, papers_new, papers_dup, assumptions[]}`.
- **Behavior:** `python -m impl.poller.ingest_v2 --db PATH --arxiv-max-requests N --hf-max-requests M` exits 2 with a message unless flag `ingest_v2` is on. Dedup key is (id, version): the same pair twice stores 1 record; a higher version replaces the stored record. On merge, arXiv wins for title, authors and abstract; HF adds `sources.hf` and repo ids. The budget object refuses request cap+1 before it is sent. Existing public names in `rate_limits.py` stay (A2b imports them); you may add a `RequestBudget` class there.
- **Files (write only these):** `impl/poller/poller.py`, `impl/poller/rate_limits.py`, `impl/poller/hf_papers.py`, `impl/poller/ingest_v2.py`, `impl/poller/fixtures/hf_daily_papers.json`, `impl/poller/tests/test_a2a_ingest.py`, `audit/data/A2a/`.
- **Behavior tests (no network; inject the fetcher and clock):** fixture Atom + HF feeds ingest and validate; dedup; version replace; HF merge; the budget stop at the cap; the 3 s arXiv spacing on a fake clock; a run-log line written with the right counts; existing `impl/poller/tests` pass.
- **Acceptance (each fails as stated):**
  - Dedup toy: a fixture with the same paper twice ingests 1 record and PASSES; 2 records FAIL.
  - Budget toy: with cap N the fake fetcher sees exactly N calls and `stopped_by_budget` is true, so it PASSES; N+1 calls FAIL.
  - Spacing: every gap between consecutive arXiv requests is at least 3.0 s on the fake clock. Any smaller gap FAILS.
  - Integrity: every stored Paper validates and its `ingest_sha256` recomputes. Any mismatch FAILS.
  - Phase A artifact: `audit/data/A2a/run_log_sample.jsonl` from one live flag-on run with caps of 2 requests per source, plus its sha256 in `audit/data/A2a/manifest.json`. If the box has no network, record that in `gaps[]` of the manifest instead of faking a log; Verdict re-runs. A fabricated log FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, V0.
- **Shares files with:** none. A2b imports `rate_limits.py` read-only, so A2a and A2b may run in parallel.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase A close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=A2a | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

