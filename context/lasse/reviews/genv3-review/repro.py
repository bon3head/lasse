"""Reproduce confirmed packets with their recorded generator from each candidate input copy; report byte-equality."""
import hashlib, itertools, os, subprocess, sys, tempfile, json
D = '/workspace/genv3-review'; GUARD = D + '/run/blind_patterns.txt'
CONF = {u: open('%s/main_packets/%s_handoff.json' % (D, u), 'rb').read() for u in ('U5', 'B1', 'A2a', 'A2b')}
GEN = {'U5': (D + '/hist/gen_handoff.c519a13f.py', None, '2026-10-25T19:53:13Z'),
       'B1': (D + '/hist/gen_handoff.c519a13f.py', None, '2026-10-25T19:53:13Z'),
       'A2a': (D + '/hist/gen_handoff.c519a13f.py', None, '2026-10-25T19:53:13Z'),
       'A2b': (D + '/hist/a394/audit/tools/gen_handoff.py', None, '2026-10-25T20:33:18Z')}
for u, (g, units, at) in GEN.items():
    for inp in sorted(os.listdir(D + '/inputs_copy')):
        t = tempfile.mkdtemp(); env = dict(os.environ, HANDOFF_INPUTS=D + '/inputs_copy/' + inp, HANDOFF_BLIND_PATTERNS=GUARD)
        if units: env['HANDOFF_UNITS'] = units
        r = subprocess.run([sys.executable, g, u, at, t], env=env, capture_output=True, text=True)
        p = os.path.join(t, '%s_handoff.json' % u); out = open(p, 'rb').read() if os.path.exists(p) else None
        print('%-4s %-34s exit=%d %s' % (u, inp, r.returncode, ('BYTE-EQUAL' if out == CONF[u] else 'differs sha=' + hashlib.sha256(out).hexdigest()[:12]) if out else (r.stderr.strip().splitlines() or [''])[-1][:110]))
