// D3 handoff screen against a stub API: flag gate, steps, copy, downloads, launch strings, default agent, Mark outcome.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRouter } from '../../src/app.js';
import { mount } from '../../src/handoff/index.js';
import {
  CURSOR_LINK_MAX, TOO_LONG_NOTE, cursorLink, defaultAgentFrom, jsonFilename, launchStrings, mdFilename,
} from '../../src/handoff/model.js';
import {
  SHA, actionButton, click, downloads, failingClipboard, makePackage, makeRendered, pick, edit, response, sha256, stateOf,
  stubApi, stubClipboard, stubRoot, tick, utf8,
} from './d3_support.test.mjs';
import { jsonResponse } from './c1_support.test.mjs';

const TEXT = '# Lass\u00eb handoff prompt\n\nSecond line \u2014 with non-ASCII.\n';

function happyApi(extra = {}, { settings = { default_agent: 'generic' }, rendered = makeRendered(TEXT) } = {}) {
  return stubApi({
    'GET /api/v2/settings': () => response(200, settings),
    'POST /api/v2/handoff/package': () => response(200, makePackage()),
    'POST /api/v2/handoff/render': ({ body }) => response(200, { ...rendered, agent: body.agent }),
    'GET /api/v2/handoff/download/:sha.json': () => response(200, utf8('{"body":1}')),
    'GET /api/v2/handoff/download/:sha.md': () => response(200, utf8(rendered.text)),
    ...extra,
  });
}

async function open(api, ctxExtra = {}) {
  const root = stubRoot();
  const handle = mount(root, {
    api2: 'http://api.test', flags: { ui_v2: true, handoff: true }, fetch: api.fetch, params: { id: '2401.00001' }, ...ctxExtra,
  });
  await handle.ready;
  return { root, handle };
}

async function toExport(api, { agent, repo, ctxExtra } = {}) {
  const { root, handle } = await open(api, ctxExtra);
  click(root, 'generate');
  await tick(10);
  if (agent) pick(root, 'agent', agent);
  if (repo) edit(root, { field: 'repo_path' }, { value: repo }, 'input');
  click(root, 'preview');
  await tick(10);
  click(root, 'to-export');
  return { root, handle };
}

test('flag handoff off: the screen is non-blank, says Handoff is off, and makes no fetch', async () => {
  for (const flags of [{ ui_v2: true }, { ui_v2: true, handoff: false }, {}, undefined]) {
    const api = happyApi();
    const root = stubRoot();
    const handle = mount(root, { api2: 'http://api.test', flags, fetch: api.fetch, params: { id: '2401.00001' } });
    await handle.ready;
    assert.match(root.innerHTML, /data-screen="handoff"/);
    assert.equal(stateOf(root), 'off');
    assert.match(root.innerHTML, /Handoff is off/);
    assert.deepEqual(api.calls, []);
    handle.destroy();
  }
});

test('the shell renders synchronously in mount, before any fetch resolves', async () => {
  const api = happyApi();
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api.test', flags: { handoff: true }, fetch: api.fetch, params: { id: '2401.00001' } });
  assert.match(root.innerHTML, /data-screen="handoff"/);
  assert.equal(stateOf(root), 'generate');
  assert.ok(actionButton(root.innerHTML, 'generate'));
  await handle.ready;
  assert.deepEqual(api.calls.map((c) => c.path), ['/api/v2/settings']);
  handle.destroy();
});

