/**
 * Canonical TypeScript contract for the swipe-ui package (Task Sheet C).
 *
 * The runtime modules are implemented as JSDoc-typed JavaScript so the
 * scaffold runs on any Node 16+ runtime without a build step. Every JSDoc
 * type in `src/*.js` mirrors one of these declarations 1:1, and the package
 * ships a `tsconfig.json` with `checkJs` enabled so the types are verifiable
 * with `tsc` wherever the TypeScript toolchain is available.
 *
 * Clean-room implementation: no code was copied from any third-party
 * repository (including GPL-licensed swipe-deck projects). Only public API
 * semantics were consulted, and those are cited in comments.
 */

/** A single research paper rendered as a swipeable card. */
export interface PaperCard {
  /** Stable unique identifier (e.g. arXiv id + version). */
  id: string;
  title: string;
  /** Ordered author display names. */
  authors: string[];
  /** Plain-text abstract shown on the card back / detail sheet. */
  abstract: string;
  /** arXiv identifier, e.g. "2601.01234v1". */
  arxivId?: string;
  /** ISO-8601 publication timestamp. */
  publishedAt?: string;
  /** arXiv categories, e.g. ["cs.LG", "cs.CL"]. */
  categories?: string[];
  /** Resolved repository URL, when the paper links code. */
  codeUrl?: string;
  /** SPDX license expression of the linked repo, when known. */
  license?: string;
  /** Citations-per-day velocity from Semantic Scholar / OpenAlex enrichment. */
  citationVelocity?: number;
}

/**
 * Swipe directions in screen coordinates (+x right, +y down).
 * `down` is intentionally unmapped to an action: a downward drag springs back.
 */
export type SwipeDirection = 'left' | 'right' | 'up' | 'down';

/** User-level actions produced by the documented gesture map. */
export type SwipeAction = 'like' | 'dismiss' | 'save';

/**
 * Canonical gesture -> action map. `down` maps to `null` (spring back),
 * upholding the Material Design 3 single-primary-action-per-card rule.
 */
export type GestureActionMap = Record<SwipeDirection, SwipeAction | null>;

/**
 * Callback semantics follow react-tinder-card's public API [6]:
 * https://github.com/3DJakob/react-tinder-card
 *
 * - `onSwipe(direction, card)` fires once when a swipe gesture commits
 *   (threshold crossed on release, or triggered via keyboard/button).
 * - `onCardLeftScreen(cardId)` fires once after the exit animation completes
 *   and the card has been removed from the DOM window.
 * Ordering is always: onSwipe -> (exit animation) -> onCardLeftScreen.
 */
export interface SwipeCallbacks {
  onSwipe?: (direction: SwipeDirection, card: PaperCard) => void;
  onCardLeftScreen?: (cardId: string) => void;
  /** Tap gesture: opens the detail sheet instead of swiping. */
  onExpand?: (card: PaperCard) => void;
  /** Infinite scroll: deck is running low; host should append more cards. */
  onNeedMore?: (remaining: number) => void;
}

/** Pointer sample used by the gesture classifier. */
export interface DragSample {
  /** Horizontal displacement in px (+x right). */
  dx: number;
  /** Vertical displacement in px (+y down). */
  dy: number;
  /** Elapsed press time in ms. */
  dtMs: number;
}

export type GestureKind = 'swipe' | 'tap' | 'none';

/** Result of classifying a pointer gesture (pure function, fully tested). */
export interface ClassifiedGesture {
  kind: GestureKind;
  direction?: SwipeDirection;
  /** Present when kind === 'none' (e.g. 'below-threshold'). */
  reason?: string;
}

/** Tunables for the deck; all have safe defaults. */
export interface DeckConfig {
  /**
   * Max cards mounted in the DOM at once. Default 30.
   * ANTI-GAMING: hard ceiling (HARD_DOM_CAP). Callers may request fewer
   * (e.g. 10 on constrained devices) but never more; larger values are
   * clamped, so MP-Q1 cannot be configured away.
   */
  maxDomCards?: number;
  /** Remaining-card count that triggers onNeedMore. Default 5. */
  lowWatermark?: number;
  /** Swipe commit distance in px. Default 100. */
  swipeThresholdPx?: number;
  /** 'smooth' uses rAF animation; 'instant' completes synchronously (tests). */
  animation?: 'smooth' | 'instant';
  /** Injectable clock (tests). */
  now?: () => number;
}

/** The slice of cards currently allowed in the DOM. */
export interface RenderWindow {
  cards: PaperCard[];
  /** Invariant: cards.length <= maxDomCards. */
  domNodeCount: number;
  totalRemaining: number;
}
