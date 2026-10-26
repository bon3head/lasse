"""Builds /workspace/b2r-gen/B2R_GEN_LAUNCH_PROMPT.md (B2r step 1, pinned persona generator).
Sources: verified box copies in /workspace/b2r-gen/src, fetched through cursor-github at main
b6adf920 and checked by git blob and sha256 (RULINGS 1-11 match the copies verified for D3;
U0_GATE_RULINGS_12.md and SPEC_V2.md were fetched at b6adf920).
Usage: python3 build_b2r_gen_prompt.py "<h:mm AM/PM>"   (time from `date`, ET)
The base is fixed at b6adf920; a newer base needs a fresh re-verify and a new BASE here.
Blindness: this prompt quotes only RULINGS_12 header line 2 and items 1-2, and RULINGS (1)
item 2. RULINGS_12 items 3-5 (pilot, sizing, seal) are deliberately not passed to the builder."""
import hashlib, re, sys
S = '/workspace/b2r-gen/src/'
OUT = '/workspace/b2r-gen/B2R_GEN_LAUNCH_PROMPT.md'
BASE = 'b6adf920a870f613e876daa55233577fc0209c57'
B8 = BASE[:8]
if len(sys.argv) != 2 or not re.fullmatch(r'\d{1,2}:\d\d (AM|PM)', sys.argv[1]):
    raise SystemExit('usage: build_b2r_gen_prompt.py "<h:mm AM/PM>"')
STAMP = sys.argv[1]
def raw(n): return open(S + n, 'rb').read()
def rd(n): return raw(n).decode('utf-8')
def sha(n): return hashlib.sha256(raw(n)).hexdigest()
def blob(n):
    b = raw(n); return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
EXPECT = [('U0_GATE_RULINGS.md', '1ec8a3f9', '30000a3b'), ('U0_GATE_RULINGS_2.md', 'ebb3a30b', 'af71deb6'),
          ('U0_GATE_RULINGS_3.md', '213f0823', '3960ac3f'), ('U0_GATE_RULINGS_4.md', '055c92c0', '7cf4bbc5'),
          ('U0_GATE_RULINGS_5.md', '1e963c79', '9efeae87'), ('U0_GATE_RULINGS_6.md', 'f5b618d0', '02c45765'),
          ('U0_GATE_RULINGS_7.md', 'd99df367', '6d0d0fb1'), ('U0_GATE_RULINGS_8.md', 'cd9b9147', '9f09a059'),
          ('U0_GATE_RULINGS_9.md', 'dee88cb5', 'fe71d9de'), ('U0_GATE_RULINGS_10.md', 'd58074fc', '8b5f72c2'),
          ('U0_GATE_RULINGS_11.md', '9116aa97', '7e958dae'), ('U0_GATE_RULINGS_12.md', '1b392f5e', 'c9362168'),
          ('SPEC_V2.md', '521286a7', '73cb396f')]
for n, bp, sp in EXPECT:
    if not blob(n).startswith(bp) or not sha(n).startswith(sp): raise SystemExit('mismatch %s %s %s' % (n, blob(n), sha(n)))
def items(text):
    """Numbered items; an item runs until a blank line or the next numbered line."""
    out, cur = {}, None
    for ln in text.split('\n'):
        m = re.match(r'^(\d+)\. ', ln)
        if m: cur = int(m.group(1)); out[cur] = [ln]
        elif cur is not None and ln.startswith(' '): out[cur].append(ln)
        else: cur = None
    return {k: '\n'.join(v) for k, v in out.items()}
