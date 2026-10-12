export const ACTION_LABELS = Object.freeze({
  like: 'Like this paper',
  dismiss: 'Dismiss',
  save: 'Save for later',
  expand: 'Expand abstract',
});

export const KEYBOARD_DIRECTION_MAP = Object.freeze({
  ArrowRight: 'right',
  ArrowLeft: 'left',
  ArrowUp: 'up',
  Enter: 'expand',
  ' ': 'expand',
});

export const KEY_MAP = KEYBOARD_DIRECTION_MAP;

export function describeCardPosition(index, total, title) {
  return `Paper ${index + 1} of ${total}: ${title}`;
}

export function prefersReducedMotion() {
  if (typeof window === 'undefined' || !window.matchMedia) return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches ?? false;
}

export function createLiveAnnouncer() {
  const messages = [];
  return {
    messages,
    announce(msg) {
      messages.push(msg);
      const el = typeof document !== 'undefined' ? document.getElementById('a11y-live') : null;
      if (el) el.textContent = msg;
    },
  };
}

export function announce(msg) {
  const el = typeof document !== 'undefined' ? document.getElementById('a11y-live') : null;
  if (el) el.textContent = msg;
}
