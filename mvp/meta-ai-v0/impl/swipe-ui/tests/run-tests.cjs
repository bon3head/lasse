'use strict';

/**
 * Dependency-free test runner for the swipe-ui scaffold.
 * Run: `npm test` (or `node tests/run-tests.cjs`). No install step.
 *
 * Suites map to must-pass criteria:
 *  gestures      -> MP-Q6 (documented onSwipe / onCardLeftScreen semantics)
 *  virtualization-> MP-Q1 (<=30 cards in DOM, infinite scroll)
 *  deck          -> MP-Q2 (single swipe action per card), MP-Q6 (ordering)
 *  accessibility -> MP-Q4 (WCAG 2.1 AA)
 *  tokens        -> MP-B5 (cards/chips/sheets/toasts), MP-Q4 (contrast)
 */

const assert = require('assert').strict;

const checks = [];

let SwipeDeck;
let classifyGesture;
let getActionForDirection;
let dragRotation;
let gestureSemanticsTable;
let GESTURE_ACTION_MAP;
let VirtualizedDeck;
let MAX_DOM_CARDS;
let HARD_DOM_CAP;
let ACTION_LABELS;
let KEYBOARD_DIRECTION_MAP;
let describeCardPosition;
let prefersReducedMotion;
let createLiveAnnouncer;
let designTokens;
let a11yPairs;

function setApi(api) {
  ({
    SwipeDeck,
    classifyGesture,
    getActionForDirection,
    dragRotation,
    gestureSemanticsTable,
    GESTURE_ACTION_MAP,
    VirtualizedDeck,
    MAX_DOM_CARDS,
    HARD_DOM_CAP,
    ACTION_LABELS,
    KEYBOARD_DIRECTION_MAP,
    describeCardPosition,
    prefersReducedMotion,
    createLiveAnnouncer,
    designTokens,
    a11yPairs,
  } = api);
}

function test(name, fn) {
  checks.push({ name, fn });
}

/** @param {number} i */
function makeCard(i) {
  return {
    id: `card-${i}`,
    title: `Paper ${i}: Attention Is All You Need (revisited ${i})`,
    authors: ['A. Researcher', 'B. Scientist'],
    abstract: 'We propose a new...',
    arxivId: `2601.0000${i}v1`,
    categories: ['cs.LG'],
  };
}

/** @param {number} n */
function makeFeed(n) {
  const feed = [];
  for (let i = 0; i < n; i += 1) feed.push(makeCard(i));
  return feed;
}

/** Build a deck with recording callbacks + instant animation (synchronous). */
function makeDeck(feed, extra = {}) {
  const { config: extraConfig = {}, ...rest } = extra;
  const events = [];
  const effects = {
    calls: [],
    applyDragTransform(id, dx, dy, rot, overlay) {
      this.calls.push(['applyDragTransform', id, Math.round(dx), Math.round(dy), overlay]);
    },
    clearDragTransform(id) {
      this.calls.push(['clearDragTransform', id]);
    },
    flyOff(id, direction) {
      this.calls.push(['flyOff', id, direction]);
    },
    removeCard(id) {
      this.calls.push(['removeCard', id]);
    },
    reconcile(windowCards) {
      this.calls.push(['reconcile', windowCards.length]);
    },
  };
  const deck = new SwipeDeck({
    cards: feed,
    config: { animation: 'instant', lowWatermark: 0, ...extraConfig },
    effects,
    onSwipe: (direction, card) => events.push(['onSwipe', direction, card.id]),
    onCardLeftScreen: (cardId) => events.push(['onCardLeftScreen', cardId]),
    onExpand: (card) => events.push(['onExpand', card.id]),
    onNeedMore: (remaining) => events.push(['onNeedMore', remaining]),
    ...rest,
  });
  return { deck, events, effects };
}

/** Drive a full pointer swipe through the public API. */
function pointerSwipe(deck, cardId, dx, dy, dtMs = 400) {
  deck.pointerDown(cardId, 0, 0, 0);
  deck.pointerMove(dx / 2, dy / 2, dtMs / 2);
  deck.pointerUp(dx, dy, dtMs);
}

// ---------------------------------------------------------------- gestures --
console.log('\n[gestures] MP-Q6: documented gesture semantics');

