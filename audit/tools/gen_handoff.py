#!/usr/bin/env python3
"""Outbound fleet-handoff/1.0 packets (audit/phase1/PLAN.md line 65) for units U5, B1, A2a and A2b.

Usage:  python3 audit/tools/gen_handoff.py UNIT GENERATED_AT [OUT_DIR]
  UNIT          U5 | B1 | A2a | A2b
  GENERATED_AT  the real moment of generation, UTC Z form, from `date -u +%Y-%m-%dT%H:%M:%SZ`.
                It is only copied into the packet; the script never reads a clock, so a rerun
                with the same argument and the same inputs reproduces the same bytes.
  OUT_DIR       default /workspace/<unit lower>-handoff/ ; writes <UNIT>_handoff.json there.

Inputs (read-only; nothing else is read). INPUTS = $HANDOFF_INPUTS or /workspace/handoff-gen/inputs:
  main/receipts.log                 audit/receipts.log at main head (git-blob checked against main/maintree.json)
  main/maintree.json                GET git/trees/<main head>?recursive=1
  main/headcommit.json              GET commits/<main head>
  main/files/<repo path>            plan + brief bytes at main head (each git-blob checked)
  base_tree_17a25fc6.json           GET git/trees/17a25fc6?recursive=1 (v2 base)
  <UNIT>/pr.json, prcommits.json, headtree.json     GET pulls/N, pulls/N/commits, git/trees/<head>
  <UNIT>/prfiles.json, compare.json (v2 units)      GET pulls/N/files, compare/17a25fc6...<head>
  <UNIT>/head/<repo path>, <UNIT>/base/<repo path>  file bytes at PR head / at 17a25fc6 (each git-blob checked)
All git/PR inputs were fetched through the GitHub API (contents with the raw media type) and are
accepted only when sha1("blob <len>\\0"+bytes) equals the tree entry.

Per-unit settings (head, branch, agent, brief, prompt, file and line counts, minutes, sibling, receipt pick
pattern, expected values, redo) live in a data file, not in this script, so a redo changes only that file:
UNITS = $HANDOFF_UNITS or handoff_units.json next to this script (audit/tools/handoff_units.json). It must be
canonical JSON (sorted keys, no whitespace, UTF-8, no trailing newline); the script exits 2 when it is missing,
unparsable, not canonical, lacks the unit, or lacks a required key. Its path and sha256 go into every packet next
to generator_sha256. A unit with a "redo" entry also reads <UNIT>/redo/compare.json (compare/<from_head>...<head>),
<UNIT>/redo/fromtree.json (git/trees/<from_head>) and <UNIT>/redo/from/<repo path> (each git-blob checked).

REQUIRED leak guard, not a content source: $HANDOFF_BLIND_PATTERNS or /workspace/handoff-gen/blind_patterns.txt
(one case-insensitive substring per whitespace-separated token). The script exits 2 before reading any input
when that file is missing, unreadable or has no tokens, and exits 2 without writing when the packet matches.

Evidence rule: every claim (each open_findings[] entry, each discrepancies[] entry, each verified.* entry and
cross_check) carries backed_by[], a list of evidence references. Each reference names one check: its id, the
input path, the git-blob sha1 and sha256 of that input's bytes, the field or line it looked at, the check
kind, and the expected and actual values. The same entries are listed once in evidence[]. The script exits 3
without writing when any claim has no backing entry, cites an unknown id, or cites a check that did not pass,
or when any recorded check failed."""
import ast, fnmatch, hashlib, json, os, re, sys


def die(code, msg):
    print('gen_handoff: ERROR: ' + msg, file=sys.stderr)
    sys.exit(code)


if not __debug__:
    die(2, 'do not run with python -O: the input integrity checks are assert statements')
if len(sys.argv) not in (3, 4):
    die(2, 'usage: python3 audit/tools/gen_handoff.py UNIT GENERATED_AT [OUT_DIR]')
UNIT, GEN_AT = sys.argv[1], sys.argv[2]
if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', GEN_AT):
    die(2, 'GENERATED_AT must be UTC Z form, e.g. 2026-10-25T19:50:00Z')
IN = os.environ.get('HANDOFF_INPUTS', '/workspace/handoff-gen/inputs')
OUT = sys.argv[3] if len(sys.argv) > 3 else '/workspace/%s-handoff' % UNIT.lower()
GUARD = os.environ.get('HANDOFF_BLIND_PATTERNS', '/workspace/handoff-gen/blind_patterns.txt')
ROOT = 'mvp/meta-ai-v0/'
GEN_PATH = 'audit/tools/gen_handoff.py'


# ---------------- leak guard: required, loaded before any input is read; never skipped
def load_guard(path):
    if not os.path.isfile(path):
        die(2, 'leak guard list missing: %s does not exist (set $HANDOFF_BLIND_PATTERNS or restore the file). '
               'Refusing to generate a packet without the leak guard.' % path)
    try:
        toks = open(path, encoding='utf-8').read().split()
    except OSError as e:
        die(2, 'leak guard list unreadable: %s (%s). Refusing to generate a packet without the leak guard.' % (path, e.strerror))
    if not toks:
        die(2, 'leak guard list is empty: %s has no patterns. Refusing to generate a packet without the leak guard.' % path)
    return re.compile('|'.join(map(re.escape, toks)), re.I)


BLIND = load_guard(GUARD)

