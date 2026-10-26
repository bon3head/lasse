// C1 behavior tests: onboarding/index.js on a stub root, first with a stub API, then against a live api_v2.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount } from '../../src/onboarding/index.js';
import { renderReady } from '../../src/onboarding/render.js';
import { addSeed, initialState } from '../../src/onboarding/model.js';
import {
  buttons, click, finishButton, findButton, jsonResponse, seedDb, startServer, stubRoot, waitFor,
} from './c1_support.test.mjs';

const PAPERS = [1, 2, 3, 4, 5, 6].map((n) => ({
  id: `2401.0000${n}`, title: `Paper ${n}`, authors: ['Ada'], categories: ['cs.LG'], abstract: `Abstract ${n}`,
}));

function fakeApi({ topics = ['cs.LG', 'cs.CL'], papers = PAPERS, status = 200, postStatus = 200 } = {}) {
  const calls = [];
  const fetch = async (url, init = {}) => {
    const path = url.replace(/^http:\/\/api\.test/, '');
    calls.push({ path, method: init.method || 'GET', body: init.body ? JSON.parse(init.body) : undefined });
    if (init.method === 'POST') return jsonResponse(postStatus, { profile: {}, first_feed: {} });
    if (status !== 200) return jsonResponse(status, { error: 'injected' });
    if (path === '/api/v2/topics') return jsonResponse(200, { topics });
    const q = (new URL(url).searchParams.get('q') || '').toLowerCase();
    return jsonResponse(200, { papers: papers.filter((p) => p.title.toLowerCase().includes(q)).slice(0, 20) });
  };
  return { fetch, calls, posts: () => calls.filter((c) => c.method === 'POST') };
}

async function open(api, extra = {}) {
  const root = stubRoot();
  const navigated = [];
  const handle = mount(root, { api2: 'http://api.test', fetch: api.fetch, navigate: (h) => navigated.push(h), debounceMs: 0, ...extra });
  await handle.ready;
  return { root, handle, navigated };
}

function pick(root, n) {
  for (const p of PAPERS.slice(0, n)) click(root, findButton(root.innerHTML, 'toggle-seed', p.id));
}

test('toy: 3 seeds enable Finish and Finish posts the profile then goes to the feed', async () => {
  const api = fakeApi();
  const { root, handle, navigated } = await open(api);
  assert.equal(finishButton(root.innerHTML).disabled, true);
  click(root, findButton(root.innerHTML, 'toggle-topic', 'cs.LG'));
  await handle.search('');
  pick(root, 3);
  assert.equal(finishButton(root.innerHTML).disabled, false);
  click(root, finishButton(root.innerHTML));
  await waitFor(() => navigated.length > 0);
  assert.deepEqual(api.posts().map((c) => c.body), [{ topics: ['cs.LG'], seed_paper_ids: ['2401.00001', '2401.00002', '2401.00003'] }]);
  assert.deepEqual(navigated, ['#/feed']);
});

test('toy: with 0, 1 or 2 seeds Finish is disabled and clicking it posts nothing', async () => {
  const api = fakeApi();
  const { root } = await open(api);
  for (let n = 0; n <= 2; n += 1) {
    if (n > 0) click(root, findButton(root.innerHTML, 'toggle-seed', PAPERS[n - 1].id));
    const finish = finishButton(root.innerHTML);
    assert.equal(finish.disabled, true, `${n} seeds`);
    click(root, finish);
  }
  assert.equal(api.posts().length, 0);
});

test('toy: with 5 seeds Finish stays enabled, more Add buttons lock, and 6 seeds can never enable Finish', async () => {
  const api = fakeApi();
  const { root, handle } = await open(api);
  pick(root, 5);
  assert.equal(finishButton(root.innerHTML).disabled, false);
  const sixth = findButton(root.innerHTML, 'toggle-seed', '2401.00006');
  assert.equal(sixth.disabled, true);
  click(root, sixth);
  assert.equal(handle.getView().state.seeds.length, 5);
  let six = initialState();
  for (const p of PAPERS) six = { ...six, seeds: [...six.seeds, p.id], titles: { ...six.titles, [p.id]: p.title } };
  assert.equal(six.seeds.length, 6);
  const html = renderReady({ state: six, topics: [], results: PAPERS, query: '', submitting: false });
  assert.equal(finishButton(html).disabled, true);
  assert.equal(finishButton(renderReady({ state: addSeed(initialState(), PAPERS[0]), topics: [], results: [], query: '' })).disabled, true);
});

test('removing a seed turns Finish off again', async () => {
  const { root } = await open(fakeApi());
  pick(root, 3);
  assert.equal(finishButton(root.innerHTML).disabled, false);
  click(root, findButton(root.innerHTML, 'remove-seed', '2401.00002'));
  assert.equal(finishButton(root.innerHTML).disabled, true);
});

