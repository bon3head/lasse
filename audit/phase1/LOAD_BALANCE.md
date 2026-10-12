# Lassë Load-Balance Criteria (bon3head/lasse), v3: subscription usage

Justin is on a Cursor subscription, so this doc counts limits in subscription usage, not API dollars. Sources (fetch times ET, 2026-10-12):
- [M] https://cursor.com/docs/models (fetched 4:40 PM ET)
- [A] https://cursor.com/docs/account/pricing (fetched 4:47 PM ET; same content as [M])
- [C] https://cursor.com/docs/cloud-agent (fetched 4:40 PM ET)
- [P] https://cursor.com/pricing (fetched 4:40 PM ET)
- [S] WebSearch snippets of https://cursor.com/docs/cloud-agent/settings, https://cursor.com/docs/release-notes, https://cursor.com/docs/cloud-agent/api/overview (4:41 PM ET; snippets only)
- These returned 404: https://cursor.com/docs/account/rate-limits (4:41 PM ET) and https://cursor.com/docs/account/usage (4:47 PM ET).

## 1. Models and how they count
- Cloud Agents "use a curated selection of models"; the docs do not list them. Whether each project id is in that selection: UNKNOWN [C].
- Two usage pools reset each monthly billing cycle. **Cursor Models** (includes Composer 2.5) has "significantly more included usage". **Other Models** holds third-party models (Sonnet, Opus) [M][A].
- Your "model selection affects how quickly your included usage is consumed" [M][A].
- Tier ranking by docs price: **Composer 2.5 < Sonnet 5.5 < Opus 5.5** [M]. This is used only to pick tiers.
- The exact API id strings (`composer-2.5`, `claude-sonnet-5-5`, `claude-opus-5-5`): UNKNOWN. The docs show display names, though they do use `claude-opus-5-5-fast` for Opus fast mode [M].
- How much more Sonnet "high effort" consumes: UNKNOWN.

## 2. Subscription limits
- Plans: Pro, Pro Plus and Ultra each include both pools and "extended agent usage limits on all models" plus Cloud Agents [M][A][P].
- Included usage per plan, in any unit: UNKNOWN. Cursor publishes no number.
- Justin's plan: UNKNOWN.
- Past the included usage, the options are on-demand usage or an upgrade, and "requests are never downgraded in quality or speed" [M][A].
- Cloud-agent concurrency: "as many agents as you want in parallel" [C]. Documented numeric cap: UNKNOWN.
- Rate limits: UNKNOWN (the rate-limits page returned 404). Service accounts can hold at most 4 concurrent API streams [S].
- Max runtime: UNKNOWN. Web-started agents run in standard mode [S].

## 3. Per-unit table
**INERT until Justin approves:** every agent-minute budget, including U2's 90 min.
Opus dispatch counts are hard caps. Order: U1 → U2 → {U3 ∥ U2b.1} → {U3/U4 ∥ U2b.2 ∥ U2b.3} → U2b.5 after U2b.2 → U5 after U4 and all U2b. Peak concurrency is 3.

| Unit | Tier | Model id | Why | Agent-min (INERT) | Opus 5.5 dispatches | Max parallel |
|---|---|---|---|---|---|---|
| U1 | cheap | composer-2.5 | done | n/a | 0 | 1 |
| U2 | strong | claude-opus-5-5 | core build, serial gate | 90 | 1 | 1 |
| U3 | strong | claude-opus-5-5 | after U2 | 60 PROPOSED | 1 | 3 |
| U4 | strong | claude-opus-5-5 | after U3 | 60 PROPOSED | 1 | 3 |
| U2b.1 | cheap | composer-2.5 | after U2; runs alongside U3 | 30 PROPOSED | 0 | 2 |
| U2b.2 | cheap (mid if needed) | composer-2.5 / claude-sonnet-5-5 high | after U2b.1 | 30 PROPOSED | 0 | 3 |
| U2b.3 | strong | claude-opus-5-5 | after U2b.1 | 45 PROPOSED | 1 | 3 |
| U2b.5 | cheap (mid if needed) | composer-2.5 / claude-sonnet-5-5 high | after U2b.2 | 30 PROPOSED | 0 | 3 |
| U5 | cheap | composer-2.5 | after U4 and all U2b | 30 PROPOSED | 0 | 1 |
| U5 triage | mid | claude-sonnet-5-5 high | triage of U5 failures | 20 PROPOSED | 0 | 1 |
| Small fix-ups | mid | claude-sonnet-5-5 high | small fixes | 15 PROPOSED | 0 | within the cap of 3 |
| Promotion step | mid → strong | claude-sonnet-5-5 high, then claude-opus-5-5 | promotion ladder | 20 PROPOSED | 1 | replaces the unit it promotes (+0) |

## 4. Promotion and demotion triggers (plan v1.16)
- Promote on 2 Verdict FAILs, or on 1 FAIL plus a data regression.
- Log the resolved model id string on every dispatch.
- Ladder: cheap → mid (claude-sonnet-5-5 high) → strong (claude-opus-5-5).
- Before swapping, log the swap and the trigger hashes.
- The promoted agent only finishes or triages. It brings no helper agents, and Verdict stays the only confirmer.
- After the promoted step, demote back to the unit's base tier with a `fleet-handoff/1.0` packet.
- Kill rule: 3 iterations or 2x budget, whichever comes first. Counters never reset.
- Stall (PROPOSED): no commit or push for 20 min, OR the same failing command repeated 3 times. A stall is logged, Justin is notified, and the work queues FIFO; it gets NO promotion credit.

## 5. Hard ceilings
- Concurrent agents: min(3, Cursor's documented limit) = 3. The docs give no numeric cap [C], so 3 governs. When it's hit, queue new work FIFO.
- Agent-minutes per unit: as in §3, INERT until Justin approves.
- Opus 5.5 dispatches per unit: as in §3. Exceeding one requires Justin's approval.
- When any ceiling is hit, queue the pending work FIFO and notify Justin. Never silently skip or downgrade a model.

## 6. Guard against draining the subscription
- Composer 2.5 is the default model for every dispatch.
- Opus 5.5 is used only on U2, U3, U4, U2b.3 and promotion steps. Any other Opus use needs Justin's approval first.
- Sonnet 5.5 high is used only for the mid-tier roles: small fix-ups, U5 triage, U2b.2 or U2b.5 when needed, and the first promotion step.
- If usage nears the plan limit, or Cursor throttles or rate-limits, queue the work FIFO and notify Justin. Never silently downgrade a model, and never switch on on-demand usage without his approval.
- "Nears the plan limit": the threshold is UNKNOWN, because Cursor publishes no included-usage number. Justin judges it from the usage dashboard [M].