# ---------------- per-unit settings: data, not code (loaded after the leak guard, before any input)
UNITS_PATH = os.environ.get('HANDOFF_UNITS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'handoff_units.json')
UNITS_REF = UNITS_PATH if os.environ.get('HANDOFF_UNITS') else 'audit/tools/handoff_units.json'
REQ = {'v1': ('track', 'pr', 'head', 'branch', 'base', 'agent', 'brief', 'brief8', 'pick'),
       'v2': ('track', 'pr', 'head', 'branch', 'base', 'agent', 'brief', 'brief8', 'prompt8', 'n_files', 'adds_dels', 'minutes', 'pick')}
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def load_units(path):
    if not os.path.isfile(path):
        die(2, 'unit settings file missing: %s (set $HANDOFF_UNITS or restore audit/tools/handoff_units.json)' % path)
    try:
        b = open(path, 'rb').read(); u = json.loads(b)
    except (OSError, ValueError) as e:
        die(2, 'unit settings file unreadable or not JSON: %s (%s)' % (path, e))
    if not isinstance(u, dict) or b != canon(u):
        die(2, 'unit settings file is not canonical JSON (sorted keys, no whitespace, UTF-8, no trailing newline): %s' % path)
    for k, c in u.items():
        miss = [r for r in REQ.get(c.get('track') if isinstance(c, dict) else None, ('track',)) if r not in c] if isinstance(c, dict) else ['(not an object)']
        if miss or c.get('track') not in REQ:
            die(2, 'unit settings for %s in %s lack %s' % (k, path, ', '.join(miss) or 'a valid track (v1 or v2)'))
        for t in ('adds_dels', 'minutes'):
            if t in c: c[t] = tuple(c[t])
    return b, u


UNITS_BYTES, UNITS = load_units(UNITS_PATH)
if UNIT not in UNITS:
    die(2, 'UNIT must be one of %s (from %s)' % (', '.join(sorted(UNITS)), UNITS_PATH))
C = UNITS[UNIT]
BASE = C['base']

sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
rd = lambda *p: open(os.path.join(IN, *p), 'rb').read()
J = lambda *p: json.loads(rd(*p))
tree = lambda t: {e['path']: (e['sha'], e.get('size')) for e in t['tree'] if e['type'] == 'blob'}
subj = lambda c: c['commit']['message'].split('\n')[0]


def on_list(p, allowed):
    return any(p == a or (a.endswith('/') and p.startswith(a)) or ('*' in a and fnmatch.fnmatchcase(p, a)) for a in allowed)


# ---------------- evidence: every claim must cite at least one passing entry
EVID = {}
_META = {}
OPS = {
    'equals': lambda e, a: e == a,
    'startswith': lambda e, a: isinstance(a, str) and a.startswith(e),
    'not_startswith': lambda e, a: isinstance(a, str) and not a.startswith(e),
    'contains': lambda e, a: a == e,          # actual is the matched text, or None
    'regex': lambda e, a: a is not None,      # actual is the first match, or None
    'regex_absent': lambda e, a: a is None,
    'subset_of': lambda e, a: set(a) <= set(e),
    'not_subset_of': lambda e, a: not set(a) <= set(e),
    'disjoint_from': lambda e, a: not set(a) & set(e),
    'none_on_list': lambda e, a: bool(a) and not any(on_list(p, e) for p in a),
}
KIND = {'main/receipts.log': 'git blob, checked against main/maintree.json'}


def meta(src):
    if src not in _META:
        b = rd(src)
        kind = KIND.get(src) or ('git blob, checked against a tree input' if re.match(r'(main/files|[A-Za-z0-9]+/(head|base))/', src)
                                 else 'GitHub API response')
        _META[src] = {'input_path': src, 'input_blob_sha1': blob(b), 'input_sha256': sha(b), 'input_kind': kind}
    return _META[src]


def ev(eid, src, check, expected, actual=None, text=None, field=None):
    """Record one check against input `src` (path under INPUTS) and return its reference."""
    line = None
    if check == 'contains':
        i = text.find(expected); actual = text[i:i + len(expected)] if i >= 0 else None
        line = text.count('\n', 0, i) + 1 if i >= 0 else None
    elif check in ('regex', 'regex_absent'):
        m = re.search(expected, text, re.M); actual = m.group(0) if m else None
        line = text.count('\n', 0, m.start()) + 1 if m else None
    e = dict(meta(src), id=eid, check=check, expected=expected, actual=actual, field=field, ok=bool(OPS[check](expected, actual)))
    if line is not None: e['at_line_of_field'] = line
    e = json.loads(json.dumps(e, sort_keys=True))  # normalise tuples/sets the same way the packet does
    if eid in EVID and EVID[eid] != e:
        die(3, 'evidence id %s registered twice with different content' % eid)
    EVID[eid] = e
    return dict(e)


def body_ev(eid, phrase):
    return ev(eid, '%s/pr.json' % UNIT, 'contains', phrase, text=body, field='body')


UNIT_ = UNIT  # used in ids

# ---------------- main: receipts + tree
mt, mc = J('main', 'maintree.json'), J('main', 'headcommit.json')
MAIN = mt['sha']; assert mc['sha'] == MAIN and not mt.get('truncated')
M = tree(mt)
def main_file(p):
    b = rd('main', 'files', p); assert blob(b) == M[p][0], p; return b
rec = rd('main', 'receipts.log'); assert blob(rec) == M['audit/receipts.log'][0]
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
pick = [n for n, s in enumerate(lines, 1) if re.search(C['pick'], s)]
REC = 'main/receipts.log'

# ---------------- PR facts
pr, prc, ht = J(UNIT, 'pr.json'), J(UNIT, 'prcommits.json'), J(UNIT, 'headtree.json')
H = tree(ht); HEAD = ht['sha']; assert not ht.get('truncated')
assert HEAD == C['head'] == pr['head']['sha'] == prc[-1]['sha'] and pr['number'] == C['pr'] and pr['head']['ref'] == C['branch']
body = pr['body'] or ''
dates = [mc['commit']['committer']['date']] + [c['commit']['committer']['date'] for c in prc]
if GEN_AT < max(dates):
    die(2, 'GENERATED_AT %s precedes an input commit (%s)' % (GEN_AT, max(dates)))
def head_file(p, u=UNIT):
    b = rd(u, 'head', p); assert blob(b) == tree(J(u, 'headtree.json'))[p][0], p; return b
HP = lambda p, u=UNIT: '%s/head/%s' % (u, p)

findings, discrepancies, verified, CODE_IDS = [], [], {}, set()
DUPES, IMPORT_EXTRA = {}, []  # filled by unit sections; read by the Verdict carry-forward block
def sr(text, backed_by, **kw):
    findings.append({'kind': 'deviation', 'label': 'self-reported', 'text': text, 'source': 'PR #%d body (head %s)' % (C['pr'], HEAD[:8]),
                     'backed_by': backed_by, **kw})

pkt = {'schema': 'fleet-handoff/1.0', 'direction': 'outbound', 'generated_at': GEN_AT, 'unit': UNIT,
       'generated_by': GEN_PATH, 'generator_sha256': sha(open(os.path.abspath(__file__), 'rb').read()),
       'units_file': UNITS_REF, 'units_sha256': sha(UNITS_BYTES),
       'generator_args': [UNIT, GEN_AT], 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
       'branch': C['branch'], 'base_sha': C['base'], 'head_sha': HEAD, 'agent_id': C['agent']}

# ---------------- plan
if C['track'] == 'v1':
    plan_path = 'audit/phase1/PLAN.md'; plan = main_file(plan_path)
    plan_line = max(n for n, s in enumerate(lines, 1) if re.match(r'\S+ \S+ [AP]M ET PLAN\.md v', s))
    plan_text_emitted = False  # v1 plan receipt is not emitted (it names withheld material); line number + sha only
else:
    plan_path = 'audit/phase1/PLAN_V2_TRACK.md'; plan = main_file(plan_path)
    plan_line = next(n for n, s in enumerate(lines, 1) if 'PLAN_V2_TRACK.md v2.3 FROZEN sha256=' in s)
    plan_text_emitted = True; pick = sorted(set(pick + [plan_line]))
assert sha(plan) in L(plan_line) and 'fleet-handoff/1.0' in main_file('audit/phase1/PLAN.md').decode().split('\n')[64]
pkt.update(plan_sha=sha(plan), plan_path=plan_path, plan_receipt_line=plan_line)

# ---------------- brief
brief = main_file(C['brief']); assert sha(brief).startswith(C['brief8'])
if C['brief'] in H: assert H[C['brief']][0] == M[C['brief']][0]
pkt.update(brief_path=C['brief'], brief_sha256=sha(brief))
BR = 'main/files/' + C['brief']

# ---------------- receipt verdicts for this PR without a later CONFIRM
for n, s in enumerate(lines, 1):
    pat = r'.*\| FAIL \| %s PR #%d (\w+) \|' % (re.escape(UNIT), C['pr'])
    mm = re.match(pat, s)
    if mm:
        later = [k for k, t in enumerate(lines[n:], n + 1) if '| CONFIRM | %s PR #%d ' % (UNIT, C['pr']) in t]
        if later: continue
        on_head = HEAD.startswith(mm.group(1))
        refs = [ev('receipts.L%d.fail_verdict' % n, REC, 'regex', r'\| FAIL \| %s PR #%d %s \|' % (re.escape(UNIT), C['pr'], mm.group(1)), text=s, field='line %d' % n),
                ev('receipts.after_L%d.confirm_count' % n, REC, 'equals', 0, len(later), field='lines %d..%d: count of "| CONFIRM | %s PR #%d "' % (n + 1, len(lines), UNIT, C['pr'])),
                ev('receipts.L%d.verdict_head_vs_pr_head' % n, '%s/pr.json' % UNIT, 'startswith' if on_head else 'not_startswith', mm.group(1), HEAD, field='head.sha')]
        findings.append({'kind': 'verdict_fail', 'line': n, 'sha256': sha(s.encode()), 'text': s, 'against_head': mm.group(1),
                         'status': 'open; names the current head, no CONFIRM after it' if on_head else
                                   'open; head %s pushed after it, no CONFIRM after it' % HEAD[:8], 'source': 'receipts.log', 'backed_by': refs})

if C['track'] == 'v1':
    # ================= U5 (v1 QA unit)
    gate = next(n for n in pick if '| GATE-PASS | U5_BRIEF | %s' % C['brief8'] in L(n))
    launch = next(n for n in pick if 'phase=launch' in L(n))
    result = max(n for n in pick if 'phase=result' in L(n))
    assert C['agent'] in L(launch) and C['agent'] in L(result) and 'start=%s' % C['base'][:8] in L(launch)
    assert 'U5_BRIEF %s' % C['brief8'] in L(launch)
    uj, man, ci = (head_file(p) for p in ('audit/data/U5.json', 'audit/data/U5/manifest.json', 'audit/data/U5_ci_output.txt'))
    U, MAN = json.loads(uj), json.loads(man)
    uj_claim = re.search(r'\| U5\.json=([0-9a-f]{8}) ', L(result)).group(1)
    man_claim = re.search(r'\| manifest=([0-9a-f]{8}) ', L(result)).group(1)
    for what, got, claim in (('audit/data/U5.json', sha(uj), uj_claim), ('audit/data/U5/manifest.json', sha(man), man_claim)):
        if not got.startswith(claim):
            refs = [ev('U5.receipt.L%d.%s_claim' % (result, what.split('/')[-1]), REC, 'regex', r'\| %s=%s ' % (re.escape(what.split('/')[-1] if what.endswith('U5.json') else 'manifest'), claim),
                       text=L(result), field='line %d' % result),
                    ev('U5.%s.sha256_vs_receipt' % what, HP(what), 'not_startswith', claim, got, field='sha256 of file bytes')]
            discrepancies.append({'what': '%s sha256 != receipt %d' % (what, result), 'receipt': claim, 'actual': got, 'source': 'receipts + git', 'backed_by': refs})
    if not re.search(r'\| head=%s ' % HEAD[:8], L(result)):
        discrepancies.append({'what': 'receipt %d head is not the PR head' % result, 'pr_head': HEAD[:8], 'source': 'receipts + git',
                              'backed_by': [ev('U5.receipt.L%d.head_absent' % result, REC, 'regex_absent', r'\| head=%s ' % HEAD[:8], text=L(result), field='line %d' % result),
                                            ev('U5.pr.head', 'U5/pr.json', 'equals', C['head'], pr['head']['sha'], field='head.sha')]})
    gaps = re.search(r'\| gaps=([^|]*?) \|', L(result)).group(1).split(', ')
    notes = {g['unit'] + '.json': g for g in U['unit_json_presence']['gaps']}
    for i, g in enumerate(gaps):
        refs = [ev('U5.receipt.L%d.gap[%d]' % (result, i), REC, 'contains', g, text=L(result), field='line %d gaps=' % result)]
        f = {'kind': 'self_reported_gap', 'label': 'self-reported', 'gap': g, 'receipt_line': result, 'source': 'receipts.log line %d' % result}
        k = g.split(' ')[0]
        if k in notes:
            f.update(expected=notes[k]['expected'], note=notes[k]['note'], also_in='audit/data/U5.json@%s unit_json_presence.gaps' % HEAD[:8])
            refs.append(ev('U5.json.unit_json_presence.gap.%s' % k, HP('audit/data/U5.json'), 'equals', k, notes[k]['unit'] + '.json', field='unit_json_presence.gaps[].unit + ".json"'))
        if k == 'card-flag-notice':
            cf = next(x for x in U['screenshot_set']['gaps'] if x['state'] == 'card-flag-notice')
            f.update(note=cf['note'], also_in='audit/data/U5.json@%s screenshot_set.gaps' % HEAD[:8])
            refs.append(ev('U5.json.screenshot_set.gap.card-flag-notice', HP('audit/data/U5.json'), 'equals', 'card-flag-notice', cf['state'], field='screenshot_set.gaps[].state'))
        f['backed_by'] = refs
        findings.append(f)
    prev = [re.search(r'U5_handoff\.json ([0-9a-f]{8})', L(n)).group(1) for n in pick if re.search(r'U5_handoff\.json [0-9a-f]{8}', L(n))]
    pkt.update(supersedes_packet_sha256_prefix=prev[-1] if prev else None, brief_gate_receipt_line=gate, launch_receipt_line=launch, result_receipt_line=result,
               ci_output_sha256=sha(ci), ci_output_path='audit/data/U5_ci_output.txt',
               unit_json={'path': 'audit/data/U5.json', 'git_blob': H['audit/data/U5.json'][0], 'sha256': sha(uj), 'receipt_claim': uj_claim, 'matches_claim': sha(uj).startswith(uj_claim)},
               manifest={'path': 'audit/data/U5/manifest.json', 'git_blob': H['audit/data/U5/manifest.json'][0], 'sha256': sha(man), 'rows': len(MAN),
                         'receipt_claim': man_claim, 'matches_claim': sha(man).startswith(man_claim),
                         'png_git_blobs': {r['file']: H['audit/data/U5/' + r['file']][0] for r in MAN}},
               pr={'number': C['pr'], 'state': pr['state'], 'draft': pr['draft'], 'title': pr['title'], 'base_ref': pr['base']['ref'],
                   'changed_files': pr['changed_files'],
                   'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': subj(c)} for c in prc]})
