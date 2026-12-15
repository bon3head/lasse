"""Run gen_handoff v3 guard probes on copies; prints exit codes and first stderr line only."""
import json, os, shutil, subprocess, sys, tempfile
G = '/workspace/genv3-review/run/audit/tools/gen_handoff.py'
INP = '/workspace/genv3-review/run/inputs_2c45'; GUARD = '/workspace/genv3-review/run/blind_patterns.txt'
UN = '/workspace/genv3-review/run/audit/tools/handoff_units.json'
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def run(tag, unit='A2a', inputs=INP, guard=GUARD, units=UN, py=(sys.executable,)):
    t = tempfile.mkdtemp(); out = os.path.join(t, 'out')
    env = dict(os.environ, HANDOFF_INPUTS=inputs, HANDOFF_BLIND_PATTERNS=guard, HANDOFF_UNITS=units)
    r = subprocess.run(list(py) + [G, unit, '2026-10-25T20:40:00Z', out, '--allow-stale-main', '2c451d4e'], env=env, capture_output=True, text=True)
    err = [l for l in r.stderr.splitlines() if l.strip()]
    print('%-34s exit=%s wrote=%s | %s' % (tag, r.returncode, os.path.exists(out), (err[0][:150] if err else '') + ((' || ' + err[1][:150]) if len(err) > 1 else '')))
run('baseline A2a')
run('blind_patterns missing', guard='/nonexistent/blind_patterns.txt')
e = tempfile.mktemp(); open(e, 'w').write(' \n'); run('blind_patterns empty', guard=e)
run('python -O', py=(sys.executable, '-O'))
run('python -OO', py=(sys.executable, '-OO'))
def units_with(mut, tag):
    u = json.load(open(UN)); mut(u); p = tempfile.mktemp(suffix='.json'); open(p, 'wb').write(canon(u)); run(tag, units=p)
units_with(lambda u: u['A2a'].setdefault('findings', []).append({'text': 'probe: receipt-backed claim', 'backed_by': [{'kind': 'receipt_contains', 'id': 'probe.rcpt', 'line': 'launch', 'text': 'NO_SUCH_RECEIPT_TEXT_xyz'}]}), 'claim: receipt text absent')
units_with(lambda u: u['A2a'].setdefault('findings', []).append({'text': 'probe: git-backed claim', 'backed_by': [{'kind': 'head_contains', 'id': 'probe.git', 'path': 'mvp/meta-ai-v0/impl/poller/rate_limits.py', 'text': 'NO_SUCH_CODE_xyz'}]}), 'claim: head text absent')
units_with(lambda u: u['A2a'].setdefault('findings', []).append({'text': 'probe: no backing', 'backed_by': []}), 'claim: empty backed_by')
# PR-body backed claim with its sentence removed
t = tempfile.mkdtemp(); inp = os.path.join(t, 'in'); shutil.copytree(INP, inp)
p = os.path.join(inp, 'A2a', 'pr.json'); pr = json.load(open(p)); pr['body'] = pr['body'].replace('The CLI defaults are arXiv 5 and HF 1. The brief gave no defaults', 'x'); open(p, 'w').write(json.dumps(pr))
run('claim: PR-body sentence removed', inputs=inp)
# receipts.log byte flipped (git-blob check)
t = tempfile.mkdtemp(); inp = os.path.join(t, 'in'); shutil.copytree(INP, inp)
p = os.path.join(inp, 'main', 'receipts.log'); b = bytearray(open(p, 'rb').read()); b[-2] ^= 1; open(p, 'wb').write(bytes(b))
run('receipts.log tampered (blob)', inputs=inp)
