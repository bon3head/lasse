#!/usr/bin/env python3
"""Outbound fleet-handoff/1.0 packets (audit/phase1/PLAN.md line 65) for any unit named in the units file.

Usage:  python3 audit/tools/gen_handoff.py UNIT GENERATED_AT [OUT_DIR] [--allow-stale-main SHA] [--units-path-override]
  UNIT          a key of the units file (U5, B1, A2a, A2b, B2, ...)
  GENERATED_AT  the real moment of generation, UTC Z form, from `date -u +%Y-%m-%dT%H:%M:%SZ`.
                It is only copied into the packet; the script never reads a clock, so a rerun
                with the same argument and the same inputs reproduces the same bytes.
  OUT_DIR       default /workspace/<unit lower>-handoff/ ; writes <UNIT>_handoff.json there.
  --allow-stale-main SHA   regenerate a pinned packet against an older main: SHA (8-40 hex) must name the
                main input commit. The override is recorded in the packet (main_tip_check, generator_args).
  --units-path-override    the units file is not a checkout's audit/tools/handoff_units.json: record its box
                path as units_file (with units_file_override) instead of exiting 2. Recorded in generator_args.

Main-tip guard: main/tip.json is the main-branch snapshot (GET branches/main) taken when the inputs were
fetched. The script exits 2 when it is missing or names a commit other than main/maintree.json, unless
--allow-stale-main names the main input commit.

Inputs (read-only; nothing else is read). INPUTS = $HANDOFF_INPUTS or /workspace/handoff-gen/inputs:
  main/tip.json                     GET branches/main at input-fetch time (main-tip guard)
  main/receipts.log                 audit/receipts.log at main head (git-blob checked against main/maintree.json)
  main/maintree.json                GET git/trees/<main head>?recursive=1
  main/headcommit.json              GET commits/<main head>
  main/files/<repo path>            plan, brief and manifest bytes at main head (each git-blob checked)
  base_tree_<base8>.json            GET git/trees/<unit base>?recursive=1 (v2 units)
  <UNIT>/pr.json, prcommits.json, headtree.json     GET pulls/N, pulls/N/commits, git/trees/<head>
  <UNIT>/prfiles.json, compare.json (v2 units)      GET pulls/N/files, compare/<base>...<head>
  <UNIT>/head/<repo path>, <UNIT>/base/<repo path>  file bytes at PR head / at the unit base (each git-blob checked)
All git/PR inputs were fetched through the GitHub API (contents with the raw media type) and are
accepted only when sha1("blob <len>\\0"+bytes) equals the tree entry.

Per-unit settings live in a data file, not in this script, so a new unit or a redo changes only that file:
UNITS = $HANDOFF_UNITS or handoff_units.json next to this script (audit/tools/handoff_units.json). It must be
canonical JSON (sorted keys, no whitespace, UTF-8, no trailing newline); the script exits 2 when it is missing,
unparsable, not canonical, lacks the unit, or lacks a required key. Its path and sha256 go into every packet next
to generator_sha256. Keys of a v2 entry:
  required  track pr head branch base agent brief brief8 prompt8 n_files adds_dels minutes pick
            model               prefix the launch receipt's model= value must start with
            brief_attested_by   "launch" (launch line carries brief=<brief8>) or "gate" (gate line says "brief <brief8>")
  optional  prompt     {sha256, git_blob, manifest}: needed when the launch line gives the prompt as a prefix
                       (8-63 hex). Checked by sha only: manifest entry + a main tree blob; bytes are fetched only
                       when the blob's path does not match the leak guard (the path is never emitted otherwise).
            allowance  [{path, constraint?}] extra paths allowed besides the brief file list; allowance_granted_by
                       lists the gate-line phrases that grant them. constraint "markers_only": versus the base the
                       file only gains lines matching ^markers = [ and loses none.
            verified   {name: {fields, checks[]}} and findings [{text, label?, kind?, source?, extra?, backed_by[]}]:
                       generic checks declared as data (see dcheck: body/brief/head/base text, head json values,
                       json keys added, base keys unchanged, blobs unchanged, PR files off a list, added-line
                       terms absent, receipt text, main file sha). Unit-specific logic stays in code.
            expect, sibling, redo (as before). Agent ids on receipts may be short (8-64 hex): the entry holds
            the full id and the receipt token must be its prefix.
A unit with a "redo" entry also reads <UNIT>/redo/compare.json (compare/<from_head>...<head>),
<UNIT>/redo/fromtree.json (git/trees/<from_head>) and <UNIT>/redo/from/<repo path> (each git-blob checked).

REQUIRED leak guard, not a content source: $HANDOFF_BLIND_PATTERNS or /workspace/handoff-gen/blind_patterns.txt
(one case-insensitive substring per whitespace-separated token). The script exits 2 before reading any input
when that file is missing, unreadable or has no tokens, and exits 2 without writing when the packet matches.

Evidence rule: every claim (each open_findings[] entry, each discrepancies[] entry, each verified.* entry,
cross_check and main_tip_check when it is backed) carries backed_by[], a list of evidence references. Each
reference names one check: its id, the input path, the git-blob sha1 and sha256 of that input's bytes, the field
or line it looked at, the check kind, and the expected and actual values. The same entries are listed once in
evidence[]. The script exits 3 without writing when any claim has no backing entry, cites an unknown id, or cites
a check that did not pass, or when any recorded check failed.

v4 changes (see CHANGES.md): every control-flow check is an explicit need()/die() with an exit code (2 = input,
settings or receipt problem; 3 = a claim cannot be backed); agent minutes come from the units entry and are
cross-checked against the PR body (forms: "about N of M", "about N ... against the M-minute budget",
"N of M agent-min"; none parses -> exit 3); binary changed files (.png, .f32, ... or any non-UTF-8 file) are
blob-only, with a manifest sha256 recorded as a backed claim (sha256_source "manifest") when the units entry
names a binary_manifests file; brief file-list entries resolve under the code roots named by the units file's
top-level code_root_prefixes {root: [entry prefixes]} (default {"mvp/meta-ai-v0/": ["impl/"]}, the v3 rule);
a missing gate or launch receipt line is a clean exit 2; units_file is the repo-relative path unless
--units-path-override is given.

v4.1 (see CHANGES.md): optional units-entry field updated_base (full sha) for a head that was merged or rebased
onto main after launch; base stays the launch base. Absent -> byte-identical behaviour to v4. Present:
  - the launch line is still checked against base (base=<base8>);
  - <UNIT>/compare.json is compare/<updated_base>...<head>: merge base == updated_base, behind_by 0,
    ahead_by == the commits the compare lists, those commits == the PR commits (the merge commit included);
    the file list, off-brief and brief checks use that comparison;
  - a picked receipts line "| unit=<UNIT> | phase=result |" naming head=<head8> and base=<updated_base8> is
    required, and it must be the latest picked phase=result line for the unit (else exit 2); when the head is a
    merge commit its parents must include updated_base, its other parents must be PR commits, and the line's
    merge_parents= must match the parents in order (else exit 2); a single-parent head with merge_parents= is exit 2;
  - verified.bases records launch_base, updated_base and merge_parents as backed claims;
  - base_tree_<updated_base8>.json and <UNIT>/base/<repo path> are read at updated_base; a finding whose
    base_contains / base_regex_absent check does not hold there becomes a backed discrepancy, never a crash;
  - agent minutes: "about N of M agent-min" on that result line is preferred over the PR body (source recorded);
    a body form that disagrees is a backed discrepancy; no form on the result line -> the v4 PR-body path.
  - updated_base together with redo is not supported (exit 2)."""
import ast, difflib, fnmatch, hashlib, json, os, re, sys


def die(code, msg):
    print('gen_handoff: ERROR: ' + msg, file=sys.stderr)
    sys.exit(code)


def need(cond, what, detail=None, code=2):
    """Explicit check: exits with `code` and a message when cond is false (asserts vanish under -O; these do not)."""
    if not cond:
        die(code, what + ('' if detail is None else ' (%s)' % (detail,)))


