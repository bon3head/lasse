"""Builds /workspace/d3/D3_LAUNCH_PROMPT.md from verified box copies in /workspace/d3/src.
Every source was fetched through cursor-github and checked by git blob: main 5f3e7091 for all
files except the pr38_* copies, which come from C5's PR #38 head 67d54efa. All of them were
re-verified at the C5 merge 6b2557e2 (same blobs; pr38_* are now C5's files on main), and
U0_GATE_RULINGS_11.md (added by 123043e5) was fetched there.
Usage: python3 build_d3_prompt.py "<h:mm AM/PM>" <base sha, 40 hex>   (time from `date`, ET)
The base is the only thing that changes on rebase. With base 5f3e7091 (no C5 merge) the prompt
carries a NOT FROZEN FOR GATE banner. The only other accepted base is the C5 merge 6b2557e2,
where every source below was re-verified; any newer base needs a fresh re-verify and a new
entry in BASES."""
import hashlib, re, sys
S = '/workspace/d3/src/'
OUT = '/workspace/d3/D3_LAUNCH_PROMPT.md'
PRE_C5 = '5f3e709178081d9be80015725ec5c2ffbc1d7f6c'
PR38 = '67d54efa25f8a822a067947bd6dddbc8292c9b0a'
if len(sys.argv) != 3 or not re.fullmatch(r'\d{1,2}:\d\d (AM|PM)', sys.argv[1]) or not re.fullmatch(r'[0-9a-f]{40}', sys.argv[2]):
    raise SystemExit('usage: build_d3_prompt.py "<h:mm AM/PM>" <base sha 40 hex>')
STAMP, BASE = sys.argv[1], sys.argv[2]
C5_MERGE = '6b2557e2344fa2e97f9852914b0c1baa719913f7'
if BASE not in (PRE_C5, C5_MERGE): raise SystemExit('base %s not re-verified; re-check sources first' % BASE)
FROZEN = BASE == C5_MERGE
B8 = BASE[:8]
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
# (box name, git blob prefix, sha256 prefix). Repo path in REPO below.
EXPECT = [('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'), ('U0_GATE_RULINGS_10.md', 'd58074fc', '8b5f72c2'),
          ('U0_GATE_RULINGS_11.md', '9116aa97', '7e958dae'),
          ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'), ('D3.md', '766af559', '2e40b58e'),
          ('C6.md', 'b7de7201', '6e1759d1'), ('D4.md', '514a4d84', 'e442c4d4'),
          ('app.js', '8cf39737', 'b58a2a85'), ('c1_router.test.mjs', 'b6fe8b44', '1d438530'),
          ('api_v2.py', '4210ef7f', 'f7d75356'), ('api_profile.py', '83341c21', 'd1175860'),
          ('store.py', '5e9eb974', 'b52402f3'), ('flags.py', '27e00eb4', '14e48f2f'),
          ('package.py', '6d6024d9', '60663944'), ('detect.py', 'edbff912', '9ac012f9'),
          ('render.py', '1865c96c', '911c48f1'), ('handoff_init.py', '2ea61961', '0b9cafa2'),
          ('handoff_schema.json', '6f48dcf4', '751446a4'), ('user_profile.schema.json', '525d76c3', '15099166'),
          ('paper.schema.json', '1290d772', '6f71b048'), ('handoff_outcome.schema.json', 'cf7896ee', '05563062'),
          ('library_index.js', '7a032041', '15c0ce83'), ('library_model.js', '732b2b67', 'bcb1e06d'),
          ('library_render.js', '8550c684', 'cc14cc31'), ('detail_index.js', 'e898bb24', '86632ffb'),
          ('detail_model.js', '6fafe244', 'e1bb8643'), ('detail_render.js', 'f5940209', '60554693'),
          ('pr38_api_settings.py', '4d3c9a06', 'ae5e43e5'), ('pr38_settings_model.js', '0cfcd599', '210c54d8'),
          ('pr38_settings_index.js', 'dc7d4022', '77ed7493')]
