"""Builds /workspace/c3/C3_LAUNCH_PROMPT.md from verified box copies in /workspace/c3/src.
Every source was fetched from main 4f349f96 through cursor-github and checked by git blob.
Usage: python3 build_c3_prompt.py "<h:mm AM/PM>"   (time from `date`, ET)"""
import hashlib, re, sys
S = '/workspace/c3/src/'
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
# (name, git blob prefix on main 4f349f96, sha256 prefix)
EXPECT = [('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'),
          ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'), ('C3.md', 'd1af0564', 'a399efec'),
          ('app.js', '8cf39737', 'b58a2a85'), ('api_profile.py', '83341c21', 'd1175860'),
          ('api_v2.py', '4210ef7f', 'f7d75356'), ('store.py', '5e9eb974', 'b52402f3'), ('flags.py', '27e00eb4', '14e48f2f'),
          ('swipe_event.schema.json', 'af79f8ad', 'a5f41aad'), ('feed.schema.json', '44122890', 'e04c6df5'),
          ('user_profile.schema.json', '525d76c3', '15099166'), ('api_feed.py', '21a918c8', '2a88c618'),
          ('gestures.js', 'ef19e354', 'ec1d9094'), ('C2_test_output.txt', 'caa8ae20', '0ea2ed48'),
          ('C2_capture_run.sh', '04abb6d2', 'e2fa0912'), ('paper.schema.json', '1290d772', '6f71b048')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
plan = rd('PLAN_V2_TRACK.md').split('\n')
def L(a, b): return '\n'.join(plan[a-1:b])
c3_plan = L(210, 216)
assert c3_plan.startswith('### C3 Saved library (45 agent-min)') and plan[216].startswith('### C4')
assert plan[305].startswith('  - C1 after B2. C2 after C1. C3, C4 and C5') and plan[317].startswith('| C |')
QUOTES = [
    ('U0_GATE_RULINGS_2.md', [2]),
    ('U0_GATE_RULINGS_3.md', [1, 2, 3]),
    ('U0_GATE_RULINGS_9.md', [5, 7]),
    ('U0_GATE_RULINGS.md', [5]),
    ('U0_GATE_RULINGS_6.md', [1, 2, 3, 5]),
]
MAIN = '4f349f96595ac2c4b042592a09eb778160d8c5aa'
o = []; w = o.append
w('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=C3 builder | unit=C3 | ref=RULINGS_9 fe71d9de @ main 4f349f96' % sys.argv[1])
w('')
w('# Lassë V2 unit C3 launch prompt')
w('')
w('Repo: bon3head/lasse. Start from main at 4f349f96 (%s), which has C1 (PR #35) and C2 (PR #36 at 15b2c3a0) merged. Create your own branch, `cursor/v2-c3-saved-library`, and open a draft PR into main when you\'re done. Your task is the brief at the end of this prompt (spec/briefs/C3.md, sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn\'t. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief\'s `swipe-ui/...` paths mean `impl/swipe-ui/...`.' % (MAIN, sha('C3.md'), blob('C3.md')))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C3\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-tests show, and Verdict alone scores the bars.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5), 45 agent-min (PLAN_V2_TRACK 8f1e711e line 210 and the brief), inside Phase C\'s 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).')
w('')
w('Dependencies: C2 (feed, swipe events, undo) is merged on main, and so are A1 (Store, flags, api_v2) and C1 (router, onboarding, `api_profile.py`). You read the SwipeEvents C2 writes; you never call the feed or C1\'s cold-start seam. B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off. Don\'t import `impl.recommender.rec_v3`, and don\'t depend on, import from, copy, or read B2\'s branch or PR #30. Don\'t read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don\'t run any seal. C5 may run at the same time as you; its write list shares no file with yours. C6 shares `library/*` with you and never runs in parallel with C3.')
w('')
w('Write list (the brief\'s "Files" line, exactly): `impl/swipe-ui/src/library/*`, `impl/swipe-ui/tests/v2/c3_*.test.mjs`, `impl/backend/api_library.py`, `impl/backend/tests/test_api_library.py`, `audit/data/C3/`. Nothing else. It covers the plan\'s area (`swipe-ui/src/library/*, backend/api_library.py`, PLAN_V2_TRACK:212) plus your tests and evidence.')
w('')
w('## Binding rulings')
w('')
w('These RULINGS files on main bind you. Each item below that names C3 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers SwipeEvent writes and the Store meta API that C2 uses for the events you read, Store\'s public API and C2\'s event write order, the router, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 9 RULINGS files were checked on main 4f349f96. No item names C3. RULINGS_4, RULINGS_5 and RULINGS_7 have no item that touches your interfaces, and neither does RULINGS_8 (it rules on the cold-start seam, which you don\'t call).')
w('')
for f, _ in QUOTES:
    w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (f, sha(f), blob(f)))