else:
    # ================= v2 units: launch facts, file list vs brief, per-file hashes
    prf, cmp = J(UNIT, 'prfiles.json'), J(UNIT, 'compare.json')
    gate = [n for n in pick if re.search(r'\| GATE-PASS \| %s \| %s ' % (UNIT, C['prompt8']), L(n))][-1]
    launch = [n for n in pick if 'phase=launch' in L(n)][-1]; LL = L(launch)
    assert C['agent'] in LL and 'base=%s' % BASE[:8] in LL and 'branch=' + C['branch'] in LL and 'brief=' + C['brief8'] in LL
    prompt_sha = re.search(r'\| prompt=([0-9a-f]{64}) ', LL).group(1); assert prompt_sha.startswith(C['prompt8'])
    model = re.search(r'\| model=([^|]+?) \|', LL).group(1); assert model.startswith('claude-sonnet-5-5')
    budget = int(re.search(r'\| budget=(\d+)', LL).group(1))
    mins = re.search(r'about (\d+) of (?:the )?(\d+)', body); assert (int(mins.group(1)), budget) == C['minutes']
    assert cmp['merge_base_commit']['sha'] == BASE and cmp['behind_by'] == 0 and cmp['ahead_by'] == len(prc)
    names = sorted(f['filename'] for f in prf)
    assert names == sorted(f['filename'] for f in cmp['files']) and len(names) == C['n_files'] == pr['changed_files']
    adds, dels = sum(f['additions'] for f in prf), sum(f['deletions'] for f in prf)
    assert (adds, dels) == (pr['additions'], pr['deletions']) == C['adds_dels']
    flist = re.search(r'\*\*Files \(write only these\):\*\* (.*)', brief.decode()).group(1)
    allowed = [(ROOT + p if p.startswith('impl/') else p) for p in re.findall(r'`([^`]+)`', flist)]
    on_brief = lambda p: on_list(p, allowed)
    files = []
    for f in sorted(prf, key=lambda f: f['filename']):
        p = f['filename']; gb, size = H[p]; assert gb == f['sha']
        e = {'path': p, 'status': f['status'], 'additions': f['additions'], 'deletions': f['deletions'], 'git_blob': gb, 'size': size, 'on_brief_file_list': on_brief(p)}
        if p.endswith('.f32'):
            e.update(sha256=None, sha256_note='binary: the API contents read returns lossy text, so bytes are not hashed here; see verified.vectors_f32')
        else:
            e['sha256'] = sha(head_file(p))
        files.append(e)
    F = {e['path']: e for e in files}
    off = [e['path'] for e in files if not e['on_brief_file_list']]
    unused = [a for a in allowed if not any(e['path'] == a or e['path'].startswith(a) or fnmatch.fnmatchcase(e['path'], a) for e in files)]
    if off:
        discrepancies.append({'what': 'changed files not on the brief file list', 'paths': off, 'source': 'git + brief',
                              'backed_by': [ev('%s.brief.file_list' % UNIT, BR, 'regex', r'\*\*Files \(write only these\):\*\* .*', text=brief.decode(), field='Files (write only these) line'),
                                            ev('%s.changed_files.off_brief' % UNIT, '%s/prfiles.json' % UNIT, 'none_on_list', allowed, off, field='[].filename')]})
    pkt.update(brief_file_list=allowed, gate_receipt_line=gate, launch_receipt_line=launch, prompt_sha256_at_launch=prompt_sha, model=model,
               agent_minutes={'self_reported': int(mins.group(1)), 'budget': budget, 'source': 'PR body (self-reported); budget from launch receipt'},
               pr={'number': C['pr'], 'state': pr['state'], 'draft': pr['draft'], 'title': pr['title'], 'base_ref': pr['base']['ref'],
                   'merge_base': BASE, 'ahead_by': cmp['ahead_by'], 'behind_by': cmp['behind_by'], 'changed_files': pr['changed_files'],
                   'additions': adds, 'deletions': dels, 'body_sha256': sha(body.encode()),
                   'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': subj(c)} for c in prc]},
               ci_output_sha256=None, ci_output_note='no CI output file or check run on the PR; test output is self-reported in the PR body',
               changed_files=files,
               file_list_check={'count': len(files), 'expected': C['n_files'], 'pr_files_equal_compare_from_base': True,
                                'off_brief_list': off, 'brief_entries_untouched': unused})

    def pub(src):
        d = {}
        for n in ast.parse(src).body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                d[n.name] = [a.arg for a in n.args.args] if isinstance(n, ast.FunctionDef) else None
                if isinstance(n, ast.ClassDef):
                    for k in n.body:
                        if isinstance(k, ast.FunctionDef) and (not k.name.startswith('_') or k.name == '__init__'):
                            d[n.name + '.' + k.name] = [a.arg for a in k.args.args]
            elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    if isinstance(t, ast.Name): d[t.id] = None
        return {k: v for k, v in d.items() if not k.split('.')[-1].startswith('_') or k.endswith('.__init__')}
    BTF = 'base_tree_%s.json' % BASE[:8]
    BT = tree(J(BTF)); assert J(BTF)['sha'] == BASE
    RL = ROOT + 'impl/poller/rate_limits.py'; PL = ROOT + 'impl/poller/poller.py'
    def base_file(u, p):
        b = rd(u, 'base', p); assert blob(b) == BT[p][0], p; return b
    sib = C.get('sibling')
    if sib:
        other = sorted(f['filename'] for f in J(sib, 'prfiles.json'))
        assert J(sib, 'pr.json')['head']['sha'] == UNITS[sib]['head']
        pkt['cross_check'] = {'other_unit': sib, 'other_pr': UNITS[sib]['pr'], 'other_head': UNITS[sib]['head'],
                              'changed_file_overlap': sorted(set(names) & set(other)), 'source': 'PR files API for both PRs',
                              'backed_by': [ev('cross.%s_vs_%s.changed_file_overlap' % (UNIT, sib), '%s/prfiles.json' % sib, 'disjoint_from', names, other, field='[].filename vs %s/prfiles.json [].filename' % UNIT),
                                            ev('cross.%s.pr_head' % sib, '%s/pr.json' % sib, 'equals', UNITS[sib]['head'], J(sib, 'pr.json')['head']['sha'], field='head.sha')]}

