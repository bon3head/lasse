# Lassë V2 unit B2 launch prompt

Repo: bon3head/lasse. Start from main at 2c451d4e (2c451d4ee96812316f65d5819ec4fa29b63a82b1). Create your own branch, `cursor/v2-b2-rec-v3-ranker`, and open a draft PR into main when you're done. The brief below (spec/briefs/B2.md, sha256 d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are slot 2 of 5; the A2b redo holds slot 1. You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list and the B1 carry-forward allowance below. No branch ever writes `audit/receipts.log`; only main does. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 90-minute budget, and your model.

Dependencies: the brief depends on B1 and A1. Both are on main at 2c451d4e: B1 from PR #27 (head 97514858, merge e1f5e021) and A1 from PR #26 (head 7d880a29, merge 2e2b0e0c). B2 needs nothing from A2a (merged, PR #28) or A2b. The A2b redo runs in parallel: never touch an A2b file (`impl/poller/links.py`, `impl/poller/openalex.py`, `impl/poller/enrichment.py`, `impl/poller/tests/test_a2b_links.py`, `impl/poller/fixtures/a2b_*.json`, `audit/data/A2b/`).

## Binding rulings

These RULINGS files on main bind you. Each item below that names you or an interface you call is quoted verbatim.

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), items 2, 3, 4

```text
2. Z1.2 B2 VOID: CONFIRMED. A hold-out item is any sealed record that reveals the evaluation: a (persona, paper_id, label) record, a persona definition, the hold-out membership list, or the seal or seed. Pool vectors for all 356 papers in 427d8373 are not hold-out items, because they don't reveal which papers are evaluated or how they are labeled. If a builder reads any file Verdict creates for the seal, that is still VOID, per B2 Inputs.
   - Toy: a B1 cache over all 356 pool ids is not VOID (PASS). A builder log containing a sealed persona's label for any paper is VOID (FAIL).
3. Z1.3 B3 gate item 5: KEPT. It is stricter than AMENDMENT_2 and stays consistent with the original plan gate. Its toys are B2's (b) and (c) toys applied to v3+B3 scores with the flag on.
   - Toy: rec_v3_outcome on with (b) LB > 0 PASSES. With the flag on, LB <= 0 on (b) or on either (c) persona FAILS, even if B3 items 2-4 pass.
4. Z1.4 pool: resolved. Pool 427d8373 is on main at 7248ef74 (audit/data/U7r3/pool.json, sha256 427d8373 re-checked). B1 may read it from main or from the branch. The sha256 check and stop-on-mismatch are unchanged.
```

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), items 1, 2

```text
1. B2 rho_hat pin (binding, restores AMENDMENT_2 a49d8b5b line 7). SPEC_V2 line 175's phrase "estimated by Verdict from its prior U2b.2 records" is read as "estimated from the U2b.2 v2 outputs at PR #14, commit d71b642, only".
   - Verdict computes rho_hat once, before the seal.
   - It logs the value, the input file paths and their sha256 into receipts.
   - rho_hat is not re-estimated after the seal or from any other records. sigma_D is still recomputed after the seal per AMENDMENT_2 line 9.
   - Toy: rho_hat logged with source d71b642 and input hashes PASSES. rho_hat from any other commit or record set, or re-estimated after the seal, FAILS the B2 gate.
2. C2 event_id idempotency (log-only; schema swipe_event a5f41aad is unchanged, and it has additionalProperties false). event_id is not stored in the SwipeEvent doc.
   - C2 records it through the A1 Store meta API: set_meta(paper_id, "event_id:<uuid>", {"feed_id", "rank"}).
   - It checks get_meta before writing a SwipeEvent.
   - Toy: the same event_id posted twice writes 1 SwipeEvent and 1 meta row (PASS). It FAILS if it writes 2 events, or if event_id appears in a SwipeEvent doc (which also fails schema validation).
```

### `audit/phase1/U0_GATE_RULINGS_3.md` (3960ac3f), items 1, 2, 3

```text
1. Amends RULINGS_2 item 2's call form to match A1 at 7d880a29. A1 has `set_meta(paper_id, key, value_json: str)` and `get_meta(paper_id, key) -> Optional[str]`. canonical_json returns bytes.
   - C2 writes with `store.set_meta(paper_id, "event_id:<uuid>", canonical_json({"feed_id": ..., "rank": ...}).decode("utf-8"))`.
   - C2 reads with `get_meta(...)`. None means unseen. Otherwise C2 parses the result with `json.loads`.
   - Passing bytes or a dict is a defect.
   - Toy: the same event_id posted twice gives 1 SwipeEvent, and the meta value parses to {"feed_id", "rank"} (PASS). A meta value stored as bytes or as the text "b'...'", or a second SwipeEvent row, FAILS.
2. No A1 code change. This ruling is enough for A1 at 7d880a29 to be CONFIRMed. Verdict decides whether its 3:25 PM FAIL counts toward A1's 3-FAIL kill counter.
3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
   - Toy: a C2 prompt missing RULINGS_2 item 2 or RULINGS_3 item 1 gets GATE-REVISE (FAIL). A prompt quoting both with matching hashes PASSES that check.
```

