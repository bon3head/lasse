"""Builds /workspace/c2/C2_LAUNCH_PROMPT.md from verified box copies in /workspace/c2/src.
Usage: python3 build_c2_prompt.py "<h:mm AM/PM>"   (time from `date`, ET)"""
import hashlib, re, sys
S = '/workspace/c2/src/'
R9 = 'U0_GATE_RULINGS_9.md'
def _p(n): return S + n
def rd(n): return open(_p(n), encoding='utf-8').read()
def raw(n): return open(_p(n), 'rb').read()
def sha(n): return hashlib.sha256(raw(n)).hexdigest()
def blob(n):
    b = raw(n); return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
def items(text):
    out, cur = {}, None
    for ln in text.split('\n'):
        m = re.match(r'^(\d+)\. ', ln)
        if m: cur = int(m.group(1)); out[cur] = [ln]
        elif cur is not None and ln.startswith('   - '): out[cur].append(ln)
        elif cur is not None and ln.strip() == '': cur = None
        elif cur is not None: raise SystemExit('bad item line %r' % ln)
    return {k: '\n'.join(v) for k, v in out.items()}
# (name, git blob prefix on main ac2bb64b, sha256 prefix)
EXPECT = [('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'), ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'),
          ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'), ('C2.md', '9618f2d5', '0d449399'),
          ('app.js', '8cf39737', 'b58a2a85'), ('api_profile.py', '83341c21', 'd1175860'),
          ('api_v2.py', '4210ef7f', 'f7d75356'), ('store.py', '5e9eb974', 'b52402f3'), ('flags.py', '27e00eb4', '14e48f2f'),
          ('swipe_event.schema.json', 'af79f8ad', 'a5f41aad'), ('feed.schema.json', '44122890', 'e04c6df5'),
          ('user_profile.schema.json', '525d76c3', '15099166'), ('gestures.js', '3d0c39cb', '59257ba7'),
          ('SwipeDeck.js', 'ec7ac77f', 'b323be4d'), ('recommender.py', '67168b6f', '5038aec8')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
plan = rd('PLAN_V2_TRACK.md').split('\n')
def L(a, b): return '\n'.join(plan[a-1:b])
c2_plan = L(203, 209)
assert c2_plan.startswith('### C2 Feed and swipes (60 agent-min)') and plan[209].startswith('### C3')
QUOTES = [
    ('U0_GATE_RULINGS_9.md', [1, 2, 3, 4, 5, 6, 7, 8]),
    ('U0_GATE_RULINGS_2.md', [2]),
    ('U0_GATE_RULINGS_3.md', [1, 2, 3]),
    ('U0_GATE_RULINGS_8.md', [1, 3, 4, 6]),
    ('U0_GATE_RULINGS.md', [5]),
    ('U0_GATE_RULINGS_6.md', [1, 2, 3, 5]),
]
MAIN = 'ac2bb64be3c2f4d59a49b85ca78220731ba14092'
o = []; w = o.append
w('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=C2 builder | unit=C2 | ref=RULINGS_9 fe71d9de @ main ac2bb64b' % sys.argv[1])
w('')
w('# Lassë V2 unit C2 launch prompt')
w('')
w('Repo: bon3head/lasse. Start from main at ac2bb64b (%s), which has C1 merged (PR #35 at af9e5c93). Create your own branch, `cursor/v2-c2-feed-swipes`, and open a draft PR into main when you\'re done. Your task is the brief at the end of this prompt (spec/briefs/C2.md, sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn\'t. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief\'s `swipe-ui/...` paths mean `impl/swipe-ui/...`.' % (MAIN, sha('C2.md'), blob('C2.md')))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C2\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-tests show, and Verdict alone scores the bars.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5), 60 agent-min (PLAN_V2_TRACK 8f1e711e line 203 and the brief), inside Phase C\'s 315. The unit is killed at 3 FAILs or 120 agent-min (2x budget).')
w('')
w('Dependencies: A1 (Store, flags, api_v2) and C1 (router, onboarding, `api_profile.py` with the cold-start seam) are on main. B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off and don\'t import `impl.recommender.rec_v3`. Don\'t depend on, import from, copy, or read B2\'s branch or PR #30, and never create or edit `impl/recommender/rec_v3.py` or its tests. C6 shares `feed.js` and `SwipeDeck.js` with you and is not running; it never runs in parallel with C2.')
w('')
w('Write list (the brief\'s "Files" line, exactly): `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/swipe-ui/tests/v2/c2_*.test.mjs`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `audit/data/C2/`. Nothing else. It covers the plan\'s area (`swipe-ui/src/SwipeDeck.js, feed.js, gestures.js, backend/api_feed.py`, PLAN_V2_TRACK:205) plus your tests and evidence.')
w('')
w('## Binding rulings')
w('')
w('These RULINGS files on main bind you. Each item below that names C2 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers SwipeEvent and event_id, the Store meta API, the C1 cold-start seam and the `rec_v3` flag, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 9 RULINGS files were checked; RULINGS_4, RULINGS_5 and RULINGS_7 have no item that does. All nine were verified on main ac2bb64b.')
w('')
for f, _ in QUOTES:
    w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (f, sha(f), blob(f)))
