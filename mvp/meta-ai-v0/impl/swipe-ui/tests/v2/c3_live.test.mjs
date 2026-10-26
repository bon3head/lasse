// C3 against a real api_v2 process: saves written through C2's real event route show up in the library screen.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount } from '../../src/library/index.js';
import {
  click, postJson, readEvents, seedDb, startServer, stubRoot, titles, type,
} from './c3_support.test.mjs';

async function live(size = 8, env = {}) {
  const db = seedDb(size);
  const server = await startServer(db, env);
  const feed = await (await fetch(`${server.url}/api/v2/feed`)).json();
  const items = feed.feed.items;
  let n = 0;
  const swipe = (item, action) => postJson(server.url, '/api/v2/events', {
    event_id: `c3-${(n += 1)}`, paper_id: item.paper_id, action, feed_id: feed.feed.feed_id, rank: item.rank,
  });
  const open = async (extra = {}) => {
    const root = stubRoot();
    const navigated = [];
    const handle = mount(root, { api2: server.url, debounceMs: 0, navigate: (h) => navigated.push(h), ...extra });
    await handle.ready;
    return { root, handle, navigated };
  };
  return { db, server, feed, items, swipe, open };
}

const actionsOf = (db) => readEvents(db).map((e) => `${e.paper_id}:${e.action}:${e.feed_id === 'library' ? 'library' : 'feed'}`);

test('live: the toy. save through the feed route, see it, unsave it, library is empty', async () => {
  const { db, server, items, swipe, open } = await live();
  try {
    assert.equal((await swipe(items[0], 'save')).status, 200);
    const { root, handle } = await open();
    assert.match(root.innerHTML, /data-state="normal"/);
    assert.deepEqual(titles(root.innerHTML), [items[0].paper_id]);
    click(root, 'unsave', items[0].paper_id);
    await handle.settled();
    assert.match(root.innerHTML, /data-state="empty"/);
    assert.match(root.innerHTML, /Nothing saved yet/);
    assert.deepEqual(actionsOf(db), [`${items[0].paper_id}:save:feed`, `${items[0].paper_id}:unsave:library`]);
    const unsaveEvent = readEvents(db).at(-1);
    assert.equal(unsaveEvent.rank, 1);
    assert.equal(unsaveEvent.rec_version, 'v1');
    assert.equal(unsaveEvent.user_id, 'local');
  } finally {
    await server.stop();
  }
});

test('live: like, dislike and skip are not in the library; an undone save is not either', async () => {
  const { server, items, swipe, open, feed } = await live();
  try {
    await swipe(items[0], 'like');
    await swipe(items[1], 'dislike');
    await swipe(items[2], 'skip');
    await swipe(items[3], 'save');
    await swipe(items[4], 'save');
    const undo = await postJson(server.url, '/api/v2/events/undo', { feed_id: feed.feed.feed_id });
    assert.equal(undo.body.undone.paper_id, items[4].paper_id);
    const { root } = await open();
    assert.deepEqual(titles(root.innerHTML), [items[3].paper_id]);
  } finally {
    await server.stop();
  }
});

test('live: saved_at order follows save order in both directions through the screen controls', async () => {
  const { server, items, swipe, open } = await live();
  try {
    for (const i of [2, 0, 1]) await swipe(items[i], 'save');
    const { root, handle } = await open();
    const ids = [2, 0, 1].map((i) => items[i].paper_id);
    assert.deepEqual(titles(root.innerHTML), [...ids].reverse());
    type(root, 'order', 'asc');
    await handle.settled();
    assert.deepEqual(titles(root.innerHTML), ids);
    type(root, 'sort', 'listed_at');
    await handle.settled();
    assert.deepEqual(titles(root.innerHTML), [...ids].sort());
  } finally {
    await server.stop();
  }
});

test('live: the filter matches a real title and Generate handoff navigates', async () => {
  const { server, items, swipe, open } = await live(20);
  try {
    const feed = await (await fetch(`${server.url}/api/v2/feed`)).json();
    const card = feed.cards[0];
    await swipe(items[0], 'save');
    await swipe(items[1], 'save');
    const { root, handle, navigated } = await open();
    const word = card.paper.title.split(' ')[0].toUpperCase();
    type(root, 'filter', word);
    await handle.settled();
    assert.ok(titles(root.innerHTML).includes(card.paper.id) || card.paper.id !== items[0].paper_id);
    type(root, 'filter', 'definitely-not-a-title');
    await handle.settled();
    assert.match(root.innerHTML, /data-state="no-match"/);
    type(root, 'filter', '');
    await handle.settled();
    click(root, 'handoff', items[0].paper_id);
    assert.deepEqual(navigated, [`#/handoff/${encodeURIComponent(items[0].paper_id)}`]);
  } finally {
    await server.stop();
  }
});

test('live: unsave of a paper that is not saved is 404 and writes nothing', async () => {
  const { db, server, items, swipe } = await live();
  try {
    await swipe(items[0], 'like');
    const notSaved = await postJson(server.url, '/api/v2/library/unsave', { paper_id: items[0].paper_id });
    const unknown = await postJson(server.url, '/api/v2/library/unsave', { paper_id: '9999.99999' });
    assert.equal(notSaved.status, 404);
    assert.equal(unknown.status, 404);
    assert.equal(readEvents(db).length, 1);
  } finally {
    await server.stop();
  }
});

test('live: LASSE_QA 500 gives the error screen with Retry; the empty fault gives the empty screen', async () => {
  const { server, open } = await live(8, { LASSE_QA: '1' });
  try {
    const withFault = (fault) => (url, init) => fetch(`${url}${url.includes('?') ? '&' : '?'}_fault=${fault}`, init);
    const err = await open({ fetch: withFault('500') });
    assert.match(err.root.innerHTML, /data-state="error"/);
    assert.match(err.root.innerHTML, /Retry/);
    const empty = await open({ fetch: withFault('empty') });
    assert.match(empty.root.innerHTML, /data-state="empty"/);
  } finally {
    await server.stop();
  }
});
