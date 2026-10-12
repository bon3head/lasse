# Phase 0 Confirmation Audit — Lassë MVP

- **Date:** 2026-10-12 2:50 PM ET
- **Repo:** `/workspace/paper-swipe` (remote `bon3head/lasse`)
- **Scope:** READ-ONLY on product code under `mvp/meta-ai-v0/impl` (no fixes applied there)
- **Python:** `/workspace/.venv-lasse` (pytest 9.1.1, numpy, scikit-learn, requests, feedparser; audit tools installed: ruff, mypy, bandit, mutmut, radon)
- **Base commit audited:** `0ed733555e7a6814af0888e59bc178e4acf19b6d`
- **Raw logs:** `audit/phase0/logs/`

Builder claims (HANDOFF.md §4 "expect PASS" for four snippets + four full suites) and ingest AUDIT.md were verified independently.

---

## 1. Test suite reproduction

| Suite | Command / cwd | Result | Root cause (one line) |
|-------|---------------|--------|------------------------|
| MP-Q3 snippet | `from impl.poller.poller import ArxivPoller; assert ArxivPoller(delay_seconds=0).delay_seconds == 3.0` @ `mvp/meta-ai-v0` | **PASS** | n/a |
| MP-D2 snippet | mutate `SIGNAL_WEIGHTS['like']` | **PASS** (TypeError) | n/a |
| MP-B4 snippet | `from impl.license_gate.license_gate import ...` | **FAIL** | Package dir is `license-gate` (hyphen); Python cannot import `impl.license_gate` |
| MP-Q1 snippet | `node -e "import('./impl/swipe-ui/src/virtualization.js')..."` | **PASS** (`domCap===30`) with `MODULE_TYPELESS_PACKAGE_JSON` warning | n/a for clamp; package.json lacks `"type":"module"` |
| Poller pytest | `pytest tests/ -v` @ `impl/poller` | **32 passed** / 0 failed | n/a |
| Recommender pytest (own dir) | `pytest tests/ -v` @ `impl/recommender` | **0 collected / 1 ERROR** | `ModuleNotFoundError: No module named 'impl'` (tests import `impl.recommender.*`) |
| Recommender pytest (root) | `pytest impl/recommender/tests/ -v` @ `mvp/meta-ai-v0` | **13 passed** | n/a when cwd/PYTHONPATH includes package root |
| License-gate pytest (in-repo) | `pytest test_license_gate.py` @ `impl/license-gate` or from root | **20 ERRORS** / 0 run | Hyphenated dir + `__init__.py` relative import `from .license_gate import ...` → `ImportError: attempted relative import with no known parent package` |
| License-gate (scratch copy) | copy `license_gate.py` + tests to `/tmp/lasse-audit-scratch/license_gate_pkg` (underscore, no relative-package `__init__`) | **20 passed** (+30 subtests) | Confirms logic OK; in-repo packaging broken |
| Swipe-ui | `node tests/run-tests.js` @ `impl/swipe-ui` | **0 passed / 36 failed** | Tests `require` an API the stub does not export (`GESTURE_ACTION_MAP`, `pointerDown`, `designTokens`, etc.); source is a thin ESM stub (~145 LOC JS) mismatched to a 466-line test harness; missing `"type":"module"` is secondary |
| `evaluation.py` MP-D1 | `python -m impl.recommender.evaluation` @ root | **PASS** all seeds 42, 7, 123 | Synthetic corpus; recommender precision@10 reported as 1.0 on all three seeds |

**Verdict vs builder "all suites pass": FALSE for license-gate (in-repo) and swipe-ui; CONDITIONAL for recommender (root-only); TRUE for poller.**

---

## 2. Assertion-quality audit

AST/static count of written asserts (not runtime execution). Full table in `logs/assertion-quality.txt`.

| File | test_functions | real_asserts | zero_assert_tests | only_print | tautological_tests | meaningful |
|------|----------------|--------------|-------------------|------------|--------------------|------------|
| `license-gate/test_license_gate.py` | 20 | 48 | 0 | 0 | 0 | 20 |
| `poller/tests/test_enrichment.py` | 11 | 24 | 0 | 0 | 0 | 11 |
| `poller/tests/test_poller.py` | 16 | 28 | 0 | 0 | 0 | 16 |
| `poller/tests/test_rate_limits.py` | 5 | 5 | 0 | 0 | 0 | 5 |
| `recommender/tests/test_recommender.py` | 13 | 33 | 0 | 0 | 0 | 13 |
| `swipe-ui/tests/run-tests.js` | 36 | 115 | 0 | 0 | 0 | 36 |
| **TOTAL** | **101** | **253** | **0** | **0** | **0** | **101** |

