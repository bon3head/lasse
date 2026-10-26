import { SwipeDeck } from './SwipeDeck.js';
import { Feed } from './feed.js';
import { cssVariables, designTokens } from './designTokens.js';
import { createLiveAnnouncer, describeCardPosition, prefersReducedMotion } from './accessibility.js';
import { getActionForDirection } from './gestures.js';

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

export function codeRow(card) {
  const view = Feed.codeView(card);
  const row = el('div', 'code');
  if (view.noCodeFlag) {
    row.append(el('span', 'chip nocode', view.noCodeFlag));
    return row;
  }
  const link = el('a', '', view.repo);
  link.href = view.url;
  link.target = '_blank';
  link.rel = 'noopener';
  row.append(el('span', `chip ${view.chip.state}`, view.chip.label), link);
  for (const action of view.copyActions) {
    const button = el('button', 'copy', action.label);
    button.type = 'button';
    button.addEventListener('click', () => navigator.clipboard.writeText(action.text));
    row.append(button);
  }
  if (view.notice) row.append(el('p', 'notice', view.notice));
  return row;
}

// ---------------------------------------------------------------------------
// v2 router (behind the ui_v2 flag). Contract: each route module exports
// mount(rootEl, ctx) with ctx = {api2, userId, navigate(hash), flags}.
// ---------------------------------------------------------------------------
export const DEFAULT_API2 = 'http://127.0.0.1:8001';
export const USER_ID = 'local';

