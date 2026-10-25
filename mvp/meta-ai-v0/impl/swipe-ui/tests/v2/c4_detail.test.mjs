// C4 behavior tests: detail/index.js mounted on a stub root, fed by real api_detail payloads.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mount, paperIdFromHash } from '../../src/detail/index.js';
import { renderDetail } from '../../src/detail/render.js';
import { buildView } from '../../src/detail/model.js';

const backendRoot = new URL('../../../..', import.meta.url).pathname;

const PY = `
import hashlib, json, os
os.environ["LASSE_FLAGS"] = "ui_v2"
from impl.backend import api_detail
from impl.backend.store import Store, canonical_json
from impl.license_gate import resolve_state
import re
TS = "2026-01-15T12:00:00+00:00"
def paper(pid, repo_ids, sources=None, title="Detail Fixture Paper"):
    b = {"id": pid, "version": 1, "title": title, "authors": ["Ada Lovelace"], "abstract": "An abstract.",
         "categories": ["cs.LG"], "listed_at": TS,
         "sources": sources or {"arxiv": {"url": "https://arxiv.org/abs/" + pid, "fetched_at": TS}, "hf": None, "openalex": None, "s2": None},
         "repo_ids": repo_ids, "embedding_ref": None}
    b["ingest_sha256"] = hashlib.sha256(canonical_json({k: v for k, v in b.items() if k not in ("ingest_sha256", "embedding_ref")})).hexdigest()
    return b
def repo(rid, spdx):
    return {"id": rid, "url": "https://github.com/" + rid, "spdx": spdx, "license_state": resolve_state(spdx).value,
            "stars": 7, "default_branch": "main", "languages": ["Python"], "fetched_at": TS}
store = Store(":memory:")
out = {}
cases = {"MIT": "MIT", "GPL-3.0": "GPL-3.0", "null": None, "NOASSERTION": "NOASSERTION"}
for i, (name, spdx) in enumerate(cases.items()):
    pid = "2401.0000%d" % (i + 1)
    store.put("repo", repo("org/r%d" % i, spdx))
    store.put("paper", paper(pid, ["org/r%d" % i]))
    out[name] = pid
store.put("paper", paper("2401.00009", []))
out["norepo"] = "2401.00009"
store.put("paper", paper("2401.00010", [], sources={
    "arxiv": {"url": "https://arxiv.org/abs/2401.00010", "fetched_at": TS},
    "hf": {"url": "https://huggingface.co/papers/2401.00010", "fetched_at": "2026-01-16T08:30:00+00:00"},
    "openalex": None,
    "s2": {"url": "https://api.semanticscholar.org/arXiv:2401.00010", "fetched_at": "2026-01-17T09:45:00+00:00"}}))
out["multi"] = "2401.00010"
store.put("paper", paper("2401.00011", [], title="<script>alert(1)</script> & co"))
out["xss"] = "2401.00011"
payloads = {}
for name, pid in out.items():
    m = re.compile(api_detail.ROUTES[0][1]).match("/api/v2/papers/" + pid)
    status, body = api_detail.get_paper_detail({"match": m, "store": store})
    assert status == 200
    payloads[name] = body
print(json.dumps(payloads))
`;

const run = spawnSync('python3', ['-c', PY], { cwd: backendRoot, encoding: 'utf8' });
if (run.status !== 0) throw new Error(`payload generation failed: ${run.stderr}`);
const PAYLOADS = JSON.parse(run.stdout);

function stubRoot() {
  const listeners = [];
  return {
    innerHTML: '',
    addEventListener(type, fn) { listeners.push([type, fn]); },
    removeEventListener(type, fn) {
      const i = listeners.findIndex(([t, f]) => t === type && f === fn);
      if (i >= 0) listeners.splice(i, 1);
    },
    listenerCount: () => listeners.length,
    async click(dataset) {
      const target = { dataset, textContent: '', closest() { return this; } };
      for (const [type, fn] of listeners) if (type === 'click') await fn({ target });
      return target;
    },
  };
}