if UNIT == 'B1':
    POOL, VEC = C['expect']['pool_sha256'], C['expect']['vectors_sha256']
    IDX, TST, EMB = 'audit/data/B1/index.json', ROOT + 'impl/recommender/tests/test_embeddings.py', ROOT + 'impl/recommender/embeddings.py'
    idx = json.loads(head_file(IDX))
    test = head_file(TST).decode(); emb = head_file(EMB).decode()
    vp = 'audit/data/B1/vectors.f32'
    verified['pool_json'] = {'path': 'audit/data/B1/pool.json', 'sha256': POOL, 'matches_expected': True,
        'same_git_blob_as_main': 'audit/data/U7r3/pool.json', 'also_recorded_in': ['audit/data/B1/index.json pool_sha256', 'test_embeddings.py POOL_SHA256'],
        'backed_by': [ev('B1.pool_json.sha256', HP('audit/data/B1/pool.json'), 'equals', POOL, F['audit/data/B1/pool.json']['sha256'], field='sha256 of file bytes'),
                      ev('B1.index.pool_sha256', HP(IDX), 'equals', POOL, idx['pool_sha256'], field='pool_sha256'),
                      ev('B1.test.POOL_SHA256', HP(TST), 'contains', POOL, text=test, field='file text'),
                      ev('B1.pool_json.same_blob_as_main_U7r3', 'main/maintree.json', 'equals', M['audit/data/U7r3/pool.json'][0], H['audit/data/B1/pool.json'][0],
                         field='tree entry audit/data/U7r3/pool.json sha (expected) vs B1 head tree entry audit/data/B1/pool.json sha (actual)')]}
    verified['vectors_f32'] = {'path': vp, 'git_blob': H[vp][0], 'size': H[vp][1], 'size_equals_ids_x_dim_x_4': True, 'ids': len(idx['ids']), 'dim': idx['dim'],
        'recorded_sha256': VEC, 'recorded_in': ['audit/data/B1/index.json file_sha256', 'PR #27 body'], 'records_agree': True,
        'direct_sha256_of_bytes': None, 'direct_note': 'not computed: the API contents read returns binary as lossy text; Embeddings.load checks file_sha256 at load time',
        'backed_by': [ev('B1.index.file_sha256', HP(IDX), 'equals', VEC, idx['file_sha256'], field='file_sha256'),
                      ev('B1.body.vectors_sha256', 'B1/pr.json', 'contains', VEC, text=body, field='body'),
                      ev('B1.vectors_f32.size', 'B1/headtree.json', 'equals', len(idx['ids']) * idx['dim'] * 4, H[vp][1], field='tree entry %s size; expected = len(index.ids) * index.dim * 4' % vp),
                      ev('B1.embeddings.load_checks_file_sha256', HP(EMB), 'contains', 'vectors.f32 sha256 does not match index.file_sha256', text=emb, field='file text')]}
    sr('ensure rewrites the cache to keep ascending id order, though the brief says append', brief_says='embeds misses only, appends them, rewrites the index',
       backed_by=[ev('B1.brief.ensure_appends', BR, 'contains', 'embeds misses only, appends them, rewrites the index', text=brief.decode(), field='file text'),
                  body_ev('B1.body.ascending_order_kept', 'I kept the ascending-order invariant')])
    sr('ensure/ensure_store are gated on rec_v3, but load/vector are not',
       backed_by=[ev('B1.embeddings.flag_rec_v3', HP(EMB), 'contains', 'FLAG = "rec_v3"', text=emb, field='file text'),
                  ev('B1.embeddings.require_flag_call', HP(EMB), 'contains', '_require_flag()', text=emb, field='file text'),
                  body_ev('B1.body.load_vector_not_gated', '`load` and `vector` are read-only and not gated')])
    sr("the 'slow' pytest marker is not registered", evidence='PR body test output shows 1 PytestUnknownMarkWarning',
       backed_by=[ev('B1.test.slow_mark', HP(TST), 'contains', '@pytest.mark.slow', text=test, field='file text'),
                  body_ev('B1.body.unknown_mark_warning', 'PytestUnknownMarkWarning: Unknown pytest.mark.slow')])
    sr('the active_adapters assert is skipped only on the SciNCL fallback (malteos/scincl)',
       backed_by=[ev('B1.embeddings.scincl_fallback', HP(EMB), 'contains', 'malteos/scincl', text=emb, field='file text'),
                  body_ev('B1.body.scincl_skip', 'The `active_adapters` assertion at load is skipped only when `index.model` is `malteos/scincl`')])

