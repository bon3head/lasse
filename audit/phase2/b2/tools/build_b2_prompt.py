#!/usr/bin/env python3
"""Build the B2 launch prompt from the gate-passed B1 prompt header (50f988dd, GATE-PASS receipts line 268),
spec/briefs/B2.md and the three RULINGS files fetched from bon3head/lasse main 2c451d4e (git-blob verified
against main's tree), quoting ruling items verbatim. Deterministic: no clock, no network."""
import hashlib, json, os, re
SRC = os.environ.get('B2_INPUTS', '/workspace/v2-b2-src2'); OUT = '/workspace/v2-b2'
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
rd = lambda f: open(os.path.join(SRC, f), 'rb').read()
MAIN = '2c451d4ee96812316f65d5819ec4fa29b63a82b1'
tree = json.loads(rd('tree.json')); assert tree['sha'] == MAIN and not tree.get('truncated')
tm = {e['path']: e['sha'] for e in tree['tree'] if e['type'] == 'blob'}

tpl = open('/workspace/v2-wave2/B1_LAUNCH_PROMPT.md', 'rb').read()
assert sha(tpl).startswith('50f988dd')
hdr = tpl.decode().split('\n## Binding rulings\n', 1)[0]
KEEP = "Paths that start with `impl/` are relative to `mvp/meta-ai-v0/`. Paths that start with `audit/` are relative to the repo root."
assert KEEP in hdr

brief = rd('B2.md'); assert blob(brief) == tm['spec/briefs/B2.md']
bh = sha(brief); bt = brief.decode()
budget = int(re.search(r'\*\*Budget:\*\* (\d+) agent-min', bt).group(1)); assert budget == 90
tier = re.search(r'\*\*Tier:\*\* (.+)', bt).group(1); assert tier.startswith('A ')
assert re.search(r'\*\*Depends on:\*\* B1, A1\.', bt)
FILES_LINE = re.search(r'\*\*Files \(write only these\):\*\* (.+)', bt).group(1)

RFILES = [('audit/phase1/U0_GATE_RULINGS.md', '30000a3b'), ('audit/phase1/U0_GATE_RULINGS_2.md', 'af71deb6'),
          ('audit/phase1/U0_GATE_RULINGS_3.md', '3960ac3f')]
# Items whose text names B2 or an interface B2 calls (B1 cache/pool, A1 Store/set_meta/get_meta/SwipeEvent,
# rho_hat), plus RULINGS_3 item 3, the launch-gate rule that binds every prompt. Checked by TERMS below.
QUOTE = {0: [2, 3, 4], 1: [1, 2], 2: [1, 2, 3]}
TERMS = re.compile(r'\bB2\b|\bB1\b|\bA1\b|Store|set_meta|get_meta|rho_hat|SwipeEvent|swipe_event|427d8373|launch prompt')

def items(text):
    out, cur = {}, None
    for ln in text.split('\n'):
        m = re.match(r'^(\d+)\. ', ln)
        if m: cur = int(m.group(1)); out[cur] = [ln]
        elif cur is not None and ln.startswith('   - '): out[cur].append(ln)
        elif cur is not None and ln.strip() == '': cur = None
        elif cur is not None: raise SystemExit('unexpected line in item: %r' % ln)
    return {k: '\n'.join(v) for k, v in out.items()}

rul = []
for i, (p, pre) in enumerate(RFILES):
    b = rd(os.path.basename(p)); assert blob(b) == tm[p], p
    h = sha(b); assert h.startswith(pre), (p, h)
    its = items(b.decode())
    hit = sorted(n for n, t in its.items() if TERMS.search(t))
    assert hit == QUOTE[i], (p, hit, QUOTE[i])   # grep and the quote list must agree
    rul.append((p, h, its, b.decode()))

H = {k: tm[k] for k in ('mvp/meta-ai-v0/impl/recommender/embeddings.py', 'mvp/meta-ai-v0/impl/recommender/tests/test_embeddings.py',
                        'mvp/meta-ai-v0/impl/recommender/requirements-v2.txt', 'audit/data/B1/index.json',
                        'audit/data/B1/vectors.f32', 'audit/data/B1/pool.json', 'mvp/meta-ai-v0/pyproject.toml')}
