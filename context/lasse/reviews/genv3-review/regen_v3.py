"""Regenerate U5/B1/A2a/A2b with v3 from the verified inputs; compare to confirmed packets field by field (canonical, key-sorted)."""
import json, os, subprocess, sys, hashlib
D = '/workspace/genv3-review'; G = D + '/run/audit/tools/gen_handoff.py'; GUARD = D + '/run/blind_patterns.txt'
JOBS = {'U5': ('u5-review_myinputs', '2026-10-25T19:53:13Z', 'ac0f515d'), 'B1': ('b1-review_gen_inputs', '2026-10-25T19:53:13Z', 'ac0f515d'),
        'A2a': ('a2-review_gen_inputs', '2026-10-25T19:53:13Z', 'ac0f515d'), 'A2b': ('a2b-redo_inputs', '2026-10-25T20:33:18Z', '2c451d4e')}
os.makedirs(D + '/v3out', exist_ok=True)
def flat(v, p=''):
    if isinstance(v, dict):
        if not v: yield p, {}
        for k in sorted(v): yield from flat(v[k], p + '.' + k if p else k)
    elif isinstance(v, list):
        if not v: yield p, []
        for i, x in enumerate(v): yield from flat(x, '%s[%d]' % (p, i))
    else: yield p, v
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
for u, (inp, at, stale) in JOBS.items():
    env = dict(os.environ, HANDOFF_INPUTS=D + '/inputs_copy/' + inp, HANDOFF_BLIND_PATTERNS=GUARD); env.pop('HANDOFF_UNITS', None)
    r = subprocess.run([sys.executable, G, u, at, D + '/v3out', '--allow-stale-main', stale], env=env, capture_output=True, text=True)
    print('==', u, 'exit', r.returncode, r.stderr.strip().splitlines()[-1:] )
    if r.returncode: continue
    new = json.load(open('%s/v3out/%s_handoff.json' % (D, u))); old = json.load(open('%s/main_packets/%s_handoff.json' % (D, u)))
    print('   v3 sha256', hashlib.sha256(open('%s/v3out/%s_handoff.json' % (D, u), 'rb').read()).hexdigest()[:16])
    for k in sorted(set(old) | set(new)):
        if canon(old.get(k, '<absent>')) == canon(new.get(k, '<absent>')): continue
        a, b = dict(flat(old.get(k, '<absent>'), k)), dict(flat(new.get(k, '<absent>'), k))
        ch = [p for p in sorted(set(a) | set(b)) if a.get(p, '<absent>') != b.get(p, '<absent>')]
        print('   TOP %s: %d leaf diffs' % (k, len(ch)))
        for p in ch[:6]: print('      %s: %s -> %s' % (p, json.dumps(a.get(p, '<absent>'))[:90], json.dumps(b.get(p, '<absent>'))[:90]))
        if len(ch) > 6: print('      ...')
