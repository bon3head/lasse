// C5 behavior tests: settings/index.js mounted on a stub root against a scripted fake API.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount } from '../../src/settings/index.js';
import { ROUTES, createRouter, matchRoute } from '../../src/app.js';
import { exportFilename, parseFeedSize, settingsFromDraft } from '../../src/settings/model.js';
import {
  EMPTY_STATUS, SETTINGS, button, buttons, click, fakeApi, jsonResponse, pick, runLine, stubRoot, tick, toggle, typeConfirm,
} from './c5_support.test.mjs';

const NOW = new Date('2026-03-10T12:00:00Z');
const hoursAgo = (h) => new Date(NOW.getTime() - h * 3600000).toISOString().replace('.000Z', 'Z');

async function mounted(api = fakeApi(), extra = {}) {
  const root = stubRoot();
  const navigated = [];
  const downloads = [];
  const handle = mount(root, {
    api2: 'http://api', userId: 'local', flags: { ui_v2: true }, fetch: api.fetch, now: () => NOW,
    navigate: (hash) => navigated.push(hash), download: (name, text) => downloads.push({ name, text }), ...extra,
  });
  await handle.ready;
  return { root, api, handle, navigated, downloads };
}

const state = (root) => /data-state="([\w-]+)"/.exec(root.innerHTML)?.[1];
const checked = (html, field, extra = '') => new RegExp(`<input type="checkbox" data-field="${field}"${extra}[^>]*\\schecked`).test(html);
const sourceChecked = (html, source) => new RegExp(`data-source="${source}" checked`).test(html) || new RegExp(`data-source="${source}"[^>]*\\schecked`).test(html);

test('mount(rootEl, ctx) is exported and fills the root; the router maps #/settings to it', async () => {
  assert.equal(typeof mount, 'function');
  const route = ROUTES.find((r) => r.name === 'settings');
  assert.equal(route.module, './settings/index.js');
  assert.equal(matchRoute('#/settings').route.name, 'settings');
  const { root } = await mounted();
  assert.match(root.innerHTML, /data-screen="settings"/);
  assert.match(root.innerHTML, /<h1>Settings<\/h1>/);
});

test('the real router mounts the settings screen through its own route table', async () => {
  const api = fakeApi();
  const root = stubRoot();
  let hash = '#/settings';
  const fetchWithProfile = async (url, init) => (/\/api\/v2\/profile$/.test(String(url)) ? jsonResponse(200, { user_id: 'local' }) : api.fetch(url, init));
  const router = createRouter({
    rootEl: root, api2: 'http://api', fetch: fetchWithProfile, getHash: () => hash, setHash: (h) => { hash = h; },
    importModule: () => import('../../src/settings/index.js'),
  });
  const handle = await router.render();
  assert.match(root.innerHTML, /data-screen="settings"/);
  assert.ok(root.listenerCount() > 0);
  handle.destroy();
  assert.equal(root.listenerCount(), 1);
});

test('normal state shows every current setting', async () => {
  const api = fakeApi({ settings: { default_agent: 'codex', exploration_on: false, feed_size: 12, sources_on: ['hf', 'openalex'] } });
  const { root } = await mounted(api);
  const html = root.innerHTML;
  assert.equal(state(root), 'empty');
  assert.match(html, /<option value="codex" selected>/);
  for (const agent of ['cursor', 'claude_code', 'generic']) assert.doesNotMatch(html, new RegExp(`<option value="${agent}" selected>`));
  assert.equal(checked(html, 'exploration_on'), false);
  assert.match(html, /data-field="feed_size" value="12"/);
  assert.deepEqual(['arxiv', 'hf', 'openalex', 's2', 'github'].filter((s) => sourceChecked(html, s)), ['hf', 'openalex']);
  assert.equal((html.match(/<option /g) || []).length, 4);
  assert.equal((html.match(/data-field="source"/g) || []).length, 5);
});

test('exploration on shows the box checked', async () => {
  const { root } = await mounted();
  assert.equal(checked(root.innerHTML, 'exploration_on'), true);
});

test('save sends one PUT with the full settings object and confirms', async () => {
  const { root, api } = await mounted();
  click(root, 'save');
  await tick(5);
  assert.equal(api.puts().length, 1);
  assert.deepEqual(api.puts()[0].body, SETTINGS);
  assert.equal(api.puts()[0].path, '/api/v2/settings');
  assert.match(root.innerHTML, /data-message="ok"/);
  assert.match(root.innerHTML, /Saved\. Your next feed uses these settings\./);
});

