"""Tests for audit/tools/gen_handoff.py (v4.1). Run: python3 -m pytest tests/ -q   or   python3 tests/test_gen_handoff.py

All inputs are fixtures under tests/fixtures/ (copied from the recorded input sets); all outputs go to temp dirs.
HANDOFF_TEST_GEN / HANDOFF_TEST_UNITS point the suite at another generator / units file (used once to show that
the v4 tests fail on v3)."""
import ast, hashlib, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, 'fixtures')
GEN = os.environ.get('HANDOFF_TEST_GEN', os.path.join(HERE, '..', 'audit', 'tools', 'gen_handoff.py'))
# current inputs: main 2c451d4e, A2a head 40ce0ccb, A2b redo head 51eb5eac (the A2a cross-check reads A2b's PR head)
INPUTS = os.path.join(FIX, 'inputs-a2-2c451d4e')
OLD_INPUTS = os.path.join(FIX, 'inputs-a2b-ac0f515d')  # main ac0f515d, A2b head ab023a2a (the confirmed first packets)
GUARD = os.path.join(HERE, '..', 'blind_patterns.txt')
UNITS = os.environ.get('HANDOFF_TEST_UNITS', os.path.join(HERE, '..', 'audit', 'tools', 'handoff_units.json'))
REPO_UNITS = 'audit/tools/handoff_units.json'
AT = '2026-10-25T20:40:00Z'  # after the latest input commit (A2b redo 51eb5eac, 20:23:47Z)
# B2 inputs: main 5190321a with main/tip.json (the main tip when the inputs were fetched), PR #30 head 2d6d7c42
B2_INPUTS = os.path.join(FIX, 'inputs-b2-5190321a')
B2_AT = '2026-10-25T21:00:00Z'  # after the latest input commit (main 5190321a, 20:53:47Z)
# C4 inputs (v4.1): main eb60f469 with tip.json (22:48:28Z), PR #32 head 9f6e58e3 = merge of main 59449452 into
# the 8d29f866 branch head; compare.json is compare/59449452...9f6e58e3, base files and base tree at 59449452.
# The old fixture inputs-c4-b848cab0 (head 8d29f866) is kept unchanged; make_units_v4.py reads it.
C4_INPUTS = os.path.join(FIX, 'inputs-c4-eb60f469')
C4_AT = '2026-10-25T23:00:00Z'
D1_INPUTS = os.path.join(FIX, 'inputs-d1-ae8fe10a')
# the A2a/A2b inputs predate the main-tip snapshot and main has moved on: those runs pass the explicit override
STALE = {INPUTS: '2c451d4e', OLD_INPUTS: 'ac0f515d'}
ATS = {'B2': B2_AT, 'C4': C4_AT}


def run(unit, out, gen=GEN, inputs=INPUTS, guard=GUARD, units=UNITS, stale='auto', at=None, override='auto'):
    """A units file that is not at a checkout path (.../audit/tools/handoff_units.json) needs --units-path-override."""
    env = dict(os.environ, HANDOFF_INPUTS=inputs, HANDOFF_BLIND_PATTERNS=guard, HANDOFF_UNITS=units)
    if stale == 'auto': stale = STALE.get(inputs)
    if override == 'auto': override = not os.path.abspath(units).replace(os.sep, '/').endswith('/' + REPO_UNITS)
    extra = (['--allow-stale-main', stale] if stale else []) + (['--units-path-override'] if override else [])
    return subprocess.run([sys.executable, gen, unit, at or ATS.get(unit, AT), out] + extra, env=env, capture_output=True, text=True)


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


# ======================= v4: one test per change; each fails on v3 (fc8ca66a) and passes on v4
def _units_at_checkout_path(t, u):
    """Write a units dict where a checkout keeps it, so no --units-path-override is needed."""
    d = os.path.join(t, 'checkout', 'audit', 'tools'); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, 'handoff_units.json'); open(p, 'wb').write(canon(u)); return p


