#!/usr/bin/env python3
"""Outbound fleet-handoff/1.0 packet for a v2 unit PR (PLAN.md line 65), generalized from gen_u5_handoff.py
(which follows audit/tools/gen_u2b2_handoff.py on main). Usage: gen_v2_outbound_handoff.py UNIT GENERATED_AT
Inputs, fetched read-only via the cursor-github connector and blob-verified here, live in UNIT_INPUTS
(default per unit below): maintree.json, commits.json, receipts.log, PLAN_V2_TRACK.md, <unit>.md (brief),
pr.json, prcommits.json, prfiles.json, compare.json (17a25fc6...head), headtree.json, the PR's text files, blind_patterns.txt.
Receipts are verbatim lines picked by rule; output is a pure function of inputs (no clock read)."""
import ast, hashlib, json, os, re, sys
UNIT, GEN_AT = sys.argv[1], sys.argv[2]
CFG = {
 'B1': dict(src='/workspace/b1-src', out='/workspace/b1-handoff', pr=27, head='97514858582cd70133cf20cecfa7cbbbc8f53b6e',
            branch='cursor/v2-b1-embedding-cache', agent='bc-5fbca13f-8836-50f2-90f1-4ac894e758bd', brief8='78a9b8cd', prompt8='50f988dd',
            n_files=6, adds_dels=None),
 'A2a': dict(src='/workspace/a2a-src', out='/workspace/a2a-handoff', pr=28, head='40ce0ccb167b5eb64e4bd6c0300fcc7f92547feb',
            branch='cursor/v2-a2a-ingest-arxiv-hf', agent='bc-0792ae66-b947-5f57-88ae-0fd6caf64377', brief8='73a54a9b', prompt8='bd4afc0d',
            n_files=8, adds_dels=(958, 4)),
}[UNIT]
BASE = '17a25fc68333aa7c0057b95dc0b89f173a3a3f66'; ROOT = 'mvp/meta-ai-v0/'
S = os.environ.get('UNIT_INPUTS', CFG['src'])
rd = lambda f: open(os.path.join(S, f), 'rb').read()
J = lambda f: json.loads(rd(f))
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
BLIND = re.compile('|'.join(map(re.escape, rd('blind_patterns.txt').decode().split())), re.I)

mt, ht, commits = J('maintree.json'), J('headtree.json'), J('commits.json')
pr, prc, prf, cmp = J('pr.json'), J('prcommits.json'), J('prfiles.json'), J('compare.json')
m = {e['path']: e['sha'] for e in mt['tree'] if e['type'] == 'blob'}
h = {e['path']: (e['sha'], e.get('size')) for e in ht['tree'] if e['type'] == 'blob'}
MAIN, HEAD = mt['sha'], ht['sha']
assert commits[0]['sha'] == MAIN and not mt.get('truncated') and not ht.get('truncated')
assert HEAD == CFG['head'] == pr['head']['sha'] == prc[-1]['sha'] and pr['number'] == CFG['pr'] and pr['head']['ref'] == CFG['branch']
assert cmp['merge_base_commit']['sha'] == BASE and cmp['behind_by'] == 0 and cmp['ahead_by'] == len(prc)

# receipts (main)
rec = rd('receipts.log'); assert blob(rec) == m['audit/receipts.log']
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
u = re.escape(UNIT)
pick = [n for n, s in enumerate(lines, 1) if re.search(r'\| unit=%s \||\| GATE-[A-Z]+ \| %s \||\| %s PR #%d ' % (u, u, u, CFG['pr']), s)]
for n in pick: assert not BLIND.search(L(n)), n
gate = [n for n in pick if re.search(r'\| GATE-PASS \| %s \| %s ' % (u, CFG['prompt8']), L(n))][-1]
launch = [n for n in pick if 'phase=launch' in L(n)][-1]
LL = L(launch)
assert CFG['agent'] in LL and 'base=17a25fc6' in LL and 'branch=' + CFG['branch'] in LL and 'brief=' + CFG['brief8'] in LL
prompt_sha = re.search(r'\| prompt=([0-9a-f]{64}) ', LL).group(1); assert prompt_sha.startswith(CFG['prompt8'])
model = re.search(r'\| model=([^|]+?) \|', LL).group(1)
budget = int(re.search(r'\| budget=(\d+)', LL).group(1))