- **Meaningful-test ratio (by written asserts):** 101/101 = **1.000**
- **Caveat:** swipe-ui's 36 tests never reach their asserts successfully at runtime (0/36). Written quality is high; executable verification for UI is currently **0%**. License-gate asserts are meaningful but only executable after scratch packaging.

No `assert True`, `x==x`, print-only, or zero-assert tests found in the scanned files.

---

## 3. Mock / fake data audit

### Data the app/tests actually run on

| Source | Where | Role |
|--------|-------|------|
| `impl/poller/fixtures/sample_atom.xml` | poller tests | Recorded Atom fixture (synthetic arXiv IDs `2401.0000x`, categories cs.LG/CL/CV/AI/stat.ML) |
| FakeClock / Fake S2 POST | `test_poller.py`, `test_rate_limits.py`, `test_enrichment.py` | Injected fetcher/post; no network |
| Synthetic TF-IDF corpus | `recommender/evaluation.py` `build_synthetic_corpus` | MP-D1 offline eval; two-topic papers, seeded RNG citation/star velocities |
| Hardcoded Paper fixtures | `recommender/tests/test_recommender.py` | Unit papers with canned `citation_velocity` / `star_velocity` |
| GitHub license JSON shapes | `license-gate/test_license_gate.py` `_payload(...)` | Minimal `license: {spdx_id,key,name}` dicts; no live GitHub |
| `"Attention Is All You Need (revisited N)"` cards | `swipe-ui/tests/run-tests.js` `makeCard` | Canned UI feed only |

### Live API call paths (code exists)

| Path | Module | Live HTTP? | Wired end-to-end? |
|------|--------|------------|-------------------|
| arXiv Atom query | `poller/poller.py` (`urllib.request.urlopen` → `export.arxiv.org`) | **Yes (callable)** | Not invoked by UI or any orchestrator in-repo |
| Semantic Scholar batch | `poller/enrichment.py` (`S2_BATCH_URL` + urlopen) | **Yes (callable)** | Not wired to poller output automatically; tests inject `post=` |
| GitHub search/resolve | `poller/rate_limits.py` only (limiter helper) | **No client** | Rate limiter only; no `api.github.com` fetch implementation |
| OpenAlex | docs links only | **No** | Comments/DOCS table only |
| License gate | pure function on payload dict | N/A | No fetcher |
| Recommender | in-memory TF-IDF/SVM | N/A | No ingest adapter from poller |
| Swipe UI | local controller stub | **No `fetch` / HTTP** | **Not wired to backend at all** (no API client, no poller/recommender imports) |

**End-to-end poller → recommender → UI:** **DOES NOT EXIST.** HANDOFF §7 already notes no live arXiv run and no backend DB; this audit confirms no glue code and no UI networking.

---

## 4. Static analysis

### Python — ruff

- **128 issues** across impl (mostly style). Top rule codes: UP006 (57), UP045 (17), UP035 (15), UP032 (6), UP031 (5), F401 (4), RUF100 (4), E402 (4), I001 (4).
- Notable non-style: **N999** (invalid package name `license-gate`), **F841** unused locals in `evaluation.py` (`by_id`, `test_set`), unused imports (`scipy.sparse.vstack`, `csr_matrix` in tests).
- Log: `logs/ruff.txt`

### Python — mypy (lenient: `--ignore-missing-imports --allow-untyped-defs --no-strict-optional --follow-imports=skip`)

- Package-path mypy aborted on hyphenated `license-gate` ("not a valid Python package name") — `logs/mypy.txt`
- Per-file run (`logs/mypy-lenient.txt`): **5 errors**, all in `recommender.py` (missing annotations on `pos_idx`/`neg_idx`/`lo`/`hi`; dict value type mismatch in `get_paper_detail`).

### Python — bandit (`-ll`)

- **3 Medium / High-confidence:**
  1. B314 `ET.fromstring` on Atom feed — `poller.py:111` (XML bomb risk on untrusted feed)
  2. B310 `urlopen` — `poller.py:198`
  3. B310 `urlopen` — `enrichment.py:64`
- Low issues present (27 low) but not expanded here.
- Log: `logs/bandit-full.txt`

### JavaScript — `node --check`

- All of `swipe-ui/src/*.js` and `tests/run-tests.js`: **syntax OK**
- Warning when executing: missing `"type":"module"` in `package.json`
- **Obvious dead / unwired code:**
  - `accessibility.js` and `designTokens.js` are **not** re-exported from `src/index.js` (index only re-exports SwipeDeck, virtualization, gestures)
  - `designTokens.js` exports `tokens` (card/chip/motion only); **no `sheet` / `toast`** despite comment and MP-B5 tests
  - Tests expect many symbols (`GESTURE_ACTION_MAP`, `getActionForDirection`, `dragRotation`, `ACTION_LABELS`, `createLiveAnnouncer`, `a11yPairs`, `pointerDown`, …) that **do not exist** in source
  - `types.ts` is documentation-only (no TS build)

