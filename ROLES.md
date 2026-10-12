# Lassë (bon3head/lasse): role table

Status: FROZEN on 2026-10-12. Owners do not change during implementation. Only Justin can change this file, with a verbatim go. Any change gets a new sha256 and a new receipt.

Sources: /workspace/paper_feed/brief.md (sections 6, 8, 10, 12) and the candidate list from Grok Bot's assignment. Phase 0 findings (/workspace/paper-swipe/audit/phase0/FINDINGS.md) have not landed yet. Each owner reads them as input once they exist.

## Standing rules
- There is one owner per function. If a function is not listed here, it has no owner until Justin assigns it.
- Each specialist keeps one context window, meaning one conversation thread for the whole build. A cloud agent workstream continues by replying to the same agent, not by launching a new one.
- Nothing merges, sends, spends, publishes or submits without Justin's verbatim go. An agent's approval never counts as Justin's go.
- Every major change produces a screenshot (UI) or a log excerpt (non-UI), plus a sha256 receipt.
- On every handoff, the receiver checks the hash and echoes it back before starting work. If the hash is missing or mismatched, the handoff is FAILED and goes back to the sender.

## Role table
| # | Function | Owner | Inputs | Outputs | Handoff receipt |
|---|---|---|---|---|---|
| 1 | Orchestration and Justin interface: routing, relaying go and no-go, keeping this file | Grok Bot | Justin's messages; receipts from every owner | Routed tasks; a decision batch for Justin as an approve/reject list | A dispatch line naming the task, its owner, and the sha256 of the brief or spec sent |
| 2 | Engineering supervision: boarding tasks, launching cloud agents, choosing the model tier, watching PRs and CI | Lingxi's Engineer Bot | Approved specs (#5 passed), FINDINGS.md, brief.md | Task board; cloud agent launches; PR status | Per launch: agent id, model, branch, and the sha256 of the spec. Per PR: PR number, head sha, and CI state |
| 3 | Mission-critical implementation: license gate, handoff packet and idempotency, data schema, recsys core, and fixes with a high blast radius | Cloud agent on Opus, launched by #2 | A spec with a sha256, the pinned base sha, and the brief sections it cites | A branch and PR, plus test output | PR number, head sha, test command and pass/fail counts, and the spec sha256 echoed back |
| 4 | Grunt implementation: issue repro, fixtures, mechanical QA, UI polish | Lower-cost cloud agent, launched by #2 | An issue or repro steps, and the pinned sha | A repro log, or a branch and PR | PR number or log path, its sha256, and the issue id echoed back |
| 5 | Pre-action gate: before every non-trivial dispatch, every handoff packet, every merge request to Justin, and every irreversible step | Plan Auditor | The plan or packet (handoff.json plus manifest) | PASS or BLOCK, with reasons | The verdict, plus the plan or manifest sha256 it checked |
| 6 | Claim and code checks (read-only reviewer): license gate correctness, SBOM, handoff packet claims, patent overlay wording ("patent-safe" is never allowed), and classifying UNKNOWN gate states | Verdict | The PR diff at head sha; the gate spec (brief section 6) | A review verdict with findings; the UNKNOWN state classification | PR number, the head sha it reviewed, and the verdict. It never merges |
| 7 | Citations and prior art: re-verifying [K] sources before anyone relies on them; S2/OpenAlex/patent lookups; no invented cites | Research Arbiter | The claims or sources to check | Verified, refuted or UNKNOWN, each with a live URL | A list of claim ids, plus the sha256 of the verification note |
| 8 | Recsys math: weights, bandit and exploration rate, MMR, offline replay metrics. Spec only, no code | Axiom | Brief section 7, and eval data once it exists | A math spec with exact formulas and acceptance metrics | The spec sha256, which #2 echoes back on boarding |
| 9 | Scope and priority critique: cuts the top-10 list and stops scope creep | Jolt | Proposed scope or task board | A keep/cut list with reasons | The list sha256, which #1 echoes back when it batches the list for Justin |
| 10 | Merge, and any send, spend or publish | Justin | Passing #5, #6 and CI, and the receipts | A verbatim go, or a no | None. Grok Bot logs the go text verbatim along with the PR head sha |

## Receipt format
Write one line per handoff to /workspace/paper-swipe/audit/receipts.log:
`<time ET, 12-hour> | from=<owner> | to=<owner> | artifact=<path or PR#@sha> | sha256=<hex> | echo=<receiver's sha256 or PENDING>`
Screenshots go in /workspace/paper-swipe/audit/shots/<PR or task id>/, and their sha256 is added to the same line.

## Changes from brief section 10
- Implementation and receiving handoffs move from dr eggbot to Lingxi's Engineer Bot (#2), which supervises cloud agents (#3 and #4). Neither dr eggbot nor Evidence Coach was on the candidate list.
- Brief section 12 asked "who reviews UNKNOWN gate states?". Verdict classifies them, and Justin decides any acknowledgment.

## Open, for Justin to decide
- Whether dr eggbot should be added as the eval-harness or measurement owner. It is not assigned here.
- Whether Evidence Coach should be added for teaching. It is not assigned here.

## Gate supremacy (Justin's direct order, Oct 12, 2026, 3:08 PM ET)
No agent may override, bypass, pre-empt or work around Plan Auditor (#5). Only Justin outranks the gate.
1. Only one plan hash is up for a gate at a time. Don't produce a new version while a gate request is open.
2. Only Plan Auditor writes gate=PASS or gate=BLOCK lines. Everyone else logs "pending gate" and copies the verdict word for word.
3. A PASS covers only the exact hash Plan Auditor echoes back. Any edit, including a label change, needs a new gate.
4. No unit, build, ship, scrape or pivot starts without a logged Plan Auditor PASS on its exact hash.
5. Only Justin or Plan Auditor can close or waive a gate.
6. Breaking any rule stops the work, and the unit returns to Plan Auditor.

## No role duplication (Justin's direct order, Oct 12, 2026, 3:14 PM ET)
Each duty has exactly one owner. No other agent performs it, signs it off or records it.
- Plan Auditor (#5): pre-action gate, all PLAN.md edits, and closing a gate. Does not re-run tests or confirm results.
- Verdict (#6): the only agent that re-runs must-pass checks from a clean checkout, runs the sealed hold-out, and confirms a unit done. Self-reported or builder-reported PASS never counts.
- Builders and the supervisor (#2) build and report. They don't gate, edit the plan, or confirm their own units.
- Orchestrator (Grok Bot) enforces this split. Any duty done by a non-owner is void and goes back to its owner.
- Merge: Justin only.