def grab(pattern, text, what, group=1, code=2):
    m = re.search(pattern, text)
    if m is None:
        die(code, '%s: pattern %s not found' % (what, pattern))
    return m.group(group)


if not __debug__:
    die(2, 'do not run with python -O: refused so that a stripped interpreter is never mistaken for a checked run '
           '(v4 has no control-flow assert statements; the refusal is kept as a guard)')
ARGS, STALE_OK, UNITS_OVERRIDE = sys.argv[1:], None, False
if '--units-path-override' in ARGS:
    ARGS.remove('--units-path-override'); UNITS_OVERRIDE = True
if '--allow-stale-main' in ARGS:
    k = ARGS.index('--allow-stale-main')
    if k + 1 >= len(ARGS) or not re.fullmatch(r'[0-9a-f]{8,40}', ARGS[k + 1]):
        die(2, '--allow-stale-main needs the main input commit sha (8-40 hex)')
    STALE_OK = ARGS[k + 1]; del ARGS[k:k + 2]
if len(ARGS) not in (2, 3):
    die(2, 'usage: python3 audit/tools/gen_handoff.py UNIT GENERATED_AT [OUT_DIR] [--allow-stale-main SHA] [--units-path-override]')
UNIT, GEN_AT = ARGS[0], ARGS[1]
if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', GEN_AT):
    die(2, 'GENERATED_AT must be UTC Z form, e.g. 2026-10-25T19:50:00Z')
IN = os.environ.get('HANDOFF_INPUTS', '/workspace/handoff-gen/inputs')
OUT = ARGS[2] if len(ARGS) > 2 else '/workspace/%s-handoff' % UNIT.lower()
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
REPO_UNITS = 'audit/tools/handoff_units.json'
RESERVED = ('code_root_prefixes',)  # top-level keys of the units file that are settings, not units
DEFAULT_CODE_ROOTS = {ROOT: ['impl/']}  # v3 rule: only brief entries starting impl/ get the code root
REQ = {'v1': ('track', 'pr', 'head', 'branch', 'base', 'agent', 'brief', 'brief8', 'pick'),
       'v2': ('track', 'pr', 'head', 'branch', 'base', 'agent', 'brief', 'brief8', 'prompt8', 'n_files', 'adds_dels', 'minutes', 'pick',
              'model', 'brief_attested_by')}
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
        if k in RESERVED: continue
        miss = [r for r in REQ.get(c.get('track') if isinstance(c, dict) else None, ('track',)) if r not in c] if isinstance(c, dict) else ['(not an object)']
        if miss or c.get('track') not in REQ:
            die(2, 'unit settings for %s in %s lack %s' % (k, path, ', '.join(miss) or 'a valid track (v1 or v2)'))
        for t in ('adds_dels', 'minutes'):
            if t in c: c[t] = tuple(c[t])
    cr = u.get('code_root_prefixes', DEFAULT_CODE_ROOTS)
    ok = isinstance(cr, dict) and cr and all(isinstance(r, str) and r.endswith('/') and isinstance(v, list) and v and
                                             all(isinstance(x, str) and x.endswith('/') for x in v) for r, v in cr.items())
    need(ok, 'units file %s: code_root_prefixes must map each code root (".../") to a non-empty list of entry prefixes ("x/")' % path)
    flat = [x for v in cr.values() for x in v]
    need(len(flat) == len(set(flat)), 'units file %s: code_root_prefixes lists an entry prefix under two roots' % path)
    return b, u


UNITS_BYTES, UNITS = load_units(UNITS_PATH)
CODE_ROOTS = UNITS.get('code_root_prefixes', DEFAULT_CODE_ROOTS)
if UNIT not in UNITS or UNIT in RESERVED:
    die(2, 'UNIT must be one of %s (from %s)' % (', '.join(sorted(k for k in UNITS if k not in RESERVED)), UNITS_PATH))
_abs_units = os.path.abspath(UNITS_PATH).replace(os.sep, '/')
if UNITS_OVERRIDE:
    UNITS_REF = _abs_units
    UNITS_NOTE = {'flag': '--units-path-override', 'path': _abs_units,
                  'note': 'units file given with --units-path-override; its box path is recorded instead of the repo-relative %s' % REPO_UNITS}
elif _abs_units.endswith('/' + REPO_UNITS):
    UNITS_REF, UNITS_NOTE = REPO_UNITS, None
else:
    die(2, 'units file %s is not a checkout\'s %s; pass --units-path-override to use it and record its box path in the packet'
        % (_abs_units, REPO_UNITS))


def resolve_brief_entry(p):
    """A brief file-list entry -> repo path: entries starting with a code_root_prefixes prefix get that root."""
    roots = [r for r, pres in sorted(CODE_ROOTS.items()) for x in pres if p.startswith(x)]
    return roots[0] + p if roots else p
C = UNITS[UNIT]
BASE = C['base']
UPD = C.get('updated_base')  # v4.1: base after the head was merged/rebased onto main; None -> v4 behaviour
if UPD is not None:
    need(isinstance(UPD, str) and re.fullmatch(r'[0-9a-f]{40}', UPD) is not None and UPD != BASE,
         'units entry for %s: updated_base must be a full 40-hex sha other than base' % UNIT, UPD)
    need('redo' not in C, 'units entry for %s: updated_base together with redo is not supported' % UNIT)
    need(C.get('track') != 'v1', 'units entry for %s: updated_base needs a v2 unit' % UNIT)
BB = UPD or BASE  # base the content checks and the comparison read

sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def rd(*p):
    f = os.path.join(IN, *p)
    need(os.path.isfile(f), 'input missing: %s' % f)
    return open(f, 'rb').read()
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
    'not_contains': lambda e, a: a is None,   # v4.1: actual is the matched text, or None
    'not_equals': lambda e, a: e != a,        # v4.1
    'regex': lambda e, a: a is not None,      # actual is the first match, or None
    'regex_absent': lambda e, a: a is None,
    'subset_of': lambda e, a: set(a) <= set(e),
    'not_subset_of': lambda e, a: not set(a) <= set(e),
    'disjoint_from': lambda e, a: not set(a) & set(e),
    'none_on_list': lambda e, a: bool(a) and not any(on_list(p, e) for p in a),
}
KIND = {'main/receipts.log': 'git blob, checked against main/maintree.json'}
CONSTRAINTS = {'markers_only': r'^markers\s*=\s*\['}  # allowance constraints by name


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
    if check in ('contains', 'not_contains'):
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
MAIN = mt['sha']; need(mc['sha'] == MAIN and not mt.get('truncated'), "check failed: mc['sha'] == MAIN and not mt.get('truncated')")
M = tree(mt)
TIP = J('main', 'tip.json')['commit']['sha'] if os.path.isfile(os.path.join(IN, 'main', 'tip.json')) else None
if STALE_OK:
    if not MAIN.startswith(STALE_OK):
        die(2, '--allow-stale-main %s does not name the main input commit %s' % (STALE_OK, MAIN))
    TIPCHECK = {'main_input_sha': MAIN, 'snapshot_path': 'main/tip.json' if TIP else None, 'snapshot_sha': TIP,
                'is_main_tip_at_fetch': (TIP == MAIN) if TIP else None, 'override': '--allow-stale-main ' + STALE_OK,
                'note': 'regenerated against a pinned older main on an explicit per-run override; not a fresh packet'}
elif TIP is None:
    die(2, 'main tip snapshot missing: %s/main/tip.json (GET branches/main at input-fetch time). '
           'Refusing to build against a main that may be stale; pass --allow-stale-main <sha> only to regenerate a pinned packet.' % IN)
elif TIP != MAIN:
    die(2, 'main input commit %s is not the main tip %s recorded at input-fetch time; refetch the inputs' % (MAIN, TIP))
else:
    TIPCHECK = None  # filled once ev() exists