test('GESTURE_ACTION_MAP: right=like, left=dismiss, up=save, down=null', () => {
  assert.equal(GESTURE_ACTION_MAP.right, 'like');
  assert.equal(GESTURE_ACTION_MAP.left, 'dismiss');
  assert.equal(GESTURE_ACTION_MAP.up, 'save');
  assert.equal(GESTURE_ACTION_MAP.down, null);
});

test('getActionForDirection mirrors the documented map', () => {
  assert.equal(getActionForDirection('right'), 'like');
  assert.equal(getActionForDirection('left'), 'dismiss');
  assert.equal(getActionForDirection('up'), 'save');
  assert.equal(getActionForDirection('down'), null);
});

test('classifyGesture: right/left/up/down by dominant axis', () => {
  assert.deepEqual(classifyGesture(150, 10, 400), { kind: 'swipe', direction: 'right' });
  assert.deepEqual(classifyGesture(-150, 10, 400), { kind: 'swipe', direction: 'left' });
  assert.deepEqual(classifyGesture(10, -150, 400), { kind: 'swipe', direction: 'up' });
  assert.deepEqual(classifyGesture(10, 150, 400), { kind: 'swipe', direction: 'down' });
});

test('classifyGesture: small quick press is a tap (expand)', () => {
  assert.deepEqual(classifyGesture(3, 4, 200), { kind: 'tap' });
});

test('classifyGesture: short slow drag is not a swipe (spring back)', () => {
  const r = classifyGesture(30, 5, 400);
  assert.equal(r.kind, 'none');
  assert.equal(r.reason, 'below-threshold');
});

test('classifyGesture: fast flick commits below the distance threshold', () => {
  const r = classifyGesture(60, 0, 50); // 1.2 px/ms > flick threshold
  assert.equal(r.kind, 'swipe');
  assert.equal(r.direction, 'right');
});

test('dragRotation is clamped for 60fps-safe transforms', () => {
  assert.equal(dragRotation(0), 0);
  assert.ok(dragRotation(500) <= 12 && dragRotation(-500) >= -12);
});

test('gestureSemanticsTable documents all five outcomes', () => {
  const table = gestureSemanticsTable();
  assert.equal(table.length, 5);
  const actions = table.map((r) => r.action);
  assert.ok(actions.some((a) => a.includes('like')));
  assert.ok(actions.some((a) => a.includes('dismiss')));
  assert.ok(actions.some((a) => a.includes('save')));
  assert.ok(actions.some((a) => a.includes('expand')));
  assert.ok(actions.some((a) => a.includes('spring back')));
});

// ----------------------------------------------------------- virtualization --
console.log('\n[virtualization] MP-Q1: max 30 cards in DOM, infinite scroll');

test('500-card feed mounts at most 30 nodes', () => {
  const store = new VirtualizedDeck(makeFeed(500));
  assert.equal(store.domNodeCount, MAX_DOM_CARDS);
  assert.equal(MAX_DOM_CARDS, 30);
  assert.equal(store.getWindow().length, 30);
  assert.equal(store.size, 500);
});

test('small feed mounts exactly its size', () => {
  const store = new VirtualizedDeck(makeFeed(7));
  assert.equal(store.domNodeCount, 7);
});

test('shift() removes the head and tracks recycled ids for node reuse', () => {
  const store = new VirtualizedDeck(makeFeed(40));
  const removed = store.shift();
  assert.equal(removed.id, 'card-0');
  assert.equal(store.peek().id, 'card-1');
  assert.deepEqual(store.drainRecycledIds(), ['card-0']);
  assert.deepEqual(store.drainRecycledIds(), []); // drained once
  assert.equal(store.domNodeCount, 30); // window still capped
});

test('append() grows the feed without growing the DOM window', () => {
  const store = new VirtualizedDeck(makeFeed(30));
  store.append(makeFeed(100).map((c, i) => ({ ...c, id: `page2-${i}` })));
  assert.equal(store.size, 130);
  assert.equal(store.domNodeCount, 30);
});