emb = rd('embeddings.py'); assert blob(emb) == H['mvp/meta-ai-v0/impl/recommender/embeddings.py']
el = emb.decode().split('\n')
assert el[203].strip().startswith('assert index["active_adapters"]')          # line 204
assert 'revision' not in emb.decode()                                          # B1 pins no revision on main
pp = rd('pyproject.toml'); assert blob(pp) == H['mvp/meta-ai-v0/pyproject.toml'] and b'markers' not in pp
rq = rd('requirements-v2.txt'); assert blob(rq) == H['mvp/meta-ai-v0/impl/recommender/requirements-v2.txt'] and b'jsonschema' not in rq
REV = {k: rd(f).decode().strip() for k, f in (('base', 'hf_ref_specter2_base_main'), ('weights', 'hf_ref_specter2_base_pr10'),
                                                ('adapter', 'hf_ref_specter2_main'))}
assert REV['base'].startswith('3447645e') and REV['weights'].startswith('0044d716') and REV['adapter'].startswith('20815596')
assert all(re.fullmatch(r'[0-9a-f]{40}', v) for v in REV.values())
VEC = '7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42'

h = hdr
h = h.replace('# Lassë V2 unit B1 launch prompt', '# Lassë V2 unit B2 launch prompt')
h = h.replace('Start from main at 17a25fc6.', 'Start from main at 2c451d4e (2c451d4ee96812316f65d5819ec4fa29b63a82b1).')
h = h.replace('`cursor/v2-b1-embedding-cache`', '`cursor/v2-b2-rec-v3-ranker`')
h = h.replace('(spec/briefs/B1.md, sha256 78a9b8cda821bbe68da97915243a0b2c1b7b6383bc14f536c4c7b796aabf3645,',
              '(spec/briefs/B2.md, sha256 %s,' % bh)
h = h.replace('you are 4 of 5; 4 running (A2a, A2b, B1 in parallel plus the U5 redo).', 'you are slot 2 of 5; the A2b redo holds slot 1.')
h = h.replace("or touch any file outside the brief's list.",
              "or touch any file outside the brief's list and the B1 carry-forward allowance below. No branch ever writes `audit/receipts.log`; only main does.")
h = h.replace('against the 45-minute budget', 'against the %d-minute budget' % budget)
for old in ('B1 launch', '17a25fc6', 'cursor/v2-b1', 'B1.md', '78a9b8cd', '4 of 5', '45-minute'):
    assert old not in h, old
assert KEEP in h
h = h.rstrip('\n') + ('\n\nDependencies: the brief depends on B1 and A1. Both are on main at 2c451d4e: B1 from PR #27 (head 97514858, merge e1f5e021) '
                      'and A1 from PR #26 (head 7d880a29, merge 2e2b0e0c). B2 needs nothing from A2a (merged, PR #28) or A2b. '
                      'The A2b redo runs in parallel: never touch an A2b file (`impl/poller/links.py`, `impl/poller/openalex.py`, '
                      '`impl/poller/enrichment.py`, `impl/poller/tests/test_a2b_links.py`, `impl/poller/fixtures/a2b_*.json`, `audit/data/A2b/`).\n')

sec = ['## Binding rulings', '',
       'These RULINGS files on main bind you. Each item below that names you or an interface you call is quoted verbatim.', '']
for p, fh, _, _ in rul: sec.append('- `%s` sha256 %s' % (p, fh))
sec.append('')
for i, (p, fh, its, _) in enumerate(rul):
    sec += ['### `%s` (%s), items %s' % (p, fh[:8], ', '.join(map(str, QUOTE[i]))), '', '```text']
    for n in QUOTE[i]: sec.append(its[n])
    sec += ['```', '']
sec += ['Your brief\'s Primary gate says rho_hat is "estimated by Verdict from its prior U2b.2 records". RULINGS_2 item 1 above governs that phrase: '
        'Verdict computes rho_hat once, before the seal, from PR #14 commit d71b642 only.', '']

