"""Copy audit/tools/handoff_units.json (main 48874c77, sha256 79f7ce97) and add a D1 entry.
Writes canonical JSON to /workspace/d1-handoff/handoff_units.json. The committed file is not edited."""
import json, hashlib
SRC = '/workspace/handoff-gen/audit/tools/handoff_units.json'
OUT = '/workspace/d1-handoff/handoff_units.json'
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
b = open(SRC, 'rb').read(); assert hashlib.sha256(b).hexdigest().startswith('79f7ce97'); U = json.loads(b); assert canon(U) == b
R = 'mvp/meta-ai-v0/'
D = 'audit/data/D1/'
P1 = D + 'packages/2610.06679v1.json'
bc = lambda i, t: {'id': 'D1.' + i, 'kind': 'body_contains', 'text': t}
hc = lambda i, p, t: {'id': 'D1.' + i, 'kind': 'head_contains', 'path': p, 'text': t}
hra = lambda i, p, t: {'id': 'D1.' + i, 'kind': 'head_regex_absent', 'path': p, 'text': t}
je = lambda i, p, k, v: {'id': 'D1.' + i, 'kind': 'head_json_equals', 'path': p, 'key': k, 'value': v}
mf = lambda i, p, h: {'id': 'D1.' + i, 'kind': 'main_file_sha256', 'path': p, 'prefix': h}
rc = lambda i, ln, t: {'id': 'D1.' + i, 'kind': 'receipt_contains', 'line': ln, 'text': t}
FORBIDDEN = [R + p for p in ('impl/recommender/rec_v3.py', 'impl/recommender/tests/test_rec_v3.py', 'impl/recommender/embeddings.py',
                             'impl/recommender/tests/test_embeddings.py', 'impl/recommender/requirements-v2.txt', 'pyproject.toml',
                             'impl/swipe-ui/src/detail/*', 'impl/swipe-ui/tests/v2/c4_*.test.mjs', 'impl/backend/api_detail.py',
                             'impl/backend/tests/test_api_detail.py', 'impl/backend/store/', 'impl/backend/migrations/0001_init.sql',
                             'impl/backend/api_v2.py', 'impl/backend/requirements-v2.txt', 'impl/backend/tests/test_store_v2.py',
                             'impl/backend/tests/test_api_v2.py', 'impl/poller/')] + \
            ['audit/data/B2/', 'audit/data/B1/', 'audit/data/C4/', 'audit/data/A1/', 'audit/receipts.log']
