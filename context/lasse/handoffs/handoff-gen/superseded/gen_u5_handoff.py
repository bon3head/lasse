#!/usr/bin/env python3
"""Outbound fleet-handoff/1.0 packet for U5 (PR #25), per audit/phase1/PLAN.md line 65.
Pattern: audit/tools/gen_u2b2_handoff.py (on main): receipts selected by rule from main's
audit/receipts.log, every file fact cross-checked, output a pure function of inputs (generated_at is argv[1]).
Inputs (fetched read-only via the cursor-github connector, each blob-verified) live in U5_INPUTS
(default /workspace/u5-src): maintree.json, headtree.json, pr.json, prcommits.json, commits.json,
receipts.log, PLAN.md, U5_BRIEF.md, U5.json, manifest.json, U5_ci_output.txt, blind_patterns.txt."""
import hashlib, json, os, re, sys
S = os.environ.get('U5_INPUTS', '/workspace/u5-src2'); OUT = os.path.dirname(os.path.abspath(__file__))
GEN_AT = sys.argv[1]
rd = lambda f: open(os.path.join(S, f), 'rb').read()
J = lambda f: json.loads(rd(f))
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
BLIND = re.compile('|'.join(map(re.escape, rd('blind_patterns.txt').decode().split())), re.I)

mt, ht, pr, prc, commits = J('maintree.json'), J('headtree.json'), J('pr.json'), J('prcommits.json'), J('commits.json')
m = {e['path']: e['sha'] for e in mt['tree'] if e['type'] == 'blob'}
h = {e['path']: e['sha'] for e in ht['tree'] if e['type'] == 'blob'}
MAIN, HEAD = mt['sha'], ht['sha']
assert commits[0]['sha'] == MAIN and not mt.get('truncated') and not ht.get('truncated')

# --- git / PR facts
BASE = '764d3b301e4a4226d19a2937c380df974dd2e386'
BRANCH = 'cursor/u5-v1-baseline-qa-v2-before-set-f003'
AGENT = 'bc-db3c9c2b-cb56-5bbe-aa5b-2a477fb3f003'
assert pr['number'] == 25 and pr['head']['sha'] == HEAD and pr['head']['ref'] == BRANCH and prc[-1]['sha'] == HEAD
assert HEAD == 'cee61825beb420a1b48129f22e508e6969a9a28c'

# --- receipts (main)
rec = rd('receipts.log'); assert blob(rec) == m['audit/receipts.log']
lines = rec.decode().split('\n'); L = lambda n: lines[n - 1]
pick = [n for n, s in enumerate(lines, 1)
        if re.search(r'\| unit=U5 \||\| U5_BRIEF \||\| U5 PR #25 ', s)]
for n in pick: assert not BLIND.search(L(n)), n
gate, launch, result = (next(n for n in pick if k in L(n)) for k in ('| GATE-PASS | U5_BRIEF |', 'phase=launch', 'phase=result'))

# --- plan (v1 track; governing PLAN.md is the one on main)
plan = rd('PLAN.md'); assert blob(plan) == m['audit/phase1/PLAN.md']
assert 'fleet-handoff/1.0' in plan.decode().split('\n')[64]
plan_line = max(n for n, s in enumerate(lines, 1) if re.match(r'\S+ \S+ [AP]M ET PLAN\.md v', s))
assert sha(plan) in L(plan_line)  # receipt text not emitted (blindness); line number only

# --- brief
brief = rd('U5_BRIEF.md'); assert blob(brief) == m['audit/phase1/U5_BRIEF.md'] == h['audit/phase1/U5_BRIEF.md']
assert sha(brief).startswith('2c3443ad') and '2c3443ad' in L(gate) and 'brief=2c3443ad' in L(result)
assert 'start=764d3b30' in L(launch) and 'receipts.log at 764d3b30' in L(launch) and AGENT in L(launch) and AGENT in L(result)

# --- PR-head artifacts
uj, man, ci = rd('U5.json'), rd('manifest.json'), rd('U5_ci_output.txt')
assert blob(uj) == h['audit/data/U5.json'] and blob(man) == h['audit/data/U5/manifest.json'] and blob(ci) == h['audit/data/U5_ci_output.txt']
U = json.loads(uj); M = json.loads(man)
MAN_CLAIM = '283a45806dc762a5ca35daba4208bbd9ede4b3f4e7eaa8ad526ab7608eb565ee'
UJ_CLAIM = '4bd23b4430be59481937a10b6c9755a2af9afd8ae83f36a90a4db21bc032184d'
assert sha(man) == MAN_CLAIM and len(M) == 16
uj_filled = uj.replace(b'"PLACEHOLDER"', ('"%s"' % sha(man)).encode())
discrepancies = []
if sha(uj) != UJ_CLAIM:
    discrepancies.append({'what': 'audit/data/U5.json sha256 on PR head != claimed', 'claimed': UJ_CLAIM, 'actual': sha(uj),
        'git_blob': h['audit/data/U5.json'], 'cause': 'committed file has "manifest_sha256": "%s"' % U['manifest_sha256'],
        'claimed_equals_sha256_if_manifest_sha_filled_in': sha(uj_filled) == UJ_CLAIM, 'source': 'git (PR head)'})