A1_FILES = ("`impl/backend/store/__init__.py`, `impl/backend/store/store.py`, `impl/backend/store/flags.py`, "
            "`impl/backend/migrations/0001_init.sql`, `impl/backend/api_v2.py`, `impl/backend/requirements-v2.txt`, "
            "`impl/backend/tests/test_store_v2.py`, `impl/backend/tests/test_api_v2.py`, `audit/data/A1/`")
CARRY_A1 = ("## Carry-forward from A1 review\n\n"
 "You call the A1 Store (`impl/backend/store`), merged into main from PR #26 at 7d880a29. Verdict's review of A1 left these warnings:\n\n"
 "- Mutation tests caught only 9 of 13 mutants, so A1's own tests do not pin every Store behavior. Don't rely on Store behavior that A1's tests leave unchecked; cover what you depend on in your own tests.\n"
 "- `_load_routes` in `impl/backend/api_v2.py` silently skips any module it can't import, including a module that exists but raises ImportError inside.\n"
 "- A1's files carry unused imports.\n"
 "- Store.set_meta(paper_id, key, value_json: str) takes a string. If you write meta, write canonical_json(v).decode(\"utf-8\") and parse get_meta's result with json.loads; None means unset. Passing an int, a dict or bytes is a defect.\n\n"
 "Don't edit A1's files (" + A1_FILES + ") unless your brief lists them. Your job is to note any of these that block you in your RESULT.\n")

CARRY_B1 = """## Required pre-seal carry-forward from B1 review

You call the B1 cache (`impl.recommender.embeddings.Embeddings`), merged into main from PR #27 (head 97514858). Verdict CONFIRMed B1 with five carry-forwards (receipts line 286). All five are REQUIRED on your branch before the B2 seal. Put them in their own commit, separate from the rec-v3 work. In RESULT, list each item with its commit sha and test output.

B1's files on main at 2c451d4e (git blob): `impl/recommender/embeddings.py` {emb}, `impl/recommender/tests/test_embeddings.py` {tst}, `impl/recommender/requirements-v2.txt` {req}, `audit/data/B1/index.json` {idx}, `audit/data/B1/vectors.f32` {vec}, `audit/data/B1/pool.json` {pool}.

1. Pin model revisions. In `impl/recommender/embeddings.py`, pass a full-sha `revision=` to the base model load and to the adapter load:
   - `AutoTokenizer.from_pretrained("allenai/specter2_base", revision="{base}")` and `AutoAdapterModel.from_pretrained("allenai/specter2_base", revision="{base}")`.
   - `load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True, revision="{adapter}")`.
   - Record both in `audit/data/B1/index.json` as `base_revision` and `adapter_revision`.
   - Weights: at {base8} the base repo holds `pytorch_model.bin`, and B1's review box loaded `model.safetensors` from the Hub's safetensors-conversion ref `refs/pr/10` at `{weights}`. Log the snapshot each file resolves from, and record the weights commit as `base_weights_revision`.
   - Where the shas come from: B1's code on main pins no revision, so these full shas come from the Hugging Face cache refs on the B1 review box. They match Verdict's prefixes 3447645e/0044d716 (base) and 20815596 (adapter). If any of the three revisions doesn't exist on the Hub, STALL. Don't fall back to SciNCL to get around a pin.
   - Re-build the pool cache on CPU at batch 1. `audit/data/B1/vectors.f32` must still hash to sha256 {vecsha}, and every `row_sha256` must be unchanged. If anything differs, STALL and don't commit new vectors.
2. Add `"license": "Apache-2.0"` to `audit/data/B1/index.json`, written through `_index_for` from the encoder meta. That's SPECTER2's license; the SciNCL fallback would be MIT.
3. In `Embeddings._check_index`, replace the bare `assert index["active_adapters"], ...` (embeddings.py line 204 at 2c451d4e) with an explicit `raise CacheError(...)`, so the check holds under `python -O`. Add a test to `test_embeddings.py`: an index that names a SPECTER2 model with empty `active_adapters` raises CacheError. `_check_index` must accept the new index keys.
4. Register the pytest `slow` marker. In `mvp/meta-ai-v0/pyproject.toml`, under `[tool.pytest.ini_options]`, add `markers = ["slow: real-model tests that load SPECTER2 from the Hub"]` and change nothing else in that file. Running `test_embeddings.py` must then show no PytestUnknownMarkWarning.
5. Document the jsonschema test dependency. `impl/recommender/tests` import `impl.backend.store`, which needs `jsonschema`. A1 pins `jsonschema>=4.18` in `impl/backend/requirements-v2.txt`. Add `jsonschema>=4.18` to `impl/recommender/requirements-v2.txt`, with a comment line saying the tests need it through `impl.backend.store`. Don't edit A1's requirements file.

File allowance for these five items only: you may also write `impl/recommender/embeddings.py`, `impl/recommender/tests/test_embeddings.py`, `impl/recommender/requirements-v2.txt`, `audit/data/B1/index.json` and `mvp/meta-ai-v0/pyproject.toml` (the markers line only). That's on top of your brief's own list: {files} `audit/data/B1/vectors.f32` and `audit/data/B1/pool.json` stay byte-identical to main. All B1 tests in `impl/recommender/tests/test_embeddings.py` stay green.

Verdict's B1 review also noted, for your information: `ensure` rewrites the whole cache to keep ids ascending, and `ensure`/`ensure_store` need flag `rec_v3` on while `load`/`vector` don't.
""".format(emb=H['mvp/meta-ai-v0/impl/recommender/embeddings.py'][:8], tst=H['mvp/meta-ai-v0/impl/recommender/tests/test_embeddings.py'][:8],
           req=H['mvp/meta-ai-v0/impl/recommender/requirements-v2.txt'][:8], idx=H['audit/data/B1/index.json'][:8],
           vec=H['audit/data/B1/vectors.f32'][:8], pool=H['audit/data/B1/pool.json'][:8],
           base=REV['base'], base8=REV['base'][:8], weights=REV['weights'], adapter=REV['adapter'], vecsha=VEC, files=FILES_LINE)

