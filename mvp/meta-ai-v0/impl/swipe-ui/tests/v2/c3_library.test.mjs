// C3 library screen tests: view model, rendering, sort, filter, unsave and handoff against a scripted API.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildView, handoffHash, libraryUrl, mount } from '../../src/library/index.js';
import { renderLibrary } from '../../src/library/render.js';
import { ROUTES, createRouter } from '../../src/app.js';
import { actions, click, fakeApi, jsonResponse, paper, stubRoot, titles, type } from './c3_support.test.mjs';

const A = { paper: paper('2401.00001', 'Alpha Attention', { listed: '2026-01-10T00:00:00+00:00' }), saved_at: '2026-02-03T10:00:00+00:00' };
const B = { paper: paper('2401.00002', 'Beta Networks', { listed: '2026-01-12T00:00:00+00:00', authors: ['Grace Hopper'] }), saved_at: '2026-02-01T10:00:00+00:00' };
const C = { paper: paper('2401.00003', 'Gamma <b>Methods</b>', { listed: '2026-01-11T00:00:00+00:00', abstract: 'Photonic lattices' }), saved_at: '2026-02-02T10:00:00+00:00' };

async function open(opts = {}, ctxExtra = {}) {
  const api = fakeApi({ saved: [A, B, C], ...opts });
  const root = stubRoot();
  const navigated = [];
  const handle = mount(root, { api2: 'http://api.test/', fetch: api.fetch, debounceMs: 0, navigate: (h) => navigated.push(h), ...ctxExtra });
  await handle.ready;
  return { api, root, handle, navigated };
}

test('the screen asks for saved_at desc by default and lists papers newest-saved first', async () => {
  const { api, root } = await open();
  assert.deepEqual(api.gets, ['/api/v2/library?sort=saved_at&order=desc']);
  assert.match(root.innerHTML, /data-screen="library" data-state="normal"/);
  assert.deepEqual(titles(root.innerHTML), ['2401.00001', '2401.00003', '2401.00002']);
  assert.match(root.innerHTML, /3 saved/);
});

test('a saved paper appears: title, authors, dates and both actions render', async () => {
  const { root } = await open({ saved: [B] });
  assert.match(root.innerHTML, /Beta Networks/);
  assert.match(root.innerHTML, /Grace Hopper/);
  assert.match(root.innerHTML, /Saved 2026-02-01/);
  assert.match(root.innerHTML, /listed 2026-01-12/);
  assert.equal(actions(root.innerHTML, 'unsave').length, 1);
  assert.equal(actions(root.innerHTML, 'handoff').length, 1);
  assert.match(root.innerHTML, /Generate handoff/);
});

test('an unsave removes the paper from the screen after the library is re-read', async () => {
  const { api, root, handle } = await open();
  click(root, 'unsave', '2401.00003');
  await handle.settled();
  assert.deepEqual(api.posts, [{ path: '/api/v2/library/unsave', body: { paper_id: '2401.00003' } }]);
  assert.deepEqual(titles(root.innerHTML), ['2401.00001', '2401.00002']);
  assert.equal(api.gets.length, 2);
});

test('the toy: unsaving every saved paper leaves the empty state', async () => {
  const { root, handle } = await open({ saved: [A] });
  click(root, 'unsave', '2401.00001');
  await handle.settled();
  assert.match(root.innerHTML, /data-state="empty"/);
  assert.match(root.innerHTML, /Nothing saved yet/);
  assert.match(root.innerHTML, /<a href="#\/feed">Go to feed<\/a>/);
  assert.deepEqual(titles(root.innerHTML), []);
});

test('an empty library shows Nothing saved yet with a Go to feed link', async () => {
  const { root } = await open({ saved: [] });
  assert.match(root.innerHTML, /data-state="empty"/);
  assert.match(root.innerHTML, /Nothing saved yet/);
  assert.match(root.innerHTML, /href="#\/feed"/);
});

test('a double-clicked unsave posts once and disables the button while in flight', async () => {
  const { api, root, handle } = await open();
  const html = root.innerHTML;
  click(root, 'unsave', '2401.00001', html);
  assert.equal(actions(root.innerHTML, 'unsave').find((b) => b.dataset.paperId === '2401.00001').disabled, true);
  click(root, 'unsave', '2401.00001', html);
  await handle.settled();
  assert.equal(api.posts.length, 1);
});

