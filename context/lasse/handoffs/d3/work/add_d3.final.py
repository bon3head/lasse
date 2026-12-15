import json
p='make_units_v4.py';s=open(p).read()
a="+ a B2r-gen entry (PR #39, head 41c64393, base b6adf920), whose manifest is read from tests/fixtures/inputs-b2rgen-5eed2430\n"
assert a in s; s=s.replace(a,a+"+ a D3 entry (PR #40, head 560dbf15, base 6b2557e2), whose manifest is read from tests/fixtures/inputs-d3-2c42caee\n")
add='''# ---------------- D3 (PR #40, head 560dbf15): write list = spec/briefs/D3.md (2e40b58e) Files line, launch prompt a1979d08.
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
need(hashlib.sha1(b'blob %d\\0' % len(_d3m) + _d3m).hexdigest().startswith('8377ff76'), 'D3 manifest blob is not 8377ff76')
D3SHOTS = {e['file']: e['sha256'] for e in json.loads(_d3m)}; need(len(D3SHOTS) == 12, 'D3 manifest does not list 12 screens')
D3FORBIDDEN = [R + p for p in ('impl/swipe-ui/src/handoff/outcome.js', 'impl/swipe-ui/src/app.js', 'impl/backend/api_v2.py',
                               'impl/handoff/', 'impl/backend/store/')] + \\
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
    'pick': r'\\| GATE-[A-Z]+ \\| D3 \\||\\| unit=D3 \\| phase=launch \\||\\| RESULT \\| D3 \\||\\| unit=D3 \\| phase=result \\|',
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
                                  hc('test_output.node_d3_40', D3T, '# tests 40\\n'), hc('test_output.node_v2_252', D3T, '# tests 252\\n'),
                                  hc('test_output.node_v2_pass252', D3T, '# pass 252\\n'), hc('test_output.node_fail0', D3T, '# fail 0'),
                                  hc('test_output.v1_36', D3T, '36 passed, 0 failed')]},
        'baseline_claim': {'fields': {'prompt_baseline': 'C5 CONFIRM 11:20 AM ET: v2 178/178, backend 256 passed, 3 skipped, v1 36',
                                      'builder_measured_on_base_6b2557e2': 'backend 312 passed, 3 skipped; v2 212 passed',
                                      'note': 'not re-run here; a discrepancy for Verdict'},
                           'checks': [bc('body.baseline', 'on base 6b2557e2 in this environment I measured backend 312 passed, 3 skipped and v2 212 passed, not the 256 and 178 in the prompt')]},
        'screens_manifest': {'fields': {'path': D3MAN, 'entries': 12, 'sha256_by_file': D3SHOTS, 'png_bytes_hashed_here': False,
                                        'note': 'PNG bytes come back lossy over the connector; each committed .png.b64 was decoded off-generator and matched this manifest, the PR body table, SHA256SUMS and the PNG git blob'},
                             'checks': [hc('manifest.%s' % f.replace('.png', ''), D3MAN, '"file": "%s",\\n    "sha256": "%s"' % (f, h)) for f, h in D3SHOTS.items()]},
        'c1_router_edit': {'fields': {'path': D3R, 'allowed_lines': 'L115-130', 'inserted_at_head_line': 122,
                                      'base_git_blob': 'b6fe8b44f1e53b03826e91363deffdd6885c1f2b',
                                      'base_sha256': '1d43853007ce958191a01448cbedb867b4479c6f668f3a15276242f752aed0b9',
                                      'head_git_blob': 'f806aced5f8c03addad7b712b9a1b3a43b76eb2b',
                                      'head_sha256': 'b2e86f8d031148886719b9eb9a561b685660e0bf50f54d779e7ca2d6893e57cf',
                                      'granted_by': 'receipts line 415, 11:29 AM ET BRIEF-CHANGE | D3 | prompt a1979d08 (Plan Auditor); not the gate line, so not a v4.1 allowance',
                                      'toys': [D3D + 'c1_router_toy_mutant_FAIL.txt', D3D + 'c1_router_toy_head_PASS.txt', D3D + 'c1_router_original_on_head_FAIL.txt']},
                           'checks': [bac('c1_router.base_ctx', D3R, "    fetch: async () => jsonResponse(status, { user_id: 'local' }),\\n  });\\n  await router.render();"),
                                      hc('c1_router.head_insert', D3R, "    fetch: async () => jsonResponse(status, { user_id: 'local' }),\\n    importModule: async () => { throw new Error('not built'); },\\n  });\\n  await router.render();"),
                                      {'id': 'D3.c1_router.base_no_stub', 'kind': 'base_regex_absent', 'path': D3R, 'text': r"importModule: async \\(\\) => \\{ throw new Error\\('not built'\\); \\}"},
                                      hc('toy.mutant_fails', D3D + 'c1_router_toy_mutant_FAIL.txt', 'not ok 14 - profile API 500 shows an error with Retry, and Retry recovers'),
                                      hc('toy.head_passes', D3D + 'c1_router_toy_head_PASS.txt', '# tests 18\\n# suites 0\\n# pass 18\\n# fail 0'),
                                      hc('toy.original_fails_on_head', D3D + 'c1_router_original_on_head_FAIL.txt', '# pass 17\\n# fail 1'),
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
                       hc('finding.toy', D3D + 'c1_router_toy_mutant_FAIL.txt', '# pass 17\\n# fail 1'),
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
'''
m="# v4: brief file-list entries starting"
assert s.count(m)==1; s=s.replace(m,add+m); open(p,'w').write(s)
