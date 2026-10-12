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
