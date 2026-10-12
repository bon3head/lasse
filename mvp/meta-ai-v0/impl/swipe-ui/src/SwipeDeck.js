import {
  classifyGesture,
  getActionForDirection,
  dragRotation,
} from './gestures.js';
import { VirtualizedDeck, MAX_DOM_CARDS, HARD_DOM_CAP } from './virtualization.js';
import { ACTION_LABELS, KEYBOARD_DIRECTION_MAP, createLiveAnnouncer } from './accessibility.js';

const VALID_COMMIT_DIRECTIONS = new Set(['left', 'right', 'up']);

export class SwipeDeck {
  static REJECTS_NESTED_SWIPEABLES = true;

  /**
   * @param {import('./types.ts').SwipeCallbacks & {
   *   cards?: import('./types.ts').PaperCard[];
   *   config?: import('./types.ts').DeckConfig;
   *   effects?: Record<string, Function>;
   * }} options
   */
  constructor(options = {}) {
    const {
      cards = [],
      config = {},
      effects = {},
      onSwipe,
      onCardLeftScreen,
      onExpand,
      onNeedMore,
    } = options;

    this._onSwipe = onSwipe || (() => {});
    this._onCardLeftScreen = onCardLeftScreen || (() => {});
    this._onExpand = onExpand || (() => {});
    this._onNeedMore = onNeedMore || (() => {});
    this._effects = effects;

    const requestedCap = config.maxDomCards ?? MAX_DOM_CARDS;
    const domCap = Math.min(Math.max(1, requestedCap), HARD_DOM_CAP);
    this._config = {
      animation: config.animation ?? 'smooth',
      lowWatermark: config.lowWatermark ?? 5,
      swipeThresholdPx: config.swipeThresholdPx ?? 100,
      maxDomCards: domCap,
      now: config.now ?? (() => Date.now()),
    };

    this._store = new VirtualizedDeck(cards, {
      lowWatermark: this._config.lowWatermark,
      onNeedMore: (n) => this._onNeedMore(n),
      domCap,
    });

    this._settled = new Set();
    this._state = 'idle';
    this._tracking = null;
    this._expandedCard = null;
    this._announcer = createLiveAnnouncer();
    this._lastNeedMoreAt = Infinity;
  }

  getState() {
    return this._state;
  }

  size() {
    return this._store.size;
  }

  getTopCard() {
    return this._store.peek();
  }

  getExpandedCard() {
    return this._expandedCard;
  }

  domNodeCount() {
    return this._store.domNodeCount;
  }

  getWindow() {
    return this._store.getWindow();
  }

  getCardAffordances() {
    return [{ kind: 'swipe', directions: ['left', 'right', 'up'] }];
  }

  registerSwipeableChild() {
    throw new Error('MP-Q2: nested swipeables are not allowed on a card');
  }

  /**
   * @param {import('./types.ts').PaperCard[]} page
   */
  appendPage(page) {
    this._store.append(page);
  }

  /**
   * @param {string} cardId
   * @param {number} x
   * @param {number} y
   * @param {number} [pointerId]
   */
  pointerDown(cardId, x, y, pointerId = 0) {
    if (this._tracking) return false;
    const top = this.getTopCard();
    if (!top || top.id !== cardId) return false;
    this._tracking = {
      cardId,
      startX: x,
      startY: y,
      pointerId,
      t0: this._config.now(),
    };
    this._state = 'dragging';
    return true;
  }

  pointerMove(x, y, dtMs) {
    if (!this._tracking) return;
    const top = this.getTopCard();
    if (!top) return;
    const dx = x - this._tracking.startX;
    const dy = y - this._tracking.startY;
    const rot = dragRotation(dx);
    const overlay = this._overlayForDelta(dx, dy);
    if (this._effects.applyDragTransform) {
      this._effects.applyDragTransform(top.id, dx, dy, rot, overlay);
    }
  }

  pointerUp(x, y, dtMs) {
    if (!this._tracking) return;
    const top = this.getTopCard();
    const dx = x - this._tracking.startX;
    const dy = y - this._tracking.startY;
    const elapsed = dtMs ?? this._config.now() - this._tracking.t0;
    this._tracking = null;
    this._state = 'idle';

    if (!top) return;

    if (this._effects.clearDragTransform) {
      this._effects.clearDragTransform(top.id);
    }

    const g = classifyGesture(dx, dy, elapsed);
    if (g.kind === 'tap') {
      this._expandedCard = top;
      this._onExpand(top);
      return;
    }
    if (g.kind === 'swipe' && g.direction === 'down') {
      return;
    }
    if (g.kind === 'swipe' && g.direction && VALID_COMMIT_DIRECTIONS.has(g.direction)) {
      this.commitSwipe(g.direction);
      return;
    }
    // spring back — no callbacks
  }

  _overlayForDelta(dx, dy) {
    const adx = Math.abs(dx);
    const ady = Math.abs(dy);
    if (adx >= ady) {
      return dx > 0 ? 'like' : 'dismiss';
    }
    return dy < 0 ? 'save' : null;
  }

  /**
   * @param {string} key
   */
  keyAction(key) {
    const mapped = KEYBOARD_DIRECTION_MAP[key];
    if (!mapped) return false;
    if (mapped === 'expand') {
      const top = this.getTopCard();
      if (!top) return false;
      this._expandedCard = top;
      this._onExpand(top);
      return true;
    }
    return this.commitSwipe(mapped);
  }

  /**
   * @param {import('./types.ts').SwipeDirection} direction
   */
  swipeProgrammatically(direction) {
    return this.commitSwipe(direction);
  }

  /**
   * @param {import('./types.ts').SwipeDirection} direction
   * @param {import('./types.ts').PaperCard} [optionalCard]
   */
  commitSwipe(direction, optionalCard) {
    if (!VALID_COMMIT_DIRECTIONS.has(direction)) {
      return false;
    }
    const action = getActionForDirection(direction);
    if (!action) return false;

    const top = this.getTopCard();
    if (!top) return false;

    const card = optionalCard ?? top;
    if (card.id !== top.id) return false;
    if (this._settled.has(card.id)) return false;

    this._settled.add(card.id);
    this._state = 'committing';

    this._onSwipe(direction, card);

    if (this._effects.flyOff) {
      this._effects.flyOff(card.id, direction);
    }

    const finish = () => {
      this._onCardLeftScreen(card.id);
      const label = ACTION_LABELS[action];
      if (label) this._announcer.announce(label);
      this._store.shift();
      this._maybeDeckNeedMore();
      if (this._effects.removeCard) {
        this._effects.removeCard(card.id);
      }
      if (this._effects.reconcile) {
        this._effects.reconcile(this._store.getWindow());
      }
      this._state = 'idle';
    };

    if (this._config.animation === 'instant') {
      finish();
    } else {
      requestAnimationFrame(finish);
    }

    return true;
  }

  _maybeDeckNeedMore() {
    const remaining = this._store.size;
    const wm = this._config.lowWatermark;
    if (remaining <= wm && remaining < this._lastNeedMoreAt) {
      this._lastNeedMoreAt = remaining;
      this._onNeedMore(remaining);
    }
  }
}