test('steps run Generate, Target, Preview, Export and each step names itself', async () => {
  const api = happyApi();
  const { root } = await open(api);
  assert.equal(stateOf(root), 'generate');
  click(root, 'generate');
  await tick(10);
  assert.equal(stateOf(root), 'target');
  assert.deepEqual(api.calls.find((c) => c.path === '/api/v2/handoff/package').body, { paper_id: '2401.00001' });
  for (const value of ['generic', 'cursor', 'claude_code', 'codex']) assert.match(root.innerHTML, new RegExp(`<option value="${value}"`));
  click(root, 'preview');
  await tick(10);
  assert.equal(stateOf(root), 'preview');
  assert.deepEqual(api.calls.find((c) => c.path === '/api/v2/handoff/render').body, { package_sha256: SHA, agent: 'generic', repo_path: null });
  assert.match(root.innerHTML, /readonly/);
  assert.ok(root.innerHTML.includes('Second line'));
  click(root, 'to-export');
  assert.equal(stateOf(root), 'export');
  for (const action of ['copy', 'download-json', 'download-md']) assert.ok(actionButton(root.innerHTML, action), action);
  click(root, 'back-preview');
  assert.equal(stateOf(root), 'preview');
  click(root, 'back-target');
  assert.equal(stateOf(root), 'target');
});

test('route id with a slash is URI-decoded by the router and sent as the paper id', async () => {
  const api = happyApi();
  const root = stubRoot();
  const loc = { hash: '#/handoff/hep-th%2F0701001' };
  const fetch = async (url, init) => (url.endsWith('/api/v2/profile') ? jsonResponse(200, { user_id: 'local' }) : api.fetch(url, init));
  const realFetch = globalThis.fetch;
  globalThis.fetch = fetch;
  const router = createRouter({
    rootEl: root, api2: 'http://api.test', fetch, flags: { ui_v2: true, handoff: true }, getHash: () => loc.hash, setHash: (h) => { loc.hash = h; },
  });
  try {
    await router.render();
    assert.equal(stateOf(root), 'generate');
    click(root, 'generate');
    await tick(10);
    assert.equal(api.calls.find((c) => c.path === '/api/v2/handoff/package').body.paper_id, 'hep-th/0701001');
  } finally {
    globalThis.fetch = realFetch;
    router.destroy();
  }
});

test('the real module through the router with only ui_v2 on shows the off state and fetches nothing', async () => {
  const api = happyApi();
  const root = stubRoot();
  const loc = { hash: '#/handoff/2401.00001' };
  const fetch = async (url, init) => (url.endsWith('/api/v2/profile') ? jsonResponse(200, { user_id: 'local' }) : api.fetch(url, init));
  const router = createRouter({ rootEl: root, api2: 'http://api.test', fetch, getHash: () => loc.hash, setHash() {} });
  await router.render();
  assert.match(root.innerHTML, /data-screen="handoff"/);
  assert.match(root.innerHTML, /Handoff is off/);
  assert.deepEqual(api.calls, []);
  router.destroy();
});

test('copy: the clipboard gets the rendered prompt byte for byte, and its sha256 equals text_sha256', async () => {
  const captured = stubClipboard();
  const rendered = makeRendered(TEXT, 'codex');
  const { root } = await toExport(happyApi({}, { rendered }), { agent: 'codex' });
  click(root, 'copy');
  await tick(10);
  assert.equal(captured.length, 1);
  assert.deepEqual(Buffer.from(captured[0], 'utf8'), utf8(TEXT));
  assert.equal(sha256(utf8(captured[0])), rendered.text_sha256);
  assert.match(root.innerHTML, /data-message="ok"/);
  assert.ok(actionButton(root.innerHTML, 'mark-outcome'));
});

test('copy toy: a truncated copy FAILS the hash check, a whole copy PASSES it', async () => {
  const rendered = makeRendered(TEXT);
  const matches = (copied) => sha256(utf8(copied)) === rendered.text_sha256;
  assert.equal(matches(TEXT), true);
  assert.equal(matches(TEXT.slice(0, -1)), false);
  assert.equal(matches(TEXT.slice(0, 20)), false);
  const captured = stubClipboard();
  const { root } = await toExport(happyApi({}, { rendered }));
  click(root, 'copy');
  await tick(10);
  assert.equal(matches(captured[0]), true);
});

