export const ACTION_LABELS = Object.freeze({
  like: 'Like this paper',
  dismiss: 'Dismiss this paper',
  save: 'Save to library',
  expand: 'Show details',
});

export const KEYBOARD_DIRECTION_MAP = Object.freeze({
  ArrowRight: 'right',
  ArrowLeft: 'left',
  ArrowUp: 'up',
  Enter: 'expand',
  ' ': 'expand',
});

export function describeCardPosition(index, total, title) {
  return `Paper ${index + 1} of ${total}: ${title}`;
}

export function prefersReducedMotion() {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-reduced-motion: reduce)').matches
    : false;
}

// The page's single aria-live region; without an element it only records.
export function createLiveAnnouncer(element = null) {
  return {
    messages: [],
    announce(message) {
      this.messages.push(message);
      if (element) element.textContent = message;
    },
  };
}
