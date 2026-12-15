# B2r-gen (B2r step 1) END CHECK, PR #39. Verdict, scored once

- Head: 41c643935227dd8e1497e4ec437780fbdf1ddc65.
- Base: b6adf920.
- Main at check: 5eed2430. The tip was re-read at 11:51 AM ET.
- Builder: bc-fedd10c9.
- Review window: 11:47 to ~11:53 AM ET.

## Overall: PASS, 0 FAIL

Every RULINGS_12 item 2 bar and every gate default holds. There is one deviation from the brief: the `notes` field was dropped. It is disclosed and ruled acceptable below.

There is no handoff packet. Gen v4.1 exits 2, as expected.

## Inputs confirmed (hashes and receipts on main 5eed2430)

**RULINGS_12** (audit/phase1/U0_GATE_RULINGS_12.md)
- sha256 c9362168a084f251887196bcc161d2e48c0573170175f93ed1a569cbfaa2c1d4.
- Blob 1b392f5e.
- Read in full.

**Launch prompt** (audit/phase2/b2r-gen/B2R_GEN_LAUNCH_PROMPT.md)
- sha256 b6dfd89e600687eb38153dccdf535862e19a4b1f69b8df9b9eaaadb97b8590f4.
- Blob 2563f3a5, 137 lines.
- Read in full. The write list (L32-38) is gen_personas.py, B2R_PERSONAS.json and SELFTEST.txt, "Nothing else".

**Receipt lines**
- L411 DECISION: `2026-10-26 11:28 AM ET | DECISION | B2r | Justin verbatim (card after PA estimate): "Yes, generate personas (~45 extra min)" | budget ~135 agent-min; >60 extra goes back to Justin | by=Justin (relayed by Grok Bot)`
- L419 GATE-PASS: `2026-10-26 11:37 AM ET | GATE-PASS | B2r-gen | prompt b6dfd89e | base b6adf920 | 10/20 | Q1 yes: 451598de + 2d1e802a are generator inputs, read-only after sha check; Q6 copied-field list must be empty else STALL | by=Plan Auditor`
- L422 launch: `2026-10-26 11:37 AM ET | unit=B2r-gen | phase=launch | agent=bc-fedd10c9-aad5-5984-93e6-b4ee2c337699 | model=claude-sonnet-5-5 effort=high | tier=B | base=b6adf920 | branch=cursor/v2-b2r-persona-gen | prompt=b6dfd89e | brief=c9362168 | rulings12=c9362168 | budget=10 agent-min | by=Lingxi`
- L424 restatement: `2026-10-26 11:43 AM ET | GATE-PASS | B2r-gen | b6dfd89e | base b6adf920 | 10/20 | restates PA 11:37 AM ET | by=Plan Auditor`

## Gen v4.1: exit 2 confirmed, generator not patched

- Command: gen_handoff.py sha 040ff084, `B2r-gen <now>`.
- Inputs: staged in gen-inputs/ from the connector. Tip 5eed2430 = maintree = headcommit. PR commits [41c64393].
- Output: exit=2, `gen_handoff: ERROR: audit/phase1/U0_GATE_RULINGS_12.md "**Files (write only these):**" line: pattern ... not found`.
- All earlier checks passed before the stop. These were the plan, brief c9362168, GATE-PASS/launch pick, agent, model, prompt, minutes, compare (ahead 1, behind 0), names, n_files 3, and adds/dels 240/0. The only blocker is the missing Files line (RULINGS_12 has 0 matches).

## Units entry

- handoff_units.json: sha256 e1c9f1cf…, blob d482981e, canonical JSON. Matches the stated values.
- make_units_v4.py: d0c27312. Matches.
- Entry `B2r-gen`: canonical sha256 7d039362. Its fields are correct:
  - pr 39, head 41c64393, base b6adf920, branch cursor/v2-b2r-persona-gen;
  - agent bc-fedd10c9-…7699;
  - brief U0_GATE_RULINGS_12.md / c9362168, brief_attested_by launch (L422 has brief=c9362168);
  - prompt sha b6dfd89e / blob 2563f3a5 / manifest SHA256SUMS;
  - n_files 3, adds_dels [240,0], minutes [3,10], model claude-sonnet-5-5.
- Its two findings are both true: the blob-table swap, and `notes` absent.
- Its checks also hold: Q6 EMPTY, selftest 3/3+5/5, catalog sha, forbidden paths, inputs/receipts unchanged.

## Scope: PASS

- Compare b6adf920...41c64393: ahead 1, behind 0.
- Exactly 3 files are added: gen_personas.py +223, SELFTEST.txt +16, B2R_PERSONAS.json +1. Total +240/-0.
- This equals write list L32-38.
- receipts.log is not in the diff. The head blob is 971571b4, the same as base; main's later receipts are not on the branch.
- Pinned inputs are unchanged at head and on main: 451598de (blob 50e2708b) and 2d1e802a (blob 6fdcc3b2).
- PR #39 is open, draft, not merged.