const ok = (body) => async () => ({ ok: true, status: 200, json: async () => body });
const status = (code) => async () => ({ ok: false, status: code, json: async () => ({}) });

async function mounted(name, extra = {}) {
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://x', userId: 'local', navigate() {}, flags: { ui_v2: true }, paperId: PAYLOADS[name].paper.id, fetch: ok(PAYLOADS[name]), ...extra });
  await handle.ready;
  return { root, handle, html: root.innerHTML };
}

const ACTION = /data-action="(copy-clone|open-files)"/;

test('mount(rootEl, ctx) is exported and fills the root', async () => {
  assert.equal(typeof mount, 'function');
  const { html } = await mounted('MIT');
  assert.ok(html.includes('Detail Fixture Paper'));
  assert.ok(html.includes('An abstract.'));
});

test('badge text follows the license state for MIT, GPL-3.0, null and NOASSERTION', async () => {
  const want = { MIT: 'ALLOWED', 'GPL-3.0': 'RESTRICTED', null: 'UNKNOWN', NOASSERTION: 'UNKNOWN' };
  for (const [name, badge] of Object.entries(want)) {
    const { html } = await mounted(name);
    assert.ok(html.includes(`data-badge="${badge}"`), `${name} shows ${badge}`);
    for (const other of ['ALLOWED', 'RESTRICTED', 'UNKNOWN'].filter((b) => b !== badge)) {
      assert.ok(!html.includes(`data-badge="${other}"`), `${name} must not show ${other}`);
    }
  }
});

test('toy: null spdx shows UNKNOWN and no code action', async () => {
  const { html } = await mounted('null');
  assert.ok(html.includes('data-badge="UNKNOWN"'));
  assert.ok(!html.includes('ALLOWED'));
  assert.ok(!ACTION.test(html));
  assert.ok(!html.includes('Copy clone URL') && !html.includes('Open repo files'));
});

test('code actions render only when the repo allows them', async () => {
  for (const name of ['GPL-3.0', 'null', 'NOASSERTION']) {
    const { html } = await mounted(name);
    assert.ok(!ACTION.test(html), `${name} hides code actions`);
  }
  const { html } = await mounted('MIT');
  assert.ok(html.includes('data-action="copy-clone"'));
  assert.ok(html.includes('data-action="open-files"'));
  assert.ok(html.includes('data-url="https://github.com/org/r0.git"'));
  assert.ok(html.includes('href="https://github.com/org/r0/tree/main"'));
});

test('a mutated payload that lists actions on a block repo is the only way to see them', () => {
  const view = buildView(structuredClone(PAYLOADS.null));
  assert.equal(view.repos[0].showCodeActions, false);
  const bad = structuredClone(PAYLOADS.null);
  bad.repos[0].code_actions = ['copy_code'];
  assert.ok(ACTION.test(renderDetail(buildView(bad))));
});

test('only a flag repo shows the clean-room notice', async () => {
  const flag = (await mounted('GPL-3.0')).html;
  assert.ok(flag.includes('data-clean-room-notice'));
  assert.ok(flag.includes('Clean-room implementation notice'));
  for (const name of ['MIT', 'null', 'NOASSERTION']) {
    assert.ok(!(await mounted(name)).html.includes('data-clean-room-notice'), name);
  }
});

test('a paper with no repo shows "No code linked" and the empty state', async () => {
  const { html } = await mounted('norepo');
  assert.ok(html.includes('No code linked'));
  assert.ok(html.includes('data-state="empty"'));
  assert.ok(!html.includes('data-badge='));
  assert.ok(!(await mounted('MIT')).html.includes('No code linked'));
});

