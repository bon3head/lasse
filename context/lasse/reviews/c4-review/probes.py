# Probe gen_handoff.py v4.1 guards on the C4 inputs; prints exit code vs expected for each case.
import json, os, shutil, subprocess, sys, tempfile
R = '/workspace/c4-review'
GEN, UNITS = R + '/main15412/audit/tools/gen_handoff.py', R + '/main15412/audit/tools/handoff_units.json'
INPUTS, GUARD, AT = R + '/packet/inputs', R + '/packet/blind_patterns.txt', '2026-10-25T22:59:52Z'
def case(name, want, opt=False, guard=GUARD, edit_inputs=None, edit_units=None):
    t = tempfile.mkdtemp(prefix='probe-', dir=R + '/probes')
    inp = os.path.join(t, 'inputs'); shutil.copytree(INPUTS, inp)
    gdir = os.path.join(t, 'audit/tools'); os.makedirs(gdir); shutil.copy(GEN, gdir); shutil.copy(UNITS, gdir)
    if edit_inputs: edit_inputs(inp)
    if edit_units:
        p = os.path.join(gdir, 'handoff_units.json'); u = json.load(open(p)); edit_units(u)
        open(p, 'wb').write(json.dumps(u, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))
    env = dict(os.environ, HANDOFF_INPUTS=inp, HANDOFF_BLIND_PATTERNS=guard, PYTHONDONTWRITEBYTECODE='1')
    cmd = [sys.executable] + (['-O'] if opt else []) + [os.path.join(gdir, 'gen_handoff.py'), 'C4', AT, os.path.join(t, 'out')]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    msg = (r.stderr.strip().splitlines() or [''])[-1][:160]
    print(('OK  ' if r.returncode == want else 'BAD ') + name, 'exit', r.returncode, 'want', want, '|', msg)
def jedit(rel, f):
    def g(inp):
        p = os.path.join(inp, rel); d = json.load(open(p)); f(d); open(p, 'w').write(json.dumps(d))
    return g
os.makedirs(R + '/probes', exist_ok=True)
empty = R + '/probes/empty_guard.txt'; open(empty, 'w').close()
case('baseline', 0)
case('blind patterns missing', 2, guard=R + '/probes/nope.txt')
case('blind patterns empty', 2, guard=empty)
case('python -O', 2, opt=True)
case('unbacked claim (units minutes 8/60 vs receipt 7/60)', 3, edit_units=lambda u: u['C4'].__setitem__('minutes', [8, 60]))
case('main-tip mismatch (tip.json sha != maintree)', 2, edit_inputs=jedit('main/tip.json', lambda d: d['commit'].__setitem__('sha', 'f' * 40)))
case('head mismatch (units head != PR head)', 2, edit_units=lambda u: u['C4'].__setitem__('head', '8d29f8663dedc055724a646b72258423328b833b'))
case('head mismatch (pr.json head.sha changed)', 2, edit_inputs=jedit('C4/pr.json', lambda d: d['head'].__setitem__('sha', '8d29f8663dedc055724a646b72258423328b833b')))
