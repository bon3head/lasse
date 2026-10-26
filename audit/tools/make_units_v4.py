"""make_units_v4: build audit/tools/handoff_units.json for generator v4.

= main's audit/tools/handoff_units.json at b848cab0 (sha256 36201ca2; units U5 B1 A2a A2b B2 D1, unchanged)
+ a C4 entry (PR #32), now with binary_manifests for its six PNG screens. v4.1: head 9f6e58e3 (the merge of main
  59449452 into the 8d29f866 branch head), updated_base 59449452 (base stays the launch base 375c27fd), the
  phase=result receipt (main line 358) in the pick, minutes [7, 60] from that result line
+ a D2 entry (PR #33, head 1acfde87) and an A1fix entry (PR #34, head 7200dd66), added for the official wave-3 packets
+ a C1 entry (PR #35, head af9e5c93, base e89abcb3), whose manifest is read from tests/fixtures/inputs-c1-e89abcb3
+ a C2 entry (PR #36, head 15b2c3a0, base ac2bb64b), whose manifest is read from tests/fixtures/inputs-c2-c406dfd2
+ a C3 entry (PR #37, head 4bedee8e, base 4f349f96), whose manifest is read from tests/fixtures/inputs-c3-4d7b680f
+ a C5 entry (PR #38, head 67d54efa, base aade7dbc), whose manifest is read from tests/fixtures/inputs-c5-4d7b680f
+ a B2r-gen entry (PR #39, head 41c64393, base b6adf920), whose manifest is read from tests/fixtures/inputs-b2rgen-5eed2430
+ a D3 entry (PR #40, head 560dbf15, base 6b2557e2), whose manifest is read from tests/fixtures/inputs-d3-2c42caee
+ the top-level code_root_prefixes setting that drives brief file-list path resolution.

Screen hashes are read from the manifest file, never typed. HO and RUL6 are the values main records
(audit/phase2/wave3/C4_handoff.json, audit/phase1/U0_GATE_RULINGS_6.md) and the generator re-checks them
against main. Paths are relative to this file.
Usage: python3 audit/tools/make_units_v4.py [OUT]   (default: audit/tools/handoff_units.json next to this file)"""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-c4-b848cab0')
SRC = os.path.join(FIX, 'main', 'files', 'audit', 'tools', 'handoff_units.json')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'handoff_units.json')
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def need(c, msg):
    if not c: sys.exit('make_units_v4: ERROR: ' + msg)
b = open(SRC, 'rb').read(); need(hashlib.sha256(b).hexdigest().startswith('36201ca2'), 'source units is not main 36201ca2')
U = json.loads(b); need(canon(U) == b, 'source units not canonical'); need('C4' not in U and 'code_root_prefixes' not in U, 'source already has C4 / code_root_prefixes')
R = 'mvp/meta-ai-v0/'
D = 'audit/data/C4/'
T = D + 'test_output.txt'
MAN = D + 'screens/manifest.json'
A1T = R + 'impl/backend/tests/test_api_v2.py'
bc = lambda i, t: {'id': 'C4.' + i, 'kind': 'body_contains', 'text': t}
hc = lambda i, p, t: {'id': 'C4.' + i, 'kind': 'head_contains', 'path': p, 'text': t}
bac = lambda i, p, t: {'id': 'C4.' + i, 'kind': 'base_contains', 'path': p, 'text': t}
mf = lambda i, p, h: {'id': 'C4.' + i, 'kind': 'main_file_sha256', 'path': p, 'prefix': h}
rc = lambda i, ln, t: {'id': 'C4.' + i, 'kind': 'receipt_contains', 'line': ln, 'text': t}
HO = '92703f1aff4d57e3a6f83af7a2a4a97b35650133bd1fcb46f3d6cd921dcedf09'
RUL6 = '02c45765'
_mb = open(os.path.join(FIX, 'C4', 'head', *MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_mb) + _mb).hexdigest().startswith('c61d3c97'), 'C4 manifest blob is not c61d3c97')
SHOTS = {e['file']: e['sha256'] for e in json.loads(_mb)}; need(len(SHOTS) == 6, 'C4 manifest does not list 6 screens')  # file -> sha256 listed in screens/manifest.json at head 8d29f866
FORBIDDEN = [R + p for p in ('impl/recommender/', 'pyproject.toml', 'impl/handoff/', 'impl/backend/store/',
                             'impl/backend/migrations/', 'impl/backend/api_v2.py', 'impl/backend/requirements-v2.txt',
                             'impl/backend/tests/test_store_v2.py', 'impl/backend/tests/test_api_v2.py', 'impl/poller/',
                             'impl/license_gate/')] + \
            ['audit/data/B2/', 'audit/data/B1/', 'audit/data/D1/', 'audit/data/A1/', 'audit/data/U5/', 'qa/', 'audit/receipts.log']
U['C4'] = {
    'track': 'v2', 'pr': 32, 'head': '9f6e58e337122d73195a76657489e6ea4aef561b', 'branch': 'cursor/v2-c4-paper-detail',
    'base': '375c27fdb9ac7524867982efd0dc1ff7d4c41534',  # launch base (launch receipt line 331)
    'updated_base': '594494522ed54dedf5154a97f7e35eca4aae63d7',  # v4.1: main after A1fix; head 9f6e58e3 merges it
    'agent': 'bc-f97ed1f2-9528-5ee7-b79d-75825913d398',
    'brief': 'spec/briefs/C4.md', 'brief8': '40551c8b', 'brief_attested_by': 'launch', 'prompt8': '975fd89a',
    'prompt': {'sha256': '975fd89a71d88261c91c7daff81c28bc450ff4f3945dd627a57b5aebe7a81b2d',
               'git_blob': '02170e24fbad8d044ed6a29382896d57bd4c7609', 'manifest': 'audit/phase2/wave3/MANIFEST.sha256'},
    'binary_manifests': [MAN],  # v4: PNG sha256 values recorded from this manifest as backed claims
    'n_files': 17, 'adds_dels': [1224, 0], 'minutes': [7, 60], 'model': 'claude-sonnet-5-5',
    # gate (310 REVISE, 314 PASS), canonical launch 331, RESULT 335, Plan Auditor ruling 337, phase=result 358 (head 9f6e58e3
    # on base 59449452). Not 306/313/332 (COMMITTED lines naming D1/D2 packages).
    'pick': r'\| GATE-[A-Z]+ \| C4 \||\| unit=C4 \| phase=launch \||\| RESULT \| C4 \||\| RULINGS \| A1,C4 \||\| unit=C4 \| phase=result \|',
    'verified': {
        'launch_handoff': {'fields': {'path': 'audit/phase2/wave3/C4_handoff.json', 'sha256': HO},
                           'checks': [mf('inbound_handoff.sha256', 'audit/phase2/wave3/C4_handoff.json', HO),
                                      bc('body.handoff_preflight', 'handoff sha256 `92703f1a...` both matched')]},
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'agent_minutes_in_pr_body': 6, 'budget': 60},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=60 agent-min'),
                                      bc('body.minutes', 'about 6 wall-clock (21:59:46 to 22:05:13 UTC) against the 60-minute budget'),
                                      bc('body.model', 'Model:** Claude Sonnet 5.5 (Tier B)')]},
        'self_tests': {'fields': {'pytest_api_detail': '18 passed', 'node_c4': '17 pass', 'v1_swipe_ui': '36 passed, 0 failed',
                                  'source': 'audit/data/C4/test_output.txt (builder-written) + PR body; self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_18', T, '18 passed in 0.61s'), hc('test_output.node_17', T, 'ℹ pass 17'),
                                  hc('test_output.v1_36', T, '36 passed, 0 failed')]},
        'screens_manifest': {'fields': {'path': MAN, 'entries': 6, 'sha256_by_file': SHOTS,
                                        'png_bytes_hashed_here': False,
                                        'note': 'the API contents read returns PNG bytes as lossy text, so the manifest sha256 values are quoted, not recomputed; each PNG git blob is in changed_files'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in SHOTS.items()]},
        'other_units_untouched': {'fields': {'paths': FORBIDDEN},
                                  'checks': [{'id': 'C4.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': FORBIDDEN},
                                             {'id': 'C4.tree.a1_receipts_poller_store_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/poller/', R + 'impl/backend/store/',
                                                        R + 'impl/backend/api_v2.py', A1T]}]},
    },
    'findings': [
        {'text': "A1's test_api_v2.py::test_behavior_6_api_v2_health_modules_and_fault_gating FAILs at C4's head: lines 24 and 33 assert loaded == [] and modules == [], so adding the brief-required api_detail module breaks it; C4 did not edit the A1 file. Plan Auditor RULINGS_6 (02c45765) grants a test-file-only fix (Tier C, Lingxi) that Verdict checks separately before C4 merges",
         'label': 'open', 'kind': 'cross_unit_test_failure',
         'source': 'base tree file + audit/data/C4/test_output.txt + PR body + audit/phase1/U0_GATE_RULINGS_6.md on main (receipts line 337)',
         'backed_by': [bac('a1_test.line24', A1T, '    loaded, _routes = _load_routes()\n    assert loaded == []\n'),
                       bac('a1_test.line33', A1T, '        assert body["modules"] == []\n'),
                       hc('test_output.a1_fail', T, 'FAILED impl/backend/tests/test_api_v2.py::test_behavior_6_api_v2_health_modules_and_fault_gating'),
                       bc('body.a1_finding', 'A1 test breaks on any module landing (needs a ruling).'),
                       mf('rulings6.sha256', 'audit/phase1/U0_GATE_RULINGS_6.md', RUL6)]},
        {'text': 'on Node 22, node --test on the tests/v2/ directory fails; the builder ran the glob form node --test "tests/v2/c4_*.test.mjs"',
         'backed_by': [bc('body.node22_glob', 'I used the glob form `node --test "tests/v2/c4_*.test.mjs"`.'),
                       hc('test_output.node_glob', T, 'node --test --test-reporter=spec "tests/v2/c4_*.test.mjs"')]},
        {'text': "of the builder's own 5 mutants, the node suite missed the 404 mutant; pytest caught all 5",
         'backed_by': [bc('body.mutants', 'the 404 mutant was caught by the pytest suite only.')]},
        {'text': 'C1 router is not on main: the screen is tested through a stub root and the harness; #/handoff/<id> has no target yet (GATE-REVISE (c))',
         'backed_by': [bc('body.router_absent', '**Router not on main.**')]},
    ],
}
# ---------------- D2 (PR #33, head 1acfde87): write list from audit/phase2/wave3/D2_LAUNCH_PROMPT.md (3a53610c) = spec/briefs/D2.md Files line
def mk(u):
    return (lambda i, t: {'id': u + '.' + i, 'kind': 'body_contains', 'text': t},
            lambda i, p, t: {'id': u + '.' + i, 'kind': 'head_contains', 'path': p, 'text': t},
            lambda i, p, t: {'id': u + '.' + i, 'kind': 'base_contains', 'path': p, 'text': t},
            lambda i, p, h: {'id': u + '.' + i, 'kind': 'main_file_sha256', 'path': p, 'prefix': h},
            lambda i, ln, t: {'id': u + '.' + i, 'kind': 'receipt_contains', 'line': ln, 'text': t})