test('a failed unsave keeps the paper and shows a notice; a retry works', async () => {
  const { api, root, handle } = await open({ unsaveFailures: 1 });
  click(root, 'unsave', '2401.00001');
  await handle.settled();
  assert.deepEqual(titles(root.innerHTML), ['2401.00001', '2401.00003', '2401.00002']);
  assert.match(root.innerHTML, /role="alert" data-role="notice">Could not unsave/);
  assert.equal(actions(root.innerHTML, 'unsave').find((b) => b.dataset.paperId === '2401.00001').disabled, false);
  click(root, 'unsave', '2401.00001');
  await handle.settled();
  assert.deepEqual(titles(root.innerHTML), ['2401.00003', '2401.00002']);
  assert.doesNotMatch(root.innerHTML, /data-role="notice"/);
  assert.equal(api.posts.length, 2);
});

test('an unsave the server answers 404 (already unsaved elsewhere) just refreshes the list', async () => {
  const { api, root, handle } = await open({ unsaveStatus: 404 });
  click(root, 'unsave', '2401.00001');
  await handle.settled();
  assert.doesNotMatch(root.innerHTML, /data-role="notice"/);
  assert.equal(api.gets.length, 2);
});

test('the sort and order controls re-query the server with the chosen sort and order', async () => {
  const { api, root, handle } = await open();
  type(root, 'sort', 'listed_at');
  await handle.settled();
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=listed_at&order=desc');
  assert.deepEqual(titles(root.innerHTML), ['2401.00002', '2401.00003', '2401.00001']);
  type(root, 'order', 'asc');
  await handle.settled();
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=listed_at&order=asc');
  assert.deepEqual(titles(root.innerHTML), ['2401.00001', '2401.00003', '2401.00002']);
  type(root, 'sort', 'saved_at');
  await handle.settled();
  assert.deepEqual(titles(root.innerHTML), ['2401.00002', '2401.00003', '2401.00001']);
  assert.match(root.innerHTML, /<option value="saved_at" selected>/);
  assert.match(root.innerHTML, /<option value="asc" selected>/);
});

test('an unknown sort value from the control falls back to the default', async () => {
  const { api, root, handle } = await open();
  type(root, 'sort', 'title');
  await handle.settled();
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=saved_at&order=desc');
});

test('the text filter sends q, keeps its value, and matches title, abstract and author', async () => {
  const { api, root, handle } = await open();
  type(root, 'filter', 'hopper');
  await handle.settled();
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=saved_at&order=desc&q=hopper');
  assert.deepEqual(titles(root.innerHTML), ['2401.00002']);
  assert.match(root.innerHTML, /data-role="filter"[^>]*value="hopper"/);
  type(root, 'filter', 'PHOTONIC');
  await handle.settled();
  assert.deepEqual(titles(root.innerHTML), ['2401.00003']);
  type(root, 'filter', 'alpha');
  await handle.settled();
  assert.deepEqual(titles(root.innerHTML), ['2401.00001']);
});

test('a filter with no matches says so, keeps the controls, and clearing it restores the list', async () => {
  const { root, handle } = await open();
  type(root, 'filter', 'zzz');
  await handle.settled();
  assert.match(root.innerHTML, /data-state="no-match"/);
  assert.match(root.innerHTML, /No saved papers match/);
  assert.doesNotMatch(root.innerHTML, /Nothing saved yet/);
  assert.match(root.innerHTML, /data-role="filter"/);
  type(root, 'filter', '');
  await handle.settled();
  assert.equal(titles(root.innerHTML).length, 3);
});

test('a whitespace-only filter is not sent', async () => {
  const { api, root, handle } = await open();
  type(root, 'filter', '   ');
  await handle.settled();
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=saved_at&order=desc');
});

test('typing is debounced: several keystrokes inside the window make one request', async () => {
  const { api, root, handle } = await open({}, { debounceMs: 30 });
  type(root, 'filter', 'a');
  type(root, 'filter', 'al');
  type(root, 'filter', 'alp');
  assert.equal(api.gets.length, 1);
  await new Promise((r) => setTimeout(r, 80));
  await handle.settled();
  assert.equal(api.gets.length, 2);
  assert.equal(api.gets.at(-1), '/api/v2/library?sort=saved_at&order=desc&q=alp');
});

