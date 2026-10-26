// C5 against a real api_v2 process: settings persist in SQLite, change the next feed, and delete keeps papers.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount } from '../../src/settings/index.js';
import {
  canonicalExport, click, pick, readDb, runLine, seedDb, startServer, stubRoot, tempLasseHome, tick, toggle, typeConfirm, waitFor,
} from './c5_support.test.mjs';

const hoursAgo = (h) => new Date(Date.now() - h * 3600000).toISOString().replace(/\.\d+Z$/, 'Z');

async function live({ lines = null, profile = true } = {}) {
  const db = seedDb({ profile });
  const home = tempLasseHome(lines);
  const server = await startServer(db, home);
  const root = stubRoot();
  const navigated = [];
  const downloads = [];
  const handle = mount(root, {
    api2: server.url, flags: { ui_v2: true }, navigate: (h) => navigated.push(h), download: (name, text) => downloads.push({ name, text }),
  });
  await handle.ready;
  return { db, home, server, root, handle, navigated, downloads };
}

const getJson = async (server, path) => (await fetch(`${server.url}${path}`)).json();
const noteOf = (root) => /data-message="(\w+)"/.exec(root.innerHTML)?.[1];

test('live: every setting persists in SQLite and a fresh Store reads it back', async () => {
  const { db, server, root } = await live();
  try {
    pick(root, 'default_agent', 'codex');
    toggle(root, 'exploration_on', false);
    pick(root, 'feed_size', '5');
    toggle(root, 'source', false, { source: 'github' });
    toggle(root, 'source', true, { source: 'openalex' });
    click(root, 'save');
    await waitFor(() => noteOf(root) === 'ok');
    const stored = readDb(db).profile;
    assert.deepEqual(stored.settings, { default_agent: 'codex', exploration_on: false, feed_size: 5, sources_on: ['arxiv', 'hf', 'openalex', 's2'] });
    assert.equal(stored.settings.exploration_on, false);
    assert.equal(stored.user_id, 'local');
    assert.equal(stored.onboarding.seed_paper_ids.length, 3);
    assert.deepEqual(await getJson(server, '/api/v2/settings'), stored.settings);
  } finally {
    await server.stop();
  }
});

test('live: feed_size takes effect on the first feed after the save, exactly that many', async () => {
  const { server, root } = await live();
  try {
    assert.equal((await getJson(server, '/api/v2/feed')).feed.items.length, 8);
    for (const size of ['3', '13']) {
      pick(root, 'feed_size', size);
      click(root, 'save');
      await waitFor(() => /Saved/.test(root.innerHTML));
      const body = await getJson(server, '/api/v2/feed');
      assert.equal(body.feed.items.length, Number(size));
      assert.equal(body.cards.length, Number(size));
      click(root, 'save');
      await tick(20);
    }
  } finally {
    await server.stop();
  }
});

test('live: sources_on ["hf"] gives only papers with an hf source on the next feed', async () => {
  const { server, root } = await live();
  try {
    pick(root, 'feed_size', '50');
    click(root, 'save');
    await waitFor(() => noteOf(root) === 'ok');
    const all = await getJson(server, '/api/v2/feed');
    assert.ok(all.cards.some((c) => c.paper.sources.hf === null), 'the fixture has non-hf papers');

    for (const source of ['arxiv', 'github']) toggle(root, 'source', false, { source });
    click(root, 'save');
    await waitFor(() => /Saved/.test(root.innerHTML) && !/disabled/.test(root.innerHTML.match(/<button[^>]*data-action="save"[^>]*>/)[0]));
    const hf = await getJson(server, '/api/v2/feed');
    assert.ok(hf.cards.length > 0);
    assert.ok(hf.cards.every((c) => c.paper.sources.hf !== null));
    assert.equal(hf.cards.length, all.cards.filter((c) => c.paper.sources.hf !== null).length);
  } finally {
    await server.stop();
  }
});

test('live: a rejected save changes nothing in the database', async () => {
  const { db, server, root } = await live();
  try {
    const before = readDb(db).profile;
    const res = await fetch(`${server.url}/api/v2/settings`, { method: 'PUT', body: JSON.stringify({ ...before.settings, feed_size: 51 }) });
    assert.equal(res.status, 400);
    assert.deepEqual(readDb(db).profile, before);
    assert.equal(root.innerHTML.includes('data-state="empty"'), true);
  } finally {
    await server.stop();
  }
});

