#!/usr/bin/env python3
"""Build the wave-3 launch prompts (D1 slot 2, C4 slot 3) from the gate-passed B2 prompt header (35fda24e,
GATE-PASS receipts line 295), spec/briefs/<UNIT>.md and every audit/phase1 RULINGS file, all fetched from
bon3head/lasse main 375c27fd and git-blob verified against main's tree. Ruling items are quoted verbatim; the
quote list per unit must equal what TERMS greps. Generalizes v2-b2/tools/build_b2_prompt.py.
D2 (wave 3b, slot 2 after D1 merged) is built the same way from main b3ea11cf (WAVE3_D2_INPUTS, which adds RULINGS_4)
and embeds the sha256 of OUT/D2_handoff.json, so run gen_wave3_handoff.py for D2 first.
Deterministic: no clock, no network, no randomness. Usage: build_prompts.py"""
import hashlib, json, os, re
SRC = os.environ.get('WAVE3_INPUTS', '/workspace/v2-wave3-src'); OUT = os.environ.get('WAVE3_OUT', '/workspace/v2-wave3')
BLIND_FILE = os.environ.get('WAVE3_BLIND', '/workspace/v2-b2-src2/blind_patterns.txt')  # read as a filter only
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
rd = lambda f: open(os.path.join(SRC, f), 'rb').read()
MAIN = '375c27fdb9ac7524867982efd0dc1ff7d4c41534'
tree = json.loads(rd('tree.json')); assert tree['sha'] == MAIN and not tree.get('truncated')
tm = {e['path']: e['sha'] for e in tree['tree'] if e['type'] == 'blob'}
IMPL = 'mvp/meta-ai-v0/impl/'

tpl = open('/workspace/v2-b2/B2_LAUNCH_PROMPT.md', 'rb').read()
assert sha(tpl).startswith('35fda24e') and blob(tpl) == tm['audit/phase2/b2/B2_LAUNCH_PROMPT.md']
HDR = tpl.decode().split('\n\nDependencies: ', 1)[0]
KEEP = "Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root."
assert KEEP in HDR

# Every RULINGS file on main under audit/phase1 (a newer one makes this fail until it is added here).
RFILES = [('audit/phase1/U0_GATE_RULINGS.md', '30000a3b'), ('audit/phase1/U0_GATE_RULINGS_2.md', 'af71deb6'),
          ('audit/phase1/U0_GATE_RULINGS_3.md', '3960ac3f')]
assert sorted(p for p in tm if p.startswith('audit/phase1/') and 'RULINGS' in p) == [p for p, _ in RFILES]

def items(text):
    out, cur = {}, None
    for ln in text.split('\n'):
        m = re.match(r'^(\d+)\. ', ln)
        if m: cur = int(m.group(1)); out[cur] = [ln]
        elif cur is not None and ln.startswith('   - '): out[cur].append(ln)
        elif cur is not None and ln.strip() == '': cur = None
        elif cur is not None: raise SystemExit('unexpected line in item: %r' % ln)
    return {k: '\n'.join(v) for k, v in out.items()}

RUL = []
for p, pre in RFILES:
    b = rd(os.path.basename(p)); assert blob(b) == tm[p], p
    h = sha(b); assert h.startswith(pre), (p, h)
    RUL.append((p, h, items(b.decode()), b.decode()))

# B2 (PR #30, running, slot 1): files from the PR's file list, fetched read-only via the connector.
B2_FILES = ['impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'audit/data/B2/',
            'impl/recommender/embeddings.py', 'impl/recommender/tests/test_embeddings.py',
            'impl/recommender/requirements-v2.txt', 'audit/data/B1/', '`mvp/meta-ai-v0/pyproject.toml`']
A1_FILES = ("`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, "
            "`impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, "
            "`impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`")
SETMETA = ('Store.set_meta(paper_id, key, value_json: str); write canonical_json(v).decode("utf-8"); parse with json.loads; '
           'canonical JSON = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()')
CARRY_A1 = ("## Carry-forward from A1 review\n\n"
 "You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:\n\n"
 "- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.\n"
 "- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.\n"
 "- A1's files carry unused imports.\n"
 "- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode(\"utf-8\") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.\n\n"
 "The rule in one line (RULINGS_3 item 1): " + SETMETA + ".\n\n"
 "Don't edit A1's files (" + A1_FILES + ") unless your brief lists them. Your job is to note any of these that block you in your RESULT.\n")
PENDING = ("## Open carry-forwards that are not yours\n\n"
 "Verdict's A2b CONFIRM (receipts line 299) and B1 review left log-only items in files outside your brief: "
 "`impl/poller/openalex.py` (alias `rate_limits.BudgetExhausted`/`RequestBudget`), `impl/poller/links.py` "
 "(the `GITHUB_AUTH_CORE_PER_HOUR`/`GITHUB_UNAUTH_CORE_PER_HOUR` imports) and `impl/recommender/tests/test_embeddings.py` "
 "(`pytest.importorskip(\"torch\")`). Don't fix them and don't touch those files; they stay pending with Plan Auditor.\n")

