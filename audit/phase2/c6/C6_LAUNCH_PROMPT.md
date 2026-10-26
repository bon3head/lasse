# Lassë V2 unit C6 launch prompt

Repo: bon3head/lasse. Start from main at 6ba4f718 (6ba4f7185c1fb022f85c7a88f08f57ce07659b31). Main has A1, C1, C2, C3, C4, C5, D1 and D2 merged, and D3 (handoff screen and API). Create your own branch, `cursor/v2-c6-states`, and open a draft PR into main when you're done. Your task is the brief at the end of this prompt (spec/briefs/C6.md, sha256 6e1759d1d775f7735d622eef04cc8757d93323c751762f606df4bae7a7973fe0, git blob b7de7201003992d2b8e15fbda2cea9c69680a187). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief's `swipe-ui/...` and `backend/...` paths mean `impl/swipe-ui/...` and `impl/backend/...`.

Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C6's only agent and you must not spawn any agents. You're not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don't grade yourself. Report what the self-tests show, and Verdict alone scores the bars.

Tier and budget: Tier B (claude-sonnet-5-5, effort high), 45 agent-min (the brief's Tier and Budget lines, and PLAN_V2_TRACK 8f1e711e lines 65 and 231), inside Phase C's 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).

Dependencies: C1 to C5 (router, onboarding, feed, library, detail, settings) are merged on main, and so are A1 (Store, flags, api_v2), D1 and D2. D3 (handoff) is on main at 6ba4f718 (D3 merged). No parallel run: the brief says C6 shares files with C1, C2, C3, C4, C5, D3 (hook lines) and D4 (the same `handoff/` directory), "Never parallel with any of them". In particular C6 and D4 must not run at the same time, and neither may run beside any unit whose write list overlaps yours. If you see another builder's open branch touching a file on your list, STALL and say so. B2 (rec-v3) is held and not merged. Keep the `rec_v3` flag off, don't import `impl.recommender.rec_v3`, and don't depend on, import from, copy, or read B2's branch or PR. Don't read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Never run a seal or a pilot.

Write list: the brief's "Files (write only these)" line, exactly:

