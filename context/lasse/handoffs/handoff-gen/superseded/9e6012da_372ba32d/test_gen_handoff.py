"""Tests for audit/tools/gen_handoff.py. Run: python3 -m pytest tests/ -q   or   python3 tests/test_gen_handoff.py"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, '..', 'audit', 'tools', 'gen_handoff.py')
# current inputs: main 2c451d4e, A2a head 40ce0ccb, A2b redo head 51eb5eac (the A2a cross-check reads A2b's PR head)
INPUTS = os.environ.get('HANDOFF_TEST_INPUTS', '/workspace/a2b-redo/inputs')
OLD_INPUTS = os.path.join(HERE, '..', 'inputs')  # main ac0f515d, A2b head ab023a2a (the confirmed first packets)
GUARD = os.path.join(HERE, '..', 'blind_patterns.txt')
UNITS = os.path.join(HERE, '..', 'audit', 'tools', 'handoff_units.json')
AT = '2026-10-25T20:40:00Z'  # after the latest input commit (A2b redo 51eb5eac, 20:23:47Z)


def run(unit, out, gen=GEN, inputs=INPUTS, guard=GUARD, units=UNITS):
    env = dict(os.environ, HANDOFF_INPUTS=inputs, HANDOFF_BLIND_PATTERNS=guard, HANDOFF_UNITS=units)
    return subprocess.run([sys.executable, gen, unit, AT, out], env=env, capture_output=True, text=True)


def test_missing_blind_list_fails():
    with tempfile.TemporaryDirectory() as t:
        r = run('A2a', os.path.join(t, 'out'), guard=os.path.join(t, 'no_such_blind_patterns.txt'))
        assert r.returncode == 2, r
        assert 'leak guard list missing' in r.stderr
        assert not os.path.exists(os.path.join(t, 'out'))


def test_empty_blind_list_fails():
    with tempfile.TemporaryDirectory() as t:
        for content in ('', ' \n\t\n'):
            g = os.path.join(t, 'blind.txt'); open(g, 'w').write(content)
            r = run('A2a', os.path.join(t, 'out'), guard=g)
            assert r.returncode == 2, r
            assert 'leak guard list is empty' in r.stderr
            assert not os.path.exists(os.path.join(t, 'out'))


def test_claim_whose_evidence_fails_is_rejected():
    """Remove the PR-body sentence that backs one self-reported claim: the claim becomes unbacked."""
    with tempfile.TemporaryDirectory() as t:
        inp = os.path.join(t, 'inputs'); shutil.copytree(INPUTS, inp)
        p = os.path.join(inp, 'A2a', 'pr.json'); pr = json.load(open(p))
        phrase = 'The CLI defaults are arXiv 5 and HF 1. The brief gave no defaults'
        assert phrase in pr['body']
        pr['body'] = pr['body'].replace(phrase, 'Defaults were chosen.')
        open(p, 'w').write(json.dumps(pr))
        r = run('A2a', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 3, r
        assert 'unbacked claims' in r.stderr and 'A2a.body.cli_defaults' in r.stderr and 'CLI defaults' in r.stderr
        assert not os.path.exists(os.path.join(t, 'out'))


def test_claim_with_no_evidence_entry_is_rejected():
    """A claim added without backed_by[] makes the script fail."""
    with tempfile.TemporaryDirectory() as t:
        src = open(GEN).read()
        hook = 'pkt.update(open_findings=findings,'
        assert src.count(hook) == 1
        gen = os.path.join(t, 'gen_handoff.py')
        open(gen, 'w').write(src.replace(hook, "findings.append({'kind': 'deviation', 'text': 'injected claim with no evidence'})\n" + hook))
        r = run('A2a', os.path.join(t, 'out'), gen=gen)
        assert r.returncode == 3, r
        assert 'claim has no backing evidence entry' in r.stderr and 'injected claim with no evidence' in r.stderr
        assert not os.path.exists(os.path.join(t, 'out'))


def test_reference_must_match_registered_evidence():
    """A claim whose reference was altered after the check (expected value edited) is rejected."""
    with tempfile.TemporaryDirectory() as t:
        src = open(GEN).read()
        hook = 'pkt.update(open_findings=findings,'
        gen = os.path.join(t, 'gen_handoff.py')
        open(gen, 'w').write(src.replace(hook, "findings[0]['backed_by'][0]['expected'] = 'edited'\n" + hook))
        r = run('A2a', os.path.join(t, 'out'), gen=gen)
        assert r.returncode == 3, r
        assert 'does not match the evidence entry' in r.stderr


def test_valid_run_is_deterministic_and_every_claim_is_backed():
    with tempfile.TemporaryDirectory() as t:
        for unit in ('A2a', 'A2b'):
            outs = []
            for i in (1, 2):
                r = run(unit, os.path.join(t, str(i)))
                assert r.returncode == 0, r.stderr
                outs.append(open(os.path.join(t, str(i), unit + '_handoff.json'), 'rb').read())
            assert outs[0] == outs[1]
            pkt = json.loads(outs[0])
            ids = {e['id']: e for e in pkt['evidence']}
            claims = pkt['open_findings'] + pkt['discrepancies'] + list(pkt['verified'].values()) + [pkt['cross_check']] + pkt.get('carry_forward', [])
            assert claims and pkt['evidence_check']['claims'] == len(claims)
            for c in claims:
                assert c['backed_by']
                for ref in c['backed_by']:
                    assert ref == ids[ref['id']] and ref['ok']
                    for k in ('id', 'input_path', 'input_blob_sha1', 'expected', 'actual', 'check'):
                        assert k in ref


canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
sha_file = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def test_settings_change_alters_only_the_units_file():
    """Rolling A2b back to its first head is a settings-only change: the generator bytes and sha stay put,
    only handoff_units.json (and the packet's units_sha256) change, and both settings generate."""
    gen_before = sha_file(GEN)
    with tempfile.TemporaryDirectory() as t:
        u = json.load(open(UNITS)); a = u['A2b']; a.pop('redo')
        a.update(head='ab023a2a40185ecfa886f8b48ee68bf9951b52ca', adds_dels=[1913, 0])
        old_units = os.path.join(t, 'units_first_head.json'); open(old_units, 'wb').write(canon(u))
        r_new = run('A2b', os.path.join(t, 'new'))
        r_old = run('A2b', os.path.join(t, 'old'), inputs=OLD_INPUTS, units=old_units)
        assert r_new.returncode == 0, r_new.stderr
        assert r_old.returncode == 0, r_old.stderr
        new = json.load(open(os.path.join(t, 'new', 'A2b_handoff.json')))
        old = json.load(open(os.path.join(t, 'old', 'A2b_handoff.json')))
        assert new['generator_sha256'] == old['generator_sha256'] == gen_before == sha_file(GEN)
        assert new['units_sha256'] == sha_file(UNITS) != old['units_sha256'] == sha_file(old_units)
        assert new['head_sha'].startswith('51eb5eac') and old['head_sha'].startswith('ab023a2a')
        assert 'redo' in new['verified'] and 'redo' not in old['verified']
        # the shipped settings file still points at the redo head: a settings mismatch fails, it is not patched over
        r_bad = run('A2b', os.path.join(t, 'bad'), inputs=OLD_INPUTS)
        assert r_bad.returncode != 0 and not os.path.exists(os.path.join(t, 'bad'))


def test_units_file_missing_or_not_canonical_fails():
    with tempfile.TemporaryDirectory() as t:
        r = run('A2a', os.path.join(t, 'out'), units=os.path.join(t, 'none.json'))
        assert r.returncode == 2 and 'unit settings file missing' in r.stderr
        p = os.path.join(t, 'pretty.json'); open(p, 'w').write(json.dumps(json.load(open(UNITS)), indent=1))
        r = run('A2a', os.path.join(t, 'out'), units=p)
        assert r.returncode == 2 and 'not canonical' in r.stderr
        assert not os.path.exists(os.path.join(t, 'out'))


def test_refuses_under_dash_O():
    with tempfile.TemporaryDirectory() as t:
        env = dict(os.environ, HANDOFF_INPUTS=INPUTS, HANDOFF_BLIND_PATTERNS=GUARD, HANDOFF_UNITS=UNITS)
        r = subprocess.run([sys.executable, '-O', GEN, 'A2a', AT, os.path.join(t, 'out')], env=env, capture_output=True, text=True)
        assert r.returncode == 2 and 'python -O' in r.stderr and not os.path.exists(os.path.join(t, 'out'))


if __name__ == '__main__':
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try: fn(); print('PASS', name)
            except AssertionError as e: fails += 1; print('FAIL', name, e)
    sys.exit(1 if fails else 0)
