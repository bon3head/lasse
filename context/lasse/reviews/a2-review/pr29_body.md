<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
## RESULT: unit A2b (Ingest repo links and metadata)

- **Head sha:** `ab023a2a40185ecfa886f8b48ee68bf9951b52ca` (branch `cursor/v2-a2b-repo-links`, based on main `17a25fc68333aa7c0057b95dc0b89f173a3a3f66`). Code is at `18bf5c3`; `ab023a2` adds `audit/data/A2b/` only.
- **Model:** Claude Sonnet 5.5 (Tier B).
- **Agent-minutes:** about 12 of the 60-minute budget (wall clock 7:35 PM to 7:46 PM UTC). Estimated from timestamps, not metered.
- **Launch checks:** launch prompt sha256 `dd047c07...` matched. Brief `spec/briefs/A2b.md` hashes to `42b6ab6d...` (matches). RULINGS 30000a3b, af71deb6 and 3960ac3f on main matched their listed hashes. SPEC_V2 hashes to `73cb396f...`. The local checkout was stale (048add9), so I fetched and branched from `17a25fc6` as the prompt says. main has since moved to `a1efac6` (receipts only).
- **Not done by me:** I did not grade myself and did not spawn agents. I did not write `audit/receipts.log`, did not touch main, and did not touch any file outside the brief's list.

### What changed
- `impl/poller/links.py`: candidate extraction (HF `githubRepo`, `github.com/<owner>/<name>` in abstract or comment text), one `GET /repos/{owner}/{repo}` per candidate, `resolve_license` and `allowed_code_actions`, Repo records, Paper updates (`repo_ids`, `sources.openalex`, `sources.s2`, `authors` only when empty), meta writes, run log, and `python -m impl.poller.links` CLI. It exits 2 unless flag `ingest_v2` is on.
- `impl/poller/openalex.py`: OpenAlex client (arXiv DOI lookup), `RequestBudget`, `BudgetedFetcher`. The OpenAlex limiter is built from `RateLimiter` at 1 req/s with a 500 request cap. `rate_limits.py` is not edited.
- `impl/poller/enrichment.py`: added `RequestRefused`, which `SemanticScholarClient` re-raises instead of retrying. Existing behavior is unchanged.
- Citation counts are written as `store.set_meta(pid, "openalex.cited_by_count", canonical_json(n).decode("utf-8"))` and `s2.citation_count` the same way (RULINGS_3 item 1; a test checks they round-trip to the same int).
- Whenever A2b changes a Paper it recomputes `ingest_sha256` (canonical JSON without `ingest_sha256` and `embedding_ref`).
- Fixtures `impl/poller/fixtures/a2b_*.json` (synthetic, labeled so), `impl/poller/tests/test_a2b_links.py`, and `audit/data/A2b/`.

### Self-test output (verbatim)

`cd mvp/meta-ai-v0 && python3 -m pytest impl/poller/tests/test_a2b_links.py -v`

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.1, pluggy-1.7.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /workspace/mvp/meta-ai-v0
configfile: pyproject.toml
collecting ... collected 39 items

