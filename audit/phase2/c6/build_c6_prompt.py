"""Builds /workspace/c6/C6_LAUNCH_PROMPT.md from verified box copies in /workspace/c6/src.
Every source was fetched through cursor-github and checked by git blob. Main 2c42caee: the brief,
PLAN_V2_TRACK, RULINGS 1-12, D4.md, app.js, api_v2, flags, api_profile, library/detail/settings files
and C5's api_settings (main blobs equal the D3 copies verified at 6b2557e2; main commits 6b2557e2..2c42caee
touch no mvp/, spec/, RULINGS or PLAN file). D3's files (pr40_*) come from PR #40 head 560dbf15, not merged.
Usage: python3 build_c6_prompt.py "<h:mm AM/PM>" <base sha, 40 hex>   (time from `date`, ET)
The base is the only thing that changes on rebase. With base 2c42caee (no D3 merge) the prompt carries a
NOT FROZEN FOR GATE banner. To freeze: when D3 merges, re-verify every source at the merge commit (pr40_*
must equal D3's files on main), put the merge sha in D3_MERGES, and rebuild with that base."""
import hashlib, re, sys
S = '/workspace/c6/src/'
OUT = '/workspace/c6/C6_LAUNCH_PROMPT.md'
PRE_D3 = '2c42caeef491a9162f0d3911e62b76ea9162c040'
PR40 = '560dbf158897b4d4e213d762c4d16084b202479c'
D3_MERGES = ('803c8a3ae7fb51ec5ecacafed6f866d0e3fd82ad', '6ba4f7185c1fb022f85c7a88f08f57ce07659b31')  # re-verified 2026-10-26 (6ba4f718 adds only RULINGS_18 and receipts.log over 803c8a3a): every src blob on main equals EXPECT; PR #40 files on main equal 560dbf15
if len(sys.argv) != 3 or not re.fullmatch(r'\d{1,2}:\d\d (AM|PM)', sys.argv[1]) or not re.fullmatch(r'[0-9a-f]{40}', sys.argv[2]):
    raise SystemExit('usage: build_c6_prompt.py "<h:mm AM/PM>" <base sha 40 hex>')
