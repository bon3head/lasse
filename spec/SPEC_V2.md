# Lassë v2 detailed spec (SPEC_V2, unit U0)

Written by V2 U0 (claude-opus-5-5, Tier A), launched by Lingxi at 2:38 PM ET Oct 25 2026, start eb38f5a7. This is a spec, not code.

Bound inputs (sha256 verified at start):

| Input | sha256 |
|---|---|
| audit/phase1/PLAN_V2_TRACK.md (v2.3 FROZEN) | 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4 |
| audit/phase1/PLAN_V2_AMENDMENT_1.md | 5a0a6cd37cadc41b6189f0594be05ca90e267a669ecd3f8e0a66c5a78d42455b |
| audit/phase1/PLAN_V2_AMENDMENT_2.md | a49d8b5bf4ae71e62b8d29918a26d012b3759b6602963c14c5e2ebd20e2916d0 |
| audit/phase1/PLAN_V2_AMENDMENT_3.md | 46ec1b9fc79a8082c8438ce7cc415311883919963b483d4d1639a55bdf17be3a |
| audit/data/V0/sources.json | 1c385c96fd4f1df543f0fc293dc9d6d4223e1ed255864528e7fa43fb97a6226c |
| audit/data/X0/stats_check.md | c1c3a2e4ac44ecae421f35b11a5402b73cedcfa992f80c26be71db383eb17e94 |

Precedence: AMENDMENT_3 > AMENDMENT_2 > AMENDMENT_1 > PLAN_V2_TRACK; V0 and X0 bind only as folded into the amendments. Bars below are the plan's text, the amendment's replacement, or stricter; each stricter item is marked "U0-stricter" and listed in Z1.

How to use: each `## <ID>` section from V0 to E is one complete unit brief. Lingxi hands a builder only its own section, byte-identical to `spec/briefs/<ID>.md`. The launch check compares that file's sha256 with table Z3. A section's text is every byte from its `## <ID> ` heading line up to, not including, the next line that starts with `## ` (UTF-8, LF). Sections Z1 to Z3 are for Plan Auditor, Lingxi and Verdict only and never go to builders.

Shared schemas (JSON Schema 2020-12, under `spec/schemas/`; full hashes in Z3): paper 6f71b048, repo 676ab318, user_profile 15099166, swipe_event a5f41aad, feed e04c6df5, handoff_package 751446a4, handoff_outcome 05563062.