if UNIT == 'A2a':
    MP, RP = 'audit/data/A2a/manifest.json', 'audit/data/A2a/run_log_sample.jsonl'
    man_b = head_file(MP); man = json.loads(man_b); rl = head_file(RP)
    verified['manifest_json'] = {'path': MP, 'sha256': sha(man_b), 'base_sha_matches': True, 'brief_sha256_matches': True, 'gaps': man['gaps'],
        'backed_by': [ev('A2a.manifest.base_sha', HP(MP), 'equals', BASE, man['base_sha'], field='base_sha'),
                      ev('A2a.manifest.brief_sha256', HP(MP), 'equals', sha(brief), man['brief_sha256'], field='brief_sha256; expected = sha256 of %s at main' % C['brief']),
                      ev('A2a.manifest.unit', HP(MP), 'equals', 'A2a', man['unit'], field='unit')]}
    verified['run_log_sample_jsonl'] = {'path': RP, 'sha256': sha(rl), 'matches_manifest': True,
        'lines': len(rl.decode().strip().split('\n')), 'ran_at_utc': man['live_run']['ran_at_utc'], 'exit_code': man['live_run']['exit_code'],
        'backed_by': [ev('A2a.run_log_sample.sha256_vs_manifest', HP(RP), 'equals', man['artifacts']['run_log_sample.jsonl']['sha256'], sha(rl),
                         field='sha256 of file bytes; expected = %s artifacts["run_log_sample.jsonl"].sha256' % MP)]}
    api, refs = {}, []
    for p in (RL, PL):
        ob, nb = base_file('A2a', p), head_file(p); o, n = pub(ob.decode()), pub(nb.decode())
        api[p] = {'base_sha256': sha(ob), 'base_git_blob': blob(ob), 'public_names_at_base': sorted(o), 'removed_or_renamed': sorted(set(o) - set(n)),
                  'added': sorted(set(n) - set(o)), 'signature_changes': {k: {'base': o[k], 'head': n[k]} for k in o if k in n and o[k] != n[k]}}
        CODE_IDS.update(api[p]['public_names_at_base'] + api[p]['added'] + list(api[p]['signature_changes']))
        refs.append(ev('A2a.%s.public_names_kept' % p.split('/')[-1], HP(p), 'equals', sorted(o), sorted(x for x in o if x in n), field='expected = ast public names at 17a25fc6 (A2a/base/%s); actual = those of them still public at head' % p))
    refs.append(ev('A2a.rate_limits.signature_changes', HP(RL), 'equals', {}, api[RL]['signature_changes'], field='ast signatures of base public names, head vs 17a25fc6'))
    verified['public_api_vs_base'] = dict(api, backed_by=refs)
    rl_t = rl.decode()
    sr('HF-only papers are stored as provisional v1, and arXiv overrides them',
       evidence='run_log_sample.jsonl HF assumptions[]' if 'HF-only papers are stored as provisional version 1' in rl_t else None,
       backed_by=[body_ev('A2a.body.hf_only_provisional', 'HF-only papers are stored as provisional version 1'),
                  body_ev('A2a.body.arxiv_overrides', 'The next arXiv ingest overrides them')]
                 + ([ev('A2a.run_log.hf_only_provisional', HP(RP), 'contains', 'HF-only papers are stored as provisional version 1', text=rl_t, field='file text')]
                    if 'HF-only papers are stored as provisional version 1' in rl_t else []))
    sr('the HF `date` query param is not verified in V0',
       evidence='run_log_sample.jsonl HF assumptions[]' if "UNVERIFIED in V0: daily_papers 'date'" in rl_t else None,
       backed_by=[body_ev('A2a.body.hf_date_unverified', 'HF pages back one day per request with the `date` query parameter')]
                 + ([ev('A2a.run_log.hf_date_unverified', HP(RP), 'contains', "UNVERIFIED in V0: daily_papers 'date'", text=rl_t, field='file text')]
                    if "UNVERIFIED in V0: daily_papers 'date'" in rl_t else []))
    sr('a failed source writes an extra `error` key to its run-log line',
       backed_by=[body_ev('A2a.body.error_key', 'A failed source run writes its log line with one extra `error` key')])
    sr('CLI defaults are arXiv 5 / HF 1; the brief gave none',
       backed_by=[body_ev('A2a.body.cli_defaults', 'The CLI defaults are arXiv 5 and HF 1. The brief gave no defaults')])
    sr('poller.py has a retry-spacing change (send time stamped before the fetcher call)',
       poller_py_on_brief_file_list=F[PL]['on_brief_file_list'], poller_py_change={'additions': F[PL]['additions'], 'deletions': F[PL]['deletions']},
       backed_by=[body_ev('A2a.body.send_time_stamped', 'The send time is now stamped before the fetcher call'),
                  ev('A2a.poller_py.in_pr_files', 'A2a/prfiles.json', 'equals', True, PL in names, field='[].filename contains %s' % PL),
                  ev('A2a.poller_py.on_brief_file_list', BR, 'equals', True, F[PL]['on_brief_file_list'], field='Files (write only these) line matches %s' % PL)])