export const ROUTES = Object.freeze([
  { name: 'onboarding', pattern: /^#\/onboarding$/, module: './onboarding/index.js' },
  { name: 'feed', pattern: /^#\/feed$/, module: './feed.js' },
  { name: 'library', pattern: /^#\/library$/, module: './library/index.js' },
  { name: 'detail', pattern: /^#\/detail\/(.+)$/, module: './detail/index.js' },
  { name: 'settings', pattern: /^#\/settings$/, module: './settings/index.js' },
  { name: 'handoff', pattern: /^#\/handoff\/(.+)$/, module: './handoff/index.js' },
]);

// Dynamic import needs a literal relative to this file, so the specifiers above resolve here.
const defaultImport = (specifier) => import(specifier);

export function matchRoute(hash) {
  const clean = String(hash || '').split('?')[0];
  for (const route of ROUTES) {
    const m = route.pattern.exec(clean);
    if (m) return { route, params: m[1] === undefined ? {} : { id: safeDecode(m[1]) } };
  }
  return null;
}

function safeDecode(value) {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function escapeHtml(value) {
  return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

export function renderPlaceholder(title, message) {
  return `<div class="v2-placeholder" data-state="placeholder" role="status"><h1>${escapeHtml(title)}</h1>`
    + `<p>${escapeHtml(message)}</p><p><a href="#/feed">Go to the feed</a></p></div>`;
}

function renderRouterError(message) {
  return '<div class="v2-placeholder" data-state="error" role="alert"><h1>Something went wrong</h1>'
    + `<p>${escapeHtml(message)}</p><button type="button" data-router-action="retry">Retry</button></div>`;
}

export async function loadFlags(api2, doFetch = (...a) => globalThis.fetch(...a), timeoutMs = 1500) {
  const controller = typeof AbortController === 'function' ? new AbortController() : null;
  const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
  try {
    const res = await doFetch(`${api2.replace(/\/+$/, '')}/api/v2/flags`, controller ? { signal: controller.signal } : undefined);
    if (!res.ok) return { ui_v2: false };
    const flags = await res.json();
    return flags && typeof flags === 'object' ? flags : { ui_v2: false };
  } catch {
    return { ui_v2: false };
  } finally {
    if (timer) clearTimeout(timer);
  }
}

export function createRouter({
  rootEl, api2 = DEFAULT_API2, userId = USER_ID, flags = { ui_v2: true },
  fetch: doFetch = (...a) => globalThis.fetch(...a),
  importModule = defaultImport,
  getHash = () => globalThis.location.hash,
  setHash = (hash) => { globalThis.location.hash = hash; },
}) {
  let token = 0;
  let current = null;
  let handle = null;
  let hasProfile = false;
  const base = api2.replace(/\/+$/, '');

  function teardown() {
    try {
      handle?.destroy?.();
    } catch {
      // A module failing to clean up must not block the next screen.
    }
    handle = null;
  }

  function show(html) {
    teardown();
    rootEl.innerHTML = html;
  }

  async function profileExists() {
    if (hasProfile) return 'yes';
    const res = await doFetch(`${base}/api/v2/profile`);
    if (res.status === 404) return 'no';
    if (!res.ok) throw new Error(`The server answered ${res.status}.`);
    hasProfile = true;
    return 'yes';
  }

  function navigate(hash) {
    if (hash === getHash()) return render({ force: true });
    setHash(hash);
    return render();
  }

  async function render({ force = false } = {}) {
    const hash = getHash();
    if (!force && current === hash) return undefined;
    const mine = ++token;
    current = hash;
    const found = matchRoute(hash);
    if (!found || found.route.name !== 'onboarding') {
      let state;
      try {
        state = await profileExists();
      } catch (err) {
        if (mine !== token) return undefined;
        const detail = /^The server answered/.test(err.message) ? err.message : 'The server could not be reached.';
        current = null;
        show(renderRouterError(detail));
        return undefined;
      }
      if (mine !== token) return undefined;
      if (state === 'no') {
        setHash('#/onboarding');
        return render({ force: true });
      }
      if (!found) {
        if (hash === '' || hash === '#' || hash === '#/') {
          setHash('#/feed');
          return render({ force: true });
        }
        show(renderPlaceholder('Page not found', `There is no screen at ${hash}.`));
        return undefined;
      }
    }
    return mountRoute(found, hash, mine);
  }

  async function mountRoute(found, hash, mine) {
    const { route, params } = found;
    let mod;
    try {
      mod = await importModule(route.module);
    } catch {
      mod = null;
    }
    if (mine !== token) return undefined;
    if (!mod || typeof mod.mount !== 'function') {
      show(renderPlaceholder('Coming soon', `The ${route.name} screen is not built yet.`));
      return undefined;
    }
    show('');
    const ctx = { api2: base, userId, navigate, flags, hash, params };
    try {
      handle = mod.mount(rootEl, ctx) || null;
    } catch {
      show(renderPlaceholder('Something went wrong', `The ${route.name} screen could not start.`));
      return undefined;
    }
    if (String(rootEl.innerHTML).trim() === '') rootEl.innerHTML = renderPlaceholder('Loading', 'Loading this screen.');
    try {
      await handle?.ready;
    } catch {
      // The screen shows its own error state.
    }
    return handle;
  }

  const onClick = (event) => {
    const target = event.target?.closest ? event.target.closest('[data-router-action]') : null;
    if (target && target.dataset.routerAction === 'retry') render({ force: true });
  };
  rootEl.addEventListener?.('click', onClick);

  return {
    render,
    navigate,
    destroy() {
      token += 1;
      teardown();
      rootEl.removeEventListener?.('click', onClick);
    },
  };
}

async function startRouter(api2, flags) {
  const rootEl = document.getElementById('v2-root');
  const v1Root = document.querySelector('main');
  if (v1Root) v1Root.hidden = true;
  rootEl.hidden = false;
  for (const [name, value] of Object.entries(cssVariables())) document.documentElement.style.setProperty(name, value);
  const router = createRouter({ rootEl, api2, flags });
  window.addEventListener('hashchange', () => router.render());
  await router.render();
  return router;
}

async function boot() {
  const params = new URLSearchParams(location.search);
  const api2 = params.get('api2') || DEFAULT_API2;
  const flags = await loadFlags(api2);
  if (flags.ui_v2 === true) await startRouter(api2, flags);
  else startV1();
}

if (typeof document !== 'undefined') boot();

function startV1() {
  const params = new URLSearchParams(location.search);
  const api = params.get('api') || 'http://127.0.0.1:8000';
  const user = params.get('user') || 'justin';

  for (const [name, value] of Object.entries(cssVariables())) document.documentElement.style.setProperty(name, value);

  const deckEl = document.getElementById('deck');
  const statusEl = document.getElementById('status');
  const nodes = new Map();
  const seen = new Set();
  let seed = 0;
  let swiped = 0;
  let loading = false;

  function renderCard(card) {
    const node = el('article', 'card');
    node.dataset.id = card.id;
    const authors = card.authors.length > 3 ? `${card.authors.slice(0, 3).join(', ')} et al.` : card.authors.join(', ');
    const arxiv = el('a', '', `arXiv:${card.arxiv_id}`);
    arxiv.href = card.abs_url;
    arxiv.target = '_blank';
    arxiv.rel = 'noopener';
    const meta = el('p', 'meta');
    meta.append(arxiv, ` · ${card.categories.join(' ') || card.source}`);
    node.append(el('span', 'overlay'), el('h2', '', card.title), el('p', 'meta', authors), meta,
      el('p', 'abstract', card.abstract), codeRow(card));
    return node;
  }

  const effects = {
    applyDragTransform(id, dx, dy, rot, overlay) {
      const node = nodes.get(id);
      node.style.transform = `translate(${dx}px, ${dy}px) rotate(${rot}deg)`;
      node.querySelector('.overlay').textContent = overlay || '';
    },
    clearDragTransform(id) {
      const node = nodes.get(id);
      node.style.transform = '';
      node.querySelector('.overlay').textContent = '';
    },
    flyOff(id, direction) {
      const node = nodes.get(id);
      node.querySelector('.overlay').textContent = getActionForDirection(direction);
      if (prefersReducedMotion()) return undefined;
      const [x, y] = { right: [1.5, 0], left: [-1.5, 0], up: [0, -1.5] }[direction];
      node.classList.add('flying');
      node.style.transform = `translate(${x * innerWidth}px, ${y * innerHeight}px)`;
      return new Promise((resolve) => setTimeout(resolve, designTokens.motion.flyOffMs));
    },
    removeCard(id) {
      nodes.get(id).remove();
      nodes.delete(id);
    },
    reconcile(windowCards) {
      for (const card of windowCards) {
        if (!nodes.has(card.id)) {
          const node = renderCard(card);
          nodes.set(card.id, node);
          deckEl.append(node);
        }
      }
      const top = deck.getTopCard();
      statusEl.textContent = top
        ? describeCardPosition(swiped, swiped + deck.size(), top.title)
        : loading ? 'Loading more papers…' : 'No more papers right now.';
    },
  };

  const deck = new SwipeDeck({
    config: { animation: prefersReducedMotion() ? 'instant' : 'smooth' },
    effects,
    announcer: createLiveAnnouncer(document.getElementById('live')),
    onSwipe: (direction, card) => {
      Feed.send(api, user, card.arxiv_id, getActionForDirection(direction)).catch((e) => console.error(e));
    },
    onCardLeftScreen: () => {
      swiped += 1;
    },
    onExpand: (card) => nodes.get(card.id).classList.toggle('expanded'),
    onNeedMore: () => loadPage(),
  });

  async function loadPage() {
    if (loading) return;
    loading = true;
    try {
      const fresh = (await Feed.page(api, user, seed++)).filter((card) => !seen.has(card.id));
      fresh.forEach((card) => seen.add(card.id));
      loading = false;
      deck.appendPage(fresh);
    } catch (e) {
      loading = false;
      statusEl.textContent = `Could not reach the feed at ${api}.`;
      console.error(e);
    }
  }

  deckEl.addEventListener('pointerdown', (e) => {
    const node = e.target.closest('.card');
    if (e.target.closest('a, button') || !node || !deck.pointerDown(node.dataset.id, e.clientX, e.clientY, e.timeStamp)) return;
    node.setPointerCapture(e.pointerId);
  });
  deckEl.addEventListener('pointermove', (e) => deck.pointerMove(e.clientX, e.clientY, e.timeStamp));
  deckEl.addEventListener('pointerup', (e) => deck.pointerUp(e.clientX, e.clientY, e.timeStamp));
  deckEl.addEventListener('pointercancel', (e) => deck.pointerUp(e.clientX, e.clientY, Infinity));
  deckEl.addEventListener('keydown', (e) => {
    if (deck.keyAction(e.key)) e.preventDefault();
  });
  for (const button of document.querySelectorAll('[data-direction]')) {
    button.addEventListener('click', () => deck.swipeProgrammatically(button.dataset.direction));
  }

  loadPage();
}
