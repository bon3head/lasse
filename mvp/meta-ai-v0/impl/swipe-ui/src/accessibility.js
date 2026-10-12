/**
 * WCAG 2.1 AA helpers - Astryx primitives
 */
export const KEY_MAP = Object.freeze({
  ArrowRight: 'right',
  ArrowLeft: 'left',
  ArrowUp: 'up',
  Enter: 'tap',
});

export function announce(msg) {
  const el = document.getElementById('a11y-live');
  if (el) el.textContent = msg;
}

export function prefersReducedMotion() {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
}
