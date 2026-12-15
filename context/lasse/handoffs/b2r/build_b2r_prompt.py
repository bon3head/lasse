"""Builds /workspace/b2r/B2R_PROMPT.md from verified box copies in /workspace/b2r/src.
Every source was fetched through cursor-github and checked by git blob at main e31d1470 (RULINGS_20 commit):
RULINGS 1-20, PLAN_V2_TRACK, MSG_PROTOCOL, spec/briefs/B2.md and audit/receipts.log (two lines read, never
lines 318-319). The eight carry-forward files (src/d17/*) come from PR #30 head d17082f3, checked by blob.
HARD BLINDNESS: no seal, arm, snapshot, prereg, salt, seed list, hold-out label or persona file is a source.
The public design file of the B2r seal is not a source and is never named here.
Usage: python3 build_b2r_prompt.py "<h:mm AM/PM>" <base sha, 40 hex>   (time from `date`, ET)"""
import hashlib, re, sys
S = '/workspace/b2r/src/'
OUT = '/workspace/b2r/B2R_PROMPT.md'
VERIFIED_BASES = ('e31d14700ab8ce40b5cdf38d888accc33ddab6c7',)
D17 = 'd17082f3f70b7f57a9cf2f3d80d88fa8e601dc98'
if len(sys.argv) != 3 or not re.fullmatch(r'\d{1,2}:\d\d (AM|PM)', sys.argv[1]) or not re.fullmatch(r'[0-9a-f]{40}', sys.argv[2]):
    raise SystemExit('usage: build_b2r_prompt.py "<h:mm AM/PM>" <base sha 40 hex>')
STAMP, BASE = sys.argv[1], sys.argv[2]
if BASE not in VERIFIED_BASES: raise SystemExit('base %s not re-verified; re-check sources first' % BASE)
B8 = BASE[:8]
def raw(n): return open(S + n, 'rb').read()
def rd(n): return raw(n).decode('utf-8')
def sha(n): return hashlib.sha256(raw(n)).hexdigest()
def blob(n):
    b = raw(n); return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
