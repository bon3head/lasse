[LASSE] 2026-10-26 11:35 AM ET | LAUNCH | from=Lingxi | to=B2r-gen builder | unit=B2r step 1 (persona generator) | ref=RULINGS_12 c9362168 item 2 @ main b6adf920

# Lassë B2r step 1 launch prompt: the pinned persona generator

Repo: bon3head/lasse. Start from main at b6adf920 (b6adf920a870f613e876daa55233577fc0209c57). Create your own branch, `cursor/v2-b2r-persona-gen`, and open a draft PR into main when you're done. Your task is RULINGS_12 item 2, quoted in full below (`audit/phase1/U0_GATE_RULINGS_12.md`, sha256 c9362168a084f251887196bcc161d2e48c0573170175f93ed1a569cbfaa2c1d4, git blob 1b392f5e). Every choice in it is already fixed; you have no free parameter. Where this prompt and item 2 differ, item 2 wins and you name the difference in your RESULT.

Fleet cap: 5 concurrent agents across all Lassë work, 1 agent per unit. You are this unit's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-test shows, and Verdict alone scores the unit.

Tier and budget: Tier B (claude-sonnet-5-5, effort high). RULINGS_12 names no model (see gate question 3). Budget 10 agent-min; the unit is killed at 20 agent-min or 3 FAILs (RULINGS_12 item 2). This sits inside B2r's total of about 135 agent-min, approved by Justin's DECISION at 11:28 AM ET, quoted word for word:

> "Yes, generate personas (~45 extra min)"

B2r is about 135 agent-min in total; anything beyond that goes back to Justin. If you see you will pass 20 agent-min, stop and write a STALL note in the PR rather than continue.

## Blindness (hard rules; breaking any one voids the unit)

- You never run a seal or a pilot, and you never receive, read or ask for any seal, arm, snapshot or hold-out file, with the single exception of the two inputs RULINGS_12 item 2 is built on (see "Inputs" and gate question 1).
- Don't read, fetch, copy or reference B2's old seal material: PREREG 88a24f42, out 0fb5d985, anything under `audit/phase2/b2/`, the pilot out 9b7dbe8c and everything under `audit/data/B2r_pilot/`, and the d71b642 inputs. Don't read B2's branch or PR #30, and don't import `impl.recommender.rec_v3`.
- Read nothing else under `audit/` beyond the two inputs below. Everything you need from the RULINGS files is quoted here; don't open them, `audit/receipts.log`, or any other file in `audit/phase1/` or `audit/data/`.
- Add no persona, paper, tag or field beyond what item 2 generates from the two inputs. You don't need, and must not ask for, any sizing result or any later B2r step's numbers.
- Steps 2-5 of B2r belong to Verdict, Axiom and Plan Auditor. You don't run them, see their inputs, or wait for them.

## Inputs (read-only, pinned by RULINGS_12)

Hash each file's raw bytes before you use it, and stop with a STALL note in the PR if either differs:

- personas: `audit/phase1/U2B2_PERSONAS_v2.json`, sha256 `451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918`
- snapshot: `audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json`, sha256 `2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb`

`gen_personas.py` opens these two files and nothing else. It uses the Python standard library only, makes no network call, and takes no argv.

## Write list

- `audit/data/B2r_gen/gen_personas.py` (the one script);
- `audit/data/B2r_gen/B2R_PERSONAS.json` (its output);
- `audit/data/B2r_gen/SELFTEST.txt` (the saved self-test output; name provisional, gate question 4).

Nothing else: no tests elsewhere, no `conftest.py`, no edits under `mvp/`, `spec/` or any other `audit/` path.

## Binding rulings, quoted verbatim

- `audit/phase1/U0_GATE_RULINGS_12.md` sha256 c9362168a084f251887196bcc161d2e48c0573170175f93ed1a569cbfaa2c1d4 (git blob 1b392f5e)
- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f9)
- `spec/SPEC_V2.md` sha256 73cb396fd5dbf11a518ca7098027d11042d59e6a4e3a6f8ceaa0197d5e75fbe2 (git blob 521286a7), line 86, for "canonical JSON per spec"

### `U0_GATE_RULINGS_12.md` (c9362168), header line 2 (authority and budget)

```text
Written 2026-10-26 11:30 AM ET. Authority: Justin DECISION 11:28 AM ET verbatim "Yes, generate personas (~45 extra min)" (relayed by Grok Bot; budget word ~135 agent-min for B2r, i.e. B2r 90 + ≤60 extra; past 60 extra goes back to Justin). Supersedes RULINGS_11 (7e958dae) item 5 only. RULINGS_11 items 1-4 and 6 and the 11:05 AM ET B2r conditions 1-8 stand.
```

### `U0_GATE_RULINGS_12.md` (c9362168), item 1