Your brief's Primary gate says rho_hat is "estimated by Verdict from its prior U2b.2 records". RULINGS_2 item 1 above governs that phrase: Verdict computes rho_hat once, before the seal, from PR #14 commit d71b642 only.

## Carry-forward from A1 review

You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.
- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode("utf-8") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

## Required pre-seal carry-forward from B1 review

You call the B1 cache (`impl.recommender.embeddings.Embeddings`), merged into main from PR #27 (head 97514858). Verdict CONFIRMed B1 with five carry-forwards (receipts line 286). All five are REQUIRED on your branch before the B2 seal. Put them in their own commit, separate from the rec-v3 work. In RESULT, list each item with its commit sha and test output.

B1's files on main at 2c451d4e (git blob): `impl/recommender/embeddings.py` 403ddad0, `impl/recommender/tests/test_embeddings.py` e71259d6, `impl/recommender/requirements-v2.txt` 6ac8bca0, `audit/data/B1/index.json` 4d2554de, `audit/data/B1/vectors.f32` 4bf3c592, `audit/data/B1/pool.json` 6534aa9d.

1. Pin model revisions. In `impl/recommender/embeddings.py`, pass a full-sha `revision=` to the base model load and to the adapter load:
   - `AutoTokenizer.from_pretrained("allenai/specter2_base", revision="3447645e1def9117997203454fa4495937bfbd83")` and `AutoAdapterModel.from_pretrained("allenai/specter2_base", revision="3447645e1def9117997203454fa4495937bfbd83")`.
   - `load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True, revision="2081559630a80fc5851d8f798a05ba81e9468089")`.
   - Record both in `audit/data/B1/index.json` as `base_revision` and `adapter_revision`.
   - Weights: at 3447645e the base repo holds `pytorch_model.bin`, and B1's review box loaded `model.safetensors` from the Hub's safetensors-conversion ref `refs/pr/10` at `0044d7162a08098bd26f70a976469ae30ae99256`. Log the snapshot each file resolves from, and record the weights commit as `base_weights_revision`.
   - Where the shas come from: B1's code on main pins no revision, so these full shas come from the Hugging Face cache refs on the B1 review box. They match Verdict's prefixes 3447645e/0044d716 (base) and 20815596 (adapter). If any of the three revisions doesn't exist on the Hub, STALL. Don't fall back to SciNCL to get around a pin.
   - Re-build the pool cache on CPU at batch 1. `audit/data/B1/vectors.f32` must still hash to sha256 7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42, and every `row_sha256` must be unchanged. If anything differs, STALL and don't commit new vectors.
2. Add `"license": "Apache-2.0"` to `audit/data/B1/index.json`, written through `_index_for` from the encoder meta. That's SPECTER2's license; the SciNCL fallback would be MIT.
3. In `Embeddings._check_index`, replace the bare `assert index["active_adapters"], ...` (embeddings.py line 204 at 2c451d4e) with an explicit `raise CacheError(...)`, so the check holds under `python -O`. Add a test to `test_embeddings.py`: an index that names a SPECTER2 model with empty `active_adapters` raises CacheError. `_check_index` must accept the new index keys.
4. Register the pytest `slow` marker. In `mvp/meta-ai-v0/pyproject.toml`, under `[tool.pytest.ini_options]`, add `markers = ["slow: real-model tests that load SPECTER2 from the Hub"]` and change nothing else in that file. Running `test_embeddings.py` must then show no PytestUnknownMarkWarning.
5. Document the jsonschema test dependency. `impl/recommender/tests` import `impl.backend.store`, which needs `jsonschema`. A1 pins `jsonschema>=4.18` in `impl/backend/requirements-v2.txt`. Add `jsonschema>=4.18` to `impl/recommender/requirements-v2.txt`, with a comment line saying the tests need it through `impl.backend.store`. Don't edit A1's requirements file.

File allowance for these five items only: you may also write `impl/recommender/embeddings.py`, `impl/recommender/tests/test_embeddings.py`, `impl/recommender/requirements-v2.txt`, `audit/data/B1/index.json` and `mvp/meta-ai-v0/pyproject.toml` (the markers line only). That's on top of your brief's own list: `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json`. `audit/data/B1/vectors.f32` and `audit/data/B1/pool.json` stay byte-identical to main. All B1 tests in `impl/recommender/tests/test_embeddings.py` stay green.

Verdict's B1 review also noted, for your information: `ensure` rewrites the whole cache to keep ids ascending, and `ensure`/`ensure_store` need flag `rec_v3` on while `load`/`vector` don't.

## Stop at the B2 seal

Verdict scores your primary gate on a hold-out it seals itself, and your work ends before that. Stop once all of these hold:
- behavior tests 1 to 7 are green;
- `audit/data/B2/self_check.json` is written;
- the five B1 carry-forwards are in.

Then post RESULT with the head sha and STOP, before any sealed run. That gives Verdict time to compute rho_hat once, before the seal, from PR #14 commit d71b642 (RULINGS_2 item 1). Don't run, request or prepare a sealed run. Don't estimate rho_hat, sigma_D or n_eff. Don't open any evaluation output, persona, label or seal file, or any U2b.2 snapshot or output. Use only synthetic fixtures you write. After you STOP, push nothing more to the branch unless Verdict or Lingxi asks.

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

