#!/usr/bin/env python3
"""Generate B2's inbound fleet-handoff/1.0 packet (PLAN.md line 65) from main 2c451d4e's audit/receipts.log plus
git facts (tree + commits fetched via the GitHub connector). Follows tools/gen_wave2_handoff.py (v2-wave2): receipts
are verbatim lines selected by number; every file fact is checked against main's git blob sha. Output is canonical
JSON: json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode(). Usage: gen_b2_handoff.py <GEN_AT>"""
import hashlib, json, os, re, sys
S = os.environ.get('B2_INPUTS', '/workspace/v2-b2-src2'); OUT = '/workspace/v2-b2'
if len(sys.argv) != 2 or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', sys.argv[1]): sys.exit('usage: gen_b2_handoff.py YYYY-MM-DDTHH:MM:SSZ')
GEN_AT = sys.argv[1]
rd = lambda f: open(os.path.join(S, f), 'rb').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def need(c, msg):
    if not c: sys.exit('STOP: ' + msg)
tree = json.loads(rd('tree.json')); commits = json.loads(rd('commits.json'))
need(not tree.get('truncated'), 'tree truncated')
tm = {e['path']: e['sha'] for e in tree['tree'] if e['type'] == 'blob'}
MAIN = tree['sha']; need(MAIN == '2c451d4ee96812316f65d5819ec4fa29b63a82b1' and commits[0]['sha'] == MAIN, 'main moved')
rec = rd('receipts.log'); need(blob(rec) == tm['audit/receipts.log'], 'receipts blob')
plan, track = rd('PLAN.md'), rd('PLAN_V2_TRACK.md')
need(blob(plan) == tm['audit/phase1/PLAN.md'] and blob(track) == tm['audit/phase1/PLAN_V2_TRACK.md'], 'plan blobs')
need('fleet-handoff/1.0' in plan.decode().split('\n')[64], 'PLAN line 65')
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
plan_sha = sha(track)
need(re.search(r'PLAN_V2_TRACK\.md v2\.3 FROZEN sha256=([0-9a-f]{64})', L(225)).group(1) == plan_sha, 'plan sha receipt')
BLIND = re.compile('|'.join(map(re.escape, rd('blind_patterns.txt').decode().split())), re.I)  # pattern list kept outside the output folder
def files(paths):
    d = {}
    for p in paths:
        f = os.path.join(S, os.path.basename(p)); b = open(f, 'rb').read() if os.path.exists(f) else None
        d[p] = {'git_blob': tm[p], **({'sha256': sha(b)} if b is not None and blob(b) == tm[p] else {})}
    return d
RUL = ['audit/phase1/U0_GATE_RULINGS.md', 'audit/phase1/U0_GATE_RULINGS_2.md', 'audit/phase1/U0_GATE_RULINGS_3.md']
IMPL = 'mvp/meta-ai-v0/impl/'
A1 = sorted(p for p in tm if p.startswith((IMPL + 'backend/store/', 'audit/data/A1/')) or p in (
    IMPL + 'backend/api_v2.py', IMPL + 'backend/migrations/0001_init.sql', IMPL + 'backend/requirements-v2.txt',
    IMPL + 'backend/tests/test_store_v2.py', IMPL + 'backend/tests/test_api_v2.py'))
need(len(A1) == 9, 'A1 files %r' % A1)
B1 = sorted(p for p in tm if p.startswith('audit/data/B1/') or p in (
    IMPL + 'recommender/embeddings.py', IMPL + 'recommender/tests/test_embeddings.py', IMPL + 'recommender/requirements-v2.txt'))
need(len(B1) == 6, 'B1 files %r' % B1)
# B2 inputs it reads on main (brief Inputs + called APIs); all must be present and blob-verified
DEPS = {IMPL + 'backend/store/flags.py': 'flags.py', IMPL + 'backend/store/store.py': 'store.py',
        IMPL + 'recommender/recommender.py': 'recommender.py', IMPL + 'recommender/embeddings.py': 'embeddings.py',
        'audit/phase1/U2B2_DQ_SPEC_v2.md': 'U2B2_DQ_SPEC_v2.md', 'spec/schemas/feed.schema.json': 'feed.schema.json',
        'spec/schemas/swipe_event.schema.json': 'swipe_event.schema.json', 'spec/schemas/user_profile.schema.json': 'user_profile.schema.json'}