if UNIT == 'A2b':
    MP, RP = 'audit/data/A2b/manifest.json', 'audit/data/A2b/run_log_sample.jsonl'
    man_b = head_file(MP); man = json.loads(man_b)
    frefs = []
    for k, v in sorted(man['files'].items()):
        p = 'audit/data/A2b/' + k
        frefs.append(ev('A2b.manifest.files.%s.sha256' % k, HP(p), 'equals', v['sha256'], F[p]['sha256'], field='sha256 of file bytes; expected = %s files[%s].sha256' % (MP, k)))
        frefs.append(ev('A2b.manifest.files.%s.bytes' % k, 'A2b/headtree.json', 'equals', v['bytes'], H[p][1], field='tree entry %s size; expected = %s files[%s].bytes' % (p, MP, k)))
    rl = head_file(RP)
    verified['manifest_json'] = {'path': MP, 'sha256': sha(man_b), 'base_sha_matches': True, 'brief_sha256_matches': True,
        'code_commit_matches': prc[0]['sha'], 'files_hashes_match': sorted(man['files']), 'gaps_count': len(man['gaps']),
        'backed_by': [ev('A2b.manifest.base_sha', HP(MP), 'equals', BASE, man['base_sha'], field='base_sha'),
                      ev('A2b.manifest.brief_sha256', HP(MP), 'equals', sha(brief), man['brief']['sha256'], field='brief.sha256; expected = sha256 of %s at main' % C['brief']),
                      ev('A2b.manifest.code_commit', 'A2b/prcommits.json', 'startswith', man['code_commit'], prc[0]['sha'], field='[0].sha; expected prefix = %s code_commit' % MP),
                      ev('A2b.manifest.unit', HP(MP), 'equals', 'A2b', man['unit'], field='unit')] + frefs}
    rlk = 'run_log_sample.jsonl'
    verified['run_log_sample_jsonl'] = {'path': RP, 'sha256': sha(rl), 'matches_manifest': True,
        'sources': [json.loads(x)['source'] for x in rl.decode().strip().split('\n')], 'run_id': man['live_run']['run_id'],
        'backed_by': [ev('A2b.run_log_sample.sha256_vs_manifest', HP(RP), 'equals', man['files'].get(rlk, {}).get('sha256'), sha(rl),
                         field='sha256 of file bytes; expected = %s files["%s"].sha256' % (MP, rlk))]}
    imports, imp_file = {}, {}
    for p in names:
        if p.endswith('.py'):
            for n in ast.walk(ast.parse(head_file(p).decode())):
                if isinstance(n, ast.ImportFrom) and n.module in ('impl.poller.rate_limits', 'impl.poller.poller'):
                    imports.setdefault(n.module, set()).update(a.name for a in n.names)
                    for a in n.names: imp_file.setdefault((n.module, a.name), p)
    a2a_rl, a2a_pl = pub(head_file(RL, 'A2a').decode()), pub(head_file(PL, 'A2a').decode())
    base_rl = set(pub(base_file('A2a', RL).decode()))
    rl_imp = sorted(imports.get('impl.poller.rate_limits', ())); pl_imp = sorted(imports.get('impl.poller.poller', ()))
    CODE_IDS.update(rl_imp + pl_imp)
    brief_imp = re.search(r'`impl/poller/rate_limits\.py` \(import only: ([^)]*)\)', brief.decode()).group(1)
    brief_imp = sorted(re.findall(r'`(\w+)`', brief_imp))
    verified['rate_limits_untouched'] = {'path': RL, 'in_pr_files': False, 'head_git_blob': H[RL][0], 'base_git_blob': BT[RL][0], 'unchanged': True,
        'backed_by': [ev('A2b.rate_limits.not_in_pr_files', 'A2b/prfiles.json', 'equals', False, RL in names, field='[].filename contains %s' % RL),
                      ev('A2b.rate_limits.head_blob_eq_base', 'A2b/headtree.json', 'equals', BT[RL][0], H[RL][0], field='tree entry %s sha; expected = base_tree_17a25fc6.json entry' % RL)]}
    verified['imports_from_a2a_files'] = {
        'rate_limits_names_imported': rl_imp, 'all_exist_at_base': all(x in base_rl for x in rl_imp),
        'all_exist_at_A2a_head': all(x in a2a_rl for x in rl_imp), 'A2a_head': UNITS['A2a']['head'],
        'brief_import_only_list': brief_imp, 'imported_but_not_on_brief_list': sorted(set(rl_imp) - set(brief_imp)),
        'poller_names_imported': pl_imp, 'poller_names_exist_at_A2a_head': all(x in a2a_pl for x in pl_imp),
        'source': 'ast over A2b .py files at %s; rate_limits.py/poller.py at 17a25fc6 and A2a head' % HEAD[:8],
        'backed_by': [ev('A2b.imports.rate_limits_exist_at_base', 'A2a/base/' + RL, 'equals', rl_imp, [x for x in rl_imp if x in base_rl], field='expected = rate_limits names A2b imports; actual = those of them public at 17a25fc6'),
                      ev('A2b.imports.rate_limits_exist_at_A2a_head', HP(RL, 'A2a'), 'equals', rl_imp, [x for x in rl_imp if x in a2a_rl], field='expected = rate_limits names A2b imports; actual = those of them public at A2a head'),
                      ev('A2b.imports.poller_exist_at_A2a_head', HP(PL, 'A2a'), 'equals', pl_imp, [x for x in pl_imp if x in a2a_pl], field='expected = poller names A2b imports; actual = those of them public at A2a head')]}
    extra = verified['imports_from_a2a_files']['imported_but_not_on_brief_list']
    IMPORT_EXTRA[:] = extra
    if extra:
        discrepancies.append({'what': "links.py imports rate_limits names beyond the brief's 'import only' list", 'names': extra,
                              'brief_list': brief_imp, 'impact': 'none on A2a: each name exists at 17a25fc6 and at A2a head', 'source': 'git + brief',
                              'backed_by': [ev('A2b.brief.import_only_list', BR, 'not_subset_of', brief_imp, rl_imp, field='`impl/poller/rate_limits.py` (import only: ...) list (expected) vs names A2b imports (actual)')]
                                           + [ev('A2b.imports.%s' % x, HP(imp_file[('impl.poller.rate_limits', x)]), 'regex', r'from impl\.poller\.rate_limits import [^\n]*\b%s\b|^\s+%s,?$' % (x, x),
                                                 text=head_file(imp_file[('impl.poller.rate_limits', x)]).decode(), field='import statement') for x in extra]})
    a2b_defs = {}
    for p in names:
        if p.endswith('.py') and p.startswith(ROOT + 'impl/poller/') and '/tests/' not in p:
            a2b_defs.update({k: p for k in pub(head_file(p).decode()) if '.' not in k})
    a2a_added = set(pub(head_file(RL, 'A2a').decode())) - base_rl
    both = sorted(a2a_added & set(a2b_defs))
    def bases(src, k):
        n = next((n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == k), None)
        return None if n is None else [ast.unparse(b) for b in n.bases]
    A2B_SRC = {k: head_file(a2b_defs[k]).decode() for k in both}; A2A_RL = head_file(RL, 'A2a').decode()
    pkt['cross_check']['same_name_defined_by_both'] = [dict({'name': k, 'A2b_module': a2b_defs[k], 'A2a_module': RL},
        **({'A2b_bases': bases(A2B_SRC[k], k), 'A2a_bases': bases(A2A_RL, k), 'same_bases': bases(A2B_SRC[k], k) == bases(A2A_RL, k)}
           if bases(A2B_SRC[k], k) is not None and bases(A2A_RL, k) is not None else {})) for k in both]
    pkt['cross_check']['note'] = 'separate modules, so no file overlap; a later merge keeps both definitions'
    for k in both:
        dre = r'^(class|def) %s\b|^%s\s*[:=]' % (k, k)
        pkt['cross_check']['backed_by'] += [ev('cross.same_name.%s.A2b' % k, HP(a2b_defs[k]), 'regex', dre, text=head_file(a2b_defs[k]).decode(), field='top-level definition'),
                                            ev('cross.same_name.%s.A2a' % k, HP(RL, 'A2a'), 'regex', dre, text=head_file(RL, 'A2a').decode(), field='top-level definition'),
                                            ev('cross.same_name.%s.not_at_base' % k, 'A2a/base/' + RL, 'regex_absent', dre, text=base_file('A2a', RL).decode(), field='top-level definition')]
        b2, b1 = bases(A2B_SRC[k], k), bases(A2A_RL, k)
        if b2 is not None and b1 is not None:
            pkt['cross_check']['backed_by'] += [ev('cross.same_name.%s.A2b_bases' % k, HP(a2b_defs[k]), 'regex', r'^class %s%s:' % (k, r'\(%s\)' % re.escape(', '.join(b2)) if b2 else r'(\(\))?'), text=A2B_SRC[k], field='class statement'),
                                                ev('cross.same_name.%s.A2a_bases' % k, HP(RL, 'A2a'), 'regex', r'^class %s%s:' % (k, r'\(%s\)' % re.escape(', '.join(b1)) if b1 else r'(\(\))?'), text=A2A_RL, field='class statement')]
        DUPES[k] = [r for r in pkt['cross_check']['backed_by'] if r['id'].startswith('cross.same_name.%s.' % k)]
    CODE_IDS.update(both)
    G = man['gaps']
    def gi(s):
        i = next((i for i, g in enumerate(G) if s in g), None)
        if i is None:
            return 'audit/data/A2b/manifest.json gaps[] (not found)', ev('A2b.manifest.gaps.%s' % re.sub(r'\W+', '_', s)[:40], HP(MP), 'contains', s, text='', field='gaps[]')
        return 'audit/data/A2b/manifest.json gaps[%d]' % i, ev('A2b.manifest.gaps[%d].%s' % (i, re.sub(r'\W+', '_', s)[:40].strip('_')), HP(MP), 'contains', s, text=G[i], field='gaps[%d]' % i)
    def gsr(text, *subs):
        got = [gi(s) for s in subs]
        sr(text, also_in=got[0][0] if len(got) == 1 else [g[0] for g in got], backed_by=[g[1] for g in got])
    gsr('keyless S2 returned 429, so there is no S2 data in the live log', 'answered 429')
    gsr('the 301 rename path is tested offline only', '301 rename path is covered only by the offline test')
    gsr('the HF per-paper endpoint is not verified in V0', 'not a V0-verified source')
    gsr('the HF, OpenAlex and S2 caps are ASSUMPTIONs', 'HF Papers limits are UNVERIFIED', 'OpenAlex keyless daily budget is UNVERIFIED')
    gsr('dead GitHub links are re-fetched every run', 'dead link costs one GitHub request on every run')
    gsr('the A2a run-log shape is quoted from the A2a brief but was never run against A2a code', 'not exercised together with A2a code')
    sr('3 backend test files were not collected because scipy is missing',
       backed_by=[body_ev('A2b.body.scipy_missing', 'fail collection here (`scipy` not installed)')])