# plan + brief (main)
track = rd('PLAN_V2_TRACK.md'); assert blob(track) == m['audit/phase1/PLAN_V2_TRACK.md']
plan_line = next(n for n, s in enumerate(lines, 1) if 'PLAN_V2_TRACK.md v2.3 FROZEN sha256=' + sha(track) in s)
assert not BLIND.search(L(plan_line))
bp = 'spec/briefs/%s.md' % UNIT; brief = rd(UNIT + '.md'); assert blob(brief) == m[bp] and sha(brief).startswith(CFG['brief8'])
assert h[bp][0] == m[bp]  # brief unchanged on the PR head
flist = re.search(r'\*\*Files \(write only these\):\*\* (.*)', brief.decode()).group(1)
allowed = [(ROOT + p if p.startswith('impl/') else p) for p in re.findall(r'`([^`]+)`', flist)]
on_brief = lambda p: any(p == a or (a.endswith('/') and p.startswith(a)) for a in allowed)

# changed files: PR files API == compare(17a25fc6...head), each fetched at head and hashed
names = sorted(f['filename'] for f in prf)
assert names == sorted(f['filename'] for f in cmp['files']) and len(names) == CFG['n_files'] == pr['changed_files']
adds, dels = sum(f['additions'] for f in prf), sum(f['deletions'] for f in prf)
assert (adds, dels) == (pr['additions'], pr['deletions']) and (CFG['adds_dels'] in (None, (adds, dels)))
files, BIN = [], {}
for f in sorted(prf, key=lambda f: f['filename']):
    p = f['filename']; gb, size = h[p]; assert gb == f['sha']
    local = os.path.join(S, os.path.basename(p))
    ent = {'path': p, 'status': f['status'], 'additions': f['additions'], 'deletions': f['deletions'], 'git_blob': gb, 'size': size, 'on_brief_file_list': on_brief(p)}
    if p.endswith('.f32'):
        ent['sha256'] = None; ent['sha256_note'] = 'binary: connector returns lossy text, bytes not hashable here; see verified.vectors_f32'
        BIN[p] = ent
    else:
        b = open(local, 'rb').read(); assert blob(b) == gb, p; ent['sha256'] = sha(b)
    files.append(ent)
assert all(e['on_brief_file_list'] for e in files)
F = {e['path']: e for e in files}
body = pr['body'] or ''
mins = re.search(r'about (\d+) of (?:the )?(\d+)', body)

verified, findings = {}, []
CODE_IDS = set()  # exact Python identifiers (from ast) exempted from the blind guard, e.g. SEARCH_PER_MINUTE / fetch_page contain 'H_P'/'h_p'
def sr(text, **kw):
    findings.append({'kind': 'deviation', 'label': 'self-reported', 'text': text, 'source': 'PR #%d body (head %s)' % (CFG['pr'], HEAD[:8]), **kw})

