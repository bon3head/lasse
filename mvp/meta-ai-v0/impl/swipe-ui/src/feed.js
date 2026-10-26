import { SwipeDeck } from './SwipeDeck.js';
import { designTokens } from './designTokens.js';
import { prefersReducedMotion } from './accessibility.js';
import { V2_ACTIONS, v2ActionForDirection, v2ActionForInput } from './gestures.js';

// U3 API: GET /api/feed?user&seed -> {cards}, POST /api/feedback {user, arxiv_id, signal}.
const SIGNALS = Object.freeze({ like: 'like', dismiss: 'dislike', save: 'save' });

export class Feed {
  // Only LINKED cards carry a code artifact (U3 Card.code_status).
  static hasCode(card) {
    return card.code_status === 'LINKED';
  }

  // RECSYS_SPEC L54 ruling: a code artifact whose license blocks use is filtered; no code passes.
  static passesLicense(card) {
    return !Feed.hasCode(card) || (card.license != null && card.license.state !== 'block');
  }

  // What a card may show about its code: the gate chip, the clean-room notice, and copy actions.
  static codeView(card) {
    if (!Feed.hasCode(card)) return { noCodeFlag: 'No code linked', chip: null, notice: null, copyActions: [] };
    const { license } = card;
    return {
      noCodeFlag: null,
      chip: { label: license.chip.label, state: license.state },
      repo: card.repo,
      url: card.code_url,
      notice: license.clean_room_notice_required
        ? `Clean-room only: ${license.license_name} is copyleft. Do not copy code from ${card.repo} into proprietary code; use it as a dependency or reimplement from the paper.`
        : null,
      copyActions: license.code_actions_enabled ? [{ label: 'Copy clone command', text: `git clone ${card.code_url}.git` }] : [],
    };
  }

  static toDeckCards(apiCards) {
    return apiCards.filter(Feed.passesLicense).map((card) => ({ ...card, id: card.arxiv_id }));
  }

  static async page(api, user, seed) {
    const response = await fetch(`${api}/api/feed?user=${encodeURIComponent(user)}&seed=${seed}`);
    if (!response.ok) throw new Error(`feed ${response.status}`);
    return Feed.toDeckCards((await response.json()).cards);
  }