SEAL = """## Stop at the B2 seal

Verdict scores your primary gate on a hold-out it seals itself, and your work ends before that. Stop once all of these hold:
- behavior tests 1 to 7 are green;
- `audit/data/B2/self_check.json` is written;
- the five B1 carry-forwards are in.

Then post RESULT with the head sha and STOP, before any sealed run. That gives Verdict time to compute rho_hat once, before the seal, from PR #14 commit d71b642 (RULINGS_2 item 1). Don't run, request or prepare a sealed run. Don't estimate rho_hat, sigma_D or n_eff. Don't open any evaluation output, persona, label or seal file, or any U2b.2 snapshot or output. Use only synthetic fixtures you write. After you STOP, push nothing more to the branch unless Verdict or Lingxi asks.
"""

body = h.rstrip('\n') + '\n\n' + '\n'.join(sec) + '\n' + CARRY_A1 + '\n' + CARRY_B1 + '\n' + SEAL + '\n---\n\n'
out = body.encode() + brief
for i, (p, fh, its, txt) in enumerate(rul):
    for n in QUOTE[i]: assert its[n].encode() in out and its[n] in txt
for must in ('Verdict computes rho_hat once, before the seal.', 'canonical_json({"feed_id": ..., "rank": ...}).decode("utf-8")',
             '`set_meta(paper_id, key, value_json: str)`', 'Parse', KEEP, 'slot 2 of 5', '2c451d4e', 'test_a2b_links.py'):
    assert must.lower() in out.decode().lower(), must
open(os.path.join(OUT, 'B2_LAUNCH_PROMPT.md'), 'wb').write(out)
open(os.path.join(OUT, 'briefs', 'B2.md'), 'wb').write(brief)
for p, fh, _, txt in rul: open(os.path.join(OUT, 'rulings', os.path.basename(p)), 'wb').write(txt.encode())
print('B2', sha(out), 'brief', bh, 'budget', budget, 'tier', tier)
for p, fh, _, _ in rul: print(p, fh, 'items', QUOTE[RFILES.index(next(r for r in RFILES if r[0] == p))])
