// Screen coordinates: +x right, +y down. `down` has no action and springs back.
export const GESTURE_ACTION_MAP = Object.freeze({
  right: 'like',
  left: 'dismiss',
  up: 'save',
  down: null,
});

export const SWIPE_THRESHOLD_PX = 100;
const TAP_SLOP_PX = 10;
const TAP_MAX_MS = 300;
const FLICK_PX_PER_MS = 0.5;
const MAX_ROTATION_DEG = 12;

export function getActionForDirection(direction) {
  return Object.hasOwn(GESTURE_ACTION_MAP, direction) ? GESTURE_ACTION_MAP[direction] : null;
}

export function classifyGesture(dx, dy, dtMs, thresholdPx = SWIPE_THRESHOLD_PX) {
  const distance = Math.hypot(dx, dy);
  if (distance < TAP_SLOP_PX) {
    return dtMs <= TAP_MAX_MS ? { kind: 'tap' } : { kind: 'none', reason: 'long-press' };
  }
  if (distance < thresholdPx && distance / Math.max(dtMs, 1) < FLICK_PX_PER_MS) {
    return { kind: 'none', reason: 'below-threshold' };
  }
  const direction = Math.abs(dx) >= Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : (dy < 0 ? 'up' : 'down');
  return { kind: 'swipe', direction };
}

export function dragRotation(dx) {
  return Math.max(-MAX_ROTATION_DEG, Math.min(MAX_ROTATION_DEG, dx * 0.05));
}

export function gestureSemanticsTable() {
  return [
    { gesture: 'swipe right', action: 'like' },
    { gesture: 'swipe left', action: 'dismiss' },
    { gesture: 'swipe up', action: 'save' },
    { gesture: 'tap, Enter or Space', action: 'expand details' },
    { gesture: 'swipe down or short drag', action: 'spring back, no action' },
  ];
}

// v2 (feed screen). The v1 map above stays frozen; v2 reads it and renames dismiss to dislike.
const V2_ACTION_ALIASES = Object.freeze({ dismiss: 'dislike' });

export const V2_ACTIONS = Object.freeze(['like', 'dislike', 'save', 'skip', 'undo']);

// Skip and undo have no swipe direction; they live on buttons and keys.
export const V2_KEY_ACTIONS = Object.freeze({
  ArrowRight: 'like',
  ArrowLeft: 'dislike',
  ArrowUp: 'save',
  ArrowDown: 'skip',
  u: 'undo',
  U: 'undo',
  Enter: 'expand',
  ' ': 'expand',
});

export function v2ActionForDirection(direction) {
  const action = getActionForDirection(direction);
  return action === null ? null : (V2_ACTION_ALIASES[action] ?? action);
}

// One input -> one action (or null). Input: {type: 'swipe'|'button'|'key'|'tap', value}.
export function v2ActionForInput({ type, value } = {}) {
  if (type === 'swipe') return v2ActionForDirection(value);
  if (type === 'button') return V2_ACTIONS.includes(value) ? value : null;
  if (type === 'key') return Object.hasOwn(V2_KEY_ACTIONS, value) ? V2_KEY_ACTIONS[value] : null;
  if (type === 'tap') return 'expand';
  return null;
}

export function v2GestureSemanticsTable() {
  return [
    { gesture: 'swipe right, button or ArrowRight', action: 'like' },
    { gesture: 'swipe left, button or ArrowLeft', action: 'dislike' },
    { gesture: 'swipe up, button or ArrowUp', action: 'save' },
    { gesture: 'button or ArrowDown', action: 'skip' },
    { gesture: 'button or U', action: 'undo' },
    { gesture: 'tap, Enter or Space', action: 'open details' },
    { gesture: 'swipe down or short drag', action: 'spring back, no action' },
  ];
}