- `impl/swipe-ui/src/states/*` (your component and its helpers);
- 1-line hook edits in `impl/swipe-ui/src/app.js`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/library/*`, `impl/swipe-ui/src/detail/*`, `impl/swipe-ui/src/settings/*` and `impl/swipe-ui/src/handoff/*` (never `outcome.js`: D4 owns it; don't create it);
- `impl/swipe-ui/tests/v2/c6_*.test.mjs`;
- `audit/data/C/` (the Phase C screenshot set, its manifest, and your evidence and fixture scripts).

Nothing else. No backend file is on the list: every fault you need already exists (see "Interfaces you call"). If you find you need any other file, don't write it; STALL and name it, because an extra file is allowed only by an allowance written into the GATE-PASS line itself.

## Before any change: environment and baseline

The suite counts on record don't agree, and the difference is the installed Python packages. Verdict's C5 CONFIRM (receipts, 11:20 AM ET) shows backend 256 passed, 3 skipped, v2 178/178, v1 36. D3's builder measured backend 312 passed, 3 skipped and v2 212 at 6b2557e2 after pip-installing numpy, scipy and scikit-learn. Correction (Verdict, D3): the base counts at D3's head 560dbf15 are backend 350 passed, 3 skipped, v2 252/252 and v1 36; `impl/handoff` records 207 (`audit/data/D3/test_output.txt` (sha256 ef3e041d1c6ec69d4361c92f53295500a0fbb67b5414a90822f05010d069848c, git blob 11fda15a)). The base you start from (main 6ba4f718, the D3 merge) carries D3's files byte-identical to that head (checked by git blob); the other commits since are audit-only. These numbers are a reference only. So, before you edit anything:

1. Record your environment: `python3 --version`, `node --version`, the full `python3 -m pip freeze`, and every package you installed yourself (name, version, and the command). Install only what the existing suites need (`impl/backend/requirements-v2.txt` and what the tests import); don't add a dependency to any file.
2. On the untouched base 6ba4f718, run `python3 -m pytest impl/backend` and `python3 -m pytest impl/handoff` from `mvp/meta-ai-v0/`, and `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs` from `impl/swipe-ui/`. Save the output under `audit/data/C/baseline/` and give each summary line verbatim in your RESULT.
3. Compare your baseline with the numbers above and explain any difference by the installed packages. Your final counts are judged against your own baseline: every baseline test still passes, plus your c6 tests.

## Binding rulings

These RULINGS files on main bind you. Each item below that names C6, Phase C's close, or an interface you call or edit hook lines in is quoted verbatim, per RULINGS_3 item 3. All 18 RULINGS files were checked on main 6ba4f718:

- `audit/phase1/U0_GATE_RULINGS.md` sha256 30000a3b9f02984dfa49433bbf576a29986268b89cabfd78daf14ec17d951cd2 (git blob 1ec8a3f9)
- `audit/phase1/U0_GATE_RULINGS_2.md` sha256 af71deb60bf99444203ea09252a3c164dac246e8755260f182b553b552584f33 (git blob ebb3a30b)
- `audit/phase1/U0_GATE_RULINGS_3.md` sha256 3960ac3f47350bc186b5b285f650ac8a3adc20710e76e8c4c77b766f05fb53f0 (git blob 213f0823)
- `audit/phase1/U0_GATE_RULINGS_4.md` sha256 7cf4bbc5d83559dbc96d246bbe9382cac47cde88d101b2a33bf2cf23b80b466c (git blob 055c92c0)
- `audit/phase1/U0_GATE_RULINGS_5.md` sha256 9efeae879aa5fb4550164a86f6a1193496325ce2b4190e90515bc5488a07d2dc (git blob 1e963c79)
- `audit/phase1/U0_GATE_RULINGS_6.md` sha256 02c45765c3ef0c85aacfb1eb03ead190cdc185ccf87a5f73b862d7d76addd0b3 (git blob f5b618d0)
- `audit/phase1/U0_GATE_RULINGS_7.md` sha256 6d0d0fb1985cea97cdff3a428354ad5ea90e55dcb364a0ea6e83614a29b7c6c3 (git blob d99df367)
- `audit/phase1/U0_GATE_RULINGS_8.md` sha256 9f09a0590c967a6380dfa49ed246f512409ed08964ef6176e1a85105c6cc1bcc (git blob cd9b9147)
- `audit/phase1/U0_GATE_RULINGS_9.md` sha256 fe71d9deab8f1a2bde9349f4528935f0af62242eceb733883de2a04947eeeb6f (git blob dee88cb5)
- `audit/phase1/U0_GATE_RULINGS_10.md` sha256 8b5f72c276b0a9f2f374a0fb3e806d70c21858676753a1c9d637264bea21f8ba (git blob d58074fc)
- `audit/phase1/U0_GATE_RULINGS_11.md` sha256 7e958daee1e6136b3c58230c462df1eafc95e1f7f9e0c8647fd770c2e0590d52 (git blob 9116aa97)
- `audit/phase1/U0_GATE_RULINGS_12.md` sha256 c9362168a084f251887196bcc161d2e48c0573170175f93ed1a569cbfaa2c1d4 (git blob 1b392f5e)
- `audit/phase1/U0_GATE_RULINGS_13.md` sha256 d5f600abd1ba90180f606d55f593c00e9ee14ecc31740ac88b503d9c340d6a48 (git blob 62267540)
- `audit/phase1/U0_GATE_RULINGS_14.md` sha256 255859743940c54750c8d395949a0d7eba4d219e296bc7f570b9b34444a7b795 (git blob 2a5e029c)
- `audit/phase1/U0_GATE_RULINGS_15.md` sha256 267ec9a3f1bf519bcd598b5014aad855dcbd26208bdbe8310999587c27fd2b88 (git blob af6ec9cb)
- `audit/phase1/U0_GATE_RULINGS_16.md` sha256 e035aaeb5f24c1e2857eae1259b56b7b73faf61792dfc7f08e295f5e24db089c (git blob 57328d90)
- `audit/phase1/U0_GATE_RULINGS_17.md` sha256 dd1ecf3a1dd7f6e91a8f3f648f5b63d268c057eb6c664bf5ccfa46ad3784d157 (git blob 4da06bb2)
- `audit/phase1/U0_GATE_RULINGS_18.md` sha256 9271d8abc39beafe0f8cc6de1763a9c74785700745a874c24d0c998e4bf26aa8 (git blob 812246a8)

No RULINGS item names C6. The quoted items touch the Phase C screenshot set (RULINGS (1) item 5, RULINGS_10 item 4), D3's download (RULINGS_2 item 3, which your `handoff/*` hook must not change), the `_fault` path you inject faults through (RULINGS_6 item 1), the router and Store write rule (RULINGS_9 items 5 and 7), and the meta rows C5's delete leaves (RULINGS_10 item 5). Not quoted, with the reason: the other items of RULINGS (1) (Phase A and U-track notes); RULINGS_3 items 1-2 (Store meta call form; you write no backend code and call no Store API); RULINGS_2 items 1-2, RULINGS_4, RULINGS_5, RULINGS_7, RULINGS_11 and RULINGS_12 (they rule on other units' scoring, sizing or test steps, and none names C6 or a screen, route or file you touch); RULINGS_6 items 2-6 (the A1 test fix procedure, done); RULINGS_8 (binds C1's cold-start seam, which you don't call); RULINGS_9 items 1-4, 6 and 8 and RULINGS_10 items 1-3 (C2's and C5's own bars). RULINGS_13, RULINGS_14, RULINGS_15, RULINGS_16, RULINGS_17 and RULINGS_18 (new on main since the pre-D3 base) were each read in full: every item is a B2r ruling (pilot, sizing and launch procedure for the held rec-v3 unit) and none names C6, a state screen, `swipe-ui`, `handoff/*` or D3, `settings/*` or C5, or a backend API you call, so none is quoted. You must not read or act on them.

### `audit/phase1/U0_GATE_RULINGS.md` (30000a3b), item 5

Binds no bar. It is quoted because it names Phase C, whose screenshot set you produce: Verdict may compare your shots with the frozen U5 baseline. You don't need or read those baseline shots.

```text
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
```

### `audit/phase1/U0_GATE_RULINGS_2.md` (af71deb6), item 3

This item binds D3. It is quoted because you add hook lines in `handoff/*`: the `.json` and `.md` downloads and their hash checks must behave byte for byte as before.

```text
3. D3 download body (log-only; schema handoff_package 751446a4 is unchanged). The .json download is the package's hash body: the package without package_sha256, so its sha256 equals package_sha256. It is not a HandoffPackage instance and has no schema-validation bar. The stored package keeps package_sha256 and validates as before.
   - Toy: the download's sha256 equals package_sha256 and the stored package validates (PASS). A download with package_sha256 embedded whose sha256 still equals package_sha256 is impossible, so a claim of one FAILS.
```

### `audit/phase1/U0_GATE_RULINGS_3.md` (3960ac3f), item 3

This is the rule this prompt follows.

```text
3. Launch-gate rule, from now on: every launch prompt must quote, verbatim, each ruling item in any audit/phase1/U0_GATE_RULINGS*.md on main whose text names the unit or an interface that unit owns or calls. It must also list those files with their sha256. At each launch gate, Plan Auditor greps every RULINGS file for the unit ID and for its owned and called names.
   - Toy: a C2 prompt missing RULINGS_2 item 2 or RULINGS_3 item 1 gets GATE-REVISE (FAIL). A prompt quoting both with matching hashes PASSES that check.
```

### `audit/phase1/U0_GATE_RULINGS_6.md` (02c45765), item 1

It is quoted because your fault tests and screens go through api_v2's `_fault` handling (A1 bar 6: "`_fault` is ignored unless `LASSE_QA=1`"). `api_v2.py` and its test stay unchanged.

```text
1. Allowed. Only that one test file changes. `api_v2.py`, `MODULES`, `test_modules_tuple_matches_spec`, and the flags and `_fault` assertions stay byte-for-byte. No other A1 file is touched.
```

### `audit/phase1/U0_GATE_RULINGS_9.md` (fe71d9de), items 5, 7

These items bind C2. Item 5 is quoted because it fixes the Store write rule and names the put/set_meta window (C2's, not yours). Item 7 is quoted because it fixes the router contract for screen units; your brief separately allows 1-line hook edits in `app.js` (gate question 2).

```text
5. Atomic writes: not a C2 bar, and the brief doesn't ask for them. The prompt's atomicity requirement and its fault-injection test are struck. C2 writes only through Store's public API, as RULINGS_2 item 2 and RULINGS_3 item 1 say. Touching `store.db` or any private Store member is a defect. The order is: check get_meta, then put the SwipeEvent, then set_meta. A crash between the two writes can leave a duplicate on retry, and that's detectable; the reverse order would silently lose the event. C2 names this window in its RESULT as a known gap.
7. Router: C2 does not edit app.js. feed.js adds `mount` and keeps its v1 `Feed` export.
```

### `audit/phase1/U0_GATE_RULINGS_10.md` (8b5f72c2), items 4, 5

Item 4 binds Verdict at Phase C close, which your screenshot set feeds; it means the exploration toy stays DEFERRED and you add no exploration screen or state. Item 5 binds C5 and is quoted as a carry that is not yours.

```text
4. At Phase C close, Verdict scores C5 on every other bar and records the exploration toy as DEFERRED, not CONFIRMed. If Justin closes B2 as FAIL, so that no rec_v3 will exist, what happens to this toy is his call (ASK-JUSTIN). It is not closed by default.
5. Carry-forward, not C5's to fix: `delete_user` leaves C2's `event_id:` and `undone:` meta rows. Because v1 feed_ids are deterministic, a re-onboarded user can match a stale `undone:` marker. C5 names this in its RESULT. Fixing it needs either an A1 public meta delete or a change to C2's marker key, and either one goes through its own gate.
```

## Plan: PLAN_V2_TRACK.md sha256 8f1e711e94241bf4176380b041b0dd0d255e95386cd14358257c5544029c02c4

C6 section, lines 231-239, verbatim:

```text
### C6 Errors and empty states (45 agent-min)
- **Inputs:** C1-C5 screens, D3.
- **Lane, tier and area:** Lingxi; Tier B; area swipe-ui/src/states/*, plus 1-line hooks in each screen, run after the screen units close.
- **Behavior:** empty feed, empty library, offline or API failure, stale ingest, a paper with no repo, license UNKNOWN, and package generation failure. Each has text and a retry or next action, and none shows a blank screen.
- **Tests:** inject each fault and assert the state renders.
- **Toy:** API returns 500 and the error card with Retry shows, so it PASSES. A blank screen FAILS.
- **Deps:** C1 to C5, D3.
- **Phase C close:** screenshots of every screen in normal, empty and error states at both viewports, plus Verdict's check.

```

Global rules that bind every unit, verbatim (lines 54, 56, 65, 69-72, 74-92, 96):

```text
- Every v2 unit brief, launch, result, verdict and gate message starts with the protocol stamp line: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from | to | unit | ref`. The unit is this plan's id (V0, X0, U0, A1 ... E). The ref is the gate_hash, spec-section sha, commit or PR head it acts on.
- Write rules (protocol section 4): Plan Auditor writes only audit/phase*/. Only Grok Bot writes main and receipts.log. Cloud builders write only their own branch.
- **Tier B:** Sonnet 5.5. For feature builds: A2a, A2b, B1, C1-C6, D1, D3 and D4.