if not FROZEN: EXPECT = [e for e in EXPECT if e[0] != 'U0_GATE_RULINGS_11.md']
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
plan = rd('PLAN_V2_TRACK.md').split('\n')
def L(a, b): return '\n'.join(plan[a-1:b])
d3_plan = L(276, 282)
assert d3_plan.startswith('### D3 Generate, choose target, export and copy UI (45 agent-min)') and plan[282].startswith('### D4')
assert plan[306].startswith('  - D1 after A2b. D2 after D1. D3 after D2, C3 and C4.') and plan[307].startswith('  - B3 after D4. C6 after C5 and D3.')
assert plan[318].startswith('| D |') and plan[64].startswith('- **Tier B:**')
rt = rd('c1_router.test.mjs').split('\n')
assert rt[114].startswith("test('profile API 500 shows an error with Retry, and Retry recovers'")
assert rt[117] == "  const loc = { hash: '#/handoff/2401.00001' };" and rt[118] == '  const router = createRouter({'
assert rt[120] == '    fetch: async () => jsonResponse(status, { user_id: \'local\' }),' and rt[121] == '  });'
assert rt[128] == '  assert.match(root.innerHTML, /Coming soon/);' and rt[129] == '});'
assert "harness({ hash: '#/library', importModule })" in rt[149] and "harness({ hash: '#/library', importModule })" in rt[167]
app = rd('app.js').split('\n')
assert app[208].strip() == "if (target && target.dataset.routerAction === 'retry') render({ force: true });"
QUOTES = [
    ('U0_GATE_RULINGS_2.md', [3]),
    ('U0_GATE_RULINGS_3.md', [1, 3]),
    ('U0_GATE_RULINGS_6.md', [1, 2, 3, 5]),
    ('U0_GATE_RULINGS_9.md', [5, 7]),
    ('U0_GATE_RULINGS_10.md', [5]),
]
REPO = {'app.js': 'impl/swipe-ui/src/app.js', 'c1_router.test.mjs': 'impl/swipe-ui/tests/v2/c1_router.test.mjs',
        'api_v2.py': 'impl/backend/api_v2.py', 'api_profile.py': 'impl/backend/api_profile.py',
        'store.py': 'impl/backend/store/store.py', 'flags.py': 'impl/backend/store/flags.py',
        'package.py': 'impl/handoff/package.py', 'detect.py': 'impl/handoff/detect.py', 'render.py': 'impl/handoff/render.py',
        'handoff_init.py': 'impl/handoff/__init__.py', 'handoff_schema.json': 'impl/handoff/schema.json',
        'library_index.js': 'impl/swipe-ui/src/library/index.js', 'library_model.js': 'impl/swipe-ui/src/library/model.js',
        'library_render.js': 'impl/swipe-ui/src/library/render.js', 'detail_index.js': 'impl/swipe-ui/src/detail/index.js',
        'detail_model.js': 'impl/swipe-ui/src/detail/model.js', 'detail_render.js': 'impl/swipe-ui/src/detail/render.js',
        'pr38_api_settings.py': 'impl/backend/api_settings.py', 'pr38_settings_model.js': 'impl/swipe-ui/src/settings/model.js',
        'pr38_settings_index.js': 'impl/swipe-ui/src/settings/index.js'}
def ref(n): return '`%s` (sha256 %s, git blob %s)' % (REPO[n], sha(n), blob(n)[:8])
C5WHERE = ('on main at %s (C5 merged)' % B8) if FROZEN else ('NOT on main: read from C5\'s PR #38 head %s, which is still open' % PR38[:8])
o = []; w = o.append
w('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=D3 builder | unit=D3 | ref=brief 2e40b58e @ main %s' % (STAMP, B8))
w('')
if not FROZEN:
    w('> **NOT FROZEN FOR GATE.** Base %s has no C5 merge (C5 is PR #38, head %s, still open). C5\'s interfaces below were read from that PR head. Regenerate this prompt against the C5 merge commit, re-verify every source there, and only then send it to the gate. Don\'t launch from this copy.' % (B8, PR38[:8]))
    w('')