bc, hc, bac, mf, rc = mk('D2')
D2D = 'audit/data/D2/'
D2T = D2D + 'pytest_output.txt'
D2HO = 'ca6cf7bcd3ca37d918e354733c15be30c218710093d875095418b86536d36bff'
D2FORBIDDEN = [R + p for p in (  # D1 read-only files, B2 and C4 files, A1 files: all named in the D2 launch prompt
                   'impl/handoff/__init__.py', 'impl/handoff/package.py', 'impl/handoff/schema.json', 'impl/handoff/requirements.txt',
                   'impl/handoff/tests/test_package.py', 'impl/handoff/tests/fixtures/d1/',
                   'impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/embeddings.py',
                   'impl/recommender/tests/test_embeddings.py', 'impl/recommender/requirements-v2.txt', 'pyproject.toml',
                   'impl/swipe-ui/src/detail/', 'impl/backend/api_detail.py', 'impl/backend/tests/test_api_detail.py',
                   'impl/backend/store/', 'impl/backend/migrations/', 'impl/backend/api_v2.py', 'impl/backend/requirements-v2.txt',
                   'impl/backend/tests/test_store_v2.py', 'impl/backend/tests/test_api_v2.py',
                   'impl/poller/openalex.py', 'impl/poller/links.py')] + \
              ['audit/data/D1/', 'audit/data/D1_handoff.json', 'audit/data/B2/', 'audit/data/B1/', 'audit/data/C4/', 'audit/data/A1/',
               'audit/receipts.log']
U['D2'] = {
    'track': 'v2', 'pr': 33, 'head': '1acfde87e820bd76c39cefa209af49f8b89ef21e', 'branch': 'cursor/v2-d2-env-adapter',
    'base': 'b3ea11cf52149fc58983cbee9b39e49b775b547a', 'agent': 'bc-7dd4475b-0fb7-55c3-8a30-2ba4f3d621e8',
    'brief': 'spec/briefs/D2.md', 'brief8': '0a44628d', 'brief_attested_by': 'launch', 'prompt8': '3a53610c',
    'prompt': {'sha256': '3a53610c15b442445d0503879c52649ec9816ef0e8916faa8e415e27b3a62acf',
               'git_blob': '3916a48dfaaa628991e822b85fc76181a9de87dc', 'manifest': 'audit/phase2/wave3/MANIFEST.sha256'},
    'n_files': 58, 'adds_dels': [2188, 0], 'minutes': [14, 60], 'model': 'claude-opus-5-5',
    # GATE-PASS 333, RULINGS 334, canonical launch 336, SEAL 339 (the verbatim seal; 340 says 339 governs), RESULT 345.
    # Not 318/319 (blind), 332/341 (COMMITTED package lines), 338 (superseded seal paraphrase), 340 (correction), 342 (count confirm).
    'pick': r'\| GATE-[A-Z]+ \| D2 \||\| RULINGS \| D2 \||\| unit=D2 \| phase=launch \||\| SEAL \| D2 \| bar-3 set sha256=|\| RESULT \| D2 \|',
    'verified': {
        'launch_handoff': {'fields': {'path': 'audit/phase2/wave3/D2_handoff.json', 'sha256': D2HO},
                           'checks': [mf('inbound_handoff.sha256', 'audit/phase2/wave3/D2_handoff.json', D2HO),
                                      bc('body.handoff_preflight', 'handoff `%s`: match' % D2HO),
                                      bc('body.prompt_preflight', 'prompt `3a53610c15b442445d0503879c52649ec9816ef0e8916faa8e415e27b3a62acf`: match')]},
        'model_and_tier': {'fields': {'model': 'claude-opus-5-5', 'effort': 'high', 'tier': 'A', 'agent_minutes_self_reported': 14, 'budget': 60},
                           'checks': [rc('launch.tier', 'launch', 'tier=A '), rc('launch.budget', 'launch', 'budget=60 agent-min'),
                                      rc('launch.model', 'launch', 'model=claude-opus-5-5 effort=high'),
                                      bc('body.minutes', 'about 14 of the 60-minute budget'),
                                      bc('body.model', '**Model:** claude-opus-5-5, high effort (Tier A)')]},
        'self_tests': {'fields': {'pytest_d2': '160 passed', 'pytest_handoff_suite_self_reported': '207 passed',
                                  'source': 'audit/data/D2/pytest_output.txt + audit/data/D2/self_check.json (builder-written) + PR body; self-test, not a Verdict score'},
                       'checks': [hc('pytest_output.160', D2T, '160 passed in 2.39s'),
                                  bc('body.suite_207', "`207 passed` (D1's 47 plus D2's 160)"),
                                  {'id': 'D2.self_check.fixture_trees', 'kind': 'head_json_equals', 'path': D2D + 'self_check.json', 'key': 'fixture_trees', 'value': 12},
                                  {'id': 'D2.self_check.cases', 'kind': 'head_json_equals', 'path': D2D + 'self_check.json', 'key': 'summary.cases', 'value': 52},
                                  {'id': 'D2.self_check.detections', 'kind': 'head_json_equals', 'path': D2D + 'self_check.json', 'key': 'summary.detections_equal_expected', 'value': 12}]},
        'flag': {'fields': {'flag': 'handoff', 'default': 'off', 'flags_py_edited': False},
                 'checks': [hc('detect.gated', R + 'impl/handoff/detect.py', 'if not enabled("handoff"):'),
                            hc('render.gated', R + 'impl/handoff/render.py', 'if not enabled("handoff"):'),
                            bc('body.flag', '**Flag:** `handoff` (default off). I did not edit `flags.py`.')]},
        'other_units_untouched': {'fields': {'paths': D2FORBIDDEN},
                                  'checks': [{'id': 'D2.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': D2FORBIDDEN},
                                             {'id': 'D2.tree.d1_a1_receipts_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', 'audit/data/D1_handoff.json', R + 'impl/handoff/package.py',
                                                        R + 'impl/handoff/schema.json', R + 'impl/backend/store/']}]},
    },
    'findings': [
        {'text': "detection reads package_manager, test_runner and deps only from the detected language's manifests (fixture py_hatch_docs_lock gives package_manager null, not npm); the builder flags this as the reading most likely to differ from Verdict's bar-3 labels",
         'backed_by': [bc('body.ecosystem_reading', "**This is the reading most likely to differ from Verdict's labels.**"),
                       bc('body.ecosystem_example', 'gives `package_manager: null`, not `npm`')]},
        {'text': 'pytest detection is wider than the brief wording: setup.cfg [tool:pytest], tox.ini [pytest] and conftest.py at any depth outside skipped directories also count',
         'backed_by': [bc('body.pytest_wider', '**pytest detection is slightly wider than the brief\'s wording.**')]},
        {'text': 'the brief has no Java runner rule, so Java repos always get test_runner null',
         'backed_by': [bc('body.java_runner', 'Java has no runner rule in the brief, so Java repos always get `test_runner: null`.')]},
        {'text': 'deps lists direct declared names from root manifests only; subdirectory manifests in monorepos are not read',
         'backed_by': [bc('body.monorepo', 'Subdirectory manifests in monorepos are not read.')]},
        {'text': 'gate note: the launch message says the gate lists four prep_gaps, but D2_handoff.json (ca6cf7bc) lists three (flag, default_agent, C4 slot); the builder followed the prompt for all three',
         'backed_by': [bc('body.prep_gaps', "the launch message says the gate lists four `prep_gaps`, but `D2_handoff.json` (ca6cf7bc) lists three"),
                       mf('inbound_handoff.sha256_for_prep_gaps', 'audit/phase2/wave3/D2_handoff.json', D2HO)]},
        {'text': 'bar 3 (detection over Verdict-picked real repos) is not self-tested: the builder picked and read no real repos and ships audit/data/D2/detect_repos.py for Verdict',
         'backed_by': [bc('body.no_real_repos', 'I picked and read no real repos.')]},
    ],
}

