# Lassë V2 unit B1 launch prompt

Repo: bon3head/lasse. Start from main at 17a25fc6. Create your own branch, `cursor/v2-b1-embedding-cache`, and open a draft PR into main when you're done. The brief below (spec/briefs/B1.md, sha256 78a9b8cda821bbe68da97915243a0b2c1b7b6383bc14f536c4c7b796aabf3645, from SPEC_V2 73cb396f) is your whole task. Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root.

Fleet cap: 5 concurrent agents; you are 4 of 5; 4 running (A2a, A2b, B1 in parallel plus the U5 redo). You must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside the brief's list. Don't grade yourself. Report what the self-tests show, and Verdict scores. When you finish, the PR body must give the head sha, the verbatim test output from every behavior test in your brief, the agent-minutes you used against the 45-minute budget, and your model.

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

## Carry-forward from A1 review

You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:

- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.
- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.
- A1's files carry unused imports.

Don't edit A1's files (`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, `impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`) unless your brief lists them. Your job is to note any of these that block you in your RESULT.

---

## B1 Embedding cache
- **Scope:** embed the frozen pool 427d8373 and newly ingested papers with SPECTER2 (base + proximity adapter), cache the vectors with sha256, and serve them CPU-only.
- **Inputs:**
  - Pool 427d8373 is not on main. Read it with `git show origin/cursor/u7r3-v2c-324a:audit/data/U7r3/pool.json`, check sha256 = 427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa (stop and report if it differs), and copy it to `audit/data/B1/pool.json`. Shape: `{cards[356]{arxiv_id, title, abstract, ...}, dates, pulled_at, source, ...}`.
  - Model (V0 VERIFIED, Apache-2.0): `adapters.AutoAdapterModel.from_pretrained("allenai/specter2_base")`, then `load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True)`. Text = `title + tokenizer.sep_token + (abstract or "")`; tokenizer args `padding=True, truncation=True, return_token_type_ids=False, max_length=512`; vector = `last_hidden_state[:, 0, :]` (dim 768). Fallback SciNCL (`malteos/scincl`, MIT, same text format, no adapter) only if SPECTER2 fails to load; log the reason.
  - CPU measurement (U0, MEASURED_ON_BOX, not a source claim): 400 docs in about 24 s on 4 vCPU with the adapter active. Same-batch re-runs are byte-identical, but batch 1 and batch 16 differ by up to 2.9e-6, so embed with **batch size 1**.
  - A1 `Store` (sets `Paper.embedding_ref`).
- **Data shape (write first):** `audit/data/B1/vectors.f32` = row-major little-endian float32, N x 768, rows in ascending paper id order. `audit/data/B1/index.json` = `{model, adapter, active_adapters, dim, ids[], row_sha256[], file_sha256, torch_version, threads, device, pool_sha256}`. `row_sha256[i]` = sha256 of row i's bytes, which is the Paper's `embedding_ref`.
- **Behavior:** `impl.recommender.embeddings.Embeddings.load(dir)`; `.vector(paper_id) -> np.ndarray`; `.ensure(papers) -> list[str]` embeds misses only, appends them, rewrites the index and returns the new ids; `.ensure_store(store)` sets `embedding_ref` on stored Papers. Fixed `torch.set_num_threads(4)`, `torch.use_deterministic_algorithms(True)`, `torch.inference_mode()`, batch 1. Assert at load that `active_adapters` is non-empty. CPU only for serving. A one-time GPU batch on the RTX 3070 Ti server is optional; if used, record `device` and show cosine >= 0.9999 against CPU on 20 seeded rows, otherwise use CPU throughout. Behind flag `rec_v3` (no user-visible behavior).
- **Files (write only these):** `impl/recommender/embeddings.py`, `impl/recommender/requirements-v2.txt` (torch CPU, transformers, adapters), `impl/recommender/tests/test_embeddings.py`, `audit/data/B1/`.
- **Behavior tests:** with a deterministic fake encoder: a hit causes 0 encoder calls and a miss causes 1; the same input gives the same row hash. One real-model test marked `slow`: 3 papers embedded twice in separate model loads give identical row hashes, and `active_adapters` is non-empty.
- **Acceptance (each fails as stated):**
  - Toy: re-building the pool cache from scratch gives an identical `vectors.f32` sha256, so it PASSES; any change in the hash FAILS.
  - Coverage: `index.ids` equals the 356 sorted pool ids. Any missing or extra id FAILS.
  - Adapter: `index.active_adapters` is non-empty. Empty FAILS.
  - CPU serve: `Embeddings.load` + `vector()` work with CUDA hidden (`CUDA_VISIBLE_DEVICES=""`). An error FAILS.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** A1, V0.
- **Shares files with:** none.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase B close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=B1 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

