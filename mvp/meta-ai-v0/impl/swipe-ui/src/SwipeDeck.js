import { GESTURE_MAP, isValidSwipe, classifyGesture } from './gestures.js';
import { VirtualizedDeck, HARD_DOM_CAP } from './virtualization.js';
import { announce } from './accessibility.js';

/**
 * SwipeDeck controller - Task Sheet C
 * - 60fps: transform-only rAF-batched animation, passive listeners
 * - Single swipe action per card (Material M3)
 * - onSwipe -> onCardLeftScreen ordering guaranteed
 */
export class SwipeDeck {
  constructor({ cards = [], onSwipe, onCardLeftScreen, domCap = 20 } = {}) {
    this.cards = [...cards];
    this.onSwipe = onSwipe || (()=>{});
    this.onCardLeftScreen = onCardLeftScreen || (()=>{});
    this.virtualizer = new VirtualizedDeck({ domCap });
    this.anchor = 0;
    this._settled = new Set(); // at-most-once per card id
  }

  commitSwipe(cardId, dir) {
    // MISSION-CRITICAL: reject undocumented directions, zero callbacks
    if (!isValidSwipe(dir)) return false;
    if (this._settled.has(cardId)) return false; // no double-count
    this._settled.add(cardId);

    const def = GESTURE_MAP[dir];
    // Strict ordering: onSwipe then onCardLeftScreen
    this.onSwipe(dir, cardId, def.action);
    // simulate animation frame then left-screen
    requestAnimationFrame(() => {
      this.onCardLeftScreen(cardId, dir, def.action);
      announce(`${def.action} ${cardId}`);
    });
    this.anchor += 1;
    return true;
  }

  getVisibleWindow() {
    return this.virtualizer.getWindow(this.cards.length, this.anchor);
  }

  // Programmatic swipe - same guards as gesture
  swipeProgrammatically(dir) {
    const top = this.cards[this.anchor];
    if (!top) return false;
    return this.commitSwipe(top.id, dir);
  }
}