for k, v in (('head', HEAD[:8]), ('manifest', MAN_CLAIM[:8])):
    got = re.search(r'\| %s=(\w+) ' % k, L(result)).group(1)
    if got != v:
        discrepancies.append({'what': 'receipt %d %s= is pre-redo' % (result, k), 'receipt': got, 'pr_head': v, 'source': 'receipts + git'})

# --- open findings
of = []
for n, s in enumerate(lines, 1):
    mm = re.match(r'(.*?) \| FAIL \| U5 PR #25 (\w+) \|', s)
    if mm and not any('| CONFIRM | U5 PR #25 ' in t for t in lines[n:]):
        of.append({'kind': 'verdict_fail', 'line': n, 'sha256': sha(s.encode()), 'text': s, 'against_head': mm.group(2),
                   'status': 'open; redo commit %s pushed after it, no Verdict on it in receipts' % HEAD[:8], 'source': 'receipts.log'})
gaps_rec = re.search(r'\| gaps=([^|]*?) \|', L(result)).group(1).split('; ')
for unit in ('U1', 'U2b.5'):
    g = next(x for x in U['unit_json_presence']['gaps'] if x['unit'] == unit)
    r = next(x for x in gaps_rec if x.startswith(unit + '.json'))
    of.append({'kind': 'self_reported_gap', 'gap': r, 'receipt_line': result, 'expected': g['expected'], 'note': g['note'],
               'source': 'receipts.log line %d + audit/data/U5.json@%s' % (result, HEAD[:8])})
cf = next(x for x in U['screenshot_set']['gaps'] if x['state'] == 'card-flag-notice')
of.append({'kind': 'self_reported_gap', 'gap': 'card-flag-notice not in the snapshot fixture', 'note': cf['note'],
           'source': 'audit/data/U5.json@%s screenshot_set.gaps (not in receipts.log)' % HEAD[:8]})

pkt = {
    'schema': 'fleet-handoff/1.0', 'direction': 'outbound',
    'generated_at': GEN_AT,
    'generated_by': 'gen_u5_handoff.py (orchestrator prep, subagent) from main receipts.log + git/PR via connector; pattern audit/tools/gen_u2b2_handoff.py@%s; not committed' % MAIN[:8],
    'unit': 'U5', 'plan_sha': sha(plan), 'plan_path': 'audit/phase1/PLAN.md', 'plan_receipt_line': plan_line,
    'plan_format_ref': 'audit/phase1/PLAN.md line 65',
    'brief_path': 'audit/phase1/U5_BRIEF.md', 'brief_sha256': sha(brief), 'brief_gate_receipt_line': gate,
    'branch': BRANCH, 'base_sha': BASE, 'head_sha': HEAD, 'agent_id': AGENT,
    'pr': {'number': 25, 'state': pr['state'], 'draft': pr['draft'], 'title': pr['title'],
           'base_ref': pr['base']['ref'], 'base_ref_sha': pr['base']['sha'], 'changed_files': pr['changed_files'],
           'commits': [{'sha': c['sha'], 'committer_date': c['commit']['committer']['date'], 'subject': c['commit']['message'].split('\n')[0]} for c in prc]},
    'ci_output_sha256': sha(ci), 'ci_output_path': 'audit/data/U5_ci_output.txt',
    'unit_json': {'path': 'audit/data/U5.json', 'git_blob': h['audit/data/U5.json'], 'sha256': sha(uj), 'claimed_sha256': UJ_CLAIM, 'matches_claim': sha(uj) == UJ_CLAIM},
    'manifest': {'path': 'audit/data/U5/manifest.json', 'git_blob': h['audit/data/U5/manifest.json'], 'sha256': sha(man), 'rows': len(M), 'matches_claim': sha(man) == MAN_CLAIM,
                 'png_git_blobs': {r['file']: h['audit/data/U5/' + r['file']] for r in M}},
    'main_commit': {'sha': MAIN, 'subject': commits[0]['commit']['message'].split('\n')[0], 'committer_date': commits[0]['commit']['committer']['date']},
    'receipts_log': {'ref': 'main@' + MAIN, 'sha256': sha(rec), 'git_blob': m['audit/receipts.log']},
    'receipts': [{'line': n, 'sha256': sha(L(n).encode()), 'text': L(n)} for n in pick],
    'receipts_source': 'audit/receipts.log@main@%s lines %s' % (MAIN, ','.join(map(str, pick))),
    'open_findings': of,
    'discrepancies': discrepancies,
}
out = (json.dumps(pkt, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()
_hit = BLIND.search(out.decode()); assert not _hit, out.decode()[max(0,_hit.start()-80):_hit.end()+40]
open(os.path.join(OUT, 'U5_handoff.json'), 'wb').write(out)
print(sha(out), 'lines', pick, 'findings', len(of), 'discrepancies', len(discrepancies))
