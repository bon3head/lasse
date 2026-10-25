#!/usr/bin/env python3
"""Generate inbound fleet-handoff/1.0 packets (PLAN.md line 65) for A2a, A2b, B1 from main 17a25fc6's
audit/receipts.log plus git facts (tree + commits fetched via the GitHub connector). Not hand-written:
receipts are verbatim lines selected by number; every file fact is checked against main's git blob sha."""
import hashlib, json, os, re, sys
S = os.environ.get('WAVE2_INPUTS', '/workspace/v2-wave2-src'); OUT = '/workspace/v2-wave2'
GEN_AT = sys.argv[1] if len(sys.argv) > 1 else None
rd = lambda f: open(os.path.join(S, f), 'rb').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
tree = json.loads(rd('tree.json')); commits = json.loads(rd('commits.json'))
tm = {e['path']: e['sha'] for e in tree['tree'] if e['type'] == 'blob'}
MAIN = tree['sha']; assert MAIN.startswith('17a25fc6') and commits[0]['sha'] == MAIN
rec = rd('receipts.log'); assert blob(rec) == tm['audit/receipts.log']
plan, track = rd('PLAN.md'), rd('PLAN_V2_TRACK.md')
assert blob(plan) == tm['audit/phase1/PLAN.md'] and blob(track) == tm['audit/phase1/PLAN_V2_TRACK.md']
pl65 = plan.decode().split('\n')[64]; assert 'fleet-handoff/1.0' in pl65
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
plan_sha = sha(track)
assert re.search(r'PLAN_V2_TRACK\.md v2\.3 FROZEN sha256=([0-9a-f]{64})', L(225)).group(1) == plan_sha
BLIND = re.compile('|'.join(map(re.escape, rd('blind_patterns.txt').decode().split())), re.I)  # pattern list kept outside the output folder
def files(paths):
    d = {}
    for p in paths:
        b = rd(os.path.basename(p)) if os.path.exists(os.path.join(S, os.path.basename(p))) else None
        d[p] = {'git_blob': tm[p], **({'sha256': sha(b)} if b is not None and blob(b) == tm[p] else {})}
    return d
RUL = ['audit/phase1/U0_GATE_RULINGS.md', 'audit/phase1/U0_GATE_RULINGS_2.md', 'audit/phase1/U0_GATE_RULINGS_3.md']
A1 = sorted(p for p in tm if p.startswith(('mvp/meta-ai-v0/impl/backend/store/', 'audit/data/A1/')) or p in (
    'mvp/meta-ai-v0/impl/backend/api_v2.py', 'mvp/meta-ai-v0/impl/backend/migrations/0001_init.sql',
    'mvp/meta-ai-v0/impl/backend/requirements-v2.txt', 'mvp/meta-ai-v0/impl/backend/tests/test_store_v2.py',
    'mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py'))
assert len(A1) == 9, A1
COMMON = [225, 230, 231, 232, 249, 250, 253, 254, 255, 261, 262, 263, 264]
U = {'A2a': dict(branch='cursor/v2-a2a-ingest-arxiv-hf', extra=[]),
     'A2b': dict(branch='cursor/v2-a2b-repo-links', extra=[]),
     'B1':  dict(branch='cursor/v2-b1-embedding-cache', extra=[247, 252])}
merge = next(c for c in commits if c['commit']['message'].startswith('Merge PR #26'))
for u, c in U.items():
    bp = 'spec/briefs/%s.md' % u; b = rd(u + '.md'); assert blob(b) == tm[bp]
    nums = sorted(set(COMMON + c['extra']))
    recs = [L(n) for n in nums]
    for r in recs: assert not BLIND.search(r), r
    # open findings: receipt FAIL lines for this unit or its dependency A1 with no later CONFIRM for the same PR
    of = []
    for n, s in enumerate(lines, 1):
        m = re.match(r'.*\| FAIL \| (\S+) PR #(\d+)', s)
        if m and m.group(1) in (u, 'A1', 'V2-U0'):
            if not any(re.search(r'\| CONFIRM \| %s PR #%s ' % (m.group(1), m.group(2)), t) for t in lines[n:]):
                of.append({'line': n, 'text': s})
    if u == 'B1':
        pool = 'audit/data/U7r3/pool.json'
        assert re.search(r'landed audit/data/U7r3/pool\.json sha256=427d8373', L(247))
    pkt = {
        'schema': 'fleet-handoff/1.0', 'direction': 'inbound',
        'generated_at': GEN_AT,
        'generated_by': 'orchestrator prep (subagent) via tools/gen_wave2_handoff.py from main receipts.log + git via connector; not committed',
        'unit': u, 'plan_sha': plan_sha, 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
        'brief_path': bp, 'brief_sha256': sha(b), 'branch': c['branch'],
        'base_sha': MAIN, 'head_sha': MAIN, 'pr': None, 'ci_output_sha256': None,
        'main_commit': {'sha': MAIN, 'message': commits[0]['commit']['message'],
                        'committer_date': commits[0]['commit']['committer']['date']},
        'a1_merge_commit': {'sha': merge['sha'], 'message': merge['commit']['message'].split('\n')[0]},
        'receipts_log': {'sha256': sha(rec), 'git_blob': tm['audit/receipts.log'], 'lines': len([x for x in lines if x.strip()])},
        'receipts': [{'line': n, 'sha256': sha(L(n).encode()), 'text': L(n)} for n in nums],
        'rulings': files(RUL), 'spec': files(['spec/SPEC_V2.md']),
        'a1_files_on_main': {p: tm[p] for p in A1},
        'open_findings': of,
        'generator': 'tools/gen_wave2_handoff.py',
    }
    if u == 'B1': pkt['pool_on_main'] = {'path': pool, 'git_blob': tm[pool], 'sha256': '427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa', 'receipt_line': 247}
    out = (json.dumps(pkt, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()
    open(os.path.join(OUT, u + '_handoff.json'), 'wb').write(out); print(u, sha(out), 'open_findings', len(of))
