# D3 END CHECK — PR #40 (bon3head/lasse), Verdict, Mon 2026-10-26 12:36 PM ET

**Overall result: CONFIRM (PASS).** 0 FAIL. Nothing is DEFERRED. I scored this once.

## Unit
- PR #40 (draft, open, not merged). Branch `cursor/v2-d3-handoff-export`. Head 560dbf158897b4d4e213d762c4d16084b202479c, rechecked live at 12:33 PM ET: unchanged, 2 commits, 46 changed files. Base 6b2557e2344fa2e97f9852914b0c1baa719913f7 (C5 merged).
- Builder bc-781acd6c-f5cd-561f-9f55-fa6cbf9c0b1c. Tier B, claude-sonnet-5-5 high, about 26 of 45 agent-minutes. Commits at 11:49 and 11:52 AM ET.
- Main moved during the review (now 9bf6acdc). The moves are B2r only and touch no D3 path. Every D3 file is new except the granted c1_router edit, whose base blob is unchanged on main.
- I read Lingxi's Engineer Bot claims and re-derived each one below. Only one was wrong: the builder's reason for the baseline gap (see Tests).

## Gate receipts (main receipts.log)
- L413 11:25 COMMITTED: launch package, prompt a1979d08.
- L414 11:29 GATE-PASS D3: prompt a1979d08, base 6b2557e2, 45/90, by=Plan Auditor.
- **L415 11:29 BRIEF-CHANGE D3** grants c1_router.test.mjs (1d438530, blob b6fe8b44), L115-130 only, with Verdict conditions (see the L415 grant check).
- L416 11:28 LAUNCH (bc-781acd6c, a1979d08, 6b2557e2, sonnet-5-5 high, 45/90, by=Lingxi). L421 11:28 is the structured launch line: brief 2e40b58e, branch, 45 agent-min.
- L423 11:43 GATE-PASS D3 "restates PA 11:29 AM ET". It does not repeat the L415 grant.
- Local hashes match:
  - prompt.md sha256 a1979d08… (= prompt_SHA256SUMS);
  - brief.md 2e40b58e… (= L421 brief);
  - the brief text appears verbatim in the prompt (L246ff).

## Binding bars (quoted)
- **Write list (prompt L13-19 + brief "Files"):** `swipe-ui/src/handoff/*` except `outcome.js`, `swipe-ui/tests/v2/d3_*.test.mjs`, `impl/backend/api_handoff.py`, `impl/backend/tests/test_api_handoff.py`, `audit/data/D3/`. The prompt adds `impl/swipe-ui/tests/v2/c1_router.test.mjs` (1d438530, blob b6fe8b44) "for the one change in 'The c1_router carry' below and nothing else", and L415 grants it.
- **Data shape:**
  - `.json` = canonical JSON of the package without `package_sha256`; its sha256 equals `package_sha256`; file name `lasse_package_<package_sha256>.json`.
  - `.md` = the rendered prompt bytes; file name `lasse_prompt_<first 8>_<agent>.md`.
- **Backend:**
  - `POST /package` is cached by (id, version) and returns 500 `{error}` on failure.
  - `POST /render`: repo_path must be an existing local directory, else 400.
  - `GET` .json and .md downloads.
- **Launch strings (only these):**
  - cursor deeplink, shown only when the URL is at most 8,000 characters (UNVERIFIED; otherwise "Too long for a link, use Copy"), plus `agent -p "$(cat …)"`;
  - `claude -p "$(cat …)"`;
  - `codex exec "$(cat …)"`;
  - generic: none.
- **UI:**
  - Generate / Target (default agent from settings) / Preview (read-only) / Export (Copy via writeText, Download .json and .md, launch strings).
  - After export, "Mark outcome" lazy-imports `./outcome.js` and shows a placeholder until that file exists.
- **Behavior tests and acceptance:**
  - copy toy (PASS / truncated FAILS);
  - download toy (.json sha = package_sha256 / mismatch FAILS);
  - allow-list scan (any other deep link or CLI FAILS);
  - default agent follows settings;
  - repo_path validation.
- **Prompt defaults:**
  - Q3: 403 `{"error":"flag handoff is off"}` on every route, with nothing in impl.handoff called; the screen shows "Handoff is off" with no fetch.
  - Q4: status codes.
  - Q5: .md query validation.
  - Q6: settings → generic fallback.
  - Q7: Store-list cache, no meta rows.
  - Q8: Node clipboard stub.
