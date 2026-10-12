/**
 * Gesture map - MISSION-CRITICAL: not hackable.
 */
export const GESTURE_ACTION_MAP = Object.freeze({
  right: 'like',
  left: 'dismiss',
  up: 'save',
  down: null,
});

export const GESTURE_MAP = Object.freeze({
  right: Object.freeze({ action: 'like', haptic: 'light' }),
  left: Object.freeze({ action: 'dismiss', haptic: 'none' }),
  up: Object.freeze({ action: 'save', haptic: 'medium' }),
  tap: Object.freeze({ action: 'expand', haptic: 'none' }),
});

const VALID_DIRECTIONS = Object.freeze(['right', 'left', 'up']);

export function getActionForDirection(direction) {
  return Object.prototype.hasOwnProperty.call(GESTURE_ACTION_MAP, direction)
    ? GESTURE_ACTION_MAP[direction]
    : null;
}

export function classifyGesture(dx, dy, dtMs) {
  const adx = Math.abs(dx);
  const ady = Math.abs(dy);
  if (adx < 10 && ady < 10) return { kind: 'tap' };

  const dist = Math.hypot(dx, dy);
  const velocity = dist / Math.max(dtMs, 1);
  const flickThreshold = 1.0;
  const distanceThreshold = 80;

  if (dist < distanceThreshold && velocity < flickThreshold) {
    return { kind: 'none', reason: 'below-threshold' };
  }

  let direction;
  if (adx > ady) direction = dx > 0 ? 'right' : 'left';
  else if (dy < 0) direction = 'up';
  else direction = 'down';

  return { kind: 'swipe', direction };
}

export function dragRotation(dx) {
  const rot = dx * 0.05;
  return Math.max(-12, Math.min(12, rot));
}

export function gestureSemanticsTable() {
  return [
    { gesture: 'swipe right', action: 'like this paper' },
    { gesture: 'swipe left', action: 'dismiss card' },
    { gesture: 'swipe up', action: 'save for later' },
    { gesture: 'tap', action: 'expand abstract' },
    { gesture: 'swipe down', action: 'spring back, no action' },
  ];
}

export function isValidSwipe(dir) {
  return VALID_DIRECTIONS.includes(dir);
}
