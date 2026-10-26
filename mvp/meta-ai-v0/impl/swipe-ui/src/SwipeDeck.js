import { classifyGesture, dragRotation, getActionForDirection, SWIPE_THRESHOLD_PX } from './gestures.js';
import { VirtualizedDeck } from './virtualization.js';
import { ACTION_LABELS, KEYBOARD_DIRECTION_MAP, createLiveAnnouncer } from './accessibility.js';

const NO_EFFECTS = {
  applyDragTransform() {},
  clearDragTransform() {},
  flyOff() {},
  removeCard() {},
  reconcile() {},
};

const noop = () => {};

// Callback order per card: onSwipe -> (exit animation) -> onCardLeftScreen.
export class SwipeDeck {
  static REJECTS_NESTED_SWIPEABLES = true;

  // v2 options: actionForDirection (default: the v1 map), actionLabels, and config.canAct
  // (return false to refuse every commit, e.g. while a request is in flight).
  constructor({
    cards = [], config = {}, effects = {}, announcer, onSwipe, onCardLeftScreen, onExpand, onNeedMore,
    actionForDirection = getActionForDirection, actionLabels = ACTION_LABELS,
  } = {}) {
    this.config = { animation: 'smooth', swipeThresholdPx: SWIPE_THRESHOLD_PX, now: Date.now, canAct: () => true, ...config };
    this.actionForDirection = actionForDirection;
    this.actionLabels = actionLabels;
    this.effects = { ...NO_EFFECTS, ...effects };
    this._announcer = announcer || createLiveAnnouncer();
    this.onSwipe = onSwipe || noop;
    this.onCardLeftScreen = onCardLeftScreen || noop;
    this.onExpand = onExpand || noop;
    this.store = new VirtualizedDeck(cards, {
      maxDomCards: config.maxDomCards,
      lowWatermark: config.lowWatermark,
      onNeedMore: (remaining) => (onNeedMore || noop)(remaining),
    });
    this.settled = new Set();
    this.state = 'idle';
    this.drag = null;
    this.expanded = null;
  }

  getTopCard() {
    return this.store.peek();
  }

  size() {
    return this.store.size;
  }

  getState() {
    return this.state;
  }

  getExpandedCard() {
    return this.expanded;
  }

  getWindow() {
    return this.store.getWindow();
  }

  domNodeCount() {
    return this.store.domNodeCount;
  }

  getCardAffordances() {
    return [{ kind: 'swipe', directions: ['right', 'left', 'up'] }];
  }

  registerSwipeableChild(name) {
    throw new Error(`MP-Q2: one swipe affordance per card; nested swipeable "${name}" rejected`);
  }

  appendPage(cards) {
    this.store.append(cards);
    this.effects.reconcile(this.getWindow());
  }

  pointerDown(cardId, x, y, t = this.config.now()) {
    const top = this.getTopCard();
    if (this.state !== 'idle' || !top || top.id !== cardId) return false;
    this.state = 'dragging';
    this.drag = { id: cardId, x, y, t };
    return true;
  }

  pointerMove(x, y) {
    if (this.state !== 'dragging') return;
    const dx = x - this.drag.x;
    const dy = y - this.drag.y;
    const preview = classifyGesture(dx, dy, Infinity, this.config.swipeThresholdPx);
    const overlay = preview.kind === 'swipe' ? this.actionForDirection(preview.direction) : null;
    this.effects.applyDragTransform(this.drag.id, dx, dy, dragRotation(dx), overlay);
  }

  pointerUp(x, y, t = this.config.now()) {
    if (this.state !== 'dragging') return;
    const { id, x: x0, y: y0, t: t0 } = this.drag;
    this.drag = null;
    this.state = 'idle';
    const gesture = classifyGesture(x - x0, y - y0, t - t0, this.config.swipeThresholdPx);
    if (gesture.kind === 'tap') {
      this.effects.clearDragTransform(id);
      this.expand(this.getTopCard());
    } else if (gesture.kind !== 'swipe' || !this.commitSwipe(gesture.direction)) {
      this.effects.clearDragTransform(id);
    }
  }

  keyAction(key) {
    const target = Object.hasOwn(KEYBOARD_DIRECTION_MAP, key) ? KEYBOARD_DIRECTION_MAP[key] : null;
    if (target === 'expand') return this.expand(this.getTopCard());
    return target ? this.commitSwipe(target) : false;
  }

  swipeProgrammatically(direction) {
    return this.commitSwipe(direction);
  }

  expand(card) {
    if (!card || this.state !== 'idle') return false;
    this.expanded = card;
    this.onExpand(card);
    return true;
  }

  commitSwipe(direction, card = this.getTopCard()) {
    return this.commitAction(this.actionForDirection(direction), direction, card);
  }

  // Commits `action` on the top card, flying it off toward `direction`. Used by swipes and buttons.
  commitAction(action, direction, card = this.getTopCard()) {
    const top = this.getTopCard();
    if (!action || !card || this.state !== 'idle' || this.settled.has(card.id) || card.id !== top.id) return false;
    if (this.config.canAct() === false) return false;
    this.settled.add(card.id);
    this.state = 'animating';
    this.expanded = null;
    this.onSwipe(direction, card, action);
    this._announcer.announce(`${this.actionLabels[action] ?? action}: ${card.title}`);
    const flight = this.effects.flyOff(card.id, direction);
    const finish = () => {
      this.store.shift();
      this.store.drainRecycledIds();
      this.effects.removeCard(card.id);
      this.state = 'idle';
      this.onCardLeftScreen(card.id);
      this.effects.reconcile(this.getWindow());
    };
    if (this.config.animation === 'instant') finish();
    else Promise.resolve(flight).then(finish);
    return true;
  }

  // Undo: put a card that already left back on top and let it be acted on again.
  restoreCard(card) {
    if (!card || this.state !== 'idle' || this.store.cards.some((c) => c.id === card.id)) return false;
    this.store.cards.unshift(card);
    this.store.lastNotified = null;
    this.settled.delete(card.id);
    this.expanded = null;
    this.effects.reconcile(this.getWindow());
    return true;
  }
}