w('# Lassë V2 unit D3 launch prompt')
w('')
w('Repo: bon3head/lasse. Start from main at %s (%s). Main has A1, C1, C2, C3 (PR #37, with the 10:32 AM ET brief-change to `c1_router.test.mjs`), C4, D1 and D2 merged%s. Create your own branch, `cursor/v2-d3-handoff-export`, and open a draft PR into main when you\'re done. Your task is the brief at the end of this prompt (spec/briefs/D3.md, sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn\'t. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief\'s `swipe-ui/...` and `backend/...` paths mean `impl/swipe-ui/...` and `impl/backend/...`.' % (B8, BASE, ', and C5 (settings)' if FROZEN else '; C5 (settings) is NOT merged at this base', sha('D3.md'), blob('D3.md')))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are D3\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-tests show, and Verdict alone scores the bars.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5, effort high), 45 agent-min (PLAN_V2_TRACK 8f1e711e lines 65 and 276, and the brief), inside Phase D\'s 210. The unit is killed at 3 FAILs or 90 agent-min (2x budget).')
w('')
w('Dependencies: D2 (`impl/handoff/detect.py`, `render.py`, templates), D1 (`impl/handoff/package.py`), C3 (library) and C4 (detail) are merged on main, and so are A1 (Store, flags, api_v2) and C1 (router). C5 (settings) is %s. Never run in parallel with C6 or D4: both share `impl/swipe-ui/src/handoff/*` with you (C6 adds state hooks after D3 closes; D4 owns only `outcome.js`). B2 (rec-v3, PR #30) is held and not merged. Keep the `rec_v3` flag off, don\'t import `impl.recommender.rec_v3`, and don\'t depend on, import from, copy, or read B2\'s branch or PR #30. Don\'t read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Don\'t run any seal. Don\'t read `audit/data/D2/` scoring material or ask anyone for D2\'s bar-3 repo set; you never need it.' % C5WHERE)
w('')
w('Write list: the brief\'s "Files" line, exactly, plus one test edit carried forward from C3:')
w('')
w('- `impl/swipe-ui/src/handoff/*` except `outcome.js` (D4 owns it; don\'t create it);')
w('- `impl/swipe-ui/tests/v2/d3_*.test.mjs`;')
w('- `impl/backend/api_handoff.py` and `impl/backend/tests/test_api_handoff.py`;')
w('- `audit/data/D3/`;')
w('- `impl/swipe-ui/tests/v2/c1_router.test.mjs` (sha256 %s, git blob %s), for the one change in "The c1_router carry" below and nothing else.' % (sha('c1_router.test.mjs'), blob('c1_router.test.mjs')))
w('')
w('Nothing else. The first four cover the plan\'s area (`swipe-ui/src/handoff/*, backend/api_handoff.py`, PLAN_V2_TRACK:278) plus your tests and evidence.')
w('')
w('## Binding rulings')
w('')
w('These RULINGS files on main bind you. Each item below that names D3 or an interface you own or call is quoted verbatim, per RULINGS_3 item 3. That covers the `.json` download body, the Store public API and its meta calls, the router, api_v2 `MODULES`/`_load_routes`, and the Store `delete_user` behavior C5\'s settings sit on. All %s RULINGS files were checked on main %s. Only RULINGS_2 item 3 names D3. RULINGS (1), RULINGS_4, RULINGS_7 and RULINGS_8 have no item that touches your interfaces. RULINGS_5 rules on D2\'s scoring set and, by its own item 2, binds Verdict only, so it isn\'t quoted. RULINGS_10 items 1-4 rule on C5\'s exploration bars, not on `settings.default_agent`.%s' % ('11' if FROZEN else '10', B8, (' RULINGS_11 (sha256 %s, git blob %s, added by 123043e5) rules only on B2r\'s sizing step and binds Verdict, Axiom and Justin; none of its items names D3 or an interface you own or call, so it isn\'t quoted and gives you nothing to do.' % (sha('U0_GATE_RULINGS_11.md'), blob('U0_GATE_RULINGS_11.md')[:8])) if FROZEN else ''))
w('')
for f, _ in QUOTES:
    w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (f, sha(f), blob(f)))
