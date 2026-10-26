"""Builds /workspace/c5/C5_LAUNCH_PROMPT.md from verified box copies in /workspace/c5/src.
Every source was fetched from main aade7dbc through cursor-github and checked by git blob.
Usage: python3 build_c5_prompt.py "<h:mm AM/PM>"   (time from `date`, ET)"""
import hashlib, re, sys
S = '/workspace/c5/src/'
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
# (name, git blob prefix on main aade7dbc, sha256 prefix)
EXPECT = [('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'), ('U0_GATE_RULINGS_10.md', 'd58074fc', '8b5f72c2'),
          ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'), ('C5.md', '015ed44d', 'cbfcee1c'),
          ('app.js', '8cf39737', 'b58a2a85'), ('api_profile.py', '83341c21', 'd1175860'),
          ('api_v2.py', '4210ef7f', 'f7d75356'), ('store.py', '5e9eb974', 'b52402f3'), ('flags.py', '27e00eb4', '14e48f2f'),
          ('swipe_event.schema.json', 'af79f8ad', 'a5f41aad'), ('feed.schema.json', '44122890', 'e04c6df5'),
          ('user_profile.schema.json', '525d76c3', '15099166'), ('paper.schema.json', '1290d772', '6f71b048'),
          ('handoff_outcome.schema.json', 'cf7896ee', '05563062'), ('api_feed.py', '21a918c8', '2a88c618'),
          ('ingest_v2.py', 'ace1169a', '050c0e3a'), ('links.py', '3c9745d5', 'a2ba93eb'),
          ('C2_test_output.txt', 'caa8ae20', '0ea2ed48')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
plan = rd('PLAN_V2_TRACK.md').split('\n')
def L(a, b): return '\n'.join(plan[a-1:b])
c5_plan = L(224, 230)
assert c5_plan.startswith('### C5 Settings (45 agent-min)') and plan[230].startswith('### C6')
assert plan[305].startswith('  - C1 after B2. C2 after C1. C3, C4 and C5') and plan[317].startswith('| C |')
QUOTES = [
    ('U0_GATE_RULINGS_10.md', [1, 2, 3, 4, 5]),
    ('U0_GATE_RULINGS_9.md', [1, 2, 3, 4, 5, 7, 8]),
    ('U0_GATE_RULINGS_8.md', [1, 3, 4, 6]),
    ('U0_GATE_RULINGS_2.md', [2]),
    ('U0_GATE_RULINGS_3.md', [1, 2, 3]),
    ('U0_GATE_RULINGS.md', [5]),
    ('U0_GATE_RULINGS_6.md', [1, 2, 3, 5]),
]
MAIN = 'aade7dbc8abe87dc9842be97a7b19632242fe936'
o = []; w = o.append
w('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=C5 builder | unit=C5 | ref=RULINGS_10 8b5f72c2 @ main aade7dbc' % sys.argv[1])
w('')
w('# Lassë V2 unit C5 launch prompt')
w('')
w('Repo: bon3head/lasse. Start from main at aade7dbc (%s), which has C1 (PR #35) and C2 (PR #36 at 15b2c3a0) merged, plus RULINGS_10 (commit 89a4cc30). Create your own branch, `cursor/v2-c5-settings`, and open a draft PR into main when you\'re done. Your task is the brief at the end of this prompt (spec/briefs/C5.md, sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn\'t. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief\'s `swipe-ui/...` paths mean `impl/swipe-ui/...`.' % (MAIN, sha('C5.md'), blob('C5.md')))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C5\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-tests show, and Verdict alone scores the bars.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5), 45 agent-min (PLAN_V2_TRACK 8f1e711e line 224 and the brief), inside Phase C\'s 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).')
w('')
w('Dependencies: A1 (Store with `delete_user`, flags, api_v2) and C2 (`GET /api/v2/feed`) are merged on main, and so is C1 (router, onboarding, `api_profile.py` with the cold-start seam). C2\'s feed comes from C1\'s seam on v1, because B2 (rec-v3, PR #30) is NOT merged and is held. Keep the `rec_v3` flag off. Don\'t import `impl.recommender.rec_v3`, and don\'t depend on, import from, copy, or read B2\'s branch or PR #30. Never create or edit `impl/recommender/rec_v3.py` or its tests. Don\'t read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don\'t run any seal. C3 may run at the same time as you; its write list shares no file with yours. C6 shares `settings/*` with you and never runs in parallel with C5.')
w('')
w('Write list (the brief\'s "Files" line, exactly): `impl/swipe-ui/src/settings/*`, `impl/swipe-ui/tests/v2/c5_*.test.mjs`, `impl/backend/api_settings.py`, `impl/backend/tests/test_api_settings.py`, `audit/data/C5/`. Nothing else. It covers the plan\'s area (`swipe-ui/src/settings/*, backend/api_settings.py`, PLAN_V2_TRACK:226) plus your tests and evidence.')
w('')
w('## Binding rulings')
w('')
w('These RULINGS files on main bind you. Each item below that names C5 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers the C2 feed you read settings through (and the C1 cold-start seam and `rec_v3` flag behind it), SwipeEvent and the Store meta API, Store\'s public API, the router, Phase C screens, and api_v2 `MODULES`/`_load_routes`. All 10 RULINGS files were checked on main aade7dbc. Only RULINGS_10 names C5. RULINGS_4, RULINGS_5 and RULINGS_7 have no item that touches your interfaces.')
w('')
for f, _ in QUOTES:
    w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (f, sha(f), blob(f)))