def main_file(p):
    need(p in M, 'main tree %s has no entry %s' % (MAIN[:8], p))
    b = rd('main', 'files', p); need(blob(b) == M[p][0], 'git blob mismatch: main/files/%s vs main/maintree.json' % p); return b
rec = rd('main', 'receipts.log'); need(blob(rec) == M['audit/receipts.log'][0], "check failed: blob(rec) == M['audit/receipts.log'][0]")
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
pick = [n for n, s in enumerate(lines, 1) if re.search(C['pick'], s)]
REC = 'main/receipts.log'
if TIPCHECK is None:
    TIPCHECK = {'main_input_sha': MAIN, 'snapshot_path': 'main/tip.json', 'snapshot_sha': TIP, 'is_main_tip_at_fetch': True, 'override': None,
                'backed_by': [ev('main.tip_snapshot', 'main/tip.json', 'equals', MAIN, TIP, field='commit.sha (branches/main at input-fetch time); expected = main/maintree.json sha')]}

# ---------------- PR facts
pr, prc, ht = J(UNIT, 'pr.json'), J(UNIT, 'prcommits.json'), J(UNIT, 'headtree.json')
H = tree(ht); HEAD = ht['sha']; need(not ht.get('truncated'), "check failed: not ht.get('truncated')")
need(prc, 'no commits in %s/prcommits.json' % UNIT)
need(HEAD == C['head'] == pr['head']['sha'] == prc[-1]['sha'] and pr['number'] == C['pr'] and pr['head']['ref'] == C['branch'], "check failed: HEAD == C['head'] == pr['head']['sha'] == prc[-1]['sha'] and pr['number'] == C['pr'] and pr['head']['ref'] == C['branch']")
body = pr['body'] or ''
dates = [mc['commit']['committer']['date']] + [c['commit']['committer']['date'] for c in prc]
if GEN_AT < max(dates):
    die(2, 'GENERATED_AT %s precedes an input commit (%s)' % (GEN_AT, max(dates)))
def head_file(p, u=UNIT):
    T = tree(J(u, 'headtree.json')); need(p in T, '%s head tree has no entry %s' % (u, p))
    b = rd(u, 'head', p); need(blob(b) == T[p][0], 'git blob mismatch: %s/head/%s vs %s/headtree.json' % (u, p, u)); return b
HP = lambda p, u=UNIT: '%s/head/%s' % (u, p)

findings, discrepancies, verified, CODE_IDS = [], [], {}, set()
DUPES, IMPORT_EXTRA = {}, []  # filled by unit sections; read by the Verdict carry-forward block
def sr(text, backed_by, **kw):
    findings.append({'kind': 'deviation', 'label': 'self-reported', 'text': text, 'source': 'PR #%d body (head %s)' % (C['pr'], HEAD[:8]),
                     'backed_by': backed_by, **kw})

pkt = {'schema': 'fleet-handoff/1.0', 'direction': 'outbound', 'generated_at': GEN_AT, 'unit': UNIT,
       'generated_by': GEN_PATH, 'generator_sha256': sha(open(os.path.abspath(__file__), 'rb').read()),
       'units_file': UNITS_REF, 'units_sha256': sha(UNITS_BYTES),
       'generator_args': [UNIT, GEN_AT] + (['--allow-stale-main', STALE_OK] if STALE_OK else []) + (['--units-path-override'] if UNITS_OVERRIDE else []), 'main_tip_check': TIPCHECK, 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
       'branch': C['branch'], 'base_sha': C['base'], 'head_sha': HEAD, 'agent_id': C['agent']}
if UNITS_NOTE: pkt['units_file_override'] = UNITS_NOTE

# ---------------- plan
if C['track'] == 'v1':
    plan_path = 'audit/phase1/PLAN.md'; plan = main_file(plan_path)
    _pl = [n for n, s in enumerate(lines, 1) if re.match(r'\S+ \S+ [AP]M ET PLAN\.md v', s)]
    need(_pl, 'no PLAN.md receipt line in main/receipts.log'); plan_line = max(_pl)
    plan_text_emitted = False  # v1 plan receipt is not emitted (it names withheld material); line number + sha only
else:
    plan_path = 'audit/phase1/PLAN_V2_TRACK.md'; plan = main_file(plan_path)
    plan_line = next((n for n, s in enumerate(lines, 1) if 'PLAN_V2_TRACK.md v2.3 FROZEN sha256=' in s), None)
    need(plan_line is not None, 'no "PLAN_V2_TRACK.md v2.3 FROZEN sha256=" receipt line in main/receipts.log')
    plan_text_emitted = True; pick = sorted(set(pick + [plan_line]))
need(sha(plan) in L(plan_line) and 'fleet-handoff/1.0' in main_file('audit/phase1/PLAN.md').decode().split('\n')[64], "check failed: sha(plan) in L(plan_line) and 'fleet-handoff/1.0' in main_file('audit/phase1/PLAN.md').decode().split('\\n')[64]")
pkt.update(plan_sha=sha(plan), plan_path=plan_path, plan_receipt_line=plan_line)