## Usage rules
- Parallel builders only where units share no files (see each unit's Area). swipe-ui/src/app.js routing is owned by C1, which stubs every route. Later screen units add only their own files. poller/rate_limits.py is owned by A2a, and A2b imports it.
- Each unit's end batch reports actual agent-minutes vs budget, plus the model used.
- Fleet bots (Research Arbiter, Axiom, Verdict, Jolt) do not count against the cap of 5. Cloud builders do.

## Process rules (all units)
- **Gate:** Plan Auditor gates U0's spec hash once.
  - Each later unit's launch check confirms only that its brief equals its U0 spec section, matched by sha256.
  - Mid-run brief changes are logged only, unless they touch a locked metric, test, seal, bar, budget or iteration count (v1.22g).
- **Verdict:** one end check per phase (Jolt critiques the same screenshots, advisory). It re-runs the tests, scores the bars and checks the screenshot manifest.
  - A phase FAIL names the failing units. Each failing unit's FAIL counter goes up by 1.
  - Builders self-test with the unit's behavior tests and never self-grade the bars.
- **Kill:** a unit is killed at 3 FAILs or 2x budget, with no counter reset. Model promotion follows v1.16 and v1.16b. A killed unit goes to Justin.
- **Cap:** at most 5 agents running at once across all Lassë work, with 1 agent per unit and no spawning. Lingxi schedules. U7r3 has priority on slots until it closes.
- **Receipts:** batched, one line per unit at launch and one per phase at close.
- **Flags:** every new behavior is behind a default-off flag until Verdict CONFIRMs its phase and it is merged under the Merge rule. Turning rec-v3 on by default is always Justin's call. The recommender is named "rec-v3".
- **Sources:** cite only what V0 marks VERIFIED.
- **Licenses:** an UNKNOWN license blocks code reuse and never blocks display.
- **Screenshots (each phase close):**
  - Use real running-app screenshots of every screen the phase touched, in normal, empty and error states, at 390x844 and 1280x800.
  - Recommender phases also need a before/after feed (v1 vs rec-v3) for the same persona and seed.
  - Files go in audit/data/<phase>/screens/, with a manifest.json listing screen, state, viewport and sha256.
  - Toy: if a manifest is missing a touched screen or state, or an image hash doesn't match, it FAILS. A complete manifest with matching hashes PASSES.
- **Unit brief format (U0 must supply all of these for every unit):** inputs; the data shape first; files or area touched; behavior tests; acceptance criteria with a toy case that can fire both ways; budget in agent-minutes; dependencies.

- Repo: id (owner/name), url, spdx, license_state, stars, default_branch, languages[], fetched_at.
```

Schedule, verbatim (lines 308 and 318):

```text
  - B3 after D4. C6 after C5 and D3. E after everything.
| C | C1, then C2, then C3, C4 and C5 in parallel; C6 last (all B) | 3 | 315 |
```

## Interfaces you call

- Router (`impl/swipe-ui/src/app.js` (sha256 b58a2a8520060cda6f5f1a3fff225ce51e8ea478a1e2fe2340a20da5fde7ef43, git blob 8cf39737)): `ROUTES` maps hashes to `./onboarding/index.js`, `./feed.js`, `./library/index.js`, `./detail/index.js`, `./settings/index.js` and `./handoff/index.js`. `mount(rootEl, ctx)` gets ctx = {api2, userId, navigate(hash), flags, hash, params}; a returned handle may carry `ready` and `destroy()`. The router's own error (line 81, `renderRouterError`) shows "Something went wrong", the message ("The server answered <status>." or "The server could not be reached.") and a Retry button with `data-router-action="retry"`; line 209 re-renders on that click. C1's `c1_router.test.mjs` asserts those strings, "Coming soon", "Page not found" and the `#/feed` links.
- Faults (`impl/backend/api_v2.py` (sha256 f7d753563db9b3001917d2776d479b74d12784cbe67c2391339b1b274d4bc05b, git blob 4210ef7f)): with `LASSE_QA=1`, `?_fault=500` answers 500 `{"error": "injected"}` before any route runs, `?_fault=empty` runs the request against a fresh in-memory Store (so it sees no profile and no papers), and `?_fault=slow` waits 3 s. Without `LASSE_QA=1`, `_fault` is ignored. Screens don't add `_fault` themselves: in Node tests inject a fake fetch (`ctx.fetch`, as C3-C5 and D3 do); for screenshots wrap fetch in a harness of your own under `audit/data/C/` that appends `_fault` to the one call you are faulting. "Offline" is a fetch that rejects (a `TypeError`), not an HTTP status.
- Flags (`impl/backend/store/flags.py` (sha256 14e48f2f6313e975966aad23be3472cb630c2bcb1ab344319631d949c8a20e5a, git blob 27e00eb4)): `FLAG_NAMES` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, all default off. You can't add a flag (gate question 3).
- Stale ingest (C5, `impl/backend/api_settings.py` (sha256 ae5e43e54fca05b02f54ae53073479d3ce70759d0d511f45a05cc12f841dc76c, git blob 4d3c9a06)): `GET /api/v2/ingest/status` reads `ingest_runs.jsonl` under `lasse_home()` (= `LASSE_HOME`, else `~/.lasse`) and returns `{by_source, stale}`; a usable line has `source` in ("arxiv", "hf", "openalex", "s2", "github") and a parseable `finished_at`; `stale` is true when no source finished in the last 48 h (`STALE_AFTER`), which includes a missing or empty log. C5's settings screen (`impl/swipe-ui/src/settings/index.js` (sha256 77ed7493e18316d02b68beadbc35c0d1823ff7268bff976131d5db64f75a1562, git blob dc7d4022), `impl/swipe-ui/src/settings/model.js` (sha256 210c54d81c6a4ff14b9cf7393d0fbd41ad57fcfb2ac1b829c1853e846340e253, git blob 0cfcd599), `impl/swipe-ui/src/settings/render.js` (sha256 caa2a79d9e857268ff94e9df14aa29aac8f22da60acc0a5297ff7793dc0304b6, git blob d8f7af95)) already shows its own "Stale: ..." banner with `data-ingest="stale"`; `STALE_HOURS` is 48. Your 72 h-old run-log test writes that file in a temp `LASSE_HOME`.
- No repo and license (C4, `impl/swipe-ui/src/detail/model.js` (sha256 e1bb8643eb615d849bdb019faddea8416d99f6438380afa8b5783f5b85300898, git blob 6fafe244), `impl/swipe-ui/src/detail/render.js` (sha256 605546933df1203cf52ab98195638d6949eed22f16cabdf7a2617cc99c1b09ca, git blob f5940209)): detail shows "No code linked" when `repos` is empty (`noCode`), shows "No license detected" when `spdx` is null, and shows code actions (clone URL, repo files) only when the card's `code_actions` is non-empty. The plan says an UNKNOWN license blocks code reuse and never blocks display: `license_unknown` keeps the paper visible and adds no code action.
- Library (C3, `impl/swipe-ui/src/library/index.js` (sha256 15c0ce836a1135ab111e1d075158eb2967154d1195585c3ba79acb4407729d35, git blob 7a032041), `impl/swipe-ui/src/library/model.js` (sha256 bcb1e06d15b3269c52809db2d3f8c9162bb988105eea19e4cb8f7a00736830bc, git blob 732b2b67), `impl/swipe-ui/src/library/render.js` (sha256 cc14cc31e78892071c1b3fcd8dddb8108f031ca1678683ec55a77c9fa8c6c834, git blob 8550c684)): the screen takes `ctx.fetch`, else `globalThis.fetch`, and puts `data-screen="library"` and `data-state` on its root (D3 does the same with `data-screen="handoff"`). Keep those attributes when you hook a state in.
- Handoff (D3, on main at 6ba4f718 (D3 merged)): `impl/swipe-ui/src/handoff/index.js` (sha256 359f68a288fb4fedc5fe89bd28a23c82f81c8fdd36f9a7d83af1de3eb3b54ecb, git blob 7eb103a6), `impl/swipe-ui/src/handoff/render.js` (sha256 4ab32ea4569509297846a38b7cc123423785e858075bdb81e4553aba847e2a06, git blob 942da624) and `impl/backend/api_handoff.py` (sha256 169c65147d2caec84a176412957e76f64318b07a2e507b62116a261493404087, git blob 3dea10b0). The screen is off ("Handoff is off", no fetch) unless `ctx.flags.handoff` is true. `generate()` POSTs `/api/v2/handoff/package`; any failure shows `renderError(view, message)`: "Could not build the package. <message>" with `data-action="retry"`, and Retry calls `generate` again. The API answers 403 while `handoff` is off, 404 for an unknown paper and 500 `{error}` when a fetcher or the build fails; tests replace the network through the `PDF_FETCHER` and `FILES_FETCHER` module seams in `api_handoff.py`. Your `package_failed` hook goes on that error path and must keep Retry wired to `generate`. D3's own tests (`d3_*.test.mjs`) assert this markup; they must still pass unchanged.
- "Mark outcome" (D3): after export, D3 lazy-imports `./outcome.js` and calls its `mount(host, ctx)` on the `[data-role="outcome"]` element, with ctx extended by `package_sha256`, `agent` and `paper_id`; while that import fails it shows "Outcome tracking is not available yet." That `mount(host, ctx)` shape is D3's guess at D4's interface, and D4 decides it (`spec/briefs/D4.md` (sha256 e442c4d4c960390ec353021cc449a27c669ba73fd9f92da90061047032d57a66, git blob 514a4d84)). Don't create `outcome.js`, don't change that call, and don't add a state kind for it.
- Capture: C1's `impl/swipe-ui/qa/capture.mjs` (git blob 5898a8db at 6ba4f718) is read-only; read its usage line, and wrap it from a script under `audit/data/C/` if it doesn't fit. D3's `audit/data/D3/` has a fixture server and a harness you may read for the pattern; don't edit them.

## Hook rules

- "1-line hook" means: in each hooked file, one import line for `states/index.js` plus, at each state site, one line that calls `render(kind, el, {...})`. No other change to that file. Give each hooked file's unified diff in your RESULT with its added and removed line counts.
- Keep every string, `data-*` attribute and button wiring that an existing test asserts (C1-C5 and D3 tests, and v1's `tests/run-tests.cjs`). You may not edit another unit's tests. Pass the existing message through `message` and keep Retry on the same handler. If a hook can't keep an existing test passing, leave that site alone and name it in your RESULT.
- v1 must keep working: `SwipeDeck.js` and `feed.js` also serve v1. A hook there runs only on the v2 path (the router mounts it only when `ui_v2` is on); with `ui_v2` off the v1 output is unchanged and `node tests/run-tests.cjs` stays at 36 passed.
- Screens stay non-blank: no state replaces a screen's root with nothing. "Blank" means the screen root has no visible text and no button (the brief).
- No network in any test or screen. Every test and capture run uses a temp `HOME` and a temp `LASSE_HOME`, a temp SQLite file, and never the real `~/.lasse`.
- Node test runner: use the glob form, `node --test "tests/v2/c6_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"`. Run pytest from `mvp/meta-ai-v0/` and don't add a conftest.py. `impl/swipe-ui/package.json` has no dependencies and isn't on your list: use Node built-ins, or STALL. You may import C1's test helpers (`c1_support.test.mjs`) read-only.

Don't edit any of these (each belongs to another unit, or is shared):
- A1's files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, their tests, `audit/data/A1/`.
- Every backend route file and test: `impl/backend/api_profile.py`, `api_feed.py`, `api_library.py`, `api_detail.py`, `api_settings.py`, `api_handoff.py`, and `impl/backend/tests/*`.
- C1's `impl/swipe-ui/index.html` and `impl/swipe-ui/qa/*`; `impl/swipe-ui/src/gestures.js`, `accessibility.js`, `designTokens.js` (reuse them read-only); every test outside `c6_*` (`c1_*` to `c5_*`, `d3_*`, v1 `tests/*`).
- D1's and D2's `impl/handoff/*`; D4's `impl/swipe-ui/src/handoff/outcome.js`, `impl/backend/api_outcome.py`, `audit/data/D4/`, `audit/data/D/`; `impl/poller/*`, `impl/license_gate/*`, `impl/recommender/*`; every other unit's `audit/data/<unit>/`.

## Screens evidence (Phase C close)

- 30 PNGs: {onboarding, feed, library, detail, settings} x {normal, empty, error} x {390x844, 1280x800}, real running-app screens, in `audit/data/C/screens/`, with `audit/data/C/screens/manifest.json` = `[{screen, state, viewport, file, sha256}]` (sha256 over the raw PNG bytes). Run api_v2 with `LASSE_FLAGS=ui_v2` (add `handoff` only where a screen needs it), `LASSE_QA=1`, temp `HOME` and `LASSE_HOME`, a temp SQLite file and fixture data. Say in your RESULT how each (screen, state) was produced (which fault or fixture).
- The GitHub connector returns PNGs lossy, so Verdict can't check a PNG's sha256 from the repo alone. For every PNG, also commit `<file>.png.b64` beside it: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C/screens/SHA256SUMS`. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG's git blob must all agree.
- The 8 kinds: also save one render of each kind (text plus its action button) as test output under `audit/data/C/`, so the "all 8 kinds" bar can be checked without the screens.

## Open carry-forwards that are not yours

- C3 CONFIRM carry (receipts, 11:00 AM ET): `getQuery` on the library handle (`impl/swipe-ui/src/library/index.js` (sha256 15c0ce836a1135ab111e1d075158eb2967154d1195585c3ba79acb4407729d35, git blob 7a032041), line 136) is dead. It's C3's; don't use it, edit it or remove it, even though you add a hook line in that file.
- C2's refresh repeat (a Verdict carry on C2: the feed's Refresh can return papers already shown). It belongs to the unit that wires B2 into the feed, not to you. Your `empty_feed` Refresh action re-runs the existing feed load and doesn't change what it returns.
- RULINGS_9 item 5: the put/set_meta window in C2 can leave a duplicate SwipeEvent after a crash. It's C2's known gap; you write no Store data, so you add no window of your own.
- C5 CONFIRM carries (receipts, 11:20 AM ET): "R10 item 5 marker, units entry + packet to main, LASSE_HOME guard set-only, 390 px wrap". They are C5's; don't fix them. C5's `lasse_home()` only checks that `LASSE_HOME` is set, so set it to a temp dir and use a temp `HOME` too in every test and capture run. If a 390 px settings screenshot wraps badly, name it; don't restyle C5's screen beyond your hook line.
- D3's `outcome.js` `mount(host, ctx)` call is a guess at D4's interface. D4 owns the outcome-view mount contract; leave it alone. Known D3 defect (Verdict D3 carry): a later Copy or Download repaint of the handoff screen wipes the mounted outcome view. It is D4's to fix; your `handoff/*` hook lines must not make it worse, and your error/empty states must not rely on the outcome view surviving a repaint.
- Verdict D3 carry: the 8,000-character Cursor link cutoff in D3 is UNVERIFIED against Cursor itself. Don't assert it in a c6 test or rely on it for a state.
- Verdict D3 carry: D3's command allow-list misses `ollama run` and `npx claude-code -p`. It is D3's/D4's gap; don't edit the allow-list or add states for those commands.
- Verdict D3 carry: the race between the settings load and the agent pick on the handoff screen is untested. Don't fix it; if a state you add can show during that window, name it in your RESULT.

## Open questions for the gate

None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.

1. Write list. Default: the brief's Files line only, with no extra file. If Plan Auditor wants to allow any extra file (for example an edit to another unit's test whose assertion a hook would break), the allowance phrase must be in the GATE-PASS line itself; without it, the file is off limits and you report the conflict.
2. `app.js` hooks. PLAN_V2_TRACK:70 gives routing to C1, and RULINGS_9 item 7 bars C2 from editing `app.js`; your brief lists "1-line hook edits in `swipe-ui/src/app.js`". Default: allowed as the brief says, limited to `renderRouterError` (line 81) and the router's offline/API error path, with the route table, `matchRoute`, the ctx keys and the line-209 Retry wiring unchanged.
3. Default-off flag. The brief says new behavior sits behind a default-off flag, `FLAG_NAMES` is fixed in A1's `flags.py`, and that file isn't on your list. Default: no new flag; the states are reached only through v2 screens, which the router mounts only when `ui_v2` (default off) is on, and the handoff kinds only when `handoff` is also on. v1 output with `ui_v2` off is unchanged.
4. Where `stale_ingest` shows. Default: on the feed screen, as a notice with an "Open settings" action (`#/settings`), when `GET /api/v2/ingest/status` returns `stale: true`; the feed cards still show. A missing or empty run log counts as stale, as C5's endpoint says. Settings keeps C5's own banner; don't duplicate it there.
5. `license_unknown` versus the brief's "block-license repo" test. The Repo shape has `license_state` (PLAN_V2_TRACK:96); C4's detail screen shows only `spdx` ("No license detected" when null) and hides code actions when the card's `code_actions` is empty. Default: a repo whose `license_state` blocks reuse (block or unknown), or whose `spdx` is null, shows the `license_unknown` state on that repo with "Learn why"; the paper and the rest of the detail screen stay visible, and code actions stay hidden exactly as C4 decides them. Name the `license_state` values you mapped and where you read them.
6. Baseline. Default: as in "Before any change": record the installed packages and measure the baseline at 6ba4f718 before any edit. The D3-head counts (backend 350/3 skipped, v2 252/252, v1 36) are the reference; you are judged against your own measured baseline, with installed deps stated. If your baseline differs and the packages don't explain it, STALL before editing.
7. Scheduling. Default: you don't start while D4 or any unit sharing your write list is running; Lingxi confirms that at launch.
8. D3 carries in your hook path. Default: your `handoff/*` hook lines add states only and leave the outcome-view mount, the Copy/Download repaint, the allow-list and the 8,000-char cutoff as D3 left them; the repaint-wipe and the settings-load vs agent-pick race are named as D4/D3 carries, not fixed.

## What your RESULT must give (PR body)

Follow audit/MSG_PROTOCOL.md v1.1 (sha256 14cb66fe, section 5, required since 12:05 PM ET Oct 26). Start it with the header `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C6 builder | to=Lingxi | unit=C6 | ref=<head sha8> | seq=<lane>-<n> | prev=<seq or none>`, taking the time from `date`, and end it with the footer line `[/LASSE] seq=<same seq> | asks=<one action or none>`; a message without a matching footer is void. Then give:

- the head sha (full 40 hex) and the base (6ba4f7185c1fb022f85c7a88f08f57ce07659b31);
- your environment (`python3 --version`, `node --version`, `pip freeze`, and what you installed) and the baseline summary lines measured at the base before any edit;
- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);
- for each hooked file, its unified diff with added and removed line counts;
- the verbatim output of `node --test "tests/v2/c6_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, and the pytest summary lines for `python3 -m pytest impl/backend` and `python3 -m pytest impl/handoff` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;
- each brief behavior test by name with its result, the toy (500 shows the error card with Retry: PASS; a blank screen: FAIL, shown on a mutant you never commit), and the 8 kinds each with its text and action;
- the manifest sha256, the SHA256SUMS of the screens, and how each (screen, state) was produced;
- how you handled each open question, and any hook site you left alone;
- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.

---

## C6 Errors and empty states
- **Scope:** one shared state component for every error and empty state, hooked into each screen with 1-line calls, and the Phase C screenshot set. Runs after the screen units close.
- **Inputs:** C1 to C5 screens and C1's router; D3 `swipe-ui/src/handoff/*` (except `outcome.js`); A1 `_fault` (with `LASSE_QA=1`); A2a run log shape (for stale ingest); C1 `swipe-ui/qa/capture.mjs`.
- **Data shape (write first):** `states/index.js` exports `render(kind, el, {message?, action: {label, onClick}})`. Kinds and their action: `empty_feed` (Refresh), `empty_library` (Go to feed), `offline` (Retry), `api_error` (Retry), `stale_ingest` (Open settings; no finished run in 48 h), `no_repo` (Back), `license_unknown` (Learn why; code actions stay hidden), `package_failed` (Retry). Each has visible text and one action button.
- **Files (write only these):** `swipe-ui/src/states/*`, 1-line hook edits in `swipe-ui/src/app.js`, `swipe-ui/src/onboarding/*`, `swipe-ui/src/feed.js`, `swipe-ui/src/SwipeDeck.js`, `swipe-ui/src/library/*`, `swipe-ui/src/detail/*`, `swipe-ui/src/settings/*`, `swipe-ui/src/handoff/*` (never `outcome.js`), `swipe-ui/tests/v2/c6_*.test.mjs`, `audit/data/C/`.
- **Behavior tests:** inject each fault and assert the state renders: `_fault=500`, a rejected fetch (offline), `_fault=empty`, a 72 h-old run log, a paper with no repo, a block-license repo, and a 500 from package generation. "Blank" means the screen root has no visible text and no button.
- **Acceptance (each fails as stated):**
  - Toy: API returns 500 and the error card with Retry shows, so it PASSES; a blank screen FAILS.
  - All 8 kinds render text plus an action. Any blank FAILS.
  - Phase C screenshots: S = {onboarding, feed, library, detail, settings} x {normal, empty, error} x {390x844, 1280x800} = 30 PNGs in `audit/data/C/screens/` with `manifest.json` = `[{screen, state, viewport, file, sha256}]`. Verdict derives the expected set from the Phase C file areas, not from this manifest. A missing (screen, state, viewport) key or a hash mismatch FAILS; the complete set with matching hashes PASSES.
- **Tier:** B (Sonnet 5.5).
- **Budget:** 45 agent-min.
- **Depends on:** C1, C2, C3, C4, C5, D3.
- **Shares files with:** C1, C2, C3, C4, C5, D3 (hook lines) and D4 (same `handoff/` directory). Never parallel with any of them.
- **Messages:** LAUNCH / RESULT / STALL / BATCH (Lingxi); GATE-PASS / GATE-REVISE (Plan Auditor launch hash check); CONFIRM / FAIL (Verdict, Phase C close); COMMITTED / HOLD (Grok Bot). Stamp `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=C6 | ref=<sha8>`.
- **Rules:** code root is `mvp/meta-ai-v0/impl/`. Write only the files above, on your own branch; never main, never `audit/receipts.log`, never another unit's files. New behavior sits behind a default-off flag. Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`; every sha256 is over canonical JSON or raw file bytes. Self-test with the behavior tests; Verdict alone scores bars. Cite only V0 VERIFIED sources. Spawn no agents. The unit is killed at 3 FAILs or 2x budget. RESULT reports head sha, test output, agent-minutes vs budget, and model.