st = rd('store.py').decode(); fl = rd('flags.py').decode(); lg = rd('license_gate.py').decode(); api = rd('api_v2.py').decode()
for f, p in (('store.py', 'backend/store/store.py'), ('flags.py', 'backend/store/flags.py'),
             ('license_gate.py', 'license_gate/license_gate.py'), ('api_v2.py', 'backend/api_v2.py'),
             ('links.py', 'poller/links.py'), ('openalex.py', 'poller/openalex.py'), ('rate_limits.py', 'poller/rate_limits.py')):
    assert blob(rd(f)) == tm[IMPL + p], p
assert 'def set_meta(self, paper_id: str, key: str, value_json: str) -> None:' in st and 'def get_meta(' in st
assert '"repo": ("repos", "rowid")' in st and '"handoff_package": ("handoff_packages", "rowid")' in st and 'def list(self, kind: str, **equals: Any)' in st
FLAGS = re.search(r'FLAG_NAMES = (\(.*\))', fl).group(1); assert '"handoff"' in FLAGS and '"ui_v2"' in FLAGS
for n in ('resolve_state', 'get_license_chip', 'render_clean_room_notice', 'summarize_for_card'): assert ('\ndef %s(' % n) in lg
assert '    "api_detail",\n' in api and 'except ImportError:\n            continue' in api and '_fault' in api
SCH = {k: (tm['spec/schemas/%s.schema.json' % k], sha(rd('%s.schema.json' % k))) for k in ('handoff_package', 'paper', 'repo')}
for f in ('handoff_package.schema.json', 'paper.schema.json', 'repo.schema.json'): assert blob(rd(f)) == tm['spec/schemas/' + f]
assert SCH['handoff_package'][1].startswith('751446a4') and SCH['paper'][1].startswith('6f71b048') and SCH['repo'][1].startswith('676ab318')
assert IMPL + 'swipe-ui/src/app.js' in tm and not any(p.startswith((IMPL + 'swipe-ui/src/detail/', IMPL + 'handoff/')) for p in tm)
RENDER_SIG = lg.split('\ndef render_clean_room_notice(', 1)[1].split(') -> str:', 1)[0]
RENDER_SIG = 'render_clean_room_notice(' + ' '.join(RENDER_SIG.split()).rstrip(',') + ') -> str'

D1_FILES = ['impl/handoff/__init__.py', 'impl/handoff/package.py', 'impl/handoff/schema.json', 'impl/handoff/requirements.txt',
            'impl/handoff/tests/test_package.py', 'impl/handoff/tests/fixtures/d1/*', 'audit/data/D1/']
C4_FILES = ['impl/swipe-ui/src/detail/*', 'impl/swipe-ui/tests/v2/c4_*.test.mjs', 'impl/backend/api_detail.py',
            'impl/backend/tests/test_api_detail.py', 'audit/data/C4/']
fmt = lambda fs: ', '.join(f if f.startswith('`') else '`%s`' % f for f in fs)

D1_EXTRA = """## Interfaces on main at 375c27fd

- Schema: `spec/schemas/handoff_package.schema.json` is git blob {hb}, sha256 {hs}. Copy it byte-identical to `impl/handoff/schema.json` and assert that sha256 in a test. Paper schema `spec/schemas/paper.schema.json` sha256 {ps}; Repo schema `spec/schemas/repo.schema.json` sha256 {rs}.
- Flag: `handoff` is already in `FLAG_NAMES` in `impl/backend/store/flags.py` ({flags}). `enabled(name)` raises ValueError on an unknown name. Gate D1 on `enabled("handoff")`; don't edit flags.py.
- License gate: `impl/license_gate` exports `{render}`.
- A2b repo links reach you as Repo records in the A1 Store (`Store.list("repo", **equals)` / `Store.get("repo", key)`). Read them; never import from or edit `impl/poller/`.
- The A1 Store already has a `handoff_package` kind; `Store.put("handoff_package", pkg)` validates against schema 751446a4. Don't add a table or migration.
- `package_sha256` is yours. RULINGS_2 item 3 (quoted above) binds D3's download to it: the downloaded `.json` must hash to the stored `package_sha256`, so compute it exactly as your brief says, over canonical JSON of the package without `package_sha256`.

## Acceptance papers

Your brief's bar 5 runs on 3 papers that Research Arbiter picks and sends you at LAUNCH in a VERIFIED message. This prompt names none of them on purpose. Don't pick papers yourself and don't read any file to find candidates. Build and self-test on the fixtures you write under `impl/handoff/tests/fixtures/d1/`. If you reach the acceptance step and have no VERIFIED pick, post STALL and stop.
""".format(hb=SCH['handoff_package'][0][:8], hs=SCH['handoff_package'][1], ps=SCH['paper'][1], rs=SCH['repo'][1], flags=FLAGS, render=RENDER_SIG)

