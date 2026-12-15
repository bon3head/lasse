<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
## RESULT, unit A2a (from main 17a25fc6, brief `spec/briefs/A2a.md` sha256 73a54a9b verified before start)

- **Head sha:** `40ce0ccb167b5eb64e4bd6c0300fcc7f92547feb`
- **Model:** Claude Sonnet 5.5 (Tier B)
- **Agent-minutes:** about 12 of the 60-minute budget. This is an estimate from wall clock, 7:35 PM to about 7:47 PM UTC.
- **Gate checks:** the launch prompt (bd4afc0d) and handoff packet (e0a68129) hashes matched. The brief and the three RULINGS files on main match the hashes in the prompt. I spawned no agents. I did not write `audit/receipts.log` or main.
- **Rulings:** RULINGS_2 item 2 and RULINGS_3 item 1 (C2 `set_meta`) name C2, not A2a. A2a does not call `set_meta` or `get_meta`. RULINGS item 5 binds no bar.
- **Self-test only.** I did not score any bar. Verdict scores.

## What changed (only brief-listed files)
- `impl/poller/rate_limits.py`: adds `RequestBudget` and `BudgetExhausted`. `acquire()` refuses request cap+1 before anything is sent, then enforces min spacing. Existing public names are untouched.
- `impl/poller/poller.py`: `ArxivPoller(budget=...)`, `fetch_entries()` (unfiltered, undeduped page), and `fetch_page()` is now built on it. The send time is now stamped before the fetcher call, so a retry after a raising fetcher is still spaced at least 3 s. Before this, a retry after an exception had no 3 s gap.
- `impl/poller/hf_papers.py`: daily_papers parser, `githubRepo` normalized to owner/name, and a budgeted fetch.
- `impl/poller/ingest_v2.py`: `python -m impl.poller.ingest_v2 --db PATH --arxiv-max-requests N --hf-max-requests M`. It exits 2 with a message unless flag `ingest_v2` is on. arXiv runs first, then HF merges into those records. Run log lines go to `$LASSE_HOME/ingest_runs.jsonl`.
- `impl/poller/fixtures/hf_daily_papers.json`, `impl/poller/tests/test_a2a_ingest.py`, `audit/data/A2a/{run_log_sample.jsonl,manifest.json}`.

## Behavior and judgment calls Verdict should check
- Dedup key is (id, version). A higher version replaces the stored record. The replacement keeps `sources.hf`, `repo_ids` and the other sources. It keeps `embedding_ref` only if title and abstract are unchanged. A lower or equal version counts as `papers_dup`. A replacement counts as `papers_new`.
- HF-only papers are stored as provisional version 1 with `sources.arxiv` null and `categories` []. The next arXiv ingest overrides them even at the same version, so arXiv wins title, authors and abstract.
- The arXiv loop stops only on an empty page or the budget, never on a short page or an all-duplicate page. `stopped_by_budget` is true when the next request was refused.
- Retries count against the cap.
- HF is clamped to 100 requests per run. Its assumptions go into `assumptions[]`: 1 request per 3 s and 100 per run (UNVERIFIED in V0).
- **UNVERIFIED in V0:** HF pages back one day per request with the `date` query parameter after the first request. This is logged in the HF `assumptions[]`.
- A failed source run writes its log line with one extra `error` key. It appears only on failure, so the exact key set holds on success. The CLI then exits 1.
- The CLI defaults are arXiv 5 and HF 1. The brief gave no defaults, so I chose these.

## A1 carry-forward
- I did not edit any A1 file. Nothing in A1 blocked me.
- I relied only on `Store.put`, `get`, `list` and `canonical_json`, and my tests pin each use. For example, they check that a replaced record is the one `get` returns, and that the stored doc validates.
- `_load_routes` skipping bad imports and A1's unused imports do not touch A2a.

## Phase A artifact
- `audit/data/A2a/run_log_sample.jsonl` is from one live flag-on run with caps of 2 requests per source, not faked. The run exited 0 at 2026-10-25T19:41:10Z against live arXiv and HF.
- Its sha256 is `fa0d72a05c6f80db818a36449c879872b15c54d501594478e1331a04e31e7e71`, recorded in `manifest.json`. `gaps[]` is empty, since the box had network.
- The live store held 289 papers. Every doc re-validated against the paper schema, and all `ingest_sha256` values recomputed with 0 mismatches.

## Verbatim test output
Command: `cd mvp/meta-ai-v0 && python3 -m pytest impl/poller/tests/test_a2a_ingest.py -q -rA`