  static async send(api, user, arxivId, action) {
    const response = await fetch(`${api}/api/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user, arxiv_id: arxivId, signal: SIGNALS[action] }),
    });
    if (!response.ok) throw new Error(`feedback ${response.status}`);
  }
}

// ---------------------------------------------------------------------------
// v2 feed screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags, hash, params}.
// Optional ctx hooks for tests and screenshots: fetch, animation ('instant'), newId.
// ---------------------------------------------------------------------------
export const EXPLORE_LABEL = 'Exploring outside your usual topics';
export const EMPTY_TITLE = 'No more papers right now';
export const EVENTS_PATH = '/api/v2/events';
export const UNDO_PATH = '/api/v2/events/undo';

const V2_LABELS = Object.freeze({
  like: 'Like this paper',
  dislike: 'Dislike this paper',
  save: 'Save to library',
  skip: 'Skip this paper',
  undo: 'Undo last action',
});
const BUTTONS = Object.freeze([
  { action: 'undo', text: 'Undo' },
  { action: 'dislike', text: 'Dislike' },
  { action: 'skip', text: 'Skip' },
  { action: 'save', text: 'Save' },
  { action: 'like', text: 'Like' },
]);
const FLY_VECTORS = Object.freeze({ right: [1.5, 0], left: [-1.5, 0], up: [0, -1.5], down: [0, 1.5] });
const DIRECTION_FOR_ACTION = Object.freeze({ like: 'right', dislike: 'left', save: 'up', skip: 'down' });

export function escapeHtml(value) {
  return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// The POST requests one action makes. Always exactly one for an acting input, none otherwise.
export function requestsForAction(action, { feedId, card, eventId } = {}) {
  if (action === 'undo') return [{ method: 'POST', path: UNDO_PATH, body: { feed_id: feedId } }];
  if (!V2_ACTIONS.includes(action)) return [];
  return [{
    method: 'POST',
    path: EVENTS_PATH,
    body: { event_id: eventId, paper_id: card?.id, action, feed_id: feedId, rank: card?.rank },
  }];
}

export function toV2DeckCards(apiCards) {
  return apiCards.map((card) => ({ ...card, id: card.paper.id, title: card.paper.title }));
}

export function renderCard(card) {
  const { paper } = card;
  const authors = paper.authors.length > 3 ? `${paper.authors.slice(0, 3).join(', ')} et al.` : paper.authors.join(', ');
  const explore = card.is_explore ? `<p class="c2-explore" data-role="explore-label">${EXPLORE_LABEL}</p>` : '';
  let code;
  if (card.repo) {
    const { license } = card.repo;
    const chipClass = license.state === 'allow' || license.state === 'flag' ? license.state : 'block';
    code = `<span class="c2-chip ${chipClass}" data-role="license-chip" title="${escapeHtml(license.chip.tooltip)}">${escapeHtml(license.chip.label)}</span>`
      + `<a href="${escapeHtml(card.repo.url)}" target="_blank" rel="noopener">${escapeHtml(card.repo.id)}</a>`;
  } else {
    code = '<span class="c2-chip nocode" data-role="license-chip">No code linked</span>';
  }
  return `<article class="c2-card" data-id="${escapeHtml(card.id)}" data-rank="${card.rank}">`
    + '<span class="c2-overlay" data-role="overlay"></span>'
    + `${explore}<h2>${escapeHtml(paper.title)}</h2>`
    + `<p class="c2-meta">${escapeHtml(authors)}</p>`
    + `<p class="c2-meta">arXiv:${escapeHtml(paper.id)} · ${escapeHtml(paper.categories.join(' '))}</p>`
    + `<p class="c2-abstract">${escapeHtml(paper.abstract)}</p>`
    + `<div class="c2-code">${code}</div></article>`;
}

const STYLE = `<style>
.c2-feed { display: grid; justify-items: center; gap: var(--space-md); padding: var(--space-lg) var(--space-md); }
.c2-feed h1 { margin: 0; font-size: var(--font-title); }
.c2-status, .c2-notice { margin: 0; color: var(--color-textMuted); font-size: var(--font-small); }
.c2-notice { color: var(--chip-block-fg); }
.c2-deck { position: relative; width: min(100%, var(--card-width)); height: var(--card-height); outline-offset: var(--space-xs); }
.c2-deck:focus-visible { outline: var(--space-xs) solid var(--color-accent); border-radius: var(--card-radius); }
.c2-card { position: absolute; inset: 0; display: flex; flex-direction: column; gap: var(--space-sm); padding: var(--space-lg);
  background: var(--color-surface); border: var(--space-line) solid var(--color-outline); border-radius: var(--card-radius);
  overflow: hidden; touch-action: none; user-select: none; }
.c2-card:not(:first-child) { visibility: hidden; }
.c2-card.flying { transition: transform var(--fly-off-ms) ease-in; }
.c2-card h2 { margin: 0; font-size: var(--font-title); line-height: 1.25; }
.c2-meta { margin: 0; color: var(--color-textMuted); font-size: var(--font-small); }
.c2-abstract { margin: 0; overflow: hidden; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 9; }
.c2-explore { margin: 0; padding: var(--space-xs) var(--space-sm); width: fit-content; border-radius: var(--chip-radius);
  font-size: var(--font-small); font-weight: 600; color: var(--chip-flag-fg); background: var(--chip-flag-bg); }
.c2-code { margin-top: auto; display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-sm); font-size: var(--font-small); }
.c2-chip { padding: var(--space-xs) var(--space-sm); border-radius: var(--chip-radius); font-weight: 600; }
.c2-chip.allow { color: var(--chip-allow-fg); background: var(--chip-allow-bg); }
.c2-chip.flag { color: var(--chip-flag-fg); background: var(--chip-flag-bg); }
.c2-chip.block { color: var(--chip-block-fg); background: var(--chip-block-bg); }
.c2-chip.nocode { color: var(--chip-nocode-fg); background: var(--chip-nocode-bg); }
.c2-overlay { position: absolute; top: var(--space-md); right: var(--space-md); padding: var(--space-xs) var(--space-sm);
  border-radius: var(--chip-radius); color: var(--color-onAccent); background: var(--color-accent); }
.c2-overlay:empty { display: none; }
.c2-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--space-sm); }
.c2-actions button, .c2-panel button { min-width: 44px; min-height: 44px; padding: var(--space-sm) var(--space-md); border: 0;
  border-radius: var(--chip-radius); background: var(--color-accent); color: var(--color-onAccent); font: inherit; cursor: pointer; }
