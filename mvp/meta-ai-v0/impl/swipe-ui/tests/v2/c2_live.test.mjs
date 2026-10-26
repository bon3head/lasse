// C2 against a real api_v2 process: the feed screen writes real SwipeEvents.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount, renderCard } from '../../src/feed.js';
import {
  click, readEvents, seedDb, startServer, stubRoot,
} from './c2_support.test.mjs';

async function live(feedSize = 8) {
  const db = seedDb(feedSize);
  const server = await startServer(db);
  const root = stubRoot();
  const navigated = [];
  const handle = mount(root, { api2: server.url, animation: 'instant', navigate: (h) => navigated.push(h) });
  await handle.ready;
  return { db, server, root, handle, navigated };
}

const counts = (db) => readEvents(db).map((e) => `${e.paper_id}:${e.action}`);

test('live: the toy. one like writes one event; a double-fire still writes one', async () => {
  const { db, server, root, handle } = await live();
  try {
    assert.match(root.innerHTML, /data-state="normal"/);
    const first = handle.getDeck().getTopCard();
    const html = root.innerHTML;
    click(root, 'like', html);
    click(root, 'like', html);
    await handle.settled();
    const events = readEvents(db);
    assert.equal(events.length, 1);
    assert.equal(events[0].paper_id, first.id);
    assert.equal(events[0].action, 'like');
    assert.equal(events[0].rank, first.rank);
    assert.equal(events[0].rec_version, 'v1');
    assert.ok(!('event_id' in events[0]));
  } finally {
    await server.stop();
  }
});

test('live: save then undo leaves the paper unsaved; like then undo writes skip', async () => {
  const { db, server, root, handle } = await live();
  try {
    const first = handle.getDeck().getTopCard().id;
    click(root, 'save');
    await handle.settled();
    click(root, 'undo');
    await handle.settled();
    assert.deepEqual(counts(db), [`${first}:save`, `${first}:unsave`]);
    assert.equal(handle.getDeck().getTopCard().id, first);
    click(root, 'like');
    await handle.settled();
    click(root, 'undo');
    await handle.settled();
    assert.deepEqual(counts(db), [`${first}:save`, `${first}:unsave`, `${first}:like`, `${first}:skip`]);
    click(root, 'skip');
    await handle.settled();
    click(root, 'undo');
    await handle.settled();
    assert.equal(readEvents(db).length, 5);
    assert.equal(handle.getDeck().getTopCard().id, first);
  } finally {
    await server.stop();
  }
});

test('live: swipes and keys each write one event, in order', async () => {
  const { db, server, root, handle } = await live();
  try {
    const ids = handle.getDeck().getWindow().map((c) => c.id);
    const deck = handle.getDeck();
    deck.pointerDown(ids[0], 0, 0, 0);
    deck.pointerUp(150, 0, 100);
    await handle.settled();
    deck.pointerDown(ids[1], 0, 0, 0);
    deck.pointerUp(-150, 0, 100);
    await handle.settled();
    root.dispatch('keydown', { key: 'ArrowUp', preventDefault() {}, target: { closest: () => ({}) } });
    await handle.settled();
    assert.deepEqual(counts(db), [`${ids[0]}:like`, `${ids[1]}:dislike`, `${ids[2]}:save`]);
  } finally {
    await server.stop();
  }
});

test('live: a block-repo paper is in the deck and its chip shows', async () => {
  const { server, handle } = await live(20);
  try {
    const cards = handle.getDeck().getWindow();
    const blocked = cards.find((c) => c.paper.id === '2401.00006');
    assert.ok(blocked, 'block repo paper present');
    assert.equal(blocked.repo.license.state, 'block');
    assert.match(renderCard(blocked), /chip block/);
    const allowed = cards.find((c) => c.paper.id === '2401.00004');
    assert.equal(allowed.repo.license.state, 'allow');
  } finally {
    await server.stop();
  }
});

test('live: the same event_id posted twice writes one event and one meta row', async () => {
  const { db, server, handle } = await live();
  try {
    const card = handle.getDeck().getTopCard();
    const feedId = handle.getView().feed.feed_id;
    const body = JSON.stringify({ event_id: 'live-dup-1', paper_id: card.id, action: 'like', feed_id: feedId, rank: card.rank });
    const post = () => fetch(`${server.url}/api/v2/events`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
    const a = await post();
    const b = await post();
    assert.equal(a.status, 200);
    assert.equal(b.status, 200);
    assert.equal((await b.json()).duplicate, true);
    assert.equal(readEvents(db).length, 1);
  } finally {
    await server.stop();
  }
});

test('live: GET /api/v2/feed with a non-integer seed is 400 and an integer seed is 200', async () => {
  const { server } = await live();
  try {
    assert.equal((await fetch(`${server.url}/api/v2/feed?seed=abc`)).status, 400);
    const ok = await fetch(`${server.url}/api/v2/feed?seed=5`);
    assert.equal(ok.status, 200);
    assert.equal((await ok.json()).feed.seed, 0);
  } finally {
    await server.stop();
  }
});

test('live: LASSE_QA 500 gives the error screen with Retry; an emptied store reads as a 404 error, not a blank page', async () => {
  const db = seedDb();
  const server = await startServer(db, { LASSE_QA: '1' });
  try {
    const withFault = (fault) => (url, init) => fetch(`${url}${url.includes('?') ? '&' : '?'}_fault=${fault}`, init);
    const errRoot = stubRoot();
    const err = mount(errRoot, { api2: server.url, fetch: withFault('500') });
    await err.ready;
    assert.match(errRoot.innerHTML, /data-state="error"/);
    assert.match(errRoot.innerHTML, /Retry/);
    const emptyRoot = stubRoot();
    const empty = mount(emptyRoot, { api2: server.url, fetch: withFault('empty') });
    await empty.ready;
    assert.match(emptyRoot.innerHTML, /data-state="error"/);
    assert.match(emptyRoot.innerHTML, /The server answered 404\./);
  } finally {
    await server.stop();
  }
});