C1B = rd('C1.md'); assert blob(C1B) == tm['spec/briefs/C1.md'] == '6c421148e14eeda9fb1bf9480b8a7f2061445738'
C1L = C1B.decode().split('\n'); assert C1L[4].startswith('- **Router contract') and 'mount(rootEl, ctx)' in C1L[4]
assert C1L[11] == '  | `#/detail/<id>` | `./detail/index.js` | C4 |'
C4_EXTRA = """## Interfaces on main at 375c27fd

- Routes: `impl/backend/api_v2.py` already lists `"api_detail"` in `MODULES`. `_load_routes` imports `impl.backend.api_detail` and reads `ROUTES`, a sequence of `(method, path_regex, handler)` tuples; each handler gets one `req` dict (`method`, `path`, `match`, `query`, `body`, `store`, `loaded_modules`) and returns `(status, payload)`. Because an ImportError is skipped silently, test `import impl.backend.api_detail` directly as well as through the registry. Don't edit api_v2.py.
- Error and empty screens: with `LASSE_QA=1`, api_v2 serves `?_fault=500` (500) and `?_fault=empty` (an empty in-memory Store). Use them for the error and empty shots.
- Flag: your brief says new behavior sits behind a default-off flag but names none. `FLAG_NAMES` in `impl/backend/store/flags.py` is {flags}, and `enabled()` raises ValueError on any other name, so you can't add one. Plan Auditor granted (b) at GATE-REVISE: use `ui_v2`, and name it in RESULT.
- License gate: `resolve_state`, `get_license_chip`, `render_clean_room_notice`, `summarize_for_card` from `impl/license_gate`. Repo schema `spec/schemas/repo.schema.json` sha256 {rs}; Paper schema sha256 {ps}.
- Router: C1's router is not on main. Don't edit `impl/swipe-ui/src/app.js`, `impl/swipe-ui/src/index.js` or any other existing `impl/swipe-ui/src/` file. Put the screen in `impl/swipe-ui/src/detail/index.js` (C1 will import it for `#/detail/<id>`) and test it directly. Render "Generate handoff" as a link to `#/handoff/<paper_id>`; nothing serves that route yet. Plan Auditor granted (c) at GATE-REVISE: C4 depends on A2b only, and an untargeted `#/handoff` link is fine.
- Router contract: `spec/briefs/C1.md` (git blob {c1b}, sha256 {c1s}) line 5 and its `#/detail/<id>` row (line 12), verbatim:

  ```text
{c1l5}
{c1l12}
  ```

  detail/index.js must export mount(rootEl, ctx) with ctx = {{api2, userId, navigate(hash), flags}}; a test imports it and calls mount on a stub root.
- Capture with a standalone page and script inside your write list: swipe-ui/src/detail/harness.html (mounts detail/index.js with api2 pointing at api_v2 under LASSE_QA=1) and audit/data/C4/capture.mjs (headless Chrome over CDP, the same pattern as qa/u5-baseline-capture.mjs, read-only). Write manifest entries in C1's documented shape {{screen: "detail", state, viewport, file, sha256}}. Don't write anything under qa/.
- Write list: Plan Auditor's GATE-REVISE adds `impl/swipe-ui/src/detail/harness.html` and `audit/data/C4/capture.mjs` to your write list. They sit inside `impl/swipe-ui/src/detail/*` and `audit/data/C4/`, which D1 already treats as off-limits.
- Screens: RULINGS item 5 (quoted above) lets Verdict use the frozen U5 baseline shots as Phase C "before" references. Don't edit anything under `audit/data/U5/`.
""".format(flags=FLAGS, rs=SCH['repo'][1], ps=SCH['paper'][1], c1b=blob(C1B), c1s=sha(C1B), c1l5=C1L[4], c1l12=C1L[11])