.c2-actions button:disabled { background: var(--color-outline); cursor: default; }
.c2-actions button:focus-visible, .c2-panel button:focus-visible { outline: var(--space-xs) solid var(--color-text); outline-offset: var(--space-xs); }
.c2-panel { width: min(100%, var(--card-width)); padding: var(--space-lg); background: var(--color-surface);
  border-radius: var(--card-radius); text-align: center; display: grid; gap: var(--space-md); justify-items: center; }
.c2-panel h2 { margin: 0; font-size: var(--font-title); }
.c2-panel p { margin: 0; color: var(--color-textMuted); }
.c2-panel .c2-buttons { display: flex; gap: var(--space-sm); flex-wrap: wrap; justify-content: center; }
.c2-sr-only { position: absolute; width: var(--space-line); height: var(--space-line); overflow: hidden; clip-path: inset(50%); }
</style>`;

function renderButtons(view) {
  return BUTTONS.map(({ action, text }) => {
    const disabled = action === 'undo' && view.history.length === 0 ? ' disabled' : '';
    return `<button type="button" data-action="${action}" aria-label="${V2_LABELS[action]}"${disabled}>${text}</button>`;
  }).join('');
}

function renderNotice(view) {
  return view.notice ? `<p class="c2-notice" role="alert" data-role="notice">${escapeHtml(view.notice)}</p>` : '';
}

export function renderFeed(view) {
  const live = `<div class="c2-sr-only" id="c2-live" role="status" aria-live="polite"></div>`;
  if (view.phase === 'loading') {
    return `${STYLE}<section class="c2-feed" data-screen="feed" data-state="loading" role="status"><p class="c2-status">Loading your feed…</p></section>`;
  }
  if (view.phase === 'error') {
    return `${STYLE}<section class="c2-feed" data-screen="feed" data-state="error"><div class="c2-panel" role="alert">`
      + `<h2>Something went wrong</h2><p>${escapeHtml(view.error)}</p>`
      + '<div class="c2-buttons"><button type="button" data-action="retry">Retry</button></div></div></section>';
  }
  if (view.phase === 'empty') {
    const undo = view.history.length > 0 ? `<button type="button" data-action="undo" aria-label="${V2_LABELS.undo}">Undo</button>` : '';
    return `${STYLE}<section class="c2-feed" data-screen="feed" data-state="empty"><div class="c2-panel">`
      + `<h2>${EMPTY_TITLE}</h2><p>Check back soon, or refresh to look again.</p>${renderNotice(view)}`
      + `<div class="c2-buttons">${undo}<button type="button" data-action="refresh">Refresh</button>`
      + `<button type="button" data-action="settings">Settings</button></div></div>${live}</section>`;
  }
  const top = view.deck.getTopCard();
  const cards = view.deck.getWindow().map(renderCard).join('');
  const position = `Paper ${view.seen + 1} of ${view.seen + view.deck.size()}: ${top.title}`;
  return `${STYLE}<section class="c2-feed" data-screen="feed" data-state="normal">`
    + '<h1>Your feed</h1>'
    + `<p class="c2-status" data-role="position">${escapeHtml(position)}</p>${renderNotice(view)}`
    + '<div class="c2-deck" data-role="deck" tabindex="0" role="region" '
    + 'aria-label="Paper deck. Right arrow likes, left arrow dislikes, up arrow saves, down arrow skips, U undoes, Enter shows details.">'
    + `${cards}</div><div class="c2-actions" role="group" aria-label="Paper actions">${renderButtons(view)}</div>${live}</section>`;
}

function describe(err) {
  return /^The server answered/.test(err?.message) ? err.message : 'The server could not be reached.';
}

function defaultNewId() {
  const c = globalThis.crypto;
  if (c && typeof c.randomUUID === 'function') return c.randomUUID();
  return 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(Math.random() * 16).toString(16));
}

export function mount(rootEl, ctx = {}) {
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const base = String(ctx.api2 || '').replace(/\/+$/, '');
  const newId = ctx.newId || defaultNewId;
  const hasDom = typeof rootEl.querySelector === 'function';
  const view = {
    phase: 'loading', error: '', notice: '', feed: null, deck: null, history: [], seen: 0, live: '',
  };
  const leaving = new Map();
  const retryIds = new Map();
  let busy = false;
  let destroyed = false;
  let loadToken = 0;
  let liveTimer = null;
  const idle = { promise: Promise.resolve() };
  const announcer = { messages: [], announce(message) { this.messages.push(message); view.live = message; } };

  const nodeFor = (id) => (hasDom ? rootEl.querySelector(`[data-id="${String(id).replace(/["\\]/g, '\\$&')}"]`) : null);

  function captureFocus() {
    const active = globalThis.document?.activeElement;
    if (!hasDom || !active || !rootEl.contains?.(active)) return null;
    return { role: active.dataset?.role ?? null, action: active.dataset?.action ?? null };
  }

  function restoreFocus(key) {
    if (!key) return;
    const selector = key.action ? `[data-action="${key.action}"]` : key.role ? `[data-role="${key.role}"]` : null;
    const node = selector ? rootEl.querySelector(selector) : null;
    if (node && !node.disabled) node.focus();
  }

  function paint() {
    if (destroyed) return;
    const focus = captureFocus();
    rootEl.innerHTML = renderFeed(view);
    restoreFocus(focus);
    if (hasDom && view.live) {
      clearTimeout(liveTimer);
      const message = view.live;
      liveTimer = setTimeout(() => {
        const region = rootEl.querySelector('#c2-live');
        if (region) region.textContent = message;
      }, 50);
    }
  }

  const effects = {
    applyDragTransform(id, dx, dy, rotation, overlay) {
      const node = nodeFor(id);
      if (!node) return;
      node.style.transform = `translate(${dx}px, ${dy}px) rotate(${rotation}deg)`;
      node.querySelector('[data-role="overlay"]').textContent = overlay ? (V2_LABELS[overlay] ?? overlay) : '';
    },
    clearDragTransform(id) {
      const node = nodeFor(id);
      if (!node) return;
      node.style.transform = '';
      node.querySelector('[data-role="overlay"]').textContent = '';
    },
    flyOff(id, direction) {
      const node = nodeFor(id);
      if (!node || prefersReducedMotion()) return undefined;
      const [x, y] = FLY_VECTORS[direction] || FLY_VECTORS.up;
      node.classList.add('flying');
      node.style.transform = `translate(${x * globalThis.innerWidth}px, ${y * globalThis.innerHeight}px)`;
      return new Promise((resolve) => setTimeout(resolve, designTokens.motion.flyOffMs));
    },
    removeCard() {},
    reconcile() {
      if (view.deck && view.deck.size() === 0) view.phase = 'empty';
      else if (view.phase === 'empty' && view.deck && view.deck.size() > 0) view.phase = 'ready';
      paint();
    },
  };

  async function request(path, init) {
    const res = await doFetch(`${base}${path}`, init);
    if (!res.ok) throw new Error(`The server answered ${res.status}.`);
    return res.json();
  }

  function post(plan) {
    return request(plan.path, {
      method: plan.method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(plan.body),
    });
  }

  function begin(work) {
    busy = true;
    const run = (async () => {
      try {
        await work();
      } finally {
        busy = false;
        paint();
      }
    })();
    idle.promise = run;
    return run;
  }

  function record(card, action) {
    const key = `${card.id}:${action}`;
    const eventId = retryIds.get(key) || newId();
    const [plan] = requestsForAction(action, { feedId: view.feed.feed_id, card, eventId });
    const left = {};
    left.promise = new Promise((resolve) => { left.resolve = resolve; });
    leaving.set(card.id, left);
    view.history.push({ card, action });
    view.notice = '';
    begin(async () => {
      try {
        await post(plan);
        retryIds.delete(key);
      } catch (err) {
        retryIds.set(key, eventId);
        await left.promise;
        view.history = view.history.filter((entry) => entry.card.id !== card.id || entry.action !== action);
        view.notice = `Could not save that action. ${describe(err)} The paper is back on top.`;
        view.phase = 'ready';
        view.seen = Math.max(0, view.seen - 1);
        view.deck.restoreCard(card);
      }
    });
  }

  function onCardLeftScreen(id) {
    view.seen += 1;
    leaving.get(id)?.resolve();
  }

  function buildDeck(cards) {
    const created = new SwipeDeck({
      cards,
      config: {
        animation: ctx.animation || (prefersReducedMotion() ? 'instant' : 'smooth'),
        canAct: () => !busy && !destroyed,
      },
      effects,
      announcer,
      actionForDirection: v2ActionForDirection,
      actionLabels: V2_LABELS,
      onSwipe: (_direction, card, action) => record(card, action),
      onCardLeftScreen,
      onExpand: (card) => openDetail(card),
    });
    view.deck = created;
    return created;
  }

  function openDetail(card) {
    const hash = `#/detail/${encodeURIComponent(card.id)}`;
    if (ctx.navigate) ctx.navigate(hash);
    else if (globalThis.location) globalThis.location.hash = hash;
  }

  function act(action, direction) {
    if (destroyed || view.phase !== 'ready' || !view.deck) return false;
    if (action === 'undo') return undo();
    return view.deck.commitAction(action, direction || DIRECTION_FOR_ACTION[action]);
  }

  function undo() {
    if (busy || destroyed || view.history.length === 0) return false;
    if (view.deck && view.deck.getState() !== 'idle') return false;
    const plan = requestsForAction('undo', { feedId: view.feed.feed_id })[0];
    view.notice = '';
    begin(async () => {
      try {
        const result = await post(plan);
        const pid = result.undone?.paper_id;
        let index = -1;
        for (let i = view.history.length - 1; i >= 0; i -= 1) {
          if (!pid || view.history[i].card.id === pid) { index = i; break; }
        }
        if (index < 0) index = view.history.length - 1;
        const [entry] = view.history.splice(index, 1);
        view.seen = Math.max(0, view.seen - 1);
        if (view.phase === 'empty') view.phase = 'ready';
        view.deck.restoreCard(entry.card);
        announcer.announce(`${V2_LABELS.undo}: ${entry.card.title}`);
      } catch (err) {
        view.notice = `Could not undo. ${describe(err)}`;
      }
    });
    return true;
  }

  async function load() {
    const mine = ++loadToken;
    view.phase = 'loading';
    view.notice = '';
    view.history = [];
    view.seen = 0;
    paint();
    try {
      const data = await request('/api/v2/feed');
      if (destroyed || mine !== loadToken) return;
      view.feed = data.feed;
      const cards = toV2DeckCards(data.cards);
      buildDeck(cards);
      view.phase = cards.length === 0 ? 'empty' : 'ready';
    } catch (err) {
      if (destroyed || mine !== loadToken) return;
      view.error = describe(err);
      view.phase = 'error';
    }
    paint();
  }

  const onClick = (event) => {
    const target = event.target?.closest ? event.target.closest('[data-action]') : null;
    if (!target || target.disabled) return;
    const { action } = target.dataset;
    if (action === 'retry' || action === 'refresh') {
      event.preventDefault?.();
      load();
    } else if (action === 'settings') {
      if (ctx.navigate) ctx.navigate('#/settings');
    } else if (V2_ACTIONS.includes(action)) {
      if (view.phase === 'empty' && action === 'undo') undo();
      else act(action);
    }
  };

  const onKeyDown = (event) => {
    if (view.phase !== 'ready' || !view.deck) return;
    const inDeck = event.target?.closest ? event.target.closest('[data-role="deck"]') : null;
    if (!inDeck) return;
    const action = v2ActionForInput({ type: 'key', value: event.key });
    if (!action) return;
    const done = action === 'expand' ? view.deck.expand(view.deck.getTopCard()) : act(action);
    if (done) event.preventDefault?.();
  };

  const onPointerDown = (event) => {
    const { deck } = view;
    if (view.phase !== 'ready' || !deck || !event.target?.closest) return;
    if (event.target.closest('a, button')) return;
    const node = event.target.closest('.c2-card');
    if (!node || !deck.pointerDown(node.dataset.id, event.clientX, event.clientY, event.timeStamp)) return;
    node.setPointerCapture?.(event.pointerId);
  };
  const onPointerMove = (event) => view.deck?.pointerMove(event.clientX, event.clientY);
  const onPointerUp = (event) => view.deck?.pointerUp(event.clientX, event.clientY, event.timeStamp);
  const onPointerCancel = (event) => view.deck?.pointerUp(event.clientX, event.clientY, Infinity);

  rootEl.addEventListener('click', onClick);
  rootEl.addEventListener('keydown', onKeyDown);
  rootEl.addEventListener('pointerdown', onPointerDown);
  rootEl.addEventListener('pointermove', onPointerMove);
  rootEl.addEventListener('pointerup', onPointerUp);
  rootEl.addEventListener('pointercancel', onPointerCancel);

  return {
    ready: load(),
    reload: load,
    act,
    undo,
    settled: () => idle.promise,
    getView: () => view,
    getDeck: () => view.deck,
    destroy() {
      destroyed = true;
      clearTimeout(liveTimer);
      for (const [type, fn] of [
        ['click', onClick], ['keydown', onKeyDown], ['pointerdown', onPointerDown],
        ['pointermove', onPointerMove], ['pointerup', onPointerUp], ['pointercancel', onPointerCancel],
      ]) rootEl.removeEventListener?.(type, fn);
    },
  };
}