impl/poller/tests/test_a2b_links.py::test_extract_candidates_from_abstract_and_comment_text PASSED [  2%]
impl/poller/tests/test_a2b_links.py::test_normalize_repo_ref_accepts_url_or_owner_name PASSED [  5%]
impl/poller/tests/test_a2b_links.py::test_license_state_and_code_actions[acme/mit-lib-MIT-allow-actions0] PASSED [  7%]
impl/poller/tests/test_a2b_links.py::test_license_state_and_code_actions[acme/gpl-lib-GPL-3.0-flag-actions1] PASSED [ 10%]
impl/poller/tests/test_a2b_links.py::test_license_state_and_code_actions[acme/no-license-None-block-actions2] PASSED [ 12%]
impl/poller/tests/test_a2b_links.py::test_license_state_and_code_actions[acme/noassertion-lib-NOASSERTION-block-actions3] PASSED [ 15%]
impl/poller/tests/test_a2b_links.py::test_license_state_and_code_actions[acme/other-license-LicenseRef-custom-block-actions4] PASSED [ 17%]
impl/poller/tests/test_a2b_links.py::test_mit_repo_is_allow_and_null_spdx_repo_is_block_with_no_actions PASSED [ 20%]
impl/poller/tests/test_a2b_links.py::test_fixture_paper_with_known_repo_is_linked_and_valid_repo_stored PASSED [ 23%]
impl/poller/tests/test_a2b_links.py::test_hf_github_repo_becomes_a_candidate PASSED [ 25%]
impl/poller/tests/test_a2b_links.py::test_hf_is_not_asked_about_papers_that_already_have_hf_data PASSED [ 28%]
impl/poller/tests/test_a2b_links.py::test_comment_text_supplies_candidates PASSED [ 30%]
impl/poller/tests/test_a2b_links.py::test_dead_link_is_not_linked_and_not_stored PASSED [ 33%]
impl/poller/tests/test_a2b_links.py::test_rename_redirect_stores_the_new_owner_name_and_remembers_it PASSED [ 35%]
impl/poller/tests/test_a2b_links.py::test_shared_repo_is_fetched_once_and_known_repos_are_not_refetched PASSED [ 38%]
impl/poller/tests/test_a2b_links.py::test_github_rate_limit_response_stops_further_github_calls PASSED [ 41%]
impl/poller/tests/test_a2b_links.py::test_github_budget_stops_at_the_cap[0] PASSED [ 43%]
impl/poller/tests/test_a2b_links.py::test_github_budget_stops_at_the_cap[1] PASSED [ 46%]
impl/poller/tests/test_a2b_links.py::test_github_budget_stops_at_the_cap[3] PASSED [ 48%]
impl/poller/tests/test_a2b_links.py::test_github_budget_not_tripped_when_work_fits PASSED [ 51%]
impl/poller/tests/test_a2b_links.py::test_github_cap_is_clamped_to_half_the_hourly_quota PASSED [ 53%]
impl/poller/tests/test_a2b_links.py::test_openalex_budget_stops_at_the_cap[0] PASSED [ 56%]
impl/poller/tests/test_a2b_links.py::test_openalex_budget_stops_at_the_cap[2] PASSED [ 58%]
impl/poller/tests/test_a2b_links.py::test_hf_budget_stops_at_the_cap PASSED [ 61%]
impl/poller/tests/test_a2b_links.py::test_s2_budget_stops_at_the_cap_and_counts_retries PASSED [ 64%]
impl/poller/tests/test_a2b_links.py::test_request_budget_refuses_cap_plus_one_before_sending PASSED [ 66%]
impl/poller/tests/test_a2b_links.py::test_refused_request_is_not_retried_by_the_s2_client PASSED [ 69%]
impl/poller/tests/test_a2b_links.py::test_openalex_spacing_is_one_second_and_hf_spacing_is_three_seconds PASSED [ 71%]
impl/poller/tests/test_a2b_links.py::test_openalex_fetcher_helper_spaces_and_caps PASSED [ 74%]
impl/poller/tests/test_a2b_links.py::test_openalex_fills_empty_authors_only PASSED [ 76%]
impl/poller/tests/test_a2b_links.py::test_openalex_with_no_authorships_leaves_authors_empty PASSED [ 79%]
impl/poller/tests/test_a2b_links.py::test_sources_and_citation_counts_are_written PASSED [ 82%]
impl/poller/tests/test_a2b_links.py::test_citation_counts_round_trip_as_the_same_int PASSED [ 84%]
impl/poller/tests/test_a2b_links.py::test_openalex_client_looks_up_the_arxiv_doi_and_maps_404_to_none PASSED [ 87%]
impl/poller/tests/test_a2b_links.py::test_every_stored_record_validates_and_ingest_hash_recomputes PASSED [ 89%]
impl/poller/tests/test_a2b_links.py::test_second_run_does_not_ask_openalex_or_s2_again PASSED [ 92%]
impl/poller/tests/test_a2b_links.py::test_flag_off_refuses_before_any_request PASSED [ 94%]
impl/poller/tests/test_a2b_links.py::test_run_log_lines_use_the_a2a_shape PASSED [ 97%]
impl/poller/tests/test_a2b_links.py::test_unknown_paper_ids_are_ignored PASSED [100%]