test('search narrows results and sends the topic filter', async () => {
  const api = fakeApi();
  const { root, handle } = await open(api);
  await handle.search('paper 4');
  assert.match(root.innerHTML, /Paper 4/);
  assert.doesNotMatch(root.innerHTML, /Paper 5/);
  click(root, findButton(root.innerHTML, 'toggle-topic', 'cs.CL'));
  await handle.search('paper 4');
  assert.ok(api.calls.some((c) => c.path.includes('topics=cs.CL')));
  root.dispatch('input', { target: { id: 'c1-search', value: 'paper 2' } });
  await new Promise((r) => setTimeout(r, 15));
  assert.match(root.innerHTML, /Paper 2/);
});

test('titles are escaped', async () => {
  const evil = [{ ...PAPERS[0], title: '<img src=x onerror=alert(1)>' }];
  const { root } = await open(fakeApi({ papers: evil }));
  assert.doesNotMatch(root.innerHTML, /<img/);
  assert.match(root.innerHTML, /&lt;img/);
});

test('empty store shows No papers yet with a Settings link', async () => {
  const { root } = await open(fakeApi({ topics: [], papers: [] }));
  assert.match(root.innerHTML, /No papers yet/);
  assert.match(root.innerHTML, /href="#\/settings"/);
  assert.equal(buttons(root.innerHTML).find((b) => b.id === 'c1-finish'), undefined);
});

test('API 500 shows a message and Retry, and Retry recovers', async () => {
  const broken = fakeApi({ status: 500 });
  let healthy = false;
  const api = { ...broken, fetch: (...args) => (healthy ? fakeApi().fetch(...args) : broken.fetch(...args)) };
  const { root, handle } = await open(api);
  assert.match(root.innerHTML, /role="alert"/);
  assert.match(root.innerHTML, /Could not load onboarding\. The server answered 500\./);
  const retry = findButton(root.innerHTML, 'retry');
  assert.ok(retry);
  healthy = true;
  click(root, retry);
  await handle.ready;
  await new Promise((r) => setTimeout(r, 10));
  assert.match(root.innerHTML, /data-state="ready"/);
});

test('an unreachable server reads as an error, not a blank screen', async () => {
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api.test', fetch: async () => { throw new TypeError('fetch failed'); } });
  await handle.ready;
  assert.match(root.innerHTML, /The server could not be reached\./);
});

test('a failed save keeps the seeds and offers Retry', async () => {
  const api = fakeApi({ postStatus: 500 });
  const { root, handle, navigated } = await open(api);
  pick(root, 3);
  click(root, finishButton(root.innerHTML));
  await new Promise((r) => setTimeout(r, 10));
  assert.match(root.innerHTML, /Could not save your profile\. The server answered 500\./);
  assert.equal(handle.getView().state.seeds.length, 3);
  assert.equal(finishButton(root.innerHTML).disabled, false);
  assert.deepEqual(navigated, []);
});

test('destroy removes the root listeners', async () => {
  const { root, handle } = await open(fakeApi());
  assert.equal(root.listenerCount(), 2);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
});

test('live api_v2: finishing writes a profile that survives a server restart', async () => {
  const db = seedDb();
  let server = await startServer(db);
  try {
    const first = await fetch(`${server.url}/api/v2/profile`);
    assert.equal(first.status, 404);
    const root = stubRoot();
    const navigated = [];
    const handle = mount(root, { api2: server.url, navigate: (h) => navigated.push(h), debounceMs: 0 });
    await handle.ready;
    assert.match(root.innerHTML, /data-state="ready"/);
    await handle.search('graph');
    click(root, findButton(root.innerHTML, 'toggle-seed', '2401.00001'));
    await handle.search('');
    click(root, findButton(root.innerHTML, 'toggle-seed', '2401.00002'));
    click(root, findButton(root.innerHTML, 'toggle-seed', '2401.00003'));
    assert.equal(finishButton(root.innerHTML).disabled, false);
    click(root, finishButton(root.innerHTML));
    await waitFor(() => navigated.length > 0);
    assert.deepEqual(navigated, ['#/feed']);
    const saved = await (await fetch(`${server.url}/api/v2/profile`)).json();
    assert.deepEqual(saved.onboarding.seed_paper_ids, ['2401.00001', '2401.00002', '2401.00003']);
    await server.stop();
    server = await startServer(db);
    const again = await (await fetch(`${server.url}/api/v2/profile`)).json();
    assert.deepEqual(again, saved);
  } finally {
    await server.stop();
  }
});

test('live api_v2: 0 seeds is refused by the server too', async () => {
  const server = await startServer(seedDb());
  try {
    const res = await fetch(`${server.url}/api/v2/profile`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ topics: [], seed_paper_ids: [] }),
    });
    assert.equal(res.status, 400);
  } finally {
    await server.stop();
  }
});