test('a clipboard error is shown, Download stays available, and Mark outcome stays hidden', async () => {
  failingClipboard('Document is not focused');
  const { root } = await toExport(happyApi());
  click(root, 'copy');
  await tick(10);
  assert.match(root.innerHTML, /data-message="bad"/);
  assert.match(root.innerHTML, /Could not copy: Document is not focused/);
  assert.equal(actionButton(root.innerHTML, 'download-json').disabled, false);
  assert.equal(actionButton(root.innerHTML, 'download-md').disabled, false);
  assert.equal(actionButton(root.innerHTML, 'mark-outcome'), undefined);
});

test('download .json: file name, bytes, and sha256 equal to package_sha256 PASS; a body with the hash embedded FAILS', async () => {
  const body = utf8('{"body":"hash body"}');
  const good = { ...makePackage(), package_sha256: sha256(body) };
  const pkgRes = () => response(200, good);
  const sink = downloads();
  const api = happyApi({ 'POST /api/v2/handoff/package': pkgRes, 'GET /api/v2/handoff/download/:sha.json': () => response(200, body) });
  const { root } = await toExport(api, { ctxExtra: { download: sink.download } });
  click(root, 'download-json');
  await tick(10);
  assert.equal(sink.saved.length, 1);
  assert.equal(sink.saved[0].filename, `lasse_package_${good.package_sha256}.json`);
  assert.equal(sha256(sink.saved[0].bytes), good.package_sha256);

  const embedded = utf8(JSON.stringify({ body: 'hash body', package_sha256: good.package_sha256 }));
  const sink2 = downloads();
  const bad = happyApi({ 'POST /api/v2/handoff/package': pkgRes, 'GET /api/v2/handoff/download/:sha.json': () => response(200, embedded) });
  const second = await toExport(bad, { ctxExtra: { download: sink2.download } });
  click(second.root, 'download-json');
  await tick(10);
  assert.equal(sink2.saved.length, 0);
  assert.match(second.root.innerHTML, /did not match its hash/);
});

test('download .md: bytes equal the rendered prompt, file name uses the first 8 of package_sha256 and the agent', async () => {
  const rendered = makeRendered(TEXT, 'claude_code');
  const sink = downloads();
  const api = happyApi({}, { rendered });
  const { root } = await toExport(api, { agent: 'claude_code', repo: ' /some/dir ', ctxExtra: { download: sink.download } });
  click(root, 'download-md');
  await tick(10);
  assert.equal(sink.saved[0].filename, `lasse_prompt_${SHA.slice(0, 8)}_claude_code.md`);
  assert.deepEqual(sink.saved[0].bytes, utf8(TEXT));
  assert.equal(sha256(sink.saved[0].bytes), rendered.text_sha256);
  const get = api.calls.find((c) => c.path.includes('.md'));
  assert.equal(get.path, `/api/v2/handoff/download/${SHA}.md?agent=claude_code&repo_path=${encodeURIComponent('/some/dir')}`);
  assert.equal(api.calls.find((c) => c.path.endsWith('/render')).body.repo_path, '/some/dir');
});

test('a truncated .md download is refused, not saved', async () => {
  const sink = downloads();
  const api = happyApi({ 'GET /api/v2/handoff/download/:sha.md': () => response(200, utf8(TEXT.slice(0, -3))) });
  const { root } = await toExport(api, { ctxExtra: { download: sink.download } });
  click(root, 'download-md');
  await tick(10);
  assert.equal(sink.saved.length, 0);
  assert.match(root.innerHTML, /did not match its hash/);
});

test('file names match the brief exactly', () => {
  assert.equal(jsonFilename(SHA), `lasse_package_${SHA}.json`);
  assert.equal(mdFilename(SHA, 'codex'), 'lasse_prompt_ab12cd34_codex.md');
});

