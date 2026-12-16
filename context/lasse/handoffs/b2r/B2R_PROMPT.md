[LASSE] 2026-10-26 12:59 PM ET | LAUNCH | from=Lingxi | to=B2r builder | unit=B2r | ref=brief d33becc6 @ main e31d1470

# Lassë V2 unit B2r launch prompt (fresh run of B2 rec-v3; build head only)

Repo: bon3head/lasse. Start from main at e31d1470 (e31d14700ab8ce40b5cdf38d888accc33ddab6c7). Create your own branch, `cursor/v2-b2r`, and open a draft PR into main when you are done. Your unit is B2r: the fresh run of B2 (rec-v3 ranker) that Justin ordered at 11:03 AM ET today ("Fresh run, new seal; Axiom sizes it"). Your only job is to produce a clean, Plan-Auditor-gated build head that carries B2's finished code byte-identical. You write no new recommender logic. The brief at the end of this prompt is spec/briefs/B2.md (sha256 d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a, git blob 0c4f76e3736797951d9c37b434c2b51395c78262). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it does not. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root.

## Hard blindness (read first; it overrides everything below, including the brief)

- You never run the seal, the sealed run, any pilot or re-pilot, or any hold-out scoring. Verdict does that. You never score a bar, primary or secondary.
- You never receive, open, fetch, list, grep or reference any seal, arm, snapshot, prereg, salt, seed-list, persona, label or hold-out file, and no such file is attached to this prompt.
- You must not open anything under `audit/data/B2r_seal/` at all, and nothing under `audit/data/B2r_*` (for example `audit/data/B2r_pilot/*`, `audit/data/B2r_gen/*`).
- B2 seal material is forbidden: PREREG 88a24f42, out 0fb5d985, `audit/phase2/b2/*`, `audit/data/B2r_pilot/*`, and the d71b642 inputs. Never read them, fetch them or point any tool at them.
- Do not open anything under `audit/` except the three audit paths in your write list (see below), and then only through `git checkout`/`git show` of commit d17082f3 and the self-check command. In particular, do not open `audit/receipts.log`, any `audit/phase1/` file (rulings, personas, specs), any `pool.json`, or the B1 cache files beyond what the code itself loads in tests. Everything you need from the rulings is quoted below.
- No category-fill file and no outside category data (RULINGS_18 item 3). Do not create, copy, download or use any category-fill file, paper-metadata file or category data from outside the repo's snapshot path that the seal reads. Your tests use only the synthetic fixtures already in `test_rec_v3.py`. If you think a fill is needed, STALL: do not write one.
- Do not run the embeddings build CLI (`python -m impl.recommender.embeddings ...`), do not rebuild the B1 cache, and do not download model weights.
- Verdict scans your build head tree, your PR diff, every cache directory your build wrote or read, your logs and artifacts, and `self_check.json` for the seal's secret terms at CONFIRM. 0 hits is required; 1 or more VOIDs the run. Paper-id hits in files you write are recorded as a diagnostic count only and are never a VOID (RULINGS_18 item 2, RULINGS_19 item 4, RULINGS_20 items 2-3). You cannot run this scan, since you never hold the terms; keep your head to the eight files below and nothing else.
- Reading any of the above is VOID (U0_GATE_RULINGS item 2 and the brief's Inputs line, quoted below). If a tool, test or file ever shows you hold-out material, stop at once and STALL with what happened; do not copy it anywhere.

## Fleet cap and process

Fleet cap: at most 5 concurrent builder agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are B2r's only agent and you must not spawn any agents. You are not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. Use normal commits only: no force-push, no amending a pushed commit, no history rewrite. Don't grade yourself. Report what the self-tests show; Verdict alone scores the bars.

## Tier, budget and kill (condition 6)

- Tier A, model claude-opus-5-5, effort high (brief L34 "A (Opus 5.5 or GPT-5.6 Sol, high effort)"; B2 launched on the same model at 4:25 PM ET Oct 25).
- Budget: 90 agent-min, the B2 line (PLAN_V2_TRACK L169 "B2 rec-v3 ranker (90 agent-min)"; brief L35), as "B2r 90" in RULINGS_12's header, quoted below. The work is a byte-identical carry plus tests, so it should take a small part of that.
- Where the B2r minutes come from: Justin's DECISION at 11:28 AM ET put B2r at about 135 agent-min, the B2 line's 90 plus at most 60 extra for generation, pilots and the seal; past 60 extra goes back to Justin (RULINGS_12 header). Extra logged on main so far: the sizing pilot about 4 agent-min, the generator about 3 agent-min, its CONFIRM about 6 agent-min, a re-pilot about 3.5 compute-min, and a seal projection of about 33 agent-min (RULINGS_16 item 1). Pilot minutes count against the approved 1080 (RULINGS_11 item 6, quoted below). A fleet running total against 1080 is not logged on main at e31d1470; Grok Bot keeps the running B2r extra. If the total goes over, it goes to Justin. None of this is yours to log.
- Budget 90 agent-min; kill at 3 FAILs or 180 agent-min, starting at 1 of 3. Any spend past 90 agent-min is an ASK-JUSTIN (through Grok Bot) before you continue; Justin's 11:28 AM budget word for B2r is about 135 including the persona path already spent.
- Kill: at 3 FAILs or 2x budget (180 agent-min), with no counter reset (PLAN_V2_TRACK L81, quoted below). B2 has 1 FAIL on record (Verdict's B2 seal at 10:35 PM ET Oct 25, receipts.log line 373). With no reset, B2r starts at 1 of 3. Pilots and re-pilots never count. A STOP or ASK-JUSTIN is not a FAIL (RULINGS_17 item 6).

## Write list (only these 8 files)

The brief's line is `**Files (write only these):** `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json``. B2 also carried five B1 files under the 4:24 PM ET Oct 25 grants "(a) carry-forward allowance in prompt granted; (b) pyproject markers-only granted". B2r carries the same 8 files. The five extra files are allowed only if Plan Auditor puts the allowance phrase in the GATE-PASS line (gate question Q2). Every file must end byte-identical to PR #30 head d17082f3, except `self_check.json`, which you regenerate:

| path | sha256 at d17082f3 | git blob | why |
|---|---|---|---|
| `mvp/meta-ai-v0/impl/recommender/rec_v3.py` | f8506d3888dcb01a0581cc6384ee69d7758d8e0f6f57c4feb9207ab66cf15aec | 40b83831 | brief |
| `mvp/meta-ai-v0/impl/recommender/tests/test_rec_v3.py` | 72c6031027ecb79539e1a85c052ba56f96d7f4680cadc8f852140cf237175379 | 4bd713b7 | brief |
| `audit/data/B2/self_check.json` | c6d7556b3833d0b208d78b12f93e65bda4502aa628efbb9387f538a46615d882 | 0fc20c76 | brief; regenerated by you (step 6) |
| `mvp/meta-ai-v0/impl/recommender/embeddings.py` | 33a3ed4cfc17f42028563c48a371a1fc9f1a703ace38066a80b2256ce9e7c95d | 9061d0b5 | B1 carry-forward |
| `mvp/meta-ai-v0/impl/recommender/tests/test_embeddings.py` | 78e1ed3f8a3827b93c44c5d26144c981499b7a3348455c05424f2e4570fb20b3 | 1a36c895 | B1 carry-forward (importorskip inside the test body, RULINGS_7 item 4) |
| `mvp/meta-ai-v0/impl/recommender/requirements-v2.txt` | fd89324fdd455f0c3157d6d192c350643f416da46ab8200c30bd122d5175365c | fff1ed6c | B1 carry-forward |
| `mvp/meta-ai-v0/pyproject.toml` | e88948ae306f1feaee82e27ee9ad7def9eac36410f4283bb623502dc41ba3483 | 05c1b17c | markers line only (`slow`, RULINGS_7 item 4) |
| `audit/data/B1/index.json` | b3aae6ee8a9f059b8674d47e75a50bdd554b996650b46ac3efde867b8c750145 | 5d52e161 | B1 carry-forward |

Any other changed path, or any code change to these files, is a STALL, not a fix. No category-fill path is added: the list of added category-fill paths is empty (condition 4, RULINGS_18 item 3).

## Steps

1. Check the brief hash and the base. `git fetch origin d17082f3f70b7f57a9cf2f3d80d88fa8e601dc98` (PR #30 head). Do not check out the PR #30 branch as a whole and do not read its other history.
2. Record your environment: `python3 --version` and the full `python3 -m pip freeze`, plus every package you install yourself (name, version, command). Install only what the recommender tests import (numpy, scikit-learn, jsonschema, pytest). Do not install torch, transformers or adapters, and do not add a dependency anywhere.
3. On the untouched base, from `mvp/meta-ai-v0/`, run `python3 -m pytest impl/recommender -W error -q` and `python3 -m pytest impl/backend -q` and keep both summary lines.
4. `git checkout d17082f3f70b7f57a9cf2f3d80d88fa8e601dc98 -- <the 8 paths above>`. Then check that each of the 8 files hashes (sha256 of the raw bytes) to the table value, and that `git diff d17082f3f70b7f57a9cf2f3d80d88fa8e601dc98 -- <the 8 paths>` is empty. A mismatch is a STALL.
5. Check the API (RULINGS_17 item 4): `python3 -c "import inspect; from impl.recommender.rec_v3 import RecV3; print(list(inspect.signature(RecV3.__init__).parameters)); print(list(inspect.signature(RecV3.fit).parameters))"` must print exactly `['self', 'embeddings', 'seed', 'categories', 'texts']` and `['self', 'profile', 'swipe_events', 'extra', 'store']`. Anything else is a STOP: report it, do not adapt.
6. From `mvp/meta-ai-v0/`, run `python3 -m pytest impl/recommender -W error -q` and `python3 -m pytest impl/backend -q`, then `python3 -m impl.recommender.tests.test_rec_v3 --self-check ../../audit/data/B2/self_check.json`. Report the new sha256 of `self_check.json` and whether it equals c6d7556b; if it differs, give the unified diff and its cause (for example, torch absent).
7. Commit once ("B2r: carry PR #30 head d17082f3 byte-identical; regenerate self_check"), push `cursor/v2-b2r`, open a draft PR into main, and stop. `git diff --name-only e31d1470..HEAD` must list only the 8 paths. Then post your RESULT and do nothing else.

## The 11:05 AM ET conditions 1-8 (source: RULINGS_17 item 1, quoted below)

1. Sizing, word for word, from Axiom (message time 12:15 PM ET, receipts.log line 443; the official J* is Axiom-2, 12:14 PM ET, RULINGS_16 header and item 1). The line, with one value withheld:

```text
2026-10-26 12:15 PM ET | METRIC-OK | B2r | ref 8f24f1cb | J*=43 at m=6, unit=per-persona mean, cd5ad037 (σ_P [value withheld under hard blindness; see gate question Q4], ρ 0.40909); R15 267ec9a3 cond-1 extension re-confirmed (seat first 6 usable seeds in list order, else skip; counts in 20% guard); R16 e035aaeb consistent; 5(iii) measured ~3.5 compute-min (Verdict-3), no ASK-JUSTIN; supersedes Axiom-3, Axiom-5 | by=Axiom
```

   For B2r, condition 1 reads as J* = 43 against n_eff = J at m = 6, with the per-persona mean as the unit, and the rho quoted is the re-pilot's 0.409 (RULINGS_17 item 1). The governing rule is J* = ceil((2.4866 * sigma_P / 0.05)^2) at m = 6 (RULINGS_14 item 2). Toy that can PASS and FAIL (RULINGS_17 item 3): n_eff 43 with J*_post 46 logs J*_post and goes on to the bars (PASS); n_eff 42 FAILS by RULINGS_14 item 5(ii). None of this is computed or checked by you.
2. Fresh hold-out: Verdict seals a fresh hold-out with a new private seed and a fresh seed list that is never shown to you (RULINGS_12 item 5). The new seal reuses none of the burned seal's salt or seeds (RULINGS_18 item 1). You never use or refer to PREREG 88a24f42 or out 0fb5d985, nor any persona, paper or label from that seal.
3. What the builder saw: in B2's FAIL-redo, the builder "saw key name excluded_persona_seeds in pool.json, not contents" (receipts.log line 375, quoted here in full):

```text
2026-10-25 10:49 PM ET | RESULT | B2 FAIL-redo | PR#30 head d17082f3 | rec_v3.py f8506d38, test_rec_v3.py 72c60310, audit/data/B2/self_check.json c6d7556b | self-reported 219 pass/2 skip (no torch), 220/1 (torch), -W error | zero-seed centroid fallback + title/abstract interest match, 7 new tests | no scoring, seal 88a24f42 untouched | builder saw key name excluded_persona_seeds in pool.json, not contents | ~38/90 agent-min | by=Lingxi
```

   A key name from the old pool file names no member, seed or label of the new hold-out: the new seed list is fresh and private (RULINGS_12 item 5), and the new seal shares no salt or seed with the old one (RULINGS_18 item 1, as amended by RULINGS_19). You receive nothing from the new seal. You must not open any `pool.json` or any path under `audit/data/B2r_seal/`. Verdict confirms this at the seal and scans your head at CONFIRM, or the run is VOID (RULINGS_18 item 2, RULINGS_19 item 4, RULINGS_20 item 2).
4. Pool category fill: none. The added-path list is empty. The redo fixed missing categories through `texts=` inside rec_v3.py, and the seal builds categories and texts from its own snapshot, sha 2d1e802a, which is the condition-4 sha (RULINGS_18 item 3). You must not open that snapshot. Writing any category or paper-metadata data STOPs the run before scoring.
5. The bars, word for word: PLAN_V2_TRACK L169-185, quoted below, with the RULINGS_19 markings.
6. Budget: see "Tier, budget and kill" above.
7. Carry-forwards from the 35fda24e redo: the cs_lg empty-seed fix (zero-seed centroid fallback plus title/abstract interest match) and the self_check skip-count fix are in `rec_v3.py` sha256 f8506d3888dcb01a0581cc6384ee69d7758d8e0f6f57c4feb9207ab66cf15aec (blob 40b83831) and `test_rec_v3.py` sha256 72c6031027ecb79539e1a85c052ba56f96d7f4680cadc8f852140cf237175379 (blob 4bd713b7, the `test_fix1_*` tests), with `self_check.json` sha256 c6d7556b3833d0b208d78b12f93e65bda4502aa628efbb9387f538a46615d882 (blob 0fc20c76) at d17082f3. You carry them byte-identical (step 4).
8. The RULINGS grep for B2, rec_v3, seal, rho_hat and n_u: see "Condition 8 grep" below.

## Secondary bar: who runs it and where it is logged (RULINGS_17 item 6, RULINGS_19 item 5)

Secondary bar (>= 0.7269): owner = Verdict, scored on sealed lasse-v1 94fb621c, logged in Verdict's CONFIRM receipt line (precedent receipts L198, L213, L217). If Verdict says it is barred from 94fb621c, it must cite the rule, and that becomes ASK-JUSTIN; the bar is not dropped. You (the builder) never touch 94fb621c.

Source: Plan Auditor GATE-REVISE at 12:58 PM ET (context for RULINGS_17 item 6 and RULINGS_19 item 5). You run no part of it.

## Binding rulings, RULINGS_12 through RULINGS_20

These are quoted word for word, line by line, except the lines marked withheld. A line is withheld only under the hard blindness above: it carries persona, seal-design, snapshot, salt or seed material, a sigma_P value, or a path no ruling makes builder-visible. Each withheld line gives its reason. Where an item only binds Verdict, Axiom or Justin, it is still quoted when safe and marked as context.

### RULINGS_12: `audit/phase1/U0_GATE_RULINGS_12.md` (sha256 c9362168a084f251887196bcc161d2e48c0573170175f93ed1a569cbfaa2c1d4, git blob 1b392f5e386ef3e1fcaa6f56545c8602ac735cef)

Binds: item 1: B2r estimand and bars (Verdict scores; you build). item 5: the fresh seed list is never shown to you.

Lines 1-2, word for word:

```text
# U0 GATE RULINGS 12 — B2r persona generator, re-pilot, re-size (Plan Auditor)
Written 2026-10-26 11:30 AM ET. Authority: Justin DECISION 11:28 AM ET verbatim "Yes, generate personas (~45 extra min)" (relayed by Grok Bot; budget word ~135 agent-min for B2r, i.e. B2r 90 + ≤60 extra; past 60 extra goes back to Justin). Supersedes RULINGS_11 (7e958dae) item 5 only. RULINGS_11 items 1-4 and 6 and the 11:05 AM ET B2r conditions 1-8 stand.
```

- Withheld, line 3: pins the persona catalog and snapshot files; hold-out inputs (HARD BLINDNESS: no snapshot or persona file).

Lines 4-6, word for word:

```text

1. Estimand (Justin 11:03 + 11:28). B2r tests a generated persona population. Unit = per-persona mean over m=6 seeds; n_eff = J. Bars (a), (b), (c), secondary >= 0.7269 and VOID stay word for word (PLAN_V2_TRACK 8f1e711e L173-180); (a)/(b) bootstrap resamples personas. Bar (c) stays on syn_cs_cl and syn_cs_lg (catalog entries 1-2).

```

- Withheld, lines 7-22: item 2 (generator recipe and seed string): persona definitions are hold-out items under U0_GATE_RULINGS item 2; seal-internal; binds Lingxi's finished generator step only.

Lines 23-23, word for word:

```text

```

- Withheld, line 24: item 3 (re-pilot): binds Verdict only; it names the burned B2 seal's seeds and random arm (B2 seal material).

Lines 25-25, word for word:

```text

```

- Withheld, lines 26-29: item 4 (re-size): binds Axiom and Grok Bot; its toy sigma_P equals a measured pilot value, and no ruling gives sigma_P to the builder; its outcome rule is restated in RULINGS_14 item 5, quoted.

Lines 30-31, word for word:

```text

5. Gate, step 4. I gate the B2r launch prompt once, under the 11:05 AM ET conditions plus items 1-4 here. Seal (step 5, Verdict): a fresh seed list, never shown to the builder; the first J* non-degenerate catalog personas; m=6.
```

### RULINGS_13: `audit/phase1/U0_GATE_RULINGS_13.md` (sha256 d5f600abd1ba90180f606d55f593c00e9ee14ecc31740ac88b503d9c340d6a48, git blob 622675406e01b5175d1017dc120c7371cb2c2118)

Binds: items 1-3, 5, 6: Verdict's pilot and seal walk (context; no action for you).

Lines 1-1, word for word:

```text
# U0 GATE RULINGS 13 — B2r persona-level degeneracy (Plan Auditor)
```

- Withheld, line 2: header: names a catalog entry's kind and its usable-seed count from a pilot run (persona-level hold-out information); binds Verdict.

Lines 3-6, word for word:

```text

1. Reading. RULINGS_12 item 2 (last bullet) and item 5 already make degeneracy a forward walk in catalog order ("first J* non-degenerate catalog personas"). Item 3's "J = catalog entries 1-30" conflicted with that and is corrected: J = the first 30 non-degenerate catalog personas.
2. Rule. A persona counts as degenerate when every seed in the pre-registered list is degenerate. It is skipped, and the walk goes on to the next catalog entry. It stays in the catalog, is never edited, and is counted in the output as excluded, with a count per kind (no names or ids). The seed-level replacement rule inside a persona is unchanged.
3. Guard against generator failure. STOP, with no sigma_P, if degenerate personas exceed 20% of the personas examined, or if the walk passes entry 150. Toy: 1 degenerate in 31 examined (3.2%) continues, and J=30 is filled (PASS); 8 in 38 examined (21.1%) STOPs (FAIL). The pooled unit-level 40% rule applies only to units of included personas.
```

- Withheld, line 7: item 4: states how hold-out membership is built; seal-internal.

Lines 8-9, word for word:

```text
5. Re-run. The STOP fired before any statistic was computed, so no number has been seen. Verdict writes and hashes a new prereg that names this rule, with the same script method as the 11:55 AM ET pin, and runs it once. The minutes count toward B2r's 60 extra.
6. Seal. Verdict's seal applies item 2 with the fresh salt and seed list. Whether entries 31-150 share the problem cannot be known before that salt exists, and the item 3 guard covers it. Axiom's J* counts only non-degenerate personas.
```

### RULINGS_14: `audit/phase1/U0_GATE_RULINGS_14.md` (sha256 255859743940c54750c8d395949a0d7eba4d219e296bc7f570b9b34444a7b795, git blob 2a5e029c55ca052c4e9f4dbe0aa1b64a21e53e34)

Binds: items 2 and 5: sizing and the CLOSED FAIL / ASK-JUSTIN outcomes that end B2r; items 1, 3, 4, 6: Axiom, Verdict and gate order (context).

Lines 1-19, word for word:

```text
# U0 GATE RULINGS 14 — B2r conflict reconciliation (Plan Auditor)
Written 2026-10-26 12:07 PM ET at main 1c6548c, under MSG_PROTOCOL v1.1 (14cb66fe) section 5, on Justin's order at 12:05 PM ET ("Fix the fucking conflicts ..."). Log-only. No bar, budget or iteration count changes. Every item below resolves a contradiction that earlier rulings left unlisted.

Amends: RULINGS_11 (7e958dae) items 1, 4 and 5; RULINGS_12 (c9362168) items 1, 3, 4 and 5; RULINGS_13 (d5f600ab) header and items 3 and 6; Plan Auditor RULING receipt 11:55 AM ET ("J=entries 1-30"); PLAN_V2_TRACK 8f1e711e L173, the clause "n_u sized with sigma_h 0.0896", for B2r only; U2B2_DQ_SPEC_v2 item 3 ("n_u = 26 or more ... 5 personas and at least 6 seeds"), for B2r only; RULINGS_4 (7cf4bbc5) item 4 and RULINGS_7 (6d0d0fb1) item 3, for B2r only.
Checked against: U0_GATE_RULINGS 30000a3b, _2 af71deb6, _4 7cf4bbc5, _5 9efeae87, _7 6d0d0fb1, _8 9f09a059, _9 fe71d9de, _10 8b5f72c2, _11 7e958dae, _12 c9362168, _13 d5f600ab (_3 3960ac3f and _6 02c45765 have no B2 items); B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4.

1. Scope of RULINGS_11. RULINGS_11 items 1 and 4 ("no n_u or m is issued", "fits 5 personas") apply only to catalog 451598de. RULINGS_12's header said items 1-4 "stand" without this limit, and that was a conflict. For catalog 7ef352fb, m = 6 and J = J* are issued by items 2-5 below. RULINGS_11 item 5 stays superseded, as RULINGS_12 said.
2. Sizing replaces the old n_u rule for B2r. The bars (a), (b) and (c), the secondary bar of at least 0.7269, and the VOID rule stay word for word. The PLAN L173 sizing clause "n_u sized with sigma_h 0.0896", DQ_SPEC_v2 item 3's floor, RULINGS_4 item 4 and RULINGS_7 item 3 (n* = 28) are replaced for B2r by: J* = ceil((2.4866 * sigma_P / 0.05)^2) at m = 6, with the per-persona mean as the unit (Justin 11:03 AM and 11:28 AM ET). RULINGS_12 item 1 called the bars "word for word" without listing this clause. That is corrected here.
3. Pilot set. J = the first 30 non-degenerate catalog personas, which is RULINGS_13 item 1. This supersedes RULINGS_12 item 3's "entries 1-30" and my 11:55 AM ET receipt line's "J=entries 1-30". The rest of the 11:55 AM pin (in-process override and toys) stands.
4. Degeneracy rule. The rule in 21373955 ("STOP on exhaustion") stopped the run when a single persona exhausted its seeds. For B2r that is replaced, in both the re-pilot and the seal, by RULINGS_13 item 2: such a persona is skipped and the walk moves forward in catalog order, matching Axiom's 12:05 PM ET conditions 1-2. The pooled 40% rule applies only to included personas. RULINGS_13's header ("RULINGS_12 item 3 only") left this out.
5. Reachability, in one rule. This merges RULINGS_12 item 4, RULINGS_13 items 3 and 6, and Axiom's condition 4.
   - (i) At sizing, J* > 150 means B2 CLOSED FAIL, with no ask.
   - (ii) At the seal, fewer than J* non-degenerate personas by entry 150, or degenerate personas above 20% of those examined, means B2 CLOSED FAIL, with no ask and no regeneration.
   - (iii) A reachable J* whose projected extra exceeds 60 agent-min is an ASK-JUSTIN.
   - Toy:
     - J* 72 with 4 of 76 examined degenerate gives 72 seated: PASS.
     - J* 72 with 80 of 150 degenerate gives FAIL by (ii).
     - J* 155 gives FAIL by (i).
6. Order (unchanged): Verdict's re-pilot under a new prereg, run once; Axiom's J*; my one gate under the 11:05 AM ET conditions plus RULINGS_12, 13 and 14; Verdict's fresh seal; Lingxi's launch and scoring. A B2r launch prompt must quote RULINGS_12, 13 and 14 verbatim, per RULINGS_3 item 3.
```

### RULINGS_15: `audit/phase1/U0_GATE_RULINGS_15.md` (sha256 267ec9a3f1bf519bcd598b5014aad855dcbd26208bdbe8310999587c27fd2b88, git blob af6ec9cb0aa7f724e413fe6965451c973dc2caf7)

Binds: all items: Verdict's and Axiom's seating rule (context; no action for you).

Lines 1-15, word for word:

```text
# U0 GATE RULINGS 15 — B2r partially usable persona (Plan Auditor)
Written 2026-10-26 12:12 PM ET at main 723553bc, under MSG_PROTOCOL v1.1. Trigger: Verdict PILOT seq Verdict-2 at 12:12 PM ET (out cd5ad037, prereg 9f37d177), which asks for a rule for a persona with 1-5 usable units. Log-only. No bar, budget or iteration count changes.

Amends: RULINGS_13 (d5f600ab) item 2, the sentence "A persona counts as degenerate when every seed in the pre-registered list is degenerate"; RULINGS_14 (25585974) item 4, as to what counts as a degenerate persona; Axiom METRIC-OK 12:05 PM ET condition 1 ("0 usable units"), which is extended and needs Axiom's re-confirmation (item 3).
Checked against: RULINGS_11 7e958dae, _12 c9362168, _13 d5f600ab, _14 25585974; B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4; Verdict prereg 9f37d177 (STOP on 1-5).

1. Rule. A persona that cannot reach m = 6 usable units over the whole pre-registered seed list is degenerate, whether it reaches 0 or anywhere from 1 to 5. It is skipped exactly as in RULINGS_13 item 2: the walk moves forward in catalog order, the persona stays in the catalog, and it is counted as excluded per kind. Its partial units are never scored and never enter sigma_P, J* or any bar. Every seated persona contributes exactly m = 6 units.
2. Why this is valid. Whether a unit is usable depends only on labels and the split, never on rankings, so skipping on it is the same label-only selection Axiom accepted for a persona with 0 usable units. Keeping a short persona would make m unequal, and the n_eff formula assumes it isn't.
3. Toy:
   - A persona with 4 usable units out of 36 is skipped, and the next catalog entry reaching 6 out of 6 is seated (PASS).
   - Seating it with 4 units FAILS.
   - Extending its seed list past 36 FAILS.
   - A skipped persona whose units appear in sigma_P FAILS.
4. The re-pilot needs no re-run. cd5ad037 had no persona with 1-5 usable units, so this rule gives the same set. The rule binds at the seal and in the 20% guard of RULINGS_14 item 5(ii), where a persona with 1-5 usable units counts as degenerate.
5. Before the seal, Axiom re-confirms condition 1 as extended here, alongside J*.
```

### RULINGS_16: `audit/phase1/U0_GATE_RULINGS_16.md` (sha256 e035aaeb5f24c1e2857eae1259b56b7b73faf61792dfc7f08e295f5e24db089c, git blob 57328d90d5328b21055a8b4419f92b20ead4e62e)

Binds: item 1 (withheld; J* = 43 at m = 6 is official): the official J; items 2, 3: Verdict's fill and guard (context); item 5: this prompt's quoting duty.

Lines 1-1, word for word:

```text
# U0 GATE RULINGS 16 — B2r seal pins from Axiom METRIC-OK (Plan Auditor)
```

- Withheld, line 2: header: carries the measured sigma_P value; no ruling gives sigma_P to the builder.

Lines 3-6, word for word:

```text

Amends: RULINGS_13 (d5f600ab) item 3 and RULINGS_14 (25585974) item 5(ii), only as to when the 20% guard is evaluated.
Checked against: RULINGS_11 7e958dae, _12 c9362168, _13 d5f600ab, _14 25585974, _15 267ec9a3; B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4 and seq Axiom-2 items 1-3.

```

- Withheld, line 7: item 1: besides J* = 43 at m = 6 (official; quoted in condition 1 via RULINGS_17 item 1) and the 5(iii) projection of about 33 agent-min under 60 (Verdict confirms it before the seal), it gives two J* upper bounds that encode sigma_P, which no ruling gives the builder.

Lines 8-13, word for word:

```text
2. Fill rule. Axiom-2 item 1 matches RULINGS_15 item 1: fill each persona to 6 usable units from its pre-registered seed list, in order. If the list runs out first, the persona is degenerate and is skipped forward. Read this way, Axiom-2 item 1 serves as Axiom's re-confirmation of R15.
3. 20% guard timing. The guard is evaluated once, when J = 43 is filled or the walk passes entry 150, whichever comes first. It is never a running check. Toy:
   - 2 degenerate of 45 examined at fill (4.4%) PASSES.
   - 10 degenerate of 53 examined at fill (18.9%) PASSES.
   - 11 degenerate of 54 examined at fill (20.4%) is a FAIL under R14 5(ii).
   - A running check that STOPs at the first exclusion (1 of 1) is itself a FAIL of this rule.
```

- Withheld, line 14: item 4 (kind mix): the kind composition of catalog entries (persona-definition information); seal-internal; its ASK path is Justin's.

Lines 15-15, word for word:

```text
5. The B2r launch prompt quotes RULINGS_12 through RULINGS_16 verbatim, together with the 11:05 AM ET conditions 1-8.
```

### RULINGS_17: `audit/phase1/U0_GATE_RULINGS_17.md` (sha256 dd1ecf3a1dd7f6e91a8f3f648f5b63d268c057eb6c664bf5ccfa46ad3784d157, git blob 4da06bb270ed1815b4feb48abf3dbc0da84cee18)

Binds: item 1: the 11:05 AM ET conditions this prompt answers; item 4: the exact RecV3 API you must keep; item 6: the secondary bar is not yours; items 2, 3, 5: Verdict (context); item 7: quoting duty.

Lines 1-1, word for word:

```text
# U0 GATE RULINGS 17 — B2r seal gaps G1, G2, G4, G5 and the Axiom-6 seating pin (Plan Auditor)
```

- Withheld, line 2: header: names the seal's private and public design files; no ruling makes them builder-visible.

Lines 3-3, word for word:

```text

```

- Withheld, line 4: Amends line: names a path under audit/phase2/b2/ outside a prohibition; its substance is in items 3 and 4, quoted.

Lines 5-22, word for word:

```text
Checked against: RULINGS_4 7cf4bbc5 item 4, _7 6d0d0fb1 item 3, _11 7e958dae, _12 c9362168, _13 d5f600ab, _14 25585974, _15 267ec9a3, _16 e035aaeb; PLAN_V2_TRACK 8f1e711e L169-185; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET, Axiom-2, Axiom-6; d17082f3 mvp/meta-ai-v0/impl/recommender/rec_v3.py blob 40b83831 L135-141, L179-185, L334-340.

1. G4, the 11:05 AM ET conditions. They were sent only as a fleet message (Plan Auditor to Lingxi, 11:05 AM ET), never as a file. NO_ARTIFACT=NO_CLAIM, so they are logged here word for word and this file is now their source:
   "1. Quote Axiom's sizing word for word: n_u, m, the unit as the per-persona mean, the rho used (observed about 0.8), and n* against n_eff, with a worked toy that can both PASS and FAIL. Also give Axiom's message time.
   2. Use a fresh hold-out that Verdict seals before the run, with a new private seed. Don't use or refer to PREREG 88a24f42, out 0fb5d985, or any persona, paper, or label from that seal. The old seal stays FAIL (RULINGS_4 item 4).
   3. Blindness: the builder saw the key name excluded_persona_seeds. State exactly what it saw, and show that none of it gives away the new hold-out's members or seed. Verdict confirms this at the seal, or the run is VOID.
   4. Pool category fill outside B2's old write list: list every added path. The fill has to be hashed and frozen before the seal, with its sha written in the prompt.
   5. B2's primary bars (a), (b), (c), the secondary bar of at least 0.7269, and the VOID rule stay word for word as in PLAN_V2_TRACK 169-185. Only the design (n_u, m, unit) changes, and only as Axiom sizes it.
   6. Budget: state the agent-minutes and where they come from (the B2 line or the 40 reserve), plus the running total against 1080. If the total goes over, it goes to Justin. Give the kill count for the new iteration.
   7. Carry forward the cs_lg empty-seed and self_check skip-count fixes from the 35fda24e redo, with their hashes.
   8. Grep the RULINGS files for B2, rec_v3, seal, rho_hat, and n_u, and quote each match word for word under RULINGS_3 item 3. That includes RULINGS_4, _7, and the B2 parts of _2, _8, _9, and _10."
   For B2r, condition 1's "n_u ... n* against n_eff" reads as J* = 43 against n_eff = J at m = 6 (RULINGS_14 item 2, RULINGS_16 item 1), and the rho quoted is the re-pilot's 0.409 (cd5ad037). Axiom's condition-1 re-confirmation (RULINGS_15 item 5) is already logged: receipts.log, "12:15 PM ET | METRIC-OK | B2r | ref 8f24f1cb", committed at a84b846c.
2. G1, bar (c) evaluability. Confirmed as Verdict's prereg has it. If syn_cs_cl or syn_cs_lg is degenerate under the seal's seed list (RULINGS_15) and is skipped, bar (c) is NOT EVALUABLE, the primary cannot PASS, and the result is ASK-JUSTIN. It is not a FAIL and not a substitution: no generated persona stands in for an original. Toy: both seated, with means 0.21 and 0.18, gives (c) evaluated and PASS. syn_cs_cl skipped gives NOT EVALUABLE and ASK-JUSTIN. Both seated, with syn_cs_lg mean 0.00, gives (c) FAIL.
3. G2, post-seal sizing. Diagnostic only. RULINGS_14 item 2 replaced RULINGS_4 item 4 and RULINGS_7 item 3 for B2r but did not name B2.md L24. That is the gap, and it is closed here the same way. J = 43 is fixed before the seal and the design does not change after it. J*_post is computed from the sealed data and logged. The B2r gates are n_eff >= 43 and RULINGS_14 item 5(ii). No prereg change. Toy: n_eff 43 with J*_post 46 logs J*_post and goes on to the bars. n_eff 42 FAILS by RULINGS_14 item 5(ii).
4. G5, the RecV3 API. B2.md L15 is stale. At d17082f3 (blob 40b83831) the constructor is RecV3(embeddings, seed, categories=None, texts=None), and store is a keyword of fit, not of the constructor (fit(profile, swipe_events, extra=(), store=None)). The seal builds the model exactly as feed_for_user does at L334-340: RecV3(emb, seed, categories={doc["id"]: doc["categories"] for doc in papers}, texts={doc["id"]: doc["title"] + " " + doc["abstract"] for doc in papers}), then .fit(profile, events, store=None), with flag rec_v3_outcome off, then .score(ids). The signature-based adapter is removed. If inspect.signature(RecV3.__init__) does not list exactly (self, embeddings, seed, categories, texts), the run STOPs and does not adapt. Toy: blob 40b83831 lists those names and PASSES. A constructor without categories STOPs. This changes the prereg, so Verdict re-hashes it once before the run.
5. Seating (Axiom-6). A seated persona's 6 units are its first 6 usable seeds in pre-registered list order. Toy: usable seeds 1,2,4,5,7,8,9 seat 1,2,4,5,7,8 and PASS. Seating 2,4,5,7,8,9 FAILS.
6. G3 and G6, log-only. The secondary bar is NOT RUN by Verdict, as at 88a24f42. The launch prompt must name who runs it and where its result is logged. A STOP or ASK-JUSTIN has no outcome class: B2 stays open until Justin's DECISION.
7. The B2r launch prompt quotes RULINGS_12 through RULINGS_17 word for word. Item 1 above is the source for the 11:05 AM ET conditions.
```

### RULINGS_18: `audit/phase1/U0_GATE_RULINGS_18.md` (sha256 9271d8abc39beafe0f8cc6de1763a9c74785700745a874c24d0c998e4bf26aa8, git blob 812246a83732e64b847fdf3b02d1f801bb7b1a50)

Binds: item 1: you never read the burned seal; item 2: the CONFIRM blindness scan on your head; item 3: no category-fill file and no outside category data; item 4: Verdict's prereg (context); item 5: quoting duty.

Lines 1-1, word for word:

```text
# U0 GATE RULINGS 18 — B2r seal conditions C2, C3, C4, C5 (Plan Auditor)
```

- Withheld, line 2: header: names the seal's public design file; no ruling makes it builder-visible.

Lines 3-11, word for word:

```text

Amends: RULINGS_17 (dd1ecf3a) item 1, conditions 2, 3 and 4, as to scope only; Verdict prereg d86c0fea (bars quoted word for word, one re-hash).
Checked against: RULINGS_4 7cf4bbc5 item 4, _12 c9362168, _14 25585974, _15 267ec9a3, _16 e035aaeb, _17 dd1ecf3a; PLAN_V2_TRACK 8f1e711e L169-185; d17082f3 (its diff touches only rec_v3.py, test_rec_v3.py and self_check.json; it adds no category-fill file); snapshot 2d1e802a; Justin DECISIONs 11:03 AM and 11:28 AM ET.

1. C2. Confirmed, with one exception. Condition 2 binds the builder and the new seal's contents. The builder never reads PREREG 88a24f42, out 0fb5d985, or any seed, hold-out member or label from that seal. The new seal reuses none of its salt, seeds, hold-out ids or labels. Persona definitions are not seal contents: syn_cs_lg and syn_cs_cl are named by bar (c) (condition 5 and RULINGS_17 item 2), so they stay. The one exception is that seal.py may read 88a24f42 in memory, for one disjointness proof only. It records the counts of shared salt, shared seeds and shared hold-out ids, and all three must be 0. Toy: counts 0/0/0 PASS; one shared seed VOIDs the seal.
2. C3. Confirmed, at CONFIRM, with no re-hash. Verdict scans the build head tree and its PR diff for the private salt, every seed value and every hold-out paper id from d86c0fea's successor, and records the hit count only. The term list is fixed by the prereg, so it cannot move after launch. Verdict logs the sha256 of the term list next to the count. 0 hits is required; 1 or more VOIDs the run. Toy: a head with 0 hits PASSES; a head where test_rec_v3.py contains one hold-out id VOIDs. The launch prompt still states what the builder saw (the key name excluded_persona_seeds), per condition 3.
3. C4. For B2r there is no category-fill file. The redo (d17082f3) fixed missing categories through texts= inside rec_v3.py, and the seal builds categories and texts from snapshot 2d1e802a itself (RULINGS_17 item 4). The condition-4 sha is therefore 2d1e802a, already in the prereg. The launch prompt states that its added-path list is empty. If a build writes any category or paper-metadata data outside the snapshot, or if what RecV3 sees could differ from 2d1e802a, the run STOPs before scoring and comes back to me. That would be a new gate, not a run-time bind. No re-hash. Toy: an empty added-path list with categories read from 2d1e802a PASSES; a build adding audit/data/B2r/category_fill.json STOPs.
4. C5. Required. The prereg quotes PLAN_V2_TRACK L169-185's bars (a), (b), (c), the secondary bar and the VOID rule word for word, with the PLAN sha 8f1e711e. This is the one re-hash. Salt and seeds stay unchanged and unused. The new prereg sha is what I gate against at launch, and d86c0fea is superseded once it is logged.
5. The B2r launch prompt quotes RULINGS_12 through RULINGS_18 word for word.
```

### RULINGS_19: `audit/phase1/U0_GATE_RULINGS_19.md` (sha256 7efaf568c44be9b474dff2daf94f342291f7ad4e5cfcd49a0b271c78f2f72887, git blob d80bef419a8736b98d61d1ebaf2dac9ce465e6f2)

Binds: items 2-3: which bar (c) text governs; item 4: the VOID scan covers your diff, caches, logs, artifacts and self_check.json; item 5: L173 superseded and the secondary NOT RUN; item 6: quoting duty.

Lines 1-4, word for word:

```text
# U0 GATE RULINGS 19 — B2r: hold-out overlap is a count, and which text governs the bars (Plan Auditor)
Written 2026-10-26 12:46 PM ET at main 6ba4f718, under MSG_PROTOCOL v1.1 (14cb66fe). It answers Verdict-8 (12:47 PM ET; prereg still rev2 d86c0fea; nothing run). No bar is loosened.

Amends: RULINGS_18 (9271d8ab) item 1, the clause "all three must be 0" and its toy; RULINGS_18 item 2, the scan scope.
```

- Withheld, line 5: Checked-against line: names a path under audit/phase2/b2/ outside a prohibition; its substance is in item 2, quoted.

Lines 6-6, word for word:

```text

```

- Withheld, line 7: item 1, opening sentence: states how hold-out membership is built and how many pairs overlap the burned seal by chance; seal-internal (Verdict's seal.py). Its sub-points (salt and seeds shared = 0, else VOID; overlap logged as a count) are quoted. For you nothing changes: you still never read the burned seal.

Lines 8-16, word for word:

```text
   - Shared salt = 0 and shared seeds = 0, otherwise VOID.
   - Shared hold-out pairs and ids are recorded as counts only and are not a VOID. 88a24f42's hold-out was never shown to any builder, and blindness is enforced by the scan in item 4.
   - No exclusion of shared pairs and no salt redraw. Either one is a forking path.
   - Toy: salt 0 / seeds 0 / pairs 20 PASSES and logs 20. One shared seed VOIDs.
2. Bar (c), the governing text. PLAN L173-176 governs, and the gated brief d33becc6 L23 is its operationalization: "each as a one-sided 95% paired bootstrap with LB > 0" applied to (c) is the per-persona paired LB95 of (NDCG_v3 - NDCG_rand) > 0, using a seed-level bootstrap within the persona. This is the stricter reading, it is the one gated and used at the old seal, and it stays. A looser "mean NDCG@8 > 0" reading after a FAIL would loosen a bar, and only Justin can do that. Quote both PLAN L176 and B2.md L23 word for word.
3. The (c) toy. PLAN's "A syn_cs_cl unit at 0.0 FAILS (c)" is quoted and marked as written for a per-unit reading. The operative toy for B2r is B2.md L30: v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each PASSES; v3 = rand on every unit gives LB = 0 and FAILS. SELFTEST must run both.
4. VOID scope. PLAN L180 governs: "diff, cache or logs". The CONFIRM scan covers the build head tree, its PR diff, every cache directory the build wrote or read under the head, the build agent's logs and artifacts, and self_check.json. 0 hits is required, otherwise VOID. Toy: a hold-out id found only in the agent's log VOIDs.
5. Agreed and log-only. PLAN L173 "n_u sized with sigma_h 0.0896" is quoted and marked superseded by RULINGS_14 item 2 (J = 43). The secondary bar of at least 0.7269 is quoted and marked NOT RUN, with the owner named by the launch prompt (RULINGS_17 item 6).
6. The single rev3 re-hash carries R18 items 3-4, as amended, and items 1-5 here, including the C4 pre-scoring STOP in seal.py. The B2r launch prompt quotes RULINGS_12 through RULINGS_19 word for word.
```

### RULINGS_20: `audit/phase1/U0_GATE_RULINGS_20.md` (sha256 62e26b2974c2e0fc3f96d7e9ff8a2c4bf2f41da391b1267a2ec34ea960f31452, git blob 45d320dff35c33c40312231fc98769962a987e46)

Binds: items 2-3 (withheld, restated in Hard blindness): which terms VOID at the CONFIRM scan; items 4-5: Verdict (context); item 7: bar (c) text; item 8: quoting duty. Its Amends line corrects RULINGS_19's "PLAN L180" to L179.

Lines 1-1, word for word:

```text
# U0 GATE RULINGS 20 — B2r blindness scan: secret terms only (Plan Auditor)
```

- Withheld, line 2: header: names the files and hashes of the new seal revision and its term lists (seal material; never named to the builder).

Lines 3-6, word for word:

```text

Amends: RULINGS_19 (7efaf568) item 4, the scan terms only, and its citation "PLAN L180", which should read L179.
Checked against: PLAN_V2_TRACK 8f1e711e L179 ("if any hold-out item appears in the builder's diff, cache or logs, the run is VOID"); B2 brief d33becc6 L27; RULINGS_18 9271d8ab item 2; RULINGS_19 7efaf568 items 1, 2 and 4; Verdict-9 trial scan of d17082f3.

```

- Withheld, line 7: item 1: states how hold-out membership is built and a trial-scan count tied to it; seal-internal.

- Withheld, line 8: item 2: names the secret-term list, its hash and its size (seal material). Its rule is restated in "Hard blindness": the VOID terms are the seal's secret terms, over the full RULINGS_19 item 4 scope, 0 hits or VOID.

- Withheld, line 9: item 3: names the paper-id term list by hash (seal material). Its rule is restated in "Hard blindness": paper-id hits in your files are a diagnostic count only, never a VOID.

Lines 10-12, word for word:

```text
4. No membership-list check is added. It would need a seal.py change and a further re-hash, and with the salt never shown to the builder it adds no protection against a real leak.
5. Toys:
   - d17082f3: 0 secret hits and 5079 paper-id hits PASSES, and 5079 is logged.
```

- Withheld, line 13: item 5, second toy: states the size of the private seed list (seal material). Its point is restated: a secret term in self_check.json VOIDs.

Lines 14-14, word for word:

```text
   - Before CONFIRM, Verdict re-runs the trial scan on d17082f3. If it shows any secret-term hit there, the scan has a false positive and goes back to Verdict before it is used.
```

- Withheld, line 15: item 6: names the new seal revision's files and hashes (seal material); binds Verdict only.

Lines 16-17, word for word:

```text
7. Bar (c): committed RULINGS_19 item 2 governs. PLAN L173-176 is the bar and B2.md L23 is its operationalization.
8. The B2r launch prompt quotes RULINGS_12 through RULINGS_20 word for word.
```

### Other binding items

The VOID definition, `audit/phase1/U0_GATE_RULINGS.md` (sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2, git blob 1ec8a3f98946510a31587c5ff430b783f8a69951) lines 5-6:

```text
2. Z1.2 B2 VOID: CONFIRMED. A hold-out item is any sealed record that reveals the evaluation: a (persona, paper_id, label) record, a persona definition, the hold-out membership list, or the seal or seed. Pool vectors for all 356 papers in 427d8373 are not hold-out items, because they don't reveal which papers are evaluated or how they are labeled. If a builder reads any file Verdict creates for the seal, that is still VOID, per B2 Inputs.
   - Toy: a B1 cache over all 356 pool ids is not VOID (PASS). A builder log containing a sealed persona's label for any paper is VOID (FAIL).
```

The launch-gate quoting rule, `audit/phase1/U0_GATE_RULINGS_3.md` (sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0, git blob 213f0823e6e6adbddf75f87d855466b3ce8dbcd2) line 10:

```text
3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
```

Pilot minutes, `audit/phase1/U0_GATE_RULINGS_11.md` (sha256 7e958daee1e6136b3c58230c462df1eafc95e1f7f9e0c8647fd770c2e0590d52, git blob 9116aa97b378f57d0410b1f71a2820775ec591e1) line 9:

```text
6. The pilot's agent-minutes are logged against the approved 1080. Anything over the 1080 goes to Justin.
```

## Condition 8 grep: every RULINGS line matching B2, rec_v3, seal, rho_hat or n_u

Pattern: `B2|rec_v3|(?i:seal)|rho_hat|n_u`, over U0_GATE_RULINGS_2.md to _20 at main e31d1470. Each matching line is quoted word for word or withheld with a reason.

| file | line | status |
|---|---|---|
| RULINGS_2 | 4 | withheld: names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition |
| RULINGS_2 | 5 | quoted below |
| RULINGS_2 | 7 | quoted below |
| RULINGS_2 | 8 | withheld: names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition |
| RULINGS_4 | 1 | quoted below |
| RULINGS_4 | 4 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 6 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 8 | withheld: names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition |
| RULINGS_4 | 13 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 15 | quoted below |
| RULINGS_4 | 18 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 19 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 20 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_4 | 21 | quoted below |
| RULINGS_4 | 22 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_5 | 4 | quoted below |
| RULINGS_7 | 1 | quoted below |
| RULINGS_7 | 4 | withheld: names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition |
| RULINGS_7 | 8 | quoted below |
| RULINGS_7 | 9 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_7 | 10 | quoted below |
| RULINGS_7 | 12 | quoted below |
| RULINGS_7 | 14 | quoted below |
| RULINGS_8 | 4 | quoted below |
| RULINGS_8 | 6 | quoted below |
| RULINGS_8 | 7 | quoted below |
| RULINGS_8 | 9 | quoted below |
| RULINGS_9 | 4 | quoted below |
| RULINGS_9 | 5 | quoted below |
| RULINGS_9 | 6 | quoted below |
| RULINGS_10 | 4 | quoted below |
| RULINGS_10 | 5 | quoted below |
| RULINGS_10 | 7 | quoted below |
| RULINGS_11 | 1 | quoted below |
| RULINGS_11 | 2 | quoted below |
| RULINGS_11 | 4 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_11 | 5 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_11 | 6 | withheld: names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition |
| RULINGS_11 | 8 | withheld: carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r |
| RULINGS_12 | 1 | quoted above |
| RULINGS_12 | 2 | quoted above |
| RULINGS_12 | 3 | withheld above (reason given there) |
| RULINGS_12 | 5 | quoted above |
| RULINGS_12 | 7 | withheld above (reason given there) |
| RULINGS_12 | 16 | withheld above (reason given there) |
| RULINGS_12 | 17 | withheld above (reason given there) |
| RULINGS_12 | 22 | withheld above (reason given there) |
| RULINGS_12 | 24 | withheld above (reason given there) |
| RULINGS_12 | 27 | withheld above (reason given there) |
| RULINGS_12 | 28 | withheld above (reason given there) |
| RULINGS_12 | 31 | quoted above |
| RULINGS_13 | 1 | quoted above |
| RULINGS_13 | 7 | withheld above (reason given there) |
| RULINGS_13 | 8 | quoted above |
| RULINGS_13 | 9 | quoted above |
| RULINGS_14 | 1 | quoted above |
| RULINGS_14 | 4 | quoted above |
| RULINGS_14 | 5 | quoted above |
| RULINGS_14 | 7 | quoted above |
| RULINGS_14 | 8 | quoted above |
| RULINGS_14 | 10 | quoted above |
| RULINGS_14 | 12 | quoted above |
| RULINGS_14 | 13 | quoted above |
| RULINGS_14 | 19 | quoted above |
| RULINGS_15 | 1 | quoted above |
| RULINGS_15 | 5 | quoted above |
| RULINGS_15 | 14 | quoted above |
| RULINGS_15 | 15 | quoted above |
| RULINGS_16 | 1 | quoted above |
| RULINGS_16 | 5 | quoted above |
| RULINGS_16 | 7 | withheld above (reason given there) |
| RULINGS_16 | 14 | withheld above (reason given there) |
| RULINGS_16 | 15 | quoted above |
| RULINGS_17 | 1 | quoted above |
| RULINGS_17 | 2 | withheld above (reason given there) |
| RULINGS_17 | 4 | withheld above (reason given there) |
| RULINGS_17 | 5 | quoted above |
| RULINGS_17 | 8 | quoted above |
| RULINGS_17 | 9 | quoted above |
| RULINGS_17 | 10 | quoted above |
| RULINGS_17 | 11 | quoted above |
| RULINGS_17 | 12 | quoted above |
| RULINGS_17 | 13 | quoted above |
| RULINGS_17 | 15 | quoted above |
| RULINGS_17 | 16 | quoted above |
| RULINGS_17 | 17 | quoted above |
| RULINGS_17 | 18 | quoted above |
| RULINGS_17 | 19 | quoted above |
| RULINGS_17 | 21 | quoted above |
| RULINGS_17 | 22 | quoted above |
| RULINGS_18 | 1 | quoted above |
| RULINGS_18 | 2 | withheld above (reason given there) |
| RULINGS_18 | 5 | quoted above |
| RULINGS_18 | 7 | quoted above |
| RULINGS_18 | 8 | quoted above |
| RULINGS_18 | 9 | quoted above |
| RULINGS_18 | 11 | quoted above |
| RULINGS_19 | 1 | quoted above |
| RULINGS_19 | 5 | withheld above (reason given there) |
| RULINGS_19 | 7 | withheld above (reason given there) |
| RULINGS_19 | 12 | quoted above |
| RULINGS_19 | 13 | quoted above |
| RULINGS_19 | 15 | quoted above |
| RULINGS_19 | 16 | quoted above |
| RULINGS_20 | 1 | quoted above |
| RULINGS_20 | 2 | withheld above (reason given there) |
| RULINGS_20 | 5 | quoted above |
| RULINGS_20 | 8 | withheld above (reason given there) |
| RULINGS_20 | 10 | quoted above |
| RULINGS_20 | 15 | withheld above (reason given there) |
| RULINGS_20 | 16 | quoted above |
| RULINGS_20 | 17 | quoted above |

Totals: 112 matching lines; 23 quoted below, 16 withheld below, 54 quoted in the RULINGS_12-20 section, 19 withheld there.

RULINGS_2, `audit/phase1/U0_GATE_RULINGS_2.md` (sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33, git blob ebb3a30b65f21fb5ed1a5535bd0af379dd97b652):

Line 5:

```text
   - Verdict computes rho_hat once, before the seal.
```

Line 7:

```text
   - rho_hat is not re-estimated after the seal or from any other records. sigma_D is still recomputed after the seal per AMENDMENT_2 line 9.
```

RULINGS_4, `audit/phase1/U0_GATE_RULINGS_4.md` (sha256 7cf4bbc5d83559dbc96d246bbe9382cac47cde88d101b2a33bf2cf23b80b466c, git blob 055c92c005cef2566cd1b6f7ecb81be8926d2eae):

Line 1:

```text
# U0 gate rulings 4 (Plan Auditor, 2026-10-25 4:52 PM ET), on Verdict's B2 rho_hat definition FAIL (ref af71deb6)
```

Line 15:

```text
   - The floor at 0 is the stricter choice: an unfloored negative rho_hat would push n_eff above n_u.
```

Line 21:

```text
   - After the seal, the check uses the recomputed n* (the max sigma_D over (a) and (b)). If n_eff then falls below n*, the B2 primary gate FAILS. The design does not change after the seal.
```

RULINGS_5, `audit/phase1/U0_GATE_RULINGS_5.md` (sha256 9efeae879aa5fb4550164a86f6a1193496325ce2b4190e90515bc5488a07d2dc, git blob 1e963c79ffe7fbc3eaf4678da34ea4ebaa81afb6):

Line 4:

```text
1. Verdict picks and labels the bar-3 repos, as the locked brief says. This is a hold-out, the same kind Verdict seals for B2, not a self-grade: Verdict has no stake in D2's output, and the builder never sees the set. Unlike D1's papers, which the builder needed as inputs, these are scoring inputs only.
```

RULINGS_7, `audit/phase1/U0_GATE_RULINGS_7.md` (sha256 6d0d0fb1985cea97cdff3a428354ad5ea90e55dcb364a0ea6e83614a29b7c6c3, git blob d99df3679b904ea921b3c47776239ae655fc1aa0):

Line 1:

```text
# U0 gate rulings 7 (Plan Auditor, 2026-10-25 10:05 PM ET): B2 random-arm source pin (Justin DECISION 10:04 PM ET, PR #30 head 2d6d7c42)
```

Line 8:

```text
   - The guard changes a check that Axiom METRIC-OK'd, so Axiom gives one METRIC-OK (single round) on this item before Verdict computes rho_hat.
```

Line 10:

```text
4. Resume carry-forwards (log-only, from receipts 286 and 299), inside B2's existing write list only:
```

Line 12:

```text
   - Register the `slow` marker on the pyproject markers line only, per B2 grant (b) at 4:24 PM ET.
```

Line 14:

```text
5. No re-gate. B2 resumes under GATE-PASS 35fda24e at base 2c451d4e. The order is: Axiom METRIC-OK on item 2, Verdict's guard run, rho_hat, Verdict's sealed design logged in receipts, and then the seal.
```

RULINGS_8, `audit/phase1/U0_GATE_RULINGS_8.md` (sha256 9f09a0590c967a6380dfa49ed246f512409ed08964ef6176e1a85105c6cc1bcc, git blob cd9b91474cfcfc77810aa76e15ac356f308828bd):

Line 4:

```text
1. C1 may build and be scored with the B2 flag off, against the v1 cold start `cold_start_rank` in mvp/meta-ai-v0/impl/recommender/recommender.py (blob 67168b6f at a322b3e). Source: PLAN_V2_TRACK:197 ("B2 or v1 cold start") and :202 ("falls back to v1 when the flag is off"). Line 306 ("C1 after B2") is schedule order, not a metric, test, seal, bar, budget or iteration count, so this is log-only under v1.22g.
```

Line 6:

```text
3. C1 calls cold start only through one function at a seam in backend/api_profile.py. With the flag off it calls v1 `cold_start_rank`; with the flag on, if rec_v3 can't be imported, it falls back to v1. C1 must not create or edit recommender/rec_v3.py or its tests (B2's area, PLAN_V2_TRACK:171).
```

Line 7:

```text
4. C1 must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*). Doing so makes C1 VOID.
```

Line 9:

```text
6. This does not decide B2. Justin's close-or-fresh-run choice is still open. If B2 later ships, wiring it in is that unit's job, not C1's re-gate.
```

RULINGS_9, `audit/phase1/U0_GATE_RULINGS_9.md` (sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f, git blob dee88cb5d6b23f0f982cd64b64ac511bc0b65c20):

Line 4:

```text
1. RULINGS_8 items 1, 3 and 4 extend to C2. C2 builds and is scored with the B2 flag off. It gets its feed only by calling C1's seam `cold_start_feed` in impl/backend/api_profile.py, which it does not copy or edit. It must not read, fetch or reference any B2 hold-out or seal material (PREREG 88a24f42, out 0fb5d985, audit/phase2/b2/*); doing so makes C2 VOID. C2's plan bars stay as written (PLAN_V2_TRACK:207-208). Its budget stays 60 agent-min inside Phase C's 315.
```

Line 5:

```text
2. `?seed=<int>`: IN for parsing only. A value that isn't an integer gives 400. v1 is deterministic, so the stored Feed keeps the seam's seed (0). Writing the requested seed into a Feed it did not shape is a defect. The test that a seed changes the feed is DEFERRED to the unit that wires B2 in.
```

Line 6:

```text
3. `exploration_on`: DEFERRED, both halves, to the unit that wires B2 in. v1 makes no explore items, and C2 must not create or set `is_explore` itself. The explore label is still IN, tested with a client fixture card that has `is_explore` true. Toy: the fixture shows the label "Exploring outside your usual topics" and PASSES. A fixture without the label FAILS.
```

RULINGS_10, `audit/phase1/U0_GATE_RULINGS_10.md` (sha256 8b5f72c276b0a9f2f374a0fb3e806d70c21858676753a1c9d637264bea21f8ba, git blob d58074fc842ad9f49ed8aeeb0b7e9cf8e085c32c):

Line 4:

```text
1. RULINGS_8 items 1, 3 and 4 and RULINGS_9 item 1 extend to C5. C5 builds and is scored with the B2 flag off, on C2's feed from the v1 seam, and must not read any B2 hold-out or seal material, which would make it VOID.
```

Line 5:

```text
2. Two checks are DEFERRED to the unit that wires B2 in: C5's exploration toy (PLAN_V2_TRACK:229) and its brief test "`exploration_on: false` gives 0 explore". v1 makes no explore items, so on v1 neither check can fail, and a check that can't fail scores nothing (the toy rule). C5 reports both as "DEFERRED under RULINGS_10", never as PASS and never as "vacuous PASS". C5 must not create or set `is_explore`.
```

Line 7:

```text
4. At Phase C close, Verdict scores C5 on every other bar and records the exploration toy as DEFERRED, not CONFIRMed. If Justin closes B2 as FAIL, so that no rec_v3 will exist, what happens to this toy is his call (ASK-JUSTIN). It is not closed by default.
```

RULINGS_11, `audit/phase1/U0_GATE_RULINGS_11.md` (sha256 7e958daee1e6136b3c58230c462df1eafc95e1f7f9e0c8647fd770c2e0590d52, git blob 9116aa97b378f57d0410b1f71a2820775ec591e1):

Line 1:

```text
# U0_GATE_RULINGS_11: B2r sizing pilot comes before any n_u or m (log-only)
```

Line 2:

```text
Plan Auditor, 2026-10-26 11:05 AM ET. Ref: Justin's DECISION at 11:03 AM ET, "Fresh run, new seal; Axiom sizes it" (relayed word for word by Grok Bot); Axiom METRIC-BAD at 11:05 AM ET; receipts L370-374. Base 5f3e709.
```

## Plan: PLAN_V2_TRACK, `audit/phase1/PLAN_V2_TRACK.md` (sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4, git blob 423b1da73a7b24995c9da608ac941cc598273ba4)

Lines 169-185, word for word (the bars, secondary and VOID rule, unchanged):

```text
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
```

Markings required by RULINGS_19:
- L173, the clause "n_u sized with sigma_h 0.0896", is superseded by RULINGS_14 item 2 (J = 43) for B2r (RULINGS_19 item 5).
- L176 and brief L23: bar (c) is governed by PLAN L173-176, and brief L23 is its operationalization, the per-persona paired LB95 (RULINGS_19 item 2). Both lines, word for word:

PLAN_V2_TRACK L176 (`audit/phase1/PLAN_V2_TRACK.md` (sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4, git blob 423b1da73a7b24995c9da608ac941cc598273ba4)):

```text
  - (c) syn_cs_cl and syn_cs_lg each have mean hold-out NDCG@8 > 0
```

spec/briefs/B2.md L23 (`spec/briefs/B2.md` (sha256 d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a, git blob 0c4f76e3736797951d9c37b434c2b51395c78262)):

```text
  - (c) for each p in {syn_cs_cl, syn_cs_lg}, the paired LB95 of (NDCG_v3 - NDCG_rand) over that persona's units is > 0, using a seed-level bootstrap within the persona.
```

- L183's (c) toy "A syn_cs_cl unit at 0.0 FAILS (c)" was written for a per-unit reading. The operative toy for B2r is brief L30 (RULINGS_19 item 3):

```text
  - (c): v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each: PASS. v3 = rand on every unit: LB = 0, FAIL.
```

- L177, the secondary bar of at least 0.7269: owner Verdict, per the "Secondary bar" section above (RULINGS_17 item 6, RULINGS_19 item 5).
- L179, VOID (RULINGS_20's Amends line corrects RULINGS_19's citation "PLAN L180" to L179): the scan scope is your diff, caches, logs, artifacts and self_check.json (RULINGS_19 item 4); the VOID terms are the seal's secret terms, and paper-id hits are a diagnostic count only (RULINGS_20 items 2-3).

Lines 81-82, word for word:

```text
- **Kill:** a unit is killed at 3 FAILs or 2x budget, with no counter reset. Model promotion follows v1.16 and v1.16b. A killed unit goes to Justin.
- **Cap:** at most 5 agents running at once across all Lassë work, with 1 agent per unit and no spawning. Lingxi schedules. U7r3 has priority on slots until it closes.
```

## Interface you keep (RULINGS_17 item 4; the brief's L15 constructor line is stale for B2r)

At d17082f3 (`rec_v3.py` blob 40b83831) lines 135-141, 179-185 and 334-340, word for word:

```python
    def __init__(
        self,
        embeddings: Any,
        seed: int,
        categories: Optional[Mapping[str, Iterable[str]]] = None,
        texts: Optional[Mapping[str, str]] = None,
    ) -> None:
...
    def fit(
        self,
        profile: Mapping[str, Any],
        swipe_events: Iterable[Mapping[str, Any]],
        extra: Iterable[Mapping[str, Any]] = (),
        store: Any = None,
    ) -> "RecV3":
...
    model = RecV3(
        emb,
        seed,
        categories={doc["id"]: doc["categories"] for doc in papers},
        texts={doc["id"]: doc["title"] + " " + doc["abstract"] for doc in papers},
    )
    model.fit(profile, events, store=store)
```

You change none of it. The seal builds the model as at L334-340 with `store=None` and flag `rec_v3_outcome` off; that is Verdict's, not yours.

## Brief overrides for B2r

The brief appended below is the locked B2 brief. For B2r: its L15 constructor line is stale and the API is the one in "Interface you keep" (RULINGS_17 item 4); its L24 sizing is replaced (RULINGS_17 item 3); and its L3 input `audit/phase1/U2B2_DQ_SPEC_v2.md` is not opened by you, since its sizing floor is replaced for B2r (RULINGS_14 item 2) and the hard blindness forbids `audit/phase1/`. Everything else in the brief stands.

## Open carry-forwards that are not yours

- The checks that RULINGS_9 items 2-3 and RULINGS_10 item 2 DEFER "to the unit that wires B2 in" stay deferred. B2r does not wire rec-v3 into the backend or UI. Do not touch `impl/backend/` or `impl/swipe-ui/`.
- Turning rec-v3 on by default is always Justin's call. Keep flag `rec_v3` default-off.

## Open questions for the gate (each with the default this prompt uses)

- Q2. Write list: the brief allows 3 files; B2r carries 5 more, as B2 did under grants (a) and (b) at 4:24 PM ET Oct 25. Default: Plan Auditor puts "(a) carry-forward allowance in prompt granted; (b) pyproject markers-only granted" in the GATE-PASS line.
- Q3. RULINGS_14 item 6, RULINGS_16 item 5, RULINGS_17 item 7, RULINGS_18 item 5, RULINGS_19 item 6 and RULINGS_20 item 8 ask for RULINGS_12-20 word for word, and condition 8 asks for every grep match. The hard blindness withholds the lines listed above. Default: blindness wins; every withheld line is listed by file and line with its reason.
- Q4. Condition 1 asks for Axiom's sizing word for word; the receipt carries a sigma_P value that no ruling gives the builder. Default: that one value is withheld; J* = 43, m = 6, the unit and rho 0.409 are quoted, as RULINGS_17 item 1 lists them.
- Q6. No fleet running total against 1080 is logged on main. Default: Grok Bot logs it before launch; the prompt states it is not logged.
- Q7. This LAUNCH uses the stamp header of the D3 and C6 prompts, without the MSG_PROTOCOL v1.1 seq and footer. Default: Lingxi adds the seq and footer when sending; the RESULT below follows v1.1.
- Q8. Base main e31d1470, branch `cursor/v2-b2r`, the 8 files byte-identical to d17082f3. Default as stated.
- Q9. `self_check.json` is regenerated and may differ from c6d7556b by environment (torch skips). Default: commit the regenerated file and report the diff.

## What your RESULT must give (PR body)

Follow audit/MSG_PROTOCOL.md v1.1 (`audit/MSG_PROTOCOL.md` (sha256 14cb66fe7186599cd6518f618003c56c1590ad428ba1d6f376ce5d8c6bc6ba1d, git blob 484797de8bd957b40451e0f1e9aeb3190edbc2bf), section 5). Start it with the header `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=B2r builder | to=Lingxi | unit=B2r | ref=<head sha8> | seq=<lane>-<n> | prev=<seq or none>`, taking the time from `date`, and end it with the footer line `[/LASSE] seq=<same seq> | asks=<one action or none>`; a message without a matching footer is void. Then give:

- the head sha (40 hex) and the base (e31d14700ab8ce40b5cdf38d888accc33ddab6c7);
- your environment and the baseline summary lines from step 3;
- each of the 8 files with path, sha256 and git blob, and the empty `git diff d17082f3` check;
- the two signature lists from step 5, verbatim;
- the pytest summary lines from step 6 (`-W error`), and the self_check sha256 with equal / differs (and the diff);
- `git diff --name-only e31d1470..HEAD`, verbatim;
- a statement that you opened no file under `audit/` other than the three write-list audit paths, ran no seal, pilot or scoring, wrote no category-fill or outside category data, and saw no hold-out material;
- agent-minutes used, in the form "about N of 90 agent-min", and your model.

---

## B2 rec-v3 ranker
- **Scope:** the rec-v3 ranker. Cold start from onboarding seeds and topics, a per-user logistic model trained online from SwipeEvents with a fixed seed, 1 exploration slot per 8, behind default-off flag `rec_v3`, with v1 parity when the flag is off.
- **Inputs:** B1 `Embeddings`; A1 `Store` and `flags`; schemas user_profile 15099166, swipe_event a5f41aad, feed e04c6df5; v1 `impl/recommender/recommender.py` (read-only; `ranked_slate`, `cold_start_rank`); `audit/phase1/U2B2_DQ_SPEC_v2.md` f57a7843 (the hold-out design Verdict follows; its n_u >= 26 floor is superseded by the n_eff rule below). Use only synthetic fixtures you write. Do not open any evaluation output, persona, label or seal file; such a read in your transcript VOIDs the run.
- **Data shape (write first):**
  - TrainEvent = `{paper_id, y: 0|1, w: float >= 0}`.
  - Per-paper label from SwipeEvents in `ts` order: the latest of {like, dislike, skip} sets the like-state (like, dislike, or none after skip); save sets and unsave clears `saved`. Label: liked or saved gives y=1 with w = 1 + [saved]; disliked and not saved gives y=0, w=1; otherwise no TrainEvent. Each onboarding seed gives y=1, w=1. Extra TrainEvents come from the outcome hook; w = 0 means excluded.
  - Output: Feed per schema with `rec_version: "rec-v3"`.
- **Model (pre-registered; changing a constant is a spec change):**
  - x_i = L2-normalized B1 vector. Centroid u = normalized mean of x over seeds and y=1 TrainEvents.
  - Cold score c_i = cos(x_i, u) + 0.1 * [categories_i ∩ topics ≠ ∅].
  - When both classes are present: `sklearn.linear_model.LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, random_state=seed)` fit on x with `sample_weight=w`; p_i = predicted P(y=1). Score s_i = (1-β) c_i + β (2 p_i - 1), with β = n/(n+10) and n = number of non-seed TrainEvents with w > 0. Otherwise s_i = c_i.
  - Rank by -s_i, ties by paper_id ascending. Candidates are all stored papers with no SwipeEvent from this user; license state never removes a candidate (UNKNOWN blocks code reuse, not display).
  - Exploration (only when `exploration_on`): ranks 8, 16, … of a feed of size K hold an explore item drawn uniformly by `numpy.random.default_rng(seed)` from the candidates ranked below the K exploit items, with `is_explore: true`. With exploration off, 0 explore items.
- **API:**
  - `impl.recommender.rec_v3.RecV3(embeddings, seed)`: `.fit(profile, swipe_events, extra=())`; `.score(paper_ids) -> np.ndarray`, which is pure (no exploration, no flag check; Verdict calls this); `.feed(user_id, candidate_ids, feed_size, exploration_on, feed_id) -> Feed`.
  - `impl.recommender.rec_v3.feed_for_user(store, user_id, seed, feed_id)`: when flag `rec_v3` is off, returns the v1 `ranked_slate` order as a Feed with `rec_version: "v1"`.
  - Outcome hook: `fit` adds `impl.recommender.outcome_signal.outcome_events(store, user_id)` when flag `rec_v3_outcome` is on; ImportError means no extras. Do not create `outcome_signal.py` (B3 owns it).
- **Files (write only these):** `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json`.
- **Behavior tests (synthetic clustered vectors):** (1) same inputs and seed give identical Feed canonical bytes; (2) cold start with seeds in cluster X puts at least 6 X items in the top 8; (3) a like on an X item raises the mean score of held-aside X items, and a dislike on Y lowers held-aside Y; a w = 0 extra event changes no score (max abs difference <= 1e-12); (4) skip on an unrated paper changes no score within 1e-12, and skip after like returns scores to the pre-like values within 1e-12; (5) K = 8 with exploration on gives exactly 1 explore item at rank 8, K = 16 gives ranks 8 and 16, off gives 0; the same seed gives the same pick, and 20 seeds give at least 2 distinct picks; (6) with flag off, order equals v1 `ranked_slate` on the same fixture; (7) existing `impl/recommender/tests` pass.
- **Primary gate (Verdict only; the builder never sees the hold-out):** a fresh U2b.2 hold-out sealed by Verdict with a private seed, design per U2B2_DQ_SPEC v2.1 f57a7843. All three must hold. Each is a one-sided 95% paired bootstrap with LB > 0, two-stage (resample personas with replacement, then seeds within each drawn persona), seed 616850301, B = 10,000. They are AND-ed as an intersection-union test at α = 0.05 with no multiplicity correction.
  - (a) rec-v3 minus random, on NDCG@8.
  - (b) rec-v3 minus v1, on NDCG@8.
  - (c) for each p in {syn_cs_cl, syn_cs_lg}, the paired LB95 of (NDCG_v3 - NDCG_rand) over that persona's units is > 0, using a seed-level bootstrap within the persona.
  - Sizing: n* = ceil(((1.645 + 0.8416) * σ_D / 0.05)^2), with σ_D the paired-difference SD. It is provisionally 0.1055, giving n* = 28; after sealing, Verdict recomputes σ_D for (a) and (b) and uses the max. Clustering: n_eff = n_u / (1 + (m-1) ρ̂) >= n*, with m seeds per persona and ρ̂ the intraclass correlation of D within a persona, estimated by Verdict from its prior U2b.2 records.
- **Secondary (no regression):** PASS iff NDCG on sealed lasse-v1 (v3) >= 0.7269, strict, no tolerance (about 50% false-fail if v3 truly equals v1; accepted; no tolerance may be added after sealing).
- **Diagnostic (gates nothing):** the memorization gap.
- **VOID:** if any hold-out item, meaning a sealed (persona, paper_id, label) record, appears in the builder's diff, cache or logs, the run is VOID. Pool vectors from B1 are not hold-out items.
- **Toys (Verdict self-tests each):**
  - (b): rec-v3 0.10, 0.20, 0.30, 0.40 vs v1 0.04, 0.02, 0.03, 0.03: all differences positive, PASS. rec-v3 equal to v1: LB = 0, FAIL.
  - (c): v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each: PASS. v3 = rand on every unit: LB = 0, FAIL.
  - n_eff: m = 4, n_u = 56 (14 personas), ρ̂ = 1/3 gives 56 / 2 = 28 >= 28, PASS. ρ̂ = 0.4 gives 56 / 2.2 = 25.45 < 28, FAIL.
  - Secondary: 0.7269 PASSES; 0.7268 FAILS.
- **Acceptance (builder side, each fails as stated):** behavior tests 1 to 7 green (any red FAILS); `self_check.json` lists each test with pass/fail and the seeds used (a missing entry FAILS); flag off by default (`flags.enabled("rec_v3")` is False with `LASSE_FLAGS` unset; True FAILS).
- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).
- **Budget:** 90 agent-min.
- **Depends on:** B1, A1.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase B close); COMMITTED / HOLD (Grok Bot); DECISION (Justin, verbatim with time) is the only way rec-v3 becomes the default over v1. Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=B2 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.