# ---------------- brief
brief = main_file(C['brief']); need(sha(brief).startswith(C['brief8']), "check failed: sha(brief).startswith(C['brief8'])")
if C['brief'] in H: need(H[C['brief']][0] == M[C['brief']][0], "check failed: H[C['brief']][0] == M[C['brief']][0]")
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
    gate = next((n for n in pick if '| GATE-PASS | U5_BRIEF | %s' % C['brief8'] in L(n)), None)
    need(gate is not None, 'no U5_BRIEF GATE-PASS receipt line among the picked lines %s' % pick)
    launch = next((n for n in pick if 'phase=launch' in L(n)), None)
    need(launch is not None, 'no launch receipt line (phase=launch) among the picked lines %s' % pick)
    _rs = [n for n in pick if 'phase=result' in L(n)]
    need(_rs, 'no result receipt line (phase=result) among the picked lines %s' % pick); result = max(_rs)
    need(C['agent'] in L(launch) and C['agent'] in L(result) and 'start=%s' % C['base'][:8] in L(launch), "check failed: C['agent'] in L(launch) and C['agent'] in L(result) and 'start=%s' % C['base'][:8] in L(launch)")
    need('U5_BRIEF %s' % C['brief8'] in L(launch), "check failed: 'U5_BRIEF %s' % C['brief8'] in L(launch)")
    uj, man, ci = (head_file(p) for p in ('audit/data/U5.json', 'audit/data/U5/manifest.json', 'audit/data/U5_ci_output.txt'))
    U, MAN = json.loads(uj), json.loads(man)
    uj_claim = grab(r'\| U5\.json=([0-9a-f]{8}) ', L(result), 'result receipt line %d U5.json=' % result)
    man_claim = grab(r'\| manifest=([0-9a-f]{8}) ', L(result), 'result receipt line %d manifest=' % result)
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
    gaps = grab(r'\| gaps=([^|]*?) \|', L(result), 'result receipt line %d gaps=' % result).split(', ')
    notes = {g['unit'] + '.json': g for g in U['unit_json_presence']['gaps']}
    for i, g in enumerate(gaps):
        refs = [ev('U5.receipt.L%d.gap[%d]' % (result, i), REC, 'contains', g, text=L(result), field='line %d gaps=' % result)]
        f = {'kind': 'self_reported_gap', 'label': 'self-reported', 'gap': g, 'receipt_line': result, 'source': 'receipts.log line %d' % result}
        k = g.split(' ')[0]
        if k in notes:
            f.update(expected=notes[k]['expected'], note=notes[k]['note'], also_in='audit/data/U5.json@%s unit_json_presence.gaps' % HEAD[:8])
            refs.append(ev('U5.json.unit_json_presence.gap.%s' % k, HP('audit/data/U5.json'), 'equals', k, notes[k]['unit'] + '.json', field='unit_json_presence.gaps[].unit + ".json"'))
        if k == 'card-flag-notice':
            cf = next((x for x in U['screenshot_set']['gaps'] if x['state'] == 'card-flag-notice'), None)
            need(cf is not None, 'audit/data/U5.json screenshot_set.gaps has no card-flag-notice entry')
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
    _gates = [n for n in pick if re.search(r'\| GATE-PASS \| %s \| %s ' % (UNIT, C['prompt8']), L(n))]
    need(_gates, 'no GATE-PASS receipt line for %s with prompt %s among the picked receipt lines %s (units pick %r)' % (UNIT, C['prompt8'], pick, C['pick']))
    gate = _gates[-1]; GL = L(gate)
    _launches = [n for n in pick if 'phase=launch' in L(n)]
    need(_launches, 'no launch receipt line (phase=launch) for %s among the picked receipt lines %s (units pick %r); '
                    'the canonical launch line must be on main and matched by the units pick' % (UNIT, pick, C['pick']))
    launch = _launches[-1]; LL = L(launch)
    need('base=%s' % BASE[:8] in LL and 'branch=' + C['branch'] in LL, "check failed: 'base=%s' % BASE[:8] in LL and 'branch=' + C['branch'] in LL")
    agent_tok = grab(r'\| agent=(bc-[0-9a-f-]+) ', LL, 'launch receipt line %d agent=' % launch)  # full id, or a prefix of 8-64 hex
    need(8 <= len(re.sub('[^0-9a-f]', '', agent_tok[3:])) <= 64 and C['agent'].startswith(agent_tok), "check failed: 8 <= len(re.sub('[^0-9a-f]', '', agent_tok[3:])) <= 64 and C['agent'].startswith(agent_tok)", agent_tok)
    prompt_sha = grab(r'\| prompt=([0-9a-f]{8,64}) ', LL, 'launch receipt line %d prompt=' % launch); need(prompt_sha.startswith(C['prompt8']), "check failed: prompt_sha.startswith(C['prompt8'])")
    need(len(prompt_sha) == 64 or 'prompt' in C, "check failed: len(prompt_sha) == 64 or 'prompt' in C", 'launch line gives a prompt prefix; the units entry needs prompt{sha256,git_blob,manifest}')
    model = grab(r'\| model=([^|]+?) \|', LL, 'launch receipt line %d model=' % launch); need(model.startswith(C['model']), "check failed: model.startswith(C['model'])", model)
    if C['brief_attested_by'] == 'launch':
        need('brief=' + C['brief8'] in LL, "check failed: 'brief=' + C['brief8'] in LL")
    else:
        need(C['brief_attested_by'] == 'gate' and 'brief %s' % C['brief8'] in GL, "check failed: C['brief_attested_by'] == 'gate' and 'brief %s' % C['brief8'] in GL")
    budget = int(grab(r'\| budget=(\d+)', LL, 'launch receipt line %d budget=' % launch))
    if UPD:  # v4.1: the result line naming the new head on updated_base, and the head's merge parents
        U8 = UPD[:8]
        def _tok(k, t):
            m = re.search(r'\| %s=([0-9a-f]{8,40}) \|' % k, t); return m.group(1) if m else None
        _results = [n for n in pick if re.search(r'\| unit=%s \| phase=result \|' % re.escape(UNIT), L(n))]
        _named = [n for n in _results if (_tok('head', L(n)) or '-').startswith(HEAD[:8]) and HEAD.startswith(_tok('head', L(n)) or '-')
                  and UPD.startswith(_tok('base', L(n)) or '-')]
        need(_named, 'updated_base: no phase=result receipt line for %s naming head=%s and base=%s among the picked receipt lines %s (units pick %r)'
             % (UNIT, HEAD[:8], U8, pick, C['pick']))
        RES = _named[-1]; RLN = L(RES)
        need(RES == _results[-1], 'updated_base: the latest picked phase=result line for %s is line %d, not line %d (head=%s base=%s)' % (UNIT, _results[-1], RES, HEAD[:8], U8))
        PAR = [p['sha'] for p in prc[-1]['parents']]
        _mp = re.search(r'\| merge_parents=([0-9a-f,]+) \|', RLN)
        _prior = [c['sha'] for c in prc[:-1]]
        if len(PAR) > 1:
            need(UPD in PAR, 'updated_base: head %s is a merge commit whose parents %s do not include updated_base %s' % (HEAD[:8], [p[:8] for p in PAR], U8))
            need(all(p == UPD or p in _prior for p in PAR), 'updated_base: head %s merge parent(s) %s are neither updated_base nor PR commits'
                 % (HEAD[:8], [p[:8] for p in PAR if p != UPD and p not in _prior]))
            need(_mp is not None, 'updated_base: head %s is a merge commit but result receipt line %d has no merge_parents=' % (HEAD[:8], RES))
            MPT = _mp.group(1).split(',')
            need(len(MPT) == len(PAR) and all(len(t) >= 8 and p.startswith(t) for t, p in zip(MPT, PAR)),
                 'updated_base: result receipt line %d merge_parents=%s does not match the head commit parents %s' % (RES, _mp.group(1), ','.join(p[:8] for p in PAR)))
            MERGE_PARENTS = PAR
        else:
            need(_mp is None, 'updated_base: head %s has one parent but result receipt line %d names merge_parents=%s' % (HEAD[:8], RES, _mp.group(1) if _mp else ''))
            MPT, MERGE_PARENTS = None, None
    # agent minutes: the units entry is the source; the PR body (self-report) and the launch budget cross-check it
    MIN_FORMS = (('about N of M', r'about (\d+) of (?:the )?(\d+)'),
                 ('about N ... against the M-minute budget', r'about (\d+)\b[^\n]*?against the (\d+)-minute budget'),
                 ('N of M agent-min', r'\b(\d+) of (\d+) agent-min'))
    need(isinstance(C['minutes'], tuple) and len(C['minutes']) == 2 and all(isinstance(x, int) for x in C['minutes']),
         'units entry for %s: minutes must be [self_reported, budget] integers' % UNIT)
    mform = next(((nm, rx, m) for nm, rx in MIN_FORMS for m in [re.search(rx, body)] if m), None)
    RMIN = r'about (\d+) of (\d+) agent-min'
    rmin = re.search(RMIN, RLN) if UPD else None
    if rmin is not None:  # v4.1: the latest phase=result receipt is the minutes source
        mins_n, mins_m = int(rmin.group(1)), int(rmin.group(2))
        mrefs = [ev('%s.minutes.result_form' % UNIT, REC, 'regex', RMIN, text=RLN, field='line %d' % RES),
                 ev('%s.minutes.self_reported' % UNIT, REC, 'equals', C['minutes'][0], mins_n, field='line %d N in "about N of M agent-min"; expected = units minutes[0]' % RES),
                 ev('%s.minutes.budget_in_result' % UNIT, REC, 'equals', C['minutes'][1], mins_m, field='line %d M in "about N of M agent-min"; expected = units minutes[1]' % RES),
                 ev('%s.minutes.launch_budget' % UNIT, REC, 'equals', C['minutes'][1], budget, field='line %d budget=; expected = units minutes[1]' % launch)]
        va = {'self_reported': C['minutes'][0], 'budget': C['minutes'][1],
              'source': 'receipts.log line %d (latest phase=result, head %s, base %s), preferred over the PR body; cross-checked against the units entry and the launch receipt' % (RES, HEAD[:8], U8),
              'result_receipt_line': RES, 'result_form': 'about N of M agent-min', 'result_text': rmin.group(0)}
        if mform is not None:
            bn, bm = int(mform[2].group(1)), int(mform[2].group(2))
            bref = ev('%s.minutes.body_form' % UNIT, '%s/pr.json' % UNIT, 'regex', mform[1], text=body, field='body')
            va.update(body_form=mform[0], body_text=mform[2].group(0), body_self_reported=bn, body_budget=bm)
            mrefs.append(bref)
            if [bn, bm] != list(C['minutes']):
                discrepancies.append({'what': 'PR #%d body minutes (%d of %d) differ from result receipt line %d (%d of %d); the receipt is the source' % (C['pr'], bn, bm, RES, mins_n, mins_m),
                                      'body_text': mform[2].group(0), 'result_text': rmin.group(0), 'result_receipt_line': RES, 'source': 'PR body + receipts',
                                      'backed_by': [bref, mrefs[0], ev('%s.minutes.body_vs_result' % UNIT, '%s/pr.json' % UNIT, 'not_equals', list(C['minutes']), [bn, bm],
                                                                       field='body [N, M] in "%s"; expected != units minutes (= line %d)' % (mform[0], RES))]})
        verified['agent_minutes'] = dict(va, backed_by=mrefs)
    elif mform is None:
        die(3, 'agent minutes: PR #%d body states them in none of the known forms (%s); the units entry says %d of %d. '
               'No packet written: fix the PR body or teach the generator the new form.' % (C['pr'], '; '.join('"%s"' % f[0] for f in MIN_FORMS), C['minutes'][0], C['minutes'][1]))
    if rmin is None:
      mins_n, mins_m = int(mform[2].group(1)), int(mform[2].group(2))
      verified['agent_minutes'] = {'self_reported': C['minutes'][0], 'budget': C['minutes'][1], 'source': 'units entry minutes; cross-checked against the PR body and the launch receipt',
                                 'body_form': mform[0], 'body_text': mform[2].group(0),
                                 'backed_by': [ev('%s.minutes.body_form' % UNIT, '%s/pr.json' % UNIT, 'regex', mform[1], text=body, field='body'),
                                               ev('%s.minutes.self_reported' % UNIT, '%s/pr.json' % UNIT, 'equals', C['minutes'][0], mins_n, field='body N in "%s"; expected = units minutes[0]' % mform[0]),
                                               ev('%s.minutes.budget_in_body' % UNIT, '%s/pr.json' % UNIT, 'equals', C['minutes'][1], mins_m, field='body M in "%s"; expected = units minutes[1]' % mform[0]),
                                               ev('%s.minutes.launch_budget' % UNIT, REC, 'equals', C['minutes'][1], budget, field='line %d budget=; expected = units minutes[1]' % launch)]}
    if UPD is None:
        need(cmp['merge_base_commit']['sha'] == BASE and cmp['behind_by'] == 0 and cmp['ahead_by'] == len(prc), "check failed: cmp['merge_base_commit']['sha'] == BASE and cmp['behind_by'] == 0 and cmp['ahead_by'] == len(prc)",
             'compare merge base %s, behind %s, ahead %s, %d PR commits, head parents %s; a head merged or rebased onto main needs updated_base in the units entry'
             % (str(cmp.get('merge_base_commit', {}).get('sha'))[:8], cmp.get('behind_by'), cmp.get('ahead_by'), len(prc), ','.join(p['sha'][:8] for p in prc[-1].get('parents', []))))
    else:  # v4.1: the comparison is compare/<updated_base>...<head>
        CS = [c['sha'] for c in cmp.get('commits', [])]
        need(cmp.get('base_commit', {}).get('sha') == UPD, 'updated_base: %s/compare.json is not compare/%s...<head> (base_commit %s)' % (UNIT, U8, str(cmp.get('base_commit', {}).get('sha'))[:8]))
        need(cmp['merge_base_commit']['sha'] == UPD and cmp['behind_by'] == 0,
             'updated_base: compare merge base %s behind %s; expected merge base %s behind 0' % (cmp['merge_base_commit']['sha'][:8], cmp['behind_by'], U8))
        need(cmp['ahead_by'] == len(CS) and CS and CS[-1] == HEAD and CS == [c['sha'] for c in prc],
             'updated_base: compare ahead_by %s / commits %s do not match the PR commits %s ending at head %s' % (cmp['ahead_by'], [c[:8] for c in CS], [c['sha'][:8] for c in prc], HEAD[:8]))
        CMPF = '%s/compare.json' % UNIT; PCF = '%s/prcommits.json' % UNIT
        brefs = [ev('%s.bases.launch_line_base' % UNIT, REC, 'contains', 'base=%s' % BASE[:8], text=LL, field='line %d' % launch),
                 ev('%s.bases.result_line_head' % UNIT, REC, 'contains', 'head=%s' % _tok('head', RLN), text=RLN, field='line %d; head token is a prefix of the PR head' % RES),
                 ev('%s.bases.result_line_base' % UNIT, REC, 'contains', 'base=%s' % _tok('base', RLN), text=RLN, field='line %d; base token is a prefix of updated_base' % RES),
                 ev('%s.bases.compare_base_commit' % UNIT, CMPF, 'equals', UPD, cmp['base_commit']['sha'], field='base_commit.sha; expected = units updated_base'),
                 ev('%s.bases.compare_merge_base' % UNIT, CMPF, 'equals', UPD, cmp['merge_base_commit']['sha'], field='merge_base_commit.sha; expected = units updated_base'),
                 ev('%s.bases.compare_behind_by' % UNIT, CMPF, 'equals', 0, cmp['behind_by'], field='behind_by'),
                 ev('%s.bases.compare_ahead_by' % UNIT, CMPF, 'equals', len(CS), cmp['ahead_by'], field='ahead_by; expected = len(commits[])'),
                 ev('%s.bases.compare_commits' % UNIT, CMPF, 'equals', [c['sha'] for c in prc], CS, field='commits[].sha; expected = PR commits (%s)' % PCF)]
        if MERGE_PARENTS:
            brefs += [ev('%s.bases.head_parents_include_updated_base' % UNIT, PCF, 'equals', True, UPD in PAR, field='[-1].parents[].sha contains units updated_base'),
                      ev('%s.bases.merge_parents' % UNIT, PCF, 'equals', MPT, [p[:len(t)] for t, p in zip(MPT, PAR)],
                         field='[-1].parents[].sha (prefixes); expected = receipts line %d merge_parents=' % RES),
                      ev('%s.bases.merge_parents_in_result_line' % UNIT, REC, 'contains', 'merge_parents=' + ','.join(MPT), text=RLN, field='line %d' % RES)]
        verified['bases'] = {'launch_base': BASE, 'updated_base': UPD, 'merge_parents': MERGE_PARENTS, 'head': HEAD,
                             'launch_receipt_line': launch, 'result_receipt_line': RES, 'compare': 'compare/%s...%s' % (U8, HEAD[:8]),
                             'ahead_by': cmp['ahead_by'], 'behind_by': cmp['behind_by'], 'backed_by': brefs}
    names = sorted(f['filename'] for f in prf)
    need(names == sorted(f['filename'] for f in cmp['files']) and len(names) == C['n_files'] == pr['changed_files'], "check failed: names == sorted(f['filename'] for f in cmp['files']) and len(names) == C['n_files'] == pr['changed_files']")
    adds, dels = sum(f['additions'] for f in prf), sum(f['deletions'] for f in prf)
    need((adds, dels) == (pr['additions'], pr['deletions']) == C['adds_dels'], "check failed: (adds, dels) == (pr['additions'], pr['deletions']) == C['adds_dels']")
    flist = grab(r'\*\*Files \(write only these\):\*\* (.*)', brief.decode(), '%s "**Files (write only these):**" line' % C['brief'])
    allowed = [resolve_brief_entry(p) for p in re.findall(r'`([^`]+)`', flist)]
    on_brief = lambda p: on_list(p, allowed)
    AL = {a['path']: a for a in C.get('allowance', [])}
    # binary manifests named by the units entry: {repo path of a binary file: (sha256, manifest path, index)}
    MANI, MANI_FILES = {}, {}
    for mp in C.get('binary_manifests', []):
        need(mp in H, 'units entry for %s: binary manifest %s is not in the head tree' % (UNIT, mp))
        try:
            md = json.loads(head_file(mp))
        except ValueError as e:
            die(2, 'binary manifest %s is not JSON (%s)' % (mp, e))
        mdir = mp.rsplit('/', 1)[0] + '/'
        if isinstance(md, list) and all(isinstance(x, dict) and 'file' in x and 'sha256' in x for x in md):
            ents = [(x['file'], x['sha256']) for x in md]
        elif isinstance(md, dict) and isinstance(md.get('files'), dict) and all(isinstance(v, dict) and 'sha256' in v for v in md['files'].values()):
            ents = sorted((k, v['sha256']) for k, v in md['files'].items())
        else:
            die(2, 'binary manifest %s: expected a list of {file, sha256} or {"files": {name: {sha256}}}' % mp)
        for i, (fn, h) in enumerate(ents):
            need(isinstance(h, str) and re.fullmatch(r'[0-9a-f]{64}', h), 'binary manifest %s entry %d: sha256 is not 64 hex' % (mp, i))
            MANI[mdir + fn] = (h, mp, i)
        MANI_FILES[mp] = (mdir, sorted(mdir + fn for fn, _ in ents))
    BIN_EXT = ('.f32', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.npy', '.gz', '.zip', '.woff', '.woff2')
    def text_bytes(p):
        """(exact head bytes, None), or (None, reason) when exact bytes are not available, so the file is blob-only:
        a binary extension (the API contents read returns these as lossy text), or bytes that are not UTF-8 and so came
        back lossy (U+FFFD) and fail the git blob check. Bytes that do match the git blob are exact and are hashed
        whatever their encoding (v3 behaviour; e.g. D1's two fixture PDFs)."""
        if p.lower().endswith(BIN_EXT): return None, 'binary by extension'
        raw = rd(UNIT, 'head', p)
        if blob(raw) == H[p][0]: return raw, None
        need(b'\xef\xbf\xbd' in raw, 'git blob mismatch: %s/head/%s vs %s/headtree.json' % (UNIT, p, UNIT))
        return None, 'non-UTF-8: the API contents read returned lossy text (U+FFFD), so the bytes do not match the git blob'
    files, bins, brefs = [], [], []
    for f in sorted(prf, key=lambda f: f['filename']):
        p = f['filename']; need(p in H, '%s head tree has no entry %s (a PR file)' % (UNIT, p)); gb, size = H[p]
        need(gb == f['sha'], 'PR file %s: prfiles sha %s != head tree blob %s' % (p, f['sha'], gb))
        e = {'path': p, 'status': f['status'], 'additions': f['additions'], 'deletions': f['deletions'], 'git_blob': gb, 'size': size, 'on_brief_file_list': on_brief(p)}
        if AL: e['on_allowance'] = p in AL
        raw, why = text_bytes(p) if f['status'] != 'removed' else (b'', None)
        if raw is not None:
            e['sha256'] = sha(raw)
        elif p in MANI:
            h, mp, i = MANI[p]; fid = '%s.binary.%s' % (UNIT, p.split('/')[-1])
            e.update(sha256=h, sha256_source='manifest', sha256_note='binary (%s): blob-only here; sha256 is the value %s lists, not a recomputed hash' % (why, mp))
            refs = [ev(fid + '.git_blob', '%s/prfiles.json' % UNIT, 'equals', gb, f['sha'], field='[filename=%s].sha; expected = %s/headtree.json entry' % (p, UNIT)),
                    ev(fid + '.manifest_sha256', HP(mp), 'contains', h, text=head_file(mp).decode(), field='file text (entry %d, %s)' % (i, p.split('/')[-1]))]
            brefs += refs; bins.append({'path': p, 'git_blob': gb, 'size': size, 'sha256': h, 'sha256_source': 'manifest', 'manifest': mp, 'manifest_entry': i, 'reason': why})
        else:
            e.update(sha256=None, sha256_source=None, sha256_note='binary: the API contents read returns lossy text, so bytes are not hashed here'
                     + ('; see verified.vectors_f32' if p.endswith('.f32') else ''))
        files.append(e)
    for mp, (mdir, listed) in sorted(MANI_FILES.items()):
        brefs.append(ev('%s.binary_manifest.%s.covers' % (UNIT, mp.split('/')[-1]), HP(mp), 'equals', sorted(p for p in names if p.startswith(mdir) and p != mp), listed,
                        field='paths the manifest lists (actual) vs PR files under %s other than the manifest (expected)' % mdir))
    if bins:
        verified['binary_files_by_manifest'] = {'files': bins, 'manifests': sorted(MANI_FILES), 'source': 'head tree + PR files (git blob) + manifest bytes at head',
                                                'note': 'binary bytes are not hashed here (the API contents read is lossy for them); each sha256 is the manifest claim, backed by the git blob and the manifest',
                                                'backed_by': brefs}
    F = {e['path']: e for e in files}
    off = [e['path'] for e in files if not e['on_brief_file_list'] and e['path'] not in AL]
    unused = [a for a in allowed if not any(e['path'] == a or e['path'].startswith(a) or fnmatch.fnmatchcase(e['path'], a) for e in files)]
    if off:
        discrepancies.append({'what': 'changed files not on the brief file list', 'paths': off, 'source': 'git + brief',
                              'backed_by': [ev('%s.brief.file_list' % UNIT, BR, 'regex', r'\*\*Files \(write only these\):\*\* .*', text=brief.decode(), field='Files (write only these) line'),
                                            ev('%s.changed_files.off_brief' % UNIT, '%s/prfiles.json' % UNIT, 'none_on_list', allowed, off, field='[].filename')]})
    pkt.update(brief_file_list=allowed, gate_receipt_line=gate, launch_receipt_line=launch, prompt_sha256_at_launch=prompt_sha, model=model,
               agent_minutes={'self_reported': C['minutes'][0], 'budget': budget, 'source': 'PR body (self-reported); budget from launch receipt'},
               pr={'number': C['pr'], 'state': pr['state'], 'draft': pr['draft'], 'title': pr['title'], 'base_ref': pr['base']['ref'],
                   'merge_base': BASE, 'ahead_by': cmp['ahead_by'], 'behind_by': cmp['behind_by'], 'changed_files': pr['changed_files'],
                   'additions': adds, 'deletions': dels, 'body_sha256': sha(body.encode()),
                   'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': subj(c)} for c in prc]},
               ci_output_sha256=None, ci_output_note='no CI output file or check run on the PR; test output is self-reported in the PR body',
               changed_files=files,
               file_list_check={'count': len(files), 'expected': C['n_files'], 'pr_files_equal_compare_from_base': True,
                                'off_brief_list': off, 'brief_entries_untouched': unused, 'code_root_prefixes': CODE_ROOTS})
    if UPD:  # v4.1
        pkt['agent_minutes']['source'] = verified['agent_minutes']['source'] if rmin is not None else 'PR body (self-reported; no minutes on result receipt line %d); budget from launch receipt' % RES
        pkt['pr'].update(merge_base=UPD, launch_base=BASE, updated_base=UPD, merge_parents=MERGE_PARENTS, pr_base_sha=pr['base']['sha'])
        pkt['file_list_check'].update(compare_from=UPD)
        pkt.update(launch_base_sha=BASE, updated_base_sha=UPD, merge_parents=MERGE_PARENTS, result_receipt_line=RES)
    if AL:
        pkt['file_list_check'].update(allowance_list=sorted(AL), on_allowance=sorted(p for p in F if p in AL))
    # launch receipt written in a shorter form than the full one (short agent id, no brief=, prompt prefix)
    short, nobrief = agent_tok != C['agent'], 'brief=' not in LL
    if short or nobrief or len(prompt_sha) < 64:
        parts, refs = [], []
        if short:
            parts.append('a short agent id (%s; full id %s)' % (agent_tok, C['agent']))
            refs.append(ev('%s.launch.L%d.agent' % (UNIT, launch), REC, 'regex', r'\| agent=%s \|' % re.escape(agent_tok), text=LL, field='line %d' % launch))
            if C['agent'] in body: refs.append(body_ev('%s.body.full_agent_id' % UNIT, C['agent']))
        if nobrief:
            parts.append('no brief= field')
            refs += [ev('%s.launch.L%d.no_brief_field' % (UNIT, launch), REC, 'regex_absent', r'\| brief=', text=LL, field='line %d' % launch),
                     ev('%s.gate.L%d.brief' % (UNIT, gate), REC, 'contains', 'brief %s' % C['brief8'], text=GL, field='line %d' % gate)]
        if len(prompt_sha) < 64:
            parts.append('the prompt as a %d-hex prefix (%s)' % (len(prompt_sha), prompt_sha))
            refs.append(ev('%s.launch.L%d.prompt_prefix' % (UNIT, launch), REC, 'regex', r'\| prompt=%s \|' % prompt_sha, text=LL, field='line %d' % launch))
        findings.append({'kind': 'receipt_format', 'label': 'checked', 'line': launch, 'source': 'receipts.log', 'backed_by': refs,
                         'text': 'launch receipt line %d has %s%s' % (launch, ', '.join(parts),
                                 '; the brief sha %s is attested by gate line %d instead' % (C['brief8'], gate) if nobrief else '')})
    if 'prompt' in C:  # verified by sha only; bytes read only when the blob's path is not blind-matched
        P = C['prompt']; need(P['sha256'].startswith(prompt_sha), "check failed: P['sha256'].startswith(prompt_sha)")
        mtext = main_file(P['manifest']).decode()
        found = [h for h in re.findall(r'^([0-9a-f]{64}) ', mtext, re.M) if h.startswith(prompt_sha)]
        ppaths = sorted(p for p, (b, _) in M.items() if b == P['git_blob'])
        prefs = [ev('%s.launch.L%d.prompt' % (UNIT, launch), REC, 'contains', 'prompt=%s ' % prompt_sha, text=LL, field='line %d' % launch),
                 ev('%s.gate.L%d.prompt' % (UNIT, gate), REC, 'contains', '| GATE-PASS | %s | %s ' % (UNIT, C['prompt8']), text=GL, field='line %d' % gate),
                 ev('%s.prompt.manifest_sha256' % UNIT, 'main/files/' + P['manifest'], 'equals', [P['sha256']], found,
                    field='64-hex entries starting with %s (the file name on that entry is not emitted)' % prompt_sha),
                 ev('%s.prompt.main_tree_blob' % UNIT, 'main/maintree.json', 'equals', True, bool(ppaths),
                    field='some tree entry has blob %s (path not emitted)' % P['git_blob'])]
        pe = {'sha256': P['sha256'], 'git_blob': P['git_blob'], 'launch_receipt_prefix': prompt_sha, 'manifest': P['manifest'],
              'gate_receipt_line': gate, 'launch_receipt_line': launch, 'main_tree_entries_with_blob': len(ppaths),
              'git_blob_source': 'units entry (sha1 of the prompt bytes, recorded when the launch package was reviewed)'}
        if ppaths and all(BLIND.search(p) for p in ppaths):
            pe.update(path_blind_matched=True, bytes_fetched=False,
                      method='sha only: the prompt path matches the leak guard, so its bytes are not an input and its path is withheld')
        else:
            need(ppaths, 'claim prompt.main_tree_blob is not backed: git blob %s is in no main tree entry' % P['git_blob'], code=3)
            pp = ppaths[0]; pe.update(path=pp, path_blind_matched=False, bytes_fetched=True)
            prefs.append(ev('%s.prompt.bytes_sha256' % UNIT, 'main/files/' + pp, 'equals', P['sha256'], sha(main_file(pp)), field='sha256 of file bytes'))
        verified['prompt_by_sha'] = dict(pe, backed_by=prefs)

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
    BTF = 'base_tree_%s.json' % BB[:8]
    BT = tree(J(BTF)); need(J(BTF)['sha'] == BB, "check failed: J(BTF)['sha'] == BB")
    if UPD: verified['bases']['backed_by'].append(ev('%s.bases.base_tree' % UNIT, BTF, 'equals', UPD, J(BTF)['sha'], field='sha; expected = units updated_base (base content is read here)'))
    RL = ROOT + 'impl/poller/rate_limits.py'; PL = ROOT + 'impl/poller/poller.py'
    def base_file(u, p):
        need(p in BT, 'base tree %s has no entry %s' % (BB[:8], p))
        b = rd(u, 'base', p); need(blob(b) == BT[p][0], 'git blob mismatch: %s/base/%s vs %s' % (u, p, BTF)); return b
    if AL:  # extra paths besides the brief list, each granted on the gate line, constraints checked against the base
        arefs = [ev('%s.gate.L%d.allowance[%d]' % (UNIT, gate, i), REC, 'contains', g, text=GL, field='line %d' % gate)
                 for i, g in enumerate(C['allowance_granted_by'])]
        aents = []
        for p, a in sorted(AL.items()):
            ent = {'path': p, 'constraint': a.get('constraint'), 'in_pr_files': p in F, 'on_brief_file_list': on_brief(p)}
            if a.get('constraint'):
                pat = CONSTRAINTS[a['constraint']]
                old, new = base_file(UNIT, p).decode().split('\n'), head_file(p).decode().split('\n')
                rem, add = [], []
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
                    if op in ('replace', 'delete'): rem += old[i1:i2]
                    if op in ('replace', 'insert'): add += new[j1:j2]
                fid = '%s.allowance.%s' % (UNIT, p.split('/')[-1])
                arefs += [ev(fid + '.removed_lines', HP(p), 'equals', [], rem, field='lines removed versus %s/base/%s (%s)' % (UNIT, p, BB[:8])),
                          ev(fid + '.added_lines_off_constraint', HP(p), 'equals', [], [x for x in add if not re.match(pat, x)],
                             field='added lines versus %s/base/%s not matching %s' % (UNIT, p, pat)),
                          ev(fid + '.added_lines_present', HP(p), 'equals', True, bool(add), field='at least one added line versus the base')]
                ent.update(constraint_pattern=pat, added_lines=add, removed_lines=rem)
            aents.append(ent)
        verified['allowance'] = {'paths': aents, 'granted_by': C['allowance_granted_by'], 'gate_receipt_line': gate,
                                 'source': 'gate receipt + both trees + file bytes at base and head', 'backed_by': arefs}
    sib = C.get('sibling')
    if sib:
        other = sorted(f['filename'] for f in J(sib, 'prfiles.json'))
        need(J(sib, 'pr.json')['head']['sha'] == UNITS[sib]['head'], "check failed: J(sib, 'pr.json')['head']['sha'] == UNITS[sib]['head']")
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