test('live: ingest status reads the temp run log: 72 h old is stale, 1 h old is not', async () => {
  const old = await live({ lines: [runLine('arxiv', hoursAgo(72))] });
  try {
    assert.match(old.root.innerHTML, /data-ingest="stale"/);
    assert.equal((await getJson(old.server, '/api/v2/ingest/status')).stale, true);
  } finally {
    await old.server.stop();
  }
  const recent = await live({ lines: [runLine('arxiv', hoursAgo(72)), runLine('hf', hoursAgo(1), { papers_new: 9 })] });
  try {
    assert.match(recent.root.innerHTML, /data-ingest="fresh"/);
    assert.match(recent.root.innerHTML, /<tr data-source="hf">.*9 new/);
    assert.equal((await getJson(recent.server, '/api/v2/ingest/status')).stale, false);
  } finally {
    await recent.server.stop();
  }
});

test('live: with no run log the screen says "Never run"', async () => {
  const { server, root, home } = await live();
  try {
    assert.match(root.innerHTML, /data-state="empty"/);
    assert.match(root.innerHTML, /Never run/);
    const { existsSync } = await import('node:fs');
    assert.equal(existsSync(home), false);
  } finally {
    await server.stop();
  }
});

test('live: export downloads canonical bytes with the user rows only', async () => {
  const { db, server, root, downloads } = await live();
  try {
    const feed = (await getJson(server, '/api/v2/feed')).feed;
    const top = feed.items[0];
    const post = await fetch(`${server.url}/api/v2/events`, {
      method: 'POST', body: JSON.stringify({ event_id: 'e1', paper_id: top.paper_id, action: 'like', feed_id: feed.feed_id, rank: top.rank }),
    });
    assert.equal(post.status, 200);
    click(root, 'export');
    await waitFor(() => downloads.length === 1);
    const parsed = JSON.parse(downloads[0].text);
    assert.deepEqual(Object.keys(parsed), ['feeds', 'handoff_outcomes', 'profile', 'swipe_events']);
    assert.equal(parsed.swipe_events.length, 1);
    assert.equal(parsed.swipe_events[0].paper_id, top.paper_id);
    assert.deepEqual(parsed.feeds.map((f) => f.feed_id), [feed.feed_id]);
    assert.equal(parsed.profile.user_id, 'local');
    assert.equal(downloads[0].text, canonicalExport(db));
    const direct = await (await fetch(`${server.url}/api/v2/export`, { method: 'POST', body: '{}' })).text();
    assert.equal(direct, downloads[0].text);
  } finally {
    await server.stop();
  }
});

test('live: delete removes the user rows, keeps papers and repos, and goes to onboarding', async () => {
  const { db, server, root, navigated } = await live();
  try {
    const feed = (await getJson(server, '/api/v2/feed')).feed;
    const top = feed.items[0];
    await fetch(`${server.url}/api/v2/events`, {
      method: 'POST', body: JSON.stringify({ event_id: 'e2', paper_id: top.paper_id, action: 'save', feed_id: feed.feed_id, rank: top.rank }),
    });
    const before = readDb(db);
    assert.ok(before.profile && before.swipe_events.length === 1 && before.feeds.length >= 1);

    typeConfirm(root, 'delete');
    click(root, 'delete');
    await tick(100);
    assert.deepEqual(readDb(db), before);
    assert.deepEqual(navigated, []);

    typeConfirm(root, 'DELETE');
    click(root, 'delete');
    await waitFor(() => navigated.length === 1);
    assert.deepEqual(navigated, ['#/onboarding']);
    const after = readDb(db);
    assert.equal(after.profile, null);
    assert.deepEqual(after.swipe_events, []);
    assert.deepEqual(after.feeds, []);
    assert.equal(after.papers, before.papers);
    assert.equal(after.repos, before.repos);
    assert.ok(after.papers > 0 && after.repos > 0);
    assert.equal((await fetch(`${server.url}/api/v2/settings`)).status, 404);
  } finally {
    await server.stop();
  }
});

test('live: the QA fault hooks give the error state with Retry', async () => {
  const db = seedDb();
  const home = tempLasseHome();
  const server = await startServer(db, home, { LASSE_QA: '1' });
  try {
    const root = stubRoot();
    const handle = mount(root, {
      api2: server.url, flags: { ui_v2: true }, navigate() {},
      fetch: (url, init) => fetch(`${url}${String(url).includes('?') ? '&' : '?'}_fault=500`, init),
    });
    await handle.ready;
    assert.match(root.innerHTML, /data-state="error"/);
    assert.match(root.innerHTML, /data-action="retry"/);
  } finally {
    await server.stop();
  }
});
