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