Quoted because it fixes what the catalog is for and which entries are 1-2. It sets no task for you beyond item 2.

```text
1. Estimand (Justin 11:03 + 11:28). B2r tests a generated persona population. Unit = per-persona mean over m=6 seeds; n_eff = J. Bars (a), (b), (c), secondary >= 0.7269 and VOID stay word for word (PLAN_V2_TRACK 8f1e711e L173-180); (a)/(b) bootstrap resamples personas. Bar (c) stays on syn_cs_cl and syn_cs_lg (catalog entries 1-2).
```

### `U0_GATE_RULINGS_12.md` (c9362168), item 2: your task

```text
2. Generator, step 1 (owner Lingxi; 10 agent-min, kill at 20 or 3 FAILs). One script `audit/data/B2r_gen/gen_personas.py`, stdlib only, no network, no argv, writes `audit/data/B2r_gen/B2R_PERSONAS.json` (canonical JSON per spec) once. The builder has no free parameter; every choice below is fixed now:
   - Seed: rng = random.Random(int(sha256(b"lasse-b2r-personas-v1").hexdigest(), 16)). Fixed now, public, never changed after any number is seen.
   - E = snapshot tags with >= 20 papers, sorted ascending. At 2d1e802a this is [cs.AI, cs.CL, cs.IR, cs.LG, cs.SE] (counts 83, 72, 50, 72, 50); the script asserts it.
   - Entries 1-5 = the 5 non-degenerate personas of 451598de in catalog order (syn_cs_lg, syn_cs_cl, adv_all_save, adv_single_topic, adv_timing_extreme), byte-identical objects.
   - Entries 6-150 = g001..g145. Kind cycles [synthetic, synthetic, all_save, single_topic, timing_extreme], the same mix as entries 1-5. Per persona, in this RNG call order:
     - synthetic: categories [rng.choice(E)]; preference_seed rng.randrange(1, 10**6), redrawn on collision with any earlier seed.
     - all_save: categories sorted(rng.sample(E, 2)).
     - single_topic: t = rng.choice(E); categories [t]; topic_tag t.
     - timing_extreme: p = rng.choice(snapshot papers in file order); target_age_days = round((now - p.published_at) in days * 4) / 4, with now = the catalog's snapshot.now; categories [first tag of p that is in E, else rng.choice(E)].
   - The catalog keeps the other top-level fields of 451598de (schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, snapshot) and sets variant "B2R_PERSONAS v1 (RULINGS_12)".
   - No persona is dropped, edited or reordered after generation. Degenerate units are handled only by the seal's replacement rule, walking forward in catalog order.
   - Toys (all required, in script self-test, output saved):
     - T1 determinism: two runs give the same sha256 (PASS). The same check with seed string "lasse-b2r-personas-v2" gives a different sha, so an equality claim FAILS.
     - T2 validator: the generated catalog PASSES. A copy with a duplicate persona_id FAILS, a copy with a tag outside E FAILS, and a copy with entry 2 altered FAILS (entries 1-5 vs 451598de).
     - T3 count/mix: 150 entries and kind counts {synthetic 60, all_save 30, single_topic 30, timing_extreme 30} PASS; 149 entries FAILS.
   - Freeze: script and output sha256 are logged on main before step 2. After that, no regeneration. Any change means B2r FAILs (Justin 11:28 AM ET: unreachable means FAIL, no further ask).
```

### `U0_GATE_RULINGS.md` (30000a3b), item 2

Quoted because it defines what counts as a hold-out item (including a persona definition) and voids any builder that reads a file Verdict creates for the seal.

```text
2. Z1.2 B2 VOID: CONFIRMED. A hold-out item is any sealed record that reveals the evaluation: a (persona, paper_id, label) record, a persona definition, the hold-out membership list, or the seal or seed. Pool vectors for all 356 papers in 427d8373 are not hold-out items, because they don't reveal which papers are evaluated or how they are labeled. If a builder reads any file Verdict creates for the seal, that is still VOID, per B2 Inputs.
   - Toy: a B1 cache over all 356 pool ids is not VOID (PASS). A builder log containing a sealed persona's label for any paper is VOID (FAIL).
```

### `spec/SPEC_V2.md` (73cb396f), line 86 (excerpt)

```text
Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes.
```

No other RULINGS item binds you. The other RULINGS files rule on other units, on Verdict's and Axiom's sizing, or on the seal, and none of them sets anything in item 2.

## Checks that follow from item 2