if UNIT == 'B1':
    POOL = '427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa'
    VEC = '7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42'
    idx = J('index.json'); pool_e = F['audit/data/B1/pool.json']; vec_p = 'audit/data/B1/vectors.f32'
    test = rd('test_embeddings.py').decode(); emb = rd('embeddings.py').decode()
    assert pool_e['sha256'] == POOL and pool_e['git_blob'] == m['audit/data/U7r3/pool.json'] and idx['pool_sha256'] == POOL and POOL in test
    n_ids, dim = len(idx['ids']), idx['dim']
    assert idx['file_sha256'] == VEC and VEC in body and h[vec_p][1] == n_ids * dim * 4 and n_ids == 356 and dim == 768
    verified['pool_json'] = {'path': 'audit/data/B1/pool.json', 'sha256': POOL, 'matches_expected': True,
        'same_git_blob_as_main': 'audit/data/U7r3/pool.json', 'also_recorded_in': ['audit/data/B1/index.json pool_sha256', 'test_embeddings.py POOL_SHA256']}
    verified['vectors_f32'] = {'path': vec_p, 'git_blob': h[vec_p][0], 'size': h[vec_p][1], 'size_equals_ids_x_dim_x_4': True,
        'recorded_sha256': VEC, 'recorded_in': ['audit/data/B1/index.json file_sha256', 'PR #27 body'], 'records_agree': True,
        'direct_sha256_of_bytes': None, 'direct_note': 'not computed: the connector returns binary files as lossy text; Embeddings.load checks file_sha256 at load time (embeddings.py)'}
    assert 'vectors.f32 sha256 does not match index.file_sha256' in emb
    sr('ensure rewrites the cache to keep ascending id order, though the brief says append', brief_says='embeds misses only, appends them, rewrites the index')
    assert '_require_flag()' in emb and 'FLAG = "rec_v3"' in emb
    sr('ensure/ensure_store are gated on rec_v3, but load/vector are not')
    assert '@pytest.mark.slow' in test and 'PytestUnknownMarkWarning' in body
    sr("the 'slow' pytest marker is not registered", evidence='PR body test output shows 1 PytestUnknownMarkWarning')
    assert 'malteos/scincl' in emb
    sr('the active_adapters assert is skipped only on the SciNCL fallback (malteos/scincl)')

if UNIT == 'A2a':
    man_b = rd('manifest.json'); man = json.loads(man_b); rl = rd('run_log_sample.jsonl')
    assert sha(rl) == man['artifacts']['run_log_sample.jsonl']['sha256'] == F['audit/data/A2a/run_log_sample.jsonl']['sha256']
    assert man['base_sha'] == BASE and man['brief_sha256'] == sha(brief) and man['unit'] == 'A2a'
    verified['manifest_json'] = {'path': 'audit/data/A2a/manifest.json', 'sha256': sha(man_b), 'base_sha_matches': True, 'brief_sha256_matches': True, 'gaps': man['gaps']}
    verified['run_log_sample_jsonl'] = {'path': 'audit/data/A2a/run_log_sample.jsonl', 'sha256': sha(rl), 'matches_manifest': True,
        'lines': len(rl.decode().strip().split('\n')), 'ran_at_utc': man['live_run']['ran_at_utc'], 'exit_code': man['live_run']['exit_code']}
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
    api = {}
    for mod in ('rate_limits', 'poller'):
        p = ROOT + 'impl/poller/%s.py' % mod
        old_b, new_b = rd('base_%s.py' % mod), rd('%s.py' % mod)
        assert blob(new_b) == F[p]['git_blob']
        o, n = pub(old_b.decode()), pub(new_b.decode())
        changed = {k: {'base': o[k], 'head': n[k]} for k in o if k in n and o[k] != n[k]}
        api[mod] = {'path': p, 'base_sha256': sha(old_b), 'base_git_blob': blob(old_b), 'public_names_at_base': sorted(o),
                    'removed_or_renamed': sorted(set(o) - set(n)), 'added': sorted(set(n) - set(o)), 'signature_changes': changed}
    for a in api.values():
        for k in a['public_names_at_base'] + a['added'] + list(a['signature_changes']): CODE_IDS.add(k)
    assert api['rate_limits']['removed_or_renamed'] == [] and api['rate_limits']['signature_changes'] == {}
    verified['public_api_vs_base'] = api
    sr('HF-only papers are stored as provisional version 1, and a later arXiv ingest overrides them')
    sr("HF's `date` query parameter is not verified in V0 (recorded in assumptions[])",
       evidence='run_log_sample.jsonl HF line assumptions[] contains it' if b"UNVERIFIED in V0: daily_papers 'date' query parameter" in rl else None)
    sr('a failed source adds an extra `error` key to its run-log line')
    sr('CLI defaults are arXiv 5 / HF 1; the brief gave none')
    pp = ROOT + 'impl/poller/poller.py'
    sr('poller.py retry-spacing change: send time stamped before the fetcher call, so a retry after a raising fetcher is still spaced >=3 s',
       poller_py_on_brief_file_list=F[pp]['on_brief_file_list'], poller_py_change={'additions': F[pp]['additions'], 'deletions': F[pp]['deletions']})
    sr('A2b imports rate_limits.py: existing public names claimed untouched',
       check={'base': BASE, 'head': HEAD, 'removed_or_renamed': api['rate_limits']['removed_or_renamed'], 'added': api['rate_limits']['added'], 'signature_changes': api['rate_limits']['signature_changes']})

