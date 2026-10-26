// C2 feed screen: feed.js mounted on a stub root with a scripted API.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount, renderCard, renderFeed, EXPLORE_LABEL, EMPTY_TITLE, Feed } from '../../src/feed.js';
import { SwipeDeck } from '../../src/SwipeDeck.js';
import {
  apiCard, button, buttons, click, fakeApi, press, repoCard, stubRoot, tick,
} from './c2_support.test.mjs';

const CARDS = [
  apiCard('2401.00004', { rank: 1, repo: repoCard('org/mit', 'allow', 'Allowed') }),
  apiCard('2401.00005', { rank: 2 }),
  apiCard('2401.00006', { rank: 3, repo: repoCard('org/blocked', 'block', 'Unknown license') }),
];

async function open(opts = {}) {
  const api = fakeApi({ cards: opts.cards || CARDS, ...opts.api });
  const root = stubRoot();
  const navigated = [];
  let n = 0;
  const handle = mount(root, {
    api2: 'http://api', fetch: api.fetch, animation: 'instant', navigate: (h) => navigated.push(h), newId: () => `evt-${++n}`,
  });
  await handle.ready;
  return { api, root, handle, navigated };
}

const topId = (handle) => handle.getDeck()?.getTopCard()?.id;

test('v1 exports survive: Feed and SwipeDeck are still the v1 classes', () => {
  assert.equal(typeof Feed.page, 'function');
  assert.equal(typeof SwipeDeck, 'function');
  assert.equal(typeof mount, 'function');
});

test('mount renders the top card, the five buttons, and Undo starts disabled', async () => {
  const { root, handle } = await open();
  assert.match(root.innerHTML, /data-state="normal"/);
  assert.match(root.innerHTML, /Paper 2401\.00004/);
  assert.deepEqual(buttons(root.innerHTML).map((b) => b.dataset.action), ['undo', 'dislike', 'skip', 'save', 'like']);
  assert.equal(button(root.innerHTML, 'undo').disabled, true);
  assert.equal(topId(handle), '2401.00004');
});

test('the license chip shows, a block repo card is still in the deck, and no-repo says so', async () => {
  const { root, handle } = await open();
  assert.match(renderCard(handle.getDeck().getWindow()[0]), /data-role="license-chip"[^>]*>Allowed</);
  const cards = handle.getDeck().getWindow().map(renderCard);
  assert.match(cards[2], /chip block[^>]*>Unknown license</);
  assert.match(cards[1], /No code linked/);
  assert.equal(handle.getDeck().size(), 3);
  assert.match(root.innerHTML, /org\/mit/);
});

test('explore label: a fixture card with is_explore true shows it; one without does not', () => {
  const withLabel = renderCard({ ...CARDS[0], id: '2401.00004', is_explore: true });
  const without = renderCard({ ...CARDS[0], id: '2401.00004', is_explore: false });
  assert.ok(withLabel.includes(EXPLORE_LABEL));
  assert.equal(EXPLORE_LABEL, 'Exploring outside your usual topics');
  assert.ok(!without.includes('Exploring outside'));
});

test('toy: a like click makes exactly one event POST and the card leaves', async () => {
  const { api, root, handle } = await open();
  click(root, 'like');
  await handle.settled();
  assert.equal(api.events().length, 1);
  assert.deepEqual(api.events()[0].body, { event_id: 'evt-1', paper_id: '2401.00004', action: 'like', feed_id: 'cold-local-fake', rank: 1 });
  assert.equal(topId(handle), '2401.00005');
  assert.equal(button(root.innerHTML, 'undo').disabled, false);
});

test('toy: a double-fire (two like clicks in the same tick) makes ONE event POST, not two', async () => {
  const { api, root, handle } = await open();
  const html = root.innerHTML;
  click(root, 'like', html);
  click(root, 'like', html);
  await handle.settled();
  assert.equal(api.events().length, 1);
  assert.equal(handle.getDeck().size(), 2);
});

test('a double-fire across input types (key then button) is also one POST', async () => {
  const { api, root, handle } = await open();
  press(root, 'ArrowRight');
  click(root, 'save');
  press(root, 'ArrowLeft');
  await handle.settled();
  assert.equal(api.events().length, 1);
  assert.equal(api.events()[0].body.action, 'like');
});