R12 = 'U0_GATE_RULINGS_12.md'
r12 = rd(R12).split('\n')
HDR2 = r12[1]
assert HDR2.startswith('Written 2026-10-26 11:30 AM ET. Authority: Justin DECISION 11:28 AM ET verbatim "Yes, generate personas (~45 extra min)"')
INPUTS = r12[2]
P_PATH, P_SHA = 'audit/phase1/U2B2_PERSONAS_v2.json', '451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918'
S_PATH, S_SHA = 'audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json', '2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb'
assert ('personas %s %s' % (P_PATH, P_SHA)) in INPUTS and ('snapshot %s %s' % (S_PATH, S_SHA)) in INPUTS
it12 = items(rd(R12))
assert it12[2].startswith('2. Generator, step 1 (owner Lingxi; 10 agent-min, kill at 20 or 3 FAILs).')
assert it12[1].startswith('1. Estimand (Justin 11:03 + 11:28).')
it1 = items(rd('U0_GATE_RULINGS.md'))
assert it1[2].startswith('2. Z1.2 B2 VOID: CONFIRMED.')
spec = rd('SPEC_V2.md').split('\n')
CANON = 'Canonical JSON is `json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`'
assert CANON in spec[85]
# Numbers the builder must never see (sizing results). Checked against the output below.
BANNED = ['sigma', 'rho', 'J*', 'ICC', 'J = ']
DIR = 'audit/data/B2r_gen/'
o = []; w = o.append
w('[LASSE] 2026-10-26 %s ET | LAUNCH | from=Lingxi | to=B2r-gen builder | unit=B2r step 1 (persona generator) | ref=RULINGS_12 %s item 2 @ main %s' % (STAMP, sha(R12)[:8], B8))
w('')
w('# Lassë B2r step 1 launch prompt: the pinned persona generator')
w('')
w('Repo: bon3head/lasse. Start from main at %s (%s). Create your own branch, `cursor/v2-b2r-persona-gen`, and open a draft PR into main when you\'re done. Your task is RULINGS_12 item 2, quoted in full below (`audit/phase1/%s`, sha256 %s, git blob %s). Every choice in it is already fixed; you have no free parameter. Where this prompt and item 2 differ, item 2 wins and you name the difference in your RESULT.' % (B8, BASE, R12, sha(R12), blob(R12)[:8]))
w('')
w('Fleet cap: 5 concurrent agents across all Lassë work, 1 agent per unit. You are this unit\'s only agent and you must not spawn any agents. You\'re not allowed to write `audit/receipts.log`, write main, or touch any file outside your write list. No branch ever writes `audit/receipts.log`; only main does. Use normal commits only: no force-push, no rewriting or amending a commit you have pushed, no history rewrite. Don\'t grade yourself. Report what the self-test shows, and Verdict alone scores the unit.')
w('')
w('Tier and budget: Tier B (claude-sonnet-5-5, effort high). RULINGS_12 names no model (see gate question 3). Budget 10 agent-min; the unit is killed at 20 agent-min or 3 FAILs (RULINGS_12 item 2). This sits inside B2r\'s total of about 135 agent-min, approved by Justin\'s DECISION at 11:28 AM ET, quoted word for word:')
w('')
w('> "Yes, generate personas (~45 extra min)"')
w('')
w('B2r is about 135 agent-min in total; anything beyond that goes back to Justin. If you see you will pass 20 agent-min, stop and write a STALL note in the PR rather than continue.')
w('')
w('## Blindness (hard rules; breaking any one voids the unit)')
w('')
w('- You never run a seal or a pilot, and you never receive, read or ask for any seal, arm, snapshot or hold-out file, with the single exception of the two inputs RULINGS_12 item 2 is built on (see "Inputs" and gate question 1).')
w('- Don\'t read, fetch, copy or reference B2\'s old seal material: PREREG 88a24f42, out 0fb5d985, anything under `audit/phase2/b2/`, the pilot out 9b7dbe8c and everything under `audit/data/B2r_pilot/`, and the d71b642 inputs. Don\'t read B2\'s branch or PR #30, and don\'t import `impl.recommender.rec_v3`.')
w('- Read nothing else under `audit/` beyond the two inputs below. Everything you need from the RULINGS files is quoted here; don\'t open them, `audit/receipts.log`, or any other file in `audit/phase1/` or `audit/data/`.')
w('- Add no persona, paper, tag or field beyond what item 2 generates from the two inputs. You don\'t need, and must not ask for, any sizing result or any later B2r step\'s numbers.')
w('- Steps 2-5 of B2r belong to Verdict, Axiom and Plan Auditor. You don\'t run them, see their inputs, or wait for them.')
w('')
w('## Inputs (read-only, pinned by RULINGS_12)')
w('')
w('Hash each file\'s raw bytes before you use it, and stop with a STALL note in the PR if either differs:')
w('')
w('- personas: `%s`, sha256 `%s`' % (P_PATH, P_SHA))
w('- snapshot: `%s`, sha256 `%s`' % (S_PATH, S_SHA))
w('')
w('`gen_personas.py` opens these two files and nothing else. It uses the Python standard library only, makes no network call, and takes no argv.')
w('')
w('## Write list')
w('')
w('- `%sgen_personas.py` (the one script);' % DIR)
w('- `%sB2R_PERSONAS.json` (its output);' % DIR)
w('- `%sSELFTEST.txt` (the saved self-test output; name provisional, gate question 4).' % DIR)
w('')
w('Nothing else: no tests elsewhere, no `conftest.py`, no edits under `mvp/`, `spec/` or any other `audit/` path.')
w('')
w('## Binding rulings, quoted verbatim')
w('')
w('- `audit/phase1/%s` sha256 %s (git blob %s)' % (R12, sha(R12), blob(R12)[:8]))
w('- `audit/phase1/U0_GATE_RULINGS.md` sha256 %s (git blob %s)' % (sha('U0_GATE_RULINGS.md'), blob('U0_GATE_RULINGS.md')[:8]))
w('- `spec/SPEC_V2.md` sha256 %s (git blob %s), line 86, for "canonical JSON per spec"' % (sha('SPEC_V2.md'), blob('SPEC_V2.md')[:8]))
w('')
w('### `%s` (%s), header line 2 (authority and budget)' % (R12, sha(R12)[:8]))
w('')
w('```text'); w(HDR2); w('```'); w('')
w('### `%s` (%s), item 1' % (R12, sha(R12)[:8]))
w('')
w('Quoted because it fixes what the catalog is for and which entries are 1-2. It sets no task for you beyond item 2.')
w('')
w('```text'); w(it12[1]); w('```'); w('')
w('### `%s` (%s), item 2: your task' % (R12, sha(R12)[:8]))
w('')
w('```text'); w(it12[2]); w('```'); w('')
w('### `U0_GATE_RULINGS.md` (%s), item 2' % sha('U0_GATE_RULINGS.md')[:8])
w('')
w('Quoted because it defines what counts as a hold-out item (including a persona definition) and voids any builder that reads a file Verdict creates for the seal.')
w('')
w('```text'); w(it1[2]); w('```'); w('')
w('### `spec/SPEC_V2.md` (%s), line 86 (excerpt)' % sha('SPEC_V2.md')[:8])
w('')
w('```text'); w(CANON + '; every sha256 is over canonical JSON or raw file bytes.'); w('```'); w('')
assert (CANON + '; every sha256 is over canonical JSON or raw file bytes.') in spec[85]
w('No other RULINGS item binds you. The other RULINGS files rule on other units, on Verdict\'s and Axiom\'s sizing, or on the seal, and none of them sets anything in item 2.')
w('')
w('## Checks that follow from item 2')
w('')
w('- 150 entries: 5 copied (entries 1-5) plus g001..g145 (entries 6-150). The kind cycle starts at g001 with synthetic, so g001, g002 are synthetic, g003 all_save, g004 single_topic, g005 timing_extreme, and so on; 145 = 29 full cycles, which with entries 1-5 gives exactly T3\'s {synthetic 60, all_save 30, single_topic 30, timing_extreme 30}.')
w('- The RNG is created once from the fixed seed and drawn in the per-persona order item 2 lists, persona by persona from g001. A `preference_seed` collision redraws with `rng.randrange(1, 10**6)` until it is new (which earlier seeds count: gate question 5).')
w('- The script asserts E = [cs.AI, cs.CL, cs.IR, cs.LG, cs.SE] before it generates anything, and stops on mismatch.')
w('- `B2R_PERSONAS.json` is exactly the canonical JSON bytes (SPEC_V2 line 86): no trailing newline, no other formatting.')
w('- The validator in T2 checks at least: unique `persona_id`; every category or `topic_tag` in E; entries 1-5 equal to the five 451598de objects; and the top-level fields item 2 keeps. Its FAIL copies are built in memory and never written.')
w('')
w('## Open questions for the gate')
w('')
w('None of these is ruled. Until a ruling lands, follow the stated default and name it in your RESULT; if a ruling lands before you finish, it wins.')
w('')
w('1. Inputs and blindness. RULINGS_12 item 2 cannot run without the persona catalog 451598de (entries 1-5 are copied from it) and the snapshot 2d1e802a (E and the timing_extreme draws come from it), but the launch rules bar the builder from snapshot files. Default: the builder reads exactly these two files, read-only, after the sha256 check, and nothing else; Plan Auditor confirms at this gate that they are pinned generator inputs and not seal, arm or hold-out files, or this unit does not launch.')
w('2. Gate status. RULINGS_12 item 5 gates the step-4 B2r launch prompt; it says nothing about a gate for step 1. Default: this prompt goes to Plan Auditor for one conformity check against item 2 before launch, as for every unit.')
w('3. Model. RULINGS_12 names none. Default: Tier B claude-sonnet-5-5 at high. Item 2 says "The builder has no free parameter", so Plan Auditor may rule it mechanical and drop it to Tier C composer-2.5.')
w('4. Self-test with "no argv". Default: one run of `python3 %sgen_personas.py` (from the repo root) builds the catalog in memory, runs T1-T3 (T1 generates twice in memory, and once more with the seed string "lasse-b2r-personas-v2"), writes `B2R_PERSONAS.json` and `SELFTEST.txt`, and exits non-zero if any expected PASS fails or any expected FAIL passes. The seed string is an internal function parameter only, never argv or an env var.' % DIR)
w('5. "redrawn on collision with any earlier seed". Default: "earlier" includes every `preference_seed` already in entries 1-5 and in earlier generated personas.')
w('6. Fields item 2 doesn\'t set. Default: `persona_id` is "g001".."g145"; each generated object has exactly the keys of the first entry among 1-5 of the same kind, with item 2\'s drawn values in the fields it names; any other key is copied unchanged from that entry and listed by name in your RESULT. A kind\'s fields that item 2 names but the template entry lacks (for example `topic_tag`) are added. The persona list keeps its key name from 451598de.')
w('7. Readings item 2 leaves implicit. Defaults: a paper counts once toward each of its tags for E; "snapshot papers in file order" is the order of the snapshot\'s paper list; days = (now - published_at).total_seconds() / 86400 with both parsed as timezone-aware datetimes; `round` is Python\'s built-in; "first tag of p" is in p\'s own tag order. Name each reading in your RESULT. If any is impossible on the real files, STALL.')
w('8. "byte-identical objects" under canonical JSON. Default: entry k (k = 1-5) is identical when its canonical JSON bytes equal those of the same object in 451598de; key order in the source file doesn\'t matter.')
w('9. Determinism proof and "writes ... once". Default: before your commit, run the script twice in separate processes on a clean tree, copying the first output aside, and show `cmp` and both sha256 values. The committed file is the one both runs produced. After the PR head is fixed, never regenerate it; Verdict re-runs the script on your head to check.')
w('')
w('## What your RESULT must give (PR body)')
w('')
w('Start it with the stamp line `[LASSE] <date> <h:mm AM/PM> ET | RESULT | from=B2r-gen builder | to=Lingxi | unit=B2r step 1 | ref=<head sha8>`, taking the time from `date`. Then give:')
w('')
w('- the head sha (full 40 hex) and the base (%s);' % BASE)
w('- every file you changed (all three) with its path, sha256 of the raw bytes, and git blob;')
w('- the input check: sha256 of both inputs as you computed them;')
w('- the determinism proof: two separate runs, both sha256 values of `B2R_PERSONAS.json`, and `cmp` showing the outputs are byte-identical; plus T1\'s in-process result and its different-seed FAIL case with that sha;')
w('- `SELFTEST.txt` verbatim, with each toy\'s PASS case and each FAIL case by name: T1 (2 cases), T2 (4 cases), T3 (2 cases), and the counts "expected PASS m/m, expected FAIL k/k" (8 cases in all);')
w('- the catalog facts: entry count, kind counts, E as asserted, the `variant` string, and the number of `preference_seed` redraws;')
w('- how you handled each gate question, and every field you copied under question 6;')
w('- `python3 --version`, agent-minutes used in the form "about N of 10 agent-min", and your model.')
w('')
txt = '\n'.join(o) + '\n'
low = txt.lower()
for b in BANNED:
    hit = [ln for ln in txt.split('\n') if b.lower() in ln.lower()]
    if hit: raise SystemExit('banned token %r in %d line(s)' % (b, len(hit)))
open(OUT, 'w', encoding='utf-8').write(txt)
print('wrote', OUT, 'base', BASE)