test('Generate handoff navigates to #/handoff/<paper_id>, URI-encoded', async () => {
  const odd = { paper: paper('cs/0601001 v1', 'Odd Id'), saved_at: '2026-02-04T10:00:00+00:00' };
  const { root, navigated } = await open({ saved: [A, odd] });
  click(root, 'handoff', '2401.00001');
  assert.deepEqual(navigated, ['#/handoff/2401.00001']);
  click(root, 'handoff', 'cs/0601001 v1');
  assert.deepEqual(navigated, ['#/handoff/2401.00001', '#/handoff/cs%2F0601001%20v1']);
  assert.equal(handoffHash('a b'), '#/handoff/a%20b');
});

test('the error state shows the status and Retry reloads', async () => {
  const { api, root, handle } = await open({ libraryStatus: 500 });
  assert.match(root.innerHTML, /data-state="error"/);
  assert.match(root.innerHTML, /The server answered 500\./);
  assert.equal(actions(root.innerHTML, 'retry').length, 1);
  api.state.libraryStatus = 200;
  click(root, 'retry');
  await handle.settled();
  assert.match(root.innerHTML, /data-state="normal"/);
  assert.equal(titles(root.innerHTML).length, 3);
});

test('a network failure and an unreadable response both give the error state', async () => {
  const root = stubRoot();
  const down = mount(root, { api2: 'http://api.test', fetch: async () => { throw new Error('down'); } });
  await down.ready;
  assert.match(root.innerHTML, /data-state="error"/);
  assert.match(root.innerHTML, /could not be reached/);
  const bad = stubRoot();
  const h = mount(bad, { api2: 'http://api.test', fetch: async () => jsonResponse(200, { nope: 1 }) });
  await h.ready;
  assert.match(bad.innerHTML, /data-state="error"/);
  assert.match(bad.innerHTML, /not understood/);
});

test('titles and abstracts are HTML-escaped', async () => {
  const { root } = await open();
  assert.match(root.innerHTML, /Gamma &lt;b&gt;Methods&lt;\/b&gt;/);
  assert.doesNotMatch(root.innerHTML, /<b>Methods/);
});

test('a flag that turns ui_v2 off shows the disabled screen and fetches nothing', async () => {
  const api = fakeApi({ saved: [A] });
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api.test', fetch: api.fetch, flags: { ui_v2: false } });
  await handle.ready;
  assert.match(root.innerHTML, /data-state="disabled"/);
  assert.equal(api.gets.length, 0);
});

test('destroy removes every listener and stops late updates', async () => {
  const { root, handle, api } = await open();
  assert.equal(root.listenerCount(), 3);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
  const before = root.innerHTML;
  await handle.reload();
  assert.equal(root.innerHTML, before);
  assert.ok(api.gets.length >= 1);
});

test('view model: states, URL building and bad input', () => {
  assert.equal(libraryUrl('http://x/', { sort: 'listed_at', order: 'asc', q: ' hi ' }), 'http://x/api/v2/library?sort=listed_at&order=asc&q=hi');
  assert.equal(buildView({ items: [] }, { q: '' }).state, 'empty');
  assert.equal(buildView({ items: [] }, { q: 'x' }).state, 'no-match');
  assert.throws(() => buildView({}, {}));
  assert.throws(() => buildView({ items: [{ saved_at: 'x' }] }, {}));
  const view = buildView({ items: [A] }, {});
  assert.equal(view.items[0].savedAt, '2026-02-03');
  assert.match(renderLibrary(view), /Alpha Attention/);
});

test('router: #/library mounts this screen through app.js with no router change', async () => {
  assert.equal(ROUTES.find((r) => r.name === 'library').module, './library/index.js');
  const api = fakeApi({ saved: [A] });
  const root = stubRoot();
  const loc = { hash: '#/library' };
  const fetch = async (url, init) => (String(url).endsWith('/api/v2/profile') ? jsonResponse(200, { user_id: 'local' }) : api.fetch(url, init));
  const router = createRouter({ rootEl: root, api2: 'http://api.test', fetch, getHash: () => loc.hash, setHash: (h) => { loc.hash = h; } });
  const realFetch = globalThis.fetch;
  globalThis.fetch = fetch;
  try {
    await router.render();
    assert.match(root.innerHTML, /data-screen="library"/);
    assert.deepEqual(titles(root.innerHTML), ['2401.00001']);
    click(root, 'handoff', '2401.00001');
    assert.equal(loc.hash, '#/handoff/2401.00001');
  } finally {
    globalThis.fetch = realFetch;
  }
  router.destroy();
});
