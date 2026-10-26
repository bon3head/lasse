// C1 router tests: app.js createRouter with the real route modules, a stub root and a stub API.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ROUTES, createRouter, loadFlags, matchRoute } from '../../src/app.js';
import { jsonResponse, stubRoot } from './c1_support.test.mjs';

const TABLE = [
  ['#/onboarding', 'onboarding'],
  ['#/feed', 'feed'],
  ['#/library', 'library'],
  ['#/detail/2401.00001', 'detail'],
  ['#/settings', 'settings'],
  ['#/handoff/2401.00001', 'handoff'],
];

function stubApi({ profile = 200 } = {}) {
  const calls = [];
  const fetch = async (url) => {
    const path = url.replace(/^http:\/\/api\.test/, '').split('?')[0];
    calls.push(path);
    if (path === '/api/v2/profile') return jsonResponse(profile, profile === 200 ? { user_id: 'local' } : { error: 'x' });
    if (path === '/api/v2/topics') return jsonResponse(200, { topics: ['cs.LG'] });
    if (path === '/api/v2/papers/search') return jsonResponse(200, { papers: [{ id: '2401.00001', title: 'P', categories: [] }] });
    if (path.startsWith('/api/v2/papers/')) return jsonResponse(404, { error: 'not found' });
    return jsonResponse(404, {});
  };
  return { fetch, calls };
}

function harness(opts = {}) {
  const root = stubRoot();
  const loc = { hash: opts.hash ?? '' };
  const api = stubApi(opts);
  const router = createRouter({
    rootEl: root, api2: 'http://api.test', fetch: api.fetch,
    getHash: () => loc.hash, setHash: (h) => { loc.hash = h; },
    ...(opts.importModule ? { importModule: opts.importModule } : {}),
  });
  return { root, loc, api, router };
}

const MARKER = /data-screen="[a-z]+"|Coming soon/;

test('route table lists the six routes with the contract module paths', () => {
  assert.deepEqual(ROUTES.map((r) => [r.name, r.module]), [
    ['onboarding', './onboarding/index.js'],
    ['feed', './feed.js'],
    ['library', './library/index.js'],
    ['detail', './detail/index.js'],
    ['settings', './settings/index.js'],
    ['handoff', './handoff/index.js'],
  ]);
});

for (const [hash, name] of TABLE) {
  test(`route ${hash} renders non-blank`, async () => {
    const { root, router } = harness({ hash });
    await router.render();
    assert.ok(root.innerHTML.trim().length > 0, 'root is blank');
    assert.match(root.innerHTML, MARKER);
    if (!/data-screen="/.test(root.innerHTML)) {
      assert.match(root.innerHTML, /Coming soon/);
      assert.match(root.innerHTML, /href="#\/feed"/);
    }
    if (name === 'onboarding') assert.match(root.innerHTML, /data-screen="onboarding"/);
    if (name === 'detail') assert.match(root.innerHTML, /data-screen="detail"/);
    router.destroy();
  });
}

test('matchRoute passes the id for detail and handoff', () => {
  assert.deepEqual(matchRoute('#/detail/hep-th%2F0701001').params, { id: 'hep-th/0701001' });
  assert.equal(matchRoute('#/handoff/2401.00001').route.name, 'handoff');
  assert.equal(matchRoute('#/nowhere'), null);
  assert.equal(matchRoute(''), null);
});

test('no profile redirects every other route to onboarding', async () => {
  for (const [hash] of TABLE.filter(([h]) => h !== '#/onboarding')) {
    const { root, loc, router } = harness({ hash, profile: 404 });
    await router.render();
    assert.equal(loc.hash, '#/onboarding', hash);
    assert.match(root.innerHTML, /data-screen="onboarding"/);
    router.destroy();
  }
});

test('onboarding itself does not need a profile', async () => {
  const { api, router, root } = harness({ hash: '#/onboarding', profile: 404 });
  await router.render();
  assert.ok(!api.calls.includes('/api/v2/profile'));
  assert.match(root.innerHTML, /data-screen="onboarding"/);
  router.destroy();
});