============================== 39 passed in 0.86s ==============================
```

`python3 -m pytest impl/poller/tests impl/license_gate -q` (existing poller and license_gate tests plus mine):

```
........................................................................ [ 79%]
...................                        [100%]
91 passed, 30 subtests passed in 1.12s
```

`python3 -m pytest impl/poller/tests impl/license_gate impl/backend/tests/test_store_v2.py impl/backend/tests/test_api_v2.py -q` (adds A1's tests, unchanged):

```
........................................................................ [ 69%]
................................           [100%]
104 passed, 30 subtests passed in 1.68s
```

Mapping to the brief's behavior tests: fixture paper linked with a valid Repo stored; MIT is `allow` with all code actions; GPL-3.0 is `flag` with none; null, NOASSERTION and an unrecognized SPDX are `block` with none; GitHub, OpenAlex, HF and S2 budgets give exactly cap calls (caps 0, 1, 2 and 3 tried); OpenAlex fills empty authors only; the existing poller and license_gate tests pass. A quick mutation check (`>=` to `>` in the budget, and swapping the authors rule) made the budget tests and the authors test fail. I reverted both mutations.

### Phase A artifact
`audit/data/A2b/run_log_sample.jsonl` is the raw output of one live flag-on run with caps of 2 per source (run_id `51dbfb0132014376ac3ca5931ce83e1c`). It is hashed in `audit/data/A2b/manifest.json` (sha256 `4daead6ffd63c700a92ca11074d381f588eacb3ab398959fc31e2e0a07793772`). Seed step: one arXiv request via `ArxivPoller` builds two Paper records (2203.02155, 1706.03762) in a fresh temp store; that request is not in the log. Live results, unauthenticated GitHub:
- hf: 2 requests, 1 repo found.
- github: 1 request. `openai/following-instructions-human-feedback` has license null, so it is stored as `block`.
- openalex: 2 requests, both papers got `sources.openalex` and `openalex.cited_by_count` (78340 and 4205).
- s2: 2 requests, `stopped_by_budget` true, 0 papers updated. Keyless S2 answered 429 from this box (a separate probe after the run also got 429). This is recorded in `gaps[]`. I did not retry until green or fake the log. Verdict can re-run.

### Gaps and carry-forward (also in `manifest.json` `gaps[]`)
- The HF per-paper endpoint `https://huggingface.co/api/papers/{id}` was observed live and is not V0-verified. HF, OpenAlex-daily and S2 limits are ASSUMPTION caps, logged in each line's `assumptions[]`.
- Paper has no comment field (schema has `additionalProperties: false`), so comment text enters through the optional `comments` argument. The live run passed none.
- A GitHub rename's 301 hop is followed inside `Https.open` and is charged to `GithubRateLimits.core`, not to the per-run cap. The cap is clamped to half the hourly quota. The rename path is covered offline only.
- A 404 candidate is not remembered, so a dead link costs one GitHub request per run. HF is re-asked each run for papers with no `sources.hf`.
- A2a is not on main at `17a25fc6`. The run log follows the A2a shape in `spec/briefs/A2a.md` and appends to `$LASSE_HOME/ingest_runs.jsonl`, but it was not exercised together with A2a code.
- A1 files are untouched. `set_meta` takes a string (RULINGS_3 item 1) and A2b follows that. Not a blocker. A1's other warnings (unused imports, `_load_routes` skipping unimportable modules) did not affect A2b.
- `impl/backend/tests/test_license_gate_filter.py`, `test_live.py` and `test_snapshot.py` fail collection here (`scipy` not installed). That is an environment gap and I did not run them; they are outside the brief's list.

Verdict alone scores the bars.
<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-74c7a887-5577-52d2-b518-0820281a77c3?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-74c7a887-5577-52d2-b518-0820281a77c3&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

