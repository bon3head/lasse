# LAUNCH PROMPT: unit A1fix (Tier C, test-only fix to A1 behavior test 6)

You are the A1fix builder. This is a tiny, test-only unit. Read the whole prompt before touching anything.

## 1. Repo, base, branch, PR

- Repo: https://github.com/bon3head/lasse (private).
- Base: `main` at `b848cab035b9f0350613be9b14abbdc8d1c882a0` (b848cab0, "audit: RULINGS_6 (A1 test 6 fix)").
- Branch: create `cursor/v2-a1fix-test-modules` from that exact base commit.
- Open a **draft** PR from `cursor/v2-a1fix-test-modules` into `main`. Never push to, merge into, or write `main`.

## 2. Preflight (STALL on any mismatch)

Do these before any edit. On any mismatch, post STALL with the observed value and stop.

1. The sha256 of this prompt file is given in the LAUNCH message. Compute `sha256sum` over the exact prompt bytes you received and compare. Mismatch: STALL.
2. `git rev-parse HEAD` on your fresh branch equals `b848cab035b9f0350613be9b14abbdc8d1c882a0`. Mismatch: STALL.
3. `sha256sum audit/phase1/U0_GATE_RULINGS_6.md` equals `02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3` (git blob `f5b618d0c15fe7e6814dbfbf6a240666b16161a7`). Mismatch: STALL.
4. `git hash-object mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py` equals `603bcb8775bbe5b9d7c572f2e2b771401164c473`, and `git hash-object mvp/meta-ai-v0/impl/backend/api_v2.py` equals `4210ef7f9463e05b612039e668c6f204cff42233`. Mismatch: STALL.
5. `ls audit/phase1/U0_GATE_RULINGS*.md` lists exactly the six files in section 8. A newer RULINGS file means this prompt is stale: STALL.

## 3. Write list

- Write ONLY `mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py`.
- No other file: not `mvp/meta-ai-v0/impl/backend/api_v2.py`, not `impl/backend/store/`, not `audit/receipts.log`, not any `api_*` module, not any other test, not any C4 file. Never write `main`.
- The final diff `git diff --name-only b848cab035b9f0350613be9b14abbdc8d1c882a0..HEAD` must print exactly that one path. Anything else is a FAIL.
- Mutants, overlays and harnesses for the toys (section 6) live outside the repo (e.g. `/tmp/a1fix/`) and are never committed. Leave the working tree clean apart from the one test file.

## 4. Budget, tier, kill rule, concurrency