for (const [name, apply, expected] of [
  ['default agent', (r) => pick(r, 'default_agent', 'claude_code'), { default_agent: 'claude_code' }],
  ['exploration off', (r) => toggle(r, 'exploration_on', false), { exploration_on: false }],
  ['feed size', (r) => pick(r, 'feed_size', '20'), { feed_size: 20 }],
  ['source off', (r) => toggle(r, 'source', false, { source: 'github' }), { sources_on: ['arxiv', 'hf'] }],
  ['source on', (r) => toggle(r, 'source', true, { source: 's2' }), { sources_on: ['arxiv', 'hf', 's2', 'github'] }],
]) {
  test(`changing ${name} saves exactly that change and the repainted form keeps it`, async () => {
    const { root, api } = await mounted();
    apply(root);
    click(root, 'save');
    await tick(5);
    assert.deepEqual(api.puts()[0].body, { ...SETTINGS, ...expected });
    assert.deepEqual(api.settings, { ...SETTINGS, ...expected });
    click(root, 'save');
    await tick(5);
    assert.deepEqual(api.puts()[1].body, { ...SETTINGS, ...expected });
  });
}

test('all settings can change in one save; sources keep the canonical order', async () => {
  const { root, api } = await mounted();
  pick(root, 'default_agent', 'cursor');
  toggle(root, 'exploration_on', false);
  pick(root, 'feed_size', ' 3 ');
  toggle(root, 'source', true, { source: 'openalex' });
  toggle(root, 'source', false, { source: 'arxiv' });
  click(root, 'save');
  await tick(5);
  assert.deepEqual(api.puts()[0].body, { default_agent: 'cursor', exploration_on: false, feed_size: 3, sources_on: ['hf', 'openalex', 'github'] });
});

test('turning every source off is allowed and warns that the feed will be empty', async () => {
  const { root, api } = await mounted();
  for (const source of SETTINGS.sources_on) toggle(root, 'source', false, { source });
  click(root, 'save');
  await tick(5);
  assert.deepEqual(api.puts()[0].body.sources_on, []);
  assert.match(root.innerHTML, /No source is on, so the feed will be empty/);
});

test('an invalid feed size sends no request and shows an alert', async () => {
  for (const bad of ['0', '51', '-1', '8.5', 'abc', '', '  ', '1e1', '99999']) {
    const { root, api } = await mounted();
    pick(root, 'feed_size', bad);
    click(root, 'save');
    await tick(5);
    assert.equal(api.puts().length, 0, `feed size ${JSON.stringify(bad)} must not be sent`);
    assert.match(root.innerHTML, /data-message="bad"/);
    assert.match(root.innerHTML, /whole number from 1 to 50/);
    assert.match(root.innerHTML, /role="alert"/);
  }
});

test('feed size bounds 1 and 50 are accepted', async () => {
  for (const [text, n] of [['1', 1], ['50', 50]]) {
    const { root, api } = await mounted();
    pick(root, 'feed_size', text);
    click(root, 'save');
    await tick(5);
    assert.equal(api.puts()[0].body.feed_size, n);
  }
  assert.equal(parseFeedSize('0'), null);
  assert.equal(parseFeedSize('51'), null);
  assert.equal(settingsFromDraft({ default_agent: 'nope', exploration_on: true, feed_size: '8', sources_on: [] }).error, 'Pick a default agent.');
});

test('a 400 from the server shows its message, keeps the draft and allows another save', async () => {
  let fail = true;
  const api = fakeApi({
    overrides: {
      'PUT /api/v2/settings': async (init) => (fail ? jsonResponse(400, { error: '99 is greater than the maximum of 50' }) : jsonResponse(200, JSON.parse(init.body))),
    },
  });
  const { root } = await mounted(api);
  pick(root, 'default_agent', 'codex');
  click(root, 'save');
  await tick(5);
  assert.match(root.innerHTML, /Could not save: 99 is greater than the maximum of 50/);
  assert.match(root.innerHTML, /<option value="codex" selected>/);
  assert.equal(state(root), 'empty');
  fail = false;
  click(root, 'save');
  await tick(5);
  assert.match(root.innerHTML, /data-message="ok"/);
});

test('a network failure on save is reported and nothing else changes', async () => {
  const api = fakeApi({ overrides: { 'PUT /api/v2/settings': async () => { throw new TypeError('offline'); } } });
  const { root } = await mounted(api);
  click(root, 'save');
  await tick(5);
  assert.match(root.innerHTML, /Could not save: the server could not be reached\./);
  assert.ok(button(root.innerHTML, 'save') && !button(root.innerHTML, 'save').disabled);
});

test('a double click on save sends one request and disables the button while it runs', async () => {
  let release;
  const api = fakeApi({ overrides: { 'PUT /api/v2/settings': (init) => new Promise((r) => { release = () => r(jsonResponse(200, JSON.parse(init.body))); }) } });
  const { root } = await mounted(api);
  const html = root.innerHTML;
  click(root, 'save', html);
  click(root, 'save', html);
  await tick(5);
  assert.equal(api.puts().length, 1);
  assert.equal(button(root.innerHTML, 'save').disabled, true);
  release();
  await tick(5);
  assert.equal(button(root.innerHTML, 'save').disabled, false);
});