def _set_pr_body(inp, unit, old, new):
    p = os.path.join(inp, unit, 'pr.json'); pr = json.load(open(p))
    assert old in pr['body'], old
    pr['body'] = pr['body'].replace(old, new); open(p, 'w').write(json.dumps(pr))


def _pkt(out, unit): return json.load(open(os.path.join(out, unit + '_handoff.json')))


B2_MIN = 'about 15 of the 90 budget'


def test_v4_minutes_known_forms_parse_and_units_are_the_source():
    """Change 1: "about N of M", "about N ... against the M-minute budget" and "N of M agent-min" all parse;
    the minutes come from the units entry and are cross-checked (body N, body M, launch budget)."""
    forms = {'about N of M': B2_MIN,
             'about N ... against the M-minute budget': 'about 15 wall-clock (20:01 to 20:16 UTC) against the 90-minute budget',
             'N of M agent-min': 'used 15 of 90 agent-min'}
    with tempfile.TemporaryDirectory() as t:
        for i, (form, text) in enumerate(forms.items()):
            inp = os.path.join(t, 'in%d' % i); shutil.copytree(B2_INPUTS, inp)
            if text != B2_MIN: _set_pr_body(inp, 'B2', B2_MIN, text)
            out = os.path.join(t, 'out%d' % i); r = run('B2', out, inputs=inp)
            assert r.returncode == 0, (form, r.stderr)
            pkt = _pkt(out, 'B2'); v = pkt['verified']['agent_minutes']
            assert v['body_form'] == form and (v['self_reported'], v['budget']) == (15, 90)
            assert pkt['agent_minutes']['self_reported'] == 15 and pkt['agent_minutes']['budget'] == 90
            assert {b['id'] for b in v['backed_by']} == {'B2.minutes.body_form', 'B2.minutes.self_reported', 'B2.minutes.budget_in_body', 'B2.minutes.launch_budget'}
        r = run('C4', os.path.join(t, 'c4'), inputs=C4_INPUTS)  # PR #32: "about 6 wall-clock (...) against the 60-minute budget"
        assert r.returncode == 0, r.stderr
        assert _pkt(os.path.join(t, 'c4'), 'C4')['verified']['agent_minutes']['body_form'] == 'about N ... against the M-minute budget'


def test_v4_minutes_unparsable_or_mismatched_exits_3_without_a_traceback():
    with tempfile.TemporaryDirectory() as t:
        inp = os.path.join(t, 'none'); shutil.copytree(B2_INPUTS, inp); _set_pr_body(inp, 'B2', B2_MIN, 'a quarter hour of the budget')
        r = run('B2', os.path.join(t, 'o1'), inputs=inp)
        assert r.returncode == 3 and 'none of the known forms' in r.stderr and 'units entry says 15 of 90' in r.stderr, r
        assert 'Traceback' not in r.stderr and not os.path.exists(os.path.join(t, 'o1'))
        inp = os.path.join(t, 'bad'); shutil.copytree(B2_INPUTS, inp); _set_pr_body(inp, 'B2', B2_MIN, 'about 14 of the 90 budget')
        r = run('B2', os.path.join(t, 'o2'), inputs=inp)
        assert r.returncode == 3 and 'B2.minutes.self_reported failed' in r.stderr and 'Traceback' not in r.stderr, r
        assert not os.path.exists(os.path.join(t, 'o2'))


C4_MAN = 'audit/data/C4/screens/manifest.json'


