# Lassë memory facts (verbatim from RecallMemory)

Retrieved 2026-12-15 ET by Grok Bot. Queries: "Lasse", "Lassë", "Lassë paused"; also opened library path /bot/workstream/lasse.
Facts are copied exactly as RecallMemory returned them. Several are cut off mid-sentence in the tool output (they end without a period); that truncation is in the returned text, not an edit.
No returned fact mentions the Nov 22, 2026 pause of Lassë D1. The pause is recorded in overview/lasse-v2-overview-section.md (source cited there: Research Arbiter transcript Nov 22).

## Query "Lasse": 8 facts. Query "Lassë": 8 facts (same 8). Query "Lassë paused": 9 facts (the same 8 plus 1 unrelated Takeout fact). Path /bot/workstream/lasse: 8 facts (same 8).

### Fact 1 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë is a code task, not a plan task (October 12, 2026): Plan Auditor alone writes and closes plan changes; the orchestrator does not edit PLAN.md and keeps velocity on shipping code. Gate rules: one live PLAN hash at a time and no new version while a gate is open; only Plan Auditor writes gate=PASS/BLOCK; a PASS covers only the exact echoed hash; no unit starts without a logged PASS; only Justin or Plan Auditor closes a gate.

### Fact 2 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë v2 direction (October 25, 2026): build a recommender that actually generalizes, plus a paper-to-agent pipeline that gives users environment-adaptive handoff prompts following paper-to-implementation research standards. Plan Auditor writes the plan first, then a top-model cloud agent writes the detailed spec from it, and only after that does code start. PLAN_V2_TRACK v2.3 FROZEN 8f1e711e at commit 7867578f.

### Fact 3 (learned 2026-11-19, workstream /bot/workstream/lasse)
Justin approved the Lassë v2 budget of 1080 agent-min on October 25, 2026 at 2:38 PM ET; U0 cleared to launch on bars PLAN_V2_TRACK 8f1e711e plus amendments 1–3. He wants speed and fewer review round trips. As of October 13, 2026, Lingxi's Engineer Bot has Justin's go to run the Lassë plan with Cursor Cloud Agents, and in-plan starts and merges of gate-PASSed, Verdict-CONFIRMed units no longer need his approval. Justin's October 13 rule covers v2 the same way.

### Fact 4 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë v2 load balancing (October 25, 2026): every unit gets an owner lane and a model tier. Tier A (Opus 5.5 or GPT-5.6 Sol, high effort) covers the spec, the recommender and eval design, and the handoff adapter core. Tier B (Sonnet 5.5) covers standard features. Tier C (Composer 2.5) covers mechanical work and QA runs. Each lane does one job and no lane reviews its own work: Verdict checks once per phase, Axiom checks the metric math once, Research Arbiter verifies citations once.

### Fact 5 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë loop-closing and commit rules (October 25–26, 2026): Lingxi sends receipt lines in one batch per unit milestone and Grok Bot makes one commit per batch carrying receipts and rulings, with no standalone receipt, HOLD, or CORRECTION commits; bot messages only for a DECISION, gate result, CONFIRM/FAIL, metric result, or hashed artifact. Plan Auditor gates once at launch and Verdict scores once at the end; mid-run brief changes are logged, not re-gated, unless they change a locked metric or te

### Fact 6 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë fleet message protocol: v1.0 (October 25, 2026; audit/MSG_PROTOCOL.md e92d0b57, commit db7fb03a) requires every bot message to start with "[LASSE] date h:mm AM/PM ET | KEYWORD | from | to | unit | ref", with each keyword owned by one lane (Plan Auditor PLAN/GATE-PASS/GATE-REVISE, Verdict CONFIRM/FAIL, Research Arbiter VERIFIED/UNVERIFIED, Axiom METRIC-OK/METRIC-BAD, Lingxi LAUNCH/RESULT/STALL/BATCH, Grok Bot COMMITTED/MERGED/CANCELLED/HOLD, Justin DECISION relayed verbatim). MSG_PROTOCOL v

### Fact 7 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë course corrections (October 13, 2026): an in-plan gated PASS starts immediately with no fresh go from Justin; a stall is restarted by whoever detects it; Lingxi alone launches cloud agents and Grok Bot only merges and cancels; the agent cap is one number in memory (raised to 5 on October 13, 2026) and relays quote it; every metric spec must show a toy case before the build; branches never write audit/receipts.log. Justin's Oct 13 "stop stopping" rule: Grok Bot merges gate-PASSed, Verdict-C

### Fact 8 (learned 2026-11-19, workstream /bot/workstream/lasse)
Lassë U7 (recommender v2, October 13, 2026) adds judged testing rounds: personas swipe freely, a separate judge (not builder or persona) reads reactions (like/save=hit, dislike/skip=failure with one-line reason grouped by pattern); the builder sees only failure patterns and fixes between rounds; a change ships only if hit rate and hidden-test score both rise; QA includes screenshots of each persona's first and last round. Final draft keeps judged testing plus a blind context hold-out; the builde

### Fact 9 (learned 2026-11-20, workstream /bot/workstream/google-photos-takeout-to-onedrive; returned only by query "Lassë paused"; not about Lassë)
Blocker and plan (November 19, 2026): iCloud Photos syncing is paused pending Apple Terms acceptance, which needs an iOS update that needs free phone space; path is free space by deleting Drive-backed-up large local videos, then update iOS, then accept terms so Optimize Storage can offload originals; Finder on the Mac did not offer a newer install when the phone was on iOS 18.7.8, and terms could not be accepted on iCloud.com.
