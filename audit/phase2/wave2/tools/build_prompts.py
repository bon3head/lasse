#!/usr/bin/env python3
"""Build A2a/A2b/B1 launch prompts from the gate-passed A1 template (617598c4), the briefs and
RULINGS files fetched from bon3head/lasse main 17a25fc6 (git-blob verified), quoting ruling items verbatim."""
import hashlib, os, re
OUT = '/workspace/v2-wave2'
sha = lambda b: hashlib.sha256(b).hexdigest()
tpl = open('/workspace/v2-a1/A1_LAUNCH_PROMPT.md', 'rb').read()
assert sha(tpl).startswith('617598c4')
a1_brief = open('/workspace/v2-a1/A1.md', 'rb').read()
hdr, rest = tpl.split(b'\n---\n', 1)
assert rest == b'\n' + a1_brief
hdr = hdr.decode() + '\n'          # header text, ends with "...your model.\n\n" minus final; normalized below
KEEP = "Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root."
assert KEEP in hdr

SPEC = {'A2a': '73a54a9ba1b84ed51921dccd4800586df85b84e5d39c3b43b977060412890133',
        'A2b': '42b6ab6dea7ef5c10efac52c151285d1faaaafde222d1bc291bda23a3e9f2426',
        'B1':  '78a9b8cda821bbe68da97915243a0b2c1b7b6383bc14f536c4c7b796aabf3645'}
UNITS = {'A2a': dict(slug='ingest-arxiv-hf', slot=2), 'A2b': dict(slug='repo-links', slot=3),
         'B1': dict(slug='embedding-cache', slot=4)}
RFILES = [('audit/phase1/U0_GATE_RULINGS.md', '30000a3b'), ('audit/phase1/U0_GATE_RULINGS_2.md', 'af71deb6'),
          ('audit/phase1/U0_GATE_RULINGS_3.md', '3960ac3f')]
# items quoted per unit: (file index, item number)
QUOTE = {'A2a': {0: [5], 1: [2], 2: [1, 2, 3]},
         'A2b': {0: [5], 1: [2], 2: [1, 2, 3]},
         'B1':  {0: [2, 3, 4], 1: [1, 2], 2: [1, 2, 3]}}

def items(text):
    """Split a RULINGS file into numbered items; each item = its numbered line plus following sub-bullet lines."""
    out, cur = {}, None
    for ln in text.split('\n'):
        m = re.match(r'^(\d+)\. ', ln)
        if m: cur = int(m.group(1)); out[cur] = [ln]
        elif cur is not None and ln.startswith('   - '): out[cur].append(ln)
        elif cur is not None and ln.strip() == '': cur = None
        elif cur is not None: raise SystemExit('unexpected line in item: %r' % ln)
    return {k: '\n'.join(v) for k, v in out.items()}

rul = []
for p, pre in RFILES:
    b = open(os.path.join(OUT, 'rulings', os.path.basename(p)), 'rb').read()
    h = sha(b); assert h.startswith(pre), (p, h)
    its = items(b.decode()); rul.append((p, h, its, b.decode()))

A1_FILES = ("`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, "
            "`impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, "
            "`impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`")
CARRY = ("## Carry-forward from A1 review\n\n"
 "You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:\n\n"
 "- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.\n"
 "- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.\n"
 "- A1's files carry unused imports.\n\n"
 "Don't edit A1's files (" + A1_FILES + ") unless your brief lists them. Your job is to note any of these that block you in your RESULT.\n")

for u, cfg in UNITS.items():
    brief = open(os.path.join(OUT, 'briefs', u + '.md'), 'rb').read()
    bh = sha(brief); assert bh == SPEC[u], (u, bh)
    bt = brief.decode()
    budget = int(re.search(r'\*\*Budget:\*\* (\d+) agent-min', bt).group(1))
    h = hdr
    h = h.replace('# Lassë V2 unit A1 launch prompt', '# Lassë V2 unit %s launch prompt' % u)
    h = h.replace('Start from main at f75419d3.', 'Start from main at 17a25fc6.')
    h = h.replace('`cursor/v2-a1-store`', '`cursor/v2-%s-%s`' % (u.lower(), cfg['slug']))
    h = h.replace('(spec/briefs/A1.md, sha256 620582b06c4bba506f6b83dd871aabb161af4680a1ab37eb8e91fe9174eb89a2,',
                  '(spec/briefs/%s.md, sha256 %s,' % (u, bh))
    h = h.replace('you are 2 of 5.', 'you are %d of 5; 4 running (A2a, A2b, B1 in parallel plus the U5 redo).' % cfg['slot'])
    h = h.replace('from behavior tests 1–7', 'from every behavior test in your brief')
    h = h.replace('against the 45-minute budget', 'against the %d-minute budget' % budget)
    for old in ('A1 launch', 'f75419d3', 'cursor/v2-a1-store', 'A1.md', '620582b0', 'you are 2 of 5.'):
        assert old not in h, (u, old)
    sec = ['## Binding rulings', '',
           'These RULINGS files on main bind you. Each item below that names you or an interface you call is quoted verbatim.', '']
    for p, fh, _, _ in rul: sec.append('- `%s` sha256 %s' % (p, fh))
    sec.append('')
    for i, (p, fh, its, _) in enumerate(rul):
        nums = QUOTE[u].get(i, [])
        if not nums: continue
        sec += ['### `%s` (%s), items %s' % (p, fh[:8], ', '.join(map(str, nums))), '', '```text']
        for n in nums: sec.append(its[n])
        sec += ['```', '']
    body = h.rstrip('\n') + '\n\n' + '\n'.join(sec) + '\n' + CARRY + '\n---\n\n'
    out = body.encode() + brief
    for i, (p, fh, its, txt) in enumerate(rul):
        for n in QUOTE[u].get(i, []): assert its[n].encode() in out and its[n] in txt
    open(os.path.join(OUT, u + '_LAUNCH_PROMPT.md'), 'wb').write(out)
    print(u, sha(out), 'brief', bh, 'budget', budget)