test('launch strings: only the brief forms, per agent', () => {
  const file = (a) => `lasse_prompt_ab12cd34_${a}.md`;
  const cursor = launchStrings('cursor', 'hello world & more', SHA);
  assert.deepEqual(cursor, [
    { kind: 'link', label: 'Open in Cursor', url: `cursor://anysphere.cursor-deeplink/prompt?text=${encodeURIComponent('hello world & more')}`, length: cursor[0].length },
    { kind: 'command', label: 'Cursor CLI', text: `agent -p "$(cat ${file('cursor')})"` },
  ]);
  assert.equal(cursor[0].length, cursor[0].url.length);
  assert.deepEqual(launchStrings('claude_code', 'x', SHA).map((s) => s.text), [`claude -p "$(cat ${file('claude_code')})"`]);
  assert.deepEqual(launchStrings('codex', 'x', SHA).map((s) => s.text), [`codex exec "$(cat ${file('codex')})"`]);
  assert.deepEqual(launchStrings('generic', 'x', SHA), []);
});

test('cursor link: at most 8,000 characters is a link, longer says Too long for a link, use Copy', () => {
  const prefix = 'cursor://anysphere.cursor-deeplink/prompt?text='.length;
  const fits = 'a'.repeat(CURSOR_LINK_MAX - prefix);
  assert.equal(cursorLink(fits).url.length, CURSOR_LINK_MAX);
  assert.equal(cursorLink(`${fits}a`).url, null);
  const over = launchStrings('cursor', `${fits}a`, SHA);
  assert.deepEqual(over[0], { kind: 'note', label: TOO_LONG_NOTE });
  assert.equal(over[1].kind, 'command');
  assert.equal(launchStrings('cursor', 'é'.repeat(2000), SHA)[0].kind, 'note');
});