---

## 5. Mutation sample

**mutmut:** not used for scoring (hyphenated package + broken imports). Hand-rolled mutants on scratch copies outside the repo (noted).

### License gate (`resolve_state` / action tables) — 5 mutants

| Mutant | Change | Result |
|--------|--------|--------|
| LG1 | Skip ALLOW branch | KILLED |
| LG2 | Skip FLAG branch | KILLED |
| LG3 | Default BLOCK → ALLOW | KILLED |
| LG4 | FLAG grants all CODE_ACTIONS | KILLED |
| LG5 | BLOCK grants all CODE_ACTIONS | KILLED |
| LG0 baseline | Unmutated control | SURVIVED (20 passed) |

**License-gate mutation score: 5/5 = 100%** (when tests can import).

### Recommender scoring / weights — 6 mutants

| Mutant | Change | Result |
|--------|--------|--------|
| RC1 | save weight 2.0 → 0.05 | KILLED |
| RC2 | dislike −1.0 → +1.0 | KILLED |
| RC3 | HybridRanker `alpha` default 0.7 → 0.0 | **SURVIVED** (13 passed) |
| RC4 | CosineRanker.score negates similarities | KILLED |
| RC5 | Remove zero-weight early-return (skip path) | **SURVIVED** |
| RC6 | Swap cosine/SVM blend coefficients | **SURVIVED** |

**Recommender mutation score: 3/6 = 50%.** Survived mutants show hybrid blending / alpha / skip path are weakly tested (cosine+weights covered; HybridRanker blend largely unused by the 13 tests).

**Combined applied mutants: 11; killed 8; survived 3; overall mutation score 8/11 ≈ 72.7%.**
Log: `logs/mutation-handrolled.txt`

---

## 6. Spec §7 must-pass reconciliation (15 items)

| ID | Criterion (short) | Verdict | Evidence |
|----|-------------------|---------|----------|
| MP-D1 | P@10 beats popularity baseline by 20% | **CONFIRMED** | `python -m impl.recommender.evaluation` PASS on seeds 42,7,123; `test_mp_d1_precision_beats_baseline_by_20_percent` PASS. Note: fully synthetic; reported recommender P@10 = 1.0 every seed |
| MP-D2 | Signal weights: save > like > dwell; dislike demotes | **CONFIRMED** | Unit tests PASS from root; `SIGNAL_WEIGHTS` MappingProxyType immutable (snippet PASS). Actual weights: save=2.0, like=1.0, dwell=0.3, dislike=−1.0 |
| MP-D3 | Cold-start with empty profile | **CONFIRMED** | `test_cold_start_with_empty_profile` PASS |
| MP-D4 | Detail exposes abstract, key results, code link, license, citation velocity | **FALSE_CLAIM** (as UI criterion) | Recommender `get_paper_detail` unit test PASS; spec verification is "UI audit of detail sheet" — no detail-sheet UI exists; swipe tests fail |
| MP-B1 | arXiv categories cs.LG/CL/CV/AI/stat.ML | **CONFIRMED** | Fixture-based parser/query tests PASS (32/32 poller suite) |
| MP-B2 | S2 enrichment ≥95% coverage | **UNTESTABLE** (live) / gate **CONFIRMED** (unit) | Coverage-gate unit tests PASS with Fake S2; no live coverage report; HANDOFF admits no live run |
| MP-B3 | GitHub ≤30 req/min auth; no code search | **CONFIRMED** (harness) | `test_rate_limits.py` PASS; limiter exists. No actual GitHub HTTP client to misuse |
| MP-B4 | allow/flag/block; unlicensed blocks code actions | **FALSE_CLAIM** (suite-as-shipped) | In-repo pytest: 20 ERRORS; HANDOFF snippet import fails. Logic **works** in scratch (20/20). States are ALLOW/FLAG/BLOCK (not brief CLEAR/…) |
| MP-B5 | Design tokens: cards, chips, sheets, toasts | **FALSE_CLAIM** | `tokens` has card/chip/motion only; no sheet/toast; not exported from index; token tests FAIL |
| MP-Q1 | ≤30 DOM cards; 60 fps | **PARTIAL / UNTESTABLE** | Cap clamp CONFIRMED (snippet + `HARD_DOM_CAP=30`). 60 fps profile: **UNTESTABLE** (no perf harness). Full UI suite FAIL |
| MP-Q2 | Single primary swipe per card; no nested swipeables | **FALSE_CLAIM** | `SwipeDeck.REJECTS_NESTED_SWIPEABLES` undefined; related tests FAIL |
| MP-Q3 | 3s arXiv delay + malformed Atom retry | **CONFIRMED** | Snippet PASS; polite-delay + retry tests PASS |
| MP-Q4 | WCAG 2.1 AA via Astryx | **FALSE_CLAIM** | Tiny a11y stub (`announce` needs `document`); no axe audit; a11y tests FAIL |
| MP-Q5 | Official docs linked in comments | **CONFIRMED** | arXiv, GitHub, S2, OpenAlex URLs present in poller/recommender/license_gate module docs |
| MP-Q6 | `onSwipe` / `onCardLeftScreen` semantics | **FALSE_CLAIM** | Stub has ordering in `commitSwipe`, but public API ≠ test contract; gesture/deck tests FAIL |