# ---------------- redo: commits pushed after a FAIL verdict (only when the unit settings name one)
R = C.get('redo')
if R:
    F8 = R['from_head'][:8]; RD = '%s/redo/' % UNIT
    rc, ft = J(UNIT, 'redo', 'compare.json'), J(UNIT, 'redo', 'fromtree.json')
    FT = tree(ft); assert ft['sha'] == R['from_head'] and not ft.get('truncated')
    pcs = [c['sha'] for c in prc]; assert R['from_head'] in pcs
    assert rc['base_commit']['sha'] == R['from_head'] and rc['commits'][-1]['sha'] == HEAD and rc['behind_by'] == 0
    rnames = sorted(f['filename'] for f in rc['files'])
    radds, rdels = sum(f['additions'] for f in rc['files']), sum(f['deletions'] for f in rc['files'])
    tdiff = sorted(p for p in set(FT) | set(H) if FT.get(p, (None,))[0] != H.get(p, (None,))[0])
    rrefs = [ev('%s.redo.compare.files' % UNIT, RD + 'compare.json', 'equals', sorted(R['files']), rnames, field='files[].filename (compare %s...%s)' % (F8, HEAD[:8])),
             ev('%s.redo.compare.adds_dels' % UNIT, RD + 'compare.json', 'equals', list(R['adds_dels']), [radds, rdels], field='sum of files[].additions, files[].deletions'),
             ev('%s.redo.compare.commits' % UNIT, RD + 'compare.json', 'equals', pcs[pcs.index(R['from_head']) + 1:], [c['sha'] for c in rc['commits']], field='commits[].sha; expected = PR commits after %s' % F8),
             ev('%s.redo.tree_diff' % UNIT, '%s/headtree.json' % UNIT, 'equals', sorted(R['files']), tdiff, field='paths whose blob differs between %sfromtree.json (%s) and headtree.json (%s)' % (RD, F8, HEAD[:8]))]
    fixes, new_tests = [], []
    for p, pats in sorted(R['fix_patterns'].items()):
        new = head_file(p).decode(); ob = rd(UNIT, 'redo', 'from', p); assert blob(ob) == FT[p][0], p; old = ob.decode()
        for i, pat in enumerate(pats):
            a = ev('%s.redo.fix.%s[%d].at_head' % (UNIT, p.split('/')[-1], i), HP(p), 'regex', pat, text=new, field='file text at %s' % HEAD[:8])
            b = ev('%s.redo.fix.%s[%d].absent_at_from_head' % (UNIT, p.split('/')[-1], i), RD + 'from/' + p, 'regex_absent', pat, text=old, field='file text at %s' % F8)
            rrefs += [a, b]; fixes.append({'path': p, 'pattern': pat, 'at_head_line': a.get('at_line_of_field'), 'at_head_text': a['actual'], 'absent_at_from_head': True})
        new_tests += sorted(set(re.findall(r'^def (test_\w+)', new, re.M)) - set(re.findall(r'^def (test_\w+)', old, re.M)))
    aud = 'audit/data/%s/' % UNIT
    verified['redo'] = {'from_head': R['from_head'], 'head': HEAD, 'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': subj(c)} for c in rc['commits']],
                        'files': rnames, 'additions': radds, 'deletions': rdels, 'fixes': fixes, 'tests_added': new_tests,
                        'audit_data_unchanged': sorted(p for p in H if p.startswith(aud) and p not in tdiff),
                        'source': 'compare %s...%s, both trees, file bytes at both heads' % (F8, HEAD[:8]), 'backed_by': rrefs}
    for f in findings:
        if f['kind'] == 'verdict_fail' and R['from_head'].startswith(f['against_head']):
            vf = {k: m.group(1) for k, m in (('fix_requested', re.search(r'\| fix = (.*?) \|', f['text'])), ('fail_count', re.search(r'\| fail (\d+ of \d+) \|', f['text']))) if m}
            f['redo'] = {'head': HEAD, 'fix_check': 'verified.redo', 'fix_pushed': True, **vf,
                         'status': 'fix pushed at %s; Verdict has not re-checked it (no CONFIRM after line %d)' % (HEAD[:8], f['line'])}
            f['backed_by'] = f['backed_by'] + [r for r in rrefs if r['id'] in ('%s.redo.tree_diff' % UNIT, '%s.redo.compare.commits' % UNIT)]
    # the PR body is the builder's self-report; flag it when it does not describe the redo
    stale = [ev('%s.body.redo_head_absent' % UNIT, '%s/pr.json' % UNIT, 'regex_absent', HEAD[:7], text=body, field='body')]
    stale += [ev('%s.body.redo_test_absent.%s' % (UNIT, t), '%s/pr.json' % UNIT, 'regex_absent', r'\b%s\b' % t, text=body, field='body') for t in new_tests]
    if all(r['ok'] for r in stale):
        if F8[:7] in body: stale.append(ev('%s.body.names_from_head' % UNIT, '%s/pr.json' % UNIT, 'contains', F8[:7], text=body, field='body'))
        discrepancies.append({'what': 'PR body is stale: it does not mention the redo head %s or its added tests' % HEAD[:8], 'redo_head': HEAD,
                              'tests_added_not_in_body': new_tests, 'body_sha256': sha(body.encode()), 'body_names_from_head': F8[:7] in body,
                              'impact': 'the self-reported test output and minutes in the body were written before %s' % HEAD[:8], 'source': 'PR body + git', 'backed_by': stale})
    CODE_IDS.update(new_tests)

