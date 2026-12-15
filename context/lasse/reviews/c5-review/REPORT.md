# C5 END CHECK — PR #38 (bon3head/lasse), Verdict, Mon 2026-10-26 11:20 AM ET

**Overall result: CONFIRM (PASS).** 0 FAIL. 2 items are DEFERRED under RULINGS_10, as that ruling requires. I scored this once.

## Unit
- PR #38 (draft). Branch `cursor/v2-c5-settings`. Head 67d54efa25f8a822a067947bd6dddbc8292c9b0a, rechecked live at 11:15 ET and unchanged. Base aade7dbc.
- Builder bc-b6841a86-c32b-5e37-a073-c6e2b2215279. Tier B, sonnet-5-5, about 26 of 45 agent-minutes.
- Main moved during the review. It went 5f3e7091 → 123043e5 (11:06 ET): RULINGS_11 (B2r sizing pilot) plus 4 receipts lines. Neither commit touches any C5 path, so the PR still merges cleanly because every file it adds is new.
- RULINGS_11 does not close B2 as FAIL. Justin chose "fresh run, new seal", which opens a new iteration, B2r. So RULINGS_10 item 4's ASK-JUSTIN trigger has not fired.

## Hashes (all confirmed: sha256 of the raw bytes and git blob)

| File | sha256 | git blob |
|---|---|---|
| Prompt | 11782361 | 3547b163, 39681 B |
| Brief `spec/briefs/C5.md` | cbfcee1c | 015ed44d |
| RULINGS_8 | 9f09a059 | cd9b9147 |
| RULINGS_9 | fe71d9de | dee88cb5 |
| RULINGS_10 | 8b5f72c2 | d58074fc |
| PLAN_V2_TRACK | 8f1e711e | 423b1da7 |