for (const [action, expected] of [['like', 'like'], ['dislike', 'dislike'], ['save', 'save'], ['skip', 'skip']]) {
  test(`${action} button writes one ${expected} event for the top card`, async () => {
    const { api, root, handle } = await open();
    click(root, action);
    await handle.settled();
    assert.equal(api.posts.length, 1);
    assert.equal(api.events()[0].body.action, expected);
    assert.equal(api.events()[0].body.paper_id, '2401.00004');
  });
}

for (const [key, expected] of [['ArrowRight', 'like'], ['ArrowLeft', 'dislike'], ['ArrowUp', 'save'], ['ArrowDown', 'skip']]) {
  test(`key ${key} writes one ${expected} event`, async () => {
    const { api, root, handle } = await open();
    const event = press(root, key);
    await handle.settled();
    assert.equal(event.defaultPrevented, true);
    assert.deepEqual(api.events().map((e) => e.body.action), [expected]);
  });
}

test('keys outside the deck, and other keys, do nothing', async () => {
  const { api, root, handle } = await open();
  press(root, 'ArrowRight', { inDeck: false });
  press(root, 'x');
  await handle.settled();
  assert.equal(api.posts.length, 0);
});

for (const [direction, [dx, dy], expected] of [['right', [150, 0], 'like'], ['left', [-150, 0], 'dislike'], ['up', [0, -150], 'save']]) {
  test(`swiping ${direction} writes one ${expected} event`, async () => {
    const { api, handle } = await open();
    const deck = handle.getDeck();
    assert.equal(deck.pointerDown('2401.00004', 0, 0, 0), true);
    deck.pointerUp(dx, dy, 100);
    await handle.settled();
    assert.deepEqual(api.events().map((e) => e.body.action), [expected]);
  });
}

test('swipe down and a short drag spring back with no POST; a tap opens the detail route', async () => {
  const { api, handle, navigated } = await open();
  const deck = handle.getDeck();
  deck.pointerDown('2401.00004', 0, 0, 0);
  deck.pointerUp(0, 150, 100);
  deck.pointerDown('2401.00004', 0, 0, 0);
  deck.pointerUp(20, 0, 2000);
  assert.equal(api.posts.length, 0);
  deck.pointerDown('2401.00004', 5, 5, 0);
  deck.pointerUp(5, 5, 50);
  assert.deepEqual(navigated, ['#/detail/2401.00004']);
  assert.equal(api.posts.length, 0);
});

test('Enter on the deck opens the detail route with an encoded id and writes nothing', async () => {
  const cards = [apiCard('hep-th/9901001', { rank: 1 })];
  const { api, root, navigated } = await open({ cards });
  press(root, 'Enter');
  assert.deepEqual(navigated, ['#/detail/hep-th%2F9901001']);
  assert.equal(api.posts.length, 0);
});

test('undo after save posts one undo for the feed and puts the card back on top', async () => {
  const { api, root, handle } = await open();
  click(root, 'save');
  await handle.settled();
  assert.equal(topId(handle), '2401.00005');
  click(root, 'undo');
  await handle.settled();
  assert.equal(api.undos().length, 1);
  assert.deepEqual(api.undos()[0].body, { feed_id: 'cold-local-fake' });
  assert.equal(topId(handle), '2401.00004');
  assert.equal(button(root.innerHTML, 'undo').disabled, true);
  assert.match(root.innerHTML, /Paper 1 of 3/);
});

test('undo with nothing to undo posts nothing, and a double-fired undo posts once', async () => {
  const { api, root, handle } = await open();
  assert.equal(handle.undo(), false);
  press(root, 'u');
  assert.equal(api.posts.length, 0);
  click(root, 'like');
  await handle.settled();
  click(root, 'like');
  await handle.settled();
  const html = root.innerHTML;
  click(root, 'undo', html);
  click(root, 'undo', html);
  await handle.settled();
  assert.equal(api.undos().length, 1);
  assert.equal(topId(handle), '2401.00005');
});

test('undo walks back through several actions in reverse order', async () => {
  const { api, root, handle } = await open();
  for (const a of ['like', 'save', 'skip']) { click(root, a); await handle.settled(); }
  assert.equal(handle.getDeck().size(), 0);
  assert.match(root.innerHTML, /data-state="empty"/);
  const seen = [];
  for (let i = 0; i < 3; i += 1) { click(root, 'undo'); await handle.settled(); seen.push(topId(handle)); }
  assert.deepEqual(seen, ['2401.00006', '2401.00005', '2401.00004']);
  assert.equal(api.undos().length, 3);
  assert.match(root.innerHTML, /data-state="normal"/);
});