// --- ingest status ----------------------------------------------------------------------------------

test('empty state: no ingest runs shows "Never run" for the screen and for each source', async () => {
  const { root } = await mounted(fakeApi({ status: EMPTY_STATUS }));
  assert.equal(state(root), 'empty');
  assert.match(root.innerHTML, /data-ingest="never">Never run</);
  assert.equal((root.innerHTML.match(/data-ingest-state="never">Never run</g) || []).length, 5);
  assert.match(root.innerHTML, /data-section="preferences"/);
});

test('normal state shows the last run per source with counts, and a fresh banner when not stale', async () => {
  const status = {
    by_source: {
      arxiv: runLine('arxiv', hoursAgo(2), { papers_new: 7, papers_dup: 3, requests: 5, request_cap: 12 }),
      hf: runLine('hf', hoursAgo(30), { stopped_by_budget: true }),
      openalex: null, s2: null, github: runLine('github', hoursAgo(1), { error: 'HTTP 503 <b>boom</b>' }),
    },
    stale: false,
  };
  const { root } = await mounted(fakeApi({ status }));
  const html = root.innerHTML;
  assert.equal(state(root), 'normal');
  assert.match(html, /data-ingest="fresh"/);
  assert.match(html, /<tr data-source="arxiv">.*7 new, 3 already known; 5 of 12 requests/);
  assert.match(html, /<tr data-source="arxiv">.*2 h ago/);
  assert.match(html, /<tr data-source="hf">.*stopped by its request budget/);
  assert.match(html, /<tr data-source="openalex">.*Never run/);
  assert.match(html, /error: HTTP 503 &lt;b&gt;boom&lt;\/b&gt;/);
  assert.doesNotMatch(html, /<b>boom/);
  assert.doesNotMatch(html, /data-ingest="never"/);
});

test('stale banner shows when the status says stale and some run exists', async () => {
  const status = { by_source: { ...EMPTY_STATUS.by_source, hf: runLine('hf', hoursAgo(72)) }, stale: true };
  const { root } = await mounted(fakeApi({ status }));
  assert.match(root.innerHTML, /data-ingest="stale">Stale: no ingest run has finished in the last 48 hours/);
  assert.match(root.innerHTML, /3 days ago/);
  assert.doesNotMatch(root.innerHTML, /data-ingest="fresh"/);
});

// --- load states -------------------------------------------------------------------------------------

test('error state: a 500 shows the message and a Retry button that reloads', async () => {
  let down = true;
  const api = fakeApi({ overrides: { 'GET /api/v2/settings': async () => (down ? jsonResponse(500, { error: 'injected' }) : jsonResponse(200, SETTINGS)) } });
  const { root, handle } = await mounted(api);
  assert.equal(state(root), 'error');
  assert.match(root.innerHTML, /The server answered 500\./);
  assert.ok(button(root.innerHTML, 'retry'));
  assert.equal(button(root.innerHTML, 'save'), undefined);
  down = false;
  click(root, 'retry');
  await handle.ready;
  await tick(10);
  assert.equal(state(root), 'empty');
  assert.ok(button(root.innerHTML, 'save'));
});

test('error state also covers a failing ingest status and an unreachable server', async () => {
  const a = await mounted(fakeApi({ overrides: { 'GET /api/v2/ingest/status': async () => jsonResponse(500, {}) } }));
  assert.equal(state(a.root), 'error');
  assert.match(a.root.innerHTML, /The server answered 500\./);
  const b = await mounted(fakeApi({ overrides: { 'GET /api/v2/settings': async () => { throw new TypeError('offline'); } } }));
  assert.equal(state(b.root), 'error');
  assert.match(b.root.innerHTML, /The server could not be reached\./);
});

test('a 404 from settings shows the no-profile state with a link to onboarding', async () => {
  const { root } = await mounted(fakeApi({ overrides: { 'GET /api/v2/settings': async () => jsonResponse(404, { error: 'no profile' }) } }));
  assert.equal(state(root), 'no-profile');
  assert.match(root.innerHTML, /href="#\/onboarding"/);
});

test('flags.ui_v2 false shows the disabled notice and makes no request', async () => {
  const api = fakeApi();
  const { root } = await mounted(api, { flags: { ui_v2: false } });
  assert.equal(state(root), 'disabled');
  assert.equal(api.calls.length, 0);
});