test('empty hash goes to the feed with a profile and to onboarding without', async () => {
  const withProfile = harness({ hash: '' });
  await withProfile.router.render();
  assert.equal(withProfile.loc.hash, '#/feed');
  assert.match(withProfile.root.innerHTML, MARKER);
  const without = harness({ hash: '', profile: 404 });
  await without.router.render();
  assert.equal(without.loc.hash, '#/onboarding');
  withProfile.router.destroy();
  without.router.destroy();
});

test('unknown hash renders a placeholder, never a blank root', async () => {
  const { root, router } = harness({ hash: '#/nowhere' });
  await router.render();
  assert.match(root.innerHTML, /Page not found/);
  assert.match(root.innerHTML, /href="#\/feed"/);
});

test('profile API 500 shows an error with Retry, and Retry recovers', async () => {
  const root = stubRoot();
  let status = 500;
  const loc = { hash: '#/handoff/2401.00001' };
  const router = createRouter({
    rootEl: root, api2: 'http://api.test', getHash: () => loc.hash, setHash: (h) => { loc.hash = h; },
    fetch: async () => jsonResponse(status, { user_id: 'local' }),
    importModule: async () => { throw new Error('not built'); },
  });
  await router.render();
  assert.match(root.innerHTML, /Something went wrong/);
  assert.match(root.innerHTML, /The server answered 500\./);
  status = 200;
  root.dispatch('click', { target: { closest: () => ({ dataset: { routerAction: 'retry' } }) } });
  await new Promise((r) => setTimeout(r, 20));
  assert.match(root.innerHTML, /Coming soon/);
});

test('a network failure on the profile check is an error screen', async () => {
  const root = stubRoot();
  const router = createRouter({
    rootEl: root, api2: 'http://api.test', getHash: () => '#/settings', setHash() {},
    fetch: async () => { throw new TypeError('fetch failed'); },
  });
  await router.render();
  assert.match(root.innerHTML, /The server could not be reached\./);
});

test('modules that are missing, broken or silent still leave something on screen', async () => {
  const cases = {
    'import fails': async () => { throw new Error('no such module'); },
    'no mount export': async () => ({}),
    'mount throws': async () => ({ mount() { throw new Error('boom'); } }),
    'mount renders nothing': async () => ({ mount() { return { ready: Promise.resolve() }; } }),
  };
  for (const [label, importModule] of Object.entries(cases)) {
    const { root, router } = harness({ hash: '#/library', importModule });
    await router.render();
    assert.ok(root.innerHTML.trim().length > 0, label);
    assert.match(root.innerHTML, /href="#\/feed"/, label);
    router.destroy();
  }
});

test('mount receives the contract ctx, and the previous screen is destroyed on navigation', async () => {
  const seen = [];
  const log = [];
  const importModule = async (spec) => ({
    mount(rootEl, ctx) {
      seen.push({ spec, ctx });
      rootEl.innerHTML = `<p>${spec}</p>`;
      return { ready: Promise.resolve(), destroy() { log.push(`destroy ${spec}`); } };
    },
  });
  const { root, loc, router } = harness({ hash: '#/library', importModule });
  await router.render();
  assert.deepEqual(Object.keys(seen[0].ctx).slice(0, 4), ['api2', 'userId', 'navigate', 'flags']);
  assert.equal(seen[0].ctx.api2, 'http://api.test');
  assert.equal(seen[0].ctx.userId, 'local');
  assert.equal(seen[0].ctx.flags.ui_v2, true);
  await seen[0].ctx.navigate('#/settings');
  assert.equal(loc.hash, '#/settings');
  assert.deepEqual(log, ['destroy ./library/index.js']);
  assert.equal(root.innerHTML, '<p>./settings/index.js</p>');
});

test('loadFlags reads ui_v2 and falls back to off on any failure', async () => {
  assert.deepEqual(await loadFlags('http://x', async () => jsonResponse(200, { ui_v2: true, rec_v3: false })), { ui_v2: true, rec_v3: false });
  assert.equal((await loadFlags('http://x', async () => jsonResponse(500, {}))).ui_v2, false);
  assert.equal((await loadFlags('http://x', async () => { throw new TypeError('down'); })).ui_v2, false);
  assert.equal((await loadFlags('http://x', async () => jsonResponse(200, null))).ui_v2, false);
});