w('')
NOTE = {
    'U0_GATE_RULINGS_8.md': 'RULINGS_8 rules on C1, not C2. These items are quoted because they define the cold-start seam in `api_profile.py` and the `rec_v3` fallback, which you call.',
    'U0_GATE_RULINGS_6.md': 'You add `api_feed`, so A1 test 6\'s `expected` grows to include it (the P2 pattern).',
}
for f, ns in QUOTES:
    its = items(rd(f))
    w('### `audit/phase1/%s` (%s), item%s %s' % (f, sha(f)[:8], 's' if len(ns) > 1 else '', ', '.join(map(str, ns))))
    w('')
    if f in NOTE: w(NOTE[f]); w('')
    w('```text'); w('\n'.join(its[n] for n in ns)); w('```'); w('')
w('## Plan: PLAN_V2_TRACK.md sha256 %s' % sha('PLAN_V2_TRACK.md'))
w('')
w('C2 section, lines 203-209, verbatim:')
w('')
w('```text'); w(c2_plan); w('```')
w('')
w('Global rules that bind every unit, verbatim (lines 54, 56, 69-72, 74-92, 97-99):')
w('')
w('```text'); w(plan[53]); w(plan[55]); w(''); w(L(69, 72)); w(''); w(L(74, 92)); w(''); w(L(97, 99)); w('```')
w('')
w('## B2 is not on main: what that means for your brief')
w('')
w('The brief\'s Inputs and `GET /api/v2/feed` name B2 `feed_for_user`, which is not on main. RULINGS_9 covers C2 building on the v1 seam:')
w('')
w('- Get the feed from the C1 seam, `cold_start_feed(store, profile, now=None)` in `impl/backend/api_profile.py`. Call it; don\'t copy or edit it. With `rec_v3` off it returns an unstored Feed doc: `rec_version` "v1", `seed` 0, `feed_size` items (seeds excluded), every `is_explore` false, and `feed_id` `cold-<user>-<12 hex>`, which is the same for the same inputs. Follow RULINGS_9 items 2-4 and 8, verbatim:')
w('')
w('```text'); w('\n'.join(items(rd(R9))[n] for n in (2, 3, 4, 8))); w('```')
w('')
w('- Deferred tests are named in your RESULT; they are not STALLs. The seam\'s flag-on path (`feed_for_user`) is untested and belongs to whichever unit wires B2 in (C1 GATE-PASS and CONFIRM notes, receipts lines 378-379). That is not C2.')
w('')
w('## Carry-forwards for C2')
w('')
w('- Routing: C1 owns `app.js` routing. Its route table already maps `#/feed` to `./feed.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `mount` to `feed.js` and need no router change. `app.js` and `index.html` are not on your list. Tapping a card goes through `ctx.navigate("#/detail/<id>")`.')
w('- v1 must keep working: v1 `app.js` imports `{ Feed }` from `feed.js`, `{ SwipeDeck }` from `SwipeDeck.js` and `getActionForDirection` from `gestures.js`, so keep those exports. The v1 suite pins `GESTURE_ACTION_MAP` (right=like, left=dismiss, up=save, down=null, frozen). Keep it, and map v1 `dismiss` to the v2 `dislike` action in your own v2 code. Add skip and undo as buttons and keys. `node tests/run-tests.cjs` must stay at 36 passed.')
w('- Atomic writes: C1\'s profile and feed writes in `post_profile` are two separate commits, so they aren\'t atomic (not yours to fix). Use RULINGS_9 item 5 instead, verbatim:')
w('')
w('```text'); w(items(rd(R9))[5]); w('```')
w('- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.')
w('- Node test runner: use the glob form, `node --test "tests/v2/c2_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument (C1\'s test_output.txt). Also run `node --test "tests/v2/*.test.mjs"` so the C1 and C4 tests show green on your head.')
w('- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1\'s live tests start api_v2 from Node.')
w('- pytest loads every `conftest.py` from the rootdir down to the test\'s directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_feed.py`. Run pytest from `mvp/meta-ai-v0/`, and don\'t add a conftest.py.')
w('- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn\'t on your list. Use Node built-ins. If you can\'t, STALL rather than add a dependency.')
w('')
w('## Carry-forward from A1 review')
w('')
w('- Mutation tests caught only 9 of 13 mutants, so A1\'s own tests do not pin every Store behavior. Don\'t rely on Store behavior that A1\'s tests leave unchecked; cover what you depend on in your own tests.')
w('- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can\'t import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_feed` directly as well as through the registry.')
w('- A1\'s files carry unused imports.')
w('- Store.set_meta(paper_id, key, value_json: str) takes a string: write canonical_json(v).decode("utf-8"), parse get_meta\'s result with json.loads, and None means unset. Passing an int, a dict or bytes is a defect (RULINGS_3 item 1).')
w('')
w('Don\'t edit any of these:')
w('- A1\'s files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.')
w('- C1\'s files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.')
w('- C4\'s files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.')
w('- Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*` and `impl/recommender/*`.')
w('')
w('Note any of these that block you in your RESULT.')
w('')
w('## Interfaces on main at ac2bb64b')
w('')
w('- Routes: `impl/backend/api_v2.py` (sha256 %s) lists `"api_feed"` second in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", ...). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_feed.py` exists, A1 test 6\'s `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_detail` in that order. Run `test_api_v2.py` on your head.' % sha('api_v2.py'))
w('- Store (`impl/backend/store/store.py`, sha256 %s): `put("swipe_event", obj)` validates and appends; `list("swipe_event", **equals)` filters by exact field match in insert order; `get("feed", feed_id)` and `get("user_profile", "local")` return a doc or None; `put("feed", obj)` upserts by `feed_id` and checks every paper exists; `swipe_event_count()`; `set_meta`/`get_meta` as above.' % sha('store.py'))
w('- Schemas: `spec/schemas/swipe_event.schema.json` sha256 %s (required user_id, paper_id, action in like|dislike|save|skip|unsave, ts, feed_id, rank >= 1, rec_version v1|rec-v3; additionalProperties false, so no event_id); `feed.schema.json` sha256 %s; `user_profile.schema.json` sha256 %s (settings.feed_size 1-50, exploration_on, sources_on in arxiv|hf|openalex|s2|github); `paper.schema.json` has `sources` {arxiv, hf, openalex, s2} and `repo_ids`.' % (sha('swipe_event.schema.json'), sha('feed.schema.json'), sha('user_profile.schema.json')))
w('- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off. The v2 feed screen is reached only through the router behind `ui_v2`.')
w('- License chip: `impl/license_gate` exports `resolve_license` and `summarize_for_card`; use the brief\'s call form. License state never hides a card.')
w('- Existing UI: `SwipeDeck.js` (sha256 %s) exports `class SwipeDeck`; `gestures.js` (sha256 %s) exports `GESTURE_ACTION_MAP`, `SWIPE_THRESHOLD_PX`, `getActionForDirection`, `classifyGesture`, `dragRotation`, `gestureSemanticsTable`; `feed.js` (blob 4a0f653e) exports v1 `class Feed` and no `mount`.' % (sha('SwipeDeck.js'), sha('gestures.js')))
w('')
w('## Screens evidence')
w('')
w('- Capture real running-app screens with C1\'s `impl/swipe-ui/qa/capture.mjs` (headless Chrome over CDP, read-only for later units; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`). Capture feed normal, empty and error at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C2/screens/manifest.json`.')
w('- The GitHub connector returns PNGs lossy, so Verdict can\'t check a PNG\'s sha256 from the repo alone (C4\'s screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C2/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C2/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG\'s git blob must all agree. Don\'t edit anything under `audit/data/U5/`, `audit/data/C1/` or `audit/data/C4/`.')
w('')
w('## Open carry-forwards that are not yours')
w('')
w('- The A2b CONFIRM (receipts line 299) and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don\'t fix them or touch those files.')
w('- Verdict\'s C1 CONFIRM carry (receipts line 379): flag-on `feed_for_user` is untested and belongs to the B2-wiring unit. Leave it alone.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C2 builder | to=Lingxi | unit=C2 | ref=<head sha8>`, taking the time from `date`. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (ac2bb64be3c2f4d59a49b85ca78220731ba14092);')
w('- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs included);')
w('- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_feed.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;')
w('- the verbatim output of `node --test "tests/v2/c2_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;')
w('- the results of the toy (1 like gives 1 event; a double-fire gives 2 events and must FAIL), the duplicate event_id, undo (save then undo leaves it unsaved), and the block-repo card;')
w('- every brief test DEFERRED under RULINGS_9, named;')
w('- the manifest sha256, and the SHA256SUMS of the screens;')
w('- agent-minutes used against the 60-minute budget, in the form "about N of 60 agent-min", and your model.')
w('')
w('---')
w('')
txt = '\n'.join(o) + '\n' + rd('C2.md')
open('/workspace/c2/C2_LAUNCH_PROMPT.md', 'w', encoding='utf-8').write(txt)