test('loading is shown first, then replaced', async () => {
  const api = fakeApi();
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api/', fetch: api.fetch, flags: { ui_v2: true }, now: () => NOW });
  assert.equal(state(root), 'loading');
  await handle.ready;
  assert.notEqual(state(root), 'loading');
  assert.equal(api.calls[0].path, '/api/v2/settings');
});

// --- export and delete -------------------------------------------------------------------------------

test('export downloads the exact bytes the server sent and reports the counts', async () => {
  const text = '{"feeds":[{"feed_id":"a"}],"handoff_outcomes":[],"profile":{"user_id":"local"},"swipe_events":[{"x":1},{"x":2}]}';
  const { root, api, downloads } = await mounted(fakeApi({ exportText: text }));
  click(root, 'export');
  await tick(5);
  assert.equal(api.posts('/api/v2/export').length, 1);
  assert.deepEqual(downloads, [{ name: exportFilename(NOW), text }]);
  assert.equal(downloads[0].name, 'lasse-export-2026-03-10.json');
  assert.match(root.innerHTML, /Exported 2 swipe events, 1 feeds and 0 handoff outcomes\./);
});

test('a failed export downloads nothing and says so', async () => {
  const { root, downloads } = await mounted(fakeApi({ overrides: { 'POST /api/v2/export': async () => jsonResponse(500, {}) } }));
  click(root, 'export');
  await tick(5);
  assert.deepEqual(downloads, []);
  assert.match(root.innerHTML, /Could not export your data\./);
});

test('delete without the exact word sends nothing, whatever was typed', async () => {
  for (const typed of [undefined, '', 'delete', 'Delete', 'DELETE ', ' DELETE', 'DELET', 'yes']) {
    const { root, api, navigated } = await mounted();
    if (typed !== undefined) typeConfirm(root, typed);
    click(root, 'delete');
    await tick(5);
    assert.equal(api.posts('/api/v2/delete').length, 0, `typed ${JSON.stringify(typed)}`);
    assert.deepEqual(navigated, []);
    assert.match(root.innerHTML, /Type DELETE in capital letters to confirm\./);
  }
});

test('delete with the exact word sends {confirm: "DELETE"} once and goes to onboarding', async () => {
  const { root, api, navigated } = await mounted();
  typeConfirm(root, 'DELETE');
  const html = root.innerHTML;
  click(root, 'delete', html);
  click(root, 'delete', html);
  await tick(5);
  assert.equal(api.posts('/api/v2/delete').length, 1);
  assert.deepEqual(api.posts('/api/v2/delete')[0].body, { confirm: 'DELETE' });
  assert.deepEqual(navigated, ['#/onboarding']);
  assert.equal(state(root), 'deleted');
});

test('the typed word survives a repaint, so a save does not lose it', async () => {
  const { root, api } = await mounted();
  typeConfirm(root, 'DELETE');
  click(root, 'save');
  await tick(5);
  assert.match(root.innerHTML, /data-field="confirm" value="DELETE"/);
  click(root, 'delete');
  await tick(5);
  assert.equal(api.posts('/api/v2/delete').length, 1);
});

test('a failed delete says nothing was changed and does not navigate', async () => {
  const { root, navigated } = await mounted(fakeApi({ overrides: { 'POST /api/v2/delete': async () => jsonResponse(500, {}) } }));
  typeConfirm(root, 'DELETE');
  click(root, 'delete');
  await tick(5);
  assert.deepEqual(navigated, []);
  assert.match(root.innerHTML, /Could not delete your data\. Nothing was changed\./);
  assert.equal(state(root), 'empty');
});

// --- lifecycle and safety ----------------------------------------------------------------------------

test('destroy removes every listener and a late response does not repaint', async () => {
  let release;
  const api = fakeApi({ overrides: { 'GET /api/v2/settings': () => new Promise((r) => { release = () => r(jsonResponse(200, SETTINGS)); }) } });
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api', fetch: api.fetch, flags: { ui_v2: true }, now: () => NOW });
  assert.ok(root.listenerCount() > 0);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
  const before = root.innerHTML;
  release();
  await handle.ready;
  assert.equal(root.innerHTML, before);
});

test('rendering uses design-token variables and no color literals of its own', async () => {
  const { root } = await mounted();
  const css = /<style>([\s\S]*?)<\/style>/.exec(root.innerHTML)[1];
  assert.doesNotMatch(css, /#[0-9a-fA-F]{3,8}\b/);
  assert.match(css, /var\(--color-accent\)/);
});

test('controls have accessible names', async () => {
  const { root } = await mounted();
  const html = root.innerHTML;
  assert.match(html, /<label class="field"><span>Default agent<\/span><select/);
  assert.match(html, /<legend>Sources<\/legend>/);
  assert.equal(buttons(html).length >= 3, true);
  assert.match(html, /<th scope="row">arXiv<\/th>/);
});