UNITS = [
 dict(unit='D1', slot=2, branch='cursor/v2-d1-handoff-package', files=D1_FILES, deps='A1, A2b, V0',
      deps_text=('the brief depends on A1, A2b and V0. All three are on main at 375c27fd: A1 from PR #26 (head 7d880a29, merge 2e2b0e0c), '
                 'A2b from PR #29 (head 51eb5eac, merge 450aca09), and V0 as the VERIFIED `audit/data/V0/sources.json` 1c385c96 (receipts line 229). '
                 'D1 needs nothing from B1, B2 or A2a.'),
      quote={0: [2, 4], 1: [2, 3], 2: [1, 2, 3]},
      terms=r'\bD1\b|\bA1\b|\bA2b\b|\bV0\b|Store|set_meta|get_meta|handoff_package|751446a4|package_sha256|HandoffPackage|license_gate|render_clean_room_notice|427d8373|launch prompt',
      extra=D1_EXTRA),
 dict(unit='C4', slot=3, branch='cursor/v2-c4-paper-detail', files=C4_FILES, deps='A2b (and A1 through it)',
      deps_text=('the brief depends on A2b and, through it, A1. Both are on main at 375c27fd: A2b from PR #29 (head 51eb5eac, merge 450aca09) '
                 'and A1 from PR #26 (head 7d880a29, merge 2e2b0e0c). C1\'s router is not on main; the brief says to build and test against the module directly until it lands. '
                 'C4 needs nothing from B1, B2 or A2a.'),
      quote={0: [5], 1: [2], 2: [1, 2, 3]},
      terms=r'\bC4\b|\bA1\b|\bA2b\b|Store|set_meta|get_meta|api_v2|license_gate|resolve_state|get_license_chip|render_clean_room_notice|summarize_for_card|676ab318|\bC1\b|router|Phase C|launch prompt',
      extra=C4_EXTRA),
]
BY = {u['unit']: u for u in UNITS}
assert 'impl/swipe-ui/src/detail/*' in C4_FILES and 'audit/data/C4/' in C4_FILES
assert len(UNITS) <= 4 and [u['slot'] for u in UNITS] == list(range(2, 2 + len(UNITS)))
allf = [f for u in UNITS for f in u['files']] + B2_FILES
assert len(allf) == len(set(allf))

pats = open(BLIND_FILE).read().split()
BLIND = re.compile('|'.join([r'\b%s\b' % re.escape(p) for p in pats]), re.I)

results = []
for u in UNITS:
    U = u['unit']; bp = 'spec/briefs/%s.md' % U
    brief = rd(U + '.md'); assert blob(brief) == tm[bp], bp
    bh = sha(brief); bt = brief.decode()
    budget = int(re.search(r'\*\*Budget:\*\* (\d+) agent-min', bt).group(1)); assert budget == 60
    tier = re.search(r'\*\*Tier:\*\* (.+)', bt).group(1); assert tier == 'B (Sonnet 5.5).'
    assert re.search(r'\*\*Depends on:\*\* %s' % re.escape(u['deps']), bt)
    T = re.compile(u['terms'])
    for i, (p, fh, its, _) in enumerate(RUL):
        hit = sorted(n for n, t in its.items() if T.search(t))
        assert hit == u['quote'][i], (U, p, hit, u['quote'][i])   # grep and the quote list must agree
    others = [x for x in UNITS if x is not u]
    others_txt = ''.join(' %s (slot %d of 5, branch `%s`) runs in parallel: never touch its files (%s).' % (
        x['unit'], x['slot'], x['branch'], fmt(x['files'])) for x in others)
    slotline = 'you are slot %d of 5; B2 (PR #30) holds slot 1%s.' % (u['slot'], ''.join(
        ' and %s holds slot %d' % (x['unit'], x['slot']) for x in others))
    h = HDR
    for old, new in (('# Lassë V2 unit B2 launch prompt', '# Lassë V2 unit %s launch prompt' % U),
                     ('Start from main at 2c451d4e (2c451d4ee96812316f65d5819ec4fa29b63a82b1).', 'Start from main at 375c27fd (%s).' % MAIN),
                     ('`cursor/v2-b2-rec-v3-ranker`', '`%s`' % u['branch']),
                     ('(spec/briefs/B2.md, sha256 d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a,', '(%s, sha256 %s,' % (bp, bh)),
                     ('you are slot 2 of 5; the A2b redo holds slot 1.', slotline),
                     ("or touch any file outside the brief's list and the B1 carry-forward allowance below.", "or touch any file outside the brief's list."),
                     ('against the 90-minute budget', 'against the %d-minute budget' % budget)):
        assert old in h, (U, old); h = h.replace(old, new)
    for old in ('B2 launch', '2c451d4e', 'cursor/v2-b2', 'B2.md', 'd33becc6', 'A2b redo', '90-minute', 'carry-forward allowance'):
        assert old not in h, (U, old)
    assert KEEP in h
    h += ('\n\nTier and budget: Tier %s, %d agent-min (PLAN_V2_TRACK 8f1e711e and the brief). The unit is killed at 3 FAILs or %d agent-min (2x budget).'
          % (tier.rstrip('.'), budget, 2 * budget))
    h += ('\n\nDependencies: ' + u['deps_text'] +
          ' B2 (PR #30) is running: never touch its files (%s).' % fmt(B2_FILES) + others_txt +
          '\n')
    sec = ['## Binding rulings', '',
           'These RULINGS files on main bind you. Each item below that names you or an interface you own or call is quoted verbatim. Each file\'s sha256 was verified against main 375c27fd.', '']
    for p, fh, _, _ in RUL: sec.append('- `%s` sha256 %s (git blob %s)' % (p, fh, tm[p]))
    sec.append('')
    for i, (p, fh, its, _) in enumerate(RUL):
        sec += ['### `%s` (%s), items %s' % (p, fh[:8], ', '.join(map(str, u['quote'][i]))), '', '```text']
        for n in u['quote'][i]: sec.append(its[n])
        sec += ['```', '']
    body = h.rstrip('\n') + '\n\n' + '\n'.join(sec) + '\n' + CARRY_A1 + '\n' + u['extra'] + '\n' + PENDING + '\n---\n\n'
    out = body.encode() + brief
    txt = out.decode()
    for i, (p, fh, its, rt) in enumerate(RUL):
        assert fh in txt
        for n in u['quote'][i]: assert its[n] in txt and its[n] in rt
    for must in (KEEP, 'slot %d of 5' % u['slot'], MAIN, 'STALL', 'must not spawn any agents', '`audit/receipts.log`',
                 'write main', SETMETA, 'Tier B (Sonnet 5.5), 60 agent-min', 'rec_v3.py', 'test_rec_v3.py', 'audit/data/B2/', bh):
        assert must in txt, (U, must)
    for x in others:
        for f in x['files']: assert f in txt, (U, f)
    assert not BLIND.search(txt), U + ': blind pattern in prompt'
    open(os.path.join(OUT, '%s_LAUNCH_PROMPT.md' % U), 'wb').write(out)
    open(os.path.join(OUT, 'briefs', U + '.md'), 'wb').write(brief)
    results.append((U, sha(out), bh, tier, budget, u['quote']))