w('')
NOTE = {
    'U0_GATE_RULINGS_2.md': 'This item rules on D3 directly: it fixes the `.json` download body and its toy.',
    'U0_GATE_RULINGS_3.md': 'Item 1 fixes Store\'s meta call form, which binds you if you use `set_meta`/`get_meta` (for example for the package cache). Item 3 is the rule this prompt follows.',
    'U0_GATE_RULINGS_6.md': 'You add `api_handoff`, so A1 test 6\'s `expected` grows to include it (the P2 pattern). You don\'t edit `test_api_v2.py`.',
    'U0_GATE_RULINGS_9.md': 'These items bind C2. They are quoted because item 5 fixes the rule that every unit writes only through Store\'s public API and names the put/set_meta window, and item 7 fixes the router contract (no unit edits `app.js`).',
    'U0_GATE_RULINGS_10.md': 'This item binds C5. It is quoted because it fixes what C5\'s delete leaves behind in Store; it is not yours to fix.',
}
for f, ns in QUOTES:
    its = items(rd(f))
    w('### `audit/phase1/%s` (%s), item%s %s' % (f, sha(f)[:8], 's' if len(ns) > 1 else '', ', '.join(map(str, ns))))
    w('')
    if f in NOTE: w(NOTE[f]); w('')
    w('```text'); w('\n'.join(its[n] for n in ns)); w('```'); w('')