STAMP, BASE = sys.argv[1], sys.argv[2]
if BASE != PRE_D3 and BASE not in D3_MERGES: raise SystemExit('base %s not re-verified; re-check sources first' % BASE)
FROZEN = BASE in D3_MERGES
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
EXPECT = [('C6.md', 'b7de7201', '6e1759d1'), ('D3.md', '766af559', '2e40b58e'), ('D4.md', '514a4d84', 'e442c4d4'),
          ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'),
          ('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'), ('U0_GATE_RULINGS_10.md', 'd58074fc', '8b5f72c2'),
          ('U0_GATE_RULINGS_11.md', '9116aa97', '7e958dae'), ('U0_GATE_RULINGS_12.md', '1b392f5e', 'c9362168'),
          ('U0_GATE_RULINGS_13.md', '62267540', 'd5f600ab'), ('U0_GATE_RULINGS_14.md', '2a5e029c', '25585974'),
          ('U0_GATE_RULINGS_15.md', 'af6ec9cb', '267ec9a3'), ('U0_GATE_RULINGS_16.md', '57328d90', 'e035aaeb'),
          ('U0_GATE_RULINGS_17.md', '4da06bb2', 'dd1ecf3a'), ('U0_GATE_RULINGS_18.md', '812246a8', '9271d8ab'),
          ('app.js', '8cf39737', 'b58a2a85'), ('api_v2.py', '4210ef7f', 'f7d75356'), ('flags.py', '27e00eb4', '14e48f2f'),
          ('api_profile.py', '83341c21', 'd1175860'), ('library_index.js', '7a032041', '15c0ce83'),
          ('library_model.js', '732b2b67', 'bcb1e06d'), ('library_render.js', '8550c684', 'cc14cc31'), ('detail_model.js', '6fafe244', 'e1bb8643'),
          ('detail_render.js', 'f5940209', '60554693'), ('pr38_api_settings.py', '4d3c9a06', 'ae5e43e5'),
          ('pr38_settings_index.js', 'dc7d4022', '77ed7493'), ('pr38_settings_model.js', '0cfcd599', '210c54d8'),
          ('settings_render.js', 'd8f7af95', 'caa2a79d'),
          ('pr40_api_handoff.py', '3dea10b0', '169c6514'), ('pr40_handoff_index.js', '7eb103a6', '359f68a2'),
          ('pr40_handoff_model.js', 'c94a25ab', '81c391a4'), ('pr40_handoff_render.js', '942da624', '4ab32ea4'),
          ('pr40_test_output.txt', '11fda15a', 'ef3e041d')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
RULINGS = ['U0_GATE_RULINGS.md'] + ['U0_GATE_RULINGS_%d.md' % i for i in range(2, 19)]
plan = rd('PLAN_V2_TRACK.md').split('\n')
def L(a, b): return '\n'.join(plan[a-1:b])
assert plan[230].startswith('### C6 Errors and empty states (45 agent-min)') and plan[239].startswith('## Phase D')
assert plan[64].startswith('- **Tier B:**') and 'C1-C6' in plan[64]
assert plan[69].startswith('- Parallel builders only where units share no files')
assert plan[307].startswith('  - B3 after D4. C6 after C5 and D3.') and plan[317].startswith('| C |')
assert plan[95].startswith('- Repo: id (owner/name)') and plan[86].startswith('- **Screenshots (each phase close):**')
brief = rd('C6.md')
assert '- **Files (write only these):** `swipe-ui/src/states/*`' in brief and '- **Tier:** B (Sonnet 5.5).' in brief and '- **Budget:** 45 agent-min.' in brief
app = rd('app.js').split('\n')
assert app[80].startswith('function renderRouterError(message)') and "data-router-action=\"retry\"" in app[82]
assert app[208].strip() == "if (target && target.dataset.routerAction === 'retry') render({ force: true });"
hi = rd('pr40_handoff_index.js'); hr = rd('pr40_handoff_render.js')
assert "import('./outcome.js')" in hi and "rootEl.querySelector('[data-role=\"outcome\"]')" in hi
assert 'export function renderError(view, message)' in hr and 'data-action="retry">Retry</button>' in hr
assert "getQuery: () => ({ ...query })," == rd('library_index.js').split('\n')[135].strip()
ts = rd('pr40_test_output.txt')
assert '350 passed, 3 skipped' in ts and '# pass 252' in ts and '36 passed, 0 failed' in ts and '207 passed' in ts
QUOTES = [
    ('U0_GATE_RULINGS.md', [5]),
    ('U0_GATE_RULINGS_2.md', [3]),
    ('U0_GATE_RULINGS_3.md', [3]),
    ('U0_GATE_RULINGS_6.md', [1]),
    ('U0_GATE_RULINGS_9.md', [5, 7]),
    ('U0_GATE_RULINGS_10.md', [4, 5]),
]
REPO = {'app.js': 'impl/swipe-ui/src/app.js', 'api_v2.py': 'impl/backend/api_v2.py', 'flags.py': 'impl/backend/store/flags.py',
        'api_profile.py': 'impl/backend/api_profile.py', 'library_index.js': 'impl/swipe-ui/src/library/index.js',
        'library_model.js': 'impl/swipe-ui/src/library/model.js', 'library_render.js': 'impl/swipe-ui/src/library/render.js', 'detail_model.js': 'impl/swipe-ui/src/detail/model.js',
        'detail_render.js': 'impl/swipe-ui/src/detail/render.js', 'pr38_api_settings.py': 'impl/backend/api_settings.py',
        'pr38_settings_index.js': 'impl/swipe-ui/src/settings/index.js', 'pr38_settings_model.js': 'impl/swipe-ui/src/settings/model.js',
        'settings_render.js': 'impl/swipe-ui/src/settings/render.js', 'pr40_api_handoff.py': 'impl/backend/api_handoff.py',
        'pr40_handoff_index.js': 'impl/swipe-ui/src/handoff/index.js', 'pr40_handoff_model.js': 'impl/swipe-ui/src/handoff/model.js',
        'pr40_handoff_render.js': 'impl/swipe-ui/src/handoff/render.js', 'pr40_test_output.txt': 'audit/data/D3/test_output.txt',
        'D4.md': 'spec/briefs/D4.md', 'D3.md': 'spec/briefs/D3.md'}
def ref(n): return '`%s` (sha256 %s, git blob %s)' % (REPO[n], sha(n), blob(n)[:8])
D3WHERE = ('on main at %s (D3 merged)' % B8) if FROZEN else ('NOT on main: read from D3\'s PR #40 head %s, which is still open and under review' % PR40[:8])
o = []; w = o.append
if not FROZEN:
    w('> **NOT FROZEN FOR GATE.** Base %s has no D3 merge (D3 is PR #40, head %s, still open; Verdict is reviewing it). C6 depends on D3 and edits hook lines in `impl/swipe-ui/src/handoff/*`, which exists only on that PR. D3\'s interfaces below were read from that PR head. Regenerate this prompt against the D3 merge commit, re-verify every source there, and only then send it to the gate. Don\'t launch from this copy.' % (B8, PR40[:8]))
    w('')
w('# Lassë V2 unit C6 launch prompt')
w('')
w('Repo: bon3head/lasse. Start from main at %s (%s). Main has A1, C1, C2, C3, C4, C5, D1 and D2 merged%s. Create your own branch, `cursor/v2-c6-states`, and open a draft PR into main when you\'re done. Your task is the brief at the end of this prompt (spec/briefs/C6.md, sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn\'t. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root. The brief\'s `swipe-ui/...` and `backend/...` paths mean `impl/swipe-ui/...` and `impl/backend/...`.' % (B8, BASE, ', and D3 (handoff screen and API)' if FROZEN else '; D3 (handoff) is NOT merged at this base', sha('C6.md'), blob('C6.md')))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are C6\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-tests show, and Verdict alone scores the bars.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5, effort high), 45 agent-min (the brief\'s Tier and Budget lines, and PLAN_V2_TRACK %s lines 65 and 231), inside Phase C\'s 315. The unit is killed at 3 FAILs or 90 agent-min (2x budget).' % sha('PLAN_V2_TRACK.md')[:8])
w('')
w('Dependencies: C1 to C5 (router, onboarding, feed, library, detail, settings) are merged on main, and so are A1 (Store, flags, api_v2), D1 and D2. D3 (handoff) is %s. No parallel run: the brief says C6 shares files with C1, C2, C3, C4, C5, D3 (hook lines) and D4 (the same `handoff/` directory), "Never parallel with any of them". In particular C6 and D4 must not run at the same time, and neither may run beside any unit whose write list overlaps yours. If you see another builder\'s open branch touching a file on your list, STALL and say so. B2 (rec-v3) is held and not merged. Keep the `rec_v3` flag off, don\'t import `impl.recommender.rec_v3`, and don\'t depend on, import from, copy, or read B2\'s branch or PR. Don\'t read, fetch or reference any B2 hold-out or seal material (`audit/phase2/b2/*` and anything it points to); doing so voids the unit. Never run a seal or a pilot.' % D3WHERE)
w('')
w('Write list: the brief\'s "Files (write only these)" line, exactly:')
w('')
w('- `impl/swipe-ui/src/states/*` (your component and its helpers);')
w('- 1-line hook edits in `impl/swipe-ui/src/app.js`, `impl/swipe-ui/src/onboarding/*`, `impl/swipe-ui/src/feed.js`, `impl/swipe-ui/src/SwipeDeck.js`, `impl/swipe-ui/src/library/*`, `impl/swipe-ui/src/detail/*`, `impl/swipe-ui/src/settings/*` and `impl/swipe-ui/src/handoff/*` (never `outcome.js`: D4 owns it; don\'t create it);')
w('- `impl/swipe-ui/tests/v2/c6_*.test.mjs`;')
w('- `audit/data/C/` (the Phase C screenshot set, its manifest, and your evidence and fixture scripts).')
w('')
w('Nothing else. No backend file is on the list: every fault you need already exists (see "Interfaces you call"). If you find you need any other file, don\'t write it; STALL and name it, because an extra file is allowed only by an allowance written into the GATE-PASS line itself.')
w('')
w('## Before any change: environment and baseline')
w('')
w('The suite counts on record don\'t agree, and the difference is the installed Python packages. Verdict\'s C5 CONFIRM (receipts, 11:20 AM ET) shows backend 256 passed, 3 skipped, v2 178/178, v1 36. D3\'s builder measured backend 312 passed, 3 skipped and v2 212 at 6b2557e2 after pip-installing numpy, scipy and scikit-learn. Correction (Verdict, D3): the base counts at D3\'s head %s are backend 350 passed, 3 skipped, v2 252/252 and v1 36; `impl/handoff` records 207 (%s). The base you start from (main %s, the D3 merge) carries D3\'s files byte-identical to that head (checked by git blob); the other commits since are audit-only. These numbers are a reference only. So, before you edit anything:' % (PR40[:8], ref('pr40_test_output.txt'), B8))
w('')
w('1. Record your environment: `python3 --version`, `node --version`, the full `python3 -m pip freeze`, and every package you installed yourself (name, version, and the command). Install only what the existing suites need (`impl/backend/requirements-v2.txt` and what the tests import); don\'t add a dependency to any file.')
w('2. On the untouched base %s, run `python3 -m pytest impl/backend` and `python3 -m pytest impl/handoff` from `mvp/meta-ai-v0/`, and `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs` from `impl/swipe-ui/`. Save the output under `audit/data/C/baseline/` and give each summary line verbatim in your RESULT.' % B8)
w('3. Compare your baseline with the numbers above and explain any difference by the installed packages. Your final counts are judged against your own baseline: every baseline test still passes, plus your c6 tests.')
w('')
w('## Binding rulings')
w('')
w('These RULINGS files on main bind you. Each item below that names C6, Phase C\'s close, or an interface you call or edit hook lines in is quoted verbatim, per RULINGS_3 item 3. All 18 RULINGS files were checked on main %s:' % B8)
w('')
for f in RULINGS:
    w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (f, sha(f), blob(f)[:8]))
