// C3 saved library screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags}.
import { DEFAULT_QUERY, buildView, handoffHash, libraryUrl, normalizeQuery } from './model.js';
import { renderDisabled, renderError, renderLibrary, renderLoading } from './render.js';

export { buildView, handoffHash, libraryUrl } from './model.js';

export function mount(rootEl, ctx = {}) {
  if (ctx.flags && ctx.flags.ui_v2 === false) {
    rootEl.innerHTML = renderDisabled();
    return { ready: Promise.resolve(), reload() { return Promise.resolve(); }, destroy() {} };
  }
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const base = String(ctx.api2 || '').replace(/\/+$/, '');
  const debounceMs = ctx.debounceMs ?? 200;
  const navigate = ctx.navigate || ((hash) => { globalThis.location.hash = hash; });
  let query = { ...DEFAULT_QUERY };
  let view = null;
  let notice = null;
  let token = 0;
  let destroyed = false;
  let timer = null;
  const pending = new Set();
  const busy = new Set();

  function paint(html, { keepFocus = false } = {}) {
    if (destroyed) return;
    const active = keepFocus ? globalThis.document?.activeElement : null;
    const role = active && rootEl.contains?.(active) ? active.dataset?.role : null;
    const caret = role === 'filter' ? active.selectionStart : null;
    rootEl.innerHTML = html;
    if (!role) return;
    const next = rootEl.querySelector(`[data-role="${role}"]`);
    next?.focus?.();
    if (next && caret != null) next.setSelectionRange?.(caret, caret);
  }

  const paintLibrary = (opts) => paint(renderLibrary(view, { busy, notice }), opts);

  async function load({ spinner = true } = {}) {
    const mine = ++token;
    if (spinner) paint(renderLoading());
    let res;
    let data;
    try {
      res = await doFetch(libraryUrl(base, query));
      if (!res.ok) return mine === token && paint(renderError(`The server answered ${res.status}.`));
      data = await res.json();
    } catch {
      return mine === token && paint(renderError('The server could not be reached.'));
    }
    if (mine !== token) return undefined;
    try {
      view = buildView(data, query);
    } catch {
      return paint(renderError('The response was not understood.'));
    }
    return paintLibrary({ keepFocus: !spinner });
  }

  const track = (promise) => {
    pending.add(promise);
    const done = () => pending.delete(promise);
    promise.then(done, done);
    return promise;
  };

  const run = (opts) => track(load(opts));

  function setQuery(patch, { immediate }) {
    query = normalizeQuery({ ...query, ...patch });
    clearTimeout(timer);
    if (immediate || debounceMs <= 0) return run({ spinner: false });
    timer = setTimeout(() => run({ spinner: false }), debounceMs);
    return undefined;
  }

  async function unsave(paperId) {
    if (busy.has(paperId)) return;
    busy.add(paperId);
    notice = null;
    if (view) paintLibrary();
    let ok = false;
    try {
      const res = await doFetch(`${base}/api/v2/library/unsave`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ paper_id: paperId }),
      });
      ok = res.ok || res.status === 404;
    } catch {
      ok = false;
    }
    busy.delete(paperId);
    if (destroyed) return;
    if (ok) {
      await run({ spinner: false });
    } else {
      notice = 'Could not unsave that paper. Try again.';
      if (view) paintLibrary();
    }
  }

  const onClick = (event) => {
    const target = event.target && event.target.closest ? event.target.closest('[data-action]') : null;
    if (!target) return;
    const action = target.dataset.action;
    if (action === 'retry') {
      event.preventDefault?.();
      run();
    } else if (action === 'unsave') {
      event.preventDefault?.();
      track(unsave(target.dataset['paper-id'] ?? target.dataset.paperId));
    } else if (action === 'handoff') {
      event.preventDefault?.();
      navigate(handoffHash(target.dataset['paper-id'] ?? target.dataset.paperId));
    }
  };
  const onInput = (event) => {
    if (event.target?.dataset?.role === 'filter') setQuery({ q: event.target.value }, { immediate: false });
  };
  const onChange = (event) => {
    const role = event.target?.dataset?.role;
    if (role === 'sort') setQuery({ sort: event.target.value }, { immediate: true });
    else if (role === 'order') setQuery({ order: event.target.value }, { immediate: true });
  };
  rootEl.addEventListener('click', onClick);
  rootEl.addEventListener('input', onInput);
  rootEl.addEventListener('change', onChange);

  return {
    ready: run(),
    reload: () => run({ spinner: false }),
    settled: async () => {
      while (pending.size > 0) await Promise.allSettled([...pending]);
    },
    getQuery: () => ({ ...query }),
    destroy() {
      destroyed = true;
      clearTimeout(timer);
      rootEl.removeEventListener?.('click', onClick);
      rootEl.removeEventListener?.('input', onInput);
      rootEl.removeEventListener?.('change', onChange);
    },
  };
}