# ---------------- Verdict carry-forward items from the open FAIL receipt(s) a redo answers
carry = []
for f in (findings if R else []):
    m = re.search(r'\| carry: (.*?) \|', f['text']) if f['kind'] == 'verdict_fail' and 'redo' in f else None
    if not m: continue
    for i, item in enumerate(x.strip() for x in m.group(1).split(';')):
        toks = re.findall(r'[A-Za-z_][\w*]*', item)
        refs = [ev('receipts.L%d.carry[%d]' % (f['line'], i), REC, 'contains', item, text=f['text'], field='line %d carry:' % f['line'])]
        e = {'item': item, 'receipt_line': f['line'], 'source': 'receipts.log line %d (Verdict carry)' % f['line']}
        dn = [t for t in toks if t in DUPES]
        im = sorted(x for x in IMPORT_EXTRA if any('*' in t and fnmatch.fnmatchcase(x, t) for t in toks))
        if dn:
            sn = {d['name']: d for d in pkt['cross_check']['same_name_defined_by_both']}
            e.update(status='still open at %s: both definitions exist' % HEAD[:8], see='cross_check.same_name_defined_by_both',
                     names=[sn[k] for k in dn]); refs += [r for k in dn for r in DUPES[k]]
        elif im:
            d = next(d for d in discrepancies if d.get('names') == IMPORT_EXTRA)
            e.update(status='still open at %s: imported but not on the brief list' % HEAD[:8], see='discrepancies: %s' % d['what'], names=im)
            refs += d['backed_by']
        else:
            e.update(status='not checked by this generator')
        e['backed_by'] = refs; carry.append(e)
if carry:
    pkt['carry_forward'] = carry

pkt.update(open_findings=findings, discrepancies=discrepancies, verified=verified,
           main_commit={'sha': MAIN, 'subject': subj(mc), 'committer_date': mc['commit']['committer']['date']},
           receipts_log={'ref': 'main@' + MAIN, 'sha256': sha(rec), 'git_blob': M['audit/receipts.log'][0], 'lines': len(lines) - (lines[-1] == '')},
           receipts=[{'line': n, 'sha256': sha(L(n).encode()), 'text': L(n)} for n in pick if n != plan_line or plan_text_emitted],
           receipts_source='audit/receipts.log@main@%s lines %s' % (MAIN, ','.join(map(str, pick))))


# ---------------- evidence gate: every claim backed by a passing, registered check
def claims(p):
    for i, f in enumerate(p['open_findings']): yield 'open_findings[%d]' % i, f
    for i, d in enumerate(p['discrepancies']): yield 'discrepancies[%d]' % i, d
    for k in sorted(p['verified']): yield 'verified.%s' % k, p['verified'][k]
    if 'cross_check' in p: yield 'cross_check', p['cross_check']
    for i, c in enumerate(p.get('carry_forward', [])): yield 'carry_forward[%d]' % i, c


errs, n_claims = [], 0
for where, c in claims(pkt):
    n_claims += 1
    label = c.get('text') or c.get('what') or where
    refs = c.get('backed_by')
    if not isinstance(refs, list) or not refs:
        errs.append('%s: claim has no backing evidence entry (claim: %s)' % (where, label)); continue
    for r in refs:
        e = EVID.get(r.get('id')) if isinstance(r, dict) else None
        if e is None:
            errs.append('%s: cites unknown evidence id %r (claim: %s)' % (where, r.get('id') if isinstance(r, dict) else r, label))
        elif e != r:
            errs.append('%s: reference to %s does not match the evidence entry (claim: %s)' % (where, e['id'], label))
        elif not e['ok']:
            errs.append('%s: backing evidence %s failed (%s on %s %s: expected %s, actual %s) (claim: %s)' % (
                where, e['id'], e['check'], e['input_path'], e['field'], json.dumps(e['expected'])[:200], json.dumps(e['actual'])[:200], label))
for e in sorted(EVID.values(), key=lambda e: e['id']):
    if not e['ok'] and not any(e['id'] in s for s in errs):
        errs.append('evidence %s failed (%s on %s %s)' % (e['id'], e['check'], e['input_path'], e['field']))
if errs:
    die(3, 'unbacked claims; no packet written:\n  ' + '\n  '.join(errs))
pkt['evidence'] = sorted(EVID.values(), key=lambda e: e['id'])
pkt['evidence_check'] = {'claims': n_claims, 'evidence_entries': len(EVID), 'all_claims_backed': True,
                         'rule': 'each claim (open_findings[], discrepancies[], verified.*, cross_check%s) cites >=1 passing evidence[] entry in backed_by[]' % (', carry_forward[]' if 'carry_forward' in pkt else '')}
out = (json.dumps(pkt, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()

# ---------------- leak guard (BLIND was loaded at start; it is never optional)
scan = out.decode()
for k in sorted(CODE_IDS, key=len, reverse=True): scan = scan.replace('"%s"' % k, '""')  # exact Python identifiers only
hit = BLIND.search(scan)
if hit:
    die(2, 'leak guard matched at scan offset %d; no packet written (match text not echoed)' % hit.start())
print('leak guard ok (%d exempt identifiers)' % sum(1 for k in CODE_IDS if BLIND.search(k)), file=sys.stderr)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, UNIT + '_handoff.json'), 'wb').write(out)
print(UNIT, sha(out), GEN_AT, 'receipts', pick, 'findings', len(findings), 'discrepancies', len(discrepancies), 'claims', n_claims, 'evidence', len(EVID))