w('')
w('No RULINGS item names C6. The quoted items touch the Phase C screenshot set (RULINGS (1) item 5, RULINGS_10 item 4), D3\'s download (RULINGS_2 item 3, which your `handoff/*` hook must not change), the `_fault` path you inject faults through (RULINGS_6 item 1), the router and Store write rule (RULINGS_9 items 5 and 7), and the meta rows C5\'s delete leaves (RULINGS_10 item 5). Not quoted, with the reason: the other items of RULINGS (1) (Phase A and U-track notes); RULINGS_3 items 1-2 (Store meta call form; you write no backend code and call no Store API); RULINGS_2 items 1-2, RULINGS_4, RULINGS_5, RULINGS_7, RULINGS_11 and RULINGS_12 (they rule on other units\' scoring, sizing or test steps, and none names C6 or a screen, route or file you touch); RULINGS_6 items 2-6 (the A1 test fix procedure, done); RULINGS_8 (binds C1\'s cold-start seam, which you don\'t call); RULINGS_9 items 1-4, 6 and 8 and RULINGS_10 items 1-3 (C2\'s and C5\'s own bars). RULINGS_13, RULINGS_14, RULINGS_15, RULINGS_16, RULINGS_17 and RULINGS_18 (new on main since the pre-D3 base) were each read in full: every item is a B2r ruling (pilot, sizing and launch procedure for the held rec-v3 unit) and none names C6, a state screen, `swipe-ui`, `handoff/*` or D3, `settings/*` or C5, or a backend API you call, so none is quoted. You must not read or act on them.')
w('')
NOTE = {
    'U0_GATE_RULINGS.md': 'Binds no bar. It is quoted because it names Phase C, whose screenshot set you produce: Verdict may compare your shots with the frozen U5 baseline. You don\'t need or read those baseline shots.',
    'U0_GATE_RULINGS_2.md': 'This item binds D3. It is quoted because you add hook lines in `handoff/*`: the `.json` and `.md` downloads and their hash checks must behave byte for byte as before.',
    'U0_GATE_RULINGS_3.md': 'This is the rule this prompt follows.',
    'U0_GATE_RULINGS_6.md': 'It is quoted because your fault tests and screens go through api_v2\'s `_fault` handling (A1 bar 6: "`_fault` is ignored unless `LASSE_QA=1`"). `api_v2.py` and its test stay unchanged.',
    'U0_GATE_RULINGS_9.md': 'These items bind C2. Item 5 is quoted because it fixes the Store write rule and names the put/set_meta window (C2\'s, not yours). Item 7 is quoted because it fixes the router contract for screen units; your brief separately allows 1-line hook edits in `app.js` (gate question 2).',
    'U0_GATE_RULINGS_10.md': 'Item 4 binds Verdict at Phase C close, which your screenshot set feeds; it means the exploration toy stays DEFERRED and you add no exploration screen or state. Item 5 binds C5 and is quoted as a carry that is not yours.',
}
for f, ns in QUOTES:
    its = items(rd(f))
    w('### `audit/phase1/%s` (%s), item%s %s' % (f, sha(f)[:8], 's' if len(ns) > 1 else '', ', '.join(map(str, ns))))
    w('')
    if f in NOTE: w(NOTE[f]); w('')
    w('```text'); w('\n'.join(its[n] for n in ns)); w('```'); w('')
