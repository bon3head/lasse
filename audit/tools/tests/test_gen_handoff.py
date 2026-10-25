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
# B2 inputs: main 5190321a with main/tip.json (the main tip when the inputs were fetched), PR #30 head 2d6d7c42
B2_INPUTS = os.environ.get('HANDOFF_TEST_B2_INPUTS', os.path.join(HERE, '..', 'inputs-b2-5190321a'))
B2_AT = '2026-10-25T21:00:00Z'  # after the latest input commit (main 5190321a, 20:53:47Z)
# the A2a/A2b inputs predate the main-tip snapshot and main has moved on: those runs pass the explicit override
STALE = {INPUTS: '2c451d4e', OLD_INPUTS: 'ac0f515d'}


def run(unit, out, gen=GEN, inputs=INPUTS, guard=GUARD, units=UNITS, stale='auto', at=None):
    env = dict(os.environ, HANDOFF_INPUTS=inputs, HANDOFF_BLIND_PATTERNS=guard, HANDOFF_UNITS=units)
    if stale == 'auto': stale = STALE.get(inputs)
    extra = ['--allow-stale-main', stale] if stale else []
    return subprocess.run([sys.executable, gen, unit, at or (B2_AT if unit == 'B2' else AT), out] + extra, env=env, capture_output=True, text=True)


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
        r = run('A2a', os.path.join(t, 'out'), inputs=inp, stale=STALE[INPUTS])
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
        for unit, inp in (('A2a', INPUTS), ('A2b', INPUTS), ('B2', B2_INPUTS)):
            outs = []
            for i in (1, 2):
                r = run(unit, os.path.join(t, unit + str(i)), inputs=inp)
                assert r.returncode == 0, r.stderr
                outs.append(open(os.path.join(t, unit + str(i), unit + '_handoff.json'), 'rb').read())
            assert outs[0] == outs[1]
            pkt = json.loads(outs[0])
            ids = {e['id']: e for e in pkt['evidence']}
            claims = (pkt['open_findings'] + pkt['discrepancies'] + list(pkt['verified'].values()) + [pkt[k] for k in ('cross_check',) if k in pkt]
                      + pkt.get('carry_forward', []) + [pkt['main_tip_check']] * ('backed_by' in pkt['main_tip_check']))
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
        r = subprocess.run([sys.executable, '-O', GEN, 'A2a', AT, os.path.join(t, 'out'), '--allow-stale-main', STALE[INPUTS]], env=env, capture_output=True, text=True)
        assert r.returncode == 2 and 'python -O' in r.stderr and not os.path.exists(os.path.join(t, 'out'))


def _b2_copy(t):
    inp = os.path.join(t, 'inputs'); shutil.copytree(B2_INPUTS, inp); return inp


def _blob(b): return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()


def _set_head_file(inp, path, data):
    """Replace one B2 head file and point the head tree, PR files and compare at its new blob, so only the content checks can object."""
    open(os.path.join(inp, 'B2', 'head', path), 'wb').write(data); sha1 = _blob(data)
    tp = os.path.join(inp, 'B2', 'headtree.json'); tr = json.load(open(tp))
    for e in tr['tree']:
        if e['path'] == path: e['sha'] = sha1
    open(tp, 'w').write(json.dumps(tr))
    for f in ('prfiles.json', 'compare.json'):
        p = os.path.join(inp, 'B2', f); d = json.load(open(p))
        for e in (d if isinstance(d, list) else d['files']):
            if e['filename'] == path: e['sha'] = sha1
        open(p, 'w').write(json.dumps(d))


PYP = 'mvp/meta-ai-v0/pyproject.toml'


