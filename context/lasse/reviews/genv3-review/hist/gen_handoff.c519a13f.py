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
Optional leak guard, not a content source: $HANDOFF_BLIND_PATTERNS or /workspace/handoff-gen/blind_patterns.txt
(one case-insensitive substring per whitespace-separated token); generation fails if the packet matches."""
import ast, fnmatch, hashlib, json, os, re, sys

UNIT, GEN_AT = sys.argv[1], sys.argv[2]
assert re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', GEN_AT), 'GENERATED_AT must be UTC Z form, e.g. 2026-10-25T19:50:00Z'
IN = os.environ.get('HANDOFF_INPUTS', '/workspace/handoff-gen/inputs')
OUT = sys.argv[3] if len(sys.argv) > 3 else '/workspace/%s-handoff' % UNIT.lower()
GUARD = os.environ.get('HANDOFF_BLIND_PATTERNS', '/workspace/handoff-gen/blind_patterns.txt')
BASE = '17a25fc68333aa7c0057b95dc0b89f173a3a3f66'
ROOT = 'mvp/meta-ai-v0/'
GEN_PATH = 'audit/tools/gen_handoff.py'

UNITS = {
 'U5': dict(track='v1', pr=25, head='cee61825beb420a1b48129f22e508e6969a9a28c', branch='cursor/u5-v1-baseline-qa-v2-before-set-f003',
            base='764d3b301e4a4226d19a2937c380df974dd2e386', agent='bc-db3c9c2b-cb56-5bbe-aa5b-2a477fb3f003',
            brief='audit/phase1/U5_BRIEF.md', brief8='2c3443ad',
            pick=r'\| unit=U5 \||\| U5_BRIEF \||\| U5 PR #25 |U5_handoff\.json'),
 'B1': dict(track='v2', pr=27, head='97514858582cd70133cf20cecfa7cbbbc8f53b6e', branch='cursor/v2-b1-embedding-cache', base=BASE,
            agent='bc-5fbca13f-8836-50f2-90f1-4ac894e758bd', brief='spec/briefs/B1.md', brief8='78a9b8cd', prompt8='50f988dd',
            n_files=6, adds_dels=(8718, 0), minutes=(10, 45)),
 'A2a': dict(track='v2', pr=28, head='40ce0ccb167b5eb64e4bd6c0300fcc7f92547feb', branch='cursor/v2-a2a-ingest-arxiv-hf', base=BASE,
            agent='bc-0792ae66-b947-5f57-88ae-0fd6caf64377', brief='spec/briefs/A2a.md', brief8='73a54a9b', prompt8='bd4afc0d',
            n_files=8, adds_dels=(958, 4), minutes=(12, 60), sibling='A2b'),
 'A2b': dict(track='v2', pr=29, head='ab023a2a40185ecfa886f8b48ee68bf9951b52ca', branch='cursor/v2-a2b-repo-links', base=BASE,
            agent='bc-74c7a887-5577-52d2-b518-0820281a77c3', brief='spec/briefs/A2b.md', brief8='42b6ab6d', prompt8='dd047c07',
            n_files=14, adds_dels=(1913, 0), minutes=(12, 60), sibling='A2a'),
}
C = UNITS[UNIT]
for u, c in UNITS.items():
    if c['track'] == 'v2':
        c.setdefault('pick', r'\| unit=%s \||\| GATE-[A-Z]+ \| %s \||\| %s PR #%d ' % (u, u, u, c['pr']))

sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
rd = lambda *p: open(os.path.join(IN, *p), 'rb').read()
J = lambda *p: json.loads(rd(*p))
tree = lambda t: {e['path']: (e['sha'], e.get('size')) for e in t['tree'] if e['type'] == 'blob'}
subj = lambda c: c['commit']['message'].split('\n')[0]

# ---------------- main: receipts + tree
mt, mc = J('main', 'maintree.json'), J('main', 'headcommit.json')
MAIN = mt['sha']; assert mc['sha'] == MAIN and not mt.get('truncated')
M = tree(mt)
def main_file(p):
    b = rd('main', 'files', p); assert blob(b) == M[p][0], p; return b
rec = rd('main', 'receipts.log'); assert blob(rec) == M['audit/receipts.log'][0]
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
pick = [n for n, s in enumerate(lines, 1) if re.search(C['pick'], s)]

# ---------------- PR facts
pr, prc, ht = J(UNIT, 'pr.json'), J(UNIT, 'prcommits.json'), J(UNIT, 'headtree.json')
H = tree(ht); HEAD = ht['sha']; assert not ht.get('truncated')
assert HEAD == C['head'] == pr['head']['sha'] == prc[-1]['sha'] and pr['number'] == C['pr'] and pr['head']['ref'] == C['branch']
body = pr['body'] or ''
dates = [mc['commit']['committer']['date']] + [c['commit']['committer']['date'] for c in prc]
assert GEN_AT >= max(dates), 'GENERATED_AT %s precedes an input commit (%s)' % (GEN_AT, max(dates))
def head_file(p, u=UNIT):
    b = rd(u, 'head', p); assert blob(b) == tree(J(u, 'headtree.json'))[p][0], p; return b

findings, discrepancies, verified, CODE_IDS = [], [], {}, set()
def sr(text, **kw):
    findings.append({'kind': 'deviation', 'label': 'self-reported', 'text': text, 'source': 'PR #%d body (head %s)' % (C['pr'], HEAD[:8]), **kw})

pkt = {'schema': 'fleet-handoff/1.0', 'direction': 'outbound', 'generated_at': GEN_AT, 'unit': UNIT,
       'generated_by': GEN_PATH, 'generator_sha256': sha(open(os.path.abspath(__file__), 'rb').read()),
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

# ---------------- receipt verdicts for this PR without a later CONFIRM
for n, s in enumerate(lines, 1):
    mm = re.match(r'.*\| FAIL \| %s PR #%d (\w+) \|' % (re.escape(UNIT), C['pr']), s)
    if mm and not any('| CONFIRM | %s PR #%d ' % (UNIT, C['pr']) in t for t in lines[n:]):
        on_head = HEAD.startswith(mm.group(1))
        findings.append({'kind': 'verdict_fail', 'line': n, 'sha256': sha(s.encode()), 'text': s, 'against_head': mm.group(1),
                         'status': 'open; names the current head, no CONFIRM after it' if on_head else
                                   'open; head %s pushed after it, no CONFIRM after it' % HEAD[:8], 'source': 'receipts.log'})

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
            discrepancies.append({'what': '%s sha256 != receipt %d' % (what, result), 'receipt': claim, 'actual': got, 'source': 'receipts + git'})
    if not re.search(r'\| head=%s ' % HEAD[:8], L(result)):
        discrepancies.append({'what': 'receipt %d head is not the PR head' % result, 'pr_head': HEAD[:8], 'source': 'receipts + git'})
    gaps = re.search(r'\| gaps=([^|]*?) \|', L(result)).group(1).split(', ')
    notes = {g['unit'] + '.json': g for g in U['unit_json_presence']['gaps']}
    for g in gaps:
        f = {'kind': 'self_reported_gap', 'label': 'self-reported', 'gap': g, 'receipt_line': result, 'source': 'receipts.log line %d' % result}
        k = g.split(' ')[0]
        if k in notes: f.update(expected=notes[k]['expected'], note=notes[k]['note'], also_in='audit/data/U5.json@%s unit_json_presence.gaps' % HEAD[:8])
        if k == 'card-flag-notice':
            cf = next(x for x in U['screenshot_set']['gaps'] if x['state'] == 'card-flag-notice')
            f.update(note=cf['note'], also_in='audit/data/U5.json@%s screenshot_set.gaps' % HEAD[:8])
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
    on_brief = lambda p: any(p == a or (a.endswith('/') and p.startswith(a)) or ('*' in a and fnmatch.fnmatchcase(p, a)) for a in allowed)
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
    if off: discrepancies.append({'what': 'changed files not on the brief file list', 'paths': off, 'source': 'git + brief'})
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
    BT = tree(J('base_tree_17a25fc6.json')); assert J('base_tree_17a25fc6.json')['sha'] == BASE
    RL = ROOT + 'impl/poller/rate_limits.py'; PL = ROOT + 'impl/poller/poller.py'
    def base_file(u, p):
        b = rd(u, 'base', p); assert blob(b) == BT[p][0], p; return b
    sib = C.get('sibling')
    if sib:
        other = sorted(f['filename'] for f in J(sib, 'prfiles.json'))
        assert J(sib, 'pr.json')['head']['sha'] == UNITS[sib]['head']
        pkt['cross_check'] = {'other_unit': sib, 'other_pr': UNITS[sib]['pr'], 'other_head': UNITS[sib]['head'],
                              'changed_file_overlap': sorted(set(names) & set(other)), 'source': 'PR files API for both PRs'}
        assert pkt['cross_check']['changed_file_overlap'] == []

if UNIT == 'B1':
    POOL = '427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa'
    VEC = '7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42'
    idx = json.loads(head_file('audit/data/B1/index.json'))
    test = head_file(ROOT + 'impl/recommender/tests/test_embeddings.py').decode(); emb = head_file(ROOT + 'impl/recommender/embeddings.py').decode()
    vp = 'audit/data/B1/vectors.f32'
    assert F['audit/data/B1/pool.json']['sha256'] == POOL == idx['pool_sha256'] and POOL in test and H['audit/data/B1/pool.json'][0] == M['audit/data/U7r3/pool.json'][0]
    assert idx['file_sha256'] == VEC and VEC in body and H[vp][1] == len(idx['ids']) * idx['dim'] * 4
    assert 'vectors.f32 sha256 does not match index.file_sha256' in emb
    verified['pool_json'] = {'path': 'audit/data/B1/pool.json', 'sha256': POOL, 'matches_expected': True,
        'same_git_blob_as_main': 'audit/data/U7r3/pool.json', 'also_recorded_in': ['audit/data/B1/index.json pool_sha256', 'test_embeddings.py POOL_SHA256']}
    verified['vectors_f32'] = {'path': vp, 'git_blob': H[vp][0], 'size': H[vp][1], 'size_equals_ids_x_dim_x_4': True, 'ids': len(idx['ids']), 'dim': idx['dim'],
        'recorded_sha256': VEC, 'recorded_in': ['audit/data/B1/index.json file_sha256', 'PR #27 body'], 'records_agree': True,
        'direct_sha256_of_bytes': None, 'direct_note': 'not computed: the API contents read returns binary as lossy text; Embeddings.load checks file_sha256 at load time'}
    sr('ensure rewrites the cache to keep ascending id order, though the brief says append', brief_says='embeds misses only, appends them, rewrites the index')
    assert 'FLAG = "rec_v3"' in emb and '_require_flag()' in emb
    sr('ensure/ensure_store are gated on rec_v3, but load/vector are not')
    assert '@pytest.mark.slow' in test and 'PytestUnknownMarkWarning' in body
    sr("the 'slow' pytest marker is not registered", evidence='PR body test output shows 1 PytestUnknownMarkWarning')
    assert 'malteos/scincl' in emb
    sr('the active_adapters assert is skipped only on the SciNCL fallback (malteos/scincl)')

if UNIT == 'A2a':
    man_b = head_file('audit/data/A2a/manifest.json'); man = json.loads(man_b); rl = head_file('audit/data/A2a/run_log_sample.jsonl')
    assert sha(rl) == man['artifacts']['run_log_sample.jsonl']['sha256'] and man['base_sha'] == BASE and man['brief_sha256'] == sha(brief) and man['unit'] == 'A2a'
    verified['manifest_json'] = {'path': 'audit/data/A2a/manifest.json', 'sha256': sha(man_b), 'base_sha_matches': True, 'brief_sha256_matches': True, 'gaps': man['gaps']}
    verified['run_log_sample_jsonl'] = {'path': 'audit/data/A2a/run_log_sample.jsonl', 'sha256': sha(rl), 'matches_manifest': True,
        'lines': len(rl.decode().strip().split('\n')), 'ran_at_utc': man['live_run']['ran_at_utc'], 'exit_code': man['live_run']['exit_code']}
    api = {}
    for p in (RL, PL):
        ob, nb = base_file('A2a', p), head_file(p); o, n = pub(ob.decode()), pub(nb.decode())
        api[p] = {'base_sha256': sha(ob), 'base_git_blob': blob(ob), 'public_names_at_base': sorted(o), 'removed_or_renamed': sorted(set(o) - set(n)),
                  'added': sorted(set(n) - set(o)), 'signature_changes': {k: {'base': o[k], 'head': n[k]} for k in o if k in n and o[k] != n[k]}}
        CODE_IDS.update(api[p]['public_names_at_base'] + api[p]['added'] + list(api[p]['signature_changes']))
    assert api[RL]['removed_or_renamed'] == [] and api[RL]['signature_changes'] == {}
    verified['public_api_vs_base'] = api
    rl_t = rl.decode()
    sr('HF-only papers are stored as provisional v1, and arXiv overrides them',
       evidence='run_log_sample.jsonl HF assumptions[]' if 'HF-only papers are stored as provisional version 1' in rl_t else None)
    sr('the HF `date` query param is not verified in V0', evidence='run_log_sample.jsonl HF assumptions[]' if "UNVERIFIED in V0: daily_papers 'date'" in rl_t else None)
    sr('a failed source writes an extra `error` key to its run-log line')
    sr('CLI defaults are arXiv 5 / HF 1; the brief gave none')
    sr('poller.py has a retry-spacing change (send time stamped before the fetcher call)',
       poller_py_on_brief_file_list=F[PL]['on_brief_file_list'], poller_py_change={'additions': F[PL]['additions'], 'deletions': F[PL]['deletions']})
    assert F[PL]['on_brief_file_list']

if UNIT == 'A2b':
    man_b = head_file('audit/data/A2b/manifest.json'); man = json.loads(man_b)
    for k, v in man['files'].items():
        assert F['audit/data/A2b/' + k]['sha256'] == v['sha256'] and H['audit/data/A2b/' + k][1] == v['bytes'], k
    assert man['base_sha'] == BASE and man['brief']['sha256'] == sha(brief) and prc[0]['sha'].startswith(man['code_commit']) and man['unit'] == 'A2b'
    rl = head_file('audit/data/A2b/run_log_sample.jsonl')
    verified['manifest_json'] = {'path': 'audit/data/A2b/manifest.json', 'sha256': sha(man_b), 'base_sha_matches': True, 'brief_sha256_matches': True,
        'code_commit_matches': prc[0]['sha'], 'files_hashes_match': sorted(man['files']), 'gaps_count': len(man['gaps'])}
    verified['run_log_sample_jsonl'] = {'path': 'audit/data/A2b/run_log_sample.jsonl', 'sha256': sha(rl), 'matches_manifest': True,
        'sources': [json.loads(x)['source'] for x in rl.decode().strip().split('\n')], 'run_id': man['live_run']['run_id']}
    # rate_limits.py untouched: not in the PR/compare file lists, and the head blob equals the 17a25fc6 blob
    assert RL not in names and H[RL][0] == BT[RL][0]
    imports = {}
    for p in names:
        if p.endswith('.py'):
            for n in ast.walk(ast.parse(head_file(p).decode())):
                if isinstance(n, ast.ImportFrom) and n.module in ('impl.poller.rate_limits', 'impl.poller.poller'):
                    imports.setdefault(n.module, set()).update(a.name for a in n.names)
    a2a_rl, a2a_pl = pub(head_file(RL, 'A2a').decode()), pub(head_file(PL, 'A2a').decode())
    base_rl = set(pub(base_file('A2a', RL).decode()))
    rl_imp = sorted(imports.get('impl.poller.rate_limits', ())); pl_imp = sorted(imports.get('impl.poller.poller', ()))
    CODE_IDS.update(rl_imp + pl_imp)
    brief_imp = re.search(r'`impl/poller/rate_limits\.py` \(import only: ([^)]*)\)', brief.decode()).group(1)
    brief_imp = sorted(re.findall(r'`(\w+)`', brief_imp))
    verified['rate_limits_untouched'] = {'path': RL, 'in_pr_files': False, 'head_git_blob': H[RL][0], 'base_git_blob': BT[RL][0], 'unchanged': True}
    verified['imports_from_a2a_files'] = {
        'rate_limits_names_imported': rl_imp, 'all_exist_at_base': all(x in base_rl for x in rl_imp),
        'all_exist_at_A2a_head': all(x in a2a_rl for x in rl_imp), 'A2a_head': UNITS['A2a']['head'],
        'brief_import_only_list': brief_imp, 'imported_but_not_on_brief_list': sorted(set(rl_imp) - set(brief_imp)),
        'poller_names_imported': pl_imp, 'poller_names_exist_at_A2a_head': all(x in a2a_pl for x in pl_imp),
        'source': 'ast over A2b .py files at %s; rate_limits.py/poller.py at 17a25fc6 and A2a head' % HEAD[:8]}
    assert verified['imports_from_a2a_files']['all_exist_at_base'] and verified['imports_from_a2a_files']['all_exist_at_A2a_head']
    extra = verified['imports_from_a2a_files']['imported_but_not_on_brief_list']
    if extra:
        discrepancies.append({'what': "links.py imports rate_limits names beyond the brief's 'import only' list", 'names': extra,
                              'brief_list': brief_imp, 'impact': 'none on A2a: each name exists at 17a25fc6 and at A2a head', 'source': 'git + brief'})
    a2b_defs = {}
    for p in names:
        if p.endswith('.py') and p.startswith(ROOT + 'impl/poller/') and '/tests/' not in p:
            a2b_defs.update({k: p for k in pub(head_file(p).decode()) if '.' not in k})
    a2a_added = set(pub(head_file(RL, 'A2a').decode())) - base_rl
    pkt['cross_check']['same_name_defined_by_both'] = [{'name': k, 'A2b_module': a2b_defs[k], 'A2a_module': RL} for k in sorted(a2a_added & set(a2b_defs))]
    pkt['cross_check']['note'] = 'separate modules, so no file overlap; a later merge keeps both definitions'
    CODE_IDS.update(a2a_added & set(a2b_defs))
    G = man['gaps']
    def gi(s): return next('audit/data/A2b/manifest.json gaps[%d]' % i for i, g in enumerate(G) if s in g)
    sr('keyless S2 returned 429, so there is no S2 data in the live log', also_in=gi('answered 429'))
    sr('the 301 rename path is tested offline only', also_in=gi('301 rename path is covered only by the offline test'))
    sr('the HF per-paper endpoint is not verified in V0', also_in=gi('not a V0-verified source'))
    sr('the HF, OpenAlex and S2 caps are ASSUMPTIONs', also_in=[gi('HF Papers limits are UNVERIFIED'), gi('OpenAlex keyless daily budget is UNVERIFIED')])
    sr('dead GitHub links are re-fetched every run', also_in=gi('dead link costs one GitHub request on every run'))
    sr('the A2a run-log shape is quoted from the A2a brief but was never run against A2a code', also_in=gi('not exercised together with A2a code'))
    assert 'scipy' in body
    sr('3 backend test files were not collected because scipy is missing')

pkt.update(open_findings=findings, discrepancies=discrepancies, verified=verified,
           main_commit={'sha': MAIN, 'subject': subj(mc), 'committer_date': mc['commit']['committer']['date']},
           receipts_log={'ref': 'main@' + MAIN, 'sha256': sha(rec), 'git_blob': M['audit/receipts.log'][0], 'lines': len(lines) - (lines[-1] == '')},
           receipts=[{'line': n, 'sha256': sha(L(n).encode()), 'text': L(n)} for n in pick if n != plan_line or plan_text_emitted],
           receipts_source='audit/receipts.log@main@%s lines %s' % (MAIN, ','.join(map(str, pick))))
out = (json.dumps(pkt, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()

if os.path.exists(GUARD):
    BLIND = re.compile('|'.join(map(re.escape, open(GUARD).read().split())), re.I)
    scan = out.decode()
    for k in sorted(CODE_IDS, key=len, reverse=True): scan = scan.replace('"%s"' % k, '""')  # exact Python identifiers only
    hit = BLIND.search(scan)
    assert not hit, 'leak guard: ' + scan[max(0, hit.start() - 80):hit.end() + 40]
    print('leak guard ok; exempt identifiers:', sorted(k for k in CODE_IDS if BLIND.search(k)), file=sys.stderr)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, UNIT + '_handoff.json'), 'wb').write(out)
print(UNIT, sha(out), GEN_AT, 'receipts', pick, 'findings', len(findings), 'discrepancies', len(discrepancies))