test('an undone card can be acted on again and writes a fresh event', async () => {
  const { api, root, handle } = await open();
  click(root, 'like');
  await handle.settled();
  click(root, 'undo');
  await handle.settled();
  click(root, 'save');
  await handle.settled();
  assert.deepEqual(api.events().map((e) => `${e.body.paper_id}:${e.body.action}`), ['2401.00004:like', '2401.00004:save']);
  assert.notEqual(api.events()[0].body.event_id, api.events()[1].body.event_id);
});

test('a failed event POST puts the card back and the retry reuses the same event_id', async () => {
  const { api, root, handle } = await open({ api: { failEvents: 1 } });
  click(root, 'like');
  await handle.settled();
  assert.equal(topId(handle), '2401.00004');
  assert.match(root.innerHTML, /Could not save that action\. The server answered 500\./);
  assert.equal(button(root.innerHTML, 'undo').disabled, true);
  click(root, 'like');
  await handle.settled();
  assert.equal(api.events().length, 2);
  assert.equal(api.events()[0].body.event_id, api.events()[1].body.event_id);
  assert.equal(topId(handle), '2401.00005');
  assert.doesNotMatch(root.innerHTML, /Could not save/);
});

test('a failed undo keeps the card gone and says so', async () => {
  const { root, handle } = await open({ api: { failUndo: 1 } });
  click(root, 'like');
  await handle.settled();
  click(root, 'undo');
  await handle.settled();
  assert.match(root.innerHTML, /Could not undo\. The server answered 500\./);
  assert.equal(topId(handle), '2401.00005');
  click(root, 'undo');
  await handle.settled();
  assert.equal(topId(handle), '2401.00004');
});

test('empty feed: "No more papers right now" with Refresh and Settings, and they work', async () => {
  const { api, root, handle, navigated } = await open({ cards: [] });
  assert.match(root.innerHTML, /data-state="empty"/);
  assert.ok(root.innerHTML.includes(EMPTY_TITLE));
  assert.ok(button(root.innerHTML, 'refresh') && button(root.innerHTML, 'settings'));
  assert.equal(button(root.innerHTML, 'undo'), undefined);
  click(root, 'settings');
  assert.deepEqual(navigated, ['#/settings']);
  click(root, 'refresh');
  await handle.ready;
  await tick(5);
  assert.equal(api.gets.length, 2);
});

test('error (500): message plus Retry, and Retry reloads the feed', async () => {
  const api = fakeApi({ cards: CARDS, feedStatus: 500 });
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api', fetch: api.fetch, animation: 'instant' });
  await handle.ready;
  assert.match(root.innerHTML, /data-state="error"/);
  assert.match(root.innerHTML, /The server answered 500\./);
  assert.equal(api.gets.length, 1);
  api.feedStatus = 200;
  click(root, 'retry');
  await tick(5);
  assert.equal(api.gets.length, 2);
  assert.match(root.innerHTML, /data-state="normal"/);
});

test('an unreachable server reads as an error, not a blank screen', async () => {
  const root = stubRoot();
  const handle = mount(root, { api2: 'http://api', fetch: async () => { throw new Error('boom'); } });
  await handle.ready;
  assert.match(root.innerHTML, /data-state="error"/);
  assert.match(root.innerHTML, /The server could not be reached\./);
});

test('renderFeed escapes paper text', () => {
  const html = renderCard({ ...apiCard('2401.00004', { rank: 1, title: '<script>x</script> & "q"' }), id: '2401.00004' });
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /&lt;script&gt;x&lt;\/script&gt; &amp; &quot;q&quot;/);
  assert.ok(renderFeed({ phase: 'loading' }).includes('data-state="loading"'));
});

test('destroy removes every listener and later events do nothing', async () => {
  const { api, root, handle } = await open();
  assert.ok(root.listenerCount() >= 6);
  handle.destroy();
  assert.equal(root.listenerCount(), 0);
  assert.equal(handle.act('like'), false);
  assert.equal(api.posts.length, 0);
});