for p, fh, _, t in RUL: open(os.path.join(OUT, 'rulings', os.path.basename(p)), 'wb').write(t.encode())
for U, ph, bh, tier, budget, q in results:
    print(U, 'prompt', ph, 'brief', bh, 'tier', tier, 'budget', budget, 'quote', json.dumps(q, sort_keys=True))

# ---- D2 (wave 3b): main b3ea11cf, after D1 merged (PR #31 head e9628a03 -> merge f1fef5d7). D1 and C4 above are unchanged. ----
SRC2 = os.environ.get('WAVE3_D2_INPUTS', '/workspace/v2-wave3-src-d2')
rd2 = lambda f: open(os.path.join(SRC2, f), 'rb').read()
MAIN2 = 'b3ea11cf52149fc58983cbee9b39e49b775b547a'
tree2 = json.loads(rd2('tree.json')); assert tree2['sha'] == MAIN2 and not tree2.get('truncated')
tm2 = {e['path']: e['sha'] for e in tree2['tree'] if e['type'] == 'blob'}
assert tpl.decode().count(HDR) == 1 and blob(tpl) == tm2['audit/phase2/b2/B2_LAUNCH_PROMPT.md']
RFILES2 = RFILES + [('audit/phase1/U0_GATE_RULINGS_4.md', '7cf4bbc5')]
assert sorted(p for p in tm2 if p.startswith('audit/phase1/') and 'RULINGS' in p) == [p for p, _ in RFILES2]
RUL2 = []
for p, pre in RFILES2:
    b = rd2(os.path.basename(p)); assert blob(b) == tm2[p], p
    h = sha(b); assert h.startswith(pre), (p, h)
    RUL2.append((p, h, items(b.decode()), b.decode()))
for f, p in (('store.py', 'backend/store/store.py'), ('flags.py', 'backend/store/flags.py'), ('package.py', 'handoff/package.py'),
             ('handoff_init.py', 'handoff/__init__.py'), ('handoff_package.schema.json', 'handoff/schema.json')):
    assert blob(rd2(f)) == tm2[IMPL + p], p