- build_c5_prompt is 0a29ad34. c5/SHA256SUMS is correct.
- Every line of all 10 ```text blocks in the prompt appears verbatim in its source.
- The brief appears verbatim at the end of the prompt.

## Binding bars (quoted) and the write list

**Write list (prompt L13, verbatim):** "`impl/swipe-ui/src/settings/*`, `impl/swipe-ui/tests/v2/c5_*.test.mjs`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `audit/data/C5/`. Nothing else."

**Brief bars:**
- GET/PUT /api/v2/settings, with 400 on invalid input.
- GET /api/v2/ingest/status returns {by_source, stale}. Stale means no finished run in 48 h.
- POST /api/v2/export returns canonical JSON {profile, swipe_events, feeds, handoff_outcomes}.
- POST /api/v2/delete {confirm:"DELETE"} calls delete_user and keeps papers and repos. Any other confirm gives 400.
- Every setting persists across a fresh Store and takes effect on the next feed:
  - feed_size gives that length;
  - exploration_on false gives 0 explore;
  - sources_on ["hf"] gives only papers with sources.hf.
- default_agent round-trips. Export round-trips. Delete removes user rows only.
- Stale is true at 72 h and false at 1 h.
- Toy: exploration off gives 0 explore.
- Screens: normal, empty ("Never run") and error (500 + Retry) at both viewports, all in the manifest. A missing entry or a hash mismatch FAILS.
- The flag is default-off. JSON is canonical. Only the listed files are written.

**RULINGS_10:**
- Item 2 DEFERS the exploration behavior test and its toy. The report must say "DEFERRED under RULINGS_10", never PASS, and there must be no is_explore.
- Item 3 keeps persistence IN: exploration_on is stored false after the PUT and after a fresh Store. Toy: a stored true or a missing key FAILS.
- Item 4: Verdict records the toy as DEFERRED at Phase C close. ASK-JUSTIN if B2 closes as FAIL.
- Item 5: carry-forward, not C5's to fix. delete_user leaves the event_id:/undone: meta rows. C5 names this in its RESULT. The fix needs an A1 meta delete or a C2 key change under its own gate.

**Prompt carry-forwards:**
- GET/PUT with no profile gives 404. A partial PUT gives 400.
- Export with no profile gives profile null.
- by_source has 5 keys. Stale is also true when the log has no lines.
- LASSE_HOME is always a temp dir.
- Don't edit test_api_v2.py.
- qa/capture.mjs is read-only, but "a script of your own under audit/data/C5/" is allowed (L230).

## Per-bar verdicts

| # | Bar | Verdict | Evidence |
|---|---|---|---|
| 1 | GET/PUT settings; 400 invalid; 404 no profile; partial 400 | PASS | pytest; my V1 and V2 killed; builder mutants "put without profile is 400" and "put stores nothing" killed |
| 2 | ingest/status {by_source (5 keys), stale 48 h; no lines = stale} | PASS | V4 (>= became >, killed) and V5 (github dropped, killed); boundary tests at 47h59, 48h and 48h01 |
| 3 | stale true at 72 h, false at 1 h | PASS | test_stale_is_true_for_a_72h_old_run_and_false_for_a_1h_old_run; V4 |
| 4 | export canonical JSON, 4 keys, round-trips; no profile gives null | PASS | V6 (key renamed) and V15 (UI download bytes changed) both killed; builder "export not canonical" killed |
| 5 | delete {confirm:"DELETE"} → delete_user; keeps papers, repos and other users; any other confirm 400 | PASS | V7 (wipes other users), V8 (strip accepted) and V16 (UI sends lowercase) all killed; 15 bad confirms rejected |
| 6 | every setting persists across a fresh Store | PASS | default_agent ×4, feed_size 1/5/50, sources_on ×6, whole object; live Node test over SQLite |
| 6a | Persistence toy (R10 item 3): stored exploration_on false after PUT and after a fresh Store | PASS | test_exploration_off_persists_and_is_stored_false; V3 (stored forced true while the response says false) killed by pytest and the live test. Reproduced in run1 |
| 7 | feed_size takes effect on the next feed | PASS | V10 (setting ignored, killed) |
| 8 | sources_on ["hf"] gives only sources.hf papers | PASS | V9 (presence check dropped, killed) |
| 9 | exploration_on false gives 0 explore (behavior test) | **DEFERRED under RULINGS_10** | pytest SKIP, reason "DEFERRED under RULINGS_10: v1 makes no explore items…". Item 2 permits this. Not counted as PASS |
| 10 | Toy: exploration off gives 0 explore | **DEFERRED under RULINGS_10** | pytest SKIP, reason "DEFERRED under RULINGS_10: exploration toy (PLAN_V2_TRACK:229) cannot fail on v1". Verdict records it as DEFERRED at Phase C close (item 4) |
| 11 | default_agent round-trips | PASS | pytest ×4; V11 (UI draft forced to generic) killed |
| 12 | Screens: 3 states × 2 viewports, manifest and hashes | PASS (note) | see Screens |
| 13 | Default-off flag | PASS | app.js loadFlags defaults ui_v2 to false on any failure (app.js untouched); the settings module renders "off" when ui_v2 is false; V14 killed |
| 14 | Canonical JSON | PASS | export uses store.canonical_json; test re-canonicalises the bytes |
| 15 | Write only the listed files | PASS | 30/30 on the list; 0 off-list |
| 16 | No is_explore / rec_v3 | PASS | AST test; grep of src/settings, api_settings and audit/data/C5 is clean |
| 17 | test_api_v2.py unedited | PASS | blob 9ba1be96, same at base and head |

## Scope
- Base→head changes 30 files, all added. The list equals the PR file list, every blob sha matches, and modes are 100644/100755.
- 0 overlap with PR #37 (C3) scope.
- These are byte-identical at base and head:
  - receipts.log dcef2359
  - app.js 8cf39737
  - api_v2.py 4210ef7f
  - qa/capture.mjs 5898a8db
  - test_api_v2.py 9ba1be96
  - index.html f15046fb
- rec_v3 is absent on both sides, so it is untouched.
- No home-like path is committed.
- **capture_full.mjs is ALLOWED.** Prompt L230 explicitly permits "a script of your own under audit/data/C5/". It imports qa/capture.mjs read-only (appendManifest, manifestEntry) and adds captureBeyondViewport.

## Tests (clean copy run1; HOME = fresh /tmp dir; LASSE_FLAGS, LASSE_QA and LASSE_HOME unset; node v22.23.4, py 3.13.5)

| Suite | Claimed | Reproduced |
|---|---|---|
| test_api_settings | 102 passed / 2 skipped | 102p/2s; both skips carry the DEFERRED reasons |
| test_api_v2 | 3 | 3 |
| impl/backend | 256p/3s | 256p/3s |
| node c5_* | 49/49 | 49/49 |
| node v2/* | 178/178 | 178/178 |
| run-tests.cjs (v1) | 36 | 36 passed, 0 failed |
| builder mutation_run.py | 33/33 | 33/33, run in a throwaway copy; the killed list is identical to mutation_output.txt |
| My mutants V1–V16 (one or more per bar) | — | **16/16 KILLED**; each run used a fresh temp HOME, which was empty afterwards |

Python is 3.13.5 here and 3.12.3 in the builder's VM. The counts are identical anyway.

## Safety disclosure (all verified)
- **write_log asserts temp LASSE_HOME: TRUE.** In a copy I applied the "ignore LASSE_HOME" mutant and ran the 72 h test under a temp HOME. It failed with `AssertionError: refusing to write a fixture outside the temp LASSE_HOME`, and the temp HOME stayed empty.
- **Node support refuses without LASSE_HOME: TRUE.** The test "support: the live server refuses to start without a temp LASSE_HOME" passes, and `startServer(db, '')` throws.
  - Caveat: the guard checks only that a LASSE_HOME is given, not that it is a temp dir. All callers pass `tempLasseHome()`.
- **Mutants run under a throwaway HOME: TRUE.** mutation_run.py uses a `tempfile.TemporaryDirectory()` HOME and pops LASSE_HOME.
- **Nothing under a home path is committed: TRUE.** The 30 paths are all on the list.
- **Real ~ unchanged: TRUE.** `/home/box/.lasse` was absent before and after every run (tests, builder mutants, my mutants and guard checks). The temp HOMEs ended empty.
- The self-reported deviation (a mutant wrote into the builder VM's real ~/.lasse, which was deleted and then guarded) is disclosed honestly. The guards it added are the ones verified above. It is not a bar break: the write happened in the builder's VM, during evidence tooling, and nothing was committed.

## Packet
- c40fc677…271b, gen v4.1 040ff084, main 4d7b680f, generated_at 2026-10-26T14:52:08Z.
- 13 claims, 55 evidence, 0 discrepancies.
- **Regenerated byte-identical** from the fixture inputs.
- With my own connector inputs the hash is e6a0be9c. The only difference is 9 input_sha256/blob pairs for pr.json, whose volatile fields (pushed_at/updated_at 15:00:44Z, open_issues 5 vs 6, rebaseable) changed with the C3 merge at 11:00 ET. Swapping in the fixture pr.json makes my inputs `diff -rq` identical and the output c40fc677.
- Log line: "receipts [225, 387, 390, 391] findings 3". The leak guard is ok.
- **The units entry (local sha 8d0d3581) and the packet are NOT on main**, at either 5f3e7091 or 123043e5. That is expected and is carried to the merge step.

## Screens
- All 6 checked: decoded b64 == PNG blob == manifest == SHA256SUMS (`sha256sum -c` OK). Each b64 is one line.
- My hash-flip and missing-entry mutants of the check are both caught.
- Viewed: normal (form, ingest table, "Up to date", Your data), empty (all "Never run"), error ("Could not load your settings. The server answered 500." plus Retry).
- Note: the 4 normal/empty shots are full-page. Width equals the viewport; heights are 1526, 1315, 1342 and 1285. The error shots are exactly 390x844 and 1280x800. This is deliberate and disclosed (capture_full). The bar is "missing entry or hash mismatch", so it PASSES.
- **390 px wrap: cosmetic, not a bar.** The committed 390 shots break the ISO timestamp at its hyphen ("2026-10-" / "26T13:32:17Z"), and "Semantic Scholar" wraps at the space. That comes from `section { overflow-wrap:anywhere }` on the td cells.
  - The PR body's "OpenAle x" mid-word claim does not reproduce. Source labels are `<th>` with `overflow-wrap:normal`, and OpenAlex renders whole, so the note is stale.
  - Crops are in tmpimg/.

## Notes decided
1. **Receipt order (REVISE 10:18 / launch 10:20 / PASS 10:21): clock skew and batched commit, a NOTE, not a gate violation.**
   - The Plan Auditor stamps run ahead of git time. Line 387 "10:18 GATE-REVISE" sits in commit 89a4cc30 at 10:16:30 ET; the C3 PASS "10:18" sits in aade7dbc at 10:17:10. Today's 123043e5 (11:06:12 ET) carries an "11:07" RULINGS line plus a Grok Bot NOTE on stamp skew.
   - The launch and PASS both name prompt 11782361. The builder verified that sha before starting.
   - There was exactly one re-gate, and base aade7dbc descends from 89a4cc30.
   - Same pattern as C1 (8:26/8:28), C2 (9:26/9:27) and C3 (10:16/10:18), all CONFIRMed.
   - Process carry: record the launch only after the PASS commit lands.
2. **Stale `undone:` marker (RULINGS_10 item 5): an OPEN carry-forward finding, not a bar break.**
   - test_delete_leaves_the_c2_meta_rows_event_id_and_undone pins the current behavior and does not touch store.db. The RESULT names it, as item 5 requires.
   - Caveat for the fixing unit: when the A1 meta delete or C2 key change lands, this C5 test will fail and must be updated under that gate.
3. **Leanness: lean enough.**
   - api_settings.py has 162 lines, 5 routes, public Store API only.
   - Nits:
     - `_skipped` is computed and unused in ingest_status, by design so the {by_source, stale} shape stays exact;
     - `isinstance(confirm, str) or` is redundant next to `!=`;
     - c5_support.test.mjs is both a helper and a test file, so its guard test runs 3× in the 49 (47 distinct).
   - UI is 451 lines over 3 files with token and busy guards. No dead UI code was found.

## Smallest fixes
No FAIL, so nothing is required. Optional, for a later unit with its own gate:
- (a) `.c5-settings td { overflow-wrap: normal }` or a `<wbr>`-free date format at 390 px;
- (b) drop `_skipped` or log it;
- (c) rename c5_support.test.mjs to a non-test helper with its own single test;
- (d) make startServer also assert that lasseHome is under os.tmpdir().

## Carry-forwards
1. RULINGS_10 item 5 meta rows (`event_id:` / `undone:`) survive delete. A1 meta delete or C2 key change, under its own gate.
2. The exploration test and toy stay DEFERRED under RULINGS_10 until the unit that wires B2 in. Verdict records the toy as DEFERRED at Phase C close. ASK-JUSTIN if B2 closes FAIL; RULINGS_11 has not done that.
3. The units entry (8d0d3581) and packet c40fc677 go to main with the merge.
4. pr.json volatile fields make a live regen differ. Regen from the fixture inputs.
5. Screens are full-page (disclosed).
6. The 390 px timestamp wrap is cosmetic. The PR body's "OpenAle x" note is stale.
7. Receipt stamp skew (process).
8. After delete the UI navigates to #/onboarding. C1's router has-profile cache is untested (C1/C2 behavior).
9. Left from earlier units: Refresh shows swiped papers, dead v2GestureSemanticsTable, rec_v3 import-fallback.

## Proposed receipt line (not written; receipts.log is read-only for me)
2026-10-26 11:20 AM ET | CONFIRM | C5 | PR#38 67d54efa | packet c40fc677 regen identical (13 claims/55 evidence/0 disc), scope 30/30, settings 102p/2s, api_v2 3, backend 256p/3s, c5 49/49, v2 178/178, v1 36, mutants 33/33 + 16/16, screens 6/6, persistence toy PASS, exploration test+toy DEFERRED under RULINGS_10, real ~ untouched | carry: R10 item 5 meta rows, units entry + packet to main, full-page shots, 390 px wrap, stamp skew | by=Verdict
