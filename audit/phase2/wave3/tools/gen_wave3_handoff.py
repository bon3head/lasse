#!/usr/bin/env python3
"""Generate the wave-3 inbound fleet-handoff/1.0 packets (PLAN.md line 65) for D1 and C4 from main 375c27fd's
audit/receipts.log plus git facts (tree + commits fetched read-only via the GitHub connector). Follows
v2-b2/tools/gen_b2_handoff.py: receipts are verbatim lines selected by number; every file fact is checked against
main's git blob sha. audit/tools/gen_handoff.py is outbound-only, so it is not used. Output is canonical JSON:
json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode(). Usage: gen_wave3_handoff.py <GEN_AT> [UNIT,...]
D1 and C4 are built from main 375c27fd (WAVE3_INPUTS). D2 (wave 3b) is built from main b3ea11cf (WAVE3_D2_INPUTS), after D1 merged
(PR #31 -> f1fef5d7), and cites D1's outbound packet (WAVE3_D1_PACKET, must equal main's audit/data/D1_handoff.json)."""
import hashlib, json, os, re, sys
S = os.environ.get('WAVE3_INPUTS', '/workspace/v2-wave3-src'); OUT = os.environ.get('WAVE3_OUT', '/workspace/v2-wave3')
BLIND_FILE = os.environ.get('WAVE3_BLIND', '/workspace/v2-b2-src2/blind_patterns.txt')  # pattern list kept outside the output folder
if len(sys.argv) not in (2, 3) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', sys.argv[1]): sys.exit('usage: gen_wave3_handoff.py YYYY-MM-DDTHH:MM:SSZ')
GEN_AT = sys.argv[1]
ONLY = sys.argv[2].split(',') if len(sys.argv) == 3 else None  # write only these units (others keep their earlier generated_at)
rd = lambda f: open(os.path.join(S, f), 'rb').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def need(c, msg):
    if not c: sys.exit('STOP: ' + msg)
if not os.path.exists(BLIND_FILE): sys.exit(2)
pats = open(BLIND_FILE).read().split()
BLIND = re.compile('|'.join([re.escape(p) for p in pats]), re.I)
tree = json.loads(rd('tree.json')); commits = json.loads(rd('commits.json'))
need(not tree.get('truncated'), 'tree truncated')
tm = {e['path']: e['sha'] for e in tree['tree'] if e['type'] == 'blob'}
MAIN = tree['sha']; need(MAIN == '375c27fdb9ac7524867982efd0dc1ff7d4c41534' and commits[0]['sha'] == MAIN, 'main moved')
rec = rd('receipts.log'); need(blob(rec) == tm['audit/receipts.log'], 'receipts blob')
plan, track = rd('PLAN.md'), rd('PLAN_V2_TRACK.md')
need(blob(plan) == tm['audit/phase1/PLAN.md'] and blob(track) == tm['audit/phase1/PLAN_V2_TRACK.md'], 'plan blobs')
need('fleet-handoff/1.0' in plan.decode().split('\n')[64], 'PLAN line 65')
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
plan_sha = sha(track)
need(re.search(r'PLAN_V2_TRACK\.md v2\.3 FROZEN sha256=([0-9a-f]{64})', L(225)).group(1) == plan_sha, 'plan sha receipt')
IMPL = 'mvp/meta-ai-v0/impl/'
LOCAL = {'spec/SPEC_V2.md': 'SPEC_V2.md', 'audit/phase1/U0_GATE_RULINGS.md': 'U0_GATE_RULINGS.md',
         'audit/phase1/U0_GATE_RULINGS_2.md': 'U0_GATE_RULINGS_2.md', 'audit/phase1/U0_GATE_RULINGS_3.md': 'U0_GATE_RULINGS_3.md',
         'audit/phase1/PLAN_V2_AMENDMENT_1.md': 'PLAN_V2_AMENDMENT_1.md', 'audit/phase1/PLAN_V2_AMENDMENT_2.md': 'PLAN_V2_AMENDMENT_2.md',
         'audit/phase1/PLAN_V2_AMENDMENT_3.md': 'PLAN_V2_AMENDMENT_3.md',
         IMPL + 'backend/store/store.py': 'store.py', IMPL + 'backend/store/flags.py': 'flags.py', IMPL + 'backend/api_v2.py': 'api_v2.py',
         IMPL + 'license_gate/license_gate.py': 'license_gate.py', IMPL + 'poller/links.py': 'links.py',
         'spec/schemas/handoff_package.schema.json': 'handoff_package.schema.json', 'spec/schemas/paper.schema.json': 'paper.schema.json',
         'spec/schemas/repo.schema.json': 'repo.schema.json', 'spec/briefs/C1.md': 'C1.md'}
