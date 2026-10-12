export const HARD_DOM_CAP = 30;
export const MAX_DOM_CARDS = 30;
Object.freeze(HARD_DOM_CAP);
Object.freeze(MAX_DOM_CARDS);

export class VirtualizedDeck {
  constructor(feedOrOpts, opts = {}) {
    if (Array.isArray(feedOrOpts)) {
      this._feed = [...feedOrOpts];
      this._opts = opts || {};
      this._recycled = [];
      this._firedWatermarks = new Set();
      this.domCap = MAX_DOM_CARDS;
      return;
    }

    const options = feedOrOpts || {};
    this.domCap = Math.min(Math.max(1, options.domCap ?? 20), HARD_DOM_CAP);
    this.overscan = options.overscan ?? 5;
    this._frozenConfig = Object.freeze({ domCap: this.domCap, overscan: this.overscan });
    this._feed = null;
  }

  getConfig() {
    return this._frozenConfig;
  }

  get size() {
    return this._feed ? this._feed.length : 0;
  }

  get domNodeCount() {
    if (!this._feed) return 0;
    return Math.min(MAX_DOM_CARDS, this._feed.length);
  }

  getWindow(total, anchorIndex) {
    if (this._feed) {
      const n = this.domNodeCount;
      return this._feed.slice(0, n);
    }
    const half = Math.floor(this.domCap / 2);
    let start = Math.max(0, anchorIndex - half);
    let end = Math.min(total, start + this.domCap);
    start = Math.max(0, end - this.domCap);
    return { start, end, count: end - start };
  }

  shouldPrefetch(anchorIndex, total) {
    return total - anchorIndex <= 3;
  }

  shift() {
    const removed = this._feed.shift();
    if (removed?.id) this._recycled.push(removed.id);
    const remaining = this._feed.length;
    const { lowWatermark, onNeedMore } = this._opts;
    if (onNeedMore && lowWatermark !== undefined && remaining <= lowWatermark) {
      if (!this._firedWatermarks.has(remaining)) {
        this._firedWatermarks.add(remaining);
        onNeedMore(remaining);
      }
    }
    return removed;
  }

  peek() {
    return this._feed[0];
  }

  drainRecycledIds() {
    const ids = [...this._recycled];
    this._recycled = [];
    return ids;
  }

  append(items) {
    this._feed.push(...items);
  }
}