**Scoreboard:** CONFIRMED 7 · FALSE_CLAIM 6 · UNTESTABLE/PARTIAL 2 (MP-B2 live side + MP-Q1 fps). Counting MP-B2 as UNTESTABLE and MP-Q1 as PARTIAL.

---

## 7. License-gate logic review (vs `/workspace/paper_feed/brief.md` §6)

Brief requires states CLEAR / COPYLEFT / RESTRICTED / NO_LICENSE / UNKNOWN, coverage of **code + weights + data**, NO_LICENSE blocking, and **strictest-wins** across modalities.

| Brief requirement | Impl (`license_gate.py`) | Gap |
|-------------------|--------------------------|-----|
| Code license gate | Yes: GitHub `license` object → ALLOW / FLAG / BLOCK | Naming differs (ALLOW≈CLEAR permissive subset; FLAG≈COPYLEFT; BLOCK≈NO_LICENSE/UNKNOWN/other) |
| Weights license | **Absent** (0 matches for weights/dataset license fields) | Not implemented |
| Data license | **Absent** | Not implemented |
| NO_LICENSE / null → block | **Yes** — null/`NOASSERTION`/`other`/unknown → BLOCK; `allowed_actions == []` | Aligns with brief for code |
| Strictest-wins across code+weights+data | **Absent** | Single-modality resolver only |
| RESTRICTED (NC/RAIL/Llama) | **Absent** as distinct state | Unknown/custom SPDX falls through to BLOCK (conservative for code, but no RAIL/NC taxonomy) |
| PATENT_FLAG overlay | **Absent** | n/a |

**Verdict:** Code-only allow/flag/block with deny-by-default is real and (when importable) well-tested. It does **not** meet the brief's multi-artifact (code+weights+data) strictest-wins gate. FLAG also grants zero code actions (stricter than brief COPYLEFT "enabled with warning").

---

## Top issues by blast radius

1. **No E2E product path** — poller/enrichment/recommender/license-gate/UI are disconnected; UI has zero backend wiring.
2. **Swipe-ui stub vs test suite** — 0/36; builder/HANDOFF implied UI MPs verified; API surface largely missing.
3. **License-gate unimportable in-repo** — hyphen package name + relative `__init__` → all 20 tests ERROR; HANDOFF MP-B4 snippet fails.
4. **Brief license gate unfinished** — no weights/data/strictest-wins; product legal posture incomplete.
5. **Recommender hybrid path weakly tested** — mutants RC3/RC5/RC6 survived; alpha/blend/skip under-guarded.
6. **MP-D1 perfect synthetic scores** — P@10=1.0 every seed; gate is gameable / not evidence of real ranking quality.
7. **Recommender imports require meta-ai-v0 root** — suite fails from own directory (`No module named impl`).
8. **Bandit Medium: XML + urlopen** — Atom parse / URL fetch without defusedxml or scheme allow-list.
9. **Missing `"type":"module"`** — Node warning; ESM/CJS footgun for swipe-ui consumers.
10. **Design tokens / a11y incomplete** — MP-B5/Q4 not met; dead modules not in barrel export.

---

## Commands cheat-sheet (repro)

```bash
source /workspace/.venv-lasse/bin/activate
cd /workspace/paper-swipe/mvp/meta-ai-v0
python -c "from impl.poller.poller import ArxivPoller; assert ArxivPoller(delay_seconds=0).delay_seconds==3.0; print('PASS MP-Q3')"
(cd impl/poller && python -m pytest tests/ -q)                 # 32 passed
python -m pytest impl/recommender/tests/ -q                   # 13 passed
(cd impl/recommender && python -m pytest tests/ -q)           # collection ERROR
python -m pytest impl/license-gate/test_license_gate.py -q    # 20 errors
(cd impl/swipe-ui && node tests/run-tests.js)                 # 0 passed, 36 failed
python -m impl.recommender.evaluation                         # MP-D1 multi-seed PASS
```

Scratch license-gate (outside repo, for logic check only):
`/tmp/lasse-audit-scratch/license_gate_pkg` → 20 passed.

---

## Artifacts

- This file: `audit/phase0/FINDINGS.md`
- Logs: `audit/phase0/logs/*`
- Checksums: `audit/phase0/MANIFEST.sha256`