# ---------------- A1fix (PR #34, head 7200dd66): write list from audit/phase2/a1fix/A1FIX_LAUNCH_PROMPT.md (e99dbcbe) section 3:
# "Write ONLY mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py". A1fix has no brief of its own; it fixes A1's behavior test 6
# under RULINGS_6 (02c45765), so the brief is A1's (spec/briefs/A1.md, whose Files line lists test_api_v2.py).
bc, hc, bac, mf, rc = mk('A1fix')
A1OTHER = [R + p for p in ('impl/backend/store/', 'impl/backend/migrations/', 'impl/backend/api_v2.py', 'impl/backend/requirements-v2.txt',
                           'impl/backend/tests/test_store_v2.py', 'impl/backend/api_detail.py', 'impl/backend/tests/test_api_detail.py')] + \
          ['audit/data/A1/', 'audit/data/C4/', 'audit/receipts.log']
U['A1fix'] = {
    'track': 'v2', 'pr': 34, 'head': '7200dd66db5531e867dc102c603fbef54ad5f789', 'branch': 'cursor/v2-a1fix-test-modules',
    'base': 'b848cab035b9f0350613be9b14abbdc8d1c882a0', 'agent': 'bc-b105340b-b367-5c7c-9d53-af8e7e1bcaf3',
    'brief': 'spec/briefs/A1.md', 'brief8': '620582b0', 'brief_attested_by': 'gate', 'prompt8': 'e99dbcbe',
    'prompt': {'sha256': 'e99dbcbe965ab2693da87d0cb6f16769d18c4fb774fc9b86566bf6a940328de2',
               'git_blob': '867ba43b72e0630a4b4bc7eafaeebcb412fa7311', 'manifest': 'audit/phase2/a1fix/SHA256SUMS'},
    'n_files': 1, 'adds_dels': [20, 2], 'minutes': [12, 15], 'model': 'composer-2.5',
    # GATE-PASS 343, canonical launch 346, and any later RESULT. Not 341 (COMMITTED package line).
    'pick': r'\| GATE-[A-Z]+ \| A1fix \||\| unit=A1fix \| phase=launch \||\| RESULT \| A1fix \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'composer-2.5', 'tier': 'C', 'budget': 15},
                           'checks': [rc('launch.tier', 'launch', 'tier=C '), rc('launch.budget', 'launch', 'budget=15 agent-min'),
                                      rc('launch.rulings6', 'launch', 'rulings6=02c45765'),
                                      mf('rulings6.sha256', 'audit/phase1/U0_GATE_RULINGS_6.md', '02c45765')]},
        'write_scope': {'fields': {'write_only': [R + 'impl/backend/tests/test_api_v2.py'], 'not_touched': A1OTHER},
                        'checks': [{'id': 'A1fix.prfiles.none_other', 'kind': 'pr_files_none_on_list', 'paths': A1OTHER},
                                   {'id': 'A1fix.tree.api_v2_store_receipts_unchanged', 'kind': 'blob_unchanged',
                                    'paths': ['audit/receipts.log', R + 'impl/backend/api_v2.py', R + 'impl/backend/store/']}]},
        'test_6_fix': {'fields': {'path': R + 'impl/backend/tests/test_api_v2.py'},
                       'checks': [bac('base.line24', R + 'impl/backend/tests/test_api_v2.py', '    assert loaded == []\n'),
                                  hc('head.expected', R + 'impl/backend/tests/test_api_v2.py', '    assert loaded == expected\n'),
                                  hc('head.modules_expected', R + 'impl/backend/tests/test_api_v2.py', '        assert body["modules"] == expected\n'),
                                  hc('head.test_6b', R + 'impl/backend/tests/test_api_v2.py', 'def test_behavior_6b_skip_and_list(monkeypatch):')]},
    },
    'findings': [],
}
# ---------------- C1 (PR #35, head af9e5c93): write list from /workspace/c1/C1_LAUNCH_PROMPT.md (4d2b4075) = spec/briefs/C1.md
# (ea70ceae) Files line; scored with the B2 flag off against v1 under RULINGS_8 (9f09a059, receipts line 376).
bc, hc, bac, mf, rc = mk('C1')
C1D = 'audit/data/C1/'
C1T = C1D + 'test_output.txt'
C1MAN = C1D + 'screens/manifest.json'
_c1m = open(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-c1-e89abcb3', 'C1', 'head', *C1MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_c1m) + _c1m).hexdigest().startswith('fb055143'), 'C1 manifest blob is not fb055143')
C1SHOTS = {e['file']: e['sha256'] for e in json.loads(_c1m)}; need(len(C1SHOTS) == 7, 'C1 manifest does not list 7 screens')
C1FORBIDDEN = [R + p for p in ('impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/recommender.py')] + \
              ['audit/receipts.log', 'audit/data/U5/', 'audit/data/C4/', 'audit/data/B2/']
U['C1'] = {
    'track': 'v2', 'pr': 35, 'head': 'af9e5c939597869d2e0447a8ad4bcc7d9aec1503', 'branch': 'cursor/v2-c1-onboarding',
    'base': 'e89abcb33ed877ffc8232dd038a391abf3fa3e8f', 'agent': 'bc-4965beb7-7bc8-5e51-bd02-8c0623a64c7a',
    'brief': 'spec/briefs/C1.md', 'brief8': 'ea70ceae', 'brief_attested_by': 'launch', 'prompt8': '4d2b4075',
    'prompt': {'sha256': '4d2b4075a27a0b61375d6d1a049ab5ce4409a343eb66add30a793164619956cb',
               'git_blob': '4e8ac4b57da320d4468064573aee279203336200', 'manifest': 'audit/phase2/c1/SHA256SUMS'},
    # no binary_manifests: v4.1 requires the manifest to list every other PR file in its directory, and screens/ also holds
    # SHA256SUMS and the seven .png.b64 copies; the PNG sha256 values are carried by verified.screens_manifest instead
    'n_files': 30, 'adds_dels': [2143, 104], 'minutes': [15, 60], 'model': 'claude-sonnet-5-5',
    # C1 launch-prompt gate (GATE-PASS | C1 | 4d2b4075, not yet on main), RULINGS_8 log ruling 376, canonical launch, RESULT,
    # phase=result. Not 318/319 (blind). The 376 line is "| GATE-PASS | C1 ruling |", matched only by its own alternative.
    'pick': r'\| GATE-[A-Z]+ \| C1 \||\| GATE-PASS \| C1 ruling \| RULINGS_8 9f09a059 \||\| unit=C1 \| phase=launch \||\| RESULT \| C1 \||\| unit=C1 \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 60},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=60 agent-min'),
                                      rc('launch.rulings8', 'launch', 'rulings8=9f09a059'),
                                      mf('rulings8.sha256', 'audit/phase1/U0_GATE_RULINGS_8.md', '9f09a059'),
                                      bc('body.minutes', 'About 15 of 60 agent-min'), bc('body.model', 'Model: claude-sonnet-5-5')]},
        'self_tests': {'fields': {'source': 'audit/data/C1/test_output.txt (builder-written); self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_30', C1T, '30 passed in 1.38s'), hc('test_output.backend_96', C1T, '96 passed, 1 skipped in 5.30s'),
                                  hc('test_output.node_43', C1T, 'ℹ pass 43'), hc('test_output.node_fail0', C1T, 'ℹ fail 0'),
                                  hc('test_output.v1_36', C1T, '36 passed, 0 failed')]},
        'screens_manifest': {'fields': {'path': C1MAN, 'entries': 7, 'sha256_by_file': C1SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'PNG bytes come back lossy over the connector; each committed .png.b64 was decoded off-generator and matched this manifest, SHA256SUMS and the PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), C1MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in C1SHOTS.items()]},
        'other_units_untouched': {'fields': {'paths': C1FORBIDDEN},
                                  'checks': [{'id': 'C1.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': C1FORBIDDEN},
                                             {'id': 'C1.tree.receipts_recommender_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/recommender/recommender.py']}]},
    },
    'findings': [],
}
# ---------------- C2 (PR #36, head 15b2c3a0): write list from /workspace/c2/C2_LAUNCH_PROMPT.md (57f60487) = spec/briefs/C2.md
# (0d449399) Files line; v1 cold-start path under RULINGS_9 (fe71d9de, receipts line 381) and RULINGS_8 (9f09a059).
bc, hc, bac, mf, rc = mk('C2')
C2D = 'audit/data/C2/'
C2T = C2D + 'test_output.txt'
C2MAN = C2D + 'screens/manifest.json'
_c2m = open(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-c2-c406dfd2', 'C2', 'head', *C2MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_c2m) + _c2m).hexdigest().startswith('a7a643c7'), 'C2 manifest blob is not a7a643c7')
C2SHOTS = {e['file']: e['sha256'] for e in json.loads(_c2m)}; need(len(C2SHOTS) == 6, 'C2 manifest does not list 6 screens')
C2FORBIDDEN = [R + p for p in ('impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/recommender.py')] + \
              ['audit/receipts.log', 'audit/data/U5/', 'audit/data/C4/', 'audit/data/B2/', 'audit/data/C1/']
U['C2'] = {
    'track': 'v2', 'pr': 36, 'head': '15b2c3a0e3bf8dbd686174d2df55ff3e2ab9fa5d', 'branch': 'cursor/v2-c2-feed-swipes',
    'base': 'ac2bb64be3c2f4d59a49b85ca78220731ba14092', 'agent': 'bc-9aa8ef22-291c-538c-93a7-be451b9c2465',
    'brief': 'spec/briefs/C2.md', 'brief8': '0d449399', 'brief_attested_by': 'launch', 'prompt8': '57f60487',
    'prompt': {'sha256': '57f60487476541d180b4d048e3015ab7a0276d19f456efec61d8ff4f48af549e',
               'git_blob': '91ba20519028d89b76a635c54c68e5e4d707eafc', 'manifest': 'audit/phase2/c2/SHA256SUMS'},
    # no binary_manifests (same reason as C1: screens/ also holds SHA256SUMS and the six .png.b64 copies)
    'n_files': 30, 'adds_dels': [2534, 6], 'minutes': [15, 60], 'model': 'claude-sonnet-5-5',
    # GATE-REVISE 381 (RULINGS_9), GATE-PASS 382, canonical launch 383, and any later RESULT / phase=result. Not 318/319 (blind).
    'pick': r'\| GATE-[A-Z]+ \| C2 \||\| unit=C2 \| phase=launch \||\| RESULT \| C2 \||\| unit=C2 \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 60},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=60 agent-min'),
                                      rc('launch.rulings8', 'launch', 'rulings8=9f09a059'), rc('launch.rulings9', 'launch', 'rulings9=fe71d9de'),
                                      mf('rulings8.sha256', 'audit/phase1/U0_GATE_RULINGS_8.md', '9f09a059'),
                                      mf('rulings9.sha256', 'audit/phase1/U0_GATE_RULINGS_9.md', 'fe71d9de'),
                                      bc('body.minutes', 'About 15 of 60 agent-min'), bc('body.model', 'Model: claude-sonnet-5-5')]},
        'self_tests': {'fields': {'source': 'audit/data/C2/test_output.txt (builder-written); self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_58', C2T, '58 passed in 1.47s'), hc('test_output.backend_154', C2T, '154 passed, 1 skipped in 6.98s'),
                                  hc('test_output.node_69', C2T, '# pass 69'), hc('test_output.node_fail0', C2T, '# fail 0'),
                                  hc('test_output.v1_36', C2T, '36 passed, 0 failed')]},
        'screens_manifest': {'fields': {'path': C2MAN, 'entries': 6, 'sha256_by_file': C2SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'PNG bytes come back lossy over the connector; each committed .png.b64 was decoded off-generator and matched this manifest, SHA256SUMS and the PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), C2MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in C2SHOTS.items()]},
        'other_units_untouched': {'fields': {'paths': C2FORBIDDEN},
                                  'checks': [{'id': 'C2.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': C2FORBIDDEN},
                                             {'id': 'C2.tree.receipts_recommender_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/recommender/recommender.py', R + 'impl/recommender/rec_v3.py']}]},
    },
    'findings': [],
}
# ---------------- C3 (PR #37, head 4bedee8e): write list from /workspace/c3/C3_LAUNCH_PROMPT.md (1a33e92d) = spec/briefs/C3.md
# (a399efec) Files line. Plan Auditor's 10:32 AM ET brief change (no new gate) adds c1_router.test.mjs, line 118 only. It is not
# an 'allowance': v4.1 needs allowance phrases on the gate line, and the change is on no main receipt line at 4d7b680f. The
# generator therefore lists that file as an off-brief discrepancy; verified.c1_router_edit and the finding below back the
# one-line edit (base line 118 old text, head line 118 new text, old text gone at head) and the toy.
bc, hc, bac, mf, rc = mk('C3')
C3D = 'audit/data/C3/'
C3T = C3D + 'test_output.txt'
C3TOY = C3D + 'toy_c1_retry.txt'
C3MAN = C3D + 'screens/manifest.json'
C3R = R + 'impl/swipe-ui/tests/v2/c1_router.test.mjs'
_c3m = open(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-c3-4d7b680f', 'C3', 'head', *C3MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_c3m) + _c3m).hexdigest().startswith('4d0d05d8'), 'C3 manifest blob is not 4d0d05d8')
C3SHOTS = {e['file']: e['sha256'] for e in json.loads(_c3m)}; need(len(C3SHOTS) == 6, 'C3 manifest does not list 6 screens')
C3FORBIDDEN = [R + p for p in ('impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/recommender.py',
                               'impl/swipe-ui/src/app.js', 'impl/swipe-ui/index.html', 'impl/backend/api_v2.py', 'impl/backend/tests/test_api_v2.py')] + \
              ['audit/receipts.log', 'audit/data/U5/', 'audit/data/C4/', 'audit/data/B2/', 'audit/data/C1/', 'audit/data/C2/']
U['C3'] = {
    'track': 'v2', 'pr': 37, 'head': '4bedee8e9c0dd1f57ab1e68bd860741a79d2fc72', 'branch': 'cursor/v2-c3-saved-library',
    'base': '4f349f96595ac2c4b042592a09eb778160d8c5aa', 'agent': 'bc-d31bc680-6473-59bb-9ff2-d626e63ae878',
    'brief': 'spec/briefs/C3.md', 'brief8': 'a399efec', 'brief_attested_by': 'launch', 'prompt8': '1a33e92d',
    'prompt': {'sha256': '1a33e92d63c089290b4e29526c3268cc57f2bf88b924031c3f6b32aa827765ec',
               'git_blob': '3a4ca35e88e872cc6efebe366b1ab5ae3b89bbda', 'manifest': 'audit/phase2/c3/SHA256SUMS'},
    # no binary_manifests (same reason as C1/C2: screens/ also holds SHA256SUMS and the six .png.b64 copies)
    'n_files': 29, 'adds_dels': [1961, 1], 'minutes': [15, 45], 'model': 'claude-sonnet-5-5',
    # GATE-PASS 388, canonical launch 389, and any later RESULT / phase=result. Not 318/319 (blind).
    'pick': r'\| GATE-[A-Z]+ \| C3 \||\| unit=C3 \| phase=launch \||\| RESULT \| C3 \||\| unit=C3 \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 45},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=45 agent-min'),
                                      rc('launch.rulings9', 'launch', 'rulings9=fe71d9de'), rc('gate.base', 'gate', 'base 4f349f96'),
                                      mf('rulings9.sha256', 'audit/phase1/U0_GATE_RULINGS_9.md', 'fe71d9de'),
                                      bc('body.minutes', 'about 15 of 45 agent-min'), bc('body.model', 'model claude-sonnet-5-5 (Tier B)')]},
        'self_tests': {'fields': {'source': 'audit/data/C3/test_output.txt (builder-written); self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_56', C3T, '56 passed in 1.85s'), hc('test_output.api_v2_3', C3T, '3 passed in 0.57s'),
                                  hc('test_output.backend_210', C3T, '210 passed, 1 skipped in 8.22s'),
                                  hc('test_output.node_c3_34', C3T, '# tests 34\n'), hc('test_output.node_v2_163', C3T, '# tests 163\n'),
                                  hc('test_output.node_v2_pass163', C3T, '# pass 163\n'), hc('test_output.node_fail0', C3T, '# fail 0'),
                                  hc('test_output.v1_36', C3T, '36 passed, 0 failed'), bc('body.v2_163', '`# tests 163`, `# pass 163`, `# fail 0`')]},
        'screens_manifest': {'fields': {'path': C3MAN, 'entries': 6, 'sha256_by_file': C3SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'PNG bytes come back lossy over the connector; each committed .png.b64 was decoded off-generator and matched this manifest, SHA256SUMS and the PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), C3MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in C3SHOTS.items()]},
        'c1_router_edit': {'fields': {'path': C3R, 'line': 118, 'base_git_blob': 'd6bdb1303a63934fcc39e7e2d27bdfcab2133e07',
                                      'base_sha256': '4354037ad893139259ea8aeebd4f6783c8e9b126efffa963c8b98ff7bae73272',
                                      'head_git_blob': 'b6fe8b44f1e53b03826e91363deffdd6885c1f2b',
                                      'head_sha256': '1d43853007ce958191a01448cbedb867b4479c6f668f3a15276242f752aed0b9',
                                      'granted_by': "Plan Auditor brief change 10:32 AM ET (no new gate; not on a main receipt line at 4d7b680f)",
                                      'toy': C3TOY},
                           'checks': [bac('c1_router.base_old', C3R, "  let status = 500;\n  const loc = { hash: '#/library' };\n  const router = createRouter({"),
                                      hc('c1_router.head_new', C3R, "  let status = 500;\n  const loc = { hash: '#/handoff/2401.00001' };\n  const router = createRouter({"),
                                      {'id': 'C3.c1_router.head_old_absent', 'kind': 'head_regex_absent', 'path': C3R, 'text': r"hash: '#/library' \}"},
                                      hc('toy.mutant_fails', C3TOY, 'not ok 14 - profile API 500 shows an error with Retry, and Retry recovers'),
                                      hc('toy.head_passes', C3TOY, 'ok 14 - profile API 500 shows an error with Retry, and Retry recovers\n# tests 18\n# pass 18\n# fail 0'),
                                      bc('body.c1_edit', "-  const loc = { hash: '#/library' };\n+  const loc = { hash: '#/handoff/2401.00001' };")]},
        'other_units_untouched': {'fields': {'paths': C3FORBIDDEN},
                                  'checks': [{'id': 'C3.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': C3FORBIDDEN},
                                             {'id': 'C3.tree.receipts_recommender_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/recommender/recommender.py', R + 'impl/recommender/rec_v3.py',
                                                        R + 'impl/swipe-ui/src/app.js', R + 'impl/backend/api_v2.py']}]},
    },
    'findings': [
        {'text': "c1_router.test.mjs is outside the brief/prompt write list; Plan Auditor's 10:32 AM ET brief change (no new gate) allows line 118 only. "
                 "At head the file differs from base 4f349f96 on line 118 alone ('#/library' -> '#/handoff/2401.00001'); the toy shows the edited test fails against a no-refetch Retry mutant and passes at head. "
                 "The change is not on any main receipt line at 4d7b680f, so the generator cannot record it as an allowance and lists the file as off-brief",
         'label': 'open', 'kind': 'brief_change_not_on_receipts', 'source': 'base and head file bytes + toy + PR body',
         'backed_by': [bac('finding.base_old', C3R, "const loc = { hash: '#/library' };"),
                       hc('finding.head_new', C3R, "const loc = { hash: '#/handoff/2401.00001' };"),
                       hc('finding.toy', C3TOY, '# pass 17\n# fail 1'),
                       bc('finding.body_brief_change', "per Plan Auditor's 10:32 AM ET brief change")]},
    ],
}
# ---------------- C5 (PR #38, head 67d54efa): write list from /workspace/c5/C5_LAUNCH_PROMPT.md (11782361) = spec/briefs/C5.md
# (cbfcee1c) Files line. Stacked on the C3 entry; C3 (PR #37) merges first. RULINGS_10 (8b5f72c2): exploration test and toy DEFERRED
# (skipped, never PASS); item 5 delete-leaves-meta-rows test pinned.
bc, hc, bac, mf, rc = mk('C5')
C5D = 'audit/data/C5/'
C5T = C5D + 'test_output.txt'
C5MUT = C5D + 'mutation_output.txt'
C5MAN = C5D + 'screens/manifest.json'
C5PT = R + 'impl/backend/tests/test_api_settings.py'
C5SUP = R + 'impl/swipe-ui/tests/v2/c5_support.test.mjs'
_c5m = open(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-c5-4d7b680f', 'C5', 'head', *C5MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_c5m) + _c5m).hexdigest().startswith('2bccfee4'), 'C5 manifest blob is not 2bccfee4')
C5SHOTS = {e['file']: e['sha256'] for e in json.loads(_c5m)}; need(len(C5SHOTS) == 6, 'C5 manifest does not list 6 screens')
C5_C3_FILES = ['audit/data/C3/capture.mjs', 'audit/data/C3/mutation_run.py', 'audit/data/C3/screens/SHA256SUMS', 'audit/data/C3/screens/library-empty__1280x800.png', 'audit/data/C3/screens/library-empty__1280x800.png.b64', 'audit/data/C3/screens/library-empty__390x844.png', 'audit/data/C3/screens/library-empty__390x844.png.b64', 'audit/data/C3/screens/library-error__1280x800.png', 'audit/data/C3/screens/library-error__1280x800.png.b64', 'audit/data/C3/screens/library-error__390x844.png', 'audit/data/C3/screens/library-error__390x844.png.b64', 'audit/data/C3/screens/library-normal__1280x800.png', 'audit/data/C3/screens/library-normal__1280x800.png.b64', 'audit/data/C3/screens/library-normal__390x844.png', 'audit/data/C3/screens/library-normal__390x844.png.b64', 'audit/data/C3/screens/manifest.json', 'audit/data/C3/seed_fixture.py', 'audit/data/C3/test_output.txt', 'audit/data/C3/toy_c1_retry.txt', 'mvp/meta-ai-v0/impl/backend/api_library.py', 'mvp/meta-ai-v0/impl/backend/tests/test_api_library.py', 'mvp/meta-ai-v0/impl/swipe-ui/src/library/harness.html', 'mvp/meta-ai-v0/impl/swipe-ui/src/library/index.js', 'mvp/meta-ai-v0/impl/swipe-ui/src/library/model.js', 'mvp/meta-ai-v0/impl/swipe-ui/src/library/render.js', 'mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs', 'mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_library.test.mjs', 'mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_live.test.mjs', 'mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_support.test.mjs']  # PR #37 head 4bedee8e, 29 files
C5FORBIDDEN = [R + p for p in ('impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/recommender.py',
                               'impl/swipe-ui/src/app.js', 'impl/swipe-ui/index.html', 'impl/backend/api_v2.py', 'impl/backend/tests/test_api_v2.py',
                               'impl/swipe-ui/src/library/', 'impl/swipe-ui/tests/v2/c1_router.test.mjs')] + \
              ['audit/receipts.log', 'audit/data/U5/', 'audit/data/C4/', 'audit/data/B2/', 'audit/data/C1/', 'audit/data/C2/', 'audit/data/C3/']
U['C5'] = {
    'track': 'v2', 'pr': 38, 'head': '67d54efa25f8a822a067947bd6dddbc8292c9b0a', 'branch': 'cursor/v2-c5-settings',
    'base': 'aade7dbc8abe87dc9842be97a7b19632242fe936', 'agent': 'bc-b6841a86-c32b-5e37-a073-c6e2b2215279',
    'brief': 'spec/briefs/C5.md', 'brief8': 'cbfcee1c', 'brief_attested_by': 'launch', 'prompt8': '11782361',
    'prompt': {'sha256': '11782361a144d10f14e2a4b942cc7487a34de65ecd23eb0e5ca31255af1dfacc',
               'git_blob': '3547b163fe7a8578780f1878d549640c048188a1', 'manifest': 'audit/phase2/c5/SHA256SUMS'},
    # no binary_manifests (screens/ also holds SHA256SUMS and the .png.b64 copies)
    'n_files': 30, 'adds_dels': [3164, 0], 'minutes': [26, 45], 'model': 'claude-sonnet-5-5',
    # GATE-REVISE 387, GATE-PASS 390, launch 391, and any later RESULT / phase=result. Not 318/319 (blind).
    'pick': r'\| GATE-[A-Z]+ \| C5 \||\| unit=C5 \| phase=launch \||\| RESULT \| C5 \||\| unit=C5 \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 45},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=45 agent-min'),
                                      rc('launch.rulings8', 'launch', 'rulings8=9f09a059'), rc('launch.rulings9', 'launch', 'rulings9=fe71d9de'),
                                      rc('launch.rulings10', 'launch', 'rulings10=8b5f72c2'), rc('gate.base', 'gate', 'base aade7dbc'),
                                      mf('rulings8.sha256', 'audit/phase1/U0_GATE_RULINGS_8.md', '9f09a059'),
                                      mf('rulings9.sha256', 'audit/phase1/U0_GATE_RULINGS_9.md', 'fe71d9de'),
                                      mf('rulings10.sha256', 'audit/phase1/U0_GATE_RULINGS_10.md', '8b5f72c2'),
                                      bc('body.minutes', 'about 26 of 45 agent-min'), bc('body.model', 'B, claude-sonnet-5-5')]},
        'self_tests': {'fields': {'source': 'audit/data/C5/test_output.txt (builder-written); self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_102', C5T, '102 passed, 2 skipped in 4.66s'), hc('test_output.api_v2_3', C5T, '3 passed in 0.07s'),
                                  hc('test_output.backend_256', C5T, '256 passed, 3 skipped in 12.31s'),
                                  hc('test_output.node_c5_49', C5T, '# tests 49\n'), hc('test_output.node_c5_pass49', C5T, '# pass 49\n'),
                                  hc('test_output.node_v2_178', C5T, '# tests 178\n'), hc('test_output.node_v2_pass178', C5T, '# pass 178\n'),
                                  hc('test_output.node_fail0', C5T, '# fail 0'), hc('test_output.v1_36', C5T, '36 passed, 0 failed'),
                                  hc('mutation.33_of_33', C5MUT, 'killed 33 of 33, survived 0')]},
        'exploration_deferred': {'fields': {'ruling': 'RULINGS_10 (8b5f72c2)', 'status': 'DEFERRED (pytest skip), not PASS',
                                            'tests': ['test_exploration_off_gives_zero_explore_items_in_the_next_feed', 'test_toy_exploration_off_means_zero_explore_items']},
                                 'checks': [hc('test.explore_skip', C5PT, '@pytest.mark.skip(reason="DEFERRED under RULINGS_10: v1 makes no explore items, so \'exploration_on: false gives 0 explore\' cannot fail")\ndef test_exploration_off_gives_zero_explore_items_in_the_next_feed():'),
                                            hc('test.toy_skip', C5PT, '@pytest.mark.skip(reason="DEFERRED under RULINGS_10: exploration toy (PLAN_V2_TRACK:229) cannot fail on v1")\ndef test_toy_exploration_off_means_zero_explore_items():'),
                                            hc('test_output.explore_skipped', C5T, 'SKIPPED [1] impl/backend/tests/test_api_settings.py:210: DEFERRED under RULINGS_10'),
                                            hc('test_output.toy_skipped', C5T, 'SKIPPED [1] impl/backend/tests/test_api_settings.py:215: DEFERRED under RULINGS_10'),
                                            {'id': 'C5.test_output.no_explore_pass', 'kind': 'head_regex_absent', 'path': C5T, 'text': r'(test_exploration_off_gives_zero|test_toy_exploration_off)\S*\s+PASS'},
                                            bc('body.explore_deferred', '| `exploration_on: false` gives 0 explore | **DEFERRED under RULINGS_10** (skipped test, not a pass) |')]},
        'delete_leaves_meta_rows': {'fields': {'ruling': 'RULINGS_10 item 5', 'test': 'test_delete_leaves_the_c2_meta_rows_event_id_and_undone'},
                                    'checks': [hc('test.delete_meta', C5PT, 'def test_delete_leaves_the_c2_meta_rows_event_id_and_undone(store):\n    """RULINGS_10 item 5')]},
        'real_home_guard': {'fields': {'disclosure': 'a mutant once wrote a fixture run log into the builder VM ~/.lasse (deleted by the builder); no committed path is under a home directory'},
                            'checks': [hc('guard.write_log', C5PT, 'assert home == Path(os.environ["LASSE_HOME"]), "refusing to write a fixture outside the temp LASSE_HOME"'),
                                       hc('guard.node_support', C5SUP, "if (!lasseHome) throw new Error('tests must pass a temp LASSE_HOME, never the real ~/.lasse');"),
                                       hc('guard.mutation_home', C5D + 'mutation_run.py', 'env = dict(os.environ, HOME=fake_home'),
                                       bc('body.real_home', '**Real home touched, and cleaned up.**')]},
        'other_units_untouched': {'fields': {'paths': C5FORBIDDEN, 'c3_pr37_files': len(C5_C3_FILES)},
                                  'checks': [{'id': 'C5.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': C5FORBIDDEN},
                                             {'id': 'C5.prfiles.no_overlap_pr37', 'kind': 'pr_files_none_on_list', 'paths': C5_C3_FILES},
                                             {'id': 'C5.tree.receipts_recommender_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/recommender/recommender.py', R + 'impl/recommender/rec_v3.py',
                                                        R + 'impl/swipe-ui/src/app.js', R + 'impl/backend/api_v2.py', R + 'impl/backend/tests/test_api_v2.py']}]},
        'screens_manifest': {'fields': {'path': C5MAN, 'entries': 6, 'sha256_by_file': C5SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'each committed .png.b64 was decoded off-generator and matched this manifest, SHA256SUMS and the committed PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), C5MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in C5SHOTS.items()]},
    },
    'findings': [
        {'text': "delete my data leaves C2's meta rows (event_id:<uuid>, undone:<feed_id>:<index>); Store has no public meta delete. A re-onboarded user can match a stale undone: marker (deterministic v1 feed_ids). Fix needs an A1 meta delete or a C2 key change under its own gate",
         'label': 'open', 'kind': 'cross_unit_data_residue', 'source': 'test file + PR body (RULINGS_10 item 5)',
         'backed_by': [hc('finding.meta_test', C5PT, 'def test_delete_leaves_the_c2_meta_rows_event_id_and_undone(store):'),
                       bc('finding.meta_body', 'Because v1 feed_ids are deterministic, a re-onboarded user can match a stale `undone:` marker.')]},
        {'text': "builder disclosure: a mutant ('log path ignores LASSE_HOME') wrote a fixture ingest_runs.jsonl into the build VM's real ~/.lasse; builder deleted it and added guards (write_log assert, throwaway HOME per mutant). Nothing under a home path is in the PR",
         'backed_by': [bc('finding.home_body', 'the mutant "log path ignores LASSE_HOME" made my own test helper write a fixture `ingest_runs.jsonl` into the real `~/.lasse` of this VM'),
                       hc('finding.home_guard', C5PT, 'refusing to write a fixture outside the temp LASSE_HOME')]},
    ],
}
# ---------------- B2r-gen (PR #39, head 41c64393): brief = RULINGS_12 (c9362168, launch line brief=c9362168); prompt b6dfd89e
# (audit/phase2/b2r-gen). Write list = the prompt's "## Write list" (3 files under audit/data/B2r_gen/). Non-code unit.
bc, hc, bac, mf, rc = mk('B2r-gen')
B2D = 'audit/data/B2r_gen/'
B2ST = B2D + 'SELFTEST.txt'
B2FORBIDDEN = ['audit/receipts.log', 'audit/phase2/b2/', 'audit/data/B2r_pilot/', 'audit/data/B2/',
               'audit/phase1/U2B2_PERSONAS_v2.json', 'audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json']