def test_v4_png_is_blob_only_and_manifest_sha256_is_a_backed_claim():
    """Change 2: PNGs are not hashed; the git blob is checked against the head tree and the manifest sha256 is
    recorded with sha256_source "manifest", backed by the blob check and the manifest bytes."""
    man = json.load(open(os.path.join(C4_INPUTS, 'C4', 'head', *C4_MAN.split('/'))))
    want = {'audit/data/C4/screens/' + e['file']: e['sha256'] for e in man}
    tree = {e['path']: e['sha'] for e in json.load(open(os.path.join(C4_INPUTS, 'C4', 'headtree.json')))['tree']}
    with tempfile.TemporaryDirectory() as t:
        r = run('C4', os.path.join(t, 'out'), inputs=C4_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = _pkt(os.path.join(t, 'out'), 'C4')
        pngs = {e['path']: e for e in pkt['changed_files'] if e['path'].endswith('.png')}
        assert len(pngs) == 6 and set(pngs) == set(want)
        for p, e in pngs.items():
            assert e['sha256'] == want[p] and e['sha256_source'] == 'manifest' and e['git_blob'] == tree[p]
        assert all('sha256_source' not in e for e in pkt['changed_files'] if not e['path'].endswith('.png'))
        v = pkt['verified']['binary_files_by_manifest']
        assert sorted(f['path'] for f in v['files']) == sorted(want) and v['manifests'] == [C4_MAN]
        ids = {b['id'] for b in v['backed_by']}
        for p in want:
            n = p.split('/')[-1]
            assert {'C4.binary.%s.git_blob' % n, 'C4.binary.%s.manifest_sha256' % n} <= ids
        assert 'C4.binary_manifest.manifest.json.covers' in ids and all(b['ok'] for b in v['backed_by'])


def test_v4_non_utf8_file_returned_lossy_is_blob_only():
    """Change 2: a text-extension file whose bytes came back lossy (U+FFFD, blob mismatch) is blob-only, not a crash."""
    p = 'audit/data/C4/seed_fixture.py'
    with tempfile.TemporaryDirectory() as t:
        inp = os.path.join(t, 'in'); shutil.copytree(C4_INPUTS, inp)
        f = os.path.join(inp, 'C4', 'head', *p.split('/')); open(f, 'ab').write('\ufffd'.encode())
        r = run('C4', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 0, r.stderr
        e = next(e for e in _pkt(os.path.join(t, 'out'), 'C4')['changed_files'] if e['path'] == p)
        assert e['sha256'] is None and e['sha256_source'] is None and 'lossy' in e['sha256_note']
        # a blob mismatch without the lossy marker is still an integrity failure
        open(f, 'wb').write(b'tampered\n')
        r = run('C4', os.path.join(t, 'out2'), inputs=inp)
        assert r.returncode == 2 and 'git blob mismatch' in r.stderr and 'Traceback' not in r.stderr, r


def test_v4_brief_entries_resolve_under_code_root_prefixes_from_the_units_file():
    """Change 3: C4's brief lists swipe-ui/... entries; code_root_prefixes in the units file puts them under
    mvp/meta-ai-v0/impl/. Remove swipe-ui/ from the setting and they are reported off the brief list."""
    with tempfile.TemporaryDirectory() as t:
        r = run('C4', os.path.join(t, 'ok'), inputs=C4_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = _pkt(os.path.join(t, 'ok'), 'C4'); flc = pkt['file_list_check']
        assert flc['off_brief_list'] == [] and 'mvp/meta-ai-v0/impl/swipe-ui/src/detail/*' in pkt['brief_file_list']
        assert 'mvp/meta-ai-v0/impl/backend/api_detail.py' in pkt['brief_file_list'] and 'audit/data/C4/' in pkt['brief_file_list']
        assert flc['code_root_prefixes']['mvp/meta-ai-v0/impl/'] == ['backend/', 'handoff/', 'poller/', 'recommender/', 'swipe-ui/']
        u = json.load(open(UNITS)); u['code_root_prefixes'] = {'mvp/meta-ai-v0/': ['impl/']}
        r = run('C4', os.path.join(t, 'v3rule'), inputs=C4_INPUTS, units=_units_at_checkout_path(t, u))
        assert r.returncode == 0, r.stderr
        off = _pkt(os.path.join(t, 'v3rule'), 'C4')['file_list_check']['off_brief_list']
        assert off and all(p.startswith('mvp/meta-ai-v0/impl/swipe-ui/') for p in off)


def test_v4_missing_launch_line_exits_2():
    """Change 4: no launch receipt line among the picked lines -> clean exit 2 (v3: IndexError)."""
    with tempfile.TemporaryDirectory() as t:
        u = json.load(open(UNITS)); u['B2']['pick'] = r'\| GATE-[A-Z]+ \| B2 \||\| B2 launch package '
        r = run('B2', os.path.join(t, 'out'), inputs=B2_INPUTS, units=_units_at_checkout_path(t, u))
        assert r.returncode == 2 and 'no launch receipt line' in r.stderr and 'Traceback' not in r.stderr, r
        assert not os.path.exists(os.path.join(t, 'out'))


def test_v4_units_file_is_repo_relative_unless_overridden():
    """Change 5: the checkout units file is recorded as audit/tools/handoff_units.json (v3 recorded the box path
    whenever $HANDOFF_UNITS was set). Another path needs --units-path-override, which is recorded with a note."""
    with tempfile.TemporaryDirectory() as t:
        r = run('B2', os.path.join(t, 'repo'), inputs=B2_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = _pkt(os.path.join(t, 'repo'), 'B2')
        assert pkt['units_file'] == REPO_UNITS and 'units_file_override' not in pkt and pkt['units_sha256'] == sha_file(UNITS)
        box = os.path.join(t, 'my_units.json'); shutil.copy(UNITS, box)
        r = run('B2', os.path.join(t, 'no_flag'), inputs=B2_INPUTS, units=box, override=False)
        assert r.returncode == 2 and '--units-path-override' in r.stderr and not os.path.exists(os.path.join(t, 'no_flag')), r
        r = run('B2', os.path.join(t, 'flag'), inputs=B2_INPUTS, units=box, override=True)
        assert r.returncode == 0, r.stderr
        pkt = _pkt(os.path.join(t, 'flag'), 'B2')
        assert pkt['units_file'] == os.path.abspath(box) and pkt['units_file_override']['path'] == os.path.abspath(box)
        assert pkt['generator_args'][-1] == '--units-path-override' and 'note' in pkt['units_file_override']


def test_v4_no_control_flow_asserts_and_no_clock_reads():
    """Change 7: the generator has no assert statements (they vanish under -O); it never reads the clock."""
    src = open(GEN).read()
    assert [n.lineno for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Assert)] == []
    assert not re.search(r'\b(time\.time|time\.gmtime|time\.localtime|datetime\.now|datetime\.utcnow|date\.today)\b', src)


def test_v4_missing_input_file_is_a_clean_exit_2():
    """Change 7: a missing input is an explicit check with exit 2, not a traceback."""
    with tempfile.TemporaryDirectory() as t:
        inp = os.path.join(t, 'in'); shutil.copytree(C4_INPUTS, inp)
        os.remove(os.path.join(inp, 'C4', 'head', 'audit', 'data', 'C4', 'test_output.txt'))
        r = run('C4', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 2 and 'input missing' in r.stderr and 'Traceback' not in r.stderr, r


# ---------------- v4.1: updated_base (a head merged or rebased onto main after launch)
C4_UPD = '594494522ed54dedf5154a97f7e35eca4aae63d7'


def test_v41_merged_onto_main_head_passes_with_updated_base():
    """(a) C4 head 9f6e58e3 merges main 59449452: with updated_base the launch line is still checked against 375c27fd,
    the comparison is from 59449452 (2 commits incl. the merge, 17 files), both bases and merge_parents are backed
    claims, minutes come from receipts line 358, and the A1 base-line finding becomes a backed discrepancy."""
    with tempfile.TemporaryDirectory() as t:
        r = run('C4', os.path.join(t, 'out'), inputs=C4_INPUTS)
        assert r.returncode == 0, r.stderr
        pkt = _pkt(os.path.join(t, 'out'), 'C4'); v = pkt['verified']
        b = v['bases']
        assert (b['launch_base'][:8], b['updated_base'], b['result_receipt_line']) == ('375c27fd', C4_UPD, 358)
        assert [p[:8] for p in b['merge_parents']] == ['8d29f866', '59449452'] and all(e['ok'] for e in b['backed_by'])
        assert {'C4.bases.launch_line_base', 'C4.bases.compare_merge_base', 'C4.bases.merge_parents', 'C4.bases.base_tree'} <= {e['id'] for e in b['backed_by']}
        assert pkt['updated_base_sha'] == C4_UPD and pkt['pr']['merge_base'] == C4_UPD and pkt['pr']['ahead_by'] == 2
        assert pkt['file_list_check']['compare_from'] == C4_UPD and pkt['file_list_check']['count'] == 17 and pkt['file_list_check']['off_brief_list'] == []
        m = v['agent_minutes']
        assert (m['self_reported'], m['budget'], m['result_receipt_line']) == (7, 60, 358) and 'line 358' in pkt['agent_minutes']['source']
        assert any('differ from result receipt line 358' in d['what'] for d in pkt['discrepancies'])
        a1 = [d for d in pkt['discrepancies'] if 'not backed at updated_base 59449452' in d['what']]
        assert len(a1) == 1 and {e['id'] for e in a1[0]['backed_by']} >= {'C4.a1_test.line24.absent_at_updated_base', 'C4.a1_test.line33.absent_at_updated_base'}
        assert not any(f.get('kind') == 'cross_unit_test_failure' for f in pkt['open_findings'])


def test_v41_merged_head_without_updated_base_exits_2():
    """(b) the same inputs with updated_base removed from the units entry: the v4 compare check fails, exit 2, and the
    message names updated_base."""
    with tempfile.TemporaryDirectory() as t:
        u = json.load(open(UNITS)); del u['C4']['updated_base']
        r = run('C4', os.path.join(t, 'out'), inputs=C4_INPUTS, units=_units_at_checkout_path(t, u))
        assert r.returncode == 2 and 'needs updated_base in the units entry' in r.stderr and 'Traceback' not in r.stderr, r
        assert not os.path.exists(os.path.join(t, 'out'))


def test_v41_missing_updated_base_result_line_exits_2():
    """(c) no picked phase=result line naming head=9f6e58e3 and base=59449452 -> exit 2."""
    with tempfile.TemporaryDirectory() as t:
        u = json.load(open(UNITS)); u['C4']['pick'] = u['C4']['pick'].replace(r'|\| unit=C4 \| phase=result \|', '')
        assert 'phase=result' not in u['C4']['pick']
        r = run('C4', os.path.join(t, 'out'), inputs=C4_INPUTS, units=_units_at_checkout_path(t, u))
        assert r.returncode == 2 and 'no phase=result receipt line for C4 naming head=9f6e58e3 and base=59449452' in r.stderr and 'Traceback' not in r.stderr, r
        assert not os.path.exists(os.path.join(t, 'out'))


def test_v41_wrong_merge_parent_exits_2():
    """(d) the head commit's second parent is not updated_base -> exit 2."""
    with tempfile.TemporaryDirectory() as t:
        inp = os.path.join(t, 'in'); shutil.copytree(C4_INPUTS, inp)
        p = os.path.join(inp, 'C4', 'prcommits.json'); prc = json.load(open(p))
        assert prc[-1]['parents'][1]['sha'] == C4_UPD
        prc[-1]['parents'][1]['sha'] = '375c27fdb9ac7524867982efd0dc1ff7d4c41534'; open(p, 'w').write(json.dumps(prc))
        r = run('C4', os.path.join(t, 'out'), inputs=inp)
        assert r.returncode == 2 and 'do not include updated_base 59449452' in r.stderr and 'Traceback' not in r.stderr, r
        assert not os.path.exists(os.path.join(t, 'out'))


if __name__ == '__main__':
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try: fn(); print('PASS', name)
            except Exception as e: fails += 1; print('FAIL', name, type(e).__name__, str(e)[:300])
    sys.exit(1 if fails else 0)