test('onNeedMore fires once per level at the low watermark (infinite scroll)', () => {
  const calls = [];
  const store = new VirtualizedDeck(makeFeed(8), {
    lowWatermark: 5,
    onNeedMore: (n) => calls.push(n),
  });
  store.shift(); // 7
  store.shift(); // 6
  store.shift(); // 5 -> fires
  assert.deepEqual(calls, [5]);
  store.shift(); // 4 -> fires again (new level)
  assert.deepEqual(calls, [5, 4]);
});

// ------------------------------------------------------------------- deck ---
console.log('\n[deck] MP-Q2 single action per card; MP-Q6 callback ordering');

test('swipe right commits like: onSwipe -> onCardLeftScreen, in order', () => {
  const { deck, events } = makeDeck(makeFeed(3));
  pointerSwipe(deck, 'card-0', 160, 0);
  assert.deepEqual(events[0], ['onSwipe', 'right', 'card-0']);
  assert.deepEqual(events[1], ['onCardLeftScreen', 'card-0']);
  assert.equal(deck.getTopCard().id, 'card-1');
  assert.equal(deck.size(), 2);
});

test('swipe left commits dismiss; swipe up commits save', () => {
  const a = makeDeck(makeFeed(2));
  pointerSwipe(a.deck, 'card-0', -160, 0);
  assert.deepEqual(a.events[0], ['onSwipe', 'left', 'card-0']);

  const b = makeDeck(makeFeed(2));
  pointerSwipe(b.deck, 'card-0', 0, -160);
  assert.deepEqual(b.events[0], ['onSwipe', 'up', 'card-0']);
});

test('swipe down springs back: no callbacks, card stays on top', () => {
  const { deck, events } = makeDeck(makeFeed(2));
  pointerSwipe(deck, 'card-0', 0, 160);
  assert.deepEqual(events, []);
  assert.equal(deck.getTopCard().id, 'card-0');
  assert.equal(deck.getState(), 'idle');
});

test('tap expands: onExpand fires, no swipe callbacks', () => {
  const { deck, events } = makeDeck(makeFeed(2));
  deck.pointerDown('card-0', 100, 100, 0);
  deck.pointerUp(103, 104, 200);
  assert.deepEqual(events, [['onExpand', 'card-0']]);
  assert.equal(deck.getExpandedCard().id, 'card-0');
  assert.equal(deck.size(), 2);
});

test('one swipe action per card: settled card cannot swipe again', () => {
  const { deck, events } = makeDeck(makeFeed(2));
  assert.equal(deck.commitSwipe('right'), true);
  assert.equal(events.length, 2); // onSwipe + onCardLeftScreen
  // The same card object must not commit twice even if re-presented.
  const sameCard = { id: 'card-0', title: 'x', authors: [], abstract: '' };
  assert.equal(deck.commitSwipe('left', sameCard), false);
  assert.equal(events.length, 2);
});

test('pointerDown on a non-top card is rejected (one gesture at a time)', () => {
  const { deck } = makeDeck(makeFeed(3));
  assert.equal(deck.pointerDown('card-1', 0, 0), false);
  assert.equal(deck.getState(), 'idle');
  assert.equal(deck.pointerDown('card-0', 0, 0), true);
  assert.equal(deck.pointerDown('card-0', 0, 0), false); // already tracking
});

test('keyboard: arrows swipe, Enter/Space expand (WCAG operability)', () => {
  const { deck, events } = makeDeck(makeFeed(3));
  assert.equal(deck.keyAction('ArrowRight'), true);
  assert.deepEqual(events[0], ['onSwipe', 'right', 'card-0']);
  assert.equal(deck.keyAction('Enter'), true);
  assert.deepEqual(events[2], ['onExpand', 'card-1']);
  assert.equal(deck.keyAction(' '), true);
  assert.deepEqual(events[3], ['onExpand', 'card-1']);
  assert.equal(deck.keyAction('ArrowLeft'), true);
  assert.equal(deck.keyAction('F13'), false); // unmapped key ignored
});

test('swipeProgrammatically uses the same commit path as gestures', () => {
  const { deck, events, effects } = makeDeck(makeFeed(2));
  assert.equal(deck.swipeProgrammatically('up'), true);
  assert.deepEqual(events[0], ['onSwipe', 'up', 'card-0']);
  assert.deepEqual(events[1], ['onCardLeftScreen', 'card-0']);
  assert.ok(effects.calls.some((c) => c[0] === 'flyOff' && c[2] === 'up'));
});