assert rd2('flags.py').decode() == fl and blob(rd2('handoff_package.schema.json')) == tm2['spec/schemas/handoff_package.schema.json']
PKG = rd2('package.py').decode(); INI = rd2('handoff_init.py').decode()
sig = lambda name: 'def ' + name + '(' + ' '.join(PKG.split('\ndef %s(' % name, 1)[1].split(':\n', 1)[0].split()).replace('( ', '(').replace(', )', ')')
BUILD_SIG, GEN_SIG = sig('build_package'), sig('generate_package')
assert BUILD_SIG.startswith('def build_package(paper: Mapping[str, Any], repos:') and GEN_SIG.startswith('def generate_package(store: Any, paper_id: str,')
assert 'if not enabled("handoff"):' in PKG and 'store.put("handoff_package", package)' in PKG
assert 'def package_hash(package: Mapping[str, Any]) -> str:\n    body = {k: v for k, v in package.items() if k != "package_sha256"}' in PKG
EXPORTS = re.search(r'__all__ = \[(.*?)\]', INI, re.S).group(1); EXPORTS = sorted(re.findall(r'"(\w+)"', EXPORTS))
assert EXPORTS == ['build_package', 'canonical_json', 'fetch_pdf', 'fetch_repo_files', 'generate_package', 'norm'], EXPORTS
assert not any(p.startswith(IMPL + 'handoff/' + x) for p in tm2 for x in ('detect.py', 'render.py', 'templates/', 'tests/fixtures/repos/'))
assert not any('settings' in p for p in tm2)
SPEC2 = rd2('SPEC_V2.md').decode().split('\n'); assert 'default_agent: "generic"' in SPEC2[229] and blob(rd2('SPEC_V2.md')) == tm2['spec/SPEC_V2.md']
D3B = rd2('D3.md'); assert blob(D3B) == tm2['spec/briefs/D3.md'] and 'D2 `detect`, `render`; A1 `Store`, `api_v2`, flag `handoff`; C5 `settings.default_agent`' in D3B.decode()
D1PK = open(os.environ.get('WAVE3_D1_PACKET', '/workspace/d1-handoff/official/D1_handoff.json'), 'rb').read()
assert sha(D1PK) == '1101ed1068f61372caca40abf2aa040086691daadebdfcd2cc9ae9406e3187fc' and blob(D1PK) == tm2['audit/data/D1_handoff.json']
HO = open(os.path.join(OUT, 'D2_handoff.json'), 'rb').read(); HOJ = json.loads(HO)
CARRY_D1 = ("D1's extractor (impl/handoff/package.py) was tuned on the same 3 acceptance PDFs it was evaluated on. It is an existence check "
            "only; its precision and recall on unseen papers are unmeasured. Do not treat it as validated, do not cite D1's bar-5 result as "
            "accuracy evidence, and if D2 depends on extraction quality, measure it on papers other than 2610.06679v1, 2610.13118v1 and "
            "2610.05879v1 and report the numbers.")
BLIND_RULE = ("Don't pass NOMINATIONS.md, /workspace/hp-reseal/raw/, Research Arbiter's message, or any nominee id or title to a builder, "
              "persona, or judge. Don't add any nominee to the pool or the fixtures.")
NEVER = "Never read or reference those sources yourself."
D2_FILES = ['impl/handoff/detect.py', 'impl/handoff/render.py', 'impl/handoff/templates/*', 'impl/handoff/tests/test_detect.py',
            'impl/handoff/tests/test_render.py', 'impl/handoff/tests/fixtures/repos/*', 'audit/data/D2/']
u = dict(unit='D2', slot=2, branch='cursor/v2-d2-env-adapter', files=D2_FILES, deps='D1',
         quote={0: [], 1: [2, 3], 2: [1, 2, 3], 3: []},
         terms=r'\bD2\b|\bD1\b|\bA1\b|package\.py|schema\.json|generate_package|build_package|canonical_json|Store|set_meta|get_meta|handoff_package|HandoffPackage|751446a4|package_sha256|detect|render|templates|default_agent|settings|launch prompt|handoff|\bD3\b|\bC5\b')
assert HOJ['unit'] == 'D2' and HOJ['base_sha'] == MAIN2 and HOJ['branch'] == u['branch'] and HOJ['write_list'] == D2_FILES
assert HOJ['rulings_items_quoted'] == {p: u['quote'][i] for i, (p, _) in enumerate(RFILES2)}
U = 'D2'; bp = 'spec/briefs/D2.md'
brief = rd2('D2.md'); assert blob(brief) == tm2[bp]; bh = sha(brief); bt = brief.decode(); assert HOJ['brief_sha256'] == bh
budget = int(re.search(r'\*\*Budget:\*\* (\d+) agent-min', bt).group(1)); assert budget == 60
tier = re.search(r'\*\*Tier:\*\* (.+)', bt).group(1); assert tier == 'A (Opus 5.5 or GPT-5.6 Sol, high effort).'
assert re.search(r'\*\*Depends on:\*\* D1\.', bt)
assert '`' + '`, `'.join(D2_FILES[:6]) + '` (at least 6 fixture trees' in bt and '2 with no test runner), `audit/data/D2/`.' in bt
T = re.compile(u['terms'])
for i, (p, fh, its, _) in enumerate(RUL2):
    hit = sorted(n for n, t in its.items() if T.search(t)); assert hit == u['quote'][i], (U, p, hit, u['quote'][i])