def test_b2_allowance_markers_only():
    """B2 touches 5 carry-forward paths that are off the brief file list but on the units allowance; pyproject is
    allowed only to gain markers = [...] lines versus the base."""
    with tempfile.TemporaryDirectory() as t:
        r = run('B2', os.path.join(t, 'ok'), inputs=B2_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = json.load(open(os.path.join(t, 'ok', 'B2_handoff.json')))
        flc = pkt['file_list_check']
        assert flc['off_brief_list'] == [] and len(flc['on_allowance']) == 5 and PYP in flc['on_allowance']
        al = {p['path']: p for p in pkt['verified']['allowance']['paths']}
        assert al[PYP]['constraint'] == 'markers_only'
        ids = {b['id'] for b in pkt['verified']['allowance']['backed_by']}
        assert {'B2.allowance.pyproject.toml.removed_lines', 'B2.allowance.pyproject.toml.added_lines_off_constraint'} <= ids


def test_b2_markers_only_rejects_a_non_markers_line():
    with tempfile.TemporaryDirectory() as t:
        inp = _b2_copy(t); head = open(os.path.join(inp, 'B2', 'head', PYP), 'rb').read()
        _set_head_file(inp, PYP, head + b'\n[tool.extra]\nx = 1\n')
        r = run('B2', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 3 and not os.path.exists(os.path.join(t, 'out')), r
        assert 'B2.allowance.pyproject.toml.added_lines_off_constraint failed' in r.stderr


def test_b2_markers_only_rejects_a_removed_line():
    with tempfile.TemporaryDirectory() as t:
        inp = _b2_copy(t); lines = open(os.path.join(inp, 'B2', 'base', PYP), 'rb').read().split(b'\n')
        head = open(os.path.join(inp, 'B2', 'head', PYP), 'rb').read().split(b'\n')
        gone = next(l for l in lines if l.strip()); head.remove(gone)
        _set_head_file(inp, PYP, b'\n'.join(head))
        r = run('B2', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 3 and not os.path.exists(os.path.join(t, 'out')), r
        assert 'B2.allowance.pyproject.toml.removed_lines failed' in r.stderr


def test_b2_path_off_allowance_is_reported():
    """Drop pyproject from the allowance: it is now off both lists, so the packet reports it as a discrepancy."""
    with tempfile.TemporaryDirectory() as t:
        u = json.load(open(UNITS)); u['B2']['allowance'] = [a for a in u['B2']['allowance'] if a['path'] != PYP]
        uf = os.path.join(t, 'units.json'); open(uf, 'wb').write(canon(u))
        r = run('B2', os.path.join(t, 'out'), inputs=B2_INPUTS, units=uf)
        assert r.returncode == 0, r.stderr
        pkt = json.load(open(os.path.join(t, 'out', 'B2_handoff.json')))
        assert pkt['file_list_check']['off_brief_list'] == [PYP] and PYP not in pkt['file_list_check']['on_allowance']
        assert any(PYP in json.dumps(d) for d in pkt['discrepancies'])


def test_b2_prompt_checked_by_sha_without_its_path():
    with tempfile.TemporaryDirectory() as t:
        r = run('B2', os.path.join(t, 'out'), inputs=B2_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = json.load(open(os.path.join(t, 'out', 'B2_handoff.json')))
        v = pkt['verified']['prompt_by_sha']
        assert v['path_blind_matched'] is True and v['bytes_fetched'] is False and 'path' not in v
        assert v['sha256'].startswith('35fda24e')
        rf = [f for f in pkt['open_findings'] if f['kind'] == 'receipt_format']
        assert len(rf) == 1 and 'short agent id' in rf[0]['text'] and 'no brief= field' in rf[0]['text']
        assert pkt['model'].startswith('claude-opus-5-5') if isinstance(pkt['model'], str) else True


def test_main_tip_snapshot_missing_fails():
    with tempfile.TemporaryDirectory() as t:
        inp = _b2_copy(t); os.remove(os.path.join(inp, 'main', 'tip.json'))
        r = run('B2', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 2 and 'main tip snapshot missing' in r.stderr and not os.path.exists(os.path.join(t, 'out'))


def test_main_input_not_the_tip_fails():
    with tempfile.TemporaryDirectory() as t:
        inp = _b2_copy(t); p = os.path.join(inp, 'main', 'tip.json'); tip = json.load(open(p))
        tip['commit']['sha'] = '0' * 40; open(p, 'w').write(json.dumps(tip))
        r = run('B2', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 2 and 'is not the main tip' in r.stderr and not os.path.exists(os.path.join(t, 'out'))


def test_main_tip_check_is_backed_when_current():
    with tempfile.TemporaryDirectory() as t:
        r = run('B2', os.path.join(t, 'out'), inputs=B2_INPUTS)
        assert r.returncode == 0, r.stderr
        m = json.load(open(os.path.join(t, 'out', 'B2_handoff.json')))['main_tip_check']
        assert m['override'] is None and m['is_main_tip_at_fetch'] is True and m['snapshot_sha'] == m['main_input_sha']
        assert m['backed_by'] and all(b['ok'] for b in m['backed_by'])


def test_stale_main_needs_the_override_and_records_it():
    with tempfile.TemporaryDirectory() as t:
        r = run('A2a', os.path.join(t, 'none'), stale=None)
        assert r.returncode == 2 and 'main tip snapshot missing' in r.stderr and not os.path.exists(os.path.join(t, 'none'))
        r = run('A2a', os.path.join(t, 'wrong'), stale='ac0f515d')
        assert r.returncode == 2 and 'does not name the main input commit' in r.stderr and not os.path.exists(os.path.join(t, 'wrong'))
        r = run('A2a', os.path.join(t, 'ok'))
        assert r.returncode == 0, r.stderr
        pkt = json.load(open(os.path.join(t, 'ok', 'A2a_handoff.json')))
        assert pkt['generator_args'][-2:] == ['--allow-stale-main', '2c451d4e']
        assert pkt['main_tip_check']['override'] == '--allow-stale-main 2c451d4e'


if __name__ == '__main__':
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try: fn(); print('PASS', name)
            except AssertionError as e: fails += 1; print('FAIL', name, e)
    sys.exit(1 if fails else 0)