## Hashes and blobs: PASS. The builder's table is wrong on two blobs

| file | sha256 (verified) | correct blob | builder's table |
|---|---|---|---|
| gen_personas.py | 6bf4194b…bf97f | **bc3c6024** | 2ff5e2f2 (wrong) |
| B2R_PERSONAS.json | 7ef352fb…327abf | **0cccc676** | 0cccc676 (right) |
| SELFTEST.txt | 104a49e1…8237 | **2ff5e2f2** | bc3c6024 (wrong) |

The table swaps the blobs of gen_personas.py and SELFTEST.txt. All three sha256 values are right. This is a reporting error only.

## Reproduction: PASS

- Ran with uv cpython 3.12.15 (`-I`, empty env), as two separate processes in fresh copies (run1/ and run2/). Each copy held only the script and the two pinned inputs.
- Both runs exit 0. Both write B2R_PERSONAS.json 7ef352fb… and SELFTEST.txt 104a49e1…, and `cmp` shows both byte-identical to the committed files.
- A third run on 3.13.5 gives identical bytes too.
- stdout equals SELFTEST.txt. The builder reported Python 3.12.3.

## Independent re-implementation: byte-identical

indep.py was written from the RULINGS_12 text alone and does not import the builder's code. Its canonical output equals the committed 7ef352fb. Seed string v2 gives 63acff07…db502, which is what SELFTEST shows.

## Bars (RULINGS_12 item 2 and the gate defaults)