U['B2r-gen'] = {
    'track': 'v2', 'pr': 39, 'head': '41c643935227dd8e1497e4ec437780fbdf1ddc65', 'branch': 'cursor/v2-b2r-persona-gen',
    'base': 'b6adf920a870f613e876daa55233577fc0209c57', 'agent': 'bc-fedd10c9-aad5-5984-93e6-b4ee2c337699',
    'brief': 'audit/phase1/U0_GATE_RULINGS_12.md', 'brief8': 'c9362168', 'brief_attested_by': 'launch', 'prompt8': 'b6dfd89e',
    'prompt': {'sha256': 'b6dfd89e600687eb38153dccdf535862e19a4b1f69b8df9b9eaaadb97b8590f4',
               'git_blob': '2563f3a5d7027067d8b2eaae8117a185a7bb56dc', 'manifest': 'audit/phase2/b2r-gen/SHA256SUMS'},
    'n_files': 3, 'adds_dels': [240, 0], 'minutes': [3, 10], 'model': 'claude-sonnet-5-5',
    # GATE-PASS 419/424, canonical launch 422, and any later RESULT / phase=result. Not 318/319 (blind).
    'pick': r'\| GATE-[A-Z]+ \| B2r-gen \||\| unit=B2r-gen \| phase=launch \||\| RESULT \| B2r-gen \||\| unit=B2r-gen \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 10},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=10 agent-min'),
                                      rc('launch.rulings12', 'launch', 'rulings12=c9362168'), rc('gate.base', 'gate', 'base b6adf920'),
                                      mf('rulings12.sha256', 'audit/phase1/U0_GATE_RULINGS_12.md', 'c9362168'),
                                      bc('body.minutes', 'about 3 of 10 agent-min'), bc('body.model', 'claude-sonnet-5-5 (high)')]},
        'catalog_output': {'fields': {'path': B2D + 'B2R_PERSONAS.json', 'sha256': '7ef352fb04a97e112ba80e28a231a651716706c91108c9e872c0a6bce6327abf',
                                      'local_reproduction': 'two runs off-generator, byte-identical to head; not a seal or a pilot'},
                           'checks': [bc('body.catalog_sha', '7ef352fb04a97e112ba80e28a231a651716706c91108c9e872c0a6bce6327abf'),
                                      hc('selftest.catalog_sha', B2ST, '7ef352fb04a97e112ba80e28a231a651716706c91108c9e872c0a6bce6327abf')]},
        'self_tests': {'fields': {'source': B2ST + ' (builder-written); self-test, not a Verdict score'},
                       'checks': [bc('body.selftest', 'expected PASS 3/3, expected FAIL 5/5')]},
        'copied_fields': {'fields': {'gate_q6': 'copied-field list must be empty', 'builder': 'EMPTY',
                                     'top_level_notes': 'dropped; RULINGS_12 item 2 lists schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, snapshot'},
                          'checks': [bc('body.q6_empty', 'Copied-field list: EMPTY')]},
        'other_units_untouched': {'fields': {'paths': B2FORBIDDEN},
                                  'checks': [{'id': 'B2r-gen.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': B2FORBIDDEN},
                                             {'id': 'B2r-gen.tree.receipts_inputs_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', 'audit/phase1/U2B2_PERSONAS_v2.json', 'audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json',
                                                        'audit/phase1/U0_GATE_RULINGS_12.md']}]},
    },
    'findings': [
        {'text': "builder RESULT table swaps the git blobs of gen_personas.py (actual bc3c6024) and SELFTEST.txt (actual 2ff5e2f2); all three sha256 values match",
         'backed_by': [bc('finding.blob_table_selftest', '2ff5e2f2')]},
        {'text': "the top-level notes field of 451598de is not in B2R_PERSONAS.json; RULINGS_12 item 2 keeps only schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, snapshot (plus variant)",
         'backed_by': [{'id': 'B2r-gen.finding.notes_absent', 'kind': 'head_regex_absent', 'path': B2D + 'B2R_PERSONAS.json', 'text': r'"notes"'}]},
    ],
}
# ---------------- D3 (PR #40, head 560dbf15): write list = spec/briefs/D3.md (2e40b58e) Files line, launch prompt a1979d08.
# Plan Auditor's BRIEF-CHANGE (receipts line 415, 11:29 AM ET) adds c1_router.test.mjs L115-130 only. It is not an 'allowance':
# v4.1 reads allowance phrases from the gate line only, and the D3 gate line (423, the restated GATE-PASS) does not carry it; the
# BRIEF-CHANGE line is neither gate nor launch, so no receipt_contains check can reach it. The generator therefore lists that file
# as an off-brief discrepancy; verified.c1_router_edit and the finding below back the one-line insert and the toy.
bc, hc, bac, mf, rc = mk('D3')
D3D = 'audit/data/D3/'
D3T = D3D + 'test_output.txt'
D3MAN = D3D + 'screens/manifest.json'
D3R = R + 'impl/swipe-ui/tests/v2/c1_router.test.mjs'
D3IDX = R + 'impl/swipe-ui/src/handoff/index.js'
_d3m = open(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'inputs-d3-2c42caee', 'D3', 'head', *D3MAN.split('/')), 'rb').read()
need(hashlib.sha1(b'blob %d\0' % len(_d3m) + _d3m).hexdigest().startswith('8377ff76'), 'D3 manifest blob is not 8377ff76')
D3SHOTS = {e['file']: e['sha256'] for e in json.loads(_d3m)}; need(len(D3SHOTS) == 12, 'D3 manifest does not list 12 screens')
D3FORBIDDEN = [R + p for p in ('impl/swipe-ui/src/handoff/outcome.js', 'impl/swipe-ui/src/app.js', 'impl/backend/api_v2.py',
                               'impl/handoff/', 'impl/backend/store/')] + \
              ['audit/receipts.log', 'audit/data/U5/', 'audit/data/C1/', 'audit/data/C2/', 'audit/data/C3/', 'audit/data/C4/', 'audit/data/C5/', 'audit/data/D1/', 'audit/data/D2/', 'audit/data/B2/']