# ---------------- generic checks declared in the units entry (verified{} and findings[])
_ADDED = []
def added_lines():
    if not _ADDED:
        _ADDED.append([x[1:] for f in prf for x in f.get('patch', '').split('\n') if x.startswith('+')])
    return _ADDED[0]
TXT = {'head_contains': 'contains', 'head_regex': 'regex', 'head_regex_absent': 'regex_absent',
       'base_contains': 'contains', 'base_regex_absent': 'regex_absent'}
def jget(v, key):
    for part in key.split('.'):
        v = v.get(part) if isinstance(v, dict) else None
    return v
def dcheck(c):
    k, i = c['kind'], c['id']
    if k == 'use': return dict(EVID[c['ref']])
    if k == 'body_contains': return body_ev(i, c['text'])
    if k == 'brief_contains': return ev(i, BR, 'contains', c['text'], text=brief.decode(), field='file text')
    if k.startswith('head_') and k in TXT: return ev(i, HP(c['path']), TXT[k], c['text'], text=head_file(c['path']).decode(), field='file text')
    if k.startswith('base_') and k in TXT:
        return ev(i, '%s/base/%s' % (UNIT, c['path']), TXT[k], c['text'], text=base_file(UNIT, c['path']).decode(), field='file text at base %s' % BB[:8])
    if k == 'head_json_equals': return ev(i, HP(c['path']), 'equals', c['value'], jget(json.loads(head_file(c['path'])), c['key']), field=c['key'])
    if k in ('json_keys_added', 'json_base_keys_unchanged'):
        b, h = json.loads(base_file(UNIT, c['path'])), json.loads(head_file(c['path']))
        if k == 'json_keys_added':
            return ev(i, HP(c['path']), 'equals', sorted(c['keys']), sorted(set(h) - set(b)), field='top-level keys at head not in %s/base/%s (%s)' % (UNIT, c['path'], BB[:8]))
        return ev(i, HP(c['path']), 'equals', [], sorted(x for x in b if x not in h or h[x] != b[x]), field='top-level keys of %s/base/%s removed or changed at head' % (UNIT, c['path']))
    if k == 'blob_unchanged':
        sel = sorted(p for p in set(BT) | set(H) if on_list(p, c['paths'])); need(sel, 'check failed: sel', c['paths'])
        return ev(i, '%s/headtree.json' % UNIT, 'equals', {p: BT.get(p, (None,))[0] for p in sel}, {p: H.get(p, (None,))[0] for p in sel},
                  field='tree entry shas at head %s; expected = %s' % (HEAD[:8], BTF))
    if k == 'pr_files_none_on_list': return ev(i, '%s/prfiles.json' % UNIT, 'none_on_list', c['paths'], names, field='[].filename')
    if k == 'added_lines_regex_absent':
        return ev(i, '%s/prfiles.json' % UNIT, 'regex_absent', c['text'], text='\n'.join(added_lines()), field='added (+) lines of [].patch')
    if k == 'added_lines_complete':
        return ev(i, '%s/prfiles.json' % UNIT, 'equals', adds, len(added_lines()), field='count of added (+) lines in [].patch; expected = PR additions')
    if k == 'receipt_contains':
        need(c.get('line') in ('gate', 'launch'), 'units entry for %s: check %s receipt_contains line must be "gate" or "launch"' % (UNIT, i))
        n = {'gate': gate, 'launch': launch}[c['line']]; return ev(i, REC, 'contains', c['text'], text=L(n), field='line %d' % n)
    if k == 'main_file_sha256': return ev(i, 'main/files/' + c['path'], 'startswith', c['prefix'], sha(main_file(c['path'])), field='sha256 of file bytes')
    die(2, 'units entry for %s: unknown check kind %r' % (UNIT, k))
