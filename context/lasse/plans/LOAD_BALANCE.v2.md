# Lassë Load-Balance Criteria (bon3head/lasse)

Checked 2026-10-12 against Cursor public docs. Sources (fetch times ET):
- [M] https://cursor.com/docs/models (fetched 4:40 PM ET)
- [C] https://cursor.com/docs/cloud-agent (fetched 4:40 PM ET)
- [P] https://cursor.com/pricing (fetched 4:40 PM ET)
- [S] WebSearch snippets of https://cursor.com/docs/cloud-agent/settings, https://cursor.com/docs/release-notes, https://cursor.com/docs/cloud-agent/api/overview (4:41 PM ET; snippets only, not full fetch)
- https://cursor.com/docs/account/rate-limits returned 404 (4:41 PM ET).

## 1. Models for Cloud Agents and pricing
- Cloud Agents "use a curated selection of models"; the docs do not list them. Whether each project id is in that selection: UNKNOWN [C].
- Cloud Agents are "charged at API pricing for the selected model"; a spend limit must be set at first use [C].
- Two monthly pools: Cursor Models (includes Composer 2.5) and Other Models (third-party, at API price) [M].

| Project id | Tier | Pool [M] | $/M input | $/M cache read | $/M output | Source |
|---|---|---|---|---|---|---|
| composer-2.5 | cheap | Cursor Models | 0.5 | 0.2 | 2.5 | [M] |
| claude-sonnet-5-5 (high effort) | mid | Other Models | 2 | 0.1 | 10 | [M] confirms the user-supplied $2/$10 |
| claude-opus-5-5 | strong | Other Models | 4 | 0.2 | 20 | [M] |
| gpt-5.3-codex (reference only) | n/a | Other Models | 1.75 | 0.175 | 14 | [M] confirms the user-supplied $14 output |

- Price difference for "high effort" on Sonnet 5.5: UNKNOWN; [M] lists none.
- The exact API id strings (`claude-sonnet-5-5`, `claude-opus-5-5`, `composer-2.5`): UNKNOWN. [M] shows only display names, though it does use `claude-opus-5-5-fast` for Opus fast mode.
- Teams/Enterprise add a Cursor Token Rate of $0.25/M on third-party models. Composer is exempt [M].
- Regional/US-only endpoints cost +10% (Sonnet 5.5, Opus 5.5) [M].

## 2. Cursor limits that apply
- Plans: Pro $20/mo, Pro Plus $60/mo, Ultra $200/mo. Each includes both pools. Over the limit you can add on-demand usage at the same API rates, and "requests are never downgraded" [M]. Included dollar amount per plan: UNKNOWN.
- Justin's plan: UNKNOWN.
- Cloud-agent concurrency: the docs say "You can run as many agents as you want in parallel" [C]. Documented numeric cap: UNKNOWN. (A forum post, outside the allowed sources and not verified, says Pro allows 8.)
- Rate limits: UNKNOWN (the rate-limits page returned 404). Service accounts can hold at most 4 concurrent API streams [S, api/overview].
- Max runtime: UNKNOWN. Long-running mode was removed from the web, so web-started agents run in standard mode [S, release-notes]. The standard-mode time limit isn't documented.

## 3. Per-unit table
**INERT until Justin approves:** every USD figure in this doc (per-unit $ caps and the $60 ceiling) and every minute budget (including U2's 90 min) is INERT until Justin approves.

Usage cap: when a unit hits its minute budget, the kill rule (§4) applies. The USD figure is a PROPOSED per-unit spend cap.

| Unit | Tier | Model id | Why | Budget (min / USD) | Max parallel |
|---|---|---|---|---|---|
| U1 | cheap | composer-2.5 | done | n/a (done) | 1 |
| U2 | strong | claude-opus-5-5 | core build, serial gate | 90 / $15 PROPOSED | 1 |
| U3 | strong | claude-opus-5-5 | after U2; runs alongside U2b.1, then U2b.2/U2b.3 | 60 PROPOSED / $10 PROPOSED | 3 |
| U4 | strong | claude-opus-5-5 | after U3 | 60 PROPOSED / $10 PROPOSED | 3 |
| U2b.1 | cheap | composer-2.5 | after U2; runs alongside U3 | 30 PROPOSED / $2 PROPOSED | 2 |
| U2b.2 | cheap (mid if needed) | composer-2.5 / claude-sonnet-5-5 high | after U2b.1; runs alongside U2b.3 | 30 PROPOSED / $2 (cheap), $5 (mid) PROPOSED | 3 |
| U2b.3 | strong | claude-opus-5-5 | after U2b.1; runs alongside U2b.2 | 45 PROPOSED / $8 PROPOSED | 3 |
| U2b.5 | cheap (mid if needed) | composer-2.5 / claude-sonnet-5-5 high | after U2b.2 | 30 PROPOSED / $2 (cheap), $5 (mid) PROPOSED | 3 |
| U5 | cheap | composer-2.5 | after U4 and all U2b | 30 PROPOSED / $2 PROPOSED | 1 |
| U5 triage | mid | claude-sonnet-5-5 high | triage of U5 failures | 20 PROPOSED / $3 PROPOSED | 1 |
| Small fix-ups | mid | claude-sonnet-5-5 high | small fixes | 15 PROPOSED / $2 PROPOSED | within the cap of 3 |
| First promotion step | mid | claude-sonnet-5-5 high | first step up from cheap | 20 PROPOSED / $3 PROPOSED | replaces the unit it promotes (+0) |

Order: U1 → U2 → {U3 ∥ U2b.1} → {U3/U4 ∥ U2b.2 ∥ U2b.3} → U2b.5 after U2b.2 → U5 after U4 and all U2b. Peak concurrency is 3.

## 4. Promotion and demotion triggers (plan v1.16)
- Promote on 2 Verdict FAILs, or on 1 FAIL plus a data regression.
- Log the resolved model id string on every dispatch.
- Ladder: cheap → mid (claude-sonnet-5-5 high) → strong (claude-opus-5-5).
- Before swapping, log the swap and the trigger hashes (the failing Verdict output and the regression evidence).
- The promoted agent only finishes or triages. It brings no helper agents, and Verdict stays the only confirmer.
- After the promoted step, demote back to the unit's base tier with a `fleet-handoff/1.0` packet.
- Kill rule: 3 iterations or 2x budget, whichever comes first. Counters never reset across promotions or demotions.
- Stall (PROPOSED): no commit or push for 20 min, OR the same failing command repeated 3 times. ~~A stall counts as one FAIL for promotion.~~ A stall is logged, Justin is notified, and the work queues FIFO; it gets NO promotion credit.

## 5. Hard ceilings
- Concurrent agents: min(3, Cursor's documented limit) = 3. The docs give no numeric cap [C], so 3 governs. When it's hit, queue new work FIFO.
- Total build ceiling (PROPOSED, INERT until Justin approves): $60 of usage across all units, about the sum of the §3 caps plus promotion headroom. Rationale: Opus 5.5 at $4/$20 per M tokens [M] means about 1M output tokens ≈ $20. [M] puts daily Agent users at $60–$100/mo total. Actual token counts per unit: UNKNOWN, so this is a guardrail, not an estimate.
- Also set the Cursor Cloud Agents spend limit [C] at or below the ceiling. Exact value: Justin's choice.
- When any ceiling is hit, queue the pending work FIFO and notify Justin. Never silently skip or downgrade a model.