w('## Plan: PLAN_V2_TRACK.md sha256 %s' % sha('PLAN_V2_TRACK.md'))
w('')
w('D3 section, lines 276-282, verbatim:')
w('')
w('```text'); w(d3_plan); w('```')
w('')
w('Global rules that bind every unit, verbatim (lines 54, 56, 65, 69-72, 74-92, 97-99):')
w('')
w('```text'); w(plan[53]); w(plan[55]); w(plan[64]); w(''); w(L(69, 72)); w(''); w(L(74, 92)); w(''); w(L(97, 99)); w('```')
w('')
w('Schedule, verbatim (lines 307, 308 and 319):')
w('')
w('```text'); w(plan[306]); w(plan[307]); w(plan[318]); w('```')
w('')
w('## Carry-forwards for D3')
w('')
w('- Backend calls: `impl.handoff` (%s) exports D1\'s `build_package`, `canonical_json` and `generate_package`; import `render_prompt`/`render`/`AGENTS` from `impl.handoff.render` and `detect_repo` from `impl.handoff.detect`. `generate_package(store, paper_id, pdf_fetcher=..., files_fetcher=...)` (both default to D1\'s network fetchers) in %s gets the paper and its repos from Store, fetches, calls `build_package(paper, repos, pdf_bytes, repo_files)`, does `store.put("handoff_package", package)`, and returns the package. It raises `HandoffDisabled` when flag `handoff` is off and `KeyError` for an unknown paper. `render_prompt(package, agent="generic", detection=None)` in %s is the pure core and returns RenderedPrompt `{package_sha256, agent, detection, text, text_sha256}`, where `text_sha256` is sha256 of `text.encode("utf-8")`. `render(package, agent, repo_path)` is its gated form, and calls `detect_repo(repo_path)` in %s, which returns all-null detection for None and raises `NotADirectoryError` for a path that isn\'t a directory. `AGENTS` is ("cursor", "claude_code", "codex", "generic"); `DEFAULT_AGENT` is "generic". Call these; don\'t copy or edit them.' % (ref('handoff_init.py'), ref('package.py'), ref('render.py'), ref('detect.py')))
w('- Network: D1\'s default PDF fetcher GETs arxiv.org and its default repo-files fetcher GETs api.github.com. No test, toy or screen may touch the network. Pass fake `pdf_fetcher`/`files_fetcher` callables into `generate_package` in every test, and make `api_handoff.py` take them from an injectable module-level seam so the API tests can too. You may build a small PDF in memory inside your test, keep a fixture under `audit/data/D3/`, or read D1\'s `impl/handoff/tests/fixtures/` read-only.')
w('- Package cache "by (paper id, version)": Store keys `handoff_package` by `package_sha256` only. Find a cached package with `store.list("handoff_package")` and a match on `package["paper"]["id"]` and `package["paper"]["version"]` against the stored paper, or with a meta row through `set_meta`/`get_meta` as RULINGS_3 item 1 says. Never touch `store.db` or a private Store member (RULINGS_9 item 5). A second POST for the same (id, version) must not call the fetchers again; test that with counting fakes. A new version builds a new package.')
w('- Download `.json` (RULINGS_2 item 3): the body is `canonical_json` of the stored package with `package_sha256` removed, so its sha256 equals `package_sha256`. Don\'t serve `store.raw(...)` as is: the stored doc keeps `package_sha256`. The stored package still validates against %s.' % ref('handoff_schema.json'))
w('- Download `.md`: the body is the RenderedPrompt `text` encoded UTF-8, byte for byte, and its sha256 equals `text_sha256`. File names exactly as the brief\'s data shape says.')
w('- api_v2 (%s): `"api_handoff"` is sixth in `MODULES` ("api_profile", "api_feed", "api_library", "api_detail", "api_settings", "api_handoff", "api_outcome"). `_load_routes` reads `ROUTES`, a sequence of `(method, path_regex, handler)`; each handler gets `req` (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. POST bodies are parsed as JSON and invalid JSON is a 400. A `bytes` payload is written as is, but `_respond` still sends `Content-Type: application/json` and no `Content-Disposition`; you can\'t change `api_v2.py`, so the UI names the downloaded file itself (a Blob and an `<a download>` with the brief\'s file name). With `LASSE_QA=1`, `?_fault=500` and `?_fault=empty` give the error and empty states. Once `api_handoff.py` exists, A1 test 6\'s `expected` and `/api/v2/health` list it after `api_settings`%s. Run `test_api_v2.py` on your head.' % (ref('api_v2.py'), ', which is on main at %s' % B8 if FROZEN else ' (or after `api_detail` if C5 isn\'t merged)'))
w('- `_load_routes` silently skips a module that raises ImportError inside (A1 review carry). Test `import impl.backend.api_handoff` directly as well as through the registry.')
w('- Store (%s): `get`, `raw`, `put` (validates; for `handoff_package` it checks `package_sha256` and that the paper exists), `list(kind, **equals)` (top-level exact match, insert order), `set_meta`/`get_meta` (strings, RULINGS_3 item 1). Flags (%s): `FLAG_NAMES` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, all default off.' % (ref('store.py'), ref('flags.py')))
w('- Default agent: `settings.default_agent` lives in the `user_profile` doc (schema %s: enum cursor|claude_code|codex|generic). `GET /api/v2/profile` in %s returns the whole profile on main, and C1\'s `DEFAULT_SETTINGS` in that file makes it "generic". C5\'s `GET /api/v2/settings` (%s, %s) returns the same `settings` object. Read the default from one of these and fall back to "generic" when it is missing or not in `AGENTS`. Test that a stored "codex" preselects codex and that a later stored "claude_code" preselects claude_code on the next mount.' % (sha('user_profile.schema.json')[:8], ref('api_profile.py'), ref('pr38_api_settings.py'), C5WHERE))
w('- Agent labels: C5\'s settings screen (%s, %s) shows the four agents as Generic (copy a plain prompt), Cursor, Claude Code and Codex. Use the same values; reuse the labels if you like, but don\'t import from or edit `settings/*`.' % (ref('pr38_settings_model.js'), C5WHERE))
w('- Router (%s): `#/handoff/<id>` matches `^#\\/handoff\\/(.+)$` and imports `./handoff/index.js`; `params.id` is already URI-decoded. `mount(rootEl, ctx)` gets ctx = {api2, userId, navigate(hash), flags, hash, params}; a returned handle may carry `ready` (a promise) and `destroy()`. A missing module or one with no `mount` shows "Coming soon". You need no router change; `app.js` is not on your list.' % ref('app.js'))
w('- Entry points: C3\'s library (%s) has a "Generate handoff" button that navigates to `handoffHash(id)` = `#/handoff/` + encodeURIComponent(id); C4\'s detail (%s) links to `#/handoff/${paper.id}` unencoded. Both reach you through the router. Don\'t edit either; if an id with a `/` (old-style arXiv) breaks one of them, name it in your RESULT.' % (ref('library_model.js'), ref('detail_model.js')))
w('- Screen conventions (C3, C4, C5): take `ctx.fetch || globalThis.fetch`, so tests can inject a fetch; put `data-screen="handoff"` and a `data-state` on the root element; render a non-blank shell synchronously in `mount`, before any fetch. C1\'s router test "route #/handoff/2401.00001 renders non-blank" will import your real module with flags `{ui_v2: true}` only (no `handoff`), and the router passes no `fetch` into ctx, so `globalThis.fetch` would go to the unreachable `http://api.test`. With `handoff` not true, show the off state and make no fetch at all. That test passes only if your screen shows `data-screen="handoff"` and doesn\'t crash. With `handoff` on, a profile with no `settings` must fall back to "generic".')
w('- "Mark outcome": after export, the button lazy-imports `./outcome.js`; while that import fails it shows a placeholder. Don\'t create `outcome.js`.')
w('- "New behavior sits behind a default-off flag": every `api_handoff` route answers an error when flag `handoff` is off and never builds or renders. The screen is reached only through the router, which runs only when `ui_v2` is on; with `handoff` off it shows a non-blank "Handoff is off" state.')
w('- Allow-list scan: a test reads every file in `impl/swipe-ui/src/handoff/` and fails on any URL scheme (`[a-z][a-z0-9+.-]*://`) or agent CLI string outside the brief\'s list. Its toy plants an extra deep link in a temp copy and must FAIL; don\'t commit the planted file.')
w('- Copy: `navigator.clipboard.writeText(text)`. In Node tests, stub `navigator.clipboard` and capture the argument; the toy hashes the captured string (UTF-8) and compares it with `text_sha256`. A truncated copy FAILS. On a clipboard error, show the error and keep Download available.')
w('- v1 must keep working: `node tests/run-tests.cjs` must stay at 36 passed. B2 stays off in every test and screen.')
w('- Node test runner: use the glob form, `node --test "tests/v2/d3_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"`. %s The Node tests need `python3` with pytest on PATH and the backend requirements installed.' % ('The C5 CONFIRM (receipts, 11:20 AM ET, PR #38 head 67d54efa, now merged at %s) shows v2 178/178, backend 256 passed, 3 skipped, and v1 36; those are your baseline, before your own tests.' % B8 if FROZEN else 'On main %s the C3 CONFIRM (receipts, 11:00 AM ET) shows v2 163/163 and backend 210 passed, 1 skipped; C5 adds its own tests once merged.' % PRE_C5[:8]))
w('- pytest loads every `conftest.py` from the rootdir down. Run pytest from `mvp/meta-ai-v0/`, and don\'t add a conftest.py.')
w('- JS dependencies: `impl/swipe-ui/package.json` has none and isn\'t on your list. Use Node built-ins. If you can\'t, STALL rather than add a dependency. You may import C1\'s test helpers (`c1_support.test.mjs`) read-only.')
w('')
w('## The c1_router carry (one test, one change)')
w('')
w('Plan Auditor\'s C3 brief-change (receipts, 10:32 AM ET) moved the test "profile API 500 shows an error with Retry, and Retry recovers" (lines 115-130) from `#/library` to `#/handoff/2401.00001`, because at that time the handoff route had no module and so showed "Coming soon". Its carry says D3 swaps that fixture for a throwing stub `importModule`. Your real `handoff/index.js` makes that route mount, so the test must stop depending on an unbuilt route. Current lines 118-122:')
w('')
w('```js'); w('\n'.join(rt[117:122])); w('```')
w('')
w('- Change: add a stub `importModule` that throws to the `createRouter({...})` options at lines 119-122, for example `importModule: async () => { throw new Error(\'not built\'); },`, the same option the tests at lines 150 and 168 pass through `harness({ hash: \'#/library\', importModule })`. Keep line 118\'s hash, the 500/200 `fetch` stub, and every assertion. Line 129, `assert.match(root.innerHTML, /Coming soon/);`, stays unchanged.')
w('- The diff touches only lines 115-130 of that file. Give it in your RESULT as a unified diff.')
w('- Toy: make a mutant whose Retry doesn\'t re-fetch, by replacing `render({ force: true })` on app.js line 209 with `undefined`, in a scratch copy or a stash that you never commit. The edited test FAILS on the mutant and PASSES on your head. Save both runs\' output under `audit/data/D3/`.')
w('- The full v2 suite is green on your head.')
w('')
w('Don\'t edit any of these:')
w('- D1\'s and D2\'s files: `impl/handoff/*` (`package.py`, `detect.py`, `render.py`, `schema.json`, `templates/*`, `tests/*`, `__init__.py`), `audit/data/D1/`, `audit/data/D2/`.')
w('- A1\'s files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, `impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`.')
w('- C1\'s files: `impl/swipe-ui/src/app.js`, `impl/swipe-ui/index.html`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/qa/capture.mjs` (use it read-only), `impl/backend/api_profile.py`, `impl/backend/tests/test_api_profile.py`, `impl/swipe-ui/tests/v2/c1_*` except the one `c1_router.test.mjs` change above, `audit/data/C1/`.')
w('- C2\'s, C3\'s, C4\'s and C5\'s files: `impl/swipe-ui/src/SwipeDeck.js`, `feed.js`, `gestures.js`, `impl/swipe-ui/src/library/*`, `impl/swipe-ui/src/detail/*`, `impl/swipe-ui/src/settings/*`, `impl/backend/api_feed.py`, `api_library.py`, `api_detail.py`, `api_settings.py`, their tests (`impl/backend/tests/test_api_{feed,library,detail,settings}.py`, `impl/swipe-ui/tests/v2/c2_*`, `c3_*`, `c4_*`, `c5_*`), and `audit/data/C2/` to `audit/data/C5/`.')
w('- D4\'s and C6\'s areas: `impl/swipe-ui/src/handoff/outcome.js`, `impl/backend/api_outcome.py`, `audit/data/D4/`, `impl/swipe-ui/src/states/*`. Shared modules: `impl/swipe-ui/src/accessibility.js` (reuse it read-only), `impl/poller/*`, `impl/license_gate/*` and `impl/recommender/*`.')
w('')
w('Note any of these that block you in your RESULT.')
w('')
w('## Screens evidence')
w('')
w('- Capture real running-app screens. Use C1\'s `impl/swipe-ui/qa/capture.mjs` read-only (headless Chrome over CDP; `--url --screen --state normal|empty|error --viewport 390x844|1280x800 --out --manifest [--b64]`), or a script of your own under `audit/data/D3/`. Run api_v2 with `LASSE_FLAGS=ui_v2,handoff`, a temp SQLite file, fake fetchers and a fixture paper; never the network and never the real `~/.lasse`. Capture the handoff screen at 390x844 and 1280x800 in: normal (the Export step, with the preview and the launch strings for the chosen agent), empty (the Generate step before a package exists, or "Handoff is off"), and error (package 500 with Retry). Add the Target step with a bad repo path (the 400 message) at both viewports. Write manifest entries {screen, state, viewport, file, sha256} to `audit/data/D3/screens/manifest.json`.')
w('- The GitHub connector returns PNGs lossy, so Verdict can\'t check a PNG\'s sha256 from the repo alone. For every PNG, also commit `<file>.png.b64` beside it in `audit/data/D3/screens/`: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/D3/screens/SHA256SUMS` listing the sha256 of each PNG. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG\'s git blob must all agree. Don\'t edit anything under another unit\'s `audit/data/`.')
w('')
w('## Open carry-forwards that are not yours')
w('')
w('- C3 CONFIRM carry (receipts, 11:00 AM ET): `getQuery` on the library handle (%s, line 136) is dead. It\'s C3\'s file; don\'t use it, edit it or remove it.' % ref('library_index.js'))
w('- C2 CONFIRM carry (receipts, 10:03 AM ET): Refresh shows papers the user already swiped, because the v1 cold start doesn\'t exclude them. It belongs to the unit that wires B2 in.')
w('- RULINGS_9 item 5: the put/set_meta window in C2 can leave a duplicate SwipeEvent after a crash. If you use `set_meta` for your cache, write the package first and the meta row second, and name your own window in your RESULT; don\'t fix C2\'s.')
w('- RULINGS_10 item 5: C5\'s `delete_user` leaves C2\'s `event_id:` and `undone:` meta rows. It also leaves stored handoff packages (they aren\'t user rows) and any meta rows you write. Name what you write in your RESULT; don\'t add a meta delete.')
if FROZEN:
    w('- C5 CONFIRM carries (receipts, 11:20 AM ET): "R10 item 5 marker, units entry + packet to main, LASSE_HOME guard set-only, 390 px wrap". They are C5\'s; don\'t fix them. Keep every test and screen off the real home directory, as C5 did ("real ~ untouched"): if anything you run reads `LASSE_HOME` (C5\'s `api_settings.lasse_home()` does), point it at a temp dir.')