ACC = '1f46803362569e0f2cf67b49c69fb2ae4da2630a28c90fa559f1bc68f05c39b7'
HO = 'e2baa2011cf7efa7eb24e061134ad603b89fac742633c0639bb030e55bb30edd'
U['D1'] = {
    'track': 'v2', 'pr': 31, 'head': 'e9628a033265169a790b198f73bce32369482c6d', 'branch': 'cursor/v2-d1-handoff-package',
    'base': '375c27fdb9ac7524867982efd0dc1ff7d4c41534', 'agent': 'bc-0652cbde-967a-5089-bb3b-c01e4b408c35',
    'brief': 'spec/briefs/D1.md', 'brief8': '8fe03c1f', 'brief_attested_by': 'launch', 'prompt8': '472c6d62',
    'prompt': {'sha256': '472c6d623ce9a3361f6b7b9db192c1d3e58ad535294efba4f65ccfaa3e4a1cf5',
               'git_blob': '0fa639cfeea6465f427f76253a8634e21209e312', 'manifest': 'audit/phase2/wave3/MANIFEST.sha256'},
    'n_files': 20, 'adds_dels': [1970, 0], 'minutes': [20, 60], 'model': 'claude-sonnet-5-5',
    'pick': r'\| GATE-[A-Z]+ \| D1 \||\| LAUNCH \| D1 \||\| STALL \| D1 \|',
    'verified': {
        'launch_handoff': {'fields': {'path': 'audit/phase2/wave3/D1_handoff.json', 'sha256': HO},
                           'checks': [mf('inbound_handoff.sha256', 'audit/phase2/wave3/D1_handoff.json', HO),
                                      rc('launch.handoff', 'launch', 'handoff=e2baa201 '),
                                      bc('body.handoff_preflight', '`D1_handoff.json` sha256 = `e2baa201…0edd`')]},
        'acceptance_picks': {'fields': {'main_path': 'audit/phase2/wave3/D1_ACCEPTANCE.json', 'head_path': D + 'D1_ACCEPTANCE.json', 'sha256': ACC, 'picks': 3,
                                        'note': 'head copy has the same git blob b39355ba as the main copy (see changed_files sha256); only this file is used from the pick source'},
                             'checks': [mf('acceptance.main_sha256', 'audit/phase2/wave3/D1_ACCEPTANCE.json', ACC),
                                        hc('run_log.acceptance_sha256', D + 'run_log.txt', 'D1_ACCEPTANCE.json sha256 ' + ACC + ' (checked before use)'),
                                        bc('body.no_swap', 'and I did not swap in another paper')]},
        'model_and_tier': {'fields': {'model': 'claude-sonnet-5-5', 'tier': 'B', 'agent_minutes_self_reported': 20, 'budget': 60},
                           'checks': [rc('launch.tier', 'launch', 'tier=B '), rc('launch.budget', 'launch', 'budget=60 agent-min'),
                                      bc('body.minutes', 'about 20 of 60 in total'), bc('body.model', 'Model: Claude Sonnet 5.5 (Tier B).')]},
        'per_paper_results': {'fields': {'2610.06679v1': 'FAIL: CPU experiment did not complete (TabPFN license gate; matplotlib missing from requirements.txt)',
                                         '2610.13118v1': 'PASS', '2610.05879v1': 'PASS', 'swap': False, 'source': 'run_log.txt (builder-written) + PR body; self-test, not a Verdict score'},
                              'checks': [hc('run_log.pick1_fail', D + 'run_log.txt', 'RESULT pick 1: FAIL to complete.'),
                                         hc('run_log.pick2_pass', D + 'run_log.txt', 'RESULT pick 2: PASS'),
                                         hc('run_log.pick2_step1', D + 'run_log.txt', '  | STEP 1: ALL PASS'),
                                         hc('run_log.pick3_pass', D + 'run_log.txt', "RESULT pick 3: PASS ('12 passed')."),
                                         hc('run_log.no_substitute', D + 'run_log.txt', 'No other paper substituted.')]},
        'pick1_clean_room': {'fields': {'path': P1, 'code_reuse': 'NO_CODE_REUSE', 'fenced_code': False,
                                        'note': 'independent spot check of 40+ char overlap with the repo at 8416cf77 is in the executor report, not in this packet'},
                             'checks': [je('pick1.code_reuse', P1, 'provenance.code_reuse', 'NO_CODE_REUSE'),
                                        hra('pick1.no_fences', P1, '```|~~~')]},
        'other_units_untouched': {'fields': {'paths': FORBIDDEN},
                                  'checks': [{'id': 'D1.prfiles.none_forbidden', 'kind': 'pr_files_none_on_list', 'paths': FORBIDDEN},
                                             {'id': 'D1.tree.receipts_poller_store_unchanged', 'kind': 'blob_unchanged',
                                              'paths': ['audit/receipts.log', R + 'impl/poller/', R + 'impl/backend/store/']}]},
        'no_paper_pdfs': {'fields': {'paper_pdfs_committed': 0, 'pdf_index': D + 'pdf_index.json'},
                          'checks': [{'id': 'D1.prfiles.no_pdf_under_audit', 'kind': 'pr_files_none_on_list', 'paths': ['audit/*.pdf']},
                                     bc('body.pdfs_not_committed', 'The PDFs are not committed.')]},
    },
    'findings': [
        {'text': 'pick 1 (2610.06679v1) CPU experiment did not complete: main.py --model tabfm still reaches TabPFN generative mode, which needs a one-time license acceptance or TABPFN_TOKEN; none was available and the gate was not bypassed; no scores produced',
         'backed_by': [bc('body.pick1_license_gate', 'requires the TabPFN license acceptance'),
                       hc('run_log.pick1_license_gate', D + 'run_log.txt', 'TabPFN requires a one-time license acceptance to download model weights for local inference.'),
                       hc('run_log.pick1_exit143', D + 'run_log.txt', '  | exit=143 seconds=74')]},
        {'text': "pick 1 repo requirements.txt does not list matplotlib, which main.py imports; the builder installed matplotlib 3.11.2 (deviation from the arbiter's builder_note) before attempt 2",
         'backed_by': [bc('body.matplotlib', "but `requirements.txt` doesn't list it. I installed matplotlib 3.11.2, which deviates from the builder_note"),
                       hc('run_log.matplotlib', D + 'run_log.txt', "ModuleNotFoundError: No module named 'matplotlib'")]},
        {'text': 'low extraction recall: 1 to 3 eval targets per paper (1, 3, 1), mostly from prose',
         'backed_by': [bc('body.low_recall', 'Recall is low: 1 to 3 targets per paper, mostly from prose.'),
                       hc('run_log.pick1_targets', D + 'run_log.txt', '"code_reuse": "NO_CODE_REUSE", "eval_targets": 1,'),
                       hc('run_log.pick2_targets', D + 'run_log.txt', '"code_reuse": "ALLOWED_WITH_ATTRIBUTION", "eval_targets": 3,')]},
        {'text': 'extractor v2 fixes were shaped after seeing these 3 PDFs, so 3 of 3 packages with >=1 target is an existence check, not a pass rate',
         'backed_by': [bc('body.shaped', 'v2 was shaped after looking at these 3 PDFs.'),
                       hc('run_log.shaped', D + 'run_log.txt', '3 papers at 100% is an existence check only, not a pass rate.')]},
        {'text': 'acceptance run 1 (extractor v1, commit 85fe1014) found 0 eval targets on all 3 real PDFs (and 0 claims for pick 3); kept in run_log_run1.jsonl',
         'backed_by': [hc('run1.pick1_zero', D + 'run_log_run1.jsonl', '"code_reuse": "NO_CODE_REUSE", "eval_targets": 0,'),
                       hc('run1.pick3_zero', D + 'run_log_run1.jsonl', '"arxiv": "2610.05879v1", "claims": 0,'),
                       bc('body.run1', '**0 eval targets on all 3 real PDFs**')]},
        {'text': 'audit/data/D1/run_acceptance.py (the acceptance runner) was added; it is inside the audit/data/D1/ prefix on the brief list but not among the items the brief names there (3 packages, PDF URLs and sha256s, a run log)',
         'backed_by': [hc('run_acceptance.docstring', D + 'run_acceptance.py', '"""D1 bar-5 runner: builds a HandoffPackage for each pick in D1_ACCEPTANCE.json.'),
                       {'id': 'D1.brief.audit_dir_items', 'kind': 'brief_contains', 'text': '`audit/data/D1/` (the 3 packages, the PDF URLs and sha256s, and a run log; don\'t commit PDFs)'},
                       bc('body.runner', '`run_acceptance.py` is the runner.')]},
        {'text': 'two synthetic fixture PDFs are committed under impl/handoff/tests/fixtures/d1/ (fixture_paper.pdf, words_only.pdf), generated by make_fixtures.py with reportlab invariant=1; no paper PDF is committed',
         'backed_by': [hc('fixtures.writes_pdfs', R + 'impl/handoff/tests/fixtures/d1/make_fixtures.py', 'write_pdf(HERE / "fixture_paper.pdf")'),
                       hc('fixtures.invariant', R + 'impl/handoff/tests/fixtures/d1/make_fixtures.py', 'invariant=1, pageCompression=0')]},
        {'text': 'pick 2 scripts/run_tests.sh (~6 min) was not run; only easagru_stats.py and test_step1_kinematics.py',
         'backed_by': [bc('body.run_tests_not_run', 'I did not run `scripts/run_tests.sh`.')]},
    ],
}
out = canon(U); open(OUT, 'wb').write(out); print(OUT, hashlib.sha256(out).hexdigest(), sorted(U))