test('MP-Q2: exactly one swipe affordance per card; nested swipeables rejected', () => {
  const { deck } = makeDeck(makeFeed(1));
  assert.equal(SwipeDeck.REJECTS_NESTED_SWIPEABLES, true);
  const affordances = deck.getCardAffordances();
  assert.equal(affordances.length, 1);
  assert.equal(affordances[0].kind, 'swipe');
  assert.throws(() => deck.registerSwipeableChild('inner carousel'), /MP-Q2/);
});

test('announcer records the committed action for screen readers', () => {
  const { deck } = makeDeck(makeFeed(1));
  deck.swipeProgrammatically('right');
  const messages = deck._announcer.messages;
  assert.ok(messages.some((m) => /Like this paper/.test(m)));
});

test('infinite scroll: deck forwards onNeedMore when the feed runs low', () => {
  const { deck, events } = makeDeck(makeFeed(6), { config: { lowWatermark: 5 } });
  deck.swipeProgrammatically('left'); // 5 remaining -> watermark hit
  assert.ok(
    events.some((e) => e[0] === 'onNeedMore'),
    'expected onNeedMore to fire at the low watermark'
  );
  const before = deck.size();
  deck.appendPage(makeFeed(50).map((c, i) => ({ ...c, id: `p2-${i}` })));
  assert.equal(deck.size(), before + 50);
  assert.ok(deck.domNodeCount() <= 30);
});

test('ANTI-GAMING: deck config cannot raise the DOM cap above 30', () => {
  const { deck } = makeDeck(makeFeed(200), { config: { maxDomCards: 500 } });
  for (let i = 0; i < 50; i += 1) {
    assert.ok(deck.domNodeCount() <= 30, `cap violated at swipe ${i}`);
    assert.ok(deck.getWindow().length <= 30, `window violated at swipe ${i}`);
    deck.swipeProgrammatically('right');
  }
});

test('ANTI-GAMING: frozen gesture map resists mutation', () => {
  assert.throws(
    () => {
      GESTURE_ACTION_MAP.down = 'like';
    },
    TypeError,
    'expected assignment to frozen map to throw in strict mode'
  );
  assert.equal(getActionForDirection('down'), null);
  assert.equal(GESTURE_ACTION_MAP.down, null);
});

test('commitSwipe rejects undocumented directions with zero callbacks', () => {
  const { deck, events } = makeDeck(makeFeed(2));
  assert.equal(deck.commitSwipe('diagonal'), false);
  assert.equal(deck.commitSwipe(''), false);
  assert.equal(deck.commitSwipe('down'), false);
  assert.deepEqual(events, []);
  assert.equal(deck.getTopCard().id, 'card-0');
  assert.equal(deck.getState(), 'idle');
});

test('STRESS: 300 rapid swipes keep every invariant (throughput evidence)', () => {
  const FEED = 500;
  const SWIPES = 300;
  const { deck, events } = makeDeck(makeFeed(FEED));
  const dirs = ['right', 'left', 'up'];
  const t0 = Date.now();
  for (let i = 0; i < SWIPES; i += 1) {
    assert.ok(deck.domNodeCount() <= HARD_DOM_CAP, `DOM cap violated at swipe ${i}`);
    const top = deck.getTopCard();
    assert.ok(top, `missing top card at swipe ${i}`);
    assert.equal(deck.swipeProgrammatically(dirs[i % 3]), true);
  }
  const ms = Date.now() - t0;
  const swipeEvents = events.filter((e) => e[0] === 'onSwipe');
  const leftEvents = events.filter((e) => e[0] === 'onCardLeftScreen');
  assert.equal(swipeEvents.length, SWIPES);
  assert.equal(leftEvents.length, SWIPES);
  const seenLeft = new Set();
  for (let i = 0; i < SWIPES; i += 1) {
    // Strict alternation per card: onSwipe -> onCardLeftScreen, same id.
    assert.equal(events[2 * i][0], 'onSwipe');
    assert.equal(events[2 * i + 1][0], 'onCardLeftScreen');
    assert.equal(events[2 * i][2], events[2 * i + 1][1]);
    assert.ok(!seenLeft.has(events[2 * i + 1][1]), 'duplicate onCardLeftScreen');
    seenLeft.add(events[2 * i + 1][1]);
  }
  assert.equal(deck.size(), FEED - SWIPES);
  assert.ok(deck.domNodeCount() <= 30);
  console.log(`       ${SWIPES} swipes over ${FEED}-card feed in ${ms}ms (${(ms / SWIPES).toFixed(2)}ms/swipe controller overhead)`);
});

