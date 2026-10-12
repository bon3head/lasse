/**
 * Gesture map - MISSION-CRITICAL: not hackable.
 * Frozen object; commitSwipe rejects undocumented directions.
 * Spec: right=like, left=dismiss, up=save, tap=expand.
 * Material Design 3: single primary swipe action per card.
 * https://m3.material.io/components/cards/guidelines
 */
export const GESTURE_MAP = Object.freeze({
  right: Object.freeze({ action: 'like', haptic: 'light' }),
  left: Object.freeze({ action: 'dismiss', haptic: 'none' }),
  up: Object.freeze({ action: 'save', haptic: 'medium' }),
  tap: Object.freeze({ action: 'expand', haptic: 'none' }),
});

const VALID_DIRECTIONS = Object.freeze(['right','left','up']);

export function classifyGesture(dx, dy, velocity, dtMs) {
  const adx = Math.abs(dx), ady = Math.abs(dy);
  if (adx < 10 && ady < 10) return 'tap';
  if (adx > ady) return dx > 0 ? 'right' : 'left';
  return dy < 0 ? 'up' : 'down'; // down = spring-back, no action
}

export function isValidSwipe(dir) {
  return VALID_DIRECTIONS.includes(dir);
}
