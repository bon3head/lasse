"""Writes audit/tools/handoff_units.json in canonical form (sorted keys, no whitespace, UTF-8, no trailing newline).
v3: model + brief_attested_by per v2 unit, B1 self-reported findings as data, B2 entry (seal-stop unit, allowance)."""
import json, sys
sys.path.insert(0, '/workspace/units-refactor')
from make_units import U as U0
U = json.loads(json.dumps(U0))
for u in ('B1', 'A2a', 'A2b'):
    U[u].update(model='claude-sonnet-5-5', brief_attested_by='launch')
RB = 'mvp/meta-ai-v0/impl/recommender/'
EMB, TST = RB + 'embeddings.py', RB + 'tests/test_embeddings.py'
hc = lambda i, p, t: {'kind': 'head_contains', 'id': i, 'path': p, 'text': t}
bc = lambda i, t: {'kind': 'body_contains', 'id': i, 'text': t}
U['B1']['findings'] = [
 {'text': 'ensure rewrites the cache to keep ascending id order, though the brief says append',
  'extra': {'brief_says': 'embeds misses only, appends them, rewrites the index'},
  'backed_by': [{'kind': 'brief_contains', 'id': 'B1.brief.ensure_appends', 'text': 'embeds misses only, appends them, rewrites the index'},
                bc('B1.body.ascending_order_kept', 'I kept the ascending-order invariant')]},
 {'text': 'ensure/ensure_store are gated on rec_v3, but load/vector are not',
  'backed_by': [hc('B1.embeddings.flag_rec_v3', EMB, 'FLAG = "rec_v3"'), hc('B1.embeddings.require_flag_call', EMB, '_require_flag()'),
                bc('B1.body.load_vector_not_gated', '`load` and `vector` are read-only and not gated')]},
 {'text': "the 'slow' pytest marker is not registered",
  'extra': {'evidence': 'PR body test output shows 1 PytestUnknownMarkWarning'},
  'backed_by': [hc('B1.test.slow_mark', TST, '@pytest.mark.slow'), bc('B1.body.unknown_mark_warning', 'PytestUnknownMarkWarning: Unknown pytest.mark.slow')]},
 {'text': 'the active_adapters assert is skipped only on the SciNCL fallback (malteos/scincl)',
  'backed_by': [hc('B1.embeddings.scincl_fallback', EMB, 'malteos/scincl'),
                bc('B1.body.scincl_skip', 'The `active_adapters` assertion at load is skipped only when `index.model` is `malteos/scincl`')]},
]
# ---------------- B2: seal-stop unit, launched on Opus with a short receipt; carry-forward allowance granted at the gate
IDX, SC, RV3, TR3 = 'audit/data/B1/index.json', 'audit/data/B2/self_check.json', RB + 'rec_v3.py', RB + 'tests/test_rec_v3.py'
REQ, PYP = RB + 'requirements-v2.txt', 'mvp/meta-ai-v0/pyproject.toml'
BWR = '3447645e1def9117997203454fa4495937bfbd83'
VEC = '7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42'
je = lambda i, p, k, v: {'kind': 'head_json_equals', 'id': i, 'path': p, 'key': k, 'value': v}
U['B2'] = dict(
 track='v2', pr=30, head='2d6d7c421480bfac31c5097a3e46c805cdcd32f7', branch='cursor/v2-b2-rec-v3-ranker',
 base='2c451d4ee96812316f65d5819ec4fa29b63a82b1', agent='bc-2970de40-a8ed-5160-a531-d6219ce20daa',
 brief='spec/briefs/B2.md', brief8='d33becc6', prompt8='35fda24e', model='claude-opus-5-5', brief_attested_by='gate',
 n_files=8, adds_dels=[1104, 9], minutes=[15, 90],
 # no "B2 PR #30" alternative: at 5190321a that pattern also matches Verdict's seal-track lines, which stay out of the builder packet
 pick=r'\| unit=B2 \||\| GATE-[A-Z]+ \| B2 \||\| B2 launch package ',
 prompt={'sha256': '35fda24e74cdd0290ee1890b2ec191c1bcfbba4169e492a5e17b20d76666b5cf',
         'git_blob': 'ec37862d83df60b93a03eddad2e71df64e9cc3ea', 'manifest': 'audit/phase2/b2/MANIFEST.sha256'},
 allowance=[{'path': IDX}, {'path': EMB}, {'path': TST}, {'path': REQ}, {'path': PYP, 'constraint': 'markers_only'}],
 allowance_granted_by=['(a) carry-forward allowance in prompt granted', '(b) pyproject markers-only granted'],
 verified={
  'b1_index_revisions': {
   'fields': {'path': IDX, 'keys_added': ['adapter_revision', 'base_revision', 'base_weights_revision', 'license'],
              'base_weights_revision': BWR, 'base_revision': BWR, 'adapter_revision': '2081559630a80fc5851d8f798a05ba81e9468089',
              'license': 'Apache-2.0', 'file_sha256': VEC,
              'base_weights_revision_source': 'self-reported: PR body log says transformers loads pytorch_model.bin from snapshot 3447645e'},
   'checks': [{'kind': 'json_keys_added', 'id': 'B2.index.keys_added', 'path': IDX, 'keys': ['adapter_revision', 'base_revision', 'base_weights_revision', 'license']},
              {'kind': 'json_base_keys_unchanged', 'id': 'B2.index.base_keys_unchanged', 'path': IDX},
              je('B2.index.base_weights_revision', IDX, 'base_weights_revision', BWR), je('B2.index.base_revision', IDX, 'base_revision', BWR),
              je('B2.index.adapter_revision', IDX, 'adapter_revision', '2081559630a80fc5851d8f798a05ba81e9468089'),
              je('B2.index.license', IDX, 'license', 'Apache-2.0'), je('B2.index.file_sha256', IDX, 'file_sha256', VEC),
              bc('B2.body.base_weights_revision', 'So `base_weights_revision = 3447645e'),
              bc('B2.body.pytorch_model_bin', 'transformers loads `pytorch_model.bin` from snapshot `3447645e`')]},
  'b1_data_unchanged': {
   'fields': {'paths': ['audit/data/B1/pool.json', 'audit/data/B1/vectors.f32', 'audit/receipts.log'], 'vectors_sha256': VEC},
   'checks': [{'kind': 'blob_unchanged', 'id': 'B2.tree.b1_data_and_receipts_unchanged', 'paths': ['audit/data/B1/vectors.f32', 'audit/data/B1/pool.json', 'audit/receipts.log']},
              je('B2.index.vectors_sha256', IDX, 'file_sha256', VEC)]},
  'other_units_untouched': {
   'fields': {'not_touched': ['audit/data/A1/', 'audit/data/A2a/', 'audit/data/A2b/', 'mvp/meta-ai-v0/impl/backend/', 'mvp/meta-ai-v0/impl/poller/']},
   'checks': [{'kind': 'pr_files_none_on_list', 'id': 'B2.prfiles.no_other_unit_files',
               'paths': ['audit/data/A1/', 'audit/data/A2a/', 'audit/data/A2b/', 'mvp/meta-ai-v0/impl/backend/', 'mvp/meta-ai-v0/impl/poller/']}]},
  'carry_forward_code': {
   'fields': {'adapter_check': 'load raises CacheError when active_adapters is empty (except the SciNCL fallback); at base this was an assert',
              'requirements': 'jsonschema>=4.18 added'},
   'checks': [hc('B2.embeddings.adapter_check_raises', EMB, 'if index["model"] != SCINCL and not index["active_adapters"]:'),
              hc('B2.embeddings.adapter_cacheerror', EMB, 'raise CacheError("index.active_adapters is empty: SPECTER2 adapter not active")'),
              {'kind': 'base_contains', 'id': 'B2.embeddings.base_assert', 'path': EMB, 'text': 'assert index["active_adapters"], "index.active_adapters is empty: SPECTER2 adapter not active"'},
              {'kind': 'head_regex_absent', 'id': 'B2.embeddings.assert_gone', 'path': EMB, 'text': r'assert index\["active_adapters"\]'},
              hc('B2.embeddings.base_revision_pinned', EMB, 'revision=SPECTER2_BASE_REVISION'),
              {'kind': 'head_regex_absent', 'id': 'B2.test.assertionerror_gone', 'path': TST, 'text': r'pytest\.raises\(AssertionError\)'},
              hc('B2.requirements.jsonschema', REQ, 'jsonschema>=4.18')]},
  'self_check': {
   'fields': {'path': SC, 'unit': 'B2', 'all_behavior_tests_pass': True, 'acceptance_flag_off_by_default': True,
              'cold_first_dislike_on_y': {'before': -0.018092791228613313, 'after': 0.013239540064211278, 'direction': 'raised', 'runs': 1}},
   'checks': [je('B2.self_check.unit', SC, 'unit', 'B2'), je('B2.self_check.all_pass', SC, 'all_behavior_tests_pass', True),
              je('B2.self_check.flag_off', SC, 'acceptance_flag_off_by_default', True),
              je('B2.self_check.dislike_before', SC, 'diagnostics.cold_first_dislike_on_y.before', -0.018092791228613313),
              je('B2.self_check.dislike_after', SC, 'diagnostics.cold_first_dislike_on_y.after', 0.013239540064211278),
              je('B2.self_check.dislike_direction', SC, 'diagnostics.cold_first_dislike_on_y.direction', 'raised')]},
  'no_sealed_run': {
   'fields': {'terms_absent_from_added_lines': r'rho_hat|sigma_D|n_eff|seal|holdout|persona', 'stopped_at': 'B2 seal (hard-stop on launch receipt)'},
   'checks': [{'kind': 'added_lines_complete', 'id': 'B2.prfiles.added_lines_complete'},
              {'kind': 'added_lines_regex_absent', 'id': 'B2.prfiles.no_sealed_terms', 'text': r'rho_hat|sigma_D|n_eff|seal|holdout|persona'},
              {'kind': 'receipt_contains', 'id': 'B2.launch.hard_stop_seal', 'line': 'launch', 'text': 'hard-stop=seal'},
              bc('B2.body.stopped_at_seal', '**STOPPED at the B2 seal.** No sealed run was run, requested, or prepared.')]},
  'launch_handoff': {
   'fields': {'path': 'audit/phase2/b2/B2_handoff.json', 'sha256_prefix': 'f46cf1b0'},
   'checks': [{'kind': 'main_file_sha256', 'id': 'B2.main.launch_handoff_sha', 'path': 'audit/phase2/b2/B2_handoff.json', 'prefix': 'f46cf1b0'},
              {'kind': 'receipt_contains', 'id': 'B2.launch.handoff', 'line': 'launch', 'text': 'handoff=f46cf1b0'}]},
 },
 findings=[
  {'text': 'the topic bonus needs categories=: RecV3(embeddings, seed) without it gives a topic bonus of 0 for every paper',
   'backed_by': [bc('B2.body.categories_needed', '**If you call `RecV3(embeddings, seed)` without it, the topic bonus is 0 for every paper.**'),
                 hc('B2.rec_v3.categories_default_none', RV3, 'self, embeddings: Any, seed: int, categories: Optional[Mapping[str, Iterable[str]]] = None')]},
  {'text': 'fit needs store=: without a store the rec_v3_outcome hook adds no outcome extras (logs a warning, does not raise)',
   'backed_by': [bc('B2.body.store_needed', '`fit(..., store=None)`: the `rec_v3_outcome` hook needs a store.'),
                 hc('B2.rec_v3.no_store_warning', RV3, 'fit() got no store; no outcome extras')]},
  {'text': 'score() works per row: each row is scored on its own, so a score does not depend on the batch',
   'backed_by': [bc('B2.body.score_per_row', '**`score()` does not depend on the batch.** Rows are scored one at a time'),
                 hc('B2.rec_v3.predict_per_row', RV3, 'self._model.predict_proba(row[None, :])[0, col] for row in x')]},
  {'text': 'a cold-start first dislike raises held-aside Y scores; self_check records one fixture run, and the 20 of 20 seeds figure is in the PR body only (no probe in the repo)',
   'extra': {'self_check_runs': 1, 'body_claim': '20 of 20 fixture seeds in a probe'},
   'backed_by': [bc('B2.body.twenty_of_twenty', 'it happened in 20 of 20 fixture seeds in a probe'),
                 {'kind': 'use', 'id': 'B2.self_check.dislike_direction', 'ref': 'B2.self_check.dislike_direction'},
                 hc('B2.test.dislike_single_run', TR3, '    after = fitted([event(pid_of("y", 0), "dislike", 1)]).score(HELD_Y).mean()'),
                 {'kind': 'head_regex_absent', 'id': 'B2.test.no_dislike_probe', 'path': TR3, 'text': r'20 of 20|20/20|dislike.*range\(|range\(.*dislike'},
                 {'kind': 'head_regex_absent', 'id': 'B2.self_check.no_probe_count', 'path': SC, 'text': r'20 of 20|20/20'}]},
  {'text': 'base_weights_revision is 3447645e (pytorch_model.bin, per the PR body log); the revision itself is self-reported',
   'backed_by': [{'kind': 'use', 'id': 'B2.index.base_weights_revision', 'ref': 'B2.index.base_weights_revision'},
                 {'kind': 'use', 'id': 'B2.body.pytorch_model_bin', 'ref': 'B2.body.pytorch_model_bin'}]},
  {'text': 'vectors 7669804a unchanged: vectors.f32 blob equals base and index.file_sha256 is unchanged', 'label': 'checked', 'kind': 'check', 'source': 'git',
   'backed_by': [{'kind': 'use', 'id': 'B2.tree.b1_data_and_receipts_unchanged', 'ref': 'B2.tree.b1_data_and_receipts_unchanged'},
                 {'kind': 'use', 'id': 'B2.index.vectors_sha256', 'ref': 'B2.index.vectors_sha256'},
                 {'kind': 'use', 'id': 'B2.index.base_keys_unchanged', 'ref': 'B2.index.base_keys_unchanged'}]},
  {'text': 'no sealed-run terms in any added line (rho_hat, sigma_D, n_eff, seal, holdout, persona)', 'label': 'checked', 'kind': 'check', 'source': 'git',
   'backed_by': [{'kind': 'use', 'id': 'B2.prfiles.no_sealed_terms', 'ref': 'B2.prfiles.no_sealed_terms'},
                 {'kind': 'use', 'id': 'B2.prfiles.added_lines_complete', 'ref': 'B2.prfiles.added_lines_complete'}]},
 ])
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
if __name__ == '__main__':
    out = sys.argv[1]; open(out, 'wb').write(canon(U)); print(out)