// ------------------------------------------------------------ accessibility --
console.log('\n[accessibility] MP-Q4: WCAG 2.1 AA');

test('ACTION_LABELS names all four actions', () => {
  for (const k of ['like', 'dismiss', 'save', 'expand']) {
    assert.ok(typeof ACTION_LABELS[k] === 'string' && ACTION_LABELS[k].length > 0, k);
  }
});

test('KEYBOARD_DIRECTION_MAP covers the full gesture map', () => {
  const dirs = Object.values(KEYBOARD_DIRECTION_MAP);
  assert.ok(dirs.includes('right') && dirs.includes('left') && dirs.includes('up'));
  assert.ok(dirs.includes('expand')); // tap equivalent
});

test('describeCardPosition is screen-reader friendly', () => {
  assert.equal(
    describeCardPosition(2, 42, 'Deep Learning'),
    'Paper 3 of 42: Deep Learning'
  );
});

test('prefersReducedMotion is safe without a DOM (defaults to false)', () => {
  assert.equal(prefersReducedMotion(), false);
});

test('createLiveAnnouncer records messages without a DOM', () => {
  const a = createLiveAnnouncer();
  a.announce('Saved to library');
  assert.deepEqual(a.messages, ['Saved to library']);
});

// ------------------------------------------------------------------ tokens --
console.log('\n[tokens] MP-B5: cards/chips/sheets/toasts; contrast AA');

test('designTokens covers cards, chips, sheets, toasts', () => {
  for (const group of ['card', 'chip', 'sheet', 'toast']) {
    assert.ok(designTokens[group], `missing token group: ${group}`);
  }
  assert.ok(designTokens.card.cornerRadiusPx > 0);
  assert.ok(designTokens.sheet.maxWidthPx > 0);
  assert.ok(designTokens.toast.displayDurationMs > 0);
});

test('chip license states cover allow / flag / block', () => {
  const lic = designTokens.chip.license;
  assert.ok(lic.allow && lic.flag && lic.block);
  for (const s of ['allow', 'flag', 'block']) {
    assert.ok(lic[s].foreground && lic[s].background, s);
  }
});

/** WCAG relative luminance for a #RRGGBB color. */
function luminance(hex) {
  const c = hex.replace('#', '');
  const rgb = [0, 2, 4]
    .map((i) => parseInt(c.substr(i, 2), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
  return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
}

function contrastRatio(fg, bg) {
  const a = luminance(fg);
  const b = luminance(bg);
  const hi = Math.max(a, b);
  const lo = Math.min(a, b);
  return (hi + 0.05) / (lo + 0.05);
}

test('all a11yPairs meet WCAG 2.1 AA contrast (>= 4.5:1)', () => {
  assert.ok(a11yPairs.length >= 7, 'expected at least 7 verified pairs');
  for (const pair of a11yPairs) {
    const ratio = contrastRatio(pair.foreground, pair.background);
    assert.ok(
      ratio >= 4.5,
      `${pair.name}: ${ratio.toFixed(2)}:1 < 4.5:1 (${pair.foreground} on ${pair.background})`
    );
    console.log(`       ${pair.name}: ${ratio.toFixed(2)}:1`);
  }
});

async function loadApi() {
  setApi(await import('../src/index.js'));
}

async function runHarness() {
  globalThis.requestAnimationFrame = (cb) => {
    cb();
    return 0;
  };
  await loadApi();
  let passed = 0;
  let failed = 0;
  for (const { name, fn } of checks) {
    try {
      fn();
      passed += 1;
      console.log(`ok   - ${name}`);
    } catch (e) {
      failed += 1;
      console.error(`FAIL - ${name}`);
      console.error(`       ${e && e.message ? e.message : e}`);
    }
  }
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exitCode = failed === 0 ? 0 : 1;
}

if (require.main === module) {
  runHarness();
}

module.exports = { checks, setApi, loadApi };