w('- D1 carry (receipts): the extractor is existence-only. Your tests may not assert claim or target content beyond what the package schema requires.')
w('')
w('## Open questions for the gate')
w('')
w('None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.')
w('')
w('1. The `c1_router.test.mjs` edit is outside the brief\'s "Files" line. Default: it is in your write list by this prompt, as the carry from Plan Auditor\'s 10:32 AM ET C3 brief-change. Plan Auditor confirms it at this gate as a D3 BRIEF-CHANGE (as for C3), or strikes it, in which case leave that file alone and report the test as failing because the handoff route is now real.')
w('2. Launch strings and V0. The plan says deep links and CLI commands appear "only where V0 verified the format"; the brief lists the allowed strings and marks the 8,000-character limit UNVERIFIED. Default: emit exactly the brief\'s strings and nothing else; keep the 8,000-character cut-off and its "Too long for a link, use Copy" text, and label it UNVERIFIED in the UI source comment and in your RESULT. Add no other scheme or CLI form, and cite no source outside V0.')
w('3. Flag off. Default: every `api_handoff` route returns 403 `{"error": "flag handoff is off"}` when `handoff` is off and calls nothing in `impl.handoff`; the screen reads `ctx.flags.handoff` and shows "Handoff is off" with no fetch, when it isn\'t true.')
w('4. Status codes the brief doesn\'t give. Default: an unknown `paper_id` on package is 404; a missing or non-string `paper_id` is 400; an unknown `package_sha256` on render or download is 404; an `agent` outside `AGENTS` is 400; `repo_path` that is not a string or null, doesn\'t exist, or isn\'t a directory is 400 with a message naming the path; a fetcher or build error is 500 `{error}` as the brief says.')
w('5. `repo_path` on the `.md` download is a query string. Default: the same validation as render; an empty `repo_path` means null; `agent` is required.')
w('6. Default agent source. ' + ('Default: `GET /api/v2/settings` → `default_agent` (C5, merged at %s), with "generic" as the fallback when the call fails (it answers 404 "no profile" before a profile exists) or the value is missing or not in `AGENTS`. `GET /api/v2/profile` → `settings.default_agent` returns the same value and is equally acceptable; name which one you used.' % B8 if FROZEN else 'Default: `GET /api/v2/profile` → `settings.default_agent`, which exists on main with or without C5, with "generic" as the fallback. If C5 is merged at your base, you may read `GET /api/v2/settings` instead; it returns the same object.'))
w('7. Package cache. Default: the Store-list scan above, with no meta row, so nothing is added to what `delete_user` leaves. A failed build stores nothing and is not cached.')
w('8. Copy in Node. Default: the copy tests run in Node with a `navigator.clipboard` stub; the screens show the Copy button but don\'t need a real clipboard.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=D3 builder | to=Lingxi | unit=D3 | ref=<head sha8>`, taking the time from `date`. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (%s);' % BASE)
w('- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);')
w('- the `c1_router.test.mjs` unified diff, limited to lines 115-130, and the toy output on the no-refetch mutant (FAIL) and on your head (PASS);')
w('- the pytest summary line, verbatim, for `python3 -m pytest impl/backend/tests/test_api_handoff.py`, `python3 -m pytest impl/backend/tests/test_api_v2.py`, `python3 -m pytest impl/handoff` and `python3 -m pytest impl/backend` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;')
w('- the verbatim output of `node --test "tests/v2/d3_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, plus `node --version`;')
w('- each brief behavior test by name with its result, and each acceptance toy (copy, download, allow-list) with its PASS and its FAIL case;')
w('- the cache behavior (fetcher call counts), any meta rows you write, and how you handled each open question;')
w('- the manifest sha256, and the SHA256SUMS of the screens;')
w('- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.')
w('')
w('---')
w('')
txt = '\n'.join(o) + '\n' + rd('D3.md')
open(OUT, 'w', encoding='utf-8').write(txt)
print('wrote', OUT, 'frozen_for_gate=%s' % FROZEN, 'base', BASE)