C4U = BY['C4']
PRE_OLD = "Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it doesn't."
PRE_NEW = ("Before you start, check three hashes and stop with a STALL note in the PR if any of them differs: this prompt file must hash to the "
           "`prompt=` sha256 in your LAUNCH message; the inbound handoff packet `D2_handoff.json` that comes with the LAUNCH must hash to %s "
           "(generated_at %s); and the brief file on main must hash to the brief sha256 above." % (sha(HO), HOJ['generated_at']))
h = HDR
for old, new in (('# Lassë V2 unit B2 launch prompt', '# Lassë V2 unit D2 launch prompt'),
                 ('Start from main at 2c451d4e (2c451d4ee96812316f65d5819ec4fa29b63a82b1).', 'Start from main at b3ea11cf (%s).' % MAIN2),
                 ('`cursor/v2-b2-rec-v3-ranker`', '`%s`' % u['branch']),
                 ('(spec/briefs/B2.md, sha256 d33becc682808692ebb749a88d6b42736eba94e9b72b35ef0ce1603548089e6a,', '(%s, sha256 %s,' % (bp, bh)),
                 (PRE_OLD, PRE_NEW),
                 ('you are slot 2 of 5; the A2b redo holds slot 1.', 'you are slot 2 of 5; B2 (PR #30) holds slot 1 and C4 holds slot 3.'),
                 ("or touch any file outside the brief's list and the B1 carry-forward allowance below.", "or touch any file outside the brief's list."),
                 ('against the 90-minute budget', 'against the %d-minute budget' % budget)):
    assert h.count(old) == 1, (U, old); h = h.replace(old, new)
for old in ('B2 launch', '2c451d4e', 'cursor/v2-b2', 'B2.md', 'd33becc6', 'A2b redo', '90-minute', 'carry-forward allowance', '375c27fd'):
    assert old not in h, (U, old)
h += ('\n\nTier and budget: Tier %s, %d agent-min (PLAN_V2_TRACK 8f1e711e and the brief). Run as claude-opus-5-5 at high effort. '
      'The unit is killed at 3 FAILs or %d agent-min (2x budget).' % (tier.rstrip('.'), budget, 2 * budget))
h += ('\n\nDependencies: the brief depends on D1 only. D1 is merged: PR #31 (head e9628a03) went into main at f1fef5d7 (Verdict CONFIRM, receipts line 328), '
      'and main b3ea11cf adds only receipts after that merge. D1 has closed, so its files are read-only to you: import from `impl.handoff`, never edit '
      + fmt(D1_FILES) + '. D1\'s outbound packet `audit/data/D1_handoff.json` on main is sha256 %s (git blob %s). D2 needs nothing from B1, B2, C4 or A2a.'
      % (sha(D1PK), tm2['audit/data/D1_handoff.json']) +
      ' B2 (PR #30) is running: never touch its files (%s).' % fmt(B2_FILES) +
      ' C4 (slot 3 of 5, branch `%s`) is cleared to run in parallel: never touch its files (%s).\n' % (C4U['branch'], fmt(C4U['files'])))
sec = ['## Binding rulings', '',
       'These RULINGS files on main bind you. Each item below that names you or an interface you own or call is quoted verbatim. Each file\'s sha256 was verified against main b3ea11cf.', '']
for p, fh, _, _ in RUL2: sec.append('- `%s` sha256 %s (git blob %s)' % (p, fh, tm2[p]))
sec.append('')
for i, (p, fh, its, _) in enumerate(RUL2):
    if not u['quote'][i]:
        sec += ['### `%s` (%s): no items' % (p, fh[:8]), '', 'No item in this file names D2 or an interface D2 owns or calls.', '']; continue
    sec += ['### `%s` (%s), items %s' % (p, fh[:8], ', '.join(map(str, u['quote'][i]))), '', '```text']
    for n in u['quote'][i]: sec.append(its[n])
    sec += ['```', '']
CA = 'You call the A1 Store (`impl/backend/store`), merged'; assert CARRY_A1.count(CA) == 1
CARRY_A1_D2 = CARRY_A1.replace(CA, 'You may read or write the A1 Store (`impl/backend/store`), merged')
D2_CARRY = ("## Carry-forward from D1 review\n\n"
 "Verdict's D1 CONFIRM (receipts line 328) carries this forward to you, verbatim:\n\n" + CARRY_D1 + "\n\n"
 "Your bars score detection and rendering, not extraction. Self-test on `build_package` output for your own fixtures. If any D2 result you report "
 "depends on extraction quality, report that dependence and the numbers measured on other papers.\n")