w('')
NOTE = {
    'U0_GATE_RULINGS_10.md': 'RULINGS_10 rules on C5. It extends RULINGS_8\'s and RULINGS_9\'s B2-off build to you, DEFERS your two exploration checks, keeps the persistence half IN, and names the meta rows that delete leaves.',
    'U0_GATE_RULINGS_9.md': 'RULINGS_9 rules on C2, not C5. These items are quoted because they fix how `GET /api/v2/feed` treats `seed`, `exploration_on`, `sources_on` and `feed_size`, which your "takes effect on the next feed" tests read, plus Store\'s public-API rule and the router contract. RULINGS_10 item 1 extends RULINGS_9 item 1 to C5.',
    'U0_GATE_RULINGS_8.md': 'RULINGS_8 rules on C1; RULINGS_10 item 1 extends items 1, 3 and 4 to C5. These items are quoted because they define the cold-start seam in `api_profile.py` and the `rec_v3` fallback that C2\'s feed calls.',
    'U0_GATE_RULINGS_2.md': 'These items bind C2. They are quoted because they define the SwipeEvents and the `event_id:` meta rows that your export reads and your delete leaves behind.',
    'U0_GATE_RULINGS_6.md': 'You add `api_settings`, so A1 test 6\'s `expected` grows to include it (the P2 pattern). You don\'t edit `test_api_v2.py`.',
}
for f, ns in QUOTES:
    its = items(rd(f))
    w('### `audit/phase1/%s` (%s), item%s %s' % (f, sha(f)[:8], 's' if len(ns) > 1 else '', ', '.join(map(str, ns))))
    w('')
    if f in NOTE: w(NOTE[f]); w('')
    w('```text'); w('\n'.join(its[n] for n in ns)); w('```'); w('')