EXPECT = [('B2.md', '0c4f76e3', 'd33becc6'), ('PLAN_V2_TRACK.md', '423b1da7', '8f1e711e'), ('MSG_PROTOCOL.md', '484797de', '14cb66fe'),
          ('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'), ('U0_GATE_RULINGS_10.md', 'd58074fc', '8b5f72c2'),
          ('U0_GATE_RULINGS_11.md', '9116aa97', '7e958dae'), ('U0_GATE_RULINGS_12.md', '1b392f5e', 'c9362168'),
          ('U0_GATE_RULINGS_13.md', '62267540', 'd5f600ab'), ('U0_GATE_RULINGS_14.md', '2a5e029c', '25585974'),
          ('U0_GATE_RULINGS_15.md', 'af6ec9cb', '267ec9a3'), ('U0_GATE_RULINGS_16.md', '57328d90', 'e035aaeb'),
          ('U0_GATE_RULINGS_17.md', '4da06bb2', 'dd1ecf3a'), ('U0_GATE_RULINGS_18.md', '812246a8', '9271d8ab'),
          ('U0_GATE_RULINGS_19.md', 'd80bef41', '7efaf568'), ('U0_GATE_RULINGS_20.md', '45d320df', '62e26b29'),
          ('receipts.log', '359c9ce2', '508c7fc1'),
          ('d17/rec_v3.py', '40b83831', 'f8506d38'), ('d17/test_rec_v3.py', '4bd713b7', '72c60310'),
          ('d17/self_check.json', '0fc20c76', 'c6d7556b'), ('d17/embeddings.py', '9061d0b5', '33a3ed4c'),
          ('d17/test_embeddings.py', '1a36c895', '78e1ed3f'), ('d17/requirements-v2.txt', 'fff1ed6c', 'fd89324f'),
          ('d17/pyproject.toml', '05c1b17c', 'e88948ae'), ('d17/index.json', '5d52e161', 'b3aae6ee')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
RP = 'audit/phase1/'
def rpath(n): return ('audit/' + n) if n in ('receipts.log', 'MSG_PROTOCOL.md') else ('spec/briefs/B2.md' if n == 'B2.md' else RP + n)
def ref(n): return '`%s` (sha256 %s, git blob %s)' % (rpath(n), sha(n), blob(n))
def lines(n): return rd(n).split('\n')
plan = lines('PLAN_V2_TRACK.md')
assert plan[168] == '### B2 rec-v3 ranker (90 agent-min)' and plan[184].startswith('- **Deps:** B1, A1.')
assert plan[178].startswith('- **VOID:** if any hold-out item appears in the builder') and plan[182] == '  - A syn_cs_cl unit at 0.0 FAILS (c).'
assert plan[175] == '  - (c) syn_cs_cl and syn_cs_lg each have mean hold-out NDCG@8 > 0'
assert plan[80].startswith('- **Kill:** a unit is killed at 3 FAILs or 2x budget, with no counter reset.')
assert plan[81].startswith('- **Cap:** at most 5 agents running at once')
brief = lines('B2.md')
assert brief[22].startswith('  - (c) for each p in {syn_cs_cl, syn_cs_lg}, the paired LB95 of (NDCG_v3 - NDCG_rand)')
assert brief[29].startswith('  - (c): v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each: PASS.')
assert brief[17] == '- **Files (write only these):** `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json`.'
assert brief[33] == '- **Tier:** A (Opus 5.5 or GPT-5.6 Sol, high effort).' and brief[34] == '- **Budget:** 90 agent-min.'
assert brief[14].startswith('  - `impl.recommender.rec_v3.RecV3(embeddings, seed)`')
rec = lines('receipts.log')
R375, R443 = rec[374], rec[442]
assert R375.startswith('2026-10-25 10:49 PM ET | RESULT | B2 FAIL-redo | PR#30 head d17082f3 |') and 'excluded_persona_seeds' in R375
assert R443.startswith('2026-10-26 12:15 PM ET | METRIC-OK | B2r | ref 8f24f1cb | J*=43 at m=6')
SIG = re.compile(r'σ_P [0-9.]+, ')
assert len(SIG.findall(R443)) == 1
R443_Q = SIG.sub(lambda m: 'σ_P [value withheld under hard blindness; see gate question Q4], ', R443)
assert rec[372].startswith('2026-10-25 10:35 PM ET | VERDICT | B2 SEAL |') and 'PRIMARY FAIL' in rec[372]
for i, tag in ((407, '~4 agent-min'), (424, '~3/10 agent-min'), (425, '~6 agent-min'), (410, 'budget ~135 agent-min; >60 extra goes back to Justin')):
    assert tag in rec[i], (i, tag)
assert rec[410].startswith('2026-10-26 11:28 AM ET | DECISION | B2r | Justin verbatim')
src_d17 = lines('d17/rec_v3.py')
assert src_d17[134].strip() == 'def __init__(' and src_d17[333].strip() == 'model = RecV3(' and src_d17[339].strip() == 'model.fit(profile, events, store=store)'

# ---- what is quoted from RULINGS_12..19 and what is withheld (line -> reason) ----
WH = {
 12: {3: 'pins the persona catalog and snapshot files; hold-out inputs (HARD BLINDNESS: no snapshot or persona file)',
      **{i: 'item 2 (generator recipe and seed string): persona definitions are hold-out items under U0_GATE_RULINGS item 2; seal-internal; binds Lingxi\'s finished generator step only' for i in range(7, 23)},
      24: 'item 3 (re-pilot): binds Verdict only; it names the burned B2 seal\'s seeds and random arm (B2 seal material)',
      **{i: 'item 4 (re-size): binds Axiom and Grok Bot; its toy sigma_P equals a measured pilot value, and no ruling gives sigma_P to the builder; its outcome rule is restated in RULINGS_14 item 5, quoted' for i in range(26, 30)}},
 13: {2: 'header: names a catalog entry\'s kind and its usable-seed count from a pilot run (persona-level hold-out information); binds Verdict',
      7: 'item 4: states how hold-out membership is built; seal-internal'},
 14: {}, 15: {},
 16: {2: 'header: carries the measured sigma_P value; no ruling gives sigma_P to the builder',
      7: 'item 1: besides J* = 43 at m = 6 (official; quoted in condition 1 via RULINGS_17 item 1) and the 5(iii) projection of about 33 agent-min under 60 (Verdict confirms it before the seal), it gives two J* upper bounds that encode sigma_P, which no ruling gives the builder',
      14: 'item 4 (kind mix): the kind composition of catalog entries (persona-definition information); seal-internal; its ASK path is Justin\'s'},
 17: {2: 'header: names the seal\'s private and public design files; no ruling makes them builder-visible',
      4: 'Amends line: names a path under audit/phase2/b2/ outside a prohibition; its substance is in items 3 and 4, quoted'},
 18: {2: 'header: names the seal\'s public design file; no ruling makes it builder-visible'},
 19: {5: 'Checked-against line: names a path under audit/phase2/b2/ outside a prohibition; its substance is in item 2, quoted',
      7: 'item 1, opening sentence: states how hold-out membership is built and how many pairs overlap the burned seal by chance; seal-internal (Verdict\'s seal.py). Its sub-points (salt and seeds shared = 0, else VOID; overlap logged as a count) are quoted. For you nothing changes: you still never read the burned seal'},
      20: {2: 'header: names the files and hashes of the new seal revision and its term lists (seal material; never named to the builder)',
      7: 'item 1: states how hold-out membership is built and a trial-scan count tied to it; seal-internal',
      8: 'item 2: names the secret-term list, its hash and its size (seal material). Its rule is restated in "Hard blindness": the VOID terms are the seal\'s secret terms, over the full RULINGS_19 item 4 scope, 0 hits or VOID',
      9: 'item 3: names the paper-id term list by hash (seal material). Its rule is restated in "Hard blindness": paper-id hits in your files are a diagnostic count only, never a VOID',
      13: 'item 5, second toy: states the size of the private seed list (seal material). Its point is restated: a secret term in self_check.json VOIDs',
      15: 'item 6: names the new seal revision\'s files and hashes (seal material); binds Verdict only'},
}
EXPECT_LEN = {12: 31, 13: 9, 14: 19, 15: 15, 16: 15, 17: 22, 18: 11, 19: 16, 20: 17}
BINDS = {
 12: 'item 1: B2r estimand and bars (Verdict scores; you build). item 5: the fresh seed list is never shown to you.',
 13: 'items 1-3, 5, 6: Verdict\'s pilot and seal walk (context; no action for you).',
 14: 'items 2 and 5: sizing and the CLOSED FAIL / ASK-JUSTIN outcomes that end B2r; items 1, 3, 4, 6: Axiom, Verdict and gate order (context).',
 15: 'all items: Verdict\'s and Axiom\'s seating rule (context; no action for you).',
 16: 'item 1 (withheld; J* = 43 at m = 6 is official): the official J; items 2, 3: Verdict\'s fill and guard (context); item 5: this prompt\'s quoting duty.',
 17: 'item 1: the 11:05 AM ET conditions this prompt answers; item 4: the exact RecV3 API you must keep; item 6: the secondary bar is not yours; items 2, 3, 5: Verdict (context); item 7: quoting duty.',
 18: 'item 1: you never read the burned seal; item 2: the CONFIRM blindness scan on your head; item 3: no category-fill file and no outside category data; item 4: Verdict\'s prereg (context); item 5: quoting duty.',
 20: 'items 2-3 (withheld, restated in Hard blindness): which terms VOID at the CONFIRM scan; items 4-5: Verdict (context); item 7: bar (c) text; item 8: quoting duty. Its Amends line corrects RULINGS_19\'s "PLAN L180" to L179.',
 19: 'items 2-3: which bar (c) text governs; item 4: the VOID scan covers your diff, caches, logs, artifacts and self_check.json; item 5: L173 superseded and the secondary NOT RUN; item 6: quoting duty.',
}
def quote_file(k):
    n = 'U0_GATE_RULINGS_%d.md' % k
    L = lines(n)
    assert len(L) == EXPECT_LEN[k] + 1 and L[-1] == '', (n, len(L))
    L = L[:-1]
    wh = WH[k]
    for i in wh: assert L[i-1].strip(), (n, i)
    out = ['### RULINGS_%d: %s' % (k, ref(n)), '', 'Binds: ' + BINDS[k], '']
    blk, start = [], None
    def flush():
        if blk:
            out.extend(['Lines %d-%d, word for word:' % (start, start + len(blk) - 1), '', '```text'] + blk + ['```', ''])
    i = 1
    while i <= len(L):
        if i in wh:
            flush(); blk, start = [], None
            j = i
            while j + 1 <= len(L) and (j + 1) in wh and wh[j + 1] == wh[i]: j += 1
            out.append('- Withheld, line%s %s: %s.' % ('s' if j > i else '', ('%d-%d' % (i, j)) if j > i else str(i), wh[i]))
            out.append('')
            i = j + 1; continue
        if start is None: start = i
        blk.append(L[i-1]); i += 1
    flush()
    return out

# ---- condition 8 grep over every RULINGS file ----
G = re.compile(r'B2|rec_v3|(?i:seal)|rho_hat|n_u')
F = re.compile(r'88a24f42|0fb5d985|phase2/b2|B2r_pilot|d71b642|9b7dbe8c|(?i:salt)|b0047741|a34b771e|recompute_v|out_run|cd5ad037|d925e840|(?i:public design)')
NUM = re.compile(r'(sigma|σ|rho|ρ|J\*|n_u|n\*|ICC|k0|MSB|MSW|SD\(D\)|σ_D|sigma_D|sigma_h)[^.;,]{0,25}?\d')
FORBID_CTX = {(8, 7), (9, 4)}          # the id appears only inside a prohibition: quote
FORCE_W = {(4, 19): 'NUM'}             # old-design n* number not caught by the pattern
REASON = {'SEAL': 'names B2 seal, pilot or arm material (ids, inputs, arm path or salt) outside a prohibition',
          'NUM': 'carries a number of the old B2 sizing design (sigma, rho, n_u, m or n*) or its guard; no ruling gives it to the B2r builder, and RULINGS_14 item 2 replaced that sizing for B2r'}
def grep_section():
    out, cnt = [], {'Q': 0, 'W': 0, 'Q-above': 0, 'W-above': 0}
    out.append('| file | line | status |')
    out.append('|---|---|---|')
    quoted = []
    for k in range(2, 21):
        n = 'U0_GATE_RULINGS.md' if k == 1 else 'U0_GATE_RULINGS_%d.md' % k
        for i, l in enumerate(lines(n), 1):
            if not G.search(l): continue
            if k >= 12:
                st = 'W-above' if i in WH[k] else 'Q-above'
                out.append('| RULINGS_%d | %d | %s |' % (k, i, 'withheld above (reason given there)' if st == 'W-above' else 'quoted above'))
            else:
                if (k, i) in FORCE_W: st, why = 'W', REASON[FORCE_W[(k, i)]]
                elif (k, i) in FORBID_CTX: st, why = 'Q', ''
                elif F.search(l): st, why = 'W', REASON['SEAL']
                elif NUM.search(l): st, why = 'W', REASON['NUM']
                else: st, why = 'Q', ''
                name = 'RULINGS' if k == 1 else 'RULINGS_%d' % k
                out.append('| %s | %d | %s |' % (name, i, 'quoted below' if st == 'Q' else 'withheld: ' + why))
                if st == 'Q': quoted.append((name, n, i, l))
            cnt[st] += 1
    out.append('')
    out.append('Totals: %d matching lines; %d quoted below, %d withheld below, %d quoted in the RULINGS_12-20 section, %d withheld there.' % (sum(cnt.values()), cnt['Q'], cnt['W'], cnt['Q-above'], cnt['W-above']))
    out.append('')
    last = None
    for name, n, i, l in quoted:
        if name != last:
            out.extend(['%s, %s:' % (name, ref(n)), '']); last = name
        out.extend(['Line %d:' % i, '', '```text', l, '```', ''])
    return out

def P(a, b): return plan[a-1:b]
T = []
A = T.append
def X(xs): T.extend(xs)
A('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=B2r builder | unit=B2r | ref=brief %s @ main %s' % (STAMP, sha('B2.md')[:8], B8))
A('')
A('# Lassë V2 unit B2r launch prompt (fresh run of B2 rec-v3; build head only)')
A('')
A('Repo: bon3head/lasse. Start from main at %s (%s). Create your own branch, `cursor/v2-b2r`, and open a draft PR into main when you are done. Your unit is B2r: the fresh run of B2 (rec-v3 ranker) that Justin ordered at 11:03 AM ET today ("Fresh run, new seal; Axiom sizes it"). Your only job is to produce a clean, Plan-Auditor-gated build head that carries B2\'s finished code byte-identical. You write no new recommender logic. The brief at the end of this prompt is spec/briefs/B2.md (sha256 %s, git blob %s). Before you start, check that the brief file on main hashes to that value, and stop with a STALL note in the PR if it does not. Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` or `spec/` are relative to the repo root.' % (B8, BASE, sha('B2.md'), blob('B2.md')))
A('')
A('## Hard blindness (read first; it overrides everything below, including the brief)')
A('')
X(['- You never run the seal, the sealed run, any pilot or re-pilot, or any hold-out scoring. Verdict does that. You never score a bar, primary or secondary.',
   '- You never receive, open, fetch, list, grep or reference any seal, arm, snapshot, prereg, salt, seed-list, persona, label or hold-out file, and no such file is attached to this prompt.',
   '- You must not open anything under `audit/data/B2r_seal/` at all, and nothing under `audit/data/B2r_*` (for example `audit/data/B2r_pilot/*`, `audit/data/B2r_gen/*`).',
   '- B2 seal material is forbidden: PREREG 88a24f42, out 0fb5d985, `audit/phase2/b2/*`, `audit/data/B2r_pilot/*`, and the d71b642 inputs. Never read them, fetch them or point any tool at them.',
   '- Do not open anything under `audit/` except the three audit paths in your write list (see below), and then only through `git checkout`/`git show` of commit %s and the self-check command. In particular, do not open `audit/receipts.log`, any `audit/phase1/` file (rulings, personas, specs), any `pool.json`, or the B1 cache files beyond what the code itself loads in tests. Everything you need from the rulings is quoted below.' % D17[:8],
   '- No category-fill file and no outside category data (RULINGS_18 item 3). Do not create, copy, download or use any category-fill file, paper-metadata file or category data from outside the repo\'s snapshot path that the seal reads. Your tests use only the synthetic fixtures already in `test_rec_v3.py`. If you think a fill is needed, STALL: do not write one.',
   '- Do not run the embeddings build CLI (`python -m impl.recommender.embeddings ...`), do not rebuild the B1 cache, and do not download model weights.',
   '- Verdict scans your build head tree, your PR diff, every cache directory your build wrote or read, your logs and artifacts, and `self_check.json` for the seal\'s secret terms at CONFIRM. 0 hits is required; 1 or more VOIDs the run. Paper-id hits in files you write are recorded as a diagnostic count only and are never a VOID (RULINGS_18 item 2, RULINGS_19 item 4, RULINGS_20 items 2-3). You cannot run this scan, since you never hold the terms; keep your head to the eight files below and nothing else.',
   '- Reading any of the above is VOID (U0_GATE_RULINGS item 2 and the brief\'s Inputs line, quoted below). If a tool, test or file ever shows you hold-out material, stop at once and STALL with what happened; do not copy it anywhere.',
   ''])
A('## Fleet cap and process')
A('')
A('Fleet cap: at most 5 concurrent builder agents across all Lassë work (PLAN_V2_TRACK:82), 1 agent per unit. You are B2r\'s only agent and you must not spawn any agents. You are not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. Use normal commits only: no force-push, no amending a pushed commit, no history rewrite. Don\'t grade yourself. Report what the self-tests show; Verdict alone scores the bars.')
A('')
A('## Tier, budget and kill (condition 6)')
A('')
X(['- Tier A, model claude-opus-5-5, effort high (brief L34 "A (Opus 5.5 or GPT-5.6 Sol, high effort)"; B2 launched on the same model at 4:25 PM ET Oct 25).',
   '- Budget: 90 agent-min, the B2 line (PLAN_V2_TRACK L169 "B2 rec-v3 ranker (90 agent-min)"; brief L35), as "B2r 90" in RULINGS_12\'s header, quoted below. The work is a byte-identical carry plus tests, so it should take a small part of that.',
   '- Where the B2r minutes come from: Justin\'s DECISION at 11:28 AM ET put B2r at about 135 agent-min, the B2 line\'s 90 plus at most 60 extra for generation, pilots and the seal; past 60 extra goes back to Justin (RULINGS_12 header). Extra logged on main so far: the sizing pilot about 4 agent-min, the generator about 3 agent-min, its CONFIRM about 6 agent-min, a re-pilot about 3.5 compute-min, and a seal projection of about 33 agent-min (RULINGS_16 item 1). Pilot minutes count against the approved 1080 (RULINGS_11 item 6, quoted below). A fleet running total against 1080 is not logged on main at %s; Grok Bot keeps the running B2r extra. If the total goes over, it goes to Justin. None of this is yours to log.' % B8,
   '- Budget 90 agent-min; kill at 3 FAILs or 180 agent-min, starting at 1 of 3. Any spend past 90 agent-min is an ASK-JUSTIN (through Grok Bot) before you continue; Justin\'s 11:28 AM budget word for B2r is about 135 including the persona path already spent.',
   '- Kill: at 3 FAILs or 2x budget (180 agent-min), with no counter reset (PLAN_V2_TRACK L81, quoted below). B2 has 1 FAIL on record (Verdict\'s B2 seal at 10:35 PM ET Oct 25, receipts.log line 373). With no reset, B2r starts at 1 of 3. Pilots and re-pilots never count. A STOP or ASK-JUSTIN is not a FAIL (RULINGS_17 item 6).',
   ''])
A('## Write list (only these 8 files)')
A('')
W8 = [('mvp/meta-ai-v0/impl/recommender/rec_v3.py', 'd17/rec_v3.py', 'brief'),
      ('mvp/meta-ai-v0/impl/recommender/tests/test_rec_v3.py', 'd17/test_rec_v3.py', 'brief'),
      ('audit/data/B2/self_check.json', 'd17/self_check.json', 'brief; regenerated by you (step 6)'),
      ('mvp/meta-ai-v0/impl/recommender/embeddings.py', 'd17/embeddings.py', 'B1 carry-forward'),
      ('mvp/meta-ai-v0/impl/recommender/tests/test_embeddings.py', 'd17/test_embeddings.py', 'B1 carry-forward (importorskip inside the test body, RULINGS_7 item 4)'),
      ('mvp/meta-ai-v0/impl/recommender/requirements-v2.txt', 'd17/requirements-v2.txt', 'B1 carry-forward'),
      ('mvp/meta-ai-v0/pyproject.toml', 'd17/pyproject.toml', 'markers line only (`slow`, RULINGS_7 item 4)'),
      ('audit/data/B1/index.json', 'd17/index.json', 'B1 carry-forward')]
A('The brief\'s line is `**Files (write only these):** `impl/recommender/rec_v3.py`, `impl/recommender/tests/test_rec_v3.py`, `audit/data/B2/self_check.json``. B2 also carried five B1 files under the 4:24 PM ET Oct 25 grants "(a) carry-forward allowance in prompt granted; (b) pyproject markers-only granted". B2r carries the same 8 files. The five extra files are allowed only if Plan Auditor puts the allowance phrase in the GATE-PASS line (gate question Q2). Every file must end byte-identical to PR #30 head %s, except `self_check.json`, which you regenerate:' % D17[:8])
A('')
A('| path | sha256 at %s | git blob | why |' % D17[:8])
A('|---|---|---|---|')
for p, n, why in W8: A('| `%s` | %s | %s | %s |' % (p, sha(n), blob(n)[:8], why))
A('')
A('Any other changed path, or any code change to these files, is a STALL, not a fix. No category-fill path is added: the list of added category-fill paths is empty (condition 4, RULINGS_18 item 3).')
A('')
A('## Steps')
A('')
X(['1. Check the brief hash and the base. `git fetch origin %s` (PR #30 head). Do not check out the PR #30 branch as a whole and do not read its other history.' % D17,
   '2. Record your environment: `python3 --version` and the full `python3 -m pip freeze`, plus every package you install yourself (name, version, command). Install only what the recommender tests import (numpy, scikit-learn, jsonschema, pytest). Do not install torch, transformers or adapters, and do not add a dependency anywhere.',
   '3. On the untouched base, from `mvp/meta-ai-v0/`, run `python3 -m pytest impl/recommender -W error -q` and `python3 -m pytest impl/backend -q` and keep both summary lines.',
   '4. `git checkout %s -- <the 8 paths above>`. Then check that each of the 8 files hashes (sha256 of the raw bytes) to the table value, and that `git diff %s -- <the 8 paths>` is empty. A mismatch is a STALL.' % (D17, D17),
   '5. Check the API (RULINGS_17 item 4): `python3 -c "import inspect; from impl.recommender.rec_v3 import RecV3; print(list(inspect.signature(RecV3.__init__).parameters)); print(list(inspect.signature(RecV3.fit).parameters))"` must print exactly `[\'self\', \'embeddings\', \'seed\', \'categories\', \'texts\']` and `[\'self\', \'profile\', \'swipe_events\', \'extra\', \'store\']`. Anything else is a STOP: report it, do not adapt.',
   '6. From `mvp/meta-ai-v0/`, run `python3 -m pytest impl/recommender -W error -q` and `python3 -m pytest impl/backend -q`, then `python3 -m impl.recommender.tests.test_rec_v3 --self-check ../../audit/data/B2/self_check.json`. Report the new sha256 of `self_check.json` and whether it equals c6d7556b; if it differs, give the unified diff and its cause (for example, torch absent).',
   '7. Commit once ("B2r: carry PR #30 head %s byte-identical; regenerate self_check"), push `cursor/v2-b2r`, open a draft PR into main, and stop. `git diff --name-only %s..HEAD` must list only the 8 paths. Then post your RESULT and do nothing else.' % (D17[:8], B8),
   ''])
A('## The 11:05 AM ET conditions 1-8 (source: RULINGS_17 item 1, quoted below)')
A('')
A('1. Sizing, word for word, from Axiom (message time 12:15 PM ET, receipts.log line 443; the official J* is Axiom-2, 12:14 PM ET, RULINGS_16 header and item 1). The line, with one value withheld:')
A('')
X(['```text', R443_Q, '```', ''])
X(['   For B2r, condition 1 reads as J* = 43 against n_eff = J at m = 6, with the per-persona mean as the unit, and the rho quoted is the re-pilot\'s 0.409 (RULINGS_17 item 1). The governing rule is J* = ceil((2.4866 * sigma_P / 0.05)^2) at m = 6 (RULINGS_14 item 2). Toy that can PASS and FAIL (RULINGS_17 item 3): n_eff 43 with J*_post 46 logs J*_post and goes on to the bars (PASS); n_eff 42 FAILS by RULINGS_14 item 5(ii). None of this is computed or checked by you.',
   '2. Fresh hold-out: Verdict seals a fresh hold-out with a new private seed and a fresh seed list that is never shown to you (RULINGS_12 item 5). The new seal reuses none of the burned seal\'s salt or seeds (RULINGS_18 item 1). You never use or refer to PREREG 88a24f42 or out 0fb5d985, nor any persona, paper or label from that seal.',
   '3. What the builder saw: in B2\'s FAIL-redo, the builder "saw key name excluded_persona_seeds in pool.json, not contents" (receipts.log line 375, quoted here in full):',
   '',
   '```text', R375, '```',
   '',
   '   A key name from the old pool file names no member, seed or label of the new hold-out: the new seed list is fresh and private (RULINGS_12 item 5), and the new seal shares no salt or seed with the old one (RULINGS_18 item 1, as amended by RULINGS_19). You receive nothing from the new seal. You must not open any `pool.json` or any path under `audit/data/B2r_seal/`. Verdict confirms this at the seal and scans your head at CONFIRM, or the run is VOID (RULINGS_18 item 2, RULINGS_19 item 4, RULINGS_20 item 2).',
   '4. Pool category fill: none. The added-path list is empty. The redo fixed missing categories through `texts=` inside rec_v3.py, and the seal builds categories and texts from its own snapshot, sha 2d1e802a, which is the condition-4 sha (RULINGS_18 item 3). You must not open that snapshot. Writing any category or paper-metadata data STOPs the run before scoring.',
   '5. The bars, word for word: PLAN_V2_TRACK L169-185, quoted below, with the RULINGS_19 markings.',
   '6. Budget: see "Tier, budget and kill" above.',
   '7. Carry-forwards from the 35fda24e redo: the cs_lg empty-seed fix (zero-seed centroid fallback plus title/abstract interest match) and the self_check skip-count fix are in `rec_v3.py` sha256 %s (blob %s) and `test_rec_v3.py` sha256 %s (blob %s, the `test_fix1_*` tests), with `self_check.json` sha256 %s (blob %s) at %s. You carry them byte-identical (step 4).' % (sha('d17/rec_v3.py'), blob('d17/rec_v3.py')[:8], sha('d17/test_rec_v3.py'), blob('d17/test_rec_v3.py')[:8], sha('d17/self_check.json'), blob('d17/self_check.json')[:8], D17[:8]),
   '8. The RULINGS grep for B2, rec_v3, seal, rho_hat and n_u: see "Condition 8 grep" below.',
   ''])
A('## Secondary bar: who runs it and where it is logged (RULINGS_17 item 6, RULINGS_19 item 5)')
A('')
A('Secondary bar (>= 0.7269): owner = Verdict, scored on sealed lasse-v1 94fb621c, logged in Verdict\'s CONFIRM receipt line (precedent receipts L198, L213, L217). If Verdict says it is barred from 94fb621c, it must cite the rule, and that becomes ASK-JUSTIN; the bar is not dropped. You (the builder) never touch 94fb621c.')
A('')
A('Source: Plan Auditor GATE-REVISE at 12:58 PM ET (context for RULINGS_17 item 6 and RULINGS_19 item 5). You run no part of it.')
A('')
A('## Binding rulings, RULINGS_12 through RULINGS_20')
A('')
A('These are quoted word for word, line by line, except the lines marked withheld. A line is withheld only under the hard blindness above: it carries persona, seal-design, snapshot, salt or seed material, a sigma_P value, or a path no ruling makes builder-visible. Each withheld line gives its reason. Where an item only binds Verdict, Axiom or Justin, it is still quoted when safe and marked as context.')
A('')
for k in range(12, 21): X(quote_file(k))
A('### Other binding items')
A('')
U1 = lines('U0_GATE_RULINGS.md'); U3 = lines('U0_GATE_RULINGS_3.md'); U11 = lines('U0_GATE_RULINGS_11.md')
assert U1[4].startswith('2. Z1.2 B2 VOID: CONFIRMED.') and U3[9].startswith('3. Launch-gate rule') and U11[8].startswith('6. The pilot')
X(['The VOID definition, %s lines 5-6:' % ref('U0_GATE_RULINGS.md'), '', '```text', U1[4], U1[5], '```', '',
   'The launch-gate quoting rule, %s line 10:' % ref('U0_GATE_RULINGS_3.md'), '', '```text', U3[9], '```', '',
   'Pilot minutes, %s line 9:' % ref('U0_GATE_RULINGS_11.md'), '', '```text', U11[8], '```', ''])
A('## Condition 8 grep: every RULINGS line matching B2, rec_v3, seal, rho_hat or n_u')
A('')
A('Pattern: `B2|rec_v3|(?i:seal)|rho_hat|n_u`, over U0_GATE_RULINGS_2.md to _20 at main %s. Each matching line is quoted word for word or withheld with a reason.' % B8)
A('')
X(grep_section())
A('## Plan: PLAN_V2_TRACK, %s' % ref('PLAN_V2_TRACK.md'))
A('')
A('Lines 169-185, word for word (the bars, secondary and VOID rule, unchanged):')
A('')
X(['```text'] + P(169, 185) + ['```', ''])
X(['Markings required by RULINGS_19:',
   '- L173, the clause "n_u sized with sigma_h 0.0896", is superseded by RULINGS_14 item 2 (J = 43) for B2r (RULINGS_19 item 5).',
   '- L176 and brief L23: bar (c) is governed by PLAN L173-176, and brief L23 is its operationalization, the per-persona paired LB95 (RULINGS_19 item 2). Both lines, word for word:', '',
   'PLAN_V2_TRACK L176 (%s):' % ref('PLAN_V2_TRACK.md'), '', '```text', plan[175], '```', '',
   'spec/briefs/B2.md L23 (%s):' % ref('B2.md'), '', '```text', brief[22], '```', '',
   '- L183\'s (c) toy "A syn_cs_cl unit at 0.0 FAILS (c)" was written for a per-unit reading. The operative toy for B2r is brief L30 (RULINGS_19 item 3):', '',
   '```text', brief[29], '```', '',
   '- L177, the secondary bar of at least 0.7269: owner Verdict, per the "Secondary bar" section above (RULINGS_17 item 6, RULINGS_19 item 5).',
   '- L179, VOID (RULINGS_20\'s Amends line corrects RULINGS_19\'s citation "PLAN L180" to L179): the scan scope is your diff, caches, logs, artifacts and self_check.json (RULINGS_19 item 4); the VOID terms are the seal\'s secret terms, and paper-id hits are a diagnostic count only (RULINGS_20 items 2-3).', '',
   'Lines 81-82, word for word:', '', '```text'] + P(81, 82) + ['```', ''])
A('## Interface you keep (RULINGS_17 item 4; the brief\'s L15 constructor line is stale for B2r)')
A('')
X(['At %s (`rec_v3.py` blob %s) lines 135-141, 179-185 and 334-340, word for word:' % (D17[:8], blob('d17/rec_v3.py')[:8]), '', '```python'] + src_d17[134:141] + ['...'] + src_d17[178:185] + ['...'] + src_d17[333:340] + ['```', '',
   'You change none of it. The seal builds the model as at L334-340 with `store=None` and flag `rec_v3_outcome` off; that is Verdict\'s, not yours.', ''])
A('## Brief overrides for B2r')
A('')
A('The brief appended below is the locked B2 brief. For B2r: its L15 constructor line is stale and the API is the one in "Interface you keep" (RULINGS_17 item 4); its L24 sizing is replaced (RULINGS_17 item 3); and its L3 input `audit/phase1/U2B2_DQ_SPEC_v2.md` is not opened by you, since its sizing floor is replaced for B2r (RULINGS_14 item 2) and the hard blindness forbids `audit/phase1/`. Everything else in the brief stands.')
A('')
A('## Open carry-forwards that are not yours')
A('')
X(['- The checks that RULINGS_9 items 2-3 and RULINGS_10 item 2 DEFER "to the unit that wires B2 in" stay deferred. B2r does not wire rec-v3 into the backend or UI. Do not touch `impl/backend/` or `impl/swipe-ui/`.',
   '- Turning rec-v3 on by default is always Justin\'s call. Keep flag `rec_v3` default-off.', ''])
A('## Open questions for the gate (each with the default this prompt uses)')
A('')
X(['- Q2. Write list: the brief allows 3 files; B2r carries 5 more, as B2 did under grants (a) and (b) at 4:24 PM ET Oct 25. Default: Plan Auditor puts "(a) carry-forward allowance in prompt granted; (b) pyproject markers-only granted" in the GATE-PASS line.',
   '- Q3. RULINGS_14 item 6, RULINGS_16 item 5, RULINGS_17 item 7, RULINGS_18 item 5, RULINGS_19 item 6 and RULINGS_20 item 8 ask for RULINGS_12-20 word for word, and condition 8 asks for every grep match. The hard blindness withholds the lines listed above. Default: blindness wins; every withheld line is listed by file and line with its reason.',
   '- Q4. Condition 1 asks for Axiom\'s sizing word for word; the receipt carries a sigma_P value that no ruling gives the builder. Default: that one value is withheld; J* = 43, m = 6, the unit and rho 0.409 are quoted, as RULINGS_17 item 1 lists them.',
   '- Q6. No fleet running total against 1080 is logged on main. Default: Grok Bot logs it before launch; the prompt states it is not logged.',
   '- Q7. This LAUNCH uses the stamp header of the D3 and C6 prompts, without the MSG_PROTOCOL v1.1 seq and footer. Default: Lingxi adds the seq and footer when sending; the RESULT below follows v1.1.',
   '- Q8. Base main %s, branch `cursor/v2-b2r`, the 8 files byte-identical to %s. Default as stated.' % (B8, D17[:8]),
   '- Q9. `self_check.json` is regenerated and may differ from c6d7556b by environment (torch skips). Default: commit the regenerated file and report the diff.',
   ''])
A('## What your RESULT must give (PR body)')
A('')
A('Follow audit/MSG_PROTOCOL.md v1.1 (%s, section 5). Start it with the header `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=B2r builder | to=Lingxi | unit=B2r | ref=<head sha8> | seq=<lane>-<n> | prev=<seq or none>`, taking the time from `date`, and end it with the footer line `[/LASSE] seq=<same seq> | asks=<one action or none>`; a message without a matching footer is void. Then give:' % ref('MSG_PROTOCOL.md'))
A('')
X(['- the head sha (40 hex) and the base (%s);' % BASE,
   '- your environment and the baseline summary lines from step 3;',
   '- each of the 8 files with path, sha256 and git blob, and the empty `git diff %s` check;' % D17[:8],
   '- the two signature lists from step 5, verbatim;',
   '- the pytest summary lines from step 6 (`-W error`), and the self_check sha256 with equal / differs (and the diff);',
   '- `git diff --name-only %s..HEAD`, verbatim;' % B8,
   '- a statement that you opened no file under `audit/` other than the three write-list audit paths, ran no seal, pilot or scoring, wrote no category-fill or outside category data, and saw no hold-out material;',
   '- agent-minutes used, in the form "about N of 90 agent-min", and your model.',
   '', '---', ''])
T.extend(rd('B2.md').rstrip('\n').split('\n'))
open(OUT, 'w', encoding='utf-8').write('\n'.join(T) + '\n')
b = open(OUT, 'rb').read()
print('wrote', OUT, len(b.split(b'\n')) - 1, 'lines sha256', hashlib.sha256(b).hexdigest(), 'blob', hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest())
