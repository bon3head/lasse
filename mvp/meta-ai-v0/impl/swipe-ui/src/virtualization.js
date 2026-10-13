export const HARD_DOM_CAP = 30;
export const MAX_DOM_CARDS = HARD_DOM_CAP;

// Holds the whole feed; only the first `cap` cards are ever mounted.
export class VirtualizedDeck {
  constructor(cards = [], { maxDomCards = MAX_DOM_CARDS, lowWatermark = 5, onNeedMore } = {}) {
    this.cards = [...cards];
    this.cap = Math.max(1, Math.min(maxDomCards, HARD_DOM_CAP));
    this.lowWatermark = lowWatermark;
    this.onNeedMore = onNeedMore;
    this.recycled = [];
    this.lastNotified = null;
  }

  get size() {
    return this.cards.length;
  }

  get domNodeCount() {
    return Math.min(this.cards.length, this.cap);
  }

  getWindow() {
    return this.cards.slice(0, this.cap);
  }

  peek() {
    return this.cards[0];
  }

  shift() {
    const card = this.cards.shift();
    if (card) this.recycled.push(card.id);
    if (this.size <= this.lowWatermark && this.size !== this.lastNotified) {
      this.lastNotified = this.size;
      if (this.onNeedMore) this.onNeedMore(this.size);
    }
    return card;
  }

  append(cards) {
    this.cards.push(...cards);
    this.lastNotified = null;
  }

  drainRecycledIds() {
    return this.recycled.splice(0);
  }
}
