// C1 onboarding screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags}.
import {
  buildPayload, canFinish, initialState, searchPath, toggleSeed, toggleTopic, removeSeed,
} from './model.js';
import { renderEmpty, renderError, renderLoading, renderReady } from './render.js';

export * from './model.js';

const FOCUS_KEYS = ['action', 'id', 'topic'];

function captureFocus(rootEl) {
  const active = globalThis.document?.activeElement;
  if (!active || !rootEl.contains?.(active)) return null;
  const key = { elementId: active.id || null, data: {} };
  for (const k of FOCUS_KEYS) key.data[k] = active.dataset?.[k] ?? null;
  key.caret = active.selectionStart ?? null;
  return key;
}

function restoreFocus(rootEl, key) {
  if (!key || !rootEl.querySelector) return;
  let node = key.elementId ? rootEl.querySelector(`#${key.elementId}`) : null;
  if (!node && key.data.action) {
    node = [...rootEl.querySelectorAll('[data-action]')].find((n) => FOCUS_KEYS.every((k) => (n.dataset[k] ?? null) === key.data[k]));
  }
  if (!node || node.disabled) return;
  node.focus();
  if (key.caret != null && node.setSelectionRange) node.setSelectionRange(key.caret, key.caret);
}

function describe(err) {
  return /^The server answered/.test(err?.message) ? err.message : 'The server could not be reached.';
}

export function mount(rootEl, ctx = {}) {
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const base = String(ctx.api2 || '').replace(/\/+$/, '');
  const debounceMs = ctx.debounceMs ?? 250;
  let destroyed = false;
  let loadToken = 0;
  let searchToken = 0;
  let timer = null;
  const view = {
    phase: 'loading', topics: [], results: [], query: '', state: initialState(),
    searching: false, searchError: '', submitting: false, submitError: '', loadError: '',
  };

  function paint() {
    if (destroyed) return;
    const focus = captureFocus(rootEl);
    if (view.phase === 'loading') rootEl.innerHTML = renderLoading();
    else if (view.phase === 'error') rootEl.innerHTML = renderError(view.loadError);
    else if (view.phase === 'empty') rootEl.innerHTML = renderEmpty();
    else rootEl.innerHTML = renderReady(view);
    restoreFocus(rootEl, focus);
  }

  async function getJson(path) {
    const res = await doFetch(`${base}${path}`);
    if (!res.ok) throw new Error(`The server answered ${res.status}.`);
    return res.json();
  }

  async function load() {
    const mine = ++loadToken;
    view.phase = 'loading';
    paint();
    try {
      const [topics, found] = await Promise.all([getJson('/api/v2/topics'), getJson(searchPath('', []))]);
      if (destroyed || mine !== loadToken) return;
      view.topics = topics.topics;
      view.results = found.papers;
      view.query = '';
      view.phase = view.topics.length === 0 && view.results.length === 0 ? 'empty' : 'ready';
    } catch (err) {
      if (destroyed || mine !== loadToken) return;
      view.loadError = describe(err);
      view.phase = 'error';
    }
    paint();
  }

  async function search(query) {
    const mine = ++searchToken;
    view.query = query;
    view.searching = true;
    view.searchError = '';
    paint();
    try {
      const found = await getJson(searchPath(query, view.state.topics));
      if (destroyed || mine !== searchToken) return;
      view.results = found.papers;
    } catch {
      if (destroyed || mine !== searchToken) return;
      view.results = [];
      view.searchError = 'Search failed. Try again.';
    }
    view.searching = false;
    paint();
  }

  async function finish() {
    if (!canFinish(view.state.seeds) || view.submitting) return;
    view.submitting = true;
    view.submitError = '';
    paint();
    try {
      const res = await doFetch(`${base}/api/v2/profile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(buildPayload(view.state)),
      });
      if (!res.ok) throw new Error(`The server answered ${res.status}.`);
      view.submitting = false;
      if (destroyed) return;
      if (ctx.navigate) ctx.navigate('#/feed');
      return;
    } catch (err) {
      view.submitError = describe(err);
    }
    view.submitting = false;
    paint();
  }

  const onClick = (event) => {
    const target = event.target?.closest ? event.target.closest('[data-action]') : null;
    if (!target || target.disabled) return;
    const { action, id, topic } = target.dataset;
    if (action === 'retry') {
      event.preventDefault?.();
      load();
    } else if (action === 'toggle-topic') {
      view.state = toggleTopic(view.state, topic);
      paint();
      search(view.query);
    } else if (action === 'toggle-seed') {
      const paper = view.results.find((p) => p.id === id);
      if (paper) view.state = toggleSeed(view.state, paper);
      paint();
    } else if (action === 'remove-seed') {
      view.state = removeSeed(view.state, id);
      paint();
    } else if (action === 'finish') {
      finish();
    }
  };

  const onInput = (event) => {
    if (event.target?.id !== 'c1-search') return;
    const query = event.target.value;
    view.query = query;
    clearTimeout(timer);
    timer = setTimeout(() => search(query), debounceMs);
  };

  rootEl.addEventListener('click', onClick);
  rootEl.addEventListener('input', onInput);

  return {
    ready: load(),
    reload: load,
    search,
    finish,
    getView: () => view,
    destroy() {
      destroyed = true;
      clearTimeout(timer);
      rootEl.removeEventListener?.('click', onClick);
      rootEl.removeEventListener?.('input', onInput);
    },
  };
}