w('## Plan: PLAN_V2_TRACK.md sha256 %s' % sha('PLAN_V2_TRACK.md'))
w('')
w('C5 section, lines 224-230, verbatim:')
w('')
w('```text'); w(c5_plan); w('```')
w('')
w('Global rules that bind every unit, verbatim (lines 54, 56, 69-72, 74-92, 97-99):')
w('')
w('```text'); w(plan[53]); w(plan[55]); w(''); w(L(69, 72)); w(''); w(L(74, 92)); w(''); w(L(97, 99)); w('```')
w('')
w('Schedule, verbatim (lines 306 and 318):')
w('')
w('```text'); w(plan[305]); w(plan[317]); w('```')
w('')
w('## B2 is not on main: what that means for your brief')
w('')
w('The brief says C2\'s `GET /api/v2/feed` "honors `feed_size`, `exploration_on`, `sources_on`". On main aade7dbc that feed is v1: it calls C1\'s seam `cold_start_feed` with `rec_v3` off, which makes `feed_size` items (seeds excluded) with every `is_explore` false, and then C2 drops items outside `sources_on` and renumbers ranks (RULINGS_9 item 4). RULINGS_9 item 3 DEFERRED `exploration_on` for C2, so on main nothing reads `exploration_on` and no feed ever has an explore item. That makes two of your bars hold on v1 whatever the setting is:')
w('')
w('- the behavior test "`exploration_on: false` gives 0 explore";')
w('- the toy "exploration off gives 0 explore items in the next feed".')
w('')
w('Neither can FAIL on v1, so RULINGS_10 item 2 DEFERS both to the unit that wires B2 in. So:')
w('')
w('- Build with `rec_v3` off. Don\'t create or set `is_explore` yourself, and don\'t edit the seam or the feed to make exploration do something.')
w('- Report the exploration test and the toy as "DEFERRED under RULINGS_10", never as PASS and never as "vacuous PASS" (RULINGS_10 item 2). The persistence half stays IN (RULINGS_10 item 3): show that the stored profile has `exploration_on: false` after a PUT and again after a fresh Store. Its toy: a stored false PASSES; a stored true, or a missing key, FAILS.')
w('- `feed_size` takes effect as RULINGS_9 item 4 says: exactly `feed_size` items only when every source is on and enough non-seed papers are eligible. Build your fixture so that holds, and test it on the first feed after the PUT.')
w('- `sources_on: ["hf"]` takes effect through C2\'s filter: every item\'s paper has a non-null `sources.hf`. Your fixture needs papers with and without an hf source, so the test can fail.')
w('')
w('## Carry-forwards for C5')
w('')
w('- Settings: `GET` and `PUT /api/v2/settings` read and write `settings` inside the `user_profile` doc for user "local" (`api_profile.USER_ID`), through `store.get("user_profile", "local")` and `store.put("user_profile", ...)`. Keep `onboarding` as it is. Validate the new profile against `user_profile.schema.json` (Store validates on put); anything invalid is a 400 and writes nothing. C1\'s `post_profile` keeps existing settings when onboarding is re-posted, so your settings survive a re-onboard. `DEFAULT_SETTINGS` in `api_profile.py` is default_agent "generic", exploration_on true, feed_size 8, sources_on ["arxiv", "hf", "github"]; read it, don\'t copy or edit it.')
w('- "Persists across a fresh Store" means a new `Store(path)` on the same SQLite file reads the same settings. Test it that way, not only through a cached object.')
w('- Ingest status reads the run log at `$LASSE_HOME/ingest_runs.jsonl`. A2a\'s `impl/poller/ingest_v2.py` (sha256 %s) resolves it as `Path(os.environ.get("LASSE_HOME") or Path.home() / ".lasse")`; A2b\'s `impl/poller/links.py` (sha256 %s) uses `Path(os.environ.get("LASSE_HOME", "~/.lasse")).expanduser()`. Both append one JSON line per source per run. A2a writes sources "arxiv" and "hf"; A2b writes "hf", "github", "openalex" and "s2". A2a\'s lines may carry an extra `error` field. Read the file only; never write it, and never point a test or a screen at the real `~/.lasse` (set `LASSE_HOME` to a temp dir). Skip a line that isn\'t valid JSON and count it in your RESULT.' % (sha('ingest_v2.py'), sha('links.py')))
w('- Export: `POST /api/v2/export` returns canonical JSON bytes of `{profile, swipe_events, feeds, handoff_outcomes}` for user "local", built from `store.get("user_profile", ...)` and `store.list(kind, user_id="local")`. Lists keep Store\'s insert order. Don\'t dedupe events: a crash between C2\'s put and set_meta can leave a duplicate SwipeEvent (RULINGS_9 item 5), and export shows what is stored. `handoff_outcomes` stays empty until D4 lands; test it with a fixture outcome (schema `handoff_outcome.schema.json`, sha256 %s).' % sha('handoff_outcome.schema.json'))
w('- Delete: `POST /api/v2/delete {confirm: "DELETE"}` calls `store.delete_user("local")` and nothing else; any other body, including a missing or lower-case confirm, is a 400 that deletes nothing. `delete_user` removes the user\'s profile, SwipeEvents, Feeds and handoff outcomes in one transaction, and keeps papers and repos. It does not remove `meta` rows, which C2 keys by paper_id (`event_id:<uuid>` and `undone:<feed_id>:<index>`). There is no Store method to remove them, and touching `store.db` or a private Store member is a defect (RULINGS_9 item 5). So leave them, test that papers and repos survive, and name the leftover meta rows in your RESULT (RULINGS_10 item 5).')
w('- Routing: C1 owns `app.js` routing. Its route table already maps `#/settings` to `./settings/index.js` and calls `mount(rootEl, ctx)` with ctx = {api2, userId, navigate(hash), flags, hash, params}. A handle that `mount` returns may carry `ready` (a promise) and `destroy()`. So you add `settings/index.js` and need no router change; `app.js` and `index.html` are not on your list. C2\'s empty feed already links to `#/settings`.')
w('- "New behavior sits behind a default-off flag": the settings screen is reached only through the router, which runs only when `ui_v2` is on. The api_settings routes register through `api_v2` like C2\'s.')
w('- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed.')
w('- B2 stays off: `rec_v3` is off in every test and screen, and nothing you write imports `impl.recommender.rec_v3`.')
w('- Node test runner: use the glob form, `node --test "tests/v2/c5_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"` so the C1, C2 and C4 tests show green on your head. On C2\'s head 15b2c3a0, which has the same code as main aade7dbc, that run gave 129 tests, 129 pass; `node tests/run-tests.cjs` gave "36 passed, 0 failed"; and `python3 -m pytest impl/backend` gave "154 passed, 1 skipped" (audit/data/C2/test_output.txt, sha256 %s, node v22.23.4, Python 3.12.3).' % sha('C2_test_output.txt'))
w('- The Node tests need `python3` with pytest on PATH, and the backend requirements installed. C1\'s and C2\'s live tests start api_v2 from Node.')
w('- pytest loads every `conftest.py` from the rootdir down to the test\'s directory. Both `mvp/meta-ai-v0/conftest.py` and `impl/backend/tests/conftest.py` apply to `test_api_settings.py`. Run pytest from `mvp/meta-ai-v0/`, and don\'t add a conftest.py.')
w('- JS dependencies include devDependencies. `impl/swipe-ui/package.json` has none and isn\'t on your list. Use Node built-ins. If you can\'t, STALL rather than add a dependency. You may import C1\'s and C2\'s test helpers read-only; don\'t edit them.')
w('')
w('## Carry-forward from A1 review')
w('')
w('- Mutation tests caught only 9 of 13 mutants, so A1\'s own tests do not pin every Store behavior. Don\'t rely on Store behavior that A1\'s tests leave unchecked; cover what you depend on in your own tests, `delete_user` included.')
w('- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can\'t import, including a module that exists but raises ImportError inside. Test `import impl.backend.api_settings` directly as well as through the registry.')
w('- A1\'s files carry unused imports.')
w('')
w('Don\'t edit any of these:')
w('- A1\'s files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.')
w('- C1\'s files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*`, `audit/data/C1/`.')
w('- C2\'s files: `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/gestures.js`, `impl/backend/api_feed.py`, `impl/backend/tests/test_api_feed.py`, `impl/swipe-ui/tests/v2/c2_*`, `audit/data/C2/`.')
w('- C4\'s files: `impl/swipe-ui/src/detail/*`, `impl/backend/api_detail.py`, `impl/backend/tests/test_api_detail.py`, `impl/swipe-ui/tests/v2/c4_*`, `audit/data/C4/`.')
w('- C3\'s files, which may be in progress on another branch: `impl/swipe-ui/src/library/*`, `impl/backend/api_library.py`, `impl/backend/tests/test_api_library.py`, `impl/swipe-ui/tests/v2/c3_*`, `audit/data/C3/`.')
w('- A2a\'s and A2b\'s files: `impl/poller/*` (read `ingest_v2.py` and `links.py` only to match the run-log format). Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/license_gate/*` and `impl/recommender/*`.')
w('')
w('Note any of these that block you in your RESULT.')
w('')
w('## Interfaces on main at aade7dbc')
w('')
w('- Routes: `impl/backend/api_v2.py` (sha256 %s) lists `"api_settings"` fifth in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome") and dispatches GET, POST, PUT and DELETE. `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST and PUT bodies are parsed as JSON, and invalid JSON is a 400. With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_settings.py` exists, A1 test 6\'s `expected` and `/api/v2/health` list `api_profile`, `api_feed`, `api_detail`, `api_settings` in that order on your head (with `api_library` after `api_feed` if C3 merges first). Run `test_api_v2.py` on your head.' % sha('api_v2.py'))
w('- Store (`impl/backend/store/store.py`, sha256 %s): `get("user_profile", "local")` returns a doc or None; `put("user_profile", obj)` validates and upserts; `list(kind, **equals)` filters by exact field match in insert order, for kinds paper, repo, user_profile, swipe_event, feed, handoff_package and handoff_outcome; `delete_user(user_id)` as above; `set_meta`/`get_meta` take and return strings (RULINGS_3 item 1).' % sha('store.py'))
w('- C2 (`impl/backend/api_feed.py`, sha256 %s, git blob %s): `GET /api/v2/feed` gives 404 "no profile" with no profile and 400 for a non-integer `seed`; otherwise it calls the seam, applies `sources_on`, stores the Feed and returns `{feed, cards}`. Each call makes a new feed from the current profile, so "the next feed" is the next GET. Call it through `api_v2` or its handler; don\'t copy or edit it.' % (sha('api_feed.py'), blob('api_feed.py')))
w('- Schemas: `spec/schemas/user_profile.schema.json` sha256 %s (settings has required default_agent in cursor|claude_code|codex|generic, exploration_on boolean, feed_size integer 1-50, sources_on unique items in arxiv|hf|openalex|s2|github; additionalProperties false); `paper.schema.json` sha256 %s (`sources` has arxiv, hf, openalex and s2, each nullable, plus `repo_ids`); `swipe_event.schema.json` sha256 %s; `feed.schema.json` sha256 %s.' % (sha('user_profile.schema.json'), sha('paper.schema.json'), sha('swipe_event.schema.json'), sha('feed.schema.json')))
w('- Flags: `FLAG_NAMES` in `impl/backend/store/flags.py` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, and all default off.')
w('- Router: `impl/swipe-ui/src/app.js` (sha256 %s): `#/settings` matches `^#\\/settings$`; a route whose module is missing or has no `mount` shows "Coming soon".' % sha('app.js'))
w('')
w('## Screens evidence')
w('')
w('- Capture real running-app screens. Use C1\'s `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/C5/`, as C2 did with `audit/data/C2/capture_run.sh`, which you may read but not edit. Capture settings in normal (a fixture run log in a temp `LASSE_HOME`), empty (no ingest runs: "Never run") and error (500 plus Retry) at 390x844 and 1280x800, and write manifest entries {screen, state, viewport, file, sha256} to `audit/data/C5/screens/manifest.json`.')
w('- The GitHub connector returns PNGs lossy, so Verdict can\'t check a PNG\'s sha256 from the repo alone (C4\'s screens were first scored UNVERIFIABLE for this reason). For every PNG, also commit `<file>.png.b64` beside it in `audit/data/C5/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C5/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG\'s git blob must all agree. Don\'t edit anything under `audit/data/U5/`, `audit/data/C1/`, `audit/data/C2/` or `audit/data/C4/`.')
w('')
w('## Open carry-forwards that are not yours')
w('')
w('- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn\'t exclude them. That belongs to the unit that wires B2 in, not C5. Your next-feed tests may see swiped papers again; don\'t filter them.')
w('- C2 CONFIRM carry: `v2GestureSemanticsTable` in `gestures.js` is a dead export. It\'s C2\'s file; don\'t use it, edit it or remove it.')
w('- The flag-on `feed_for_user` path is untested, and the `rec_v3` fallback in `api_profile.py` must catch only `ModuleNotFoundError` with `e.name == "impl.recommender.rec_v3"` (today it catches any ImportError). Both belong to the unit that wires B2 in. C5 doesn\'t wire B2 in or touch the seam.')
w('- The A2b CONFIRM and the B1 review left log-only items in `impl/poller/openalex.py`, `impl/poller/links.py` and `impl/recommender/tests/test_embeddings.py`. Don\'t fix them or touch those files.')
w('')
w('## Open questions for the gate')
w('')
w('Items 1 and 3 are now ruled by RULINGS_10, quoted above. The others are not ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.')
w('')
w('1. v1 seam with B2 off: ruled by RULINGS_10 items 1-4. C5 builds and is scored with the B2 flag off on C2\'s v1 feed; the exploration test and toy are DEFERRED under RULINGS_10; the persistence half stays IN; Verdict records the toy as DEFERRED at Phase C close. Follow "B2 is not on main" above.')
w('2. `feed_size` on v1: the brief says `feed_size` "gives that length"; RULINGS_9 item 4 says that holds exactly only when every source is on and enough papers are eligible. Default: test the exact length under those conditions, and test "at most `feed_size`" otherwise.')
w('3. Delete leaves meta rows: ruled by RULINGS_10 item 5. It\'s a carry-forward, not yours to fix: don\'t remove the `event_id:` and `undone:` meta rows, and name them in your RESULT as data that survives "delete my data".')
w('4. Status codes the brief doesn\'t give. Default: `GET` and `PUT /api/v2/settings` with no profile give 404 "no profile", like C2\'s feed, because a profile needs onboarding. `PUT` takes the full settings object; a partial one is a 400, because the schema requires all four keys. `POST /api/v2/export` with no profile returns `profile: null` and empty lists.')
w('5. Ingest status: the brief\'s `stale` is one flag across sources, and it doesn\'t say which sources `by_source` lists. Default: `by_source` has a key for each of the five sources in `sources_on`\'s enum (arxiv, hf, openalex, s2, github), holding the line with the newest `finished_at` for that source, or null. `stale` is true when no line from any source has a `finished_at` within the last 48 h, and also when there are no lines. A line with an `error` field still counts as finished. Take "now" from an injectable clock in tests.')
w('6. "Export round-trips": there is no import route. Default: export, parse the bytes, and check that they equal what Store returns and that canonical JSON of the parsed value reproduces the same bytes.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C5 builder | to=Lingxi | unit=C5 | ref=<head sha8>`, taking the time from `date`. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (%s);' % MAIN)
w('- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);')
w('- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_settings.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` and `LASSE_HOME` shown;')
w('- the verbatim output of `node --test "tests/v2/c5_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;')
w('- each brief behavior test by name with its result, and the toy result, with the exploration test and toy marked "DEFERRED under RULINGS_10" and the persistence toy (RULINGS_10 item 3) with its result;')
w('- the meta rows that survive delete (RULINGS_10 item 5), and how you handled each open question;')
w('- the manifest sha256, and the SHA256SUMS of the screens;')
w('- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.')
w('')
w('---')
w('')
txt = '\n'.join(o) + '\n' + rd('C5.md')
open('/workspace/c5/C5_LAUNCH_PROMPT.md', 'w', encoding='utf-8').write(txt)