def files(paths):
    d = {}
    for p in paths:
        need(p in tm, 'missing on main: ' + p)
        f = LOCAL.get(p); b = rd(f) if f else None
        if b is not None: need(blob(b) == tm[p], 'blob mismatch: ' + p)
        d[p] = {'git_blob': tm[p], **({'sha256': sha(b)} if b is not None else {})}
    return d
RUL = sorted(p for p in tm if p.startswith('audit/phase1/') and 'RULINGS' in p)
need(RUL == ['audit/phase1/U0_GATE_RULINGS.md', 'audit/phase1/U0_GATE_RULINGS_2.md', 'audit/phase1/U0_GATE_RULINGS_3.md'], 'rulings set changed')
A1 = sorted(p for p in tm if p.startswith((IMPL + 'backend/store/', 'audit/data/A1/')) or p in (
    IMPL + 'backend/api_v2.py', IMPL + 'backend/migrations/0001_init.sql', IMPL + 'backend/requirements-v2.txt',
    IMPL + 'backend/tests/test_store_v2.py', IMPL + 'backend/tests/test_api_v2.py'))
need(len(A1) == 9, 'A1 files %r' % A1)
st = rd('store.py').decode(); fl = rd('flags.py').decode(); lg = rd('license_gate.py').decode(); api = rd('api_v2.py').decode()
need('def set_meta(self, paper_id: str, key: str, value_json: str) -> None:' in st and 'def get_meta(' in st, 'Store meta API')
need('"handoff"' in fl and '"ui_v2"' in fl and 'def enabled(' in fl, 'flags')
need(all(('\ndef %s(' % n) in lg for n in ('resolve_state', 'get_license_chip', 'render_clean_room_notice', 'summarize_for_card')), 'license_gate API')
need('    "api_detail",\n' in api, 'api_v2 MODULES lists api_detail')
need('| VERIFIED | unit=V0 | audit/data/V0/sources.json sha256=1c385c96' in L(229), 'V0 receipt')
need('| MERGED | A1 PR #26' in L(264) and '| MERGED | A2b PR #29 51eb5eac' in L(300), 'dependency merges')
need('| CONFIRM | A2b PR #29 51eb5eac' in L(299) and 'open (not FAILs):' in L(299), 'A2b CONFIRM receipt')
need('| GATE-PASS | B2 | 35fda24e' in L(295) and 'unit=B2 | phase=launch' in L(296), 'B2 launch receipts')
need('landed audit/data/U7r3/pool.json sha256=427d8373' in L(247), 'pool receipt')
mc = lambda pre: next(c for c in commits if c['commit']['message'].startswith(pre))
B2_FILES = ['impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'audit/data/B2/self_check.json',
            'impl/recommender/embeddings.py', 'impl/recommender/tests/test_embeddings.py', 'impl/recommender/requirements-v2.txt',
            'audit/data/B1/index.json', 'mvp/meta-ai-v0/pyproject.toml']
FILES = {'D1': ['impl/handoff/__init__.py', 'impl/handoff/package.py', 'impl/handoff/schema.json', 'impl/handoff/requirements.txt',
                'impl/handoff/tests/test_package.py', 'impl/handoff/tests/fixtures/d1/*', 'audit/data/D1/'],
         'C4': ['impl/swipe-ui/src/detail/*', 'impl/swipe-ui/tests/v2/c4_*.test.mjs', 'impl/backend/api_detail.py',
                'impl/backend/tests/test_api_detail.py', 'audit/data/C4/']}