w('## Plan: PLAN_V2_TRACK.md sha256 %s' % sha('PLAN_V2_TRACK.md'))
w('')
w('C6 section, lines 231-239, verbatim:')
w('')
w('```text'); w(L(231, 239)); w('```')
w('')
w('Global rules that bind every unit, verbatim (lines 54, 56, 65, 69-72, 74-92, 96):')
w('')
w('```text'); w(plan[53]); w(plan[55]); w(plan[64]); w(''); w(L(69, 72)); w(''); w(L(74, 92)); w(''); w(plan[95]); w('```')
w('')
w('Schedule, verbatim (lines 308 and 318):')
w('')
w('```text'); w(plan[307]); w(plan[317]); w('```')
w('')
w('## Interfaces you call')
w('')
w('- Router (%s): `ROUTES` maps hashes to `./onboarding/index.js`, `./feed.js`, `./library/index.js`, `./detail/index.js`, `./settings/index.js` and `./handoff/index.js`. `mount(rootEl, ctx)` gets ctx = {api2, userId, navigate(hash), flags, hash, params}; a returned handle may carry `ready` and `destroy()`. The router\'s own error (line 81, `renderRouterError`) shows "Something went wrong", the message ("The server answered <status>." or "The server could not be reached.") and a Retry button with `data-router-action="retry"`; line 209 re-renders on that click. C1\'s `c1_router.test.mjs` asserts those strings, "Coming soon", "Page not found" and the `#/feed` links.' % ref('app.js'))
w('- Faults (%s): with `LASSE_QA=1`, `?_fault=500` answers 500 `{"error": "injected"}` before any route runs, `?_fault=empty` runs the request against a fresh in-memory Store (so it sees no profile and no papers), and `?_fault=slow` waits 3 s. Without `LASSE_QA=1`, `_fault` is ignored. Screens don\'t add `_fault` themselves: in Node tests inject a fake fetch (`ctx.fetch`, as C3-C5 and D3 do); for screenshots wrap fetch in a harness of your own under `audit/data/C/` that appends `_fault` to the one call you are faulting. "Offline" is a fetch that rejects (a `TypeError`), not an HTTP status.' % ref('api_v2.py'))
w('- Flags (%s): `FLAG_NAMES` is ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff"), read from `LASSE_FLAGS`, all default off. You can\'t add a flag (gate question 3).' % ref('flags.py'))
w('- Stale ingest (C5, %s): `GET /api/v2/ingest/status` reads `ingest_runs.jsonl` under `lasse_home()` (= `LASSE_HOME`, else `~/.lasse`) and returns `{by_source, stale}`; a usable line has `source` in ("arxiv", "hf", "openalex", "s2", "github") and a parseable `finished_at`; `stale` is true when no source finished in the last 48 h (`STALE_AFTER`), which includes a missing or empty log. C5\'s settings screen (%s, %s, %s) already shows its own "Stale: ..." banner with `data-ingest="stale"`; `STALE_HOURS` is 48. Your 72 h-old run-log test writes that file in a temp `LASSE_HOME`.' % (ref('pr38_api_settings.py'), ref('pr38_settings_index.js'), ref('pr38_settings_model.js'), ref('settings_render.js')))
w('- No repo and license (C4, %s, %s): detail shows "No code linked" when `repos` is empty (`noCode`), shows "No license detected" when `spdx` is null, and shows code actions (clone URL, repo files) only when the card\'s `code_actions` is non-empty. The plan says an UNKNOWN license blocks code reuse and never blocks display: `license_unknown` keeps the paper visible and adds no code action.' % (ref('detail_model.js'), ref('detail_render.js')))
w('- Library (C3, %s, %s, %s): the screen takes `ctx.fetch`, else `globalThis.fetch`, and puts `data-screen="library"` and `data-state` on its root (D3 does the same with `data-screen="handoff"`). Keep those attributes when you hook a state in.' % (ref('library_index.js'), ref('library_model.js'), ref('library_render.js')))
w('- Handoff (D3, %s): %s, %s and %s. The screen is off ("Handoff is off", no fetch) unless `ctx.flags.handoff` is true. `generate()` POSTs `/api/v2/handoff/package`; any failure shows `renderError(view, message)`: "Could not build the package. <message>" with `data-action="retry"`, and Retry calls `generate` again. The API answers 403 while `handoff` is off, 404 for an unknown paper and 500 `{error}` when a fetcher or the build fails; tests replace the network through the `PDF_FETCHER` and `FILES_FETCHER` module seams in `api_handoff.py`. Your `package_failed` hook goes on that error path and must keep Retry wired to `generate`. D3\'s own tests (`d3_*.test.mjs`) assert this markup; they must still pass unchanged.' % (D3WHERE, ref('pr40_handoff_index.js'), ref('pr40_handoff_render.js'), ref('pr40_api_handoff.py')))
w('- "Mark outcome" (D3): after export, D3 lazy-imports `./outcome.js` and calls its `mount(host, ctx)` on the `[data-role="outcome"]` element, with ctx extended by `package_sha256`, `agent` and `paper_id`; while that import fails it shows "Outcome tracking is not available yet." That `mount(host, ctx)` shape is D3\'s guess at D4\'s interface, and D4 decides it (%s). Don\'t create `outcome.js`, don\'t change that call, and don\'t add a state kind for it.' % ref('D4.md'))
w('- Capture: C1\'s `impl/swipe-ui/qa/capture.mjs` (git blob 5898a8db at %s) is read-only; read its usage line, and wrap it from a script under `audit/data/C/` if it doesn\'t fit. D3\'s `audit/data/D3/` has a fixture server and a harness you may read for the pattern; don\'t edit them.' % B8)
w('')
w('## Hook rules')
w('')
w('- "1-line hook" means: in each hooked file, one import line for `states/index.js` plus, at each state site, one line that calls `render(kind, el, {...})`. No other change to that file. Give each hooked file\'s unified diff in your RESULT with its added and removed line counts.')
w('- Keep every string, `data-*` attribute and button wiring that an existing test asserts (C1-C5 and D3 tests, and v1\'s `tests/run-tests.cjs`). You may not edit another unit\'s tests. Pass the existing message through `message` and keep Retry on the same handler. If a hook can\'t keep an existing test passing, leave that site alone and name it in your RESULT.')
w('- v1 must keep working: `SwipeDeck.js` and `feed.js` also serve v1. A hook there runs only on the v2 path (the router mounts it only when `ui_v2` is on); with `ui_v2` off the v1 output is unchanged and `node tests/run-tests.cjs` stays at 36 passed.')
w('- Screens stay non-blank: no state replaces a screen\'s root with nothing. "Blank" means the screen root has no visible text and no button (the brief).')
w('- No network in any test or screen. Every test and capture run uses a temp `HOME` and a temp `LASSE_HOME`, a temp SQLite file, and never the real `~/.lasse`.')
w('- Node test runner: use the glob form, `node --test "tests/v2/c6_*.test.mjs"`, from `impl/swipe-ui/`. Node 22 rejects a directory argument. Also run `node --test "tests/v2/*.test.mjs"`. Run pytest from `mvp/meta-ai-v0/` and don\'t add a conftest.py. `impl/swipe-ui/package.json` has no dependencies and isn\'t on your list: use Node built-ins, or STALL. You may import C1\'s test helpers (`c1_support.test.mjs`) read-only.')
w('')
w('Don\'t edit any of these (each belongs to another unit, or is shared):')
w('- A1\'s files: `impl/backend/store/*`, `impl/backend/migrations/*`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, their tests, `audit/data/A1/`.')
w('- Every backend route file and test: `impl/backend/api_profile.py`, `api_feed.py`, `api_library.py`, `api_detail.py`, `api_settings.py`, `api_handoff.py`, and `impl/backend/tests/*`.')
w('- C1\'s `impl/swipe-ui/index.html` and `impl/swipe-ui/qa/*`; `impl/swipe-ui/src/gestures.js`, `accessibility.js`, `designTokens.js` (reuse them read-only); every test outside `c6_*` (`c1_*` to `c5_*`, `d3_*`, v1 `tests/*`).')
w('- D1\'s and D2\'s `impl/handoff/*`; D4\'s `impl/swipe-ui/src/handoff/outcome.js`, `impl/backend/api_outcome.py`, `audit/data/D4/`, `audit/data/D/`; `impl/poller/*`, `impl/license_gate/*`, `impl/recommender/*`; every other unit\'s `audit/data/<unit>/`.')
w('')
w('## Screens evidence (Phase C close)')
w('')
w('- 30 PNGs: {onboarding, feed, library, detail, settings} x {normal, empty, error} x {390x844, 1280x800}, real running-app screens, in `audit/data/C/screens/`, with `audit/data/C/screens/manifest.json` = `[{screen, state, viewport, file, sha256}]` (sha256 over the raw PNG bytes). Run api_v2 with `LASSE_FLAGS=ui_v2` (add `handoff` only where a screen needs it), `LASSE_QA=1`, temp `HOME` and `LASSE_HOME`, a temp SQLite file and fixture data. Say in your RESULT how each (screen, state) was produced (which fault or fixture).')
w('- The GitHub connector returns PNGs lossy, so Verdict can\'t check a PNG\'s sha256 from the repo alone. For every PNG, also commit `<file>.png.b64` beside it: base64 of the exact PNG bytes on one line (`base64 -w0`). Also commit `audit/data/C/screens/SHA256SUMS`. The manifest sha256, SHA256SUMS, the decoded .b64 bytes and the PNG\'s git blob must all agree.')
w('- The 8 kinds: also save one render of each kind (text plus its action button) as test output under `audit/data/C/`, so the "all 8 kinds" bar can be checked without the screens.')
w('')
w('## Open carry-forwards that are not yours')
w('')
w('- C3 CONFIRM carry (receipts, 11:00 AM ET): `getQuery` on the library handle (%s, line 136) is dead. It\'s C3\'s; don\'t use it, edit it or remove it, even though you add a hook line in that file.' % ref('library_index.js'))
w('- C2\'s refresh repeat (a Verdict carry on C2: the feed\'s Refresh can return papers already shown). It belongs to the unit that wires B2 into the feed, not to you. Your `empty_feed` Refresh action re-runs the existing feed load and doesn\'t change what it returns.')
w('- RULINGS_9 item 5: the put/set_meta window in C2 can leave a duplicate SwipeEvent after a crash. It\'s C2\'s known gap; you write no Store data, so you add no window of your own.')
w('- C5 CONFIRM carries (receipts, 11:20 AM ET): "R10 item 5 marker, units entry + packet to main, LASSE_HOME guard set-only, 390 px wrap". They are C5\'s; don\'t fix them. C5\'s `lasse_home()` only checks that `LASSE_HOME` is set, so set it to a temp dir and use a temp `HOME` too in every test and capture run. If a 390 px settings screenshot wraps badly, name it; don\'t restyle C5\'s screen beyond your hook line.')
w('- D3\'s `outcome.js` `mount(host, ctx)` call is a guess at D4\'s interface. D4 owns the outcome-view mount contract; leave it alone. Known D3 defect (Verdict D3 carry): a later Copy or Download repaint of the handoff screen wipes the mounted outcome view. It is D4\'s to fix; your `handoff/*` hook lines must not make it worse, and your error/empty states must not rely on the outcome view surviving a repaint.')
w('- Verdict D3 carry: the 8,000-character Cursor link cutoff in D3 is UNVERIFIED against Cursor itself. Don\'t assert it in a c6 test or rely on it for a state.')
w('- Verdict D3 carry: D3\'s command allow-list misses `ollama run` and `npx claude-code -p`. It is D3\'s/D4\'s gap; don\'t edit the allow-list or add states for those commands.')
w('- Verdict D3 carry: the race between the settings load and the agent pick on the handoff screen is untested. Don\'t fix it; if a state you add can show during that window, name it in your RESULT.')
w('')
w('## Open questions for the gate')
w('')
w('None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.')
w('')
w('1. Write list. Default: the brief\'s Files line only, with no extra file. If Plan Auditor wants to allow any extra file (for example an edit to another unit\'s test whose assertion a hook would break), the allowance phrase must be in the GATE-PASS line itself; without it, the file is off limits and you report the conflict.')
w('2. `app.js` hooks. PLAN_V2_TRACK:70 gives routing to C1, and RULINGS_9 item 7 bars C2 from editing `app.js`; your brief lists "1-line hook edits in `swipe-ui/src/app.js`". Default: allowed as the brief says, limited to `renderRouterError` (line 81) and the router\'s offline/API error path, with the route table, `matchRoute`, the ctx keys and the line-209 Retry wiring unchanged.')
w('3. Default-off flag. The brief says new behavior sits behind a default-off flag, `FLAG_NAMES` is fixed in A1\'s `flags.py`, and that file isn\'t on your list. Default: no new flag; the states are reached only through v2 screens, which the router mounts only when `ui_v2` (default off) is on, and the handoff kinds only when `handoff` is also on. v1 output with `ui_v2` off is unchanged.')
w('4. Where `stale_ingest` shows. Default: on the feed screen, as a notice with an "Open settings" action (`#/settings`), when `GET /api/v2/ingest/status` returns `stale: true`; the feed cards still show. A missing or empty run log counts as stale, as C5\'s endpoint says. Settings keeps C5\'s own banner; don\'t duplicate it there.')
w('5. `license_unknown` versus the brief\'s "block-license repo" test. The Repo shape has `license_state` (PLAN_V2_TRACK:96); C4\'s detail screen shows only `spdx` ("No license detected" when null) and hides code actions when the card\'s `code_actions` is empty. Default: a repo whose `license_state` blocks reuse (block or unknown), or whose `spdx` is null, shows the `license_unknown` state on that repo with "Learn why"; the paper and the rest of the detail screen stay visible, and code actions stay hidden exactly as C4 decides them. Name the `license_state` values you mapped and where you read them.')
w('6. Baseline. Default: as in "Before any change": record the installed packages and measure the baseline at %s before any edit. The D3-head counts (backend 350/3 skipped, v2 252/252, v1 36) are the reference; you are judged against your own measured baseline, with installed deps stated. If your baseline differs and the packages don\'t explain it, STALL before editing.' % B8)
w('7. Scheduling. Default: you don\'t start while D4 or any unit sharing your write list is running; Lingxi confirms that at launch.')
w('8. D3 carries in your hook path. Default: your `handoff/*` hook lines add states only and leave the outcome-view mount, the Copy/Download repaint, the allow-list and the 8,000-char cutoff as D3 left them; the repaint-wipe and the settings-load vs agent-pick race are named as D4/D3 carries, not fixed.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Follow audit/MSG_PROTOCOL.md v1.1 (sha256 14cb66fe, section 5, required since 12:05 PM ET Oct 26). Start it with the header `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=C6 builder | to=Lingxi | unit=C6 | ref=<head sha8> | seq=<lane>-<n> | prev=<seq or none>`, taking the time from `date`, and end it with the footer line `[/LASSE] seq=<same seq> | asks=<one action or none>`; a message without a matching footer is void. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (%s);' % BASE)
w('- your environment (`python3 --version`, `node --version`, `pip freeze`, and what you installed) and the baseline summary lines measured at the base before any edit;')
w('- every changed file with its path, sha256 of the raw bytes, and git blob (PNGs and .b64 files included);')
w('- for each hooked file, its unified diff with added and removed line counts;')
w('- the verbatim output of `node --test "tests/v2/c6_*.test.mjs"`, `node --test "tests/v2/*.test.mjs"` and `node tests/run-tests.cjs`, and the pytest summary lines for `python3 -m pytest impl/backend` and `python3 -m pytest impl/handoff` (run from `mvp/meta-ai-v0/`), with `LASSE_FLAGS` shown;')
w('- each brief behavior test by name with its result, the toy (500 shows the error card with Retry: PASS; a blank screen: FAIL, shown on a mutant you never commit), and the 8 kinds each with its text and action;')
w('- the manifest sha256, the SHA256SUMS of the screens, and how each (screen, state) was produced;')
w('- how you handled each open question, and any hook site you left alone;')
w('- agent-minutes used against the 45-minute budget, in the form "about N of 45 agent-min", and your model.')
w('')
w('---')
w('')
txt = '\n'.join(o) + '\n' + rd('C6.md')
open(OUT, 'w', encoding='utf-8').write(txt)
print('wrote', OUT, 'stamp', STAMP, 'frozen_for_gate=%s' % FROZEN, 'base', BASE)