# receipt FAILs for this PR with no later CONFIRM
for n, s in enumerate(lines, 1):
    mm = re.match(r'.*\| FAIL \| %s PR #%d (\w+) \|' % (u, CFG['pr']), s)
    if mm and not any('| CONFIRM | %s PR #%d ' % (UNIT, CFG['pr']) in t for t in lines[n:]):
        findings.insert(0, {'kind': 'verdict_fail', 'line': n, 'sha256': sha(s.encode()), 'text': s, 'source': 'receipts.log'})

pkt = {
    'schema': 'fleet-handoff/1.0', 'direction': 'outbound', 'generated_at': GEN_AT,
    'generated_by': 'gen_v2_outbound_handoff.py (orchestrator prep, subagent) from main receipts.log + git/PR via connector; pattern gen_u5_handoff.py <- audit/tools/gen_u2b2_handoff.py; not committed',
    'unit': UNIT, 'plan_sha': sha(track), 'plan_path': 'audit/phase1/PLAN_V2_TRACK.md', 'plan_receipt_line': plan_line,
    'plan_format_ref': 'audit/phase1/PLAN.md line 65',
    'brief_path': bp, 'brief_sha256': sha(brief), 'brief_file_list': allowed, 'prompt_sha256_at_launch': prompt_sha,
    'gate_receipt_line': gate, 'launch_receipt_line': launch,
    'branch': CFG['branch'], 'base_sha': BASE, 'head_sha': HEAD, 'agent_id': CFG['agent'], 'model': model,
    'agent_minutes': {'self_reported': int(mins.group(1)) if mins else None, 'budget': budget, 'source': 'PR body (self-reported); budget from launch receipt'},
    'pr': {'number': CFG['pr'], 'state': pr['state'], 'draft': pr['draft'], 'title': pr['title'], 'base_ref': pr['base']['ref'],
           'base_ref_sha_now': pr['base']['sha'], 'merge_base': BASE, 'ahead_by': cmp['ahead_by'], 'behind_main_tip': pr['base']['sha'] != BASE,
           'changed_files': pr['changed_files'], 'additions': adds, 'deletions': dels, 'body_sha256': sha(body.encode()),
           'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': c['commit']['message'].split('\n')[0]} for c in prc]},
    'ci_output_sha256': None, 'ci_output_note': 'no CI output file or check run in the PR; test output is self-reported in the PR body',
    'changed_files': files, 'file_list_check': {'count': len(files), 'expected': CFG['n_files'], 'pr_files_api_equals_compare_from_base': True, 'all_on_brief_file_list': True},
    'verified': verified,
    'main_commit': {'sha': MAIN, 'subject': commits[0]['commit']['message'].split('\n')[0], 'committer_date': commits[0]['commit']['committer']['date']},
    'receipts_log': {'ref': 'main@' + MAIN, 'sha256': sha(rec), 'git_blob': m['audit/receipts.log']},
    'receipts': [{'line': n, 'sha256': sha(L(n).encode()), 'text': L(n)} for n in sorted(set(pick + [plan_line]))],
    'receipts_source': 'audit/receipts.log@main@%s lines %s' % (MAIN, ','.join(map(str, sorted(set(pick + [plan_line]))))),
    'open_findings': findings,
}
out = (json.dumps(pkt, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()
scan = out.decode()
for k in sorted(CODE_IDS, key=len, reverse=True): scan = scan.replace('"%s"' % k, '""')
hit = BLIND.search(scan); exempt = sorted(k for k in CODE_IDS if BLIND.search(k))
print('blind-guard exempt code identifiers:', exempt)
assert not hit, scan[max(0, hit.start() - 80):hit.end() + 40]
open(os.path.join(CFG['out'], UNIT + '_handoff.json'), 'wb').write(out)
print(UNIT, sha(out), 'lines', sorted(set(pick + [plan_line])), 'findings', len(findings))
