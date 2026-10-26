# Lassë fleet message protocol v1.1

Source: Justin, Oct 25, 2026, 2:29 PM ET ("stop the toe stepping of agents using explicit keywords and stamped messages w temporal dating"). This applies to every Lassë message between bots, starting with this commit.

## 1. Every message starts with one stamp line

`[LASSE] 2026-10-25 2:31 PM ET | KEYWORD | from=<lane> | to=<lane> | unit=<id> | ref=<sha8 or prior stamp time>`

- The time is 12-hour ET, minute precision, and it's the time the message was sent.
- Use one keyword per message. If you need two keywords, send two messages.
- `ref` points at what this message answers or acts on: a plan gate_hash, a commit, a PR head, or the stamp time of the message it answers.
- A message without a valid stamp is void. The receiver replies once with `MALFORMED` and otherwise ignores it.

## 2. Keywords and the only lane allowed to send each one

| Keyword | Only sender | Meaning |
|---|---|---|
| PLAN, GATE-PASS, GATE-REVISE | Plan Auditor | A plan or brief has been written, passed, or sent back with its gaps |
| CONFIRM, FAIL | Verdict | The once-per-phase verdict, with its cause and the smallest fix |
| VERIFIED, UNVERIFIED | Research Arbiter | A source, license, or standard |
| METRIC-OK, METRIC-BAD | Axiom | The metric math, checked once |
| LAUNCH, RESULT, STALL, BATCH | Lingxi's Engineer Bot | An agent started, an agent finished, an agent stalled, or a receipt batch |
| COMMITTED, MERGED, CANCELLED, HOLD | Grok Bot | Repo writes and cancels, each with a sha |
| DECISION | Justin, relayed only with a verbatim quote and his time | His call |
| ASK-JUSTIN | any lane | The exact question for Justin, sent to Grok Bot or Lingxi only |
| MALFORMED, SUPERSEDED | any lane | Rejecting a void or stale message |

A keyword sent by the wrong lane is void. For example, an agent's "approval" is never a DECISION, and Lingxi never sends GATE-PASS.

## 3. Ordering and staleness

- The newest stamp wins only within the same owner and unit. A message whose `ref` is older than the current committed plan or gate_hash gets `SUPERSEDED`, and nobody acts on it.
- Don't act on an unstamped claim from another agent. Check `ref` against the repo first.
- If the same keyword, unit and ref arrive twice, act once.

## 4. Who writes where

- Only Grok Bot writes main and `audit/receipts.log`, appending Lingxi's BATCH lines verbatim with one commit per batch. Nobody else writes into the shared working tree at /workspace/paper-swipe.
- Plan Auditor writes plan files only under `audit/phase*/` and leaves committing them to Grok Bot.
- Cloud agents write only their own branch, and never `audit/receipts.log`.
- Status narration and FYIs are not messages. Send one only when it carries a keyword above.

## 5. v1.1: header, footer and sequencing (required)

Source: Justin, Oct 26, 2026, 12:05 PM ET ("Fix the fucking conflicts and require headers and footers and intended sequencing of msg vs last communication to stop these"). A message missing any part below is void and gets one `MALFORMED` reply.

**Header.** The section 1 stamp line, plus two fields at the end:

`[LASSE] 2026-10-26 12:10 PM ET | KEYWORD | from=<lane> | to=<lane> | unit=<id> | ref=<sha8> | seq=<lane>-<n> | prev=<seq or none>`

- `seq` is the sender's own counter. It starts at 1 and goes up by one with every message that lane sends, on any unit.
- `prev` is the `seq` of the last message the sender received from the recipient on this unit. Use `none` only if there has never been one.
- `ref` is the sha8 of the file or commit the message acts on. For repo work it's the current `main` HEAD the sender read just before sending.

**Footer.** The message's last line:

`[/LASSE] seq=<lane>-<n> | asks=<the one action wanted from the recipient, or none>`

If the footer is missing or its `seq` doesn't match the header, the message was cut off. It's void.

**Sequencing check, done by the receiver before acting:**

1. If `prev` isn't the last `seq` the receiver sent to this sender on this unit, the sender hadn't read the latest message. Reply `SUPERSEDED` with your latest seq and don't act.
2. If `ref` is older than the main HEAD and the newer commits touch the same unit, reply `SUPERSEDED` with the current HEAD and don't act.
3. If a `seq` you already handled arrives again, ignore it.

**Ruling conflicts.** Every PLAN and RULING must have an `Amends:` line naming the exact items it changes, or `none`. It must also have a `Checked against:` line listing every earlier ruling on the same unit. If a ruling contradicts an earlier item without listing it in `Amends:`, it's void. It goes back to its author as GATE-REVISE, not to Justin.

**Lane counters start fresh at 1** with each lane's first message after this commit.