test('provenance rows are exactly the non-null sources with fetched_at', async () => {
  const { html } = await mounted('multi');
  const section = html.split('data-section="provenance"')[1].split('</section>')[0];
  const rows = [...section.matchAll(/<tr><td>(\w+)<\/td><td>([^<]*)<\/td><td>([^<]*)<\/td><\/tr>/g)].map((m) => [m[1], m[3]]);
  assert.deepEqual(rows, [
    ['arxiv', '2026-01-15T12:00:00+00:00'],
    ['hf', '2026-01-16T08:30:00+00:00'],
    ['s2', '2026-01-17T09:45:00+00:00'],
  ]);
  assert.ok(!section.includes('openalex'));
  const single = (await mounted('MIT')).html.split('data-section="provenance"')[1];
  assert.equal([...single.matchAll(/<tr><td>/g)].length, 1);
});

test('Generate handoff links to #/handoff/<paper_id>', async () => {
  const { html } = await mounted('MIT');
  assert.ok(html.includes('data-action="handoff" href="#/handoff/2401.00001"'));
  assert.ok(html.includes('Generate handoff'));
});

test('unknown id renders not-found, not a blank root', async () => {
  const root = stubRoot();
  await mount(root, { api2: 'http://x', paperId: '2499.99999', fetch: status(404) }).ready;
  assert.ok(root.innerHTML.includes('data-state="not-found"'));
  assert.ok(root.innerHTML.includes('2499.99999'));
});

test('a 500 shows the error state with Retry; Retry reloads and recovers', async () => {
  const root = stubRoot();
  let fail = true;
  const calls = [];
  const fetchFn = async (url) => {
    calls.push(url);
    return fail ? status(500)() : ok(PAYLOADS.MIT)();
  };
  const handle = mount(root, { api2: 'http://x/', paperId: '2401.00001', fetch: fetchFn });
  await handle.ready;
  assert.ok(root.innerHTML.includes('data-state="error"'));
  assert.ok(root.innerHTML.includes('data-action="retry"'));
  assert.ok(root.innerHTML.includes('Retry'));
  fail = false;
  await root.click({ action: 'retry' });
  await new Promise((r) => setTimeout(r, 0));
  assert.ok(root.innerHTML.includes('data-state="normal"'));
  assert.deepEqual(calls, ['http://x/api/v2/papers/2401.00001', 'http://x/api/v2/papers/2401.00001']);
});

test('a network failure also shows error with Retry', async () => {
  const root = stubRoot();
  await mount(root, { api2: 'http://x', paperId: '2401.00001', fetch: async () => { throw new Error('down'); } }).ready;
  assert.ok(root.innerHTML.includes('data-state="error"'));
  assert.ok(root.innerHTML.includes('Retry'));
});

test('the paper id comes from the #/detail/<id> hash, including old-style ids', () => {
  assert.equal(paperIdFromHash('#/detail/2401.00001'), '2401.00001');
  assert.equal(paperIdFromHash('#/detail/hep-th/9901001'), 'hep-th/9901001');
  assert.equal(paperIdFromHash('#/detail/hep-th%2F9901001'), 'hep-th/9901001');
  assert.equal(paperIdFromHash('#/feed'), null);
});

test('paper text is HTML-escaped', async () => {
  const { html } = await mounted('xss');
  assert.ok(!html.includes('<script>alert'));
  assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt; &amp; co'));
});

test('with ui_v2 false in ctx.flags the screen stays off and never fetches', async () => {
  const root = stubRoot();
  let fetched = false;
  await mount(root, { flags: { ui_v2: false }, paperId: '2401.00001', fetch: async () => { fetched = true; } }).ready;
  assert.ok(root.innerHTML.includes('data-state="disabled"'));
  assert.equal(fetched, false);
});

test('copy clone URL writes the clone URL to the clipboard', async () => {
  const written = [];
  Object.defineProperty(globalThis, 'navigator', { value: { clipboard: { writeText: async (t) => written.push(t) } }, configurable: true });
  const { root } = await mounted('MIT');
  const button = await root.click({ action: 'copy-clone', url: 'https://github.com/org/r0.git' });
  assert.deepEqual(written, ['https://github.com/org/r0.git']);
  assert.equal(button.textContent, 'Copied');
});

test('destroy removes the click listener', async () => {
  const { root, handle } = await mounted('MIT');
  assert.equal(root.listenerCount(), 1);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
});