U['D3'] = {
    'track': 'v2', 'pr': 40, 'head': '560dbf158897b4d4e213d762c4d16084b202479c', 'branch': 'cursor/v2-d3-handoff-export',
    'base': '6b2557e2344fa2e97f9852914b0c1baa719913f7', 'agent': 'bc-781acd6c-f5cd-561f-9f55-fa6cbf9c0b1c',
    'brief': 'spec/briefs/D3.md', 'brief8': '2e40b58e', 'brief_attested_by': 'launch', 'prompt8': 'a1979d08',
    'prompt': {'sha256': 'a1979d081b77164245f17ba03465e9d34e68f3ef46a508537f7db02b0234ed9c',
               'git_blob': 'dcee0acdaf0273ca6b78828de2d2008fc81cf386', 'manifest': 'audit/phase2/d3/SHA256SUMS'},
    # no binary_manifests (screens/ also holds SHA256SUMS and the twelve .png.b64 copies; same as C3/C5)
    'n_files': 46, 'adds_dels': [2646, 0], 'minutes': [26, 45], 'model': 'claude-sonnet-5-5',
    # restated GATE-PASS 423 and canonical launch 421, and any later RESULT / phase=result. Not 318/319 (blind).
    'pick': r'\| GATE-[A-Z]+ \| D3 \||\| unit=D3 \| phase=launch \||\| RESULT \| D3 \||\| unit=D3 \| phase=result \|',
    'verified': {
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'budget': 45},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=45 agent-min'),
                                      rc('launch.brief', 'launch', 'brief=2e40b58e'), rc('gate.base', 'gate', 'base 6b2557e2'),
                                      rc('gate.restates', 'gate', 'restates PA 11:29 AM ET'),
                                      rc('launch.prompt', 'launch', 'prompt=a1979d08 '),
                                      bc('body.minutes', 'About 26 of 45 agent-min (model: claude-sonnet-5-5, Tier B)')]},
        'self_tests': {'fields': {'source': 'audit/data/D3/test_output.txt (builder-written); self-test, not a Verdict score'},
                       'checks': [hc('test_output.pytest_38', D3T, '38 passed in 1.68s'), hc('test_output.api_v2_3', D3T, '3 passed in 0.58s'),
                                  hc('test_output.pytest_207', D3T, '207 passed in 2.67s'),
                                  hc('test_output.backend_350', D3T, '350 passed, 3 skipped in 15.01s'),
                                  hc('test_output.node_d3_40', D3T, '# tests 40\n'), hc('test_output.node_v2_252', D3T, '# tests 252\n'),
                                  hc('test_output.node_v2_pass252', D3T, '# pass 252\n'), hc('test_output.node_fail0', D3T, '# fail 0'),
                                  hc('test_output.v1_36', D3T, '36 passed, 0 failed')]},
        'baseline_claim': {'fields': {'prompt_baseline': 'C5 CONFIRM 11:20 AM ET: v2 178/178, backend 256 passed, 3 skipped, v1 36',
                                      'builder_measured_on_base_6b2557e2': 'backend 312 passed, 3 skipped; v2 212 passed',
                                      'note': 'not re-run here; a discrepancy for Verdict'},
                           'checks': [bc('body.baseline', 'on base 6b2557e2 in this environment I measured backend 312 passed, 3 skipped and v2 212 passed, not the 256 and 178 in the prompt')]},
        'screens_manifest': {'fields': {'path': D3MAN, 'entries': 12, 'sha256_by_file': D3SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'PNG bytes come back lossy over the connector; each committed .png.b64 was decoded off-generator and matched this manifest, the PR body table, SHA256SUMS and the PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), D3MAN, '"file": "%s",\n    "sha256": "%s"' % (f, h)) for f, h in D3SHOTS.items()]},
        'c1_router_edit': {'fields': {'path': D3R, 'allowed_lines': 'L115-130', 'inserted_at_head_line': 122,
                                      'base_git_blob': 'b6fe8b44f1e53b03826e91363deffdd6885c1f2b',
                                      'base_sha256': '1d43853007ce958191a01448cbedb867b4479c6f668f3a15276242f752aed0b9',
                                      'head_git_blob': 'f806aced5f8c03addad7b712b9a1b3a43b76eb2b',
                                      'head_sha256': 'b2e86f8d031148886719b9eb9a561b685660e0bf50f54d779e7ca2d6893e57cf',
                                      'granted_by': 'receipts line 415, 11:29 AM ET BRIEF-CHANGE | D3 | prompt a1979d08 (Plan Auditor); not the gate line, so not a v4.1 allowance',
                                      'toys': [D3D + 'c1_router_toy_mutant_FAIL.txt', D3D + 'c1_router_toy_head_PASS.txt', D3D + 'c1_router_original_on_head_FAIL.txt']},
                           'checks': [bac('c1_router.base_ctx', D3R, "    fetch: async () => jsonResponse(status, { user_id: 'local' }),\n  });\n  await router.render();"),
                                      hc('c1_router.head_insert', D3R, "    fetch: async () => jsonResponse(status, { user_id: 'local' }),\n    importModule: async () => { throw new Error('not built'); },\n  });\n  await router.render();"),
                                      {'id': 'D3.c1_router.base_no_stub', 'kind': 'base_regex_absent', 'path': D3R, 'text': r"importModule: async \(\) => \{ throw new Error\('not built'\); \}"},
                                      hc('toy.mutant_fails', D3D + 'c1_router_toy_mutant_FAIL.txt', 'not ok 14 - profile API 500 shows an error with Retry, and Retry recovers'),
                                      hc('toy.head_passes', D3D + 'c1_router_toy_head_PASS.txt', '# tests 18\n# suites 0\n# pass 18\n# fail 0'),
                                      hc('toy.original_fails_on_head', D3D + 'c1_router_original_on_head_FAIL.txt', '# pass 17\n# fail 1'),
                                      bc('body.c1_brief_change', 'Gate question 1 granted as a BRIEF-CHANGE for `c1_router.test.mjs` L115-130 only.')]},
        'other_units_untouched': {'fields': {'paths': D3FORBIDDEN},
                                  'checks': [{'id': 'D3.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': D3FORBIDDEN},
                                             {'id': 'D3.tree.receipts_app_api_v2_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/swipe-ui/src/app.js', R + 'impl/backend/api_v2.py']}]},
    },
    'findings': [
        {'text': "c1_router.test.mjs is outside the brief file list; Plan Auditor's BRIEF-CHANGE (receipts line 415, 11:29 AM ET) allows L115-130 only. "
                 "At head the file differs from base 6b2557e2 by one inserted line (head line 122, a throwing importModule stub); the toy fails on the app.js:209 no-refetch mutant and passes at head. "
                 "v4.1 takes allowances only from the gate line (423, which does not carry the grant), so the generator lists the file as off-brief",
         'label': 'open', 'kind': 'brief_change_not_on_gate_line', 'source': 'base and head file bytes + toys + PR body',
         'backed_by': [hc('finding.head_insert', D3R, "    importModule: async () => { throw new Error('not built'); },"),
                       hc('finding.toy', D3D + 'c1_router_toy_mutant_FAIL.txt', '# pass 17\n# fail 1'),
                       bc('finding.body_brief_change', 'One line added inside the L115-130 test (it is L115-131 after the insert).')]},
        {'text': "baseline mismatch: the prompt quotes C5 CONFIRM (backend 256 passed, 3 skipped; v2 178) as the base 6b2557e2 baseline; the builder reports measuring backend 312 passed, 3 skipped and v2 212 on the same base. Not re-run here",
         'label': 'open', 'kind': 'baseline_mismatch', 'source': 'PR body + launch prompt',
         'backed_by': [bc('finding.baseline_body', 'I measured backend 312 passed, 3 skipped and v2 212 passed, not the 256 and 178 in the prompt')]},
        {'text': "Mark outcome lazy-imports ./outcome.js, which D3 does not create (brief: outcome.js excepted); on a failed import it shows 'Outcome tracking is not available yet.' The mount(host, ctx) contract is the builder's guess for D4",
         'label': 'open', 'kind': 'interface_guess', 'source': 'head file + PR body',
         'backed_by': [hc('finding.outcome_import', D3IDX, "import('./outcome.js')"),
                       hc('finding.outcome_note', D3IDX, "'Outcome tracking is not available yet.'"),
                       {'id': 'D3.finding.outcome_absent', 'kind': 'pr_files_none_on_list', 'paths': [R + 'impl/swipe-ui/src/handoff/outcome.js']}]},
    ],
}
# v4: brief file-list entries starting with one of these prefixes resolve under that code root
# (impl/ -> mvp/meta-ai-v0/ is the v3 rule; some briefs write the code directories under impl/ without it)
U['code_root_prefixes'] = {R: ['impl/'], R + 'impl/': ['backend/', 'handoff/', 'poller/', 'recommender/', 'swipe-ui/']}
out = canon(U); open(OUT, 'wb').write(out); print(OUT, hashlib.sha256(out).hexdigest(), sorted(U))
