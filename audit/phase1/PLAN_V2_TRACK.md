# Lassë v2 track plan (v2.3 FROZEN, 2026-10-25 2:34 PM ET)
Supersedes v2.2 (7b40cdd9), v2.1 (2513867b) and v2.0 (e7daaeb3). All bars are unchanged from v2.1. v2.2 added lanes, tiers, inputs, file ownership and the load-balance table. v2.3 adopts MSG_PROTOCOL v1.0.
Sources:
- Justin, 2:24-2:25 PM ET, relayed by Grok Bot: a recommender "that actually works"; "pipeline papers to their agents ... flexible handoff prompts that adapt to the environment ... based in actually ai paper to development research actualization standards"; "use plan auditor to make plan".
- Justin, 2:26 PM ET, relayed by Grok Bot: end-to-end coverage, agent-carryable units, screenshots at every phase end, and U0 is the spec.
- Justin, 2:27 PM ET, relayed by Grok Bot: "use the fleet and roles to load balance for code quality and usage."
Parent: PLAN.md v1.22g (9b18143d).
Roles: Plan Auditor writes this plan and gates. U0 (spec) is written by a top-model cloud agent that Lingxi launches. Lingxi launches and supervises every unit. Research Arbiter verifies sources. Verdict runs one end check per phase. Merges follow the Merge rule below.

## Flow covered (swipe to agent run)
1. Ingest
2. Onboarding and cold start
3. Feed
4. Like, dislike and save
5. Library
6. Detail and repo view, with the license and provenance badge
7. Generate a handoff package
8. Pick the target agent and environment, and adapt the package to it
9. Export or copy
10. The user's agent runs it
11. Handoff outcome feeds back into the recommender
Settings, errors and empty states cover all of these.

## Evidence (hashed or recorded in receipts)
- v1 is TF-IDF plus a centroid. It scores 0.7269 on sealed lasse-v1 (94fb621c).
- On the U2b.2 hold-out, v1 is AT_CHANCE: 0.0381 vs 0.0241 random, LB95 -0.0092, sigma_h 0.0896, n=56. syn_cs_cl and syn_cs_lg score 0.0.
- U7r3 is the last try on v1-family methods (v1.22g).

## Existing code to reuse (redundancy check; no rewrites without a logged reason)
- poller/poller.py: the arXiv Atom poller and dedup.
- poller/enrichment.py: the Semantic Scholar client and coverage gate.
- poller/rate_limits.py
- license_gate/license_gate.py: SPDX normalization, license states, chip, clean-room notice, allowed code actions.
- backend/api.py and pipeline.py
- swipe-ui/src: SwipeDeck, gestures, accessibility, virtualization, designTokens.
- recommender/: v1, kept as the baseline.
- swipe-ui/qa/live-audit.mjs: reused for screenshots.

## Fleet lanes (one job each; no lane reviews its own output)
- **Lingxi's Engineer Bot:** launches and supervises every builder and schedules within the cap.
- **Plan Auditor:** writes this plan and gates the U0 spec hash once. Because I wrote the plan, my gate on it is not independent. Grok Bot's coverage review before commit, plus Axiom's and Research Arbiter's pre-lock checks, are the independent reviews.
- **Research Arbiter:** verifies every cited standard, paper, license and API term once, before U0 locks (V0).
- **Axiom:** checks the metric and statistics math once, before metrics lock (X0).
- **Verdict:** one end check per phase, including the screenshot manifest. It is the only scorer of sealed sets.
- **Jolt:** one product critique per phase end, on the screenshots. Advisory only, not a gate.
- **Grok Bot:** commits and reviews diffs.
- **Merge rule (pending a DECISION; this text does not change when he answers):**
  - If Justin confirms with a DECISION (verbatim quote plus his time) that his Oct 13, 2026 standing rule covers v2, Grok Bot merges any v2 unit that has a launch GATE-PASS and a phase CONFIRM from Verdict.
  - Until then, and in every case for the change that makes rec-v3 the default over v1, merges are Justin's call (ROLES.md).
  - The rule's only source so far is Grok Bot's relay of "Go go go and stop stopping". That quote does not mention merges, so it needs his confirmation.