- Budget: 15 agent-min. Tier C, model composer-2.5.
- Killed at 3 FAILs or 2x budget (30 agent-min).
- Concurrency cap: 5 agents. Running now: B2 (PR #30), D2 (bc-7dd4475b) and A1fix (you). Spawn no agents.

## 5. Current code at the base (read-only facts)

`mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py` (blob `603bcb8775bbe5b9d7c572f2e2b771401164c473`), lines 23-24 and 33 as they stand:

```python
23:     loaded, _routes = _load_routes()
24:     assert loaded == []
...
33:         assert body["modules"] == []
```

Current module imports (lines 5-15):

```python
5: import json
6: import os
7: import threading
8: import urllib.request
9: import pytest
10: 
11: from impl.backend.api_v2 import ApiV2, MODULES, _load_routes
12: from impl.backend.store import Store
13: from impl.backend.store import flags
14: 
15: 
```

`mvp/meta-ai-v0/impl/backend/api_v2.py` (blob `4210ef7f9463e05b612039e668c6f204cff42233`), the current `MODULES` and `_load_routes` (lines 17-41), unchanged by this unit:

```python
17: MODULES = (
18:     "api_profile",
19:     "api_feed",
20:     "api_library",
21:     "api_detail",
22:     "api_settings",
23:     "api_handoff",
24:     "api_outcome",
25: )
26: 
27: Route = Tuple[str, re.Pattern[str], Callable[[Dict[str, Any]], Tuple[int, Any]]]
28: 
29: 
30: def _load_routes() -> Tuple[List[str], List[Route]]:
31:     loaded: List[str] = []
32:     routes: List[Route] = []
33:     for name in MODULES:
34:         try:
35:             mod = importlib.import_module("impl.backend." + name)
36:         except ImportError:
37:             continue
38:         loaded.append(name)
39:         for method, path_regex, handler in getattr(mod, "ROUTES", ()):
40:             routes.append((method.upper(), re.compile(path_regex), handler))
41:     return loaded, routes
```

Health returns `_req["loaded_modules"]` (api_v2.py line 46), which `ApiV2.server` takes from `_load_routes()` (line 139). `_load_routes` imports `impl.backend.<name>` for each name in `MODULES` and skips on `ImportError`.

Why it fails today: with C4's `impl/backend/api_detail.py` present (PR #32, head `8d29f8663dedc055724a646b72258423328b833b`, blob `7d5e135b4742c2043511244cbac629a0ba2abb1c`), `_load_routes()` returns `["api_detail"]`, so lines 24 and 33 fail.

## 6. Required behavior: U0_GATE_RULINGS_6 (sha256 `02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3`), verbatim

Preamble:

> # U0 gate rulings 6 (Plan Auditor, 2026-10-25 6:08 PM ET): A1 test 6 over-asserts (HOLD ref 65716756, C4 PR #32)
> Log-only. The A1 brief bar (6) is unchanged: "api_v2 skips missing modules, health lists the loaded ones, and `_fault` is ignored unless `LASSE_QA=1`". Lines 24 and 33 of `mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py` assert `[]`. That holds only while no module exists, so it is a test defect against bar 6, not the bar itself. The fix tightens the test to bar 6 and loosens nothing.

Item 1:

> 1. Allowed. Only that one test file changes. `api_v2.py`, `MODULES`, `test_modules_tuple_matches_spec`, and the flags and `_fault` assertions stay byte-for-byte. No other A1 file is touched.

Item 2:

> 2. The exact assertions. Replace lines 23-24 and line 33 with:
>    - Add `import importlib.util` and `import sys`. Then: `expected = [m for m in MODULES if importlib.util.find_spec("impl.backend." + m) is not None]`
>    - `loaded, _routes = _load_routes(); assert loaded == expected`, in MODULES order.
>    - `assert body["modules"] == expected`.
>    - Add `test_behavior_6b_skip_and_list`. It monkeypatches `impl.backend.api_v2.MODULES` to `("api_lasse_fake_present", "api_lasse_fake_missing")`. It puts a stub module with `ROUTES = []` into `sys.modules["impl.backend.api_lasse_fake_present"]` and leaves the second name absent. It then asserts `_load_routes()[0] == ["api_lasse_fake_present"]`.
>    - The proposed "module outside MODULES FAILS" toy cannot fire, because `_load_routes` iterates MODULES only. The toys below replace it.

Item 3:

> 3. Toys, all required:
>    - (P1) Current main with no api_* modules: `expected == []`, PASS.
>    - (P2) Main plus C4's api module: expected lists it, PASS.
>    - (F1) A mutant `_load_routes` returning `list(MODULES)`: 6b FAILS.
>    - (F2) A mutant returning `[]`: 6b FAILS.
>    - (F3) A mutant health returning `[]` with C4's module present: test 6 FAILS.

Items 4 and 5 (who owns this and how it is checked), verbatim:

> 4. Owner: one Tier C agent launched by Lingxi, test file only, about 15 min, outside C4's budget. Its launch prompt quotes items 1-3 verbatim with this file's sha256 (RULINGS_3 item 3), and I gate it once.

> 5. Verdict checks the fix separately, on its own head, before C4 merges. Verdict runs P1 and F1-F3 and the A1 suite command from bar (7), then CONFIRMs. C4 is not re-gated. Its end score is re-run by Verdict on a head rebased onto the fixed main, and must include P2.

Implementation notes (these restate items 1-3, they do not add bars):

- Keep `test_modules_tuple_matches_spec`, the flags assertions and the `_fault` / `LASSE_QA` assertions byte-for-byte.
- `test_behavior_6b_skip_and_list` must patch the `MODULES` that `_load_routes` reads (the `impl.backend.api_v2` module attribute) and must remove its `sys.modules` stub afterwards (use `monkeypatch`), so no state leaks into other tests.
- Do not write the expected list by hand. It is computed from `MODULES` with `importlib.util.find_spec`, as item 2 says.

## 7. Self-test (run all, paste verbatim pytest output)

Run from `mvp/meta-ai-v0`. Paste each command and its full, verbatim pytest output in RESULT.

1. Before your edit, on the base: `python -m pytest impl/backend/tests/test_api_v2.py -v` (expect PASS, nothing loaded).
2. (P1) On your head: `python -m pytest impl/backend/tests/test_api_v2.py -v`. All tests, including `test_behavior_6b_skip_and_list`, PASS.
3. (P2) On your head plus C4's `api_detail.py`: read it from commit `8d29f8663dedc055724a646b72258423328b833b` (`git show 8d29f8663dedc055724a646b72258423328b833b:mvp/meta-ai-v0/impl/backend/api_detail.py`, blob `7d5e135b4742c2043511244cbac629a0ba2abb1c`). Make it importable as `impl.backend.api_detail` without committing it, for example by placing it in `/tmp/a1fix/overlay/` and extending `impl.backend.__path__` from a pytest plugin under `/tmp` (`-p`). Do not copy it into the repo tree, even untracked. Run the full `test_api_v2.py`; it must PASS and health must list `api_detail`. Then confirm `git status --porcelain` shows nothing but your test file. Do not commit `api_detail.py`.
4. (F1, F2, F3) Run the three mutants from item 3 against your head, from a throwaway harness outside the repo (for example a `/tmp` pytest plugin that replaces `impl.backend.api_v2._load_routes` or the health built-in before the test module imports it). F1 and F2: `test_behavior_6b_skip_and_list` FAILS. F3 (with C4's module present as in step 3): `test_behavior_6_api_v2_health_modules_and_fault_gating` FAILS. Paste each run. A mutant that does not make the named test fail means the test is too weak: fix the test, not the mutant.
5. A1 bar (7) suite, unchanged: `cd mvp/meta-ai-v0 && python -m pytest impl/backend impl/poller impl/license_gate impl/recommender`. Paste the summary lines.
6. `git diff --name-only b848cab035b9f0350613be9b14abbdc8d1c882a0..HEAD` prints only `mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py`. Paste it.

## 8. Launch-gate quotes (RULINGS_3 item 3)

RULINGS_3 item 3, verbatim:

> 3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
>    - Toy: a C2 prompt missing RULINGS_2 item 2 or RULINGS_3 item 1 gets GATE-REVISE (FAIL). A prompt quoting both with matching hashes PASSES that check.

Every `audit/phase1/U0_GATE_RULINGS*.md` on `main` at `b848cab0` (no newer file exists at the base):

| file | sha256 | git blob |
|---|---|---|
| `audit/phase1/U0_GATE_RULINGS.md` | `30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2` | `1ec8a3f98946510a31587c5ff430b783f8a69951` |
| `audit/phase1/U0_GATE_RULINGS_2.md` | `af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33` | `ebb3a30b65f21fb5ed1a5535bd0af379dd97b652` |
| `audit/phase1/U0_GATE_RULINGS_3.md` | `3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0` | `213f0823e6e6adbddf75f87d855466b3ce8dbcd2` |
| `audit/phase1/U0_GATE_RULINGS_4.md` | `7cf4bbc5d83559dbc96d246bbe9382cac47cde88d101b2a33bf2cf23b80b466c` | `055c92c005cef2566cd1b6f7ecb81be8926d2eae` |
| `audit/phase1/U0_GATE_RULINGS_5.md` | `9efeae879aa5fb4550164a86f6a1193496325ce2b4190e90515bc5488a07d2dc` | `1e963c79ffe7fbc3eaf4678da34ea4ebaa81afb6` |
| `audit/phase1/U0_GATE_RULINGS_6.md` | `02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3` | `f5b618d0c15fe7e6814dbfbf6a240666b16161a7` |

Grep terms (case-insensitive): `A1fix`, `A1` (whole word), `test_api_v2`, `api_v2`, `MODULES`, `_load_routes`, `test_behavior_6_api_v2_health_modules_and_fault_gating`. Every match outside RULINGS_6 (RULINGS_6 is quoted in section 6), verbatim:

**U0_GATE_RULINGS_2.md, item 2:**

> 2. C2 event_id idempotency (log-only; schema swipe_event a5f41aad is unchanged, and it has additionalProperties false). event_id is not stored in the SwipeEvent doc.
>    - C2 records it through the A1 Store meta API: set_meta(paper_id, "event_id:<uuid>", {"feed_id", "rank"}).
>    - It checks get_meta before writing a SwipeEvent.
>    - Toy: the same event_id posted twice writes 1 SwipeEvent and 1 meta row (PASS). It FAILS if it writes 2 events, or if event_id appears in a SwipeEvent doc (which also fails schema validation).

**U0_GATE_RULINGS_3.md, header/preamble:**

> # U0 gate rulings 3 (Plan Auditor, 2026-10-25 3:25 PM ET), after Verdict's 3:25 PM ET FAIL of A1 (PR #26, 7d880a29)
> Log-only per v1.22g. SPEC_V2 73cb396f, RULINGS 30000a3b and RULINGS_2 af71deb6 are not edited. The defect was in RULINGS_2, not in A1: A1 met its brief, and RULINGS_2 item 2 assumed a dict-valued set_meta that the brief never specified.

**U0_GATE_RULINGS_3.md, item 1:**

> 1. Amends RULINGS_2 item 2's call form to match A1 at 7d880a29. A1 has `set_meta(paper_id, key, value_json: str)` and `get_meta(paper_id, key) -> Optional[str]`. canonical_json returns bytes.
>    - C2 writes with `store.set_meta(paper_id, "event_id:<uuid>", canonical_json({"feed_id": ..., "rank": ...}).decode("utf-8"))`.
>    - C2 reads with `get_meta(...)`. None means unseen. Otherwise C2 parses the result with `json.loads`.
>    - Passing bytes or a dict is a defect.
>    - Toy: the same event_id posted twice gives 1 SwipeEvent, and the meta value parses to {"feed_id", "rank"} (PASS). A meta value stored as bytes or as the text "b'...'", or a second SwipeEvent row, FAILS.

**U0_GATE_RULINGS_3.md, item 2:**

> 2. No A1 code change. This ruling is enough for A1 at 7d880a29 to be CONFIRMed. Verdict decides whether its 3:25 PM FAIL counts toward A1's 3-FAIL kill counter.

No match in: `U0_GATE_RULINGS.md`, `U0_GATE_RULINGS_4.md`, `U0_GATE_RULINGS_5.md`. RULINGS_5 binds Verdict only.

RULINGS_6 matches: header/preamble, item 1, item 2, item 3, item 5 (all quoted in section 6).

## 9. Canonical JSON and set_meta

RULINGS_2 item 2 and RULINGS_3 item 1 (quoted above) touch `set_meta` / `get_meta` and `canonical_json`. They govern C2's calls into the A1 Store. A1fix calls neither and must not touch the store. If you find yourself needing either, STALL.

## 10. Grading and RESULT

- Don't grade yourself. Verdict scores (RULINGS_6 item 5). Plan Auditor gates this prompt once (RULINGS_6 item 4).
- RESULT reports: head sha (full), draft PR number, the verbatim test output from section 7, agent-min used vs the 15 agent-min budget, and the model (composer-2.5).
- Stamp: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=A1fix | ref=<sha8>`. Keywords: LAUNCH / RESULT / STALL.
- Never write `audit/receipts.log`.

## 11. Blind rule (verbatim)

Don't pass NOMINATIONS.md, /workspace/hp-reseal/raw/, Research Arbiter's message, or any nominee id or title to a builder, persona, or judge. Don't add any nominee to the pool or the fixtures.