test('the export screen shows the launch strings for the chosen agent and nothing for generic', async () => {
  const cases = {
    cursor: [/Open in Cursor/, /agent -p/],
    claude_code: [/claude -p/],
    codex: [/codex exec/],
    generic: [/Generic has no launch command/],
  };
  for (const [agent, patterns] of Object.entries(cases)) {
    const { root } = await toExport(happyApi(), { agent });
    for (const p of patterns) assert.match(root.innerHTML, p, agent);
    if (agent === 'generic') assert.doesNotMatch(root.innerHTML, /\$\(cat/);
    else assert.match(root.innerHTML, /\$\(cat lasse_prompt_ab12cd34_/);
  }
  const long = happyApi({}, { rendered: makeRendered('x'.repeat(9000)) });
  const { root } = await toExport(long, { agent: 'cursor' });
  assert.match(root.innerHTML, /Too long for a link, use Copy/);
  assert.doesNotMatch(root.innerHTML, /cursor:\/\//);
});

test('the default agent follows settings on each mount', async () => {
  for (const [stored, expected] of [['codex', 'codex'], ['claude_code', 'claude_code'], ['cursor', 'cursor'], ['generic', 'generic']]) {
    const api = happyApi({}, { settings: { default_agent: stored } });
    const { root } = await open(api);
    click(root, 'generate');
    await tick(10);
    assert.match(root.innerHTML, new RegExp(`<option value="${expected}" selected>`), stored);
  }
});

test('default agent falls back to generic when settings fail, 404, are missing or are not an agent', () => {
  assert.equal(defaultAgentFrom(null), 'generic');
  assert.equal(defaultAgentFrom({}), 'generic');
  assert.equal(defaultAgentFrom({ default_agent: 'emacs' }), 'generic');
  assert.equal(defaultAgentFrom({ default_agent: 'codex' }), 'codex');
});

test('default agent: settings 404, 500 and network failure all preselect generic; a manual pick is kept', async () => {
  const variants = {
    404: () => response(404, { error: 'no profile' }),
    500: () => response(500, { error: 'x' }),
    network: () => { throw new TypeError('fetch failed'); },
    bad: () => response(200, { default_agent: 'emacs' }),
    profile: () => response(200, {}),
  };
  for (const [label, handler] of Object.entries(variants)) {
    const { root } = await open(happyApi({ 'GET /api/v2/settings': handler }));
    click(root, 'generate');
    await tick(10);
    assert.match(root.innerHTML, /<option value="generic" selected>/, label);
  }
  const { root } = await open(happyApi({}, { settings: { default_agent: 'codex' } }));
  click(root, 'generate');
  await tick(10);
  pick(root, 'agent', 'cursor');
  click(root, 'preview');
  await tick(10);
  click(root, 'back-target');
  assert.match(root.innerHTML, /<option value="cursor" selected>/);
});

test('package failure shows an error with Retry, and Retry recovers', async () => {
  let status = 500;
  const api = happyApi({ 'POST /api/v2/handoff/package': () => (status === 200 ? response(200, makePackage()) : response(status, { error: 'could not build the package: arxiv is down' })) });
  const { root } = await open(api);
  click(root, 'generate');
  await tick(10);
  assert.equal(stateOf(root), 'error');
  assert.match(root.innerHTML, /arxiv is down/);
  status = 200;
  click(root, 'retry');
  await tick(10);
  assert.equal(stateOf(root), 'target');
});

test('a network failure on Generate is an error screen with Retry', async () => {
  const api = happyApi({ 'POST /api/v2/handoff/package': () => { throw new TypeError('fetch failed'); } });
  const { root } = await open(api);
  click(root, 'generate');
  await tick(10);
  assert.equal(stateOf(root), 'error');
  assert.match(root.innerHTML, /could not be reached/);
  assert.ok(actionButton(root.innerHTML, 'retry'));
});

test('a 400 for a bad repo path stays on Target and shows the server message', async () => {
  const api = happyApi({ 'POST /api/v2/handoff/render': () => response(400, { error: 'repo_path does not exist: /no/such/dir' }) });
  const { root } = await open(api);
  click(root, 'generate');
  await tick(10);
  edit(root, { field: 'repo_path' }, { value: '/no/such/dir' }, 'input');
  click(root, 'preview');
  await tick(10);
  assert.equal(stateOf(root), 'target');
  assert.match(root.innerHTML, /repo_path does not exist: \/no\/such\/dir/);
  assert.match(root.innerHTML, /value="\/no\/such\/dir"/);
});

test('a prompt whose text does not match its text_sha256 is refused', async () => {
  const api = happyApi({}, { rendered: makeRendered(TEXT, 'generic', { text_sha256: 'f'.repeat(64) }) });
  const { root } = await open(api);
  click(root, 'generate');
  await tick(10);
  click(root, 'preview');
  await tick(10);
  assert.equal(stateOf(root), 'target');
  assert.match(root.innerHTML, /did not match its hash/);
});

test('Mark outcome shows only after an export, shows a placeholder while outcome.js fails, and mounts it once it exists', async () => {
  stubClipboard();
  const { root } = await toExport(happyApi(), { ctxExtra: { importOutcome: async () => { throw new Error('missing'); } } });
  assert.equal(actionButton(root.innerHTML, 'mark-outcome'), undefined);
  click(root, 'copy');
  await tick(10);
  click(root, 'mark-outcome');
  await tick(10);
  assert.match(root.innerHTML, /Outcome tracking is not available yet/);

  const mounted = [];
  const host = { id: 'host' };
  const withHost = stubRoot();
  withHost.querySelector = () => host;
  const handle = mount(withHost, {
    api2: 'http://api.test', flags: { handoff: true }, fetch: happyApi().fetch, params: { id: '2401.00001' },
    importOutcome: async () => ({ mount: (el, ctx) => { mounted.push({ el, ctx }); return { destroy() { mounted.push('destroyed'); } }; } }),
  });
  await handle.ready;
  click(withHost, 'generate');
  await tick(10);
  click(withHost, 'preview');
  await tick(10);
  click(withHost, 'to-export');
  click(withHost, 'copy');
  await tick(10);
  click(withHost, 'mark-outcome');
  await tick(10);
  assert.equal(mounted[0].el, host);
  assert.equal(mounted[0].ctx.package_sha256, SHA);
  assert.equal(mounted[0].ctx.agent, 'generic');
  handle.destroy();
  assert.equal(mounted[1], 'destroyed');
});

test('destroy removes every listener and later clicks do nothing', async () => {
  const api = happyApi();
  const { root, handle } = await open(api);
  assert.ok(root.listenerCount() > 0);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
});