- **dr eggbot:** a fallback monitor for stalls only (no heartbeat for 30+ min means STALLED, and Justin decides).

## Messaging (adopts audit/MSG_PROTOCOL.md v1.0, e92d0b57, Justin 2:29 PM ET)
- Every v2 unit brief, launch, result, verdict and gate message starts with the protocol stamp line: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from | to | unit | ref`. The unit is this plan's id (V0, X0, U0, A1 ... E). The ref is the gate_hash, spec-section sha, commit or PR head it acts on.
- U0 must put a "Messages" field in every unit brief, listing the keywords that unit's lanes send: LAUNCH/RESULT/STALL/BATCH (Lingxi), CONFIRM/FAIL (Verdict), VERIFIED/UNVERIFIED (Research Arbiter, V0), METRIC-OK/METRIC-BAD (Axiom, X0), GATE-PASS/GATE-REVISE (Plan Auditor, U0 and launch hash checks), COMMITTED/HOLD (Grok Bot), and DECISION (Justin, as a verbatim quote with his time; for example, the budget approval).
- Write rules (protocol section 4): Plan Auditor writes only audit/phase*/. Only Grok Bot writes main and receipts.log. Cloud builders write only their own branch.
- Toy (shows the check can fire both ways):
  - "[LASSE] 2026-10-25 3:40 PM ET | FAIL | from=Verdict | to=Lingxi | unit=B2 | ref=ab12cd34" is valid.
  - The same line with from=Lingxi is void because it comes from the wrong lane.
  - A RESULT with no stamp is void and gets MALFORMED.
  - A GATE-PASS whose ref is older than the committed plan hash gets SUPERSEDED.

## Model tiers (2026-10-12 rule: Composer by default, Opus for hard steps)
- **Tier A:** Opus 5.5 or GPT-5.6 Sol at high effort. For U0, B2, B3 and D2.
- **Tier B:** Sonnet 5.5. For feature builds: A2a, A2b, B1, C1-C6, D1, D3 and D4.
- **Tier C:** Composer 2.5. For mechanical work: A1 schema plumbing, the E screenshot/QA journeys, fixtures and docs.
- **Escalation:** one tier up only after a FAIL whose Verdict-logged cause is model capability, not spec, environment or data. The model and the reason are logged before the re-run. Afterwards the unit drops back (v1.16). The FAIL counter never resets.

## Usage rules
- Parallel builders only where units share no files (see each unit's Area). swipe-ui/src/app.js routing is owned by C1, which stubs every route. Later screen units add only their own files. poller/rate_limits.py is owned by A2a, and A2b imports it.
- Each unit's end batch reports actual agent-minutes vs budget, plus the model used.
- Fleet bots (Research Arbiter, Axiom, Verdict, Jolt) do not count against the cap of 5. Cloud builders do.

## Process rules (all units)
- **Gate:** Plan Auditor gates U0's spec hash once.
  - Each later unit's launch check confirms only that its brief equals its U0 spec section, matched by sha256.
  - Mid-run brief changes are logged only, unless they touch a locked metric, test, seal, bar, budget or iteration count (v1.22g).
- **Verdict:** one end check per phase (Jolt critiques the same screenshots, advisory). It re-runs the tests, scores the bars and checks the screenshot manifest.
  - A phase FAIL names the failing units. Each failing unit's FAIL counter goes up by 1.
  - Builders self-test with the unit's behavior tests and never self-grade the bars.
- **Kill:** a unit is killed at 3 FAILs or 2x budget, with no counter reset. Model promotion follows v1.16 and v1.16b. A killed unit goes to Justin.
- **Cap:** at most 5 agents running at once across all Lassë work, with 1 agent per unit and no spawning. Lingxi schedules. U7r3 has priority on slots until it closes.
- **Receipts:** batched, one line per unit at launch and one per phase at close.
- **Flags:** every new behavior is behind a default-off flag until Verdict CONFIRMs its phase and it is merged under the Merge rule. Turning rec-v3 on by default is always Justin's call. The recommender is named "rec-v3".
- **Sources:** cite only what V0 marks VERIFIED.
- **Licenses:** an UNKNOWN license blocks code reuse and never blocks display.
- **Screenshots (each phase close):**
  - Use real running-app screenshots of every screen the phase touched, in normal, empty and error states, at 390x844 and 1280x800.
  - Recommender phases also need a before/after feed (v1 vs rec-v3) for the same persona and seed.
  - Files go in audit/data/<phase>/screens/, with a manifest.json listing screen, state, viewport and sha256.
  - Toy: if a manifest is missing a touched screen or state, or an image hash doesn't match, it FAILS. A complete manifest with matching hashes PASSES.
- **Unit brief format (U0 must supply all of these for every unit):** inputs; the data shape first; files or area touched; behavior tests; acceptance criteria with a toy case that can fire both ways; budget in agent-minutes; dependencies.

## Core data shapes (U0 writes these as JSON Schema and hashes them; all units use them)
- Paper: id (arXiv id canonical), version, title, authors[], abstract, categories[], listed_at, sources{arxiv, hf, openalex, s2}, repo_ids[], embedding_ref, ingest_sha256.
- Repo: id (owner/name), url, spdx, license_state, stars, default_branch, languages[], fetched_at.
- UserProfile: user_id (local single user), onboarding{topics[], seed_paper_ids[]}, settings{default_agent, exploration_on, feed_size, sources_on[]}.
- SwipeEvent: user_id, paper_id, action in {like, dislike, save, skip, unsave}, ts, feed_id, rank, rec_version.
- Feed: feed_id, user_id, rec_version, seed, items[{paper_id, rank, score, is_explore}].
- HandoffPackage: as defined in D1.
- HandoffOutcome: package_sha256, user_id, target_agent, status in {not_run, ran_ok, ran_failed, abandoned}, eval_match in {met, not_met, unknown}, ts.

## Phase 0: spec and sources
### V0 Source verification (Research Arbiter, 20 min or less; request already sent)
- **Inputs:** the named sources, plus any added here.
- **Shape:** sources.json with [{item, verdict, url, spdx, notes}].
- **Covers:**
  - Licenses, CPU feasibility and input format for SPECTER2 and SciNCL.
  - The NeurIPS/ICML ML Reproducibility Checklist.
  - The Papers with Code ML Code Completeness Checklist.
  - ACM Artifact Review and Badging.
  - The PaperBench rubric.
  - API terms and rate limits for arXiv, HF Papers, Papers with Code, GitHub and OpenAlex.
  - Whether Papers with Code is still a live service (FLAG: if it is not, A2b drops it and uses HF Papers and GitHub links for repos).
  - Any documented deep-link or CLI formats for Cursor, Claude Code and Codex.
- **Toy:** an item with no primary URL is UNVERIFIED. An item with a primary URL that states the fact is VERIFIED.
- **Deps:** none.
### X0 Statistics check (Axiom, once, before U0 locks)
- **Inputs:** the bars for B2, B3, D1, D2 and the screenshot rule, plus U2B2_DQ_SPEC v2.1.
- **Shape:** stats_check.md with a per-bar verdict (SOUND / FIX), with any fix stated as math.
- **Toy:** a bar whose toy can't fail is a FIX. A bar with a both-ways toy and a correct bootstrap is SOUND.
- **Deps:** none. It runs alongside V0. U0 may not lock with any open FIX.
### U0 Detailed spec (top-model cloud agent, launched by Lingxi, 90 agent-min)
- **Inputs:** this plan, V0 sources.json, X0 stats_check.md, main.
- **Lane, tier and area:** Lingxi launches; Tier A; gated by Plan Auditor.
- **Inputs:** this plan, V0 sources.json, the repo at main, and RECSYS_SPEC.md.
- **Shape:** SPEC_V2.md plus schemas/*.json, one section per unit using the brief format above, with each section hashed.
- **Area:** spec/ and audit/phase1/ only. No code.
- **Behavior tests:** every unit section has all 7 brief fields; every bar appears unchanged from this plan or is stricter; every citation is in V0 VERIFIED.
- **Acceptance:** Plan Auditor PASS on the SPEC_V2.md hash.
  - Toy: a section missing its toy case FAILS.
  - A section that loosens the R1 LB95 > 0 bar FAILS.
  - A complete section that matches the plan PASSES.
- **Deps:** V0, X0.

## Phase A: data and ingest
### A1 Store and schemas (45 agent-min)
- **Inputs:** U0 schemas/*.json.
- **Lane, tier and area:** Lingxi; Tier C; area backend/store/*, backend/migrations/*.
- **Area:** backend/ store module and migrations.
- **Tests:** round-trip every shape; reject invalid records; a SwipeEvent for an unknown paper is rejected.
- **Toy:** a valid Paper round-trips byte-identical and PASSES. A Paper missing an id FAILS validation.
- **Deps:** U0.
### A2a Ingest from arXiv and HF Papers (60 agent-min)
- **Inputs:** A1 store, V0 limits, poller fixtures.
- **Lane, tier and area:** Lingxi; Tier B; area poller/poller.py, poller/rate_limits.py, poller/hf_papers.py.
- **Area:** poller/ (extend it, don't replace it).
- **Behavior:** a daily pull into Paper; dedup by arXiv id plus version; HF fields merged; budget enforced from V0-verified limits; a run log with request counts.
- **Tests:** fixture feeds; dedup; the budget stop trips at the limit.
- **Toy:** a fixture with the same paper twice ingests 1 record and PASSES. At budget limit+1, the stop must trip; if it doesn't, it FAILS.
- **Deps:** A1, V0.
### A2b Ingest repo links and metadata (Papers with Code if live, GitHub, OpenAlex; 60 agent-min)
- **Inputs:** A1 store, V0 limits, license_gate.
- **Lane, tier and area:** Lingxi; Tier B; area poller/enrichment.py, poller/links.py, poller/openalex.py.
- **Behavior:** link papers to repos; GitHub license goes through license_gate.resolve_license; OpenAlex fills citations and authors within budget; Semantic Scholar enrichment is reused.
- **Tests:** a fixture paper with a known repo links it; an unknown license gives state UNKNOWN; the budget stop works.
- **Toy:** a repo with spdx MIT is ALLOWED and PASSES. A repo with spdx null is UNKNOWN and code actions are blocked; if it shows as allowed, it FAILS.
- **Deps:** A1, V0.
- **Phase A close:** screenshots of the ingest status in Settings (from C5 if it exists; otherwise the CLI log is captured as an artifact), plus Verdict's check.

## Phase B: recommender rec-v3
### B1 Embedding cache (45 agent-min)
- **Inputs:** pool 427d8373, V0 model verdict.
- **Lane, tier and area:** Lingxi; Tier B; area recommender/embeddings.py, audit/data/B1/.
- **Behavior:** embed the frozen pool 427d8373 (and new ingest) with the V0-VERIFIED model; cache vectors with sha256; serve CPU-only. A one-time batch may run on the RTX 3070 Ti Ollama/Tailscale server, with the output hashed.
- **Tests:** the same input gives the same vector hash; a cache miss triggers embedding.
- **Toy:** a re-run gives an identical file sha256 and PASSES. Any change in the hash FAILS.
- **Deps:** A1, V0.
### B2 rec-v3 ranker (90 agent-min)
- **Inputs:** B1 cache, A1 SwipeEvent, U2B2_DQ_SPEC v2.1; the hold-out is sealed by Verdict and never given to the builder.
- **Lane, tier and area:** Lingxi; Tier A; area recommender/rec_v3.py, recommender/tests/test_rec_v3.py.
- **Behavior:** cold start ranks by similarity to the onboarding seeds and topics; a per-user logistic model is trained online from SwipeEvents with a fixed seed; 1 exploration slot per 8, chosen by seeded sampling; the flag is default-off; v1 parity holds with the flag off.
- **Primary gate:** on a fresh U2b.2 hold-out that Verdict seals (private seed; design per U2B2_DQ_SPEC v2.1 f57a7843; n_u sized with sigma_h 0.0896), all three must hold, each as a one-sided 95% paired bootstrap with LB > 0 (10k resamples, seeded):
  - (a) rec-v3 minus random
  - (b) rec-v3 minus v1
  - (c) syn_cs_cl and syn_cs_lg each have mean hold-out NDCG@8 > 0
- **Secondary (no regression):** sealed lasse-v1 must be at least 0.7269.
- **Diagnostic (gates nothing):** the memorization gap.
- **VOID:** if any hold-out item appears in the builder's diff, cache or logs, the run is VOID.
- **Toy:**
  - rec-v3 scores 0.10, 0.20, 0.30, 0.40 and v1 scores 0.04, 0.02, 0.03, 0.03. All differences are positive, so (b) PASSES.
  - If rec-v3 equals v1, LB = 0 and it FAILS.
  - A syn_cs_cl unit at 0.0 FAILS (c).
  - Verdict self-tests the toy.
- **Deps:** B1, A1.
### B3 Handoff-outcome signal (45 agent-min)
- **Inputs:** B2, D4 HandoffOutcome.
- **Lane, tier and area:** Lingxi; Tier A; area recommender/outcome_signal.py.
- **Behavior:** HandoffOutcome becomes an implicit preference with pre-registered weights: ran_ok plus eval met is the strongest positive; abandoned is weak negative; ran_failed is neutral to the paper's topic (a failure is often environment, not taste). Behind a default-off flag.
- **Gate:** B2's primary bars, re-scored with the flag on, must still hold, and the one-sided 95% LB of (rec-v3+B3 minus rec-v3) on the same hold-out must be > -0.01.
- **Toy:** feed in a synthetic outcome, then check the rank change. A ran_ok on topic X must raise held-aside X; with weight 0, it must not move, otherwise FAIL.
- **Deps:** B2, D4.
- **Phase B close:** before/after feed screenshots (v1 vs rec-v3, same persona and seed, 3 personas), plus Verdict's check.

## Phase C: app screens
### C1 Onboarding and cold start (60 agent-min)
- **Inputs:** A1 UserProfile, B2 or v1 cold start.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/app.js (owns the router), swipe-ui/src/onboarding/*, backend/api_profile.py.
- **Behavior:** pick topics and 3 to 5 seed papers (searched from the store); write UserProfile; the first feed comes from cold start.
- **Tests:** onboarding can't finish with 0 seeds; the profile is persisted.
- **Toy:** 3 seeds lets the user Finish and PASSES. With 0 seeds, Finish is disabled; if it is enabled, it FAILS.
- **Deps:** A1, B2 (falls back to v1 when the flag is off).
### C2 Feed and swipes (60 agent-min)
- **Inputs:** A1 Feed/SwipeEvent, C1.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/SwipeDeck.js, feed.js, gestures.js, backend/api_feed.py.
- **Behavior:** reuse SwipeDeck; like, dislike, save and skip; undo the last action; each action writes a SwipeEvent; the exploration card is labeled.
- **Tests:** each gesture or button writes exactly 1 event; undo writes unsave or a reversal.
- **Toy:** a like writes 1 event and PASSES. A double-fire writes 2 events and FAILS.
- **Deps:** A1, C1.
### C3 Saved library (45 agent-min)
- **Inputs:** C2 events.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/library/*, backend/api_library.py.
- **Behavior:** a list of saved papers; sort by date saved or listed; text filter; unsave; a "Generate handoff" entry.
- **Tests:** a save appears in the library; an unsave removes it.
- **Toy:** save then unsave leaves the library empty and PASSES. If the item persists, it FAILS.
- **Deps:** C2.
### C4 Paper detail, repo view, and license/provenance badge (60 agent-min)
- **Inputs:** A2b Repo, license_gate.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/detail/*, backend/api_detail.py.
- **Behavior:** abstract, links, repo card (languages, license chip from license_gate, clean-room notice), provenance (sources[] with fetched_at).
- **Tests:** the badge state matches resolve_state for MIT, GPL-3.0, null and NOASSERTION.
- **Toy:** null shows UNKNOWN with code actions hidden and PASSES. If null shows ALLOWED, it FAILS.
- **Deps:** A2b.
### C5 Settings (45 agent-min)
- **Inputs:** A1 UserProfile.settings, A2a run log.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/settings/*, backend/api_settings.py.
- **Behavior:** default agent; exploration on/off; feed size; source toggles; ingest status and last run; export or delete my data.
- **Tests:** every setting persists and takes effect.
- **Toy:** exploration off means 0 explore items in the next feed and PASSES. If 1 or more appear, it FAILS.
- **Deps:** A1, C2.
### C6 Errors and empty states (45 agent-min)
- **Inputs:** C1-C5 screens, D3.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/states/*, plus 1-line hooks in each screen, run after the screen units close.
- **Behavior:** empty feed, empty library, offline or API failure, stale ingest, a paper with no repo, license UNKNOWN, and package generation failure. Each has text and a retry or next action, and none shows a blank screen.
- **Tests:** inject each fault and assert the state renders.
- **Toy:** API returns 500 and the error card with Retry shows, so it PASSES. A blank screen FAILS.
- **Deps:** C1 to C5, D3.
- **Phase C close:** screenshots of every screen in normal, empty and error states at both viewports, plus Verdict's check.

## Phase D: paper to agent handoff
### D1 Handoff package schema and generator (60 agent-min)
- **Inputs:** A1 Paper/Repo, A2b, V0 checklist items.
- **Lane, tier and area:** Lingxi; Tier B; area handoff/package.py, handoff/schema.json.
- **Shape (HandoffPackage):**
  - paper{id, title, version, url, pdf_sha256}
  - claims[]{text, locator}
  - min_experiment{goal, steps, expected_output}
  - data[]{name, size, license, access}
  - compute{cpu_or_gpu, vram, est_time}
  - eval_targets[]{metric, value, locator, tolerance or UNSPECIFIED}
  - provenance{licenses[]{spdx, source_url}, clean_room_rules}
  - repro_checklist{only V0-VERIFIED items}
  - gaps[]
  - package_sha256
- **Bars:**
  - (1) The package validates against the schema.
  - (2) Verdict blind-checks every eval_target against the PDF, and 100% must match.
  - (3) Every claim has a locator.
  - (4) An UNKNOWN or missing license gives NO_CODE_REUSE.
  - (5) Acceptance runs on 3 real papers that Research Arbiter picks from pool 427d8373: each has public code and a CPU-feasible minimal experiment, and at least 1 has an UNKNOWN or restrictive license.
- **Toy:**
  - Table 2 reports top-1 of 76.1. A package with 76.1 PASSES; 76.4 FAILS.
  - No locator FAILS.
  - UNKNOWN license plus copied code FAILS.
- **Deps:** A1, A2b, V0.
### D2 Target environment and agent adapter (60 agent-min)
- **Inputs:** D1 package, target repo path, agent choice.
- **Lane, tier and area:** Lingxi; Tier A; area handoff/detect.py, handoff/render.py, handoff/templates/*.
- **Behavior:** deterministic detection from repo files (language, package manager, test runner, CI, deps), plus the user's chosen agent (Cursor, Claude Code, Codex or generic; default from Settings). It renders one prompt per agent from the package; only format and tool instructions vary; the package_sha256 is embedded. Anything that can't be detected goes into gaps[].
- **Bars:**
  - (1) The same inputs give a byte-identical prompt.
  - (2) Claims, eval_targets and provenance are identical across agents (checked by diff).
  - (3) Detection is correct on 100% of the fields Verdict labels, across 3 papers x 2 repos (one Python, one not) x 3 agents, which is 18 prompts.
- **Toy:** pyproject plus pytest is detected as python/pytest and PASSES. If pytest is removed but detection still says pytest, it FAILS. Agent prompts with differing eval_targets FAIL.
- **Deps:** D1.
### D3 Generate, choose target, export and copy UI (45 agent-min)
- **Inputs:** D2 render, C3/C4 entry points.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/handoff/*, backend/api_handoff.py.
- **Behavior:** from Library or Detail: Generate, then pick agent and repo (or none), preview the prompt, then Copy to clipboard or Download (.json package plus .md prompt). Deep links or CLI commands appear only where V0 verified the format.
- **Tests:** the copied text equals the rendered prompt byte for byte; the download sha256 equals package_sha256.
- **Toy:** copy then hash equals the prompt hash and PASSES. A truncated copy FAILS.
- **Deps:** D2, C3, C4.
### D4 Agent run and outcome report (45 agent-min)
- **Inputs:** D3 export, A1 HandoffOutcome.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/handoff/outcome.js, backend/api_outcome.py, audit/data/D4/.
- **Behavior:** after export, the user marks the outcome (not_run, ran_ok, ran_failed or abandoned) and, optionally, eval met or not met. This writes HandoffOutcome. A smoke run: 1 paper, 1 agent; the agent follows the prompt to a minimal-experiment scaffold that runs on CPU in 15 minutes or less, and Verdict re-runs it.
- **Tests:** an outcome is written once per package per user; the smoke log is hashed.
- **Toy:** the smoke finishes in 15 minutes or less, its output matches expected_output, and it PASSES. Over 15 minutes, or an output mismatch, FAILS.
- **Deps:** D3.
- **Phase D close:** screenshots of generate, choose target, preview, copy/download and outcome, plus the smoke log, plus Verdict's check.

## Phase E: end-to-end QA (replaces U5 scope for v2; 60 agent-min)
- **Inputs:** all flags on, 3 personas, the D4 smoke repo.
- **Lane, tier and area:** Lingxi; Tier C; area qa/e2e/*, audit/data/E/.
- **Behavior:** one scripted journey per persona (3 personas): onboard, swipe 3 rounds, save, generate, export, the agent smoke run, report the outcome, and the next feed. Flags are on.
- **Bars:** every step completes with no console errors; B2 and D-phase bars still hold; the full screenshot manifest is present.
- **Toy:** a journey that breaks at export FAILS and names the step. A complete journey PASSES.
- **Deps:** all prior units.

## Order and concurrency (Lingxi schedules within the cap of 5)
- **Now:** V0.
- **After U7r3 closes:** U0.
- **After U0 PASS:**
  - A1, then A2a and A2b in parallel. B1 can start after A1.
  - B2 after B1.
  - C1 after B2. C2 after C1. C3, C4 and C5 can start after C2 or A2b.
  - D1 after A2b. D2 after D1. D3 after D2, C3 and C4. D4 after D3.
  - B3 after D4. C6 after C5 and D3. E after everything.
- **Budget total (PROPOSED until Justin approves in his own words; no unit past V0 launches before that):** 1080 agent-min (U0 90, A 165, B 180, C 315, D 210, E 60, plus V0 20 for Research Arbiter, plus a reserve of 40 for one re-run).
- **Phase closes:** A, B, C, D and E. That is 5 Verdict end checks.

## Load-balance table (cap 5 builders at once; fleet bots excluded)
| Phase | Units (tier) | Max concurrent builders | Agent-min budget |
|---|---|---|---|
| 0 | V0 (Arbiter), X0 (Axiom), U0 (A) | 1 | 90 (+20 Arbiter) |
| A | A1 (C), then A2a and A2b (B, B) in parallel; B1 (B) may overlap | 3 | 165 |
| B | B1 (B), B2 (A); B3 (A) after D4 | 1-2 | 180 |
| C | C1, then C2, then C3, C4 and C5 in parallel; C6 last (all B) | 3 | 315 |
| D | D1 (B), which may overlap C; D2 (A); D3 and D4 (B) | 1-2 | 210 |
| E | E (C) | 1 | 60 |
| Peak across phases | C3 + C4 + C5 + D1 | 4 of 5 | 1080 total including the 40 reserve |
- Tier mix by budget: A = 285 (U0 90, B2 90, B3 45, D2 60), B = 630, C = 105, plus V0 20 and a 40 reserve, for 1080. The budget is still PROPOSED pending Justin.
- Toy for the cap: a schedule with 6 builders running FAILS. A schedule with 4 builders and no overlapping Area PASSES. Two parallel units both touching app.js FAIL.

## Out of scope (v2.2, explicit)
- Multi-user accounts, auth, sync or sharing.
- Hosted agent execution: the user's agent runs locally.
- Native mobile apps.
- Notifications.
- Payments.
- Graph signal from citations, co-authors or repo links: an earned add-on only, under the v1.10 route, if B2's failure reasons show a pattern it would act on.
- Deep links or CLI formats V0 doesn't verify.
- Any claim about a standard beyond what V0 verifies.
