/**
 * Virtualized deck - MISSION-CRITICAL: HARD_DOM_CAP not hackable upward.
 * Throughput: only visible + overscan rendered. Infinite scroll without DOM leak.
 * Research: react-window / TanStack Virtual pattern - windowing for 60fps.
 */

// Hard ceiling - any config lower is allowed, higher is clamped. Frozen.
export const HARD_DOM_CAP = 30;
Object.freeze(HARD_DOM_CAP);

export class VirtualizedDeck {
  constructor({ domCap = 20, overscan = 5 } = {}) {
    // Not hackable: clamp to HARD_DOM_CAP, never exceed
    this.domCap = Math.min(Math.max(1, domCap), HARD_DOM_CAP);
    this.overscan = overscan;
    this._frozenConfig = Object.freeze({ domCap: this.domCap, overscan: this.overscan });
  }

  getConfig() { return this._frozenConfig; }

  getWindow(total, anchorIndex) {
    const half = Math.floor(this.domCap / 2);
    let start = Math.max(0, anchorIndex - half);
    let end = Math.min(total, start + this.domCap);
    // adjust start if near end
    start = Math.max(0, end - this.domCap);
    return { start, end, count: end - start };
  }

  shouldPrefetch(anchorIndex, total) {
    // Prefetch when within 3 cards of end - throughput optimization
    return total - anchorIndex <= 3;
  }
}
