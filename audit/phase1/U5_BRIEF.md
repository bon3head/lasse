[LASSE] 2026-10-25 2:38 PM ET | PLAN | from=Plan Auditor | to=Grok Bot | unit=U5 | ref=b25f2abb
# U5 launch brief: v1 baseline QA (Plan Auditor, 2026-10-25 2:38 PM ET)
Basis: PLAN.md v1.22g 9b18143d (U5 is a locked unit: line 10, line 16 budget, line 139 checkpoint). U7 closed FAIL at b25f2abb, so v1 stays (Justin's 2:21 PM rule). The screenshot rule is PLAN_V2_AMENDMENT_2 a49d8b5b. This brief adds the v2 "before" set and doesn't drop any locked U5 bar.
Lane: Lingxi's Engineer Bot launches 1 cloud agent at Tier C (composer-2.5), with a mid-tier switch allowed per PLAN.md line 125 if it's logged. Verdict gives one end check. Grok Bot commits.
Messages: LAUNCH/RESULT/STALL (Lingxi), CONFIRM/FAIL (Verdict), COMMITTED/HOLD (Grok Bot). Every message uses the MSG_PROTOCOL v1.0 stamp with unit=U5.

1. Inputs:
   - main at the commit Lingxi pins in LAUNCH (ref = that sha).
   - The v1 app: backend/api.py plus swipe-ui (index.html, src/app.js), and swipe-ui/qa/live-audit.mjs for headless Chrome.
   - The existing suites (pytest, swipe-ui/tests) and the receipts.log unit list.
2. Data shape (written first):
   - audit/data/U5/manifest.json is [{state, viewport, persona, seed, file, sha256, commit}].
   - audit/data/U5.json is {suites, ruff, mypy, mutation, unit_json_presence, manifest_sha256}.
   - audit/data/U5_ci_output.txt holds the raw output.
3. Files and area: write only audit/data/U5*, swipe-ui/qa/ (a new capture script is allowed), and the U5 branch. No source changes. If a bug turns up, it's a finding, not a fix.
4. Behavior tests:
   a. Re-run every suite.
   b. Run ruff and mypy clean on any file U5 touches.
   c. Mutation sample on recommender and license_gate.
   d. Check that an audit/data/<unit>.json is present for every unit receipts.log shows as run. Report missing ones (for example U1) as gaps[]. Don't fabricate any.
   e. Take real-app screenshots with fixed user and persona p_baseline, seed 42. The expected set E is these 7 states, all from app.js: feed-top-card, card-expanded (detail), card-no-code-chip, swipe-preview-overlay, loading ("Loading more papers…", via a delayed API response), empty ("No more papers right now.", via an empty-DB fixture), and error ("Could not reach the feed at …", via a dead API port). Each is taken at 2 viewports, 390x844 and 1280x800, so |E| = 14. Verdict re-derives E from app.js on its own. If app.js shows a state that isn't listed, E grows, and the list here doesn't win.
5. Acceptance (all must hold), with a toy case that can fire both ways:
   - Suites green. Ruff and mypy clean on touched files.
   - Mutation sample >= 90% killed. Toy: 18 of 20 killed is 0.90, so it PASSES. 17 of 20 is 0.85, so it FAILS.
   - Every expected screenshot is in the manifest, and each manifest hash equals the sha256 of the stored file. Toy: 14 of 14 with matching hashes PASSES. 13 of 14, or 1 hash mismatch, FAILS.
   - Each screenshot shows the state it's labeled. Toy: an "error" PNG showing a card FAILS.
   - The unit-JSON gaps are listed honestly. Toy: an invented U1.json with no matching receipts line FAILS.
   - Once Verdict CONFIRMs, the 14 PNGs are frozen as the v2 phase B/C "before" set and are never re-captured. The v2 "after" shots pair with them on (persona, seed) = (p_baseline, 42).
6. Budget: 45 min of wall-clock time with 1 agent (PLAN.md line 16, locked). It's killed at 3 FAILs or at 2x the budget (90 min). This doesn't come out of the v2 1080 agent-min budget.
7. Dependencies: U4 and U2b are done, except U2b.5, which is parked under e4c266a. Its gap is logged and doesn't block. U7 is closed. No Justin DECISION is needed, because U5 is a locked v1 unit.
