<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
## RESULT: unit C4 (Tier B)

- **Head sha:** `8d29f8663dedc055724a646b72258423328b833b` (base `375c27fdb9ac7524867982efd0dc1ff7d4c41534`, unchanged)
- **Model:** Claude Sonnet 5.5 (Tier B)
- **Agent-minutes:** about 6 wall-clock (21:59:46 to 22:05:13 UTC) against the 60-minute budget. No FAILs so far.
- **Pre-flight:** launch prompt sha256 `975fd89a...` and handoff sha256 `92703f1a...` both matched. `spec/briefs/C4.md` hashes to `40551c8b...` on main, as required. No agents spawned. `audit/receipts.log` not touched. Not self-graded: the results below are only what the self-tests show.

## What was built (write list only)
- `impl/backend/api_detail.py`: `GET /api/v2/papers/<id>` returns `{paper, repos:[{repo,state,badge,chip,code_actions[],clean_room_notice|null}], provenance:[{source,url,fetched_at}]}`.
  - `state = resolve_state(repo.spdx)`. The stored `license_state` is ignored.
  - Badge: allow is ALLOWED, flag is RESTRICTED, block is UNKNOWN.
  - `code_actions` and `chip` come from `summarize_for_card(resolve_license(...))`. The clean-room notice comes from `render_clean_room_notice` (flag only).
  - Provenance lists the non-null `paper.sources`, in the order arxiv, hf, openalex, s2.
  - An unknown id returns 404. A `repo_ids` entry missing from the store is skipped.
- **Flag:** `ui_v2`, as Plan Auditor granted at GATE-REVISE (b). With the flag off (the default) the route returns 404 `{"error":"ui_v2 is off"}`. `mount` also renders a "disabled" state if `ctx.flags.ui_v2 === false`.
- `impl/swipe-ui/src/detail/{index,model,render}.js`: `index.js` exports `mount(rootEl, ctx)` with `ctx = {api2, userId, navigate, flags}`, per C1's router contract.
  - The paper id is read from `#/detail/<id>` in `location.hash`. `ctx.paperId` and `ctx.hash` are optional overrides for tests.
  - It has loading, normal, empty ("No code linked"), not-found and error (500 plus Retry) states.
  - "Generate handoff" is a link to `#/handoff/<paper_id>`.
  - Code actions (Copy clone URL, Open repo files) render only when `code_actions` is non-empty.
  - The repo name is plain text, never a link.
  - Colors and spacing use `designTokens` CSS variables only.
- `impl/swipe-ui/src/detail/harness.html`, `audit/data/C4/capture.mjs` and `audit/data/C4/seed_fixture.py` (headless Chrome over CDP) produce `audit/data/C4/screens/`. `manifest.json` has 6 entries in C1's shape `{screen:"detail", state, viewport, file, sha256}`: normal, empty and error at 390x844 and 1280x800. The sha256 values were re-checked against the PNG bytes.
- Tests: `impl/backend/tests/test_api_detail.py` (18) and `impl/swipe-ui/tests/v2/c4_detail.test.mjs` (17). The JS tests build their payloads from the real `api_detail` handler.
- `audit/data/C4/test_output.txt` holds the verbatim test output shown below.