| # | bar | result | evidence |
|---|---|---|---|
| 1 | One script, stdlib only, no network, no argv | PASS | An audit-hook run shows only stdlib imports, no socket/subprocess/env/argv use. It opens only the 2 pinned inputs (read) and the 2 outputs (write). |
| 2 | Seed `random.Random(int(sha256(b"lasse-b2r-personas-v1").hexdigest(),16))` | PASS | Code line 69. The independent implementation matches the bytes. |
| 3 | E asserted = [cs.AI, cs.CL, cs.IR, cs.LG, cs.SE], counts 83/72/50/72/50 | PASS | Recomputed. Each paper is counted once per tag. |
| 4 | Entries 1-5 = syn_cs_lg, syn_cs_cl, adv_all_save, adv_single_topic, adv_timing_extreme, byte-identical | PASS | Canonical bytes equal 451598de's objects (Q8). |
| 5 | g001..g145, the kind cycle, the RNG call order per kind | PASS | ids are in sequence. The independent implementation is byte-identical. timing_extreme ages are on the 0.25 grid (6.0-9.0). `now` is the catalog snapshot.now (2026-10-15T18:00:00+00:00, equal to the snapshot file's). The "else rng.choice(E)" branch is never taken (0 papers lack an E tag). |
| 6 | 150 entries, mix 60/30/30/30 | PASS | Counted. |
| 7 | preference_seed redrawn on collision with earlier seeds, incl. entries 1-5 (Q5) | PASS | 60 seeds, all unique, 0 redraws. The seed set is initialised with the entry 1-5 seeds. |
| 8 | Q6 copied-field list empty | PASS | Each generated key set equals the template of the same kind: synthetic {categories, kind, persona_id, preference_seed}, all_save {categories, kind, persona_id}, single_topic {+topic_tag}, timing_extreme {+target_age_days}. No template has an extra key. |
| 9 | Kept top-level fields equal; variant "B2R_PERSONAS v1 (RULINGS_12)" | PASS, with notes ruling | The 5 fields are canonically equal. Output keys are the 5 + personas + variant. Only `notes` was dropped. |
| 10 | Canonical JSON, written once, no trailing newline (L103) | PASS | Re-canonicalised bytes are equal. No trailing newline. |
| 11 | No drop, edit or reorder | PASS | 150 entries in generation order. |
| 12 | T1 | PASS | Same seed gives equal sha (PASS). v2 seed gives 63acff07 ≠ 7ef352fb (FAIL as expected). Also shown cross-process above. |
| 13 | T2 | PASS | Each FAIL copy was re-run against the builder's validator and returns exactly one problem, the stated one: dup → `duplicate persona_id` (g006 set to g005); cs.CV (not in E) → `tag outside E: cs.CV in g006`; entry 2 seed+1 → `entry 2 differs from 451598de`. The clean catalog returns []. Extra probes also behave: entry 1 altered FAILs, topic_tag cs.RO FAILs, a top-level change FAILs, a key-order-only change passes. |
| 14 | T3 | PASS | 150 with the right mix passes. 149 FAILs with `entry count 149 != 150; kind counts {...timing_extreme: 29}`. A 61/29 kind swap FAILs. |
| 15 | Self-test 3/3 expected PASS, 5/5 expected FAIL; exits non-zero on a mismatch (Q4) | PASS | SELFTEST line. `sys.exit(1)` fires when the counts differ. |
| 16 | Blindness and hygiene | PASS | No read of PREREG 88a24f42, the seal, B2r_pilot, verdict-*, the split salt or the harness. The script has no salt/PREREG/hold-out strings. Deterministic and pinned: inputs are sha-checked and it STALLs on a mismatch; naive timestamps also STALL. |
| 17 | Freeze: script and output sha256 logged on main before step 2 | OPEN | This is a later step and is a carry-forward. |

## Notes ruling: acceptable, not a FAIL

Item 2 bullet, verbatim (RULINGS_12 L16, the same text as prompt L72):

> - The catalog keeps the other top-level fields of 451598de (schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, snapshot) and sets variant "B2R_PERSONAS v1 (RULINGS_12)".

451598de's top-level keys are schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, personas, variant, snapshot and notes. So "the other fields" (other than personas and variant) number 6, and the parenthesis names 5.

I read the parenthesis as the complete list, not as examples:
- It has no "e.g.", "such as" or "etc.".
- Item 2 says "The builder has no free parameter; every choice below is fixed now". An enumerated list is the reading that leaves no choice.
- Prompt L104 has the validator check "the top-level fields item 2 keeps", which again means the enumerated set.

The drop is also harmless on substance:
- `notes` is provenance text about the old 7-persona catalog. Examples: "7 personas x 3 query offsets per run seed = 21 per run seed", per-persona notes, and why adv_all_skip and adv_cold_start are kept. Most of it would be false for a 150-persona catalog.
- Grepping harness.py (d9f34835, head) for 'notes' gives 0 hits. The harness reads only personas, rounds_per_persona, collapse_share_threshold and query_seed_offsets.
- A code search across mvp/ finds 'notes' only in poller/links.py, handoff/package.py, license_gate.py and a poller test, none of them in u2b2.
- The builder disclosed the drop under "Differences from item 2 to name".

The wording "other" is still ambiguous. Carry-forward: Plan Auditor or Lingxi should log a NOTE on main that the item 2 list is exhaustive, so `notes` is dropped by design.

## Leanness: PASS, with 4 small nits

The script is 223 lines; the logic is about 120. My independent version of the same logic is about 50 lines. Nothing found is speculative or unused, apart from these nits:
1. `check_mix_counts` (L215-221) repeats the counting in `check_mix`.
2. E is asserted twice (main L146 and generate L66).
3. `validate(catalog…)` is called twice for the T2 PASS case (L177-178).
4. E is checked with `assert`, so `python -O` would skip it, and both outputs are written before the `sys.exit(1)` on a toy mismatch.

None changes the output. Do not regenerate for these: the freeze rule makes any change a FAIL.

## Carry-forwards

1. **No packet.** Gen v4.1 needs a `**Files (write only these):**` line in the brief, and RULINGS_12 has none; the write list lives in the launch prompt L32-38. Smallest fix, tooling only and not the PR: a gen v4.2 or units-entry option that reads the write list from the prompt file already pinned in the entry (b6dfd89e, `## Write list` section). The alternative is a one-line RULINGS addendum, which would change c9362168 and is worse.
2. **Freeze.** Log on main before step 2: gen_personas.py 6bf4194b… (blob bc3c6024), B2R_PERSONAS.json 7ef352fb… (blob 0cccc676), SELFTEST.txt 104a49e1… (blob 2ff5e2f2). After that there is no regeneration.
3. **Blob table.** The receipt should record the corrected blobs (PR body rows 1 and 3 are swapped).
4. **notes.** Log the NOTE described in the ruling above.
5. **Step 2.** The harness loads the catalog from a hard-wired PERSONAS_PATH, and assert_locked_fixtures pins 451598de. Step 2 must load B2R_PERSONAS.json without editing locked fixtures; it is out of scope here.

## Smallest fix for any FAIL

None needed; there are 0 FAILs.

## Proposed receipt line (for Lingxi or Plan Auditor to log; Verdict does not write receipts.log)

```
2026-10-26 11:53 AM ET | END-CHECK | B2r-gen | PR #39 head 41c64393 base b6adf920 | PASS 16/16 (freeze open) | scope 3 added +240/-0 = write list, receipts untouched, inputs 451598de/2d1e802a unchanged | repro py3.12.15 x2 separate procs + py3.13.5 + independent reimpl: B2R_PERSONAS.json 7ef352fb (blob 0cccc676), SELFTEST.txt 104a49e1 (blob 2ff5e2f2) byte-identical; gen_personas.py 6bf4194b (blob bc3c6024) | builder blob table swaps py/SELFTEST blobs (sha256 all correct) | E 83/72/50/72/50, 150 = 60/30/30/30, 0 redraws, entries 1-5 canonical-identical, Q6 copied list empty | notes dropped: item 2 list read as exhaustive, harness never reads notes, NOTE to log | no packet: gen v4.1 exit 2, RULINGS_12 lacks Files line | ~6 agent-min | by=Verdict
```

## Verdict agent-minutes

About 6 agent-min (11:47 to ~11:53 AM ET), plus earlier fetch time in this same window.
