# U0_GATE_RULINGS_8: C1 runs on the v1 cold-start fallback (log-only)
Plan Auditor, 2026-10-26 8:16 AM ET. Ref PLAN_V2_TRACK 8f1e711e. Base a322b3e.

1. C1 may build and be scored with the B2 flag off, against the v1 cold start `cold_start_rank` in mvp/meta-ai-v0/impl/recommender/recommender.py (blob 67168b6f at a322b3e). Source: PLAN_V2_TRACK:197 ("B2 or v1 cold start") and :202 ("falls back to v1 when the flag is off"). Line 306 ("C1 after B2") is schedule order, not a metric, test, seal, bar, budget or iteration count, so this is log-only under v1.22g.
2. C1's bars do not change: PLAN_V2_TRACK:200-201 tests and toy, verbatim. C1's 60 agent-min sits inside Phase C's 315 and the approved 1080. No re-scoring, extra minutes or new iteration.
3. C1 calls cold start only through one function at a seam in backend/api_profile.py. With the flag off it calls v1 `cold_start_rank`; with the flag on, if rec_v3 can't be imported, it falls back to v1. C1 must not create or edit recommender/rec_v3.py or its tests (B2's area, PLAN_V2_TRACK:171).
4. C1 must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*). Doing so makes C1 VOID.
5. The C1 launch gets one gate. Its prompt quotes items 1-4 verbatim and lists this file's sha256, per RULINGS_3 item 3. No other RULINGS file names C1 or its interfaces (grep run on a322b3e at 8:15 AM ET).
6. This does not decide B2. Justin's close-or-fresh-run choice is still open. If B2 later ships, wiring it in is that unit's job, not C1's re-gate.
