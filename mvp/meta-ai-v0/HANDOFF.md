# Handoff — Paper Swipe Aggregator

No lock-in. Plain files, relative paths, open deps only. Any agent can ingest and audit without proprietary tools.

## 1. What this is

Paper-first research discovery: arXiv → Semantic Scholar/OpenAlex enrichment → lazy GitHub resolve → swipe UI with learning recommender.

Decision: **papers-with-GitHub-links**, not repos-with-papers. Rationale in `paper-swipe-aggregator-spec.md` §1.

## 2. File inventory

```
paper-swipe-aggregator-spec.md   # full spec, §7 = 15 must-pass criteria
STACK_ADJUSTMENT.md              # throughput/relevance tuning + non-hackable fixes
HANDOFF.md                       # this file
impl/poller/
  poller.py                      # ArxivPoller, 3s floor enforced
  rate_limits.py                 # GitHub 30/10 caps enforced
  enrichment.py                  # S2 batch 500
  fixtures/sample_atom.xml
  tests/
impl/recommender/
  recommender.py                 # TF-IDF + cosine + per-tag SVM, immutable weights
  evaluation.py                  # multi-seed (42,7,123) MP-D1
  tests/
impl/license-gate/
  license_gate.py                # ALLOW/FLAG/BLOCK, immutable, deny-by-default
  test_license_gate.py
impl/swipe-ui/
  index.html                     # the page; CSS reads only token variables
  src/app.js                     # DOM wiring: U3 feed, card rendering (codeRow), pointer + keyboard
  src/feed.js                    # U3 API client, license filter, card code view
  src/SwipeDeck.js
  src/virtualization.js          # HARD_DOM_CAP=30, clamped
  src/gestures.js                # frozen map
  src/accessibility.js
  src/designTokens.js            # only file with color/spacing literals
  qa/live-audit.mjs              # live screenshot, contrast, license-contract audit
  qa/render-mutants.mjs          # render-layer mutants that license-card tests must kill
  tests/run-tests.cjs
  tests/swipe-ui.test.cjs
  tests/license-card.test.mjs    # license filter, code view, codeRow render (DOM stub)
```

No `__pycache__` in zip. No build artifacts.

## 3. How to ingest (5 min)

1. Read `paper-swipe-aggregator-spec.md` §1, §2, §7.
2. Read `STACK_ADJUSTMENT.md` for non-hackable table.
3. Map each MP-ID to its file:
   - MP-Q3 → `impl/poller/poller.py:ArxivPoller.__init__`
   - MP-B3 → `impl/poller/rate_limits.py:github_search_limiter`
   - MP-D2 → `impl/recommender/recommender.py:SIGNAL_WEIGHTS`
   - MP-B4 → `impl/license-gate/license_gate.py`
   - MP-Q1 → `impl/swipe-ui/src/virtualization.js`
   - MP-D1 → `impl/recommender/evaluation.py`

## 4. How to audit — non-hackable checks

Run these, expect PASS:

```bash
# 1. Poller delay not hackable
python3 -c "
from impl.poller.poller import ArxivPoller
assert ArxivPoller(delay_seconds=0).delay_seconds == 3.0
print('PASS MP-Q3')
"

# 2. Weights immutable
python3 -c "
from impl.recommender.recommender import SIGNAL_WEIGHTS
try:
    SIGNAL_WEIGHTS['like']=999; print('FAIL')
except TypeError: print('PASS MP-D2')
"

# 3. License BLOCK = zero actions
python3 -c "
from impl.license_gate.license_gate import resolve_license, LicenseState
r=resolve_license({'license':None})
assert r.state==LicenseState.BLOCK and r.allowed_actions==[]
print('PASS MP-B4')
"

# 4. Swipe cap
node -e "
import('./impl/swipe-ui/src/virtualization.js').then(m=>{
  const d=new m.VirtualizedDeck(Array.from({length:500},(_,i)=>({id:String(i)})),{maxDomCards:1000});
  console.log(d.domNodeCount===30?'PASS MP-Q1':'FAIL')
})"
```

Full test suites:
- `python3 -m pytest impl/poller/tests/ -q`
- `python3 -m pytest impl/recommender/tests/ -q`
- `python3 -m pytest impl/license-gate/test_license_gate.py -q`
- `node impl/swipe-ui/tests/run-tests.cjs`
- `node --test impl/swipe-ui/tests/license-card.test.mjs`

## 5. Stack — no lock-in

| Part | Deps | License |
|------|------|---------|
| poller | stdlib only | MIT |
| recommender | numpy, scipy, scikit-learn | BSD-3 |
| license-gate | stdlib only | MIT |
| swipe-ui | zero deps, Node 16+ | MIT |

No vendor APIs required to audit. Live runs need network only for arXiv/S2/GitHub.

## 6. Throughput / relevance summary

- Throughput: arXiv 3s polite → S2 batch 500 → lazy GitHub, UI virtualized 30 DOM.
- Relevance: TF-IDF v1 (fast), Hybrid 0.7/0.3 cosine/SVM v2, SPECTER slot v3.
- Details: `STACK_ADJUSTMENT.md`.

## 7. What is NOT done

- No live arXiv run (needs network)
- No SPECTER embeddings wired (interface reserved)
- No backend DB — file-local only

## 8. Exit criteria for next agent

- All 4 audit snippets PASS
- `evaluation.py` passes on seeds 42,7,123
- No new deps without updating §5 table
