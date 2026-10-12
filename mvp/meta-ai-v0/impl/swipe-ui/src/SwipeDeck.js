import {
  GESTURE_ACTION_MAP,
  classifyGesture,
  getActionForDirection,
  isValidSwipe,
} from './gestures.js';
import { VirtualizedDeck, HARD_DOM_CAP, MAX_DOM_CARDS } from './virtualization.js';
import { KEYBOARD_DIRECTION_MAP, createLiveAnnouncer, ACTION_LABELS } from './accessibility.js';

export class SwipeDeck {
  static REJECTS_NESTED_SWIPEABLES = true;

  constructor({
    cards = [],
    config = {},
    effects = null,
    onSwipe,
    onCardLeftScreen,
    onExpand,
    onNeedMore,
    domCap = 20,
  } = {}) {
    this.cards = [...cards];
    this.config = {
      animation: 'smooth',
      lowWatermark: 3,
      maxDomCards: domCap,
      ...config,
    };
    const cap = Math.min(this.config.maxDomCards ?? domCap, HARD_DOM_CAP);
    this.effects = effects;
    this.onSwipe = onSwipe || (() => {});
    this.onCardLeftScreen = onCardLeftScreen || (() => {});
    this.onExpand = onExpand || (() => {});
    this.onNeedMore = onNeedMore || (() => {});
    this._store = new VirtualizedDeck(this.cards, {
      lowWatermark: this.config.lowWatermark,
      onNeedMore: (remaining) => this.onNeedMore(remaining),
    });
    this._settled = new Set();
    this._state = 'idle';
    this._pointer = null;
    this._expanded = null;
    this._announcer = createLiveAnnouncer();
    this.virtualizer = new VirtualizedDeck({ domCap: cap });
    this.anchor = 0;
  }

  _runFrame(cb) {
    if (this.config.animation === 'instant') {
      cb();
      return;
    }
    if (typeof requestAnimationFrame === 'function') requestAnimationFrame(cb);
    else cb();
  }

  getState() {
    return this._state;
  }

  getTopCard() {
    return this.cards[0] ?? null;
  }

  getExpandedCard() {
    return this._expanded;
  }

  size() {
    return this.cards.length;
  }

  domNodeCount() {
    return Math.min(MAX_DOM_CARDS, this.cards.length);
  }

  getWindow() {
    const n = this.domNodeCount();
    return this.cards.slice(0, n);
  }

  getCardAffordances() {
    return [{ kind: 'swipe', cardId: this.getTopCard()?.id }];
  }

  registerSwipeableChild() {
    throw new Error('MP-Q2: nested swipeables rejected');
  }

  pointerDown(cardId, x, y, pointerId = 0) {
    const top = this.getTopCard();
    if (!top || top.id !== cardId) return false;
    if (this._state !== 'idle') return false;
    this._state = 'tracking';
    this._pointer = { cardId, x, y, pointerId, t0: Date.now() };
    return true;
  }

  pointerMove(dx, dy, dtMs) {
    if (!this._pointer) return;
    this._pointer.dx = dx;
    this._pointer.dy = dy;
    this._pointer.dtMs = dtMs;
  }

  pointerUp(x, y, dtMs) {
    if (!this._pointer) return;
    const { cardId, x: x0, y: y0 } = this._pointer;
    const dx = x - x0;
    const dy = y - y0;
    const gesture = classifyGesture(dx, dy, dtMs);
    this._pointer = null;
    this._state = 'idle';

    if (gesture.kind === 'tap') {
      const card = this.cards.find((c) => c.id === cardId);
      if (card) {
        this._expanded = card;
        this.onExpand(card);
      }
      return;
    }

    if (gesture.kind !== 'swipe') return;

    if (gesture.direction === 'down') return;

    this._commitDirection(gesture.direction, cardId);
  }

  keyAction(key) {
    const mapped = KEYBOARD_DIRECTION_MAP[key];
    if (!mapped) return false;
    if (mapped === 'expand') {
      const card = this.getTopCard();
      if (!card) return false;
      this._expanded = card;
      this.onExpand(card);
      return true;
    }
    return this._commitDirection(mapped);
  }

  commitSwipe(direction, optionalCard) {
    if (!['right', 'left', 'up'].includes(direction)) return false;
    const top = this.getTopCard();
    if (!top) return false;
    const card = optionalCard || top;
    const cardId = card.id;
    if (this._settled.has(cardId)) return false;
    if (optionalCard && optionalCard.id !== top.id) return false;
    return this._commitDirection(direction, cardId);
  }

  swipeProgrammatically(direction) {
    const top = this.getTopCard();
    if (!top) return false;
    return this._commitDirection(direction, top.id);
  }

  _commitDirection(direction, cardId) {
    if (!isValidSwipe(direction)) return false;
    if (cardId === undefined) {
      const top = this.getTopCard();
      if (!top) return false;
      cardId = top.id;
    }
    if (this._settled.has(cardId)) return false;

    const card = this.cards.find((c) => c.id === cardId);
    if (!card) return false;

    this._settled.add(cardId);
    const action = getActionForDirection(direction);
    this.onSwipe(direction, card);
    this._announcer.announce(`${ACTION_LABELS[action] || action} ${card.title || cardId}`);

    if (this.effects?.flyOff) {
      this.effects.flyOff(cardId, direction);
    }

    const finish = () => {
      this.onCardLeftScreen(cardId);
      this.cards = this.cards.filter((c) => c.id !== cardId);
      this._store = new VirtualizedDeck(this.cards, {
        lowWatermark: this.config.lowWatermark,
        onNeedMore: (remaining) => this.onNeedMore(remaining),
      });
      const remaining = this.cards.length;
      if (this.config.lowWatermark !== undefined && remaining <= this.config.lowWatermark) {
        this.onNeedMore(remaining);
      }
      this._state = 'idle';
    };

    this._runFrame(finish);
    return true;
  }

  appendPage(cards) {
    this.cards.push(...cards);
    this._store.append(cards);
  }

  getVisibleWindow() {
    return this.virtualizer.getWindow(this.cards.length, this.anchor);
  }
}