w('')
NOTE = {
    'U0_GATE_RULINGS_2.md': 'These items bind C2. They are quoted because they define how the SwipeEvents you read were written, and because you write a SwipeEvent too.',
    'U0_GATE_RULINGS_9.md': 'RULINGS_9 rules on C2, not C3. Item 5 is quoted because it sets the Store public-API rule and the event write order behind the events you read; item 7 because it fixes the router contract you mount into. RULINGS_8 and RULINGS_9 let C1 and C2 build on the v1 seam with the B2 flag off. No ruling extends that to C3, and C3 doesn\'t need it: it never calls the feed or the seam.',
    'U0_GATE_RULINGS_6.md': 'You add `api_library`, so A1 test 6\'s `expected` grows to include it (the P2 pattern). You don\'t edit `test_api_v2.py`.',
}
for f, ns in QUOTES:
    its = items(rd(f))
    w('### `audit/phase1/%s` (%s), item%s %s' % (f, sha(f)[:8], 's' if len(ns) > 1 else '', ', '.join(map(str, ns))))
    w('')
    if f in NOTE: w(NOTE[f]); w('')
    w('```text'); w('\n'.join(its[n] for n in ns)); w('```'); w('')
w('## Plan: PLAN_V2_TRACK.md sha256 %s' % sha('PLAN_V2_TRACK.md'))
w('')
w('C3 section, lines 210-216, verbatim:')
w('')
w('```text'); w(c3_plan); w('```')
w('')
w('Global rules that bind every unit, verbatim (lines 54, 56, 69-72, 74-92, 97-99):')
w('')
w('```text'); w(plan[53]); w(plan[55]); w(''); w(L(69, 72)); w(''); w(L(74, 92)); w(''); w(L(97, 99)); w('```')
w('')
w('Schedule, verbatim (lines 306 and 318):')
w('')
w('```text'); w(plan[305]); w(plan[317]); w('```')
w('')
w('## Carry-forwards for C3')
w('')
w('- Event semantics: a paper is saved when its newest `save`/`unsave` SwipeEvent for user "local" (in `store.list("swipe_event", ...)` insert order, across every `feed_id`) is a `save`. `like`, `dislike` and `skip` never change `saved`. C2\'s undo of a save writes an `unsave` in the same feed (`impl/backend/api_feed.py` `post_undo`), so an undone save is not in the library.')
w('- Duplicates: per RULINGS_9 item 5, a crash between C2\'s put and set_meta can leave a duplicate SwipeEvent on retry. Two saves in a row, or two unsaves in a row, must not change the result. `saved_at` is the ts of the save that set the current saved state: the first save after the newest unsave (or the first save ever, if there was no unsave). Test both cases. Don\'t dedupe or delete stored events.')
w('- Unsave: `POST /api/v2/library/unsave` writes exactly one SwipeEvent through `store.put("swipe_event", ...)`: action `unsave`, feed_id "library", rank 1, and the rec_version of the save that set the current state. "library" is not a stored Feed; Store checks only that the paper exists for a swipe_event. Write through Store\'s public API only (RULINGS_9 item 5). Never touch `store.db` or a private Store member, and don\'t write `event_id:` or `undone:` meta keys; those belong to C2. The brief doesn\'t say what an unsave of a paper that isn\'t saved, or isn\'t known, returns (open question 1 below).')
w('- Routing: C1 owns `app.js` routing. Its route table already maps `#/library` to `./library/index.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `library/index.js` and need no router change; `app.js` and `index.html` are not on your list. "Generate handoff" calls `ctx.navigate("#/handoff/" + encodeURIComponent(paper_id))`. `#/handoff/<paper_id>` belongs to D3. Until D3 lands, `app.js` shows its own "Coming soon" placeholder there, because `./handoff/index.js` doesn\'t exist. Don\'t create it.')
w('- "New behavior sits behind a default-off flag": the library screen is reached only through the router, which runs only when `ui_v2` is on. The api_library routes register through `api_v2` like C2\'s.')
w('- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed.')
w('- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.')
w('- Node test runner: use the glob form, `node --test "tests/v2/c3_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"` so the C1, C2 and C4 tests show green on your head. On C2\'s head 15b2c3a0, which has the same code as main 4f349f96, that run gave 129 tests, 129 pass; `node tests/run-tests.cjs` gave "36 passed, 0 failed"; and `python3 -m pytest impl/backend` gave "154 passed, 1 skipped" (audit/data/C2/test_output.txt, sha256 %s, node v22.23.4, Python 3.12.3).' % sha('C2_test_output.txt'))
w('- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1\'s and C2\'s live tests start api_v2 from Node.')
w('- pytest loads every `conftest.py` from the rootdir down to the test\'s directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_library.py`. Run pytest from `mvp/meta-ai-v0/`, and don\'t add a conftest.py.')
w('- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn\'t on your list. Use Node built-ins. If you can\'t, STALL rather than add a dependency. You may import C1\'s and C2\'s test helpers read-only; don\'t edit them.')
w('')
w('## Carry-forward from A1 review')
w('')
w('- Mutation tests caught only 9 of 13 mutants, so A1\'s own tests do not pin every Store behavior. Don\'t rely on Store behavior that A1\'s tests leave unchecked; cover what you depend on in your own tests.')
w('- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can\'t import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_library` directly as well as through the registry.')
w('- A1\'s files carry unused imports.')
w('')
w('Don\'t edit any of these:')
w('- A1\'s files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.')
w('- C1\'s files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.')
w('- C2\'s files: `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `impl/swipe-ui/tests/v2/c2_*`, `audit/data/C2/`.')
w('- C4\'s files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.')
w('- C5\'s files, which may be in progress on another branch: `impl/swipe-ui/src/settings/*`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `impl/swipe-ui/tests/v2/c5_*`, `audit/data/C5/`.')
w('- D3\'s route: `impl/swipe-ui/src/handoff/*`. Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*`, `impl/recommender/*` and `impl/poller/*`.')
w('')
w('Note any of these that block you in your RESULT.')
w('')
w('## Interfaces on main at 4f349f96')
w('')
w('- Routes: `impl/backend/api_v2.py` (sha256 %s) lists `"api_library"` third in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome"). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_library.py` exists, A1 test 6\'s `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_library`, `api_detail` in that order on your head (with `api_settings` after `api_detail` if C5 merges first). Run `test_api_v2.py` on your head.' % sha('api_v2.py'))
w('- Store (`impl/backend/store/store.py`, sha256 %s): `put("swipe_event", obj)` validates against the schema, checks the paper exists (`UnknownPaper` otherwise) and appends; `list("swipe_event", **equals)` filters by exact field match in insert order; `get("paper", id)` returns a doc or None; `list("paper")` lists papers. There is no Store method to delete one event.' % sha('store.py'))
w('- C2 (`impl/backend/api_feed.py`, sha256 %s, git blob %s): `USER_ID` is "local" (from `api_profile`). `POST /api/v2/events` writes one SwipeEvent per new `event_id` (check get_meta, then put, then set_meta `event_id:<id>`); `POST /api/v2/events/undo` marks `undone:<feed_id>:<index>` in meta and, for a save, writes an `unsave` reversal in the same feed. Read these as an interface; don\'t call or copy C2\'s private helpers.' % (sha('api_feed.py'), blob('api_feed.py')))
w('- Schemas: `spec/schemas/swipe_event.schema.json` sha256 %s (required user_id, paper_id, action in like|dislike|save|skip|unsave, ts, feed_id, rank >= 1, rec_version v1|rec-v3; additionalProperties false); `paper.schema.json` sha256 %s has `title`, `abstract`, `authors` (array of strings) and `listed_at` (date-time), which your sort and filter use.' % (sha('swipe_event.schema.json'), sha('paper.schema.json')))
w('- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off.')
w('- Router: `impl/swipe-ui/src/app.js` (sha256 %s): `#/library` matches `^#\\/library$`; `#/handoff/<id>` matches `^#\\/handoff\\/(.+)$` and the param is URI-decoded; a route whose module is missing or has no `mount` shows "Coming soon".' % sha('app.js'))
w('')
w('## Screens evidence')
w('')
w('- Capture real running-app screens. Use C1\'s `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/C3/`, as C2 did with `audit/data/C2/capture_run.sh` (sha256 %s), which you may read but not edit. Capture the library in normal, empty ("Nothing saved yet" plus Go to feed) and error (500 plus Retry) at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C3/screens/manifest.json`. Seed the normal state from your own fixture under `audit/data/C3/`.' % sha('C2_capture_run.sh'))
w('- The GitHub connector returns PNGs lossy, so Verdict can\'t check a PNG\'s sha256 from the repo alone (C4\'s screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C3/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C3/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG\'s git blob must all agree. Don\'t edit anything under `audit/data/U5/`, `audit/data/C1/`, `audit/data/C2/` or `audit/data/C4/`.')
w('')
w('## Open carry-forwards that are not yours')
w('')
w('- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn\'t exclude them. That belongs to the unit that wires B2 in, not C3. It doesn\'t change who is in the library.')
w('- C2 CONFIRM carry: `v2GestureSemanticsTable` in `gestures.js` is a dead export. It\'s C2\'s file; don\'t use it, edit it or remove it.')
w('- The flag-on `feed_for_user` path is untested, and the `rec_v3` fallback in `api_profile.py` must catch only `ModuleNotFoundError` with `e.name == "impl.recommender.rec_v3"` (today it catches any ImportError). Both belong to the unit that wires B2 in. C3 doesn\'t wire B2 in or touch the seam.')
w('- The A2b CONFIRM and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don\'t fix them or touch those files.')
w('')
w('## Open questions for the gate')
w('')
w('These are not ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.')
w('')
w('1. Unsave of a paper that isn\'t saved, or isn\'t a known paper: the brief gives no status. Default: 404 for both, and write no SwipeEvent.')
w('2. `saved_at` with repeated saves: the brief says "the ts of the save that set the current saved state". Default: the first save after the newest unsave (or the first save ever if there was no unsave), so a duplicate or repeated save doesn\'t move `saved_at`. The unsave route\'s rec_version comes from that same save.')
w('3. Rulings coverage: no RULINGS item names C3. RULINGS_8 and RULINGS_9 let C1 and C2 build on the v1 seam with the B2 flag off; C3 doesn\'t rely on that, because it never calls the feed or the seam. The B2-off and no-B2-material rules above come from this prompt, not from a ruling that names C3.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C3 builder | to=Lingxi | unit=C3 | ref=<head sha8>`, taking the time from `date`. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (%s);' % MAIN)
w('- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);')
w('- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_library.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;')
w('- the verbatim output of `node --test "tests/v2/c3_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;')
w('- the toy result (save then unsave leaves the library empty), each brief behavior test by name with its result, and the duplicate-save and re-save `saved_at` cases;')
w('- what the unsave route returns for a paper that isn\'t saved and for an unknown paper, and how you handled each open question;')
w('- the manifest sha256, and the SHA256SUMS of the screens;')
w('- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.')
w('')
w('---')
w('')
txt = '\n'.join(o) + '\n' + rd('C3.md')
open('/workspace/c3/C3_LAUNCH_PROMPT.md', 'w', encoding='utf-8').write(txt)