```
...............................                                          [100%]
==================================== PASSES ====================================
=========================== short test summary info ============================
PASSED impl/poller/tests/test_a2a_ingest.py::test_fixture_feeds_ingest_and_validate
PASSED impl/poller/tests/test_a2a_ingest.py::test_integrity_ingest_sha256_recomputes
PASSED impl/poller/tests/test_a2a_ingest.py::test_dedup_same_paper_twice_stores_one_record
PASSED impl/poller/tests/test_a2a_ingest.py::test_dedup_across_runs
PASSED impl/poller/tests/test_a2a_ingest.py::test_higher_version_replaces_stored_record
PASSED impl/poller/tests/test_a2a_ingest.py::test_lower_version_never_replaces
PASSED impl/poller/tests/test_a2a_ingest.py::test_version_replace_keeps_hf_fields_and_same_abstract_embedding
PASSED impl/poller/tests/test_a2a_ingest.py::test_hf_merge_arxiv_wins_and_hf_adds_sources_and_repos
PASSED impl/poller/tests/test_a2a_ingest.py::test_hf_only_paper_is_overridden_by_later_arxiv_ingest
PASSED impl/poller/tests/test_a2a_ingest.py::test_arxiv_same_version_still_overrides_an_hf_only_record
PASSED impl/poller/tests/test_a2a_ingest.py::test_budget_stops_at_cap_arxiv[1]
PASSED impl/poller/tests/test_a2a_ingest.py::test_budget_stops_at_cap_arxiv[3]
PASSED impl/poller/tests/test_a2a_ingest.py::test_budget_stops_at_cap_hf
PASSED impl/poller/tests/test_a2a_ingest.py::test_hf_cap_is_clamped_to_100_requests
PASSED impl/poller/tests/test_a2a_ingest.py::test_feed_ending_before_cap_is_not_stopped_by_budget
PASSED impl/poller/tests/test_a2a_ingest.py::test_budget_refuses_cap_plus_one_before_sending
PASSED impl/poller/tests/test_a2a_ingest.py::test_budget_zero_cap_sends_nothing
PASSED impl/poller/tests/test_a2a_ingest.py::test_retries_count_against_the_budget
PASSED impl/poller/tests/test_a2a_ingest.py::test_arxiv_spacing_is_at_least_3s_on_fake_clock
PASSED impl/poller/tests/test_a2a_ingest.py::test_arxiv_spacing_holds_across_retries_after_failures
PASSED impl/poller/tests/test_a2a_ingest.py::test_arxiv_spacing_holds_when_the_fetcher_raises
PASSED impl/poller/tests/test_a2a_ingest.py::test_arxiv_spacing_holds_when_budget_is_absent_and_requests_are_slow
PASSED impl/poller/tests/test_a2a_ingest.py::test_hf_spacing_is_at_least_3s_on_fake_clock
PASSED impl/poller/tests/test_a2a_ingest.py::test_hf_pages_back_one_day_per_request
PASSED impl/poller/tests/test_a2a_ingest.py::test_run_log_lines_have_the_right_counts_and_shape
PASSED impl/poller/tests/test_a2a_ingest.py::test_run_log_appends_and_failures_are_logged
PASSED impl/poller/tests/test_a2a_ingest.py::test_run_log_default_location_is_lasse_home
PASSED impl/poller/tests/test_a2a_ingest.py::test_normalize_github_repo
PASSED impl/poller/tests/test_a2a_ingest.py::test_parse_daily_papers_skips_non_arxiv_entries_and_rejects_non_lists
PASSED impl/poller/tests/test_a2a_ingest.py::test_cli_exits_2_with_message_unless_flag_on
PASSED impl/poller/tests/test_a2a_ingest.py::test_existing_names_in_rate_limits_and_poller_still_exist
31 passed in 0.50s
```

Existing poller tests, including the A2a file (`python3 -m pytest impl/poller/tests -v`, tail): `63 passed in 0.48s`. The 32 pre-existing tests pass unchanged. I also ran A1's `test_store_v2.py` and `test_api_v2.py`: `13 passed`.

How each toy maps to the tests:
- **Dedup:** `test_dedup_same_paper_twice_stores_one_record` gives 1 record, with new=1 and dup=1.
- **Budget:** `test_budget_stops_at_cap_arxiv[1|3]` and `test_budget_stops_at_cap_hf` show exactly cap calls with `stopped_by_budget` true. `test_budget_refuses_cap_plus_one_before_sending` shows the refusal.
- **Spacing:** the arxiv and hf spacing tests assert every gap is at least 3.0 s on the fake clock. Both retry cases are included, one for a parse failure and one for a raising fetcher.
- **Integrity:** `test_integrity_ingest_sha256_recomputes`.

I also checked the tests with 10 hand-made mutants: an off-by-one in the budget, removed spacing waits, a removed send-time stamp, a version comparison flip, lost repo ids, and a missing provisional override. The tests caught all 10, after I added three tests to close gaps that the first round of mutants exposed.
<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-0792ae66-b947-5f57-88ae-0fd6caf64377?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-0792ae66-b947-5f57-88ae-0fd6caf64377&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