## V0 Source verification (DONE)
- **Scope:** record only. Research Arbiter verified sources once. Nothing to build.
- **Inputs:** the plan's V0 list.
- **Data shape:** `audit/data/V0/sources.json` = {meta, items[{id, name, claims[{claim, verdict, value, quote, url, spdx, spdx_source}], notes}]}.
- **Files:** `audit/data/V0/sources.json` (sha256 1c385c96…, committed 636dca1).
- **Result (binding via AMENDMENT_1):** SPECTER2 = allenai/specter2_base + allenai/specter2 proximity adapter (Apache-2.0), alternative SciNCL (MIT); input title + sep_token + abstract, max_length 512. NeurIPS Paper Checklist (no version number VERIFIED) and Pineau ML Reproducibility Checklist v2.0 (Apr 7 2020); no ICML checklist. PwC ML Code Completeness Checklist (5 items, MIT). ACM Artifact Review and Badging v1.1 (Aug 24 2020). PaperBench rubric structure (openai/frontier-evals, MIT). Papers with Code is not live. Limits: arXiv 1 request per 3 s, single connection; GitHub 5,000/h authenticated; OpenAlex keyless 10 req/s; HF Papers limits and the OpenAlex keyless daily budget UNVERIFIED. Handoff formats: `cursor://anysphere.cursor-deeplink/prompt?text=`, `agent -p`, `claude -p`, `codex exec`.
- **Behavior tests:** none (done).
- **Acceptance:** Toy: an item with no primary URL marked VERIFIED FAILS; an item whose primary URL states the fact, marked VERIFIED, PASSES. Receipt: VERIFIED, 2:33 PM ET.
- **Tier:** fleet bot (Research Arbiter); not a builder, outside the cap.
- **Budget:** 20 min (Arbiter). Used per receipts.
- **Depends on:** none.
- **Shares files with:** none.
- **Messages:** VERIFIED / UNVERIFIED (Research Arbiter); COMMITTED (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=V0 | ref=<sha8>`.

## X0 Statistics check (CLOSED)
- **Scope:** record only. Axiom checked the B2, B3, D1, D2 and screenshot bars once.
- **Inputs:** PLAN_V2_TRACK 8f1e711e bars; U2B2_DQ_SPEC_v2.md f57a7843.
- **Data shape:** `audit/data/X0/stats_check.md`, a per-bar SOUND/FIX table with fixes as math.
- **Files:** `audit/data/X0/stats_check.md` (sha256 c1c3a2e4…, committed 1e360d54).
- **Result:** METRIC-BAD with 5 FIX bars, folded into the plan by AMENDMENT_2 a49d8b5b and AMENDMENT_3 46ec1b9f. Grok Bot logged "X0 close" at 2:39 PM ET from Axiom's conditional 2:36 PM text. No Axiom-stamped METRIC-OK line exists in receipts (see Z1).
- **Behavior tests:** none (done).
- **Acceptance:** Toy: a bar whose toy can't fail, marked SOUND, FAILS the check; a bar with a both-ways toy and a correct bootstrap, marked SOUND, PASSES.
- **Tier:** fleet bot (Axiom); outside the cap.
- **Budget:** one pass (Axiom).
- **Depends on:** none.
- **Shares files with:** none.
- **Messages:** METRIC-OK / METRIC-BAD (Axiom); COMMITTED (Grok Bot). Stamp as in V0 with unit=X0.

## U0 Detailed spec (this document)
- **Scope:** write SPEC_V2.md, the JSON Schemas for the 7 core shapes, one brief file per unit, and the adapter-active CPU re-measure required by AMENDMENT_1. No product code.
- **Inputs:** the six bound inputs above; main at eb38f5a7; audit/phase1/RECSYS_SPEC.md (c130b918); the code under `mvp/meta-ai-v0/impl/`.
- **Data shape:** `spec/schemas/*.schema.json` (7 files); `spec/briefs/<ID>.md` = exact section bytes; `audit/phase1/U0_cpu_measure/results.json`.
- **Files:** `spec/SPEC_V2.md`, `spec/schemas/*`, `spec/briefs/*`, `audit/phase1/U0_cpu_measure/*`.
- **CPU re-measure (MEASURED_ON_BOX, not a source claim):** specter2_base with the proximity adapter active (`active_adapters = Stack[proximity]`), 400 synthetic docs, batch 16, max_length 512, 4 vCPU, torch 2.14.1+cpu: 24.2 s, re-run 21.7 s, identical vector hash. Adapter on vs off max abs difference 1.16. Batch 1 vs batch 16 differ by up to 2.9e-6, so byte-stable caching needs batch size 1. SciNCL: 22.0 s.
- **Behavior tests (Plan Auditor):** (1) every unit section has inputs, data shape, files, behavior tests, acceptance with a both-ways toy, budget and dependencies; (2) every bar equals the plan/amendment text or is stricter; (3) every citation is V0 VERIFIED; (4) `sha256sum spec/briefs/<ID>.md` equals table Z3.
- **Acceptance:** Plan Auditor GATE-PASS on the SPEC_V2.md sha256. Toy: a section missing its toy FAILS; a section that loosens the B2 LB95 > 0 bar FAILS; a complete section matching the plan PASSES.
- **Tier:** A (claude-opus-5-5).
- **Budget:** 90 agent-min.
- **Depends on:** V0, X0.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor); COMMITTED / HOLD (Grok Bot). Stamp with unit=U0, ref = SPEC_V2.md sha8.

## A1 Store and schemas
- **Scope:** a local SQLite store for the 7 core shapes with JSON Schema validation, the feature-flag helper, and the v2 HTTP route registry every later backend unit plugs into. v1 files stay untouched.
- **Inputs:** `spec/schemas/*.schema.json`: paper 6f71b048, repo 676ab318, user_profile 15099166, swipe_event a5f41aad, feed e04c6df5, handoff_package 751446a4, handoff_outcome 05563062 (verify sha256 before use). Read-only reference: `impl/backend/pipeline.py` (`PaperStore`), `impl/backend/api.py` (stdlib HTTP server style).
- **Data shape (write first):** kinds and keys: `paper` (id), `repo` (id), `user_profile` (user_id), `swipe_event` (append-only; autoincrement), `feed` (feed_id), `handoff_package` (package_sha256), `handoff_outcome` (unique (package_sha256, user_id)), plus `meta` (paper_id, key, value_json) for enrichment values outside the shapes. Each row stores `doc` = canonical JSON bytes. Migration `0001_init.sql` creates the tables and `schema_version`.
- **API:**
  - `impl.backend.store.Store(path)`: `put(kind, obj)` validates, then upserts (`swipe_event` appends; a second `handoff_outcome` for the same key raises `DuplicateOutcome`); `get(kind, key) -> dict | None`; `raw(kind, key) -> bytes`; `list(kind, **equals) -> list[dict]` in insertion order; `delete_user(user_id)`; `set_meta / get_meta`.
  - Errors: `ValidationError` (schema), `UnknownPaper` (a `swipe_event`, `feed` item or `handoff_package.paper.id` whose paper isn't stored), `DuplicateOutcome`. `handoff_package` is rejected unless `package_sha256` equals sha256 of canonical JSON of the package without that field.
  - `impl.backend.store.flags.enabled(name) -> bool` reads env `LASSE_FLAGS` (comma list). Names: `ingest_v2`, `rec_v3`, `rec_v3_outcome`, `ui_v2`, `handoff`. All default off; an unknown name raises `ValueError`.
  - `impl/backend/api_v2.py`: stdlib server, `python -m impl.backend.api_v2 --db PATH --port 8001`, CORS as in api.py. `MODULES = ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome")`. Each optional module `impl.backend.<m>` exposes `ROUTES = [(method, path_regex, handler)]`, with `handler(req) -> (status, json_obj | bytes)` and `req = {method, path, match, query, body, store}`. Missing modules are skipped. Built-ins: `GET /api/v2/health -> {ok, modules: [loaded]}`, `GET /api/v2/flags -> {name: bool}`. QA faults apply only when env `LASSE_QA=1`: query `_fault=500` returns 500 `{"error": "injected"}`; `_fault=empty` runs the handler against an empty in-memory Store; `_fault=slow` delays 3 s.
- **Files (write only these):** `impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt` (`jsonschema>=4.18`), `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.
- **Behavior tests:** (1) every kind round-trips: `raw()` equals canonical bytes of the input and `get()` equals the input; (2) each kind missing one required field raises `ValidationError` and writes nothing; (3) a SwipeEvent for an unknown paper raises `UnknownPaper`; (4) a second outcome for the same (package, user) raises `DuplicateOutcome` and the first is kept; (5) flags are off by default, `LASSE_FLAGS=rec_v3` turns on only rec_v3, and an unknown name raises; (6) api_v2 skips missing modules, health lists the loaded ones, and `_fault` is ignored unless `LASSE_QA=1`; (7) the existing suites still pass: `cd mvp/meta-ai-v0 && python -m pytest impl/backend impl/poller impl/license_gate impl/recommender`.
- **Acceptance (each fails as stated):**
  - Round-trip: a valid Paper fixture round-trips byte-identical. FAILS if any byte differs (key order, float format, escaping).
  - Validation: a Paper missing `id` raises `ValidationError`. FAILS if it is stored.
  - Unknown paper: a SwipeEvent for a paper not in the store raises. FAILS if the swipe_event row count rises.
  - v1 untouched: `git diff --stat <start> -- mvp/meta-ai-v0/impl/backend/api.py mvp/meta-ai-v0/impl/backend/pipeline.py` is empty. FAILS if not.
  - Toy: valid Paper round-trips byte-identical, so it PASSES; Paper missing id is accepted, so it FAILS.
- **Tier:** C (Composer 2.5).
- **Budget:** 45 agent-min.
- **Depends on:** U0.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase A close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=A1 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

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

## B1 Embedding cache
- **Scope:** embed the frozen pool 427d8373 and newly ingested papers with SPECTER2 (base + proximity adapter), cache the vectors with sha256, and serve them CPU-only.
- **Inputs:**
  - Pool 427d8373 is not on main. Read it with `git show origin/cursor/u7r3-v2c-324a:audit/data/U7r3/pool.json`, check sha256 = 427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa (stop and report if it differs), and copy it to `audit/data/B1/pool.json`. Shape: `{cards[356]{arxiv_id, title, abstract, ...}, dates, pulled_at, source, ...}`.
  - Model (V0 VERIFIED, Apache-2.0): `adapters.AutoAdapterModel.from_pretrained("allenai/specter2_base")`, then `load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True)`. Text = `title + tokenizer.sep_token + (abstract or "")`; tokenizer args `padding=True, truncation=True, return_token_type_ids=False, max_length=512`; vector = `last_hidden_state[:, 0, :]` (dim 768). Fallback SciNCL (`malteos/scincl`, MIT, same text format, no adapter) only if SPECTER2 fails to load; log the reason.
  - CPU measurement (U0, MEASURED_ON_BOX, not a source claim): 400 docs in about 24 s on 4 vCPU with the adapter active. Same-batch re-runs are byte-identical, but batch 1 and batch 16 differ by up to 2.9e-6, so embed with **batch size 1**.
  - A1 `Store` (sets `Paper.embedding_ref`).
- **Data shape (write first):** `audit/data/B1/vectors.f32` = row-major little-endian float32, N x 768, rows in ascending paper id order. `audit/data/B1/index.json` = `{model, adapter, active_adapters, dim, ids[], row_sha256[], file_sha256, torch_version, threads, device, pool_sha256}`. `row_sha256[i]` = sha256 of row i's bytes, which is the Paper's `embedding_ref`.
- **Behavior:** `impl.recommender.embeddings.Embeddings.load(dir)`; `.vector(paper_id) -> np.ndarray`; `.ensure(papers) -> list[str]` embeds misses only, appends them, rewrites the index and returns the new ids; `.ensure_store(store)` sets `embedding_ref` on stored Papers. Fixed `torch.set_num_threads(4)`, `torch.use_deterministic_algorithms(True)`, `torch.inference_mode()`, batch 1. Assert at load that `active_adapters` is non-empty. CPU only for serving. A one-time GPU batch on the RTX 3070 Ti server is optional; if used, record `device` and show cosine >= 0.9999 against CPU on 20 seeded rows, otherwise use CPU throughout. Behind flag `rec_v3` (no user-visible behavior).
- **Files (write only these):** `impl/recommender/embeddings.py`, `impl/recommender/requirements-v2.txt` (torch CPU, transformers, adapters), `impl/recommender/tests/test_embeddings.py`, `audit/data/B1/`.
- **Behavior tests:** with a deterministic fake encoder: a hit causes 0 encoder calls and a miss causes 1; the same input gives the same row hash. One real-model test marked `slow`: 3 papers embedded twice in separate model loads give identical row hashes, and `active_adapters` is non-empty.
- **Acceptance (each fails as stated):**
  - Toy: re-building the pool cache from scratch gives an identical `vectors.f32` sha256, so it PASSES; any change in the hash FAILS.
  - Coverage: `index.ids` equals the 356 sorted pool ids. Any missing or extra id FAILS.
  - Adapter: `index.active_adapters` is non-empty. Empty FAILS.
  - CPU serve: `Embeddings.load` + `vector()` work with CUDA hidden (`CUDA_VISIBLE_DEVICES=""`). An error FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** A1, V0.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase B close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=B1 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

## B2 rec-v3 ranker
- **Scope:** the rec-v3 ranker. Cold start from onboarding seeds and topics, a per-user logistic model trained online from SwipeEvents with a fixed seed, 1 exploration slot per 8, behind default-off flag `rec_v3`, with v1 parity when the flag is off.
- **Inputs:** B1 `Embeddings`; A1 `Store` and `flags`; schemas user_profile 15099166, swipe_event a5f41aad, feed e04c6df5; v1 `impl/recommender/recommender.py` (read-only; `ranked_slate`, `cold_start_rank`); `audit/phase1/U2B2_DQ_SPEC_v2.md` f57a7843 (the hold-out design Verdict follows; its n_u >= 26 floor is superseded by the n_eff rule below). Use only synthetic fixtures you write. Do not open any evaluation output, persona, label or seal file; such a read in your transcript VOIDs the run.
- **Data shape (write first):**
  - TrainEvent = `{paper_id, y: 0|1, w: float >= 0}`.
  - Per-paper label from SwipeEvents in `ts` order: the latest of {like, dislike, skip} sets the like-state (like, dislike, or none after skip); save sets and unsave clears `saved`. Label: liked or saved gives y=1 with w = 1 + [saved]; disliked and not saved gives y=0, w=1; otherwise no TrainEvent. Each onboarding seed gives y=1, w=1. Extra TrainEvents come from the outcome hook; w = 0 means excluded.
  - Output: Feed per schema with `rec_version: "rec-v3"`.
- **Model (pre-registered; changing a constant is a spec change):**
  - x_i = L2-normalized B1 vector. Centroid u = normalized mean of x over seeds and y=1 TrainEvents.
  - Cold score c_i = cos(x_i, u) + 0.1 * [categories_i ∩ topics ≠ ∅].
  - When both classes are present: `sklearn.linear_model.LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, random_state=seed)` fit on x with `sample_weight=w`; p_i = predicted P(y=1). Score s_i = (1-β) c_i + β (2 p_i - 1), with β = n/(n+10) and n = number of non-seed TrainEvents with w > 0. Otherwise s_i = c_i.
  - Rank by -s_i, ties by paper_id ascending. Candidates are all stored papers with no SwipeEvent from this user; license state never removes a candidate (UNKNOWN blocks code reuse, not display).
  - Exploration (only when `exploration_on`): ranks 8, 16, … of a feed of size K hold an explore item drawn uniformly by `numpy.random.default_rng(seed)` from the candidates ranked below the K exploit items, with `is_explore: true`. With exploration off, 0 explore items.
- **API:**
  - `impl.recommender.rec_v3.RecV3(embeddings, seed)`: `.fit(profile, swipe_events, extra=())`; `.score(paper_ids) -> np.ndarray`, which is pure (no exploration, no flag check; Verdict calls this); `.feed(user_id, candidate_ids, feed_size, exploration_on, feed_id) -> Feed`.
  - `impl.recommender.rec_v3.feed_for_user(store, user_id, seed, feed_id)`: when flag `rec_v3` is off, returns the v1 `ranked_slate` order as a Feed with `rec_version: "v1"`.
  - Outcome hook: `fit` adds `impl.recommender.outcome_signal.outcome_events(store, user_id)` when flag `rec_v3_outcome` is on; ImportError means no extras. Do not create `outcome_signal.py` (B3 owns it).
- **Files (write only these):** `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json`.
- **Behavior tests (synthetic clustered vectors):** (1) same inputs and seed give identical Feed canonical bytes; (2) cold start with seeds in cluster X puts at least 6 X items in the top 8; (3) a like on an X item raises the mean score of held-aside X items, and a dislike on Y lowers held-aside Y; a w = 0 extra event changes no score (max abs difference <= 1e-12); (4) skip on an unrated paper changes no score within 1e-12, and skip after like returns scores to the pre-like values within 1e-12; (5) K = 8 with exploration on gives exactly 1 explore item at rank 8, K = 16 gives ranks 8 and 16, off gives 0; the same seed gives the same pick, and 20 seeds give at least 2 distinct picks; (6) with flag off, order equals v1 `ranked_slate` on the same fixture; (7) existing `impl/recommender/tests` pass.
- **Primary gate (Verdict only; the builder never sees the hold-out):** a fresh U2b.2 hold-out sealed by Verdict with a private seed, design per U2B2_DQ_SPEC v2.1 f57a7843. All three must hold. Each is a one-sided 95% paired bootstrap with LB > 0, two-stage (resample personas with replacement, then seeds within each drawn persona), seed 616850301, B = 10,000. They are AND-ed as an intersection-union test at α = 0.05 with no multiplicity correction.
  - (a) rec-v3 minus random, on NDCG@8.
  - (b) rec-v3 minus v1, on NDCG@8.
  - (c) for each p in {syn_cs_cl, syn_cs_lg}, the paired LB95 of (NDCG_v3 - NDCG_rand) over that persona's units is > 0, using a seed-level bootstrap within the persona.
  - Sizing: n* = ceil(((1.645 + 0.8416) * σ_D / 0.05)^2), with σ_D the paired-difference SD. It is provisionally 0.1055, giving n* = 28; after sealing, Verdict recomputes σ_D for (a) and (b) and uses the max. Clustering: n_eff = n_u / (1 + (m-1) ρ̂) >= n*, with m seeds per persona and ρ̂ the intraclass correlation of D within a persona, estimated by Verdict from its prior U2b.2 records.
- **Secondary (no regression):** PASS iff NDCG on sealed lasse-v1 (v3) >= 0.7269, strict, no tolerance (about 50% false-fail if v3 truly equals v1; accepted; no tolerance may be added after sealing).
- **Diagnostic (gates nothing):** the memorization gap.
- **VOID:** if any hold-out item, meaning a sealed (persona, paper_id, label) record, appears in the builder's diff, cache or logs, the run is VOID. Pool vectors from B1 are not hold-out items.
- **Toys (Verdict self-tests each):**
  - (b): rec-v3 0.10, 0.20, 0.30, 0.40 vs v1 0.04, 0.02, 0.03, 0.03: all differences positive, PASS. rec-v3 equal to v1: LB = 0, FAIL.
  - (c): v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each: PASS. v3 = rand on every unit: LB = 0, FAIL.
  - n_eff: m = 4, n_u = 56 (14 personas), ρ̂ = 1/3 gives 56 / 2 = 28 >= 28, PASS. ρ̂ = 0.4 gives 56 / 2.2 = 25.45 < 28, FAIL.
  - Secondary: 0.7269 PASSES; 0.7268 FAILS.
- **Acceptance (builder side, each fails as stated):** behavior tests 1 to 7 green (any red FAILS); `self_check.json` lists each test with pass/fail and the seeds used (a missing entry FAILS); flag off by default (`flags.enabled("rec_v3")` is False with `LASSE_FLAGS` unset; True FAILS).
- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).
- **Budget:** 90 agent-min.
- **Depends on:** B1, A1.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase B close); COMMITTED / HOLD (Grok Bot); DECISION (Justin, verbatim with time) is the only way rec-v3 becomes the default over v1. Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=B2 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

## B3 Handoff-outcome signal
- **Scope:** turn HandoffOutcome into implicit preference TrainEvents for rec-v3 with pre-registered weights, behind default-off flag `rec_v3_outcome`; provide the seeded outcome generator Verdict uses; capture the Phase B screenshots.
- **Inputs:** B2 `impl/recommender/rec_v3.py` (TrainEvent `{paper_id, y, w}`; `fit` imports `outcome_events` when the flag is on); A1 `Store` (HandoffOutcome 05563062, HandoffPackage 751446a4: the paper is `package.paper.id`); D4 writes outcomes. C1 `swipe-ui/qa/capture.mjs` and the C2 feed screen for screenshots; pool 427d8373 at `audit/data/B1/pool.json`.
- **Data shape (write first):** weights, pre-registered:

  | status, eval_match | TrainEvent |
  |---|---|
  | ran_ok, met | y=1, w=3.0 |
  | ran_ok, not_met or unknown | y=1, w=1.0 |
  | abandoned | y=0, w=0.5 |
  | ran_failed | excluded (failure is often environment, not taste) |
  | not_run | excluded |

  Generator output: `[{persona_id, paper_id, status, eval_match}]`.
- **API:**
  - `impl.recommender.outcome_signal.outcome_events(store, user_id) -> list[TrainEvent]`.
  - `generate_outcomes(persona_id, visible_liked_ids, seed=20261025) -> list`: rng = `numpy.random.default_rng(seed ^ int(sha256(persona_id)[:8], 16))`; it draws up to 4 papers without replacement from `visible_liked_ids` in the order [ran_ok/met, ran_ok/met, abandoned, ran_failed], fewer if fewer are available. Verdict runs it on sealed personas; Lingxi hashes this file, the mix and the seed into receipts before sealing. Never run it on any evaluation data yourself.
- **Files (write only these):** `impl/recommender/outcome_signal.py`, `impl/recommender/tests/test_outcome_signal.py`, `audit/data/B3/` (including `demo_personas.json`), `audit/data/B/screens/`.
- **Behavior tests (synthetic):** (1) ran_ok/met on an X paper raises held-aside X scores; (2) with weights forced to 0 no score moves (max abs difference <= 1e-12); (3) ran_failed on X leaves every topic-X score unchanged within 1e-12; (4) the generator is deterministic for (persona_id, ids, seed) and differs across persona_ids; (5) flag off means `outcome_events` is never called (scores equal B2 within 1e-12).
- **Gate (Verdict only):**
  1. Before sealing, the generator above is pre-registered per hold-out persona (mix, topic assignment and seed hashed into receipts).
  2. Non-inferiority: LB95 of (v3+B3 - v3) > -0.01, two-stage bootstrap as in B2 (personas, then seeds; seed 616850301, B = 10,000).
  3. Effect presence (both): the fraction of units whose top-8 changes is >= 0.2, and the paired LB95 of ΔNDCG on outcome-topic items is > 0.
  4. ran_failed: feeding ran_failed on topic X leaves topic-X item scores unchanged within 1e-12.
  5. U0-stricter (kept from the plan's original B3 gate): B2's primary bars (a), (b), (c), re-scored with the flag on, still hold.
- **Toys:** a synthetic ran_ok on topic X raises held-aside X and PASSES; with weight 0 it must not move, and a move FAILS. Effect presence: 1 of 10 units changes (0.1) and FAILS; 3 of 10 (0.3) PASSES that part. ran_failed: any move beyond 1e-12 FAILS.
- **Phase B close capture (this unit):** `audit/data/B3/demo_personas.json` holds 3 demo personas you write (topics + 3 seed ids from pool 427d8373; not evaluation personas). For each persona, one seed, flags `ui_v2,rec_v3`: feed screenshots with rec_version v1 and rec-v3 at 390x844 and 1280x800, plus feed in normal, empty and error states at both viewports. `audit/data/B/screens/manifest.json` = `[{screen, state, viewport, persona, seed, rec_version, feed_id, file, sha256}]`; each before/after pair shares (persona, seed) and records both feed_ids. A pair with differing seeds FAILS; a hash mismatch FAILS.
- **Acceptance (builder side, each fails as stated):** behavior tests 1 to 5 green (red FAILS); manifest complete with matching hashes (a missing entry or hash mismatch FAILS); flag off by default (on FAILS).
- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).
- **Budget:** 45 agent-min.
- **Depends on:** B2, D4.
- **Shares files with:** none (it only imports B2's module; B2 has closed).
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase B close); COMMITTED / HOLD (Grok Bot); DECISION (Justin) for any default-on. Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=B3 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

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

## C6 Errors and empty states
- **Scope:** one shared state component for every error and empty state, hooked into each screen with 1-line calls, and the Phase C screenshot set. Runs after the screen units close.
- **Inputs:** C1 to C5 screens and C1's router; D3 `swipe-ui/src/handoff/*` (except `outcome.js`); A1 `_fault` (with `LASSE_QA=1`); A2a run log shape (for stale ingest); C1 `swipe-ui/qa/capture.mjs`.
- **Data shape (write first):** `states/index.js` exports `render(kind, el, {message?, action: {label, onClick}})`. Kinds and their action: `empty_feed` (Refresh), `empty_library` (Go to feed), `offline` (Retry), `api_error` (Retry), `stale_ingest` (Open settings; no finished run in 48 h), `no_repo` (Back), `license_unknown` (Learn why; code actions stay hidden), `package_failed` (Retry). Each has visible text and one action button.
- **Files (write only these):** `swipe-ui/src/states/*`, 1-line hook edits in `swipe-ui/src/app.js`, `swipe-ui/src/onboarding/*`, `swipe-ui/src/feed.js`, `swipe-ui/src/SwipeDeck.js`, `swipe-ui/src/library/*`, `swipe-ui/src/detail/*`, `swipe-ui/src/settings/*`, `swipe-ui/src/handoff/*` (never `outcome.js`), `swipe-ui/tests/v2/c6_*.test.mjs`, `audit/data/C/`.
- **Behavior tests:** inject each fault and assert the state renders: `_fault=500`, a rejected fetch (offline), `_fault=empty`, a 72 h-old run log, a paper with no repo, a block-license repo, and a 500 from package generation. "Blank" means the screen root has no visible text and no button.
- **Acceptance (each fails as stated):**
  - Toy: API returns 500 and the error card with Retry shows, so it PASSES; a blank screen FAILS.
  - All 8 kinds render text plus an action. Any blank FAILS.
  - Phase C screenshots: S = {onboarding, feed, library, detail, settings} x {normal, empty, error} x {390x844, 1280x800} = 30 PNGs in `audit/data/C/screens/` with `manifest.json` = `[{screen, state, viewport, file, sha256}]`. Verdict derives the expected set from the Phase C file areas, not from this manifest. A missing (screen, state, viewport) key or a hash mismatch FAILS; the complete set with matching hashes PASSES.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** C1, C2, C3, C4, C5, D3.
- **Shares files with:** C1, C2, C3, C4, C5, D3 (hook lines) and D4 (same `handoff/` directory). Never parallel with any of them.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C6 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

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

## D4 Agent run and outcome report
- **Scope:** after export, the user marks the outcome, which writes HandoffOutcome once per package per user. One smoke run (1 paper, 1 agent) proves a prompt leads to a CPU minimal experiment in 15 minutes or less. Capture the Phase D screenshots.
- **Inputs:** D3 export (prompt .md, package .json); D1's 3 packages in `audit/data/D1/`; A1 `Store` (`DuplicateOutcome`), `api_v2`; schema handoff_outcome 05563062; C6 `states/index.js`; C1 `swipe-ui/qa/capture.mjs`.
- **Data shape (write first):** HandoffOutcome per schema. `audit/data/D4/smoke/` holds `prompt.md`, `transcript.txt`, `run.log`, `result.json` = `{paper_id, agent, package_sha256, wall_seconds, cpu_only: true, expected_output, observed_output, match, tolerance_used}`, and `smoke_manifest.json` with each file's sha256.
- **Backend (`impl/backend/api_outcome.py`):** `POST /api/v2/outcome {package_sha256, target_agent, status, eval_match}` writes once; a second post for the same (package, user) returns 409 and writes nothing. `GET /api/v2/outcome/<package_sha256>`.
- **UI (`swipe-ui/src/handoff/outcome.js`):** status buttons not_run, ran_ok, ran_failed, abandoned, and optional eval met / not met / unknown; disabled after submit; shows the stored outcome. Empty and error use `states/index.js`.
- **Smoke run:** pick one of D1's papers whose package is ALLOWED_WITH_ATTRIBUTION if any, else the most permissive. Run one agent non-interactively in a fresh empty directory with a verified format (`claude -p`, `agent -p` or `codex exec`) if one is installed; otherwise act as the generic agent and follow the prompt literally, logging every command. Clone the repo only if code_reuse allows it. Time with `/usr/bin/time -v`; CPU only (`CUDA_VISIBLE_DEVICES=""`). Match: for a numeric expected_output, |observed - expected| <= tolerance (tolerance from the package's eval_target; UNSPECIFIED means exact after norm); otherwise exact string match after whitespace normalization. Verdict re-runs the scaffold.
- **Files (write only these):** `swipe-ui/src/handoff/outcome.js`, `swipe-ui/tests/v2/d4_*.test.mjs`, `impl/backend/api_outcome.py`, `impl/backend/tests/test_api_outcome.py`, `audit/data/D4/`, `audit/data/D/`.
- **Behavior tests:** an outcome is written once per package per user (a second gives 409, row count 1); invalid status gives 400; the UI disables after submit; the smoke log hashes match `smoke_manifest.json`.
- **Acceptance (each fails as stated):**
  - Toy: the smoke finishes in 900 s or less with a matching output and PASSES; over 900 s, or an output mismatch, FAILS.
  - Once-only: a second outcome writes a row and FAILS.
  - Phase D screenshots: {handoff-generate, handoff-target, handoff-preview, handoff-export, handoff-outcome} x {normal, empty, error} x {390x844, 1280x800} = 30 PNGs in `audit/data/D/screens/` with `manifest.json` = `[{screen, state, viewport, file, sha256}]`, plus the smoke log. Verdict derives the expected set from the Phase D file areas. A missing key or hash mismatch FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** D3, C6 (U0 ordering: the shared `handoff/` directory and the state component).
- **Shares files with:** D3 and C6 (same `swipe-ui/src/handoff/` directory). Never parallel with either.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase D close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=D4 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

## E End-to-end QA
- **Scope:** one scripted journey per persona (3 personas) with all flags on: onboard, swipe 3 rounds, save, generate, export, the agent smoke run, report the outcome, and load the next feed. Replaces U5's scope for v2.
- **Inputs:** every prior unit merged; `LASSE_FLAGS=ingest_v2,rec_v3,rec_v3_outcome,ui_v2,handoff`; `audit/data/B3/demo_personas.json` (read-only; 3 demo personas); D4 smoke scaffold in `audit/data/D4/smoke/`; C1 `swipe-ui/qa/capture.mjs`; `swipe-ui/qa/live-audit.mjs` (CDP pattern).
- **Data shape (write first):** `audit/data/E/journeys.json` = `[{persona, seed, steps: [{name, ok, ms, console_errors[]}], failed_step | null}]`. Step names: onboard, swipe_r1, swipe_r2, swipe_r3, save, library, generate, export, smoke, outcome, next_feed.
- **Behavior:** `node qa/e2e/journey.mjs --persona <id>` drives headless Chrome via CDP. Rounds use a fixed action script: like a card whose categories meet the persona's topics, otherwise dislike, and save the first 2 likes. Console errors = `Runtime.exceptionThrown` plus `Runtime.consoleAPICalled` at level error. The smoke step re-runs the D4 scaffold (900 s limit). Export checks the copy hash and the download hash.
- **Files (write only these):** `qa/e2e/*` (at the code root), `audit/data/E/`.
- **Behavior tests:** a self-test run with `_fault=500` injected on the export call must report `failed_step: "export"`; a clean run reports `failed_step: null`.
- **Bars (Verdict):** every step completes with no console errors for all 3 personas; B2 and the D-phase bars still hold (Verdict re-scores); the full screenshot manifest is present: {onboarding, feed, library, detail, settings, handoff-generate, handoff-target, handoff-preview, handoff-export, handoff-outcome} x {normal, empty, error} x {390x844, 1280x800} = 60 PNGs in `audit/data/E/screens/manifest.json`, with matching hashes.
- **Toy:** a journey that breaks at export FAILS and names the step "export". A complete journey PASSES. A missing (screen, state, viewport) key or hash mismatch FAILS.
- **Tier:** C (Composer 2.5).
- **Budget:** 60 agent-min.
- **Depends on:** A1, A2a, A2b, B1, B2, B3, C1, C2, C3, C4, C5, C6, D1, D2, D3, D4.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase E close); COMMITTED / HOLD (Grok Bot); DECISION (Justin) for rec-v3 default-on. Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=E | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

## Z1 Open conflicts and U0 decisions (not builder-facing)
Open (need a lane's call; U0 did not guess):
1. **X0 METRIC-OK not stamped.** AMENDMENT_2's process line says U0 may not lock until METRIC-OK. Receipts hold only Grok Bot's "X0 close" (2:39 PM ET) quoting Axiom's conditional 2:36 PM text; no `METRIC-OK | from=Axiom` line exists. Owner: Axiom (send METRIC-OK) or Plan Auditor (rule the quote sufficient).
2. **"Hold-out item" in B2's VOID rule.** B1 embeds the whole pool 427d8373 and B2 reads that cache. If the sealed U2b.2 hold-out's items are pool papers, a literal reading VOIDs every run. U0 defines a hold-out item as a sealed (persona, paper_id, label) record, so pool vectors are not hold-out items. Owner: Plan Auditor or Verdict to confirm.
3. **B3 gate: replaced or extended?** AMENDMENT_2 "replaces the gate" and lists no B2-bars-with-flag-on check; the plan's original gate had one. U0 keeps it as U0-stricter (B3 gate item 5). Owner: Plan Auditor to confirm or strike.
4. **Pool 427d8373 is not on main.** It exists only on unmerged branches (e.g. `origin/cursor/u7r3-v2c-324a:audit/data/U7r3/pool.json`, sha256 verified 427d8373 by U0). B1 copies it with a hash check. If that branch is deleted before B1, B1 stops. Owner: Grok Bot (land the pool on main), or accept the branch read.

Resolved by U0 (logged reason; each is a scope or ordering choice, not a bar change unless marked U0-stricter):
5. **License vocabulary.** The plan says UNKNOWN/ALLOWED/NO_CODE_REUSE; `license_gate` uses allow/flag/block. U0 reuses `license_gate` (no rewrite): Repo.license_state ∈ {allow, flag, block}, block = UNKNOWN; UI badge text maps to ALLOWED/RESTRICTED/UNKNOWN; package `provenance.code_reuse` carries NO_CODE_REUSE.
6. **UNKNOWN never blocks display vs RECSYS_SPEC L54 / v1 `Feed.passes_license_gate`.** v1 hides block papers. The plan's Licenses rule (later) wins for v2 only: rec-v3 and the v2 feed never drop a candidate for its license. v1 is untouched (flag off = v1 parity).
7. **Backend route registry.** The plan gives each screen unit its own `api_*.py` but no shared server. U0 assigns `impl/backend/api_v2.py` (a module-list registry) to A1, so no later unit edits a shared backend file. A1's files grow beyond `backend/store/*` and `backend/migrations/*` by that file, its tests and `requirements-v2.txt`.
8. **Store meta table.** The plan has OpenAlex fill citations, but the Paper shape has no citation field. U0 keeps the plan's shape and adds a `meta` table in A1 for enrichment values.
9. **Screenshot capture owners.** The plan names no capturer. U0 assigns each phase's set to its last unit: Phase A = A2a/A2b run-log artifacts; Phase B = B3; Phase C = C6; Phase D = D4; E = E. C1 owns the shared `swipe-ui/qa/capture.mjs`.
10. **D4 after C6.** The plan lets C6 and D4 run once D3 closes. Both touch `swipe-ui/src/handoff/`, and D4's screens need C6's state component, so U0 orders C6 before D4. The critical path doesn't lengthen, since B3 and E wait on D4 anyway.
11. **D1 bar 2 non-vacuous (U0-stricter):** each acceptance paper needs at least 1 eval_target.
12. **D3 download hash.** For "download sha256 equals package_sha256" to be satisfiable, the .json download is the package without its own hash field.
13. **B1 batch size 1.** The U0 CPU re-measure showed batch-dependent last-bit differences, so B1's re-run hash toy is only satisfiable at batch 1.
14. **NeurIPS checklist version.** V0 verified the headings but no version number. U0 pins it as "NeurIPS Paper Checklist, 2026 page, retrieved 2026-10-25" with the 16 V0 headings.
15. **D3 deep-link length (ASSUMPTION).** URL length limits are UNVERIFIED; the Cursor deep link is shown only when at most 8,000 characters, with copy as the fallback.
16. **Plan U0 Inputs** lists RECSYS_SPEC.md once and X0 once; both were read. U5_BRIEF.md (2c3443ad, landed on main after eb38f5a7) was not an input and binds nothing here.

## Z2 Dependency graph and schedule (not builder-facing)

| Unit | Tier | Budget | Depends on | Shares files with (never parallel) | Start at (budget-min) | End at |
|---|---|---|---|---|---|---|
| A1 | C | 45 | U0 | none | 0 | 45 |
| A2a | B | 60 | A1, V0 | none | 45 | 105 |
| A2b | B | 60 | A1, V0 | none | 45 | 105 |
| B1 | B | 45 | A1, V0 | none | 45 | 90 |
| B2 | A | 90 | B1, A1 | none | 90 | 180 |
| D1 | B | 60 | A1, A2b, V0 | none | 105 | 165 |
| C4 | B | 60 | A2b | C6 | 105 | 165 |
| D2 | A | 60 | D1 | none | 165 | 225 |
| C1 | B | 60 | A1, B2 | C6 | 180 | 240 |
| C2 | B | 60 | A1, C1 | C6 | 240 | 300 |
| C3 | B | 45 | C2 | C6 | 300 | 345 |
| C5 | B | 45 | A1, C2 | C6 | 300 | 345 |
| D3 | B | 45 | D2, C3, C4 | C6, D4 | 345 | 390 |
| C6 | B | 45 | C1, C2, C3, C4, C5, D3 | C1, C2, C3, C4, C5, D3, D4 | 390 | 435 |
| D4 | B | 45 | D3, C6 | D3, C6 | 435 | 480 |
| B3 | A | 45 | B2, D4 | none | 480 | 525 |
| E | C | 60 | all of the above | none | 525 | 585 |

- Concurrency by window: 0-45: 1 (A1). 45-90: 3 (A2a, A2b, B1). 90-105: 3 (A2a, A2b, B2). 105-165: 3 (B2, D1, C4). 165-180: 2 (B2, D2). 180-225: 2 (C1, D2). 225-300: 1. 300-345: 2 (C3, C5). After 345: 1. Peak 3 of 5. No two parallel units share a file.
- Critical path: A1, B1, B2, C1, C2, C3, D3, C6, D4, B3, E = 585 budget-min.
- Budget: builder units A 165 + B 180 + C 315 + D 210 + E 60 = 930; plus U0 90, V0 20 (Arbiter) and the 40 reserve = 1080, the approved total.
- Phase closes (Verdict): A after A2a and A2b; B after B3; C after C6; D after D4; E after E.

## Z3 Hashes (not builder-facing)
Section sha256 is over the section's UTF-8 bytes as defined in the header; each brief file is byte-identical to its section. Check: `sha256sum spec/briefs/*.md`.

| Section | Title | Brief file | sha256 |
|---|---|---|---|
| V0 | V0 Source verification (DONE) | `spec/briefs/V0.md` | a4d13060f91343f9a4abfe990dbbd1ab4bf5139126d4ff2d35e7632addb259b7 |
| X0 | X0 Statistics check (CLOSED) | `spec/briefs/X0.md` | a2ee731b1cbcf5a81534619be292ddbd50f9f1bafd267f6d91721c58481f93e7 |
| U0 | U0 Detailed spec (this document) | `spec/briefs/U0.md` | 285c6ec70fbb3f6a2c02f9964aaa76727ded6367f999d515510e2bed1f44190c |
| A1 | A1 Store and schemas | `spec/briefs/A1.md` | 620582b06c4bba506f6b83dd871aabb161af4680a1ab37eb8e91fe9174eb89a2 |
| A2a | A2a Ingest from arXiv and HF Papers | `spec/briefs/A2a.md` | 73a54a9ba1b84ed51921dccd4800586df85b84e5d39c3b43b977060412890133 |
| A2b | A2b Ingest repo links and metadata | `spec/briefs/A2b.md` | 42b6ab6dea7ef5c10efac52c151285d1faaaafde222d1bc291bda23a3e9f2426 |
| B1 | B1 Embedding cache | `spec/briefs/B1.md` | 78a9b8cda821bbe68da97915243a0b2c1b7b6383bc14f536c4c7b796aabf3645 |
| B2 | B2 rec-v3 ranker | `spec/briefs/B2.md` | d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a |
| B3 | B3 Handoff-outcome signal | `spec/briefs/B3.md` | c5184d244881d33105b72781815dd42068bef4f30f8992a70cfefb99223cd8f0 |
| C1 | C1 Onboarding and cold start | `spec/briefs/C1.md` | ea70ceaeda687a74f6d297cf509629398dce156120d9ea0443666e390013a7a9 |
| C2 | C2 Feed and swipes | `spec/briefs/C2.md` | 0d449399c7fd99d429aa9ec795e2da08752c44003d65c25717f52486a19f7bda |
| C3 | C3 Saved library | `spec/briefs/C3.md` | a399efecbb37bdda089dbffcf4998c26a36d3e328b97d9f98fb49ed7508568d2 |
| C4 | C4 Paper detail, repo view, and license/provenance badge | `spec/briefs/C4.md` | 40551c8b4e8f6ca9d87745440044715a2141c211f4d88cd8814ff57c41e2fd8b |
| C5 | C5 Settings | `spec/briefs/C5.md` | cbfcee1c9b0587cf2ab6e1568062a3c5545852e146c219c44b67a69ba9ba4134 |
| C6 | C6 Errors and empty states | `spec/briefs/C6.md` | 6e1759d1d775f7735d622eef04cc8757d93323c751762f606df4bae7a7973fe0 |
| D1 | D1 Handoff package schema and generator | `spec/briefs/D1.md` | 8fe03c1f88ceaacb1b17bde147ccf3cafccf2bc4e0a815d2ab3816b9ea0d3229 |
| D2 | D2 Target environment and agent adapter | `spec/briefs/D2.md` | 0a44628df95deae820fe739d511901dbf6a748836898f2815022444a64b83ef9 |
| D3 | D3 Generate, choose target, export and copy UI | `spec/briefs/D3.md` | 2e40b58ed77c8282a05a14dd7a9db02f7ae4411a26c92aa2262255896db36218 |
| D4 | D4 Agent run and outcome report | `spec/briefs/D4.md` | e442c4d4c960390ec353021cc449a27c669ba73fd9f92da90061047032d57a66 |
| E | E End-to-end QA | `spec/briefs/E.md` | 3cb85c61e44727f75c56c34e53e328d63c334ef5b8853ced0d914d600aa44425 |
| Z1 | Z1 Open conflicts and U0 decisions (not builder-facing) | (not a brief) | 541c56c2c58f9e05ff6b0c1a041b8c12dd50e8dca2fe18259656356f698029ce |
| Z2 | Z2 Dependency graph and schedule (not builder-facing) | (not a brief) | 4980a5819bed7d6250549dfda39d051da91c201d56b3340a177f8761ecf1e9b5 |

| Schema | sha256 |
|---|---|
| `spec/schemas/feed.schema.json` | e04c6df5c29af22659e765ff07d5a745a7376d3383bcfbb93103da88c3b1156b |
| `spec/schemas/handoff_outcome.schema.json` | 05563062af644477cc21c52d9fe05b0ecca8491230c2aa94aa0ac09a94403c97 |
| `spec/schemas/handoff_package.schema.json` | 751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a |
| `spec/schemas/paper.schema.json` | 6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0 |
| `spec/schemas/repo.schema.json` | 676ab3184d6bb870fcbbadd1525d0f0480ce0722bbbd3f52591d9f2769469186 |
| `spec/schemas/swipe_event.schema.json` | a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c |
| `spec/schemas/user_profile.schema.json` | 150991666d450962b82121a4aa4f0ec7404a9e885f56cee65271751740f258b6 |
