// C2 pure mapping: every gesture, button and key gives exactly one POST (or none, for non-actions).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  GESTURE_ACTION_MAP, V2_ACTIONS, V2_KEY_ACTIONS, getActionForDirection, v2ActionForDirection, v2ActionForInput,
} from '../../src/gestures.js';
import { requestsForAction, EVENTS_PATH, UNDO_PATH } from '../../src/feed.js';

const CARD = { id: '2401.00004', rank: 3 };
const plan = (input) => requestsForAction(v2ActionForInput(input), { feedId: 'cold-local-x', card: CARD, eventId: 'e-1' });

test('v1 gesture map is untouched: right=like, left=dismiss, up=save, down=null', () => {
  assert.deepEqual({ ...GESTURE_ACTION_MAP }, { right: 'like', left: 'dismiss', up: 'save', down: null });
  assert.equal(Object.isFrozen(GESTURE_ACTION_MAP), true);
  assert.equal(getActionForDirection('left'), 'dismiss');
});

test('v2 maps the v1 dismiss to dislike and leaves the others alone', () => {
  assert.equal(v2ActionForDirection('right'), 'like');
  assert.equal(v2ActionForDirection('left'), 'dislike');
  assert.equal(v2ActionForDirection('up'), 'save');
  assert.equal(v2ActionForDirection('down'), null);
  assert.equal(v2ActionForDirection('sideways'), null);
});

const ACTING = [
  [{ type: 'swipe', value: 'right' }, 'like'],
  [{ type: 'swipe', value: 'left' }, 'dislike'],
  [{ type: 'swipe', value: 'up' }, 'save'],
  [{ type: 'button', value: 'like' }, 'like'],
  [{ type: 'button', value: 'dislike' }, 'dislike'],
  [{ type: 'button', value: 'save' }, 'save'],
  [{ type: 'button', value: 'skip' }, 'skip'],
  [{ type: 'button', value: 'undo' }, 'undo'],
  [{ type: 'key', value: 'ArrowRight' }, 'like'],
  [{ type: 'key', value: 'ArrowLeft' }, 'dislike'],
  [{ type: 'key', value: 'ArrowUp' }, 'save'],
  [{ type: 'key', value: 'ArrowDown' }, 'skip'],
  [{ type: 'key', value: 'u' }, 'undo'],
  [{ type: 'key', value: 'U' }, 'undo'],
];

for (const [input, action] of ACTING) {
  test(`${input.type} ${input.value} -> ${action} -> exactly one POST`, () => {
    assert.equal(v2ActionForInput(input), action);
    const posts = plan(input);
    assert.equal(posts.length, 1);
    assert.equal(posts[0].method, 'POST');
    assert.equal(posts[0].path, action === 'undo' ? UNDO_PATH : EVENTS_PATH);
  });
}

const SILENT = [
  { type: 'swipe', value: 'down' },
  { type: 'tap' },
  { type: 'key', value: 'Enter' },
  { type: 'key', value: ' ' },
  { type: 'key', value: 'Escape' },
  { type: 'button', value: 'dismiss' },
  { type: 'button', value: 'nope' },
  { type: 'swipe', value: 'diagonal' },
  {},
];

for (const input of SILENT) {
  test(`${JSON.stringify(input)} makes no POST`, () => {
    assert.equal(plan(input).length, 0);
  });
}

test('an event body carries the card, the action, the feed and a client event_id', () => {
  const [post] = plan({ type: 'button', value: 'save' });
  assert.deepEqual(post.body, { event_id: 'e-1', paper_id: '2401.00004', action: 'save', feed_id: 'cold-local-x', rank: 3 });
  assert.deepEqual(plan({ type: 'button', value: 'undo' })[0].body, { feed_id: 'cold-local-x' });
});

test('every v2 action and every key action is covered by the table above', () => {
  const covered = new Set(ACTING.map(([, action]) => action));
  for (const action of V2_ACTIONS) assert.ok(covered.has(action), action);
  for (const action of Object.values(V2_KEY_ACTIONS)) assert.ok(action === 'expand' || covered.has(action), action);
});