D2_EXTRA = """## Interfaces on main at b3ea11cf

- D1 package API: `impl/handoff/__init__.py` (git blob {ib}) exports {ex}. `{bs}` returns the HandoffPackage dict. `{gs}` is gated on `enabled("handoff")` and stores through `Store.put("handoff_package", package)`. Call these; don't change them.
- Schema: `impl/handoff/schema.json` (git blob {sb}) is byte-identical to `spec/schemas/handoff_package.schema.json` sha256 {hs}.
- `package_sha256`: D1's `package_hash()` computes it over canonical JSON of the package without `package_sha256`. RULINGS_2 item 3 (quoted above) binds D3's download to it. Copy it unchanged into the template header and into RenderedPrompt.package_sha256; never recompute it another way.
- Flag: your brief says new behavior sits behind a default-off flag but names none. `FLAG_NAMES` in `impl/backend/store/flags.py` is {flags}, and `enabled()` raises ValueError on any other name, so you can't add one. Use `handoff`, the flag D1 uses and D3's brief names. This choice is put to Plan Auditor at the launch gate; if the gate names another flag, follow the gate. Name the flag in RESULT, and don't edit flags.py.
- Agent choice: the brief's default comes from `settings.default_agent`, which C5 owns (SPEC_V2 line 230 sets `default_agent: "generic"`). C5 is not on main and there is no settings module. Take the agent as an explicit argument that defaults to `"generic"`. Don't create or import a settings module; D3 wires the setting in.
- D3 owns CLI and deep-link strings (your brief says so). D3's brief consumes your `detect` and `render`, so keep their signatures stable and document them in RESULT.

## Acceptance repos

Bar 3 runs on R >= 6 real repos that Verdict picks and labels. This prompt names none of them on purpose. Don't pick repos yourself, and don't read any file to find candidates. Build and self-test on the fixture trees you write under `impl/handoff/tests/fixtures/repos/`.

## Blindness

{blind} {never}

## Inbound handoff packet

`D2_handoff.json` (fleet-handoff/1.0, inbound, generated_at {ga}, sha256 {hh}) comes with your LAUNCH. It records base main b3ea11cf, the D1 merge f1fef5d7, D1's packet hash, the receipts lines this prompt relies on, the RULINGS file hashes, the files you must not touch, and the open findings. Check its sha256 first (see the top of this prompt), then read it. Its `prep_gaps` list says which choices above are still open for the gate.
""".format(ib=tm2[IMPL + 'handoff/__init__.py'][:8], ex=', '.join('`%s`' % e for e in EXPORTS), bs=BUILD_SIG[4:], gs=GEN_SIG[4:],
           sb=tm2[IMPL + 'handoff/schema.json'][:8], hs=SCH['handoff_package'][1], flags=FLAGS, blind=BLIND_RULE, never=NEVER,
           ga=HOJ['generated_at'], hh=sha(HO))
body = h.rstrip('\n') + '\n\n' + '\n'.join(sec) + '\n' + CARRY_A1_D2 + '\n' + D2_CARRY + '\n' + D2_EXTRA + '\n' + PENDING + '\n---\n\n'
out = body.encode() + brief; txt = out.decode()
for i, (p, fh, its, rt) in enumerate(RUL2):
    assert fh in txt
    for n in u['quote'][i]: assert its[n] in txt and its[n] in rt
for must in (KEEP, 'slot 2 of 5', 'Fleet cap: 5 concurrent agents', MAIN2, 'STALL', 'must not spawn any agents', '`audit/receipts.log`',
             'write main', SETMETA, 'Tier A (Opus 5.5 or GPT-5.6 Sol, high effort), 60 agent-min', 'claude-opus-5-5', 'e9628a03', 'f1fef5d7',
             sha(D1PK), sha(HO), HOJ['generated_at'], 'prompt=', bh, '`impl/handoff/package.py`'):
    assert must in txt, (U, must)
for f in B2_FILES + C4U['files'] + D1_FILES + D2_FILES: assert f in txt, (U, f)
assert txt.count(CARRY_D1) == 1 and txt.count(BLIND_RULE) == 1 and txt.count(NEVER) == 1
assert not BLIND.search(txt.replace(BLIND_RULE, '')), U + ': blind pattern in prompt outside the verbatim blind rule'
assert not BLIND.search(HO.decode()), U + ': blind pattern in handoff'
open(os.path.join(OUT, 'D2_LAUNCH_PROMPT.md'), 'wb').write(out)
open(os.path.join(OUT, 'briefs', 'D2.md'), 'wb').write(brief)
open(os.path.join(OUT, 'rulings', 'U0_GATE_RULINGS_4.md'), 'wb').write(RUL2[3][3].encode())
for p, fh, _, t in RUL2[:3]: assert t.encode() == open(os.path.join(OUT, 'rulings', os.path.basename(p)), 'rb').read()
print('D2', 'prompt', sha(out), 'brief', bh, 'tier', tier, 'budget', budget, 'quote', json.dumps(u['quote'], sort_keys=True), 'handoff', sha(HO))