COMMON = [225, 230, 231, 232, 249, 250, 253, 254, 255, 261, 262, 263, 264]
A2B = [289, 291, 297, 299, 300]
B2L = [295, 296]
UNITS = {
 'D1': dict(slot='2 of 5 (B2 PR #30 holds 1; C4 holds 3)', branch='cursor/v2-d1-handoff-package', deps=['A1', 'A2b', 'V0'],
            extra=[229, 234, 235, 239, 247, 248], other='C4',
            inputs=[IMPL + 'backend/store/store.py', IMPL + 'backend/store/flags.py', IMPL + 'license_gate/license_gate.py',
                    IMPL + 'poller/links.py', 'spec/schemas/handoff_package.schema.json', 'spec/schemas/paper.schema.json',
                    'spec/schemas/repo.schema.json', 'audit/data/V0/sources.json', 'audit/data/U7r3/pool.json',
                    'audit/phase1/PLAN_V2_AMENDMENT_1.md', 'audit/phase1/PLAN_V2_AMENDMENT_2.md', 'audit/phase1/PLAN_V2_AMENDMENT_3.md'],
            rulings_quoted={'audit/phase1/U0_GATE_RULINGS.md': [2, 4], 'audit/phase1/U0_GATE_RULINGS_2.md': [2, 3], 'audit/phase1/U0_GATE_RULINGS_3.md': [1, 2, 3]}),
 'C4': dict(slot='3 of 5 (B2 PR #30 holds 1; D1 holds 2)', branch='cursor/v2-c4-paper-detail', deps=['A2b'],
            gate={'verdict': 'GATE-REVISE on C4 prompt 7aac6a17 (Plan Auditor, 2026-10-25 17:04 ET)',
                  'granted': {'b': 'ui_v2 is the C4 flag', 'c': 'C4 depends on A2b only; an untargeted #/handoff link is fine'},
                  'write_list_additions': ['impl/swipe-ui/src/detail/harness.html', 'audit/data/C4/capture.mjs'],
                  'router_contract': {'path': 'spec/briefs/C1.md', 'lines': [5, 12]}},
            extra=[235, 239, 243, 248, 285], other='D1',
            inputs=[IMPL + 'backend/store/store.py', IMPL + 'backend/store/flags.py', IMPL + 'backend/api_v2.py',
                    IMPL + 'license_gate/license_gate.py', 'spec/schemas/repo.schema.json', 'spec/schemas/paper.schema.json',
                    'audit/phase1/PLAN_V2_AMENDMENT_2.md', 'audit/phase1/PLAN_V2_AMENDMENT_3.md', 'spec/briefs/C1.md'],
            rulings_quoted={'audit/phase1/U0_GATE_RULINGS.md': [5], 'audit/phase1/U0_GATE_RULINGS_2.md': [2], 'audit/phase1/U0_GATE_RULINGS_3.md': [1, 2, 3]}),
}
pend = L(299).split('open (not FAILs): ', 1)[1].split(' | ')[0]
for U, u in UNITS.items():
    if ONLY and U not in ONLY: continue
    bp = 'spec/briefs/%s.md' % U; b = rd(U + '.md'); need(blob(b) == tm[bp], 'brief blob ' + U)
    nums = sorted(set(COMMON + A2B + B2L + u['extra'])); recs = [L(n) for n in nums]
    for n, r in zip(nums, recs): need(not BLIND.search(r), 'blind pattern in receipt line %d' % n)
    of = []
    for n, s in enumerate(lines, 1):
        m = re.match(r'.*\| FAIL \| (\S+) PR #(\d+)', s)
        if m and m.group(1) in (U, 'A1', 'A2b', 'V2-U0'):
            if not any(re.search(r'\| CONFIRM \| %s PR #%s ' % (m.group(1), m.group(2)), t) for t in lines[n:]):
                of.append({'line': n, 'text': s})
    of.append({'line': 299, 'kind': 'pending-carry-forward', 'owner': 'not this unit (files outside its brief)', 'text': pend})
    pkt = {
        'schema': 'fleet-handoff/1.0', 'direction': 'inbound', 'generated_at': GEN_AT,
        'generated_by': 'orchestrator prep (subagent) via tools/gen_wave3_handoff.py from main receipts.log + git via connector; not committed',
        'unit': U, 'plan_sha': plan_sha, 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
        'brief_path': bp, 'brief_sha256': sha(b), 'branch': u['branch'],
        'base_sha': MAIN, 'head_sha': MAIN, 'pr': None, 'ci_output_sha256': None, 'fleet_slot': u['slot'],
        'depends_on': u['deps'],
        'main_commit': {'sha': MAIN, 'message': commits[0]['commit']['message'], 'committer_date': commits[0]['commit']['committer']['date']},
        'a1_merge_commit': {'sha': mc('Merge PR #26')['sha'], 'message': mc('Merge PR #26')['commit']['message'].split('\n')[0]},
        'a2b_merge_commit': {'sha': mc('Merge PR #29')['sha'], 'message': mc('Merge PR #29')['commit']['message'].split('\n')[0]},
        'receipts_log': {'sha256': sha(rec), 'git_blob': tm['audit/receipts.log'], 'lines': len([x for x in lines if x.strip()])},
        'receipts': [{'line': n, 'sha256': sha(r.encode()), 'text': r} for n, r in zip(nums, recs)],
        'rulings': files(RUL), 'rulings_items_quoted': u['rulings_quoted'], 'spec': files(['spec/SPEC_V2.md']),
        'a1_files_on_main': {p: tm[p] for p in A1}, 'inputs_on_main': files(sorted(u['inputs'])),
        'off_limits_parallel': {'B2 (PR #30, slot 1)': B2_FILES, u['other']: FILES[u['other']]},
        'open_findings': of, 'generator': 'tools/gen_wave3_handoff.py',
        **({'gate_revise': u['gate']} if 'gate' in u else {}),
    }
    out = json.dumps(pkt, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    need(not BLIND.search(out.decode()), 'blind pattern in packet ' + U)
    open(os.path.join(OUT, '%s_handoff.json' % U), 'wb').write(out); print(U, sha(out), 'open_findings', len(of), 'receipts', len(nums))

# ---- D2 (wave 3b): base main b3ea11cf, after D1 merged (PR #31 head e9628a03 -> merge f1fef5d7) ----
S2 = os.environ.get('WAVE3_D2_INPUTS', '/workspace/v2-wave3-src-d2')
D1_PKT = os.environ.get('WAVE3_D1_PACKET', '/workspace/d1-handoff/official/D1_handoff.json')
CARRY_D1 = ("D1's extractor (impl/handoff/package.py) was tuned on the same 3 acceptance PDFs it was evaluated on. It is an existence check "
            "only; its precision and recall on unseen papers are unmeasured. Do not treat it as validated, do not cite D1's bar-5 result as "
            "accuracy evidence, and if D2 depends on extraction quality, measure it on papers other than 2610.06679v1, 2610.13118v1 and "
            "2610.05879v1 and report the numbers.")
FILES['D2'] = ['impl/handoff/detect.py', 'impl/handoff/render.py', 'impl/handoff/templates/*', 'impl/handoff/tests/test_detect.py',
               'impl/handoff/tests/test_render.py', 'impl/handoff/tests/fixtures/repos/*', 'audit/data/D2/']
if not ONLY or 'D2' in ONLY:
    rd2 = lambda f: open(os.path.join(S2, f), 'rb').read()
    tree2 = json.loads(rd2('tree.json')); commits2 = json.loads(rd2('commits.json')); treem = json.loads(rd2('tree_merge.json'))
    need(not tree2.get('truncated') and not treem.get('truncated'), 'tree truncated (D2)')
    tm2 = {e['path']: e['sha'] for e in tree2['tree'] if e['type'] == 'blob'}
    tmm = {e['path']: e['sha'] for e in treem['tree'] if e['type'] == 'blob'}
    MAIN2 = tree2['sha']; need(MAIN2 == 'b3ea11cf52149fc58983cbee9b39e49b775b547a' and commits2[0]['sha'] == MAIN2, 'main moved (D2)')
    mc2 = lambda pre: next(c for c in commits2 if c['commit']['message'].startswith(pre))
    m31 = mc2('Merge PR #31'); pk_commit = mc2('audit: D1 handoff packet')
    need(m31['sha'].startswith('f1fef5d7') and [q['sha'][:8] for q in m31['parents']] == ['d81e5b8e', 'e9628a03'], 'D1 merge commit')
    need(treem['sha'] == m31['sha'], 'merge tree is f1fef5d7')
    after = [c for c in commits2[:commits2.index(m31)]]
    need([c['sha'][:8] for c in after] == ['b3ea11cf', '3b0cf79c'] and all(c['commit']['message'].startswith('receipts:') for c in after), 'commits after merge')
    need(sorted(p for p in set(tm2) | set(tmm) if tm2.get(p) != tmm.get(p)) == ['audit/receipts.log'], 'only receipts changed after merge')
    rec2 = rd2('receipts.log'); need(blob(rec2) == tm2['audit/receipts.log'], 'receipts blob (D2)')
    plan2, track2 = rd2('PLAN.md'), rd2('PLAN_V2_TRACK.md')
    need(blob(plan2) == tm2['audit/phase1/PLAN.md'] and blob(track2) == tm2['audit/phase1/PLAN_V2_TRACK.md'] and sha(track2) == plan_sha, 'plan blobs (D2)')
    need('fleet-handoff/1.0' in plan2.decode().split('\n')[64], 'PLAN line 65 (D2)')
    tl = track2.decode().split('\n')
    need(tl[306] == '  - D1 after A2b. D2 after D1. D3 after D2, C3 and C4. D4 after D3.', 'PLAN_V2_TRACK line 307 D2 after D1')
    need(tl[265] == '### D2 Target environment and agent adapter (60 agent-min)' and tl[274] == '- **Deps:** D1.', 'PLAN_V2_TRACK D2 section')
    need(tl[63] == '- **Tier A:** Opus 5.5 or GPT-5.6 Sol at high effort. For U0, B2, B3 and D2.', 'PLAN_V2_TRACK line 64 tier A')
    sl = rd2('SPEC_V2.md').decode().split('\n')
    need(sl[491] == '| D2 | A | 60 | D1 | none | 165 | 225 |', 'SPEC_V2 line 492 D2 row')
    lines2 = rec2.decode().split('\n'); L2 = lambda n: lines2[n - 1]
    need('| MERGED | D1 | PR#31 e9628a03 -> main merge f1fef5d7' in L2(326), 'D1 MERGED receipt')
    need('| CONFIRM | D1 | PR#31 e9628a03 packet 1101ed10' in L2(328) and 'carry: extractor tuned on eval PDFs' in L2(328), 'D1 CONFIRM receipt (verbatim)')
    need('| COMMITTED | D1 handoff audit/data/D1_handoff.json 1101ed10' in L2(324), 'D1 packet COMMITTED receipt')
    need('| GATE-PASS | C4 | 975fd89a' in L2(314) and '| GATE-PASS | B2 | 35fda24e' in L2(295) and 'unit=B2 | phase=launch' in L2(296), 'C4/B2 receipts')
    need(not any('unit=C4 | phase=launch' in x or '| LAUNCH | C4' in x for x in lines2), 'C4 launch not logged')
    pk = open(D1_PKT, 'rb').read()
    need(sha(pk) == '1101ed1068f61372caca40abf2aa040086691daadebdfcd2cc9ae9406e3187fc' and blob(pk) == tm2['audit/data/D1_handoff.json'], 'D1 packet')
    LOCAL2 = dict(LOCAL); LOCAL2.update({'audit/phase1/U0_GATE_RULINGS_4.md': 'U0_GATE_RULINGS_4.md', IMPL + 'handoff/package.py': 'package.py',
        IMPL + 'handoff/__init__.py': 'handoff_init.py', IMPL + 'handoff/schema.json': 'handoff_package.schema.json',
        'spec/briefs/D3.md': 'D3.md', 'spec/briefs/C5.md': 'C5.md'})
    def files2(paths):
        d = {}
        for p in paths:
            need(p in tm2, 'missing on main b3ea11cf: ' + p)
            f = LOCAL2.get(p); b = rd2(f) if f else (pk if p == 'audit/data/D1_handoff.json' else None)
            if b is not None: need(blob(b) == tm2[p], 'blob mismatch: ' + p)
            d[p] = {'git_blob': tm2[p], **({'sha256': sha(b)} if b is not None else {})}
        return d
    RUL2 = sorted(p for p in tm2 if p.startswith('audit/phase1/') and 'RULINGS' in p)
    need(RUL2 == RUL + ['audit/phase1/U0_GATE_RULINGS_4.md'], 'rulings set changed (D2)')
    D1F = sorted(p for p in tm2 if p.startswith((IMPL + 'handoff/', 'audit/data/D1/')))
    need(not any(p.startswith(IMPL + 'handoff/' + x) for p in tm2 for x in ('detect.py', 'render.py', 'templates/', 'tests/fixtures/repos/')), 'D2 files already on main')
    pkg = rd2('package.py').decode(); ini = rd2('handoff_init.py').decode()
    need('def generate_package(\n    store: Any,' in pkg and 'store.put("handoff_package", package)' in pkg and 'if not enabled("handoff"):' in pkg, 'D1 generate_package')
    need('def build_package(\n    paper: Mapping[str, Any],' in pkg and 'def package_hash(' in pkg and 'def canonical_json(' in pkg, 'D1 build_package')
    need(all(('"%s",' % n) in ini for n in ('build_package', 'canonical_json', 'fetch_pdf', 'fetch_repo_files', 'generate_package', 'norm')), 'D1 exports')
    D2N = [225, 230, 231, 232, 234, 235, 239, 248, 249, 250, 253, 254, 255, 261, 262, 263, 264, 295, 296, 299, 301, 302, 304,
           306, 309, 312, 313, 314, 317, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329, 330]   # 318/319 (acceptance picks) excluded for blindness, as D1's packet does
    recs2 = [L2(n) for n in D2N]
    for n, r in zip(D2N, recs2): need(not BLIND.search(r), 'blind pattern in receipt line %d' % n)
    of2 = []
    for n, s in enumerate(lines2, 1):
        m = re.match(r'.*\| FAIL \| (\S+) PR #(\d+)', s)
        if m and m.group(1) in ('D2', 'D1'):
            if not any(re.search(r'\| CONFIRM \| %s PR #%s ' % (m.group(1), m.group(2)), t) for t in lines2[n:]):
                of2.append({'line': n, 'text': s})
    pend2 = L2(299).split('open (not FAILs): ', 1)[1].split(' | ')[0]; need(pend2 == pend, 'line 299 pending')
    of2.append({'line': 299, 'kind': 'pending-carry-forward', 'owner': 'not this unit (files outside its brief)', 'text': pend2})
    of2.append({'line': 328, 'kind': 'carry-forward', 'owner': 'D2', 'text': CARRY_D1,
                'receipt_excerpt': 'carry: ' + L2(328).split('carry: ', 1)[1].split(' | ')[0]})
    pkt = {
        'schema': 'fleet-handoff/1.0', 'direction': 'inbound', 'generated_at': GEN_AT,
        'generated_by': 'orchestrator prep (subagent) via tools/gen_wave3_handoff.py from main receipts.log + git via connector; not committed',
        'unit': 'D2', 'plan_sha': plan_sha, 'plan_format_ref': 'audit/phase1/PLAN.md line 65',
        'brief_path': 'spec/briefs/D2.md', 'brief_sha256': sha(rd2('D2.md')), 'branch': 'cursor/v2-d2-env-adapter',
        'base_sha': MAIN2, 'head_sha': MAIN2, 'pr': None, 'ci_output_sha256': None,
        'fleet_slot': '2 of 5 (B2 PR #30 holds 1; C4 holds 3)', 'fleet_cap': 5, 'spawn_agents': 0,
        'depends_on': ['D1'],
        'depends_on_source': {'PLAN_V2_TRACK.md line 307': tl[306].strip(), 'PLAN_V2_TRACK.md line 275': tl[274], 'SPEC_V2.md line 492': sl[491]},
        'tier': {'tier': 'A', 'model': 'claude-opus-5-5', 'effort': 'high', 'budget_agent_min': 60, 'kill': '3 FAILs or 120 agent-min (2x budget)',
                 'source': {'spec/briefs/D2.md': '- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).', 'PLAN_V2_TRACK.md line 64': tl[63]}},
        'main_commit': {'sha': MAIN2, 'message': commits2[0]['commit']['message'], 'committer_date': commits2[0]['commit']['committer']['date']},
        'd1_merge_commit': {'sha': m31['sha'], 'message': m31['commit']['message'].split('\n')[0], 'parents': [q['sha'] for q in m31['parents']]},
        'commits_after_merge': [{'sha': c['sha'], 'message': c['commit']['message'].split('\n')[0]} for c in after],
        'upstream_packet': {'unit': 'D1', 'path': 'audit/data/D1_handoff.json', 'sha256': sha(pk), 'git_blob': tm2['audit/data/D1_handoff.json'],
                            'committed_in': pk_commit['sha'], 'on_main_matches': True, 'receipts': [323, 324, 328]},
        'receipts_log': {'sha256': sha(rec2), 'git_blob': tm2['audit/receipts.log'], 'lines': len([x for x in lines2 if x.strip()])},
        'receipts': [{'line': n, 'sha256': sha(r.encode()), 'text': r} for n, r in zip(D2N, recs2)],
        'receipts_excluded': {'318-319': 'D1 acceptance picks (builder blindness, as in D1_handoff.json)'},
        'rulings': files2(RUL2),
        'rulings_items_quoted': {'audit/phase1/U0_GATE_RULINGS.md': [], 'audit/phase1/U0_GATE_RULINGS_2.md': [2, 3],
                                 'audit/phase1/U0_GATE_RULINGS_3.md': [1, 2, 3], 'audit/phase1/U0_GATE_RULINGS_4.md': []},
        'spec': files2(['spec/SPEC_V2.md']),
        'd1_files_on_main': {p: tm2[p] for p in D1F},
        'inputs_on_main': files2(sorted([IMPL + 'handoff/__init__.py', IMPL + 'handoff/package.py', IMPL + 'handoff/schema.json',
            'spec/schemas/handoff_package.schema.json', 'spec/schemas/paper.schema.json', 'spec/schemas/repo.schema.json',
            IMPL + 'backend/store/store.py', IMPL + 'backend/store/flags.py', 'audit/data/D1_handoff.json',
            'audit/phase1/PLAN_V2_AMENDMENT_1.md', 'audit/phase1/PLAN_V2_AMENDMENT_2.md', 'audit/phase1/PLAN_V2_AMENDMENT_3.md',
            'spec/briefs/D3.md', 'spec/briefs/C5.md'])),
        'write_list': FILES['D2'],
        'off_limits_parallel': {'B2 (PR #30, slot 1)': B2_FILES, 'C4 (slot 3)': FILES['C4']},
        'read_only_merged': {'D1 (PR #31, merge f1fef5d7)': FILES['D1']},
        'open_findings': of2,
        'prep_gaps': [
            'flag: the brief says new behavior sits behind a default-off flag but names none; FLAG_NAMES is fixed; the prompt proposes `handoff` (D1 and D3 use it) for Plan Auditor to grant at the gate',
            'default_agent: C5 owns settings.default_agent (SPEC_V2 line 230 default "generic") and is not on main; the prompt has D2 take the agent as an argument, defaulting to "generic"',
            'C4: GATE-PASS 975fd89a (receipts line 314) but no LAUNCH receipt and no PR on main at b3ea11cf; its slot 3 and files are reserved anyway'],
        'generator': 'tools/gen_wave3_handoff.py',
    }
    out2 = json.dumps(pkt, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    need(not BLIND.search(out2.decode()), 'blind pattern in packet D2')
    open(os.path.join(OUT, 'D2_handoff.json'), 'wb').write(out2); print('D2', sha(out2), 'open_findings', len(of2), 'receipts', len(D2N))