for name, d in sorted(C.get('verified', {}).items()):
    verified[name] = dict(d.get('fields', {}), backed_by=[dcheck(c) for c in d['checks']])
def base_check_holds(c):
    """v4.1: evaluate a base_contains / base_regex_absent check at updated_base without registering it."""
    if c['path'] not in BT: return False
    t = base_file(UNIT, c['path']).decode()
    return c['text'] in t if c['kind'] == 'base_contains' else re.search(c['text'], t, re.M) is None
def unbacked_at_updated_base(d, bad):
    """v4.1: a finding whose base-content checks fail at updated_base -> a backed discrepancy."""
    refs = []
    for c in bad:
        if c['path'] not in BT:
            refs.append(ev(c['id'] + '.path_absent_at_updated_base', BTF, 'equals', False, False, field='tree has an entry %s' % c['path']))
        elif c['kind'] == 'base_contains':
            refs.append(ev(c['id'] + '.absent_at_updated_base', '%s/base/%s' % (UNIT, c['path']), 'not_contains', c['text'], text=base_file(UNIT, c['path']).decode(), field='file text at base %s' % U8))
        else:
            refs.append(ev(c['id'] + '.present_at_updated_base', '%s/base/%s' % (UNIT, c['path']), 'regex', c['text'], text=base_file(UNIT, c['path']).decode(), field='file text at base %s' % U8))
    refs += [dcheck(c) for c in d['backed_by'] if c not in bad]
    discrepancies.append({'what': 'finding not backed at updated_base %s: check(s) %s do not hold there (they were written against launch base %s)' % (U8, ', '.join(c['id'] for c in bad), BASE[:8]),
                          'finding_text': d['text'], 'finding_label': d.get('label', 'self-reported'), 'finding_kind': d.get('kind', 'deviation'),
                          'finding_source': d.get('source', 'PR #%d body (head %s)' % (C['pr'], HEAD[:8])),
                          'launch_base': BASE, 'updated_base': UPD,
                          'unbacked_checks': [{'id': c['id'], 'kind': c['kind'], 'path': c['path'], 'text': c['text']} for c in bad],
                          'source': 'units entry finding + git at updated_base', 'backed_by': refs})
