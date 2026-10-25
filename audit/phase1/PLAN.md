# Lassë Phase 1 build plan (v1.4, executes as Phase 2)
Inputs (sha256): FINDINGS.md 550dcfaaa7ae0da3a2e8c63920133508443435b37edd0624960dca425978d5d1 | SCOPE.md c1f2abc3fecab590d782b2424133849b4b1fd2f78a5637bc0b2ef11b9562f5e9 | RECSYS_SPEC.md c130b9187177fa931df862dbb77a33e930af16f2ac4b51f1c92f35e8c7223284 | ROLES.md 50b0fa63b4422e89d53ccb1e8b843bb96fc07e122598ffcffe1d86366ad86bc3
Supervisor: Lingxi (ROLES #2). Reviewer: Verdict (#6). Gate: Plan Auditor (#5). Merge: Justin only.

## Units (sequential, each its own PR, each verifiable alone)
U1 (cheap agent, mechanical): rename impl/license-gate -> impl/license_gate, fix imports so every suite runs from its own dir and root; add type:module. Must-pass: poller 32/32, recommender 13/13, license_gate 20/20 from both cwd; `node --test` collects all swipe-ui tests.
U2 (Opus, high blast): recommender per RECSYS_SPEC A1-A7. Must-pass: A1-A7 green on code; injected mutants RC3, RC5, RC6 each fail >=1 test (mutation receipt); A6 NDCG@8 hybrid >= popularity+0.05 and <0.98.
U3 (Opus): E2E backend. poller (live arXiv + HF Papers) -> sqlite store -> recommender -> JSON HTTP API; defusedxml; urlopen scheme assert. Must-pass: integration test hits a live endpoint (marked `live`, skipped offline) and a recorded-snapshot test with real assertions on fields; no fixture data served by default; the snapshot test runs in CI by default, live test is extra; bandit 0 Medium.
U4 (Opus): swipe-ui rewritten against U3 API via fetch: gesture, deck, virtualization, keyboard, one aria-live region; Material/Astryx refs and PSTACK unslop pass are guidance, not must-pass. Must-pass: all colors/spacing come from one tokens file (grep finds no hex literals outside it); 4.5:1 text contrast on the screenshot; reduced swipe suite 100% (deferred tests skipped not deleted, list recorded); screenshot of live feed with real arXiv IDs.
U5 (cheap agent): QA. Re-run all suites, ruff/mypy clean on touched files, mutation sample >=90% killed on recommender+license_gate, screenshots, receipts.

## Global bar
Every test has a behavioral assert; no print-only tests; hash-confirm on each handoff in audit/receipts.log.

## Kill criteria
Budgets per unit (one cloud-agent run each, wall clock): U1 30 min, U2 90 min, U3 120 min, U4 120 min, U5 45 min. "2x budget" means 2x these.
Any unit: 3 failed iterations or 2x budget -> stop, return to orchestrator, no pivot without Plan Auditor PASS. Scope additions outside SCOPE.md -> rejected. Cut items (#4 multi-artifact gate, #10 full a11y) stay cut.

## Open, not blocking
Save weight 2.0 vs brief +3 kept at 2.0. epsilon, half-life untuned until offline replay.

## v1.2 fold-in: META_CLAIMS.md (a923c0e834ab1204a597481d71de6c12c29f435f4242428326094b7e6bfda1c9), U3 only
- Seed papers come from the canonical IDs in META_CLAIMS. Papers with no arXiv ID (AlphaFold 3, Sora) go through a non-arXiv source path or get dropped; no seed is fabricated.
- Repo links are resolved live and follow redirects (Qwen2.5 to Qwen3, SWE-bench org move). Stored links are never trusted. A paper with no official code is marked NO_CODE, not linked.
- Rate limiter must-pass: arXiv delay >= 3.0s, tested with max(d, 3.0) semantics; S2 batch <= 500; GitHub search 30/min and code search 10/min, both with auth, with separate counters. Issues semantic/hybrid search, if called, gets its own 10/min counter.
- The 9 claims listed as banned in META_CLAIMS stay out of code, docs and specs.

## v1.3: U2b algorithm data collection (Justin approved in orchestrator chat, Oct 12, 2026, 3:05 PM ET)
Runs after U2 merges, in parallel with U3/U4. Read-only on the recommender. U1/U2 and their bars are unchanged.
- U2b.1 (cheap model, 30 min): headless copy of the scoring loop only, no network, frozen paper snapshot. Must-pass: scores exactly equal the real U2 recommender on that snapshot.
- U2b.2 (cheap model, 60 min): seeded synthetic users plus adversarial ones (all-skip, all-save, cold start, single topic, timing extremes). Log coverage, diversity, how fast the feed collapses onto a narrow set, and NDCG stability. Must-pass: every run reproduces from its seed; the summary carries a sha256.
- U2b.3 (strong model, 90 min): 3-5 research-backed personas grounded in real papers swipe through the copy and record why they saved or skipped. Must-pass: every judgment cites a real arXiv ID; persona specs are written and hashed before any run.
- U2b.4: findings only. Any recommender change (save weight, epsilon, half-life) goes into a new plan version and returns to Plan Auditor for a gate.
Hard rules: testers never edit recommender code. Any mismatch between the copy and the real recommender halts U2b. The existing kill criteria apply.

## v1.4 integrity rules (all units; proposed by Plan Auditor, adopted by orchestrator under Justin's must-pass mandate)
- Before a unit starts, its must-pass bars, test files, metrics code, seeds, frozen snapshot and persona specs are sha256'd into receipts.log. Any later change voids that unit's PASS.
- No agent edits tests, thresholds, skip lists or the eval harness inside its own unit. Changing a bar needs a new plan version and a Plan Auditor gate.
- A sealed hold-out snapshot and seed set is never shown to the builder. Verdict runs it at review. The unit fails if hold-out NDCG@8 is more than 0.05 below visible NDCG@8, or if any hold-out must-pass fails.
- Canary: a known-bad recommender is injected, and both the U2b metrics and the persona tester must flag it. If either misses it, the harness counts as broken.
- The persona tester sees only the cards, never scores or recommender source, and must be a different model or session from the one that built U2.
- No special-casing: grep the impl for seed IDs, persona names and test-only branches. Any hit fails the unit.
- A self-reported PASS does not count. Verdict re-runs every must-pass from a clean checkout and records the output hash.
- Plan hacking stops the agent and returns the unit to Plan Auditor. That covers rewriting your own scope, budget or bar, splitting a failed unit to reset its iteration count, and relabeling a fail as deferred. Deferrals need Plan Auditor sign-off.

## v1.5: U6 paper-to-dev pipeline (Justin's direct order, Oct 12, 2026, 3:23 PM ET; this overrides the SCOPE.md addition ban for U6 only)
Product goal: Lassë doesn't stop at surfacing papers. It helps Justin apply a paper and its repo to his own dev process, and it hands work off between AI agents based on what a paper needs. U6 runs after U5 and doesn't change U1-U5 or their bars.
- U6.1 (strong model): a paper-to-action spec. From a saved card (arXiv ID plus resolved repo, or NO_CODE), write a short "apply this" brief covering the technique, where it fits in the target repo, and a minimal experiment. Must-pass: every claim in the brief cites the paper section or a repo file path, and no brief exists for a fabricated or unresolved repo.
- U6.2: dynamic agent handoff. A saved paper's brief routes to the right role (research, a cheap mechanical builder, or a strong builder) through a handoff envelope that carries the brief hash, the target repo, and its must-pass bars. Must-pass: every handoff is logged in receipts.log with the brief hash, the receiving agent can't edit the envelope's bars, and handoffs fall under Gate supremacy and No role duplication.
- U6 gets its own detailed bars and budget in a later plan version, gated by Plan Auditor before U6 starts. Until then this section records direction only and authorizes no work.

## Ruling, U1 iteration 3 (Plan Auditor, 3:23 PM ET)
A discovery shim is in scope only if it registers exactly one test() per existing check (36) and changes no name, assert, or count. Verdict confirms this. Iteration 3 is the last one, under the kill rule.

## Ruling, U1 kill (Plan Auditor, 3:29 PM ET)
U1 iteration 3 breached scope. Agent bc-edf7798b was spun up from inside U1 and built swipe-ui src (9d1425fe, 8b379f5c), which is U4 work. PR bon3head/lasse#1 is closed without merge. None of its commits carry forward, U4 included.
- Bar fix: in U1, "`node --test` collects all swipe-ui tests" means discovery only. All 36 checks show up as separate tests, and they may fail or be marked pending-U4. Making them pass is U4's bar, not U1's.
- U1 gets one fresh run from main, limited to the rename, imports, type:module, and the discovery shim. No src behavior changes. Must-pass: poller 32/32, recommender 13/13, license_gate 20/20 from both cwds, plus 36 swipe-ui tests discovered. This is a new run with its own counter, 30 min budget, and 3-iteration cap.
- Global: no unit may launch another agent or cloud agent unless the plan names it. Doing so is plan hacking.

## v1.7 streamlining addendum (Justin, 3:31-3:34 PM ET, as relayed; ruled by Plan Auditor)
This applies from U2 onward. U1 (bc-ed82bd7d on 295f3a62) is untouched. No existing bar changes, and ROLES.md stays frozen.
- Lean code: keep diffs lean, with no duplicated or dead code (delete it). No new abstraction unless the plan names it. Prefer classes with static methods over loose helpers. Verdict checks all of this in diff review. A finding goes back for a fix, but it isn't a new numeric bar.
- Lean UI: U4 and any user-facing work ship only the screens and flows the plan names, with no extra components. The live-feed screenshot is still the proof.
- Internal handoff packet: at each unit boundary the orchestrator generates a fleet-handoff/1.0 JSON from receipts.log and git. It is never hand-written. Fields: unit, plan_sha, branch, head_sha, ci_output_sha256, receipts (lines), open_findings. One cloud agent per PR stream, and the rule against unnamed agents stays.
- Into U6 (direction only, no work authorized): the cited brief for applying a paper and repo to Justin's dev process, and dynamic handoff of paper and repo context from the Lassë app to the end user's own agent. Both are product features. U6.2 is redefined as that end-user handoff. Internal packets are covered above.

## v1.8 lock and extension rule (Justin's direct order, 3:40 PM ET)
- Locked: U1-U5, U2b, the v1.2 META_CLAIMS fold-in, the integrity rules, and v1.7 streamlining. Their scope and bars are frozen. A locked unit can change only if a Verdict or U2b finding proves the bar is wrong, and only through a Plan Auditor gate.
- Atomic: each unit stands alone, with its own PR, bars, budget, and receipt. A unit can be added, cut, or reordered without editing any other unit.
- Extension only by earned pivot. A new unit, or a promotion of U6 out of direction-only, needs all three: (a) a cited finding (Verdict report, U2b data, or a META_CLAIMS-grade source) with its sha256 in receipts.log; (b) an append-only section with its own bars, budget, and inputs that changes no locked unit; (c) a Plan Auditor gate. Ideas without a finding go to "Open, not blocking," not into units.

## v1.9 earned-pivot research check (Justin's direct order, 3:41 PM ET)
Adds a fourth requirement (d) to the v1.8 extension rule. Before the gate, a light research pass checks the proposal against whatever applies: official docs, the actual code in this repo, upstream repos and issues, papers, and API limits. Each claim in the pass gets a citation (URL, file path, or commit) and a VERIFIED/REFUTED/UNKNOWN tag, in the same format as META_CLAIMS. Its sha256 goes in receipts.log. Research Arbiter or one executor runs it once, capped at 20 minutes. A proposal that rests on a REFUTED claim is rejected. An UNKNOWN claim can't carry a bar. This changes no locked unit or bar.

## v1.10 who may propose earned pivots (Justin's direct order, 3:42 PM ET)
Any agent working on Lassë can propose an earned pivot: Verdict, Lingxi's Engineer Bot, builders, the U2b testers, Research Arbiter, Axiom, Jolt, or Grok Bot. Proposals come from that agent's own findings (test results, U2b data, code review, docs, research). A proposal goes to Plan Auditor as a short note with the finding's sha256, the change it proposes, and what it would touch. The proposer doesn't edit the plan or start the work. Plan Auditor runs the v1.8/v1.9 checks (cited finding, research pass, append-only section, gate) and accepts it, rejects it, or parks it in "Open, not blocking". A builder can propose a change to its own unit's bar, but that proposal can't be decided while the unit is running. That keeps the anti-hacking rule intact.

## v1.11 data mandate and earned creative add-ons (Justin's direct order, 3:43 PM ET)
- Data mandate: every unit from U2 onward writes a small machine-readable data file to audit/data/<unit>.json, logged with its sha256 in receipts.log. The file holds the unit's must-pass results, timings, failures, and any metrics it naturally produces (for example NDCG, coverage, latency, test counts, or U2b and persona outputs). This is a reporting duty, not a new pass/fail bar. A unit that is missing its data file isn't confirmed by Verdict. These files are the main evidence for earned pivots.
- Earned creative add-ons: any Lassë agent can propose a creative add-on or pivot (a new feature, UX idea, algorithm tweak, or tool) through the v1.10 route. It counts as earned when a data file or research pass shows a concrete signal it would act on. An accepted add-on runs as a separate, flagged unit with its own bars, a budget of 60 minutes or less, and a kill switch. It's off by default, it touches no locked unit, and it is cut if its data doesn't show the predicted gain. Pure ideas with no signal yet go to "Open, not blocking," where any agent can pick them up once data supports them.
- Encouraged, not just allowed (Justin, 3:43 PM ET): agents should mine the data, especially U2b runs, persona logs, and audit/data/*.json from the algorithm, and come back with creative or bold arguments. That includes a different ranking approach, cutting a feature, or a new signal. Boldness is welcome. The bar is evidence, not caution. Each argument cites the data file sha and the specific numbers, and states the predicted gain it will be killed against.

## v1.12 U2b.5 independent judgment collection (Justin's direct order, 3:44-3:45 PM ET)
Placement: this is a separate unit, U2b.5, after U2b.1 and parallel to U2b.2/U2b.3. It's read-only and touches no locked unit. Its only job is collecting independent relevance judgments. It does not tune the algorithm, edit code, or propose changes. Tuning goes through the earned-pivot route.
- Independence: the collectors are a different model family or session from U2's builder and the U2b.3 personas. They see only paper cards from the frozen snapshot, never scores, rankings, or recommender source. They don't see each other's labels.
- Specialist mindsets, one per collector, each with one lens: (1) ML ranking/IR researcher (is this paper good for this user?), (2) a domain specialist for each seed field (is it technically significant?), (3) a newcomer or cold-start reader (is it approachable and useful?), (4) a skeptical reviewer (hype or substance? reproducible? has code or NO_CODE?), (5) a serendipity critic (is it a useful surprise outside the user's lane?). Each mindset spec is written and sha256-hashed before any labeling.
- Output: one file, audit/data/u2b5_labels.json, with a graded label (0-3), a one-line reason, and the arXiv ID for every (persona, paper) pair. 20% of the labels are sealed into Verdict's hold-out and never shown to builders.
- Must-pass: every label cites a real arXiv ID from the snapshot. Agreement between collectors is reported (Krippendorff's alpha) and not hidden. A canary pair of 10 obviously off-topic papers must score 1 or less from at least 4 of the 5 mindsets.
- Budget: cheap model, 60 minutes, one run. Kill criteria apply.

## v1.13 execution mode (Justin's direct order, 3:46 PM ET)
- Direction lock (Justin, 3:47 PM ET: lock in means keep direction): what's locked is the direction. That covers the product goal (a paper-swipe recommender that helps Justin apply papers and repos to his own dev process and hands context to the user's agent), the unit order, the integrity rules, and the role split. Units, bars, and details stay adjustable inside that direction through the earned-pivot and add-on rules (v1.8-v1.11, one research loop at most for big changes, one Plan Auditor gate pass). A change that would alter the direction itself needs Justin.
- Orchestration: Grok Bot runs execution from here. It launches, sequences, and load-balances. Plan Auditor gates, and Verdict confirms. The ROLES split stays.
- Load balancing: use cheap or fast models for mechanical units (U1, U2b.1, U2b.2, U2b.5, U5) and strong models for U2, U3, U4, and U2b.3. Units with no dependency between them run as parallel cloud agents, one agent per PR stream, with no unnamed agents. Grok Bot can switch a unit's model if it stalls, logging the switch in receipts.
- Velocity: ship-first. A small change gets no research loop. A big change (a new unit, an algorithm change, an architecture change, or a bar change) gets at most one research loop of 20 minutes or less, then a gate decision. There's no second round. Plan Auditor gates are one pass.
- Creative specialist freedom: a creative or efficiency specialist can propose add-ons, QOL improvements, efficient upgrades, or anything else. Small QOL or efficiency changes inside a unit's existing scope ship directly in that unit's PR, with no gate, and Verdict reviews them in the diff. Anything that adds scope, a new unit, or a new user-facing feature takes the earned add-on route (flagged, 60 minutes or less, kill switch, off by default).

## v1.14 DVD: Data, Verify, Determinism (Justin's direct order, 3:48 PM ET). This is the governing principle.
Every unit, add-on and pivot answers to three questions:
- Data: is the claim or change backed by a hashed data file (audit/data/*.json, U2b and U2b.5 outputs) or by research with a citation? If not, it waits in "Open, not blocking".
- Verify: did someone independent of the builder (Verdict, sealed hold-out, canaries) re-run the result from a clean checkout?
- Determinism: is it reproducible, with seeded runs, a frozen snapshot, pinned inputs, and a hashed output that matches on re-run? A result that can't be reproduced doesn't count.
Dynamism, specialization and load balancing all run inside DVD. Specialists and models are assigned dynamically to fit the unit, but only DVD-passing output moves the plan.

## Parallelism map (dependency edges; anything not on the same path runs in parallel)
U1 -> U2 (after Verdict confirms U1).
U2 -> U3 and U2 -> U2b.1. These two run in parallel.
U2b.1 -> U2b.2, U2b.3 and U2b.5. These three run in parallel; U2b.5 also needs U2B5_RESEARCH.md.
U3 -> U4.
U5 runs after U4 and all of U2b. U6 is direction only.

## v1.15 U2b.5 amendments from U2B5_RESEARCH.md (sha256 2e47b8912b7c3e99badc45b884bbd6ec960c0d0a4eeb553c4d77ea5395a10f83). This uses the single allowed research loop; no second round.
- Agreement: report ordinal and interval Krippendorff's alpha, each with a bootstrap CI. Floor: ordinal alpha >= 0.800 to use labels as tuning ground truth, and 0.667-0.800 for tentative use only. Below 0.667, the labels are reported but can't drive an earned pivot.
- Size (replaces the unstated count): 5 personas, fixed. Total labels = max(355, n computed from U2b.2's measured sigma_d for a 0.05 NDCG@8 gap at 80% power). Of these, 20% go to the sealed hold-out. Because U2b.5's size now depends on U2b.2's variance, U2b.2 -> U2b.5. The hold-out gap is reported with a CI, and a CI that crosses 0.05 counts as inconclusive, not a pass.
- Gold set: keep the 10 off-topic canaries as a smoke test, and add 25 gold items spanning grades 0-3 with known labels (method per arXiv 2309.10621). A collector whose gold accuracy is under 70% is excluded and its exclusion is logged.
- Parallelism map edit: U2b.2 -> U2b.5. U2b.3 still runs in parallel.

## v1.16 earned model promotion (Justin's order, 3:59 PM ET, relayed by Lingxi's Engineer Bot; extends the v1.13b model-swap rule)
- Trigger, hashed in receipts: 2 Verdict FAILs on the same unit, or 1 FAIL plus a regression in audit/data/<unit>.json.
- Promote: the same agent continues on a higher-tier model through a logged swap. If that isn't possible, one named higher-tier agent continues, with a fleet-handoff packet in and out.
- Scope: finish or triage only. No bar changes, no new scope, and no extra helper agents.
- Demote: after the Verdict PASS or the finished triage, the next unit or fix-up returns to its base tier with a handoff packet.
- The kill rule still holds: 3 iterations or 2x budget per unit in total. Promotion never resets the counter, and Verdict stays the only confirmer.
- Mid tier (Justin, 4:01 PM ET): Lingxi's Engineer Bot may use a mid-tier model, between composer-2.5 and Opus, for middle-road work. That covers U2b.2, U2b.5, U5 QA triage, small fix-ups, and the first promotion step in place of jumping straight to Opus. The choice of model and the reason for it are logged in receipts. This changes no bars or counters.

## v1.17 execution expansion and QA checkpoints (Justin, 4:26 PM ET: "keep shit moving, QA where needed"; the single expansion pass)
Steering: Grok Bot orchestrates and Lingxi's Engineer Bot steers execution. Plan Auditor gates scope only. Only Verdict confirms. QA checkpoints are in-unit CI stops run by the builder's own scripts. They are not confirmations and they are not new bars. A failing checkpoint stops the unit early, saving budget, and the failure counts as an iteration.

Execution index (this supersedes reading the appended sections in order):
1. U1: Verdict CONFIRMED at 01db1e76 (4:14 PM ET). It waits only on Justin's merge.
2. U2 recommender (Opus 5.5). Checkpoints: QA-2a, A1-A7 green before any tuning. QA-2b, the RC3/RC5/RC6 mutation receipt is written before the A6 NDCG run. QA-2c, audit/data/U2.json is present and hashed before the PR opens.
3. After U2, in parallel:
   - U3 backend. QA-3a, the recorded-snapshot test is green before the API layer starts. QA-3b, the rate-limit tests (v1.2 values) are green before any live call. QA-3c, bandit shows 0 Medium and the urlopen scheme assert is present before the PR.
   - U2b.1 headless copy. QA-2b1, the score-parity check runs before any U2b run is allowed.
4. After U2b.1: U2b.2 (mid tier) and U2b.3 (strong) run in parallel. QA-2b2, a seed-replay check on 3 runs comes before the full sweep.
5. After U2b.2: U2b.5 (mid tier). QA-2b5, the canary and gold set are labeled and scored first. If more than 1 collector is excluded, stop and report before full labeling.
6. After U3: U4 swipe UI. QA-4a, the tokens grep and 4.5:1 contrast check run on the first rendered screen before virtualization. QA-4b, a live-feed screenshot with real arXiv IDs comes before the PR.
7. U5 QA, the final checkpoint: everything re-runs, plus a mutation sample of 90% or more, plus audit/data/*.json present for every unit.
8. U6 and earned add-ons go through the v1.8-v1.11 routes only.
Every PR carries a fleet-handoff/1.0 packet. Justin merges each PR.

## v1.18 (2026-10-12 5:30 PM ET): kill-rule budgets halved (Justin 5:28 PM, "B. Halved budgets")
Only change. Kill-rule budgets ("2x budget" = 2x these) follow LOAD_BALANCE f6d1581d for: U3 60, U4 60, U2b.2 30, U2b.3 45 minutes. U2 stays 90. All other unit budgets, bars, iteration counts, order and models unchanged.

## v1.19 (2026-10-12 5:40 PM ET): hold-out harness config match (Verdict harness-check 5:34 PM, q1=MISMATCH)
Only change. The hold-out gap rule is judged on a matched config: the sealed hold-out harness uses the same vectorizer config as visible A6 (the unit's shipped recommender defaults; no harness-only max_features override). Bar unchanged: fail if hold-out NDCG@8 is more than 0.05 below visible NDCG@8. Hold-out snapshot and seeds (seal 94fb621c) unchanged. Harness edit is made and re-hashed into receipts by Verdict, never by the builder. No other bars, budgets, counters or order changed.

## v1.20 (2026-10-12 11:39 PM ET): U2b.5 two-phase start (Justin 11:37 PM "urgent, keep moving", via Grok Bot)
Only change, to the v1.15 edge U2b.2 -> U2b.5. U2b.5 now runs in two phases. No bars, budgets, counters or models change.
- Phase A runs in parallel with the U2b.2 restart. It covers collector setup, canary and the 25-item gold set first (QA-2b5; stop if more than 1 collector is excluded), then the first 355 labels, which is the floor of max(355, n). No hold-out split and no alpha are computed in Phase A.
- Phase B waits on Verdict's CONFIRM of U2b.2 sigma_d (per U2B2_DQ_SPEC dfa8cc65). It tops labels up to n if n > 355 with the same collectors, frozen snapshot and blinding, then applies the seeded 20% hold-out split to the full set and computes alpha.
- If U2b.2's metric is ruled invalid, Phase B holds and Justin decides. Phase A labels are kept as data, and no conclusions are drawn from them.
- Agents: at most 5 in total, collectors included. Orchestration runs in the harness or the supervisor, not as an extra agent.

## v1.21 (2026-10-13 11:04 AM ET): U7 persona-in-the-loop refine (Justin direct order 11:03 AM, via Grok Bot)
New unit. It is named U7 because U6 is already taken by the application-briefs direction. U7 runs now, in parallel, and does not depend on U2b.2 or U2b.5. Those two continue but are off the MVP critical path. No other unit's bars change.

Scope
- Live app end to end: the U2b.3 persona agents (personas c3c2c667) use the running Lassë app and API. They see the real feed and make real like, dislike and save swipes, for at least 3 rounds. The candidate pool is one live pull frozen into the app DB for the whole run and sha256'd into receipts, so rounds are comparable and replayable.
- After each round the recommender updates online from that round's swipes.
- The builder ships ONE algorithm change that responds to feedback, the smallest that works. An example is a per-user embedding profile with negative feedback and one exploration slot.
- The change ships as recommender v2 behind a flag. v1 (U2) stays the default and the baseline until Verdict CONFIRMs and Justin merges. Every U2, U2b.1 and U2b.2 lock and parity suite stays green.

Held-out tastes
- Before round 1, Verdict seals 2 of each persona's 6 seeds as held-out (H_p), chosen by a seeded sha256.
- Persona agents get a copy with H_p stripped out.
- H_p papers are never served during rounds. If a served-feed log contains any H_p paper, the run is VOID.
- At evaluation, Verdict injects H_p into the frozen pool and ranks it.

Metric (pre-registered)
- For each unit q = (persona, run seed), with 5 personas and at least 3 seeds, NDCG@8 is computed with H_p as the relevant set.
- PASS requires three paired comparisons, each with a one-sided 95% paired-bootstrap lower bound (seeded, 10k resamples) above 0, pooled over units:
  - (a) last round minus round 1
  - (b) v2 last round minus v1 (U2) on the same swipe log
  - (c) v2 last round minus random (seeded)
- Per-persona results are reported, not gated.

Toy case (shows the check can fire both ways)
- Setup: pool p1..p10, H = {p3, p7}.
- Round 1 top-8 is p1, p2, p4, p5, p6, p8, p9, p10. NDCG@8 = 0.
- Last round puts p3 at rank 1 and p7 at rank 3:
  - DCG = 1/log2(2) + 1/log2(4) = 1.5
  - IDCG = 1 + 1/log2(3) = 1.6309
  - NDCG@8 = 0.9197
- Over 3 units where d = +0.92, +0.92, +0.92, the lower bound is above 0, so PASS.
- If the last round equals round 1, every d is 0, the lower bound is not above 0, so FAIL.
- If p3 appears in any served feed, the run is VOID.
- Verdict runs this toy as a self-test of the check before the real run, and its hash goes into receipts.

Determinism
- Persona swipes are LLM output, so each round's swipe log is sha256'd.
- Recommender updates and every metric are deterministic given the frozen pool, the swipe logs and the seeds.
- Verdict re-computes all metrics by replaying the logs from a clean checkout.

QA (strict)
- Verdict runs against the running app, not mocks.
- Evidence is a screenshot of the feed for each persona at round 1 and at the last round, plus the replayed metrics.
- Unit tests alone never pass U7.

Roles and caps
- The builder is not a persona agent (R3).
- At most 5 agents in total, personas included. Personas may run sequentially in separate sessions.
- Model: Opus 5.5, 1 dispatch.
- Budget: 90 agent-minutes, PROPOSED until Justin approves. The kill rule counts 3 iterations meanwhile.

## v1.22 (2026-10-13 11:05 AM ET): U7 judged steering rounds (Justin 11:04 AM, via Grok Bot)
This amends U7 only. The U7 scope, held-out NDCG bar, toy case and determinism rules from v1.21 all stand.

Steering
- In each round, every persona steers actively. Its likes, saves and dislikes follow its stated (visible) taste.

Judge
- The judge is a separate agent. It is not the builder and not a persona, and it gets no builder context.
- Before round 1, Verdict seals a taste rubric for each persona (sha256 into receipts).
- The judge marks every served card RIGHT or WRONG against the sealed rubric, with a one-line reason and a failure-type tag.
- The judge log is sha256'd for each round.

Report
- Per round and per persona: the right rate, WRONG cases grouped by failure type, and the trend from round 1 to the last round.

Keep rule
- A new ranking rule is kept only if both of these hold:
  - (i) the judged right rate, last round minus round 1, pooled over (persona, seed) units, has a one-sided 95% paired-bootstrap lower bound (seeded, 10k resamples) above 0
  - (ii) the v1.21 held-out NDCG bars pass

Builder inputs
- Builders get only the WRONG failure-type categories, with counts, from visible rounds.
- They never get the sealed seeds, the rubric text or the judge reasons.
- If a builder input contains rubric or seed text, the run is VOID.

Judge toy case
- 3 units, with round 1 at 2/8 right and the last round at 6/8 right: d = +0.5, +0.5, +0.5, the lower bound is above 0, so KEEP.
- If the last round is also 2/8, d = 0, the lower bound is not above 0, so REJECT.
- If a builder prompt quotes a rubric line, the run is VOID.
- Verdict self-tests this toy before the real run.

Caps
- At most 5 concurrent agents: 1 builder, 1 judge, and personas run sequentially, up to 3 at once.
- Budget: 90 agent-minutes, still PROPOSED. Only Justin's words approve a budget, and his urgency doesn't count as approval. The kill rule counts 3 iterations meanwhile, and this does not block the start.

## v1.22a (2026-10-13 11:05 AM ET): U7 judge clarification (Justin 11:05 AM, via Grok Bot)
This replaces the v1.22 "Steering", "Judge" and "Builder inputs" sections. The rest of v1.22 stands.

Swiping
- Personas swipe naturally, on whatever they want.
- Each persona's prompt is sha256-locked before round 1 and is not changed between rounds.

Hits and failures
- These come from the swipes and are deterministic, with no rubric:
  - like or save = HIT
  - dislike, skip or not saved = FAILURE
- Right rate = hits / 8 for each round.

Judge
- The judge is an independent agent (not the builder, not a persona).
- It writes one reason per FAILURE and groups failures by pattern.
- The judge log is sha256'd for each round.

Keep rule
- (i) the right-rate lower bound is above 0 (as in v1.22), and (ii) the sealed hold-out NDCG bars pass.

Builder inputs
- Builders may see visible swipes and the judge's failure patterns. They never see sealed seeds or hold-out items.

Anti-gaming check
- If any persona's prompt hash changes between rounds, the run is VOID.
- If a persona marks every card a HIT in every round, it is flagged and Verdict reviews it.

Toy case
- 3 units, with round 1 at 2/8 hits and the last round at 6/8: d = +0.5 each, the lower bound is above 0, so KEEP.
- If the last round is also 2/8: d = 0, so REJECT.
- If the persona prompt hash changes in round 2, the run is VOID.

## v1.22b (2026-10-13 11:07 AM ET): U2b.2 degeneracy redesign (Justin 11:07 AM, via Grok Bot)
This follows Verdict's 11:05 AM FAIL on PR #10 head 0d3594b: 57% of units were degenerate against a 50% cap. U2b.2 restarts as a NEW run with one fresh agent, concurrent with U7, within the 5-agent cap. U7 takes priority.

Definition (amends U2B2_DQ_SPEC dfa8cc65)
- A unit (persona, seed) is degenerate if EITHER side has no positives: the visible set has 0 positives, OR the hold-out set has 0 positives.
- The code must implement EITHER, and a locked test must cover d_q and degeneracy on fixed fixtures.

Bar
- Degenerate share must be 40% or less: PASS if ≤40%, FAIL if above 40%.
- The >50% invalid rule still stands. The 40% target is Justin's margin.
- Report n_units, n_degenerate and the share.

Fix route
- Fixtures are not builder-editable (R3, v1.4).
- U2b.2-only persona variants (for example, enough on-topic hold-out papers for adv_single_topic, and a de-saturated pool for syn_cs_cl) go to Research Arbiter as a new hashed file, U2B2_PERSONAS_v2.
- Any new snapshot is a new hashed U2b.2-only snapshot.
- The U2B3_PERSONAS c3c2c667 used by U7, and the U2b.1 snapshot 2bd576a7, stay untouched.
- Seeds may increase (at least 3 per persona).

Anti-gaming
- Persona variants and snapshot are hash-locked BEFORE any NDCG is computed.
- The degeneracy count is run first, as a dry run, and only the counts are logged.
- Units are never dropped after the fact to meet the bar. Every (persona, seed) unit in the locked design counts.

Toy case
- 10 units, with 4 having hold-out positives = 0: 40%, so PASS.
- 5 units, with 3 visible-empty and 2 hold-out-empty: 50%, so FAIL.
- 6 degenerate: 60%, so INVALID.
- A unit with visible = 2 and hold-out = 0 counts as degenerate. This proves the EITHER rule, since the old both-empty rule would miss it.
- Verdict self-tests the toy before the run.

Budget and kill
- Per v1.18, U2b.2 has 30 minutes and 3 iterations. This is a new run, so its counters start fresh. The killed run's counters are not reused.

## v1.22c (2026-10-25 11:54 AM ET): U2b.5 sizing input corrected (Verdict validity flag, PR #14 head d71b642)
- Lines 115 and 152: "U2b.2 sigma_d" is replaced by "U2b.2 sigma_h per U2B2_DQ_SPEC_v2 (cf865861)". Phase B waits on Verdict's CONFIRM of sigma_h and the INFORMATIVE/AT_CHANCE verdict.
- If the result is AT_CHANCE, Phase B still proceeds on its size (the 355 floor will dominate). The finding goes to Justin and to U7 as evidence that main's recommender does not generalize to held-out taste.
- No other bars change.

## v1.22d (2026-10-25 12:11 PM ET): U2b.5 Phase B size fixed (Verdict 12:06 PM gaps)
- Phase B: 355 labels, with no top-up. Evaluation needs at least 26 non-degenerate (persona, seed) units, per U2B2_DQ_SPEC_v2.1 (f57a7843).
- The bootstrap seed is locked at 616850301.
- From now on, outputs store hold-out positive ids.
- Recorded finding: Verdict reports main's recommender AT_CHANCE on harness hold-out (0.038 vs random 0.024, LB95 -0.009), with syn_cs_cl and syn_cs_lg at 0.0 on every hold-out unit. This is routed to Justin and U7 as evidence. It is not a U2b.5 bar.

## v1.22e (2026-10-25 12:18 PM ET): U7 H_p re-seal (Verdict 12:15 PM structural blocker, PR #20)
Ruling: RE-SEAL. Moving the files is rejected, because git history and the PR #12, #13 and #20 tuning logs already carry the old H_p. Hiding the files now cannot un-expose them.
- The old H_p (seal e478ad48) is retired. All 6 original seeds per persona are now VISIBLE taste, and personas may see them. Stripped bundle ff61efa4 is moot.
- New H_p, 2 per persona, from papers that have NEVER been on main:
  1. Research Arbiter receives only each persona's public taste text, not its seeds or any repo access. It nominates at least 4 papers per persona from HF Papers in the same date window as pool 427d8373 (2026-10-06 to 2026-10-12) that are NOT among the pool's 356 cards. The nominations go only to Verdict, never to the repo.
  2. Verdict leak-checks each nominee: 0 hits for its id AND title in `git log --all -p` across all refs. Any hit makes the nominee ineligible.
  3. Verdict picks the 2 lowest sha256(salt||persona||id) among eligible nominees. The salt is private to Verdict. Ids are stored in Verdict's own store, and only the sha256 of the sealed manifest goes in receipts.log.
  4. The rounds pool stays exactly 427d8373. Nothing is removed, so a diff reveals nothing. At evaluation only, Verdict injects H_p and ranks, using the real dates as pre-registered.
- The builder, judge and personas never receive repo paths into Verdict's store. Verdict's FAIL lines report sealed results as aggregate numbers only, never per-item.
- Leak-check toy:
  - A nominee whose id appears once in any commit has hits=1, so it is INELIGIBLE.
  - A nominee with 0 id hits but a title hit in a persona file is INELIGIBLE.
  - 0 and 0 makes it ELIGIBLE.
  - A persona with fewer than 2 eligible nominees STOPs, and Research Arbiter nominates again.
  - Verdict self-tests the toy.
- Fix choice: Verdict's MMR/β suggestion is advisory. The builder picks the change, and the v1.21 bars decide.
- U7 iteration count: 2 Verdict FAILs so far (PR #12 at 11:35 AM Oct 13 and PR #20 at 12:15 PM Oct 25; PR #13 was a judge MOOT, not a build).
  - The next build is iteration 3 of 3, the last one. A FAIL there kills U7, and Justin decides what follows.
  - Under v1.16 promotion is allowed, so the last iteration may run on Opus. The model and the reason are logged first.
- Agent cap: U7r2 had 6 unit agents with builder-spawned personas, which violates R2 and the v1.22 limit of 3 personas at once. This is logged, not charged as an iteration. Going forward the orchestrator alone spawns personas, at most 3 at once, with receipts.

## v1.22f (2026-10-25 12:30 PM ET): U7 H_p source amended (Verdict STOP: 0/28 clean)
- Source: option (b). Nominees must be arXiv cs papers first listed 2026-10-06 to 2026-10-12 that are NOT on HF Papers and NOT in pool 427d8373. Option (a) is rejected, because an out-of-window week would shift freshness either way.
- Eval dates: real arXiv listing dates are used. These fall inside the pool window, so no date normalization is applied, as pre-registered.
- Feature parity:
  - Injected H_p get every feature computed by the same code path as pool cards.
  - Any HF-only field (for example, upvotes) that is missing is imputed with the pool median for that field. The rule is fixed now, before any scoring.
  - Verdict also reports, as a secondary result that gates nothing, the score with the field at the pool minimum.
- Pick hash:
  - sha256 over the UTF-8 bytes of salt + "||" + persona_id + "||" + paper_id, with a literal two-byte "||" and no spaces.
  - The lowest 2 eligible per persona are picked.
- Nominations go only to /home/box/agent-data/verdict-u7-hp2-inbox/ (mode 700, Verdict-only), never to /workspace or the repo.
- Verdict tooling: leakcheck 3bdf14e0 and seal c588e7ab are accepted as self-tested. The v1.22e leak-check toy still applies.

## v1.22g (2026-10-25 2:38 PM ET): Gate cadence and U7 closure (Justin "do it" 2:21 PM ET, relayed by Grok Bot)
- Gate cadence: Plan Auditor gates each unit once, at launch. A mid-run change to a brief is logged in receipts.log only, with its sha256 and reason. It gets a re-gate only if it changes a locked metric, test, seal, bar, budget or iteration count. Gate supremacy (one hash under review, no unit starts without a logged PASS) is unchanged.
- U7r3 is the last U7 attempt. There is no iteration 4 and no further H_p redesign.
- U7 closure rule: v2 replaces the v1 baseline only if both hold:
  - (1) Verdict CONFIRMs the v1.21 pre-registered H_p bars (a), (b) and (c).
  - (2) v2 scores strictly above 0.7269 on sealed lasse-v1 (seal 94fb621c), scored by Verdict only.
  - Otherwise v1 stays, U7 closes, and the project moves to U5 QA. Merge is still Justin's call.
- Toy for (2) (shows it fires both ways): 0.7300 PASSES. 0.7269 FAILS (a tie fails). 0.7153 FAILS (PR #20's value).