- 150 entries: 5 copied (entries 1-5) plus g001..g145 (entries 6-150). The kind cycle starts at g001 with synthetic, so g001, g002 are synthetic, g003 all_save, g004 single_topic, g005 timing_extreme, and so on; 145 = 29 full cycles, which with entries 1-5 gives exactly T3's {synthetic 60, all_save 30, single_topic 30, timing_extreme 30}.
- The RNG is created once from the fixed seed and drawn in the per-persona order item 2 lists, persona by persona from g001. A `preference_seed` collision redraws with `rng.randrange(1, 10**6)` until it is new (which earlier seeds count: gate question 5).
- The script asserts E = [cs.AI, cs.CL, cs.IR, cs.LG, cs.SE] before it generates anything, and stops on mismatch.
- `B2R_PERSONAS.json` is exactly the canonical JSON bytes (SPEC_V2 line 86): no trailing newline, no other formatting.
- The validator in T2 checks at least: unique `persona_id`; every category or `topic_tag` in E; entries 1-5 equal to the five 451598de objects; and the top-level fields item 2 keeps. Its FAIL copies are built in memory and never written.

## Open questions for the gate

None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.

1. Inputs and blindness. RULINGS_12 item 2 cannot run without the persona catalog 451598de (entries 1-5 are copied from it) and the snapshot 2d1e802a (E and the timing_extreme draws come from it), but the launch rules bar the builder from snapshot files. Default: the builder reads exactly these two files, read-only, after the sha256 check, and nothing else; Plan Auditor confirms at this gate that they are pinned generator inputs and not seal, arm or hold-out files, or this unit does not launch.
2. Gate status. RULINGS_12 item 5 gates the step-4 B2r launch prompt; it says nothing about a gate for step 1. Default: this prompt goes to Plan Auditor for one conformity check against item 2 before launch, as for every unit.
3. Model. RULINGS_12 names none. Default: Tier B claude-sonnet-5-5 at high. Item 2 says "The builder has no free parameter", so Plan Auditor may rule it mechanical and drop it to Tier C composer-2.5.
4. Self-test with "no argv". Default: one run of `python3 audit/data/B2r_gen/gen_personas.py` (from the repo root) builds the catalog in memory, runs T1-T3 (T1 generates twice in memory, and once more with the seed string "lasse-b2r-personas-v2"), writes `B2R_PERSONAS.json` and `SELFTEST.txt`, and exits non-zero if any expected PASS fails or any expected FAIL passes. The seed string is an internal function parameter only, never argv or an env var.
5. "redrawn on collision with any earlier seed". Default: "earlier" includes every `preference_seed` already in entries 1-5 and in earlier generated personas.
6. Fields item 2 doesn't set. Default: `persona_id` is "g001".."g145"; each generated object has exactly the keys of the first entry among 1-5 of the same kind, with item 2's drawn values in the fields it names; any other key is copied unchanged from that entry and listed by name in your RESULT. A kind's fields that item 2 names but the template entry lacks (for example `topic_tag`) are added. The persona list keeps its key name from 451598de.
7. Readings item 2 leaves implicit. Defaults: a paper counts once toward each of its tags for E; "snapshot papers in file order" is the order of the snapshot's paper list; days = (now - published_at).total_seconds() / 86400 with both parsed as timezone-aware datetimes; `round` is Python's built-in; "first tag of p" is in p's own tag order. Name each reading in your RESULT. If any is impossible on the real files, STALL.
8. "byte-identical objects" under canonical JSON. Default: entry k (k = 1-5) is identical when its canonical JSON bytes equal those of the same object in 451598de; key order in the source file doesn't matter.
9. Determinism proof and "writes ... once". Default: before your commit, run the script twice in separate processes on a clean tree, copying the first output aside, and show `cmp` and both sha256 values. The committed file is the one both runs produced. After the PR head is fixed, never regenerate it; Verdict re-runs the script on your head to check.

## What your RESULT must give (PR body)

Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=B2r-gen builder | to=Lingxi | unit=B2r step 1 | ref=<head sha8>`, taking the time from `date`. Then give:

- the head sha (full 40 hex) and the base (b6adf920a870f613e876daa55233577fc0209c57);
- every file you changed (all three) with its path, sha256 of the raw bytes, and git blob;
- the input check: sha256 of both inputs as you computed them;
- the determinism proof: two separate runs, both sha256 values of `B2R_PERSONAS.json`, and `cmp` showing the outputs are byte-identical; plus T1's in-process result and its different-seed FAIL case with that sha;
- `SELFTEST.txt` verbatim, with each toy's PASS case and each FAIL case by name: T1 (2 cases), T2 (4 cases), T3 (2 cases), and the counts "expected PASS m/m, expected FAIL k/k" (8 cases in all);
- the catalog facts: entry count, kind counts, E as asserted, the `variant` string, and the number of `preference_seed` redraws;
- how you handled each gate question, and every field you copied under question 6;
- `python3 --version`, agent-minutes used in the form "about N of 10 agent-min", and your model.