## Behavior tests, verbatim output
```
$ python3 -m pytest impl/backend/tests/test_api_detail.py -v
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.1, pluggy-1.7.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /workspace/mvp/meta-ai-v0
configfile: pyproject.toml
collecting ... collected 18 items

impl/backend/tests/test_api_detail.py::test_badge_state_equals_resolve_state[MIT] PASSED [  5%]
impl/backend/tests/test_api_detail.py::test_badge_state_equals_resolve_state[GPL-3.0] PASSED [ 11%]
impl/backend/tests/test_api_detail.py::test_badge_state_equals_resolve_state[None] PASSED [ 16%]
impl/backend/tests/test_api_detail.py::test_badge_state_equals_resolve_state[NOASSERTION] PASSED [ 22%]
impl/backend/tests/test_api_detail.py::test_expected_states_for_the_four_licenses PASSED [ 27%]
impl/backend/tests/test_api_detail.py::test_toy_null_spdx_is_unknown_with_no_code_actions PASSED [ 33%]
impl/backend/tests/test_api_detail.py::test_state_ignores_the_stored_license_state PASSED [ 38%]
impl/backend/tests/test_api_detail.py::test_code_actions_hidden_for_flag_and_block_present_for_allow PASSED [ 44%]
impl/backend/tests/test_api_detail.py::test_clean_room_notice_only_for_flag PASSED [ 50%]
impl/backend/tests/test_api_detail.py::test_provenance_lists_exactly_the_non_null_sources PASSED [ 55%]
impl/backend/tests/test_api_detail.py::test_unknown_id_gives_404 PASSED  [ 61%]
impl/backend/tests/test_api_detail.py::test_paper_without_repo_has_empty_repos PASSED [ 66%]
impl/backend/tests/test_api_detail.py::test_repo_id_missing_from_store_is_skipped PASSED [ 72%]
impl/backend/tests/test_api_detail.py::test_old_style_id_with_slash_resolves_encoded_or_raw PASSED [ 77%]
impl/backend/tests/test_api_detail.py::test_flag_off_by_default PASSED   [ 83%]
impl/backend/tests/test_api_detail.py::test_search_path_is_not_claimed PASSED [ 88%]
impl/backend/tests/test_api_detail.py::test_module_imports_directly_and_registers PASSED [ 94%]
impl/backend/tests/test_api_detail.py::test_over_http_with_fault_injection PASSED [100%]

============================== 18 passed in 0.61s ==============================

$ (cd impl/swipe-ui && node --test --test-reporter=spec "tests/v2/c4_*.test.mjs")
✔ mount(rootEl, ctx) is exported and fills the root (1.705629ms)
✔ badge text follows the license state for MIT, GPL-3.0, null and NOASSERTION (1.712394ms)
✔ toy: null spdx shows UNKNOWN and no code action (0.25888ms)
✔ code actions render only when the repo allows them (0.614948ms)
✔ a mutated payload that lists actions on a block repo is the only way to see them (0.288705ms)
✔ only a flag repo shows the clean-room notice (0.430583ms)
✔ a paper with no repo shows "No code linked" and the empty state (0.804665ms)
✔ provenance rows are exactly the non-null sources with fetched_at (0.856228ms)
✔ Generate handoff links to #/handoff/<paper_id> (0.349699ms)
✔ unknown id renders not-found, not a blank root (0.419526ms)
✔ a 500 shows the error state with Retry; Retry reloads and recovers (4.363679ms)
✔ a network failure also shows error with Retry (0.316176ms)
✔ the paper id comes from the #/detail/<id> hash, including old-style ids (0.141352ms)
✔ paper text is HTML-escaped (0.164824ms)
✔ with ui_v2 false in ctx.flags the screen stays off and never fetches (0.1323ms)
✔ copy clone URL writes the clone URL to the clipboard (0.226231ms)
✔ destroy removes the click listener (0.208836ms)
ℹ tests 17
ℹ suites 0
ℹ pass 17
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 150.066071

$ node impl/swipe-ui/tests/run-tests.cjs (v1 suite, tail)
ok   - all a11yPairs meet WCAG 2.1 AA contrast (>= 4.5:1)

36 passed, 0 failed

$ python3 -m pytest impl/backend/tests/test_api_v2.py impl/backend/tests/test_store_v2.py impl/license_gate -q
F................................          [100%]
=================================== FAILURES ===================================
____________ test_behavior_6_api_v2_health_modules_and_fault_gating ____________

monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7f0de66084a0>

    def test_behavior_6_api_v2_health_modules_and_fault_gating(monkeypatch):
        store = Store(":memory:")
        loaded, _routes = _load_routes()
>       assert loaded == []
E       AssertionError: assert ['api_detail'] == []
E         
E         Left contains one more item: 'api_detail'
E         Use -v to get more diff

impl/backend/tests/test_api_v2.py:24: AssertionError
=========================== short test summary info ============================
FAILED impl/backend/tests/test_api_v2.py::test_behavior_6_api_v2_health_modules_and_fault_gating
1 failed, 32 passed, 30 subtests passed in 0.61s
```

## Findings and blockers for Verdict
1. **A1 test breaks on any module landing (needs a ruling).** `impl/backend/tests/test_api_v2.py::test_behavior_6_api_v2_health_modules_and_fault_gating` asserts `_load_routes()` returns `[]` and that `/api/v2/health` reports `modules == []`. Adding `impl/backend/api_detail.py`, which the brief requires and `api_v2.MODULES` already lists, makes it fail. This will happen to every C or D unit that adds an api module. It is an A1 file outside my write list, so I did not edit it. Someone needs to loosen that assertion, for example to `set(loaded) <= set(MODULES)`, or allow the test.
2. **Run command.** On Node 22, `node --test swipe-ui/tests/v2/` fails because it treats the directory as a module. I used the glob form `node --test "tests/v2/c4_*.test.mjs"`.
3. **Router not on main.** The screen is tested directly with a stub root, plus the harness. `#/handoff/<id>` has no target yet, as granted at GATE-REVISE (c).
4. **Rulings.** RULINGS_2 item 2 and RULINGS_3 item 1 (`set_meta`) do not apply, because C4 writes no meta. RULINGS item 5 is respected: nothing under `audit/data/U5/` or `qa/` was touched.
5. **Other limits.** Mutation spot-check: 5 mutants run against my own code (badge text, code actions, provenance filter, 404, notice condition). The first three and the last were caught by both suites; the 404 mutant was caught by the pytest suite only.
6. **Off-limits files.** The files B2 and D1 own, A1's files, and the pending carry-forward files were not touched. The diff is 17 files, all inside the brief's write list plus the two GATE-REVISE additions.

<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-f97ed1f2-9528-5ee7-b79d-75825913d398?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-f97ed1f2-9528-5ee7-b79d-75825913d398&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