for p, f in DEPS.items(): need(p in tm and blob(rd(f)) == tm[p], 'dependency missing or changed: ' + p)
st = rd('store.py').decode(); em = rd('embeddings.py').decode(); rc = rd('recommender.py').decode()
need('def set_meta(self, paper_id' in st and 'value_json: str' in st and 'def get_meta(' in st, 'Store meta API')
need('def enabled(' in rd('flags.py').decode(), 'flags.enabled')
need(all(('def %s(' % n) in rc for n in ('ranked_slate', 'cold_start_rank')), 'v2 ranker API')
need(all(n in em for n in ('class CacheError', 'class FlagOff', 'def vector(', 'def ensure_store(')), 'B1 API')
COMMON = [225, 230, 231, 232, 249, 250, 253, 254, 255, 261, 262, 263, 264]
EXTRA = [229, 233, 234, 235, 239, 240, 241, 248, 252, 268, 272, 279, 286, 287, 288, 290]
nums = sorted(set(COMMON + EXTRA))
recs = [L(n) for n in nums]
for n, r in zip(nums, recs): need(not BLIND.search(r), 'blind pattern in receipt line %d' % n)
need('| CONFIRM | B1 PR #27 97514858' in L(286) and 'carry-forward:' in L(286), 'B1 carry-forward receipt')
need('| MERGED | B1 PR #27' in L(287) and '| MERGED | A1 PR #26' in L(264), 'dependency merges')
need('| MERGED | A2a PR #28' in L(290), 'A2a merge receipt')
U = 'B2'; bp = 'spec/briefs/B2.md'; b = rd('B2.md'); need(blob(b) == tm[bp], 'brief blob')
of = []
for n, s in enumerate(lines, 1):
    m = re.match(r'.*\| FAIL \| (\S+) PR #(\d+)', s)
    if m and m.group(1) in (U, 'B1', 'A1', 'V2-U0'):
        if not any(re.search(r'\| CONFIRM \| %s PR #%s ' % (m.group(1), m.group(2)), t) for t in lines[n:]):
            of.append({'line': n, 'text': s})
cf = L(286).split('carry-forward: ', 1)[1].split(' | ')[0]
of.append({'line': 286, 'kind': 'carry-forward', 'required_before': 'B2 seal', 'text': cf})
mc = lambda pre: next(c for c in commits if c['commit']['message'].startswith(pre))
hf = {k: rd(f).decode().strip() for k, f in (('specter2_base refs/main', 'hf_ref_specter2_base_main'),
      ('specter2_base refs/pr/10', 'hf_ref_specter2_base_pr10'), ('specter2 refs/main', 'hf_ref_specter2_main'))}
pkt = {
    'schema': 'fleet-handoff/1.0', 'direction': 'inbound', 'generated_at': GEN_AT,
    'generated_by': 'orchestrator prep (subagent) via tools/gen_b2_handoff.py from main receipts.log + git via connector; not committed',
    'unit': U, 'plan_sha': plan_sha, 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
    'brief_path': bp, 'brief_sha256': sha(b), 'branch': 'cursor/v2-b2-rec-v3-ranker',
    'base_sha': MAIN, 'head_sha': MAIN, 'pr': None, 'ci_output_sha256': None,
    'fleet_slot': '2 of 5 (A2b redo holds 1)',
    'main_commit': {'sha': MAIN, 'message': commits[0]['commit']['message'], 'committer_date': commits[0]['commit']['committer']['date']},
    'a1_merge_commit': {'sha': mc('Merge PR #26')['sha'], 'message': mc('Merge PR #26')['commit']['message'].split('\n')[0]},
    'b1_merge_commit': {'sha': mc('Merge PR #27')['sha'], 'message': mc('Merge PR #27')['commit']['message'].split('\n')[0]},
    'receipts_log': {'sha256': sha(rec), 'git_blob': tm['audit/receipts.log'], 'lines': len([x for x in lines if x.strip()])},
    'receipts': [{'line': n, 'sha256': sha(r.encode()), 'text': r} for n, r in zip(nums, recs)],
    'rulings': files(RUL), 'spec': files(['spec/SPEC_V2.md']),
    'a1_files_on_main': {p: tm[p] for p in A1}, 'b1_files_on_main': {p: tm[p] for p in B1},
    'inputs_on_main': files(sorted(DEPS)),
    'pool_on_main': {'path': 'audit/data/U7r3/pool.json', 'git_blob': tm['audit/data/U7r3/pool.json'],
                     'sha256': '427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa', 'receipt_line': 247},
    'b1_vectors_sha256': '7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42',
    'hf_revisions': {'source': 'B1 review box Hugging Face cache refs (not in B1 code on main)', **hf},
    'off_limits_parallel': ['impl/poller/links.py', 'impl/poller/openalex.py', 'impl/poller/enrichment.py',
                            'impl/poller/tests/test_a2b_links.py', 'impl/poller/fixtures/a2b_*.json', 'audit/data/A2b/'],
    'open_findings': of, 'generator': 'tools/gen_b2_handoff.py',
}
out = json.dumps(pkt, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
need(not BLIND.search(out.decode()), 'blind pattern in packet')
open(os.path.join(OUT, 'B2_handoff.json'), 'wb').write(out); print(U, sha(out), 'open_findings', len(of), 'receipts', len(nums))