for d in C.get('findings', []):
    _bad = [c for c in d['backed_by'] if c['kind'] in ('base_contains', 'base_regex_absent') and not base_check_holds(c)] if UPD else []
    if _bad:
        unbacked_at_updated_base(d, _bad); continue
    refs = [dcheck(c) for c in d['backed_by']]
    if d.get('label', 'self-reported') == 'self-reported' and 'source' not in d:
        sr(d['text'], refs, **d.get('extra', {}))
    else:
        need('source' in d, 'units entry for %s: finding %r has label %r and needs a source' % (UNIT, d.get('text', '')[:60], d.get('label')))
        findings.append({'kind': d.get('kind', 'deviation'), 'label': d.get('label', 'self-reported'), 'text': d['text'],
                         'source': d['source'], 'backed_by': refs, **d.get('extra', {})})

# ---------------- redo: commits pushed after a FAIL verdict (only when the unit settings name one)
R = C.get('redo')
if R:
    F8 = R['from_head'][:8]; RD = '%s/redo/' % UNIT
    rc, ft = J(UNIT, 'redo', 'compare.json'), J(UNIT, 'redo', 'fromtree.json')
    FT = tree(ft); need(ft['sha'] == R['from_head'] and not ft.get('truncated'), "check failed: ft['sha'] == R['from_head'] and not ft.get('truncated')")
    pcs = [c['sha'] for c in prc]; need(R['from_head'] in pcs, "check failed: R['from_head'] in pcs")
    need(rc['base_commit']['sha'] == R['from_head'] and rc['commits'][-1]['sha'] == HEAD and rc['behind_by'] == 0, "check failed: rc['base_commit']['sha'] == R['from_head'] and rc['commits'][-1]['sha'] == HEAD and rc['behind_by'] == 0")
    rnames = sorted(f['filename'] for f in rc['files'])
    radds, rdels = sum(f['additions'] for f in rc['files']), sum(f['deletions'] for f in rc['files'])
    tdiff = sorted(p for p in set(FT) | set(H) if FT.get(p, (None,))[0] != H.get(p, (None,))[0])
    rrefs = [ev('%s.redo.compare.files' % UNIT, RD + 'compare.json', 'equals', sorted(R['files']), rnames, field='files[].filename (compare %s...%s)' % (F8, HEAD[:8])),
             ev('%s.redo.compare.adds_dels' % UNIT, RD + 'compare.json', 'equals', list(R['adds_dels']), [radds, rdels], field='sum of files[].additions, files[].deletions'),
             ev('%s.redo.compare.commits' % UNIT, RD + 'compare.json', 'equals', pcs[pcs.index(R['from_head']) + 1:], [c['sha'] for c in rc['commits']], field='commits[].sha; expected = PR commits after %s' % F8),
             ev('%s.redo.tree_diff' % UNIT, '%s/headtree.json' % UNIT, 'equals', sorted(R['files']), tdiff, field='paths whose blob differs between %sfromtree.json (%s) and headtree.json (%s)' % (RD, F8, HEAD[:8]))]
    fixes, new_tests = [], []
    for p, pats in sorted(R['fix_patterns'].items()):
        new = head_file(p).decode(); ob = rd(UNIT, 'redo', 'from', p); need(blob(ob) == FT[p][0], 'check failed: blob(ob) == FT[p][0]', p); old = ob.decode()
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
            d = next((d for d in discrepancies if d.get('names') == IMPORT_EXTRA), None)
            need(d is not None, 'carry-forward: no discrepancy lists the imported names %s' % IMPORT_EXTRA)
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
    if (p.get('main_tip_check') or {}).get('backed_by'): yield 'main_tip_check', p['main_tip_check']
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
