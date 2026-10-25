// C4 paper detail screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags}.
import { buildView, paperIdFromHash } from './model.js';
import { renderDetail, renderDisabled, renderError, renderLoading, renderNotFound } from './render.js';

export { buildView, paperIdFromHash } from './model.js';

function resolvePaperId(ctx) {
  if (ctx.paperId) return ctx.paperId;
  return paperIdFromHash(ctx.hash ?? globalThis.location?.hash);
}

export function mount(rootEl, ctx = {}) {
  if (ctx.flags && ctx.flags.ui_v2 === false) {
    rootEl.innerHTML = renderDisabled();
    return { ready: Promise.resolve(), reload() { return Promise.resolve(); }, destroy() {} };
  }
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const paperId = resolvePaperId(ctx);
  let token = 0;
  let destroyed = false;

  async function load() {
    const mine = ++token;
    const show = (html) => {
      if (!destroyed && mine === token) rootEl.innerHTML = html;
    };
    if (paperId == null) return show(renderNotFound(''));
    show(renderLoading());
    let res;
    let data;
    try {
      const base = String(ctx.api2 || '').replace(/\/+$/, '');
      res = await doFetch(`${base}/api/v2/papers/${encodeURIComponent(paperId)}`);
      if (res.status === 404) return show(renderNotFound(paperId));
      if (!res.ok) return show(renderError(`The server answered ${res.status}.`));
      data = await res.json();
    } catch (err) {
      return show(renderError('The server could not be reached.'));
    }
    try {
      return show(renderDetail(buildView(data)));
    } catch (err) {
      return show(renderError('The response was not understood.'));
    }
  }

  const onClick = async (event) => {
    const target = event.target && event.target.closest ? event.target.closest('[data-action]') : null;
    if (!target) return;
    const action = target.dataset.action;
    if (action === 'retry') {
      event.preventDefault?.();
      load();
    } else if (action === 'copy-clone') {
      const clip = globalThis.navigator?.clipboard;
      if (clip) {
        try {
          await clip.writeText(target.dataset.url);
          target.textContent = 'Copied';
        } catch {
          target.textContent = 'Copy failed';
        }
      }
    }
  };
  rootEl.addEventListener('click', onClick);

  return {
    ready: load(),
    reload: load,
    destroy() {
      destroyed = true;
      rootEl.removeEventListener?.('click', onClick);
    },
  };
}