- **Prompt carries:**
  - no network (injectable fetcher seams);
  - api_handoff sixth in MODULES plus a direct import test;
  - v1 stays at 36;
  - real ~ untouched;
  - screens per prompt L205-206.

## Per-bar verdicts

| # | Bar | Verdict | Evidence |
|---|---|---|---|
| 1 | `.json` = canonical(package minus package_sha256); sha256 == package_sha256; `lasse_package_<sha>.json` | PASS | B3 (embeds sha) killed; V9 (prefix) killed; V18 (UI hash check removed) killed; test_api_handoff embedded-sha test |
| 2 | `.md` = rendered prompt bytes; `lasse_prompt_<sha8>_<agent>.md` | PASS | B6 (1 byte truncated) killed; V10 (sha7) killed; V17 (text_sha256 check removed) killed |
| 3 | POST /package builds + stores, cached by (id, version), 500 {error}; failed build not cached | PASS | B4 (cache removed), V4 (version ignored), V8 (failure → 200 {}) all killed; counting fakes |
| 4 | POST /render; repo_path must be an existing dir, else 400 naming the path; non-string 400; null/"" = none | PASS (note) | V31 (bad path accepted) killed by 3 tests; V30 ('' sent) killed. V5/V6/V32/V33 survive as behavior-equivalent: render() maps FileNotFoundError/NotADirectoryError to the same 400 naming the path, so either guard alone holds the bar (see Notes 4) |
| 5 | GET .json / .md downloads; .md validates agent + repo_path like render (Q5) | PASS | V26 (UI drops repo_path) killed; V7 (agent check off) killed; test_download_md_validates_agent_and_repo_path_like_render |
| 6 | Launch strings exactly the brief's; cursor ≤ 8,000 else "Too long for a link, use Copy"; generic none | PASS | model.js strings equal the brief byte for byte; V11 (≤→<), V12 (8000→16000), V13 (codex form) all killed |
| 7 | Steps Generate / Target / Preview (read-only) / Export | PASS | render.js data-state generate/target/preview/export; read-only textarea; V28 (Retry unwired) killed; 12 screens |
| 8 | Default agent from settings, generic fallback (Q6) | PASS (note) | V14 (no fallback) killed; 404/500/network/bad/missing variants tested. V15 (late settings overwrites a manual pick) survives; it is a race that is not tested (Notes 5) |
| 9 | Copy toy: writeText bytes hash == text_sha256 PASSES; truncated copy FAILS; clipboard error keeps Download | PASS | B2 killed; V21 (error hides downloads) killed |
| 10 | Download toy: .json sha256 == package_sha256; mismatch FAILS | PASS | B3 killed (3 tests); V18 killed |
| 11 | Allow-list: any other deep link or CLI string in handoff/* FAILS; toy plants a link in a temp copy | PASS (note) | V22 (vscode://) and V23 (aider) killed; the builder's toy plants 9 strings. V24 `ollama run` and V25 `npx claude-code -p` survive; this is a fixed-name-list thin spot (Notes 6) |
| 12 | Mark outcome after export only; lazy `./outcome.js`; placeholder while the import fails; no outcome.js | PASS (carry) | V19 (no placeholder) and V20 (shown before export) killed; outcome.js absent at head; finding (2) below |
| 13 | Default-off flag: 403 on all 4 routes, nothing in impl.handoff called; screen "Handoff is off", no fetch | PASS | B5, V1, V2 and V3 (gate removed per route) killed; V16 (flag ignored) and V27 (off state fetches) killed; in-process and HTTP tests |
| 14 | c1_router carry under L415 | PASS | see the L415 grant check |
| 15 | Write only the listed files | PASS | 45 added + c1_router = 46 = PR file list; 0 off-list |
| 16 | Canonical JSON; sha over canonical/raw bytes | PASS | store.canonical_json; .json self-check; B3 |
| 17 | No network; injectable fetchers; real ~ untouched | PASS | PDF_FETCHER/FILES_FETCHER seams; `/home/box/.lasse` absent after every run, mutant and regen |
| 18 | api_handoff sixth in MODULES + direct import test; api_v2 unedited | PASS | api_v2.py 4210ef7f base = head; test_module_imports_directly_and_is_sixth_in_the_registry |
| 19 | v1 `run-tests.cjs` stays 36 | PASS | 36 passed, 0 failed on head and base |
| 20 | Screens (prompt L205-206) | PASS (note) | see Screens |
| 21 | RESULT contents (L232-242) | PASS | stamp, head/base, per-file sha256 and blob, unified diff, verbatim test output, toys, cache counts, Q1-Q8, manifest sha, about 26 of 45, model |

## L415 grant check (c1_router.test.mjs)
- The grant covers exactly this file (1d438530, blob b6fe8b44), L115-130 only.
- Base blob b6fe8b44 → head f806aced (sha256 b2e86f8d). The only diff is one inserted line, head L122: `    importModule: async () => { throw new Error('not built'); },`. It sits inside the createRouter options within L115-130.
- These are kept unchanged:
  - the L118 hash `#/handoff/2401.00001`;
  - the 500/200 fetch stub;
  - every assertion, including `assert.match(root.innerHTML, /Coming soon/);` (base L129, head L130).
- **Condition 1, diff limited to L115-130: MET.**
- **Condition 2, full v2 suite green: MET.** Head v2 252/252. Standalone c1_router 18/18 on head (about 136 s).
- **Condition 3, toy FAILs on the app.js:209 no-refetch mutant and PASSes on head: MET.**
  - My B1 reproduced it: `render({ force: true })` → `undefined`; c1_router not ok 14, # fail 1 (killed).
  - Head passes 18/18.
  - These match the builder's c1_router_toy_mutant_FAIL.txt (17/1) and _head_PASS.txt (18/0).
- The packet's one discrepancy (c1_router counted as an off-brief file) exists because L423 restates the gate without the grant. L415 plus prompt L19 resolve it. It is a NOTE, not a scope break.
- This closes the C3 carry (PA 10:32).

## Scope
- Base→head: 46 files.
  - 45 are added: src/handoff/{index,model,render}.js; d3_{handoff,allowlist,live,support}.test.mjs; api_handoff.py; test_api_handoff.py; audit/data/D3/* (evidence, harness, capture, 12 PNG + 12 .b64, manifest, SHA256SUMS).
  - 1 is modified: c1_router.
  - The list equals the PR file list, and every blob sha matches the connector blobs.
- These are byte-identical at base and head:
  - receipts.log 83cecc16
  - app.js 8cf39737
  - api_v2.py 4210ef7f
  - qa/capture.mjs 5898a8db
  - test_api_v2.py 9ba1be96
  - index.html f15046fb
- outcome.js is absent (D4). No settings/*, library/* or detail/* is touched. No home-like path is committed.
- The checkout skips 26 paths: other units' screen PNGs, identical at base and head and irrelevant to D3.
- capture_d3.mjs, capture_run.sh, harness.html, serve_fixture.py and mutation_run.py sit under audit/data/D3/. The prompt allows them (L205, "a script of your own under audit/data/D3/").

## Packet
- Regenerated with gen v4.1 from gen/, HANDOFF_UNITS=gen/audit/tools/handoff_units.json, using the fixture inputs.
- **D3_handoff.json sha256 e377db64617c95cd7f322e07b5150fa0a04d8d9fb092f9cf1e843bc4a0f9ea70: BYTE-IDENTICAL.**
- The leak guard is ok (0 exempt identifiers). Blind check: 0 hits (patterns not printed). Units entry e867d282.
- Log: "receipts [225, 414, 421, 423] findings 4 discrepancies 1 claims 14 evidence 57".
- Open findings are brief_change_not_on_gate_line, baseline_mismatch and interface_guess; receipt_format is checked. agent_minutes 26 of 45.
- The units entry and the packet are not on main. That is expected and carried to the merge step.

## Tests (clean copies run_head/run_base; HOME = fresh temp dir; LASSE_FLAGS, LASSE_QA and LASSE_HOME unset; PYTHONDONTWRITEBYTECODE=1; node v22.23.4, py 3.13.5, venv with full requirements incl. pypdf 6.21.2)

| Suite | Builder claim (head) | Head (mine) | Base 6b2557e2 (mine) | Δ |
|---|---|---|---|---|
| test_api_handoff | 38 | 38 passed | absent | +38 |
| test_api_v2 | 3 | 3 | 3 | 0 |
| impl/handoff | 207 | 207 | 207 | 0 |
| impl/backend | 350p/3s | 350 passed, 3 skipped | 312 passed, 3 skipped | **+38** |
| node d3_* | 40/40 | 40/40 | none | +40 |
| node v2/* | 252/252 | 252/252 | 212/212 | **+40** |
| v1 run-tests.cjs | 36 | 36 passed, 0 failed | 36 passed, 0 failed | 0 |

- The 3 skips are the 2 DEFERRED under RULINGS_10 (test_api_settings) and test_live (needs LASSE_LIVE).
- **Baseline reconciliation (finding baseline_mismatch).**
  - The prompt's baseline, 256/178, is C5's 11:20 CONFIRM on C5's own head 67d54efa, which did not contain C3.
  - Base 6b2557e2 has both the C3 and C5 merges. Run on base: test_api_library.py gives 56 passed and c3_*.test.mjs gives 34/34.
  - 256 + 56 = 312 and 178 + 34 = 212, so the gap is reconciled exactly.
  - The builder's numbers are right. The explanation in its RESULT ("because of how this VM counts") is wrong.
  - The deltas are exactly D3's: +38 pytest (= test_api_handoff) and +40 node (= d3_*).
- An earlier run had a "not ok c1_router" on base. I traced it to an env/timeout artifact: the file takes about 136 s, and that run used a short --test-timeout under contention. Base c1_router passes 18/18 standalone, and the full base v2 run is 212/212.

## Mutants (scratch copies of head/mvp + head/spec; temp HOME and LASSE_HOME; output mut/mutants_output.txt, mut/mutants_output_repo_path.txt)
- **Builder's 6, reproduced: 6/6 killed.**
  - B1 app.js:209 no-refetch (c1_router not ok 14).
  - B2 truncated copy.
  - B3 .json embeds sha.
  - B4 cache removed.
  - B5 POST flag gate removed.
  - B6 .md truncated.
  - These match audit/data/D3/mutation_output.txt.
- **c1_router toy:** FAIL on the mutant (B1) and PASS on head (18/18).
- **Mine: V1-V33, 26 killed, 7 survived.**
  - Killed:
    - V1-V3 flag gates;
    - V4 cache version;
    - V7 agent;
    - V8 failed build;
    - V9-V10 filenames;
    - V11-V12 cursor cap;
    - V13 codex form;
    - V14 fallback;
    - V16 flag ignored;
    - V17-V18 hash checks;
    - V19-V20 Mark outcome;
    - V21 clipboard error;
    - V22 vscode://;
    - V23 aider;
    - V26 .md repo_path;
    - V27 off fetch;
    - V28 Retry;
    - V29 destroy listener;
    - V30 '' repo_path;
    - V31 repo_path accepted.
  - Survived:
    - V5, V6, V32 and V33 are behavior-equivalent (two-layer repo_path guard). V31 kills the actual break.
    - V15 is a manual pick lost to a late settings response; that race is not tested.
    - V24 (`ollama run`) and V25 (`npx claude-code -p`) are allow-list thin spots.
- At least one killed mutant covers every binding bar. No surviving mutant breaks a bar's stated behavior under its stated test.

## Screens
- 12 PNGs = 6 states × 390x844/1280x800. The manifest sha256 is a187cc01… and SHA256SUMS is 89f41c14….
- For all 12: decoded .b64 == PNG bytes == manifest sha256 == SHA256SUMS == git blob (b835227b, 52f7d4eb, 70279a32, ac41ead2, 3186a0b5, 6681b3d0, b57bb276, 1e6651ae, eafd86cf, 30b01807, 58f428d8, 60132260). IHDR equals the viewport, and each .b64 is a single line.
- Coverage against prompt L205:
  - normal = handoff-export: Claude Code, `claude -p "$(cat lasse_prompt_23c51e22_claude_code.md)"`, Copy and Download .json/.md, preview 6400 chars / 81 lines;
  - empty = handoff-generate-empty;
  - error = handoff-generate-error, 500 plus Retry;
  - bad repo path = handoff-target-error, "repo_path does not exist: /no/such/dir";
  - extras: target-normal, preview-normal.
  - Nothing required is missing.
- I viewed all 12. They are clean, use design tokens, and nothing overflows; buttons wrap at 390.
- Notes:
  - (a) The error copy reads "Could not build the package. injected". "injected" is the QA _fault message passed through.
  - (b) The capture page is D3's own harness.html mounting the real index.js against a real api_v2 (serve_fixture.py, temp SQLite and LASSE_HOME, fake fetchers, LASSE_FLAGS=handoff,ui_v2), not the router's index.html. That is allowed by L205.
  - (c) No "Handoff is off" shot and no cursor-link shot. Neither is required.

## Findings assessed
- **(2) Mark outcome / interface_guess: PASS, carried to D4.**
  - The brief mandates it. index.js L171-182 imports `ctx.importOutcome ? ctx.importOutcome() : import('./outcome.js')`. On success it calls `mod.mount(host, {...ctx, package_sha256, agent, paper_id})` into `[data-role="outcome"]`. On failure it shows "Outcome tracking is not available yet."
  - The mount(host, ctx) shape is a guess. D4 must either honor it or change it under its own gate.
  - Defect for D4/C6: a later paint() (Copy or Download after Mark outcome) rewrites innerHTML and would wipe a mounted outcome view. Today this is invisible, because outcome.js does not exist.
- **(3) 8,000-char Cursor cutoff: PASS, carried.**
  - The brief mandates it and the prompt's Q2 default covers it. model.js `CURSOR_LINK_MAX = 8000` is commented "ASSUMPTION (UNVERIFIED) … No source in V0 confirms Cursor's real limit". The RESULT also states it. The limit counts the whole URL.
  - V11 and V12 pin it.
  - It stays UNVERIFIED until a V0 source confirms the real limit.

## Notes decided
1. **Receipt order (L416/L421 launch 11:28 before the L414 GATE-PASS 11:29): stamp skew, a NOTE.** Same pattern as C1-C5. Both name prompt a1979d08. Process carry: record the launch only after the PASS lands.
2. **The L423 gate restatement omits the L415 grant**, which causes the packet discrepancy. This is a NOTE; L415 is explicit and on main.
3. **Baseline:** the prompt's 256/178 was stale (it predated C3). The builder's explanation was wrong but its numbers were right. Reconciled above.
4. **repo_path is guarded twice:** _repo_path exists/isdir, and render()'s FileNotFoundError/NotADirectoryError → 400. The test can't tell which layer works. This is acceptable defence in depth; it is why V5, V6, V32 and V33 survive.
5. **Default-agent race:** the test picks a manual agent only after settings resolve. `picked` handles a pick before settings land, but no test covers that (V15).
6. **Allow-list scan:** SCHEME catches any `x://`. The CLI check is a fixed name list followed by a flag or verb, so unlisted names and hyphenated variants slip through (V24, V25). The bar is met as written, because the toy plants a link and listed CLIs are caught.
7. **sha256Hex returns null without crypto.subtle**, so a non-secure context skips the UI hash checks. The server-side .json self-check still holds.
8. **Leanness: lean.**
   - api_handoff.py 173 lines with 4 routes; public Store API only; no meta rows (Q7).
   - UI: index 233, model 87 and render 144 lines; no dependencies.
   - Nits: the cached package plus the .json sha self-check (belt and braces); the two-layer repo_path guard.

## Smallest fixes
No FAIL, so nothing is required. These are optional, for a later unit under its own gate:
- (a) Widen the CLI regex to `\b(names)[\w-]*\s+(-|exec|run)` and add a planted `npx claude-code -p` to the toy.
- (b) Add a test that picks an agent before settings resolve.
- (c) Paint around the outcome host instead of rewriting it (D4/C6).
- (d) Use human error copy instead of the QA "injected" text.

## Carry-forwards
1. D4: the outcome.js mount(host, ctx) contract `{...ctx, package_sha256, agent, paper_id}` is a guess, and a later paint() wipes the mounted outcome view.
2. The 8,000-char Cursor link cutoff stays UNVERIFIED until a V0 source confirms it.
3. The units entry (e867d282) and packet e377db64 go to main with the merge.
4. Process: launch before GATE-PASS (stamp skew), and the grant is missing from the L423 restatement.
5. Allow-list CLI thin spots (V24, V25) and the untested default-agent race (V15).
6. Screens: the error copy shows "injected", and there is no off-state or cursor-link shot.
7. sha256Hex is skipped in a non-secure context.
8. C2, C3, C5 and R10 item 5 carries are unchanged (not D3's). Delete leaves stored handoff packages, as the prompt notes.

## Proposed receipt line (not written; receipts.log is read-only for me)
2026-10-26 12:36 PM ET | CONFIRM | D3 | PR#40 560dbf15 base 6b2557e2 | packet e377db64 regen identical (14 claims/57 evidence/1 disc = c1_router, resolved by L415), scope 45+1/46, api_handoff 38, api_v2 3, handoff 207, backend 350p/3s (base 312, +38), d3 40/40, v2 252/252 (base 212, +40), v1 36, baseline 256/178 + C3 56/34 = 312/212, mutants builder 6/6 + c1 toy FAIL/PASS + Verdict 26/33 killed (7 survivors behavior-equivalent or thin spots, no bar break), screens 12/12, L415 conditions met, real ~ untouched | carry: D4 outcome mount ctx guess + paint wipes host, 8,000 cutoff UNVERIFIED, units entry + packet to main, allow-list CLI thin spots, stamp skew | by=Verdict
